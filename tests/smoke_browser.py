#!/usr/bin/env python3
"""Real Firefox form-submission smoke test (local demo, no real vaults)."""
import argparse
import contextlib
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src/web"), str(ROOT / "packaging/portable")]
import server
import demarrer
from test_metadata import png_fixture


class Marionette:
    """Small client for the Firefox test-only Marionette framing protocol."""

    def __init__(self, sock):
        self.sock = sock
        self.stream = sock.makefile("rb")
        self.sequence = 0
        self.receive()

    def receive(self):
        prefix = bytearray()
        while True:
            char = self.stream.read(1)
            if char == b":":
                break
            if not char or not char.isdigit() or len(prefix) >= 8:
                raise RuntimeError("Invalid Marionette frame")
            prefix.extend(char)
        return json.loads(self.stream.read(int(prefix)))

    def call(self, name, **params):
        self.sequence += 1
        data = json.dumps([0, self.sequence, name, params]).encode()
        self.sock.sendall(str(len(data)).encode() + b":" + data)
        message = self.receive()
        if message[:2] != [1, self.sequence] or message[2] is not None:
            raise RuntimeError(f"{name}: {message[2]}")
        return message[3]

    def click(self, selector):
        result = self.call("WebDriver:FindElement", using="css selector", value=selector)
        element = result.get("value", result)["element-6066-11e4-a52e-4f735466cecf"]
        self.call("WebDriver:ElementClick", id=element)

    def type(self, selector, text):
        result = self.call("WebDriver:FindElement", using="css selector", value=selector)
        element = result.get("value", result)["element-6066-11e4-a52e-4f735466cecf"]
        self.call("WebDriver:ElementSendKeys", id=element, text=text)

    def html(self):
        return self.call("WebDriver:GetPageSource")["value"]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--firefox-dir", required=True, type=Path)
    args = parser.parse_args()
    firefox = args.firefox_dir.resolve(strict=True)
    if os.getuid() == 0 or not (firefox / "firefox").is_file():
        parser.error("Use an unprivileged user and a trusted Firefox bundle")
    os.umask(0o077)
    runtime = Path(os.environ["XDG_RUNTIME_DIR"])
    if runtime.stat().st_uid != os.getuid():
        parser.error("Private user runtime directory required")

    with contextlib.ExitStack() as stack:
        work = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="iozo-browser-test-", dir=runtime)))
        profile = work / "browser-home/profile"
        profile.mkdir(parents=True)
        imports, exports = work / "imports", work / "exports"
        imports.mkdir(mode=0o700)
        exports.mkdir(mode=0o700)
        (imports / "Exemple.png").write_bytes(png_fixture())
        demarrer.make_credentials(work, profile)
        demarrer.write_browser_profile(profile)
        port = free_port()
        with (profile / "user.js").open("a") as prefs:
            prefs.write(f'user_pref("marionette.port", {port});\n')
            prefs.write('user_pref("marionette.enabled", true);\n')
            prefs.write('user_pref("browser.download.folderList", 2);\n')
            prefs.write('user_pref("browser.download.dir", "/home/enquetes/Exports");\n')
            prefs.write('user_pref("browser.download.useDownloadDir", true);\n')
            prefs.write('user_pref("browser.download.alwaysOpenPanel", false);\n')
            prefs.write('user_pref("browser.helperApps.neverAsk.saveToDisk", "application/json");\n')
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(work / "serveur.crt", work / "serveur.key")
        ctx.load_verify_locations(work / "clients-ca.crt")
        ctx.verify_mode = ssl.CERT_REQUIRED

        class ObservedHandler(server.Gestionnaire):
            def do_POST(self):
                # No values from forms, tokens, passwords or URLs are logged.
                origin = self.headers.get_all("Origin")
                kind = "same-origin" if origin == [server.ORIGINE] else "null" if origin == ["null"] else "other/missing"
                print("Browser POST Origin:", kind, flush=True)
                super().do_POST()

        http = stack.enter_context(server.ServeurLocal(("127.0.0.1", 0), ObservedHandler,
                                                       demonstration=True))
        http.socket = ctx.wrap_socket(http.socket, server_side=True, do_handshake_on_connect=False)
        origin = f"https://127.0.0.1:{http.server_port}"
        stack.enter_context(patch.object(server, "PORT", http.server_port))
        stack.enter_context(patch.object(server, "ORIGINE", origin))
        thread = threading.Thread(target=http.serve_forever, daemon=True)
        thread.start()
        stack.callback(thread.join, 5)
        stack.callback(http.shutdown)

        # Reuse the production browser sandbox with a trusted, read-only bundle.
        fixture_app = work / "app"
        fixture_app.mkdir()
        (fixture_app / "firefox").symlink_to(firefox, target_is_directory=True)
        with patch.object(demarrer, "APP", fixture_app):
            browser = demarrer.sandbox_browser(work, runtime, os.environ["WAYLAND_DISPLAY"],
                                                import_dir=imports, export_dir=exports)
        # Test-only localhost Marionette; browser has a fresh profile and no real data.
        log = stack.enter_context((work / "browser.log").open("w+"))
        proc = subprocess.Popen([*browser, "--headless", "-no-remote", "-profile",
                                 "/home/enquetes/profile", "--marionette"],
                                stdout=log, stderr=log)
        def stop():
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)
        stack.callback(stop)
        deadline = time.monotonic() + 20
        while True:
            if proc.poll() is not None or time.monotonic() >= deadline:
                log.seek(0)
                raise RuntimeError("Firefox test did not start: " + log.read()[-1500:])
            try:
                sock = socket.create_connection(("127.0.0.1", port), timeout=1)
                break
            except OSError:
                time.sleep(0.1)
        sock.settimeout(20)
        stack.callback(sock.close)
        client = Marionette(sock)
        stack.callback(client.stream.close)
        client.call("WebDriver:NewSession", capabilities={"alwaysMatch": {"unhandledPromptBehavior": "ignore"}})
        client.call("WebDriver:Navigate", url=origin + "/")
        if "MODE DÉMONSTRATION" not in client.html():
            raise RuntimeError("Demo page did not load")
        client.type('article.coffre input[name="phrase"]', "demo")
        client.click('article.coffre button[value="ouvrir"]')
        if http.vaults.vaults.get("COFFRE_TEMOIN") != "déverrouillé" or http.context.vault != "COFFRE_TEMOIN" or "workspace-sidebar" not in client.html():
            raise RuntimeError("Firefox direct workspace entry failed")
        print("OK: Firefox unlocked and opened the investigation directly", flush=True)
        client.click("#lock-vault button")
        if http.vaults.vaults.get("COFFRE_TEMOIN") != "verrouillé":
            raise RuntimeError("Firefox could not lock the simulated vault")
        print("OK: Firefox locked the simulated vault", flush=True)
        client.type('section.creation input[name="id"]', "ESSAI_BROWSER")
        client.type('section.creation input[name="phrase"]', "demo")
        client.type('section.creation input[name="confirmation"]', "demo")
        client.click('section.creation button[value="creer"]')
        if http.vaults.vaults.get("ESSAI_BROWSER") != "verrouillé":
            raise RuntimeError("Firefox could not create the simulated vault")
        print("OK: Firefox created the simulated vault", flush=True)
        client.click('nav a[href="/wiki"]')
        if "Créer un coffre" not in client.html():
            raise RuntimeError("Firefox could not load Wiki")
        print("OK: Firefox Wiki", flush=True)
        client.call("WebDriver:Navigate", url=origin + "/metadata")
        if 'id="metadata-form"' in client.html() or 'href="/metadata"' in client.html():
            raise RuntimeError("Tools visible before vault entry")
        witness = 'article.coffre:has(input[name="id"][value="COFFRE_TEMOIN"])'
        client.type(witness + ' input[name="phrase"]', "demo")
        client.click(witness + ' button[value="ouvrir"]')
        if http.context.vault != "COFFRE_TEMOIN" or "workspace-sidebar" not in client.html() or 'id="case-create"' in client.html():
            raise RuntimeError("Vault must open directly into its own investigation")
        print("OK: Firefox direct workspace, no nested creation", flush=True)
        client.click('nav a[href="/metadata"]')
        client.type('#metadata-file', "/home/enquetes/Imports/Exemple.png")
        client.click("#metadata-submit")
        deadline = time.monotonic() + 15
        while "Analyse terminée." not in client.html():
            if time.monotonic() >= deadline:
                raise RuntimeError("Firefox metadata analysis did not finish")
            time.sleep(0.1)
        html = client.html()
        if "SHA-256" not in html or "ImageWidth" not in html or "&lt;em&gt;IOZO synthetic metadata&lt;/em&gt;" not in html:
            raise RuntimeError("Metadata result or literal rendering missing")
        client.type("#metadata-search", "ImageWidth")
        html = client.html()
        if "ImageWidth" not in html or "ImageHeight</td>" in html:
            raise RuntimeError("Metadata search failed")
        print("OK: Firefox metadata file selection, local extraction, escaped values and search", flush=True)
        client.click("#metadata-export")
        client.call("WebDriver:AcceptAlert")
        deadline = time.monotonic() + 10
        exported = exports / "iozo-metadata.json"
        while not exported.is_file():
            if time.monotonic() >= deadline:
                raise RuntimeError("Firefox JSON download did not finish")
            time.sleep(0.1)
        payload = json.loads(exported.read_text())
        if payload["filename"] != "Exemple.png" or payload["tags"]["PNG:ImageWidth"] != 128:
            raise RuntimeError("JSON export incorrect")
        print("OK: Firefox JSON export to explicitly shared test folder", flush=True)
        client.click("#metadata-clear")
        if "Analyse terminée." in client.html():
            raise RuntimeError("Metadata clear failed")
        print("OK: Firefox cleared metadata", flush=True)
        client.click("#exit-case button")
        if http.context.vault or http.vaults.liste()["COFFRE_TEMOIN"] != "déverrouillé" or 'href="/metadata"' in client.html():
            raise RuntimeError("Tools still visible after leaving investigation")
        client.call("WebDriver:Navigate", url=origin + "/metadata")
        if 'id="metadata-form"' in client.html():
            raise RuntimeError("Direct tool access after exit")
        client.click(witness + ' button[value="entrer-enquete"]')
        if http.context.vault != "COFFRE_TEMOIN" or "workspace-sidebar" not in client.html():
            raise RuntimeError("Could not resume unlocked investigation")
        client.click("#exit-case button")
        client.click(witness + ' button[value="fermer"]')
        if http.vaults.vaults.get("COFFRE_TEMOIN") != "verrouillé":
            raise RuntimeError("Firefox could not relock vault")
        client.call("WebDriver:Navigate", url=origin + "/metadata")
        if 'id="metadata-form"' in client.html() or 'href="/metadata"' in client.html():
            raise RuntimeError("Direct tool access after relocking")
        print("OK: Firefox exit, resume, relock and direct tool denial", flush=True)
        client.call("WebDriver:DeleteSession")
        print("Browser smoke test passed.", flush=True)


if __name__ == "__main__":
    main()
