#!/usr/bin/env python3
"""Starts Enquêtes in a private local Firefox profile."""
import contextlib
import http.client
import hashlib
import json
import os
from pathlib import Path
import re
import select
import shutil
import ssl
import stat
import subprocess
import sys
import tempfile
from urllib.parse import urlencode

APP = Path(__file__).resolve().parent
REQUIRED = ("openssl", "certutil", "pk12util", "bwrap", "flock", "findmnt", "fusermount3")


def command(args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def make_credentials(work, profile):
    quiet = {"cwd": work, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    command([
        "openssl", "req", "-x509", "-newkey", "rsa:2048", "-noenc", "-keyout", "ca.key",
        "-out", "clients-ca.crt", "-subj", "/CN=Enquetes local",
        "-days", "7", "-addext", "basicConstraints=critical,CA:TRUE",
        "-addext", "keyUsage=critical,keyCertSign,cRLSign", "-addext", "subjectKeyIdentifier=hash",
    ], **quiet)
    for name, purpose in (("serveur", "serverAuth"), ("client", "clientAuth")):
        command([
            "openssl", "req", "-new", "-newkey", "rsa:2048", "-noenc", "-keyout", f"{name}.key",
            "-out", f"{name}.csr", "-subj", f"/CN=Enquetes {name}",
        ], **quiet)
        (work / f"{name}.ext").write_text(
            "basicConstraints=critical,CA:FALSE\n"
            "keyUsage=critical,digitalSignature,keyEncipherment\n"
            "subjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid:always\n"
            f"extendedKeyUsage={purpose}\n"
            + ("subjectAltName=IP:127.0.0.1\n" if name == "serveur" else ""),
        )
        command([
            "openssl", "x509", "-req", "-in", f"{name}.csr", "-CA", "clients-ca.crt",
            "-CAkey", "ca.key", "-CAcreateserial", "-out", f"{name}.crt",
            "-extfile", f"{name}.ext", "-days", "7",
        ], **quiet)
    (work / "ca.key").unlink()
    command([
        "openssl", "pkcs12", "-export", "-in", "client.crt", "-inkey", "client.key",
        "-name", "Enquetes portable", "-out", "client.p12", "-passout", "pass:",
    ], **quiet)
    database = f"sql:{profile}"
    command(["certutil", "-N", "--empty-password", "-d", database], **quiet)
    command(["certutil", "-A", "-d", database, "-n", "Enquetes CA", "-t", "C,,",
             "-i", "clients-ca.crt"], **quiet)
    command(["pk12util", "-i", "client.p12", "-d", database, "-W", "", "-K", ""], **quiet)
    (work / "client.p12").unlink()


def write_browser_profile(profile):
    prefs = {
        "security.default_personal_cert": "Select Automatically",
        "browser.shell.checkDefaultBrowser": False,
        "browser.aboutwelcome.enabled": False,
        "browser.startup.page": 0,
        "browser.startup.homepage_override.mstone": "ignore",
        "app.update.auto": False,
        "datareporting.healthreport.uploadEnabled": False,
        "network.captive-portal-service.enabled": False,
        "network.connectivity-service.enabled": False,
        "widget.use-xdg-desktop-portal.file-picker": 0,
        "browser.download.useDownloadDir": False,
    }
    (profile / "user.js").write_text("".join(
        f"user_pref({json.dumps(name)}, {json.dumps(value)});\n" for name, value in prefs.items()
    ))


def sandbox_browser(work, gui_runtime, display, import_dir=None, export_dir=None):
    session = work / "browser-home"
    uid, gid = os.getuid(), os.getgid()
    sandbox_home = "/home/enquetes"
    socket_path = Path(display)
    if not socket_path.is_absolute():
        socket_path = gui_runtime / display
    if not socket_path.is_socket():
        raise RuntimeError("Le socket de la session Wayland est introuvable.")
    (work / "passwd").write_text(f"enquetes:x:{uid}:{gid}::/home/enquetes:/bin/bash\n")
    (work / "group").write_text(f"enquetes:x:{gid}:\n")
    system_paths = []
    for name in ("/bin", "/lib", "/lib64"):
        path = Path(name)
        if path.is_symlink():
            system_paths += ["--symlink", os.readlink(path), name]
        elif path.is_dir():
            system_paths += ["--ro-bind", name, name]
    exchange = []
    for directory, label, mode in ((import_dir, "Imports", "--ro-bind"), (export_dir, "Exports", "--bind")):
        if directory is None:
            continue
        directory = Path(directory)
        resolved = directory.resolve(strict=True)
        if (not directory.is_absolute() or directory.is_symlink() or resolved != directory
                or resolved == Path.home() or resolved in Path.home().parents
                or not resolved.is_dir() or resolved.stat().st_uid != uid
                or stat.S_IMODE(resolved.stat().st_mode) != 0o700):
            raise RuntimeError("Dossier d'échange : chemin absolu, privé et dédié requis.")
        (session / label).mkdir(mode=0o700, exist_ok=True)
        exchange += [mode, str(resolved), sandbox_home + "/" + label]
    if import_dir and export_dir:
        a, b = Path(import_dir), Path(export_dir)
        if a == b or a in b.parents or b in a.parents:
            raise RuntimeError("Imports et Exports doivent être distincts.")
    return [
        "bwrap", "--unshare-all", "--share-net", "--die-with-parent", "--new-session", "--clearenv",
        "--ro-bind", "/usr", "/usr", *system_paths,
        "--ro-bind-try", "/etc/ld.so.cache", "/etc/ld.so.cache",
        "--ro-bind-try", "/etc/fonts", "/etc/fonts",
        "--ro-bind", str(work / "passwd"), "/etc/passwd",
        "--ro-bind", str(work / "group"), "/etc/group",
        "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/dev/shm",
        "--perms", "01777", "--tmpfs", "/tmp", "--perms", "0700", "--dir", "/run/enquetes",
        "--ro-bind", str(socket_path), "/run/enquetes/wayland-0",
        "--bind", str(session), sandbox_home, *exchange, "--ro-bind", str(APP / "firefox"), "/opt/firefox",
        "--setenv", "HOME", sandbox_home, "--setenv", "USER", "enquetes",
        "--setenv", "PATH", "/usr/bin:/bin", "--setenv", "XDG_RUNTIME_DIR", "/run/enquetes",
        "--setenv", "WAYLAND_DISPLAY", "wayland-0", "--setenv", "MOZ_ENABLE_WAYLAND", "1",
        "--setenv", "GDK_BACKEND", "wayland", "--setenv", "LANG", os.environ.get("LANG", "C.UTF-8"),
        "--setenv", "MOZ_APP_REMOTINGNAME", "enquetes-portable", "--chdir", sandbox_home,
        "/opt/firefox/firefox",
    ]


def check_web(origin, work, env):
    host, port = "127.0.0.1", int(origin.rpartition(":")[2])
    context = ssl.create_default_context(cafile=work / "clients-ca.crt")
    context.load_cert_chain(work / "client.crt", work / "client.key")

    def request(path, fields=None, ssl_context=context):
        conn = http.client.HTTPSConnection(host, port, context=ssl_context, timeout=12)
        try:
            method = "POST" if fields else "GET"
            headers = {"Content-Type": "application/x-www-form-urlencoded", "Origin": origin} if fields else {}
            conn.request(method, path, urlencode(fields) if fields else None, headers)
            response = conn.getresponse()
            return response.status, response.getheader("Location"), response.read().decode()
        finally:
            conn.close()

    try:
        request("/", ssl_context=ssl.create_default_context(cafile=work / "clients-ca.crt"))
    except (ssl.SSLError, ConnectionError):
        pass
    else:
        raise RuntimeError("Accès sans certificat client possible.")

    status, _, form = request("/")
    csrf = re.search(r'name="csrf" value="([^"]+)"', form)
    status_wiki, _, wiki = request("/wiki")
    if status != 200 or not csrf or status_wiki != 200 or "Créer un coffre" not in wiki:
        raise RuntimeError("Formulaire ou Wiki indisponible.")
    result = request("/coffres", {
        "csrf": csrf[1], "id": "COFFRE_TEMOIN", "operation": "creer",
        "phrase": "Démonstration portable 0", "confirmation": "Démonstration portable 0",
    })
    if result[:2] != (303, "/?resultat=cree"):
        raise RuntimeError("Le coffre témoin n’a pas pu être créé.")
    _, _, contents = request("/?resultat=cree")
    if "COFFRE_TEMOIN" not in contents or "Coffre créé et verrouillé." not in contents:
        raise RuntimeError("Le coffre témoin ne figure pas dans l’interface.")

    fields = {"csrf": csrf[1], "id": "COFFRE_TEMOIN"}
    phrase = "Démonstration portable 0"

    def context_token(path):
        status, _, content = request(path)
        if status != 200:
            raise RuntimeError("Vue indisponible : " + path)
        token = re.search(r'(?:name="context" value|name="iozo-context" content)="([^"]+)"', content)
        if not token:
            raise RuntimeError("Jeton de contexte absent")
        return token[1], content

    def navigate(source, operation, target, destination):
        token, _ = context_token(source)
        result = request("/navigation", {"csrf": csrf[1], "context": token,
                                        "operation": operation, "id": target})
        if result[:2] != (303, destination):
            raise RuntimeError("Navigation échouée : " + operation)

    def metadata_request(token):
        fixture = (APP / "web/enquetes.png").read_bytes()
        conn = http.client.HTTPSConnection(host, port, context=context, timeout=20)
        try:
            conn.request("POST", "/metadata", fixture, {
                "Origin": origin, "Content-Type": "application/octet-stream",
                "X-CSRF-Token": csrf[1], "X-Workspace-Token": token,
            })
            response = conn.getresponse()
            return response.status, response.read(), fixture
        finally:
            conn.close()

    def unlock():
        result = request("/coffres", {**fields, "operation": "ouvrir", "phrase": phrase})
        if result[:2] != (303, "/enquete"):
            raise RuntimeError("Le coffre témoin ne se déverrouille pas.")

    try:
        if request("/metadata")[:2] != (303, "/") or metadata_request("invalid")[0] != 403:
            raise RuntimeError("Outils accessibles avant ouverture du coffre.")
        unlock()
        point = Path(env["XDG_RUNTIME_DIR"]) / "enquetes/COFFRE_TEMOIN"
        if (point / ".iozo-workbench").exists():
            raise RuntimeError("Unexpected nested investigation directory.")
        fixture_path = point / "fixture.txt"
        fixture_path.write_bytes(b"IOZO synthetic data only")
        _, dashboard = context_token("/enquete")
        if "COFFRE_TEMOIN" not in dashboard or 'id="case-create"' in dashboard:
            raise RuntimeError("Direct workspace not available.")
        token, content = context_token("/metadata")
        if 'id="metadata-form"' not in content:
            raise RuntimeError("Module Métadonnées indisponible dans l'enquête.")
        if all(shutil.which(x, path="/usr/bin:/usr/bin/vendor_perl:/usr/local/bin")
               for x in ("exiftool", "bwrap", "prlimit")):
            status, body, fixture = metadata_request(token)
            if status != 200:
                raise RuntimeError("Autocontrôle ExifTool : HTTP " + str(status))
            payload = json.loads(body)
            if (payload["sha256"] != hashlib.sha256(fixture).hexdigest()
                    or payload["tags"].get("PNG:ImageWidth") != 128):
                raise RuntimeError("Autocontrôle ExifTool : résultat incorrect")
            print("ExifTool isolé : extraction et empreinte vérifiées.", flush=True)
        else:
            print("ExifTool non installé : autocontrôle métadonnées ignoré.", flush=True)
        navigate("/enquete", "quitter-enquete", "", "/")
        if metadata_request(token)[0] != 403:
            raise RuntimeError("Jeton d'enquête encore valide après sortie.")
        navigate("/", "entrer-enquete", "COFFRE_TEMOIN", "/enquete")
        navigate("/enquete", "quitter-enquete", "", "/")
        closed = request("/coffres", {**fields, "operation": "fermer"})
        if closed[:2] != (303, "/?resultat=ferme"):
            raise RuntimeError("Le coffre témoin ne se reverrouille pas.")
        unlock()
        _, contents = context_token("/enquete")
        if "COFFRE_TEMOIN" not in contents or fixture_path.read_bytes() != b"IOZO synthetic data only":
            raise RuntimeError("Enquête non retrouvée après réouverture.")
        navigate("/enquete", "verrouiller", "", "/?resultat=ferme")
        if request("/metadata")[:2] != (303, "/"):
            raise RuntimeError("Outils accessibles après verrouillage.")
        print("Ouverture directe, persistance chiffrée et révocation vérifiées.", flush=True)
    finally:
        subprocess.run([str(APP / "enquetes"), "close", "COFFRE_TEMOIN"], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)


def run(check, demo=False):
    if missing := [name for name in REQUIRED if shutil.which(name) is None]:
        raise RuntimeError("Commandes manquantes – " + ", ".join(missing))
    runtime = Path(os.environ["XDG_RUNTIME_DIR"])
    if not runtime.is_absolute() or runtime.stat().st_uid != os.getuid() or os.getuid() == 0:
        raise RuntimeError("Lance Enquêtes depuis une session graphique utilisateur.")
    with tempfile.TemporaryDirectory(prefix="enquetes-app-", dir=runtime) as directory:
        work = Path(directory)
        profile = work / "browser-home/profile"
        profile.mkdir(parents=True)
        shutil.copyfile(APP / "web/enquetes.png", work / "browser-home/Exemple.png")
        make_credentials(work, profile)
        browser = sandbox_browser(work, runtime, os.environ["WAYLAND_DISPLAY"],
                                  import_dir=None if check else os.environ.get("IOZO_IMPORT_DIR"),
                                  export_dir=None if check else os.environ.get("IOZO_EXPORT_DIR"))
        home = work / "test-home" if check or demo else Path.home()
        root = home / "Investigations"
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if root.is_symlink() or root.stat().st_uid != os.getuid() or stat.S_IMODE(root.stat().st_mode) != 0o700:
            raise RuntimeError("Le dossier ~/Investigations doit être privé et appartenir à ton compte.")
        env = dict(os.environ, HOME=str(home), ENQUETES_PORT="0", ENQUETES_TLS_DIR=str(work),
                   ENQUETES_GOCRYPTFS=str(APP / "gocryptfs"), ENQUETES_PORTABLE="1")
        if check or demo:
            test_runtime = work / "test-runtime"
            test_runtime.mkdir()
            env["XDG_RUNTIME_DIR"] = str(test_runtime)
        server_args = [sys.executable, "-B", str(APP / "web/server.py")]
        if demo:
            server_args.append("--demo")
        with subprocess.Popen(server_args, env=env, stdout=subprocess.PIPE, text=True) as server:
            try:
                if not select.select([server.stdout], [], [], 8)[0]:
                    raise RuntimeError("Le serveur local ne répond pas.")
                announcement = server.stdout.readline().strip()
                prefix = "Interface Enquêtes active sur "
                if not announcement.startswith(prefix):
                    raise RuntimeError("Le serveur local n’a pas démarré.")
                origin = announcement.removeprefix(prefix)
                if not re.fullmatch(r"https://127\.0\.0\.1:\d{1,5}", origin):
                    raise RuntimeError("Adresse du serveur local inattendue.")
                write_browser_profile(profile)
                if check:
                    check_web(origin, work, env)
                    command([*browser, "--version"])
                    print("HTTPS avec certificat client, création et Wiki vérifiés dans un HOME vierge.")
                else:
                    (work / "client.key").unlink()
                    app_name = "iozo-workbench-demo" if demo else "enquetes-portable"
                    if demo:
                        print("IOZO Workbench — démonstration en mémoire, phrase de passe demo.", flush=True)
                    command([*browser, "-no-remote", "-profile", "/home/enquetes/profile",
                             "--class", app_name, "--name", app_name,
                             "-new-window", origin + "/"])
            finally:
                with contextlib.suppress(ProcessLookupError):
                    server.terminate()
                try:
                    server.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    server.kill()


if __name__ == "__main__":
    try:
        if sys.argv[1:] not in ([], ["--check"], ["--demo"]):
            raise RuntimeError("Option attendue : --check ou --demo")
        os.umask(0o077)
        run(check=sys.argv[1:] == ["--check"], demo=sys.argv[1:] == ["--demo"])
    except KeyError as error:
        raise SystemExit(f"Enquêtes : variable de session absente ({error.args[0]}).")
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Enquêtes : {error}") from None
