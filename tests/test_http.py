"""Serveur HTTPS de test, certificats temporaires et opérations de coffres simulées."""
import contextlib
import http.client
import os
from pathlib import Path
import shutil
import ssl
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/web"))
sys.path.insert(0, str(ROOT / "packaging/portable"))
import server
import demarrer

REAL_RENDER = server.coffres.contenu


@unittest.skipUnless(all(shutil.which(x) for x in ("openssl", "certutil", "pk12util")),
                     "OpenSSL et NSS nécessaires pour les tests mTLS")
class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stack = contextlib.ExitStack()
        cls.addClassCleanup(cls.stack.close)
        work = Path(cls.stack.enter_context(tempfile.TemporaryDirectory(prefix="iozo-http-test-")))
        profile = work / "profile"
        profile.mkdir(mode=0o700)
        demarrer.make_credentials(work, profile)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(work / "serveur.crt", work / "serveur.key")
        context.load_verify_locations(work / "clients-ca.crt")
        context.verify_mode = ssl.CERT_REQUIRED
        cls.http = cls.stack.enter_context(server.ServeurLocal(("127.0.0.1", 0), server.Gestionnaire))
        cls.http.socket = context.wrap_socket(cls.http.socket, server_side=True, do_handshake_on_connect=False)
        cls.port = cls.http.server_port
        cls.origin = f"https://127.0.0.1:{cls.port}"
        cls.stack.enter_context(patch.object(server, "PORT", cls.port))
        cls.stack.enter_context(patch.object(server, "ORIGINE", cls.origin))
        cls.stack.enter_context(patch.object(server.coffres, "contenu", return_value="<p>Fixture uniquement</p>"))
        cls.agir = cls.stack.enter_context(patch.object(server.coffres, "agir", return_value="cree"))
        cls.client = ssl.create_default_context(cafile=work / "clients-ca.crt")
        cls.client.load_cert_chain(work / "client.crt", work / "client.key")
        cls.no_client = ssl.create_default_context(cafile=work / "clients-ca.crt")
        cls.thread = threading.Thread(target=cls.http.serve_forever, daemon=True)
        cls.thread.start()
        cls.stack.callback(cls.thread.join, 5)
        cls.stack.callback(cls.http.shutdown)

    def request(self, path="/", method="GET", body=None, headers=None, context=None):
        conn = http.client.HTTPSConnection("127.0.0.1", self.port,
                                           context=context or self.client, timeout=5)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            res = conn.getresponse()
            return res.status, dict(res.getheaders()), res.read()
        finally:
            conn.close()

    def post(self, *, csrf=None, origin=None, content_type="application/x-www-form-urlencoded",
             operation="creer"):
        data = urlencode({"csrf": csrf if csrf is not None else server.CSRF,
                          "id": "TEMOIN", "operation": operation,
                          "phrase": "fixture", "confirmation": "fixture"})
        return self.request("/coffres", "POST", data, {
            "Origin": self.origin if origin is None else origin,
            "Content-Type": content_type,
        })

    def test_certificat_client_obligatoire(self):
        with self.assertRaises((ssl.SSLError, ConnectionError, OSError, http.client.HTTPException)):
            self.request(context=self.no_client)

    def test_page_et_entetes(self):
        status, headers, body = self.request()
        self.assertEqual(status, 200)
        self.assertIn(b"Fixture uniquement", body)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(headers["Referrer-Policy"], "same-origin")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("default-src 'none'", headers["Content-Security-Policy"])

    def test_wiki_et_ressource_inconnue(self):
        self.assertEqual(self.request("/wiki")[0], 200)
        self.assertEqual(self.request("/inconnue")[0], 404)

    def test_host_invalide(self):
        self.assertEqual(self.request(headers={"Host": "example.invalid"})[0], 400)

    def test_origin_et_csrf_invalides(self):
        self.agir.reset_mock()
        self.assertEqual(self.post(origin="https://example.invalid")[0], 403)
        self.assertEqual(self.post(csrf="invalide")[0], 403)
        self.agir.assert_not_called()

    def test_refuse_null_or_missing_origin(self):
        self.agir.reset_mock()
        self.assertEqual(self.post(origin="null")[0], 403)
        data = urlencode({"csrf": server.CSRF, "id": "TEMOIN", "operation": "creer",
                          "phrase": "fixture", "confirmation": "fixture"})
        self.assertEqual(self.request("/coffres", "POST", data, {
            "Content-Type": "application/x-www-form-urlencoded",
        })[0], 403)
        self.agir.assert_not_called()

    def test_type_et_operation_invalides(self):
        self.agir.reset_mock()
        self.assertEqual(self.post(content_type="text/plain")[0], 415)
        self.assertEqual(self.post(operation="inconnue")[0], 400)
        self.agir.assert_not_called()

    def test_taille_limitee(self):
        self.agir.reset_mock()
        self.assertEqual(self.request("/coffres", "POST", "x", {
            "Origin": self.origin, "Content-Type": "application/x-www-form-urlencoded",
            "Content-Length": "32001",
        })[0], 413)
        self.agir.assert_not_called()

    def test_post_valide(self):
        self.agir.reset_mock()
        status, headers, _ = self.post()
        self.assertEqual(status, 303)
        self.assertEqual(headers["Location"], "/?resultat=cree")
        self.agir.assert_called_once_with("creer", "TEMOIN", "fixture", "fixture")

    def test_refuse_transfer_encoding(self):
        self.agir.reset_mock()
        status, _, _ = self.request("/coffres", "POST", b"fixture", {
            "Origin": self.origin,
            "Content-Type": "application/x-www-form-urlencoded",
            "Transfer-Encoding": "chunked",
            "Content-Length": "7",
        })
        self.assertEqual(status, 400)
        self.agir.assert_not_called()

    def test_refuse_duplicate_content_length(self):
        self.agir.reset_mock()
        conn = http.client.HTTPSConnection("127.0.0.1", self.port,
                                           context=self.client, timeout=5)
        try:
            conn.putrequest("POST", "/coffres")
            conn.putheader("Origin", self.origin)
            conn.putheader("Content-Type", "application/x-www-form-urlencoded")
            conn.putheader("Content-Length", "0")
            conn.putheader("Content-Length", "1")
            conn.endheaders()
            response = conn.getresponse()
            self.assertEqual(response.status, 400)
            response.read()
        finally:
            conn.close()
        self.agir.assert_not_called()

    def test_refuse_unexpected_fields(self):
        self.agir.reset_mock()
        body = urlencode({"csrf": server.CSRF, "id": "TEMOIN", "operation": "creer", "extra": "x"})
        self.assertEqual(self.request("/coffres", "POST", body, {
            "Origin": self.origin,
            "Content-Type": "application/x-www-form-urlencoded",
        })[0], 400)
        self.agir.assert_not_called()

    def test_refuse_concurrent_vault_operation(self):
        self.agir.reset_mock()
        with self.http.operation:
            self.assertEqual(self.post()[0], 503)
        self.agir.assert_not_called()
        self.assertEqual(self.post()[0], 303)

    def test_connection_limit_releases_slot(self):
        self.agir.reset_mock()
        # Simulate all worker slots occupied, then release them.
        acquired = 0
        try:
            for _ in range(8):
                # The previous worker can still be releasing its slot.
                self.assertTrue(self.http.slots.acquire(timeout=3))
                acquired += 1
            with self.assertRaises((OSError, ssl.SSLError, http.client.HTTPException)):
                self.request()
        finally:
            for _ in range(acquired):
                self.http.slots.release()
        self.assertEqual(self.request("/wiki")[0], 200)

    @contextlib.contextmanager
    def demo_context(self):
        vaults = server.DemoVaults()
        ctx = server.workspace.Context(vaults, True)
        with patch.object(self.http, "vaults", vaults), patch.object(self.http, "context", ctx), \
                patch.object(self.http, "demonstration", True), patch.object(server.coffres, "contenu", REAL_RENDER):
            yield vaults, ctx

    def navigation(self, ctx, action, target="", token=None):
        data = urlencode({"csrf": server.CSRF, "context": ctx.token if token is None else token,
                          "operation": action, "id": target})
        return self.request("/navigation", "POST", data, {
            "Origin": self.origin, "Content-Type": "application/x-www-form-urlencoded"})

    def unlock_demo(self, vault="COFFRE_TEMOIN", phrase="demo"):
        data = urlencode({"csrf": server.CSRF, "id": vault, "operation": "ouvrir", "phrase": phrase})
        return self.request("/coffres", "POST", data, {
            "Origin": self.origin, "Content-Type": "application/x-www-form-urlencoded"})

    def test_workspace_lifecycle_and_revocation(self):
        with self.demo_context() as (vaults, ctx):
            self.assertNotIn(b'href="/metadata"', self.request("/")[2])
            self.assertEqual(self.request("/metadata")[1]["Location"], "/")
            self.assertEqual(self.request("/coffre")[1]["Location"], "/")
            self.assertEqual(self.request("/metadata.js")[0], 403)
            self.assertEqual(self.navigation(ctx, "entrer-enquete", "COFFRE_TEMOIN")[1]["Location"],
                             "/?resultat=contexte-invalide")
            self.assertIsNone(ctx.vault)
            self.assertEqual(self.unlock_demo(phrase="wrong")[1]["Location"], "/?resultat=phrase-demo")
            self.assertIsNone(ctx.vault)
            self.assertEqual(self.unlock_demo()[1]["Location"], "/enquete")
            self.assertEqual(ctx.vault, "COFFRE_TEMOIN")
            old = ctx.token
            self.assertEqual(self.request("/coffre")[1]["Location"], "/enquete")
            dashboard = self.request("/enquete")[2]
            self.assertIn(b'href="/metadata"', dashboard)
            self.assertNotIn(b'id="case-create"', dashboard)
            self.assertNotIn(b'creer-enquete', dashboard)
            self.assertEqual(self.request("/metadata")[0], 200)
            self.assertEqual(self.request("/metadata.js")[0], 200)
            self.assertEqual(self.request("/workspace/status", headers={"X-Workspace-Token": old})[0], 200)
            self.assertEqual(self.navigation(ctx, "creer-enquete", "AUTRE")[1]["Location"],
                             "/enquete?resultat=contexte-invalide")
            self.assertEqual(self.navigation(ctx, "quitter-enquete")[1]["Location"], "/")
            self.assertEqual(self.request("/workspace/status", headers={"X-Workspace-Token": old})[0], 403)
            home = self.request("/")[2]
            self.assertNotIn(b'href="/metadata"', home)
            self.assertIn(b'entrer-enquete', home)
            self.assertEqual(vaults.liste()["COFFRE_TEMOIN"], "déverrouillé")
            self.assertEqual(self.navigation(ctx, "entrer-enquete", "COFFRE_TEMOIN")[1]["Location"], "/enquete")
            self.assertNotEqual(ctx.token, old)
            self.assertEqual(self.navigation(ctx, "quitter-enquete", token=old)[0], 403)
            self.assertEqual(self.navigation(ctx, "verrouiller")[1]["Location"], "/?resultat=ferme")
            self.assertEqual(vaults.liste()["COFFRE_TEMOIN"], "verrouillé")
            self.assertEqual(self.request("/metadata")[1]["Location"], "/")

    def test_unlock_without_verified_mount_fails_closed(self):
        with self.demo_context() as (vaults, ctx):
            with patch.object(ctx.store, "identity", side_effect=server.workspace.AccessError("invalid")):
                self.assertEqual(self.unlock_demo()[1]["Location"], "/?resultat=ouvert-contexte-invalide")
            self.assertIsNone(ctx.vault)
            self.assertEqual(vaults.liste()["COFFRE_TEMOIN"], "déverrouillé")
            self.assertEqual(self.request("/metadata")[1]["Location"], "/")

    def test_metadata_access_and_request_guards(self):
        with self.demo_context() as (vaults, ctx):
            headers = {"Origin": self.origin, "Content-Type": "application/octet-stream",
                       "X-CSRF-Token": server.CSRF, "X-Workspace-Token": ctx.token}
            with patch.object(server.metadata, "receive_and_analyze") as analyze:
                self.assertEqual(self.request("/metadata", "POST", b"x", headers)[0], 403)
                self.assertEqual(self.unlock_demo()[1]["Location"], "/enquete")
                headers["X-Workspace-Token"] = ctx.token
                self.assertEqual(self.request("/metadata")[0], 200)
                self.assertEqual(self.request("/metadata.js")[0], 200)
                self.assertEqual(self.request("/metadata", "POST", b"x", {**headers, "Origin": "null"})[0], 403)
                self.assertEqual(self.request("/metadata", "POST", b"x", {**headers, "X-CSRF-Token": "bad"})[0], 403)
                self.assertEqual(self.request("/metadata", "POST", b"x", {**headers, "X-Workspace-Token": "bad"})[0], 403)
                self.assertEqual(self.request("/metadata", "POST", b"x", {**headers, "Content-Type": "text/plain"})[0], 415)
                self.assertEqual(self.request("/metadata", "POST", b"", headers)[0], 413)
                self.assertEqual(self.request("/metadata", "POST", b"x", {
                    **headers, "Content-Length": str(server.metadata.MAX_INPUT + 1)})[0], 413)
                with self.http.metadata_slot:
                    self.assertEqual(self.request("/metadata", "POST", b"x", headers)[0], 503)
                analyze.assert_not_called()
                analyze.return_value = {"sha256": "fixture", "size": 1, "tags": {"PNG:Comment": "<em>x</em>"}}
                status, received, body = self.request("/metadata", "POST", b"x", headers)
                self.assertEqual(status, 200)
                self.assertEqual(received["Content-Type"], "application/json; charset=utf-8")
                self.assertIn(b"PNG:Comment", body)
                analyze.assert_called_once()
                self.navigation(ctx, "quitter-enquete")
                self.assertEqual(self.request("/metadata", "POST", b"x", headers)[0], 403)
                self.navigation(ctx, "entrer-enquete", "COFFRE_TEMOIN")
                self.assertEqual(self.request("/metadata", "POST", b"x", headers)[0], 403)
                headers["X-Workspace-Token"] = ctx.token
                vaults.agir("fermer", "COFFRE_TEMOIN", "")
                self.assertEqual(self.request("/metadata", "POST", b"x", headers)[0], 403)
                self.assertIsNone(ctx.vault)
                analyze.assert_called_once()

    def test_inflight_metadata_result_discarded(self):
        with self.demo_context() as (vaults, ctx):
            self.assertEqual(self.unlock_demo()[1]["Location"], "/enquete")
            headers = {"Origin": self.origin, "Content-Type": "application/octet-stream",
                       "X-CSRF-Token": server.CSRF, "X-Workspace-Token": ctx.token}
            started, release = threading.Event(), threading.Event()
            responses = []
            def extraction(*args):
                started.set()
                if not release.wait(5):
                    raise RuntimeError("Test synchronization timed out")
                return {"sha256": "fixture", "size": 1, "tags": {"Secret": "synthetic"}}
            with patch.object(server.metadata, "receive_and_analyze", side_effect=extraction):
                worker = threading.Thread(target=lambda: responses.append(
                    self.request("/metadata", "POST", b"x", headers)))
                worker.start()
                try:
                    self.assertTrue(started.wait(3))
                    self.assertEqual(self.navigation(ctx, "quitter-enquete")[1]["Location"], "/")
                finally:
                    release.set()
                    worker.join(6)
                self.assertEqual(len(responses), 1)
                self.assertEqual(responses[0][0], 403)
                self.assertNotIn(b"synthetic", responses[0][2])



if __name__ == "__main__":
    unittest.main()
