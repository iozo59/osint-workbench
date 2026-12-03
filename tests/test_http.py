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
        cls.http = cls.stack.enter_context(server.ThreadingHTTPServer(("127.0.0.1", 0), server.Gestionnaire))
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
        self.assertEqual(headers["Referrer-Policy"], "no-referrer")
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


if __name__ == "__main__":
    unittest.main()
