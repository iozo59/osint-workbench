#!/usr/bin/python3
"""Interface locale du projet Enquêtes."""
import hmac
import os
import secrets
import ssl
import subprocess
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import coffres

HOTE, PORT = "127.0.0.1", int(os.environ.get("ENQUETES_PORT", "8447"))
ORIGINE = f"https://{HOTE}:{PORT}"
ICI = Path(__file__).resolve().parent
TLS = Path(os.environ.get("ENQUETES_TLS_DIR", ICI / "tls"))
CSRF = secrets.token_urlsafe(32)
STYLE = (ICI / "style.css").read_bytes()
ICONE = (ICI / "enquetes.png").read_bytes()
MANIFESTE = (ICI / "enquetes.webmanifest").read_bytes()
WIKI = (ICI / "wiki.html").read_text(encoding="utf-8")
MESSAGES = {
    "cree": "Coffre créé et verrouillé.",
    "existe": "Cet identifiant est déjà utilisé.",
    "phrases-differentes": "Les deux phrases de passe ne correspondent pas.",
    "echec-creation": "Impossible de créer le coffre.",
    "ouvert": "Coffre déverrouillé.",
    "ferme": "Coffre verrouillé.",
    "invalide": "La demande est invalide.",
    "echec-ouverture": "Impossible de déverrouiller le coffre. Vérifie la phrase de passe.",
    "echec-fermeture": "Impossible de verrouiller le coffre. Ferme les applications qui utilisent ses fichiers.",
    "indisponible": "Le gestionnaire de coffres est indisponible.",
}

def page(contenu, notice="", onglet="coffres"):
    titre = "Wiki" if onglet == "wiki" else "Coffres"
    courant = ' aria-current="page"'
    navigation = (
        f'<a href="/"{courant if onglet == "coffres" else ""}>Coffres</a>'
        f'<a href="/wiki"{courant if onglet == "wiki" else ""}>Wiki</a>'
    )
    return f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titre} · IOZO Workbench</title><link rel="stylesheet" href="/style.css">
<link rel="icon" type="image/png" sizes="128x128" href="/enquetes.png">
<link rel="manifest" href="/enquetes.webmanifest" crossorigin="use-credentials">
</head><body>
<header><span class="marque">IOZO Workbench</span><nav aria-label="Modules">
{navigation}</nav></header>
<main><h1>{titre}</h1>{notice}{contenu}</main></body></html>""".encode()


class Gestionnaire(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(10)
        super().setup()

    def handle(self):
        try:
            super().handle()
        except ssl.SSLError:
            # Les connexions sans certificat valide sont rejetées par TLS.
            return

    def log_message(self, *_args):
        # Les requêtes et les saisies ne sont pas journalisées.
        pass

    def repondre(self, statut, data=b"", type_contenu="text/html; charset=utf-8", destination=None):
        self.send_response(statut)
        self.send_header("Content-Type", type_contenu)
        self.send_header("Content-Length", len(data))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'self'; img-src 'self'; manifest-src 'self'; form-action 'self'; "
                         "base-uri 'none'; frame-ancestors 'none'")
        if destination:
            self.send_header("Location", destination)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != f"{HOTE}:{PORT}":
            return self.repondre(HTTPStatus.BAD_REQUEST)
        url = urlsplit(self.path)
        if url.path == "/style.css":
            return self.repondre(HTTPStatus.OK, STYLE, "text/css; charset=utf-8")
        if url.path in ("/enquetes.png", "/favicon.ico"):
            return self.repondre(HTTPStatus.OK, ICONE, "image/png")
        if url.path == "/enquetes.webmanifest":
            return self.repondre(HTTPStatus.OK, MANIFESTE, "application/manifest+json")
        if url.path == "/wiki":
            return self.repondre(HTTPStatus.OK, page(WIKI, onglet="wiki"))
        if url.path != "/":
            return self.repondre(HTTPStatus.NOT_FOUND)
        try:
            contenu = coffres.contenu(CSRF)
        except (OSError, subprocess.SubprocessError, ValueError):
            return self.repondre(HTTPStatus.SERVICE_UNAVAILABLE,
                                 page('<p role="alert">Le gestionnaire de coffres est indisponible.</p>'))
        try:
            resultat = parse_qs(url.query, max_num_fields=4).get("resultat", [""])[0]
        except ValueError:
            return self.repondre(HTTPStatus.BAD_REQUEST)
        notice = f'<p role="status" class="notice">{MESSAGES[resultat]}</p>' if resultat in MESSAGES else ""
        return self.repondre(HTTPStatus.OK, page(contenu, notice))

    def do_POST(self):
        if (self.headers.get("Host") != f"{HOTE}:{PORT}"
                or self.headers.get("Origin") != ORIGINE
                or self.path != "/coffres"):
            return self.repondre(HTTPStatus.FORBIDDEN)
        if self.headers.get_content_type() != "application/x-www-form-urlencoded":
            return self.repondre(HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
        try:
            longueur = int(self.headers.get("Content-Length", "0"))
            if not 0 < longueur <= 32000:
                return self.repondre(HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            champs = parse_qs(self.rfile.read(longueur).decode("utf-8"),
                              max_num_fields=6, errors="strict")
            jeton, = champs["csrf"]
            identifiant, = champs["id"]
            operation, = champs["operation"]
            phrase, = champs.get("phrase", [""])
            confirmation, = champs.get("confirmation", [""])
            if not hmac.compare_digest(jeton.encode(), CSRF.encode()):
                return self.repondre(HTTPStatus.FORBIDDEN)
            if operation not in coffres.OPERATIONS:
                return self.repondre(HTTPStatus.BAD_REQUEST)
        except (KeyError, ValueError):
            return self.repondre(HTTPStatus.BAD_REQUEST)
        resultat = coffres.agir(operation, identifiant, phrase, confirmation)
        return self.repondre(HTTPStatus.SEE_OTHER, destination=f"/?resultat={resultat}")


def main():
    global PORT, ORIGINE
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(TLS / "serveur.crt", TLS / "serveur.key")
    context.load_verify_locations(TLS / "clients-ca.crt")
    context.verify_mode = ssl.CERT_REQUIRED
    with ThreadingHTTPServer((HOTE, PORT), Gestionnaire) as serveur:
        PORT = serveur.server_port
        ORIGINE = f"https://{HOTE}:{PORT}"
        serveur.socket = context.wrap_socket(serveur.socket, server_side=True,
                                            do_handshake_on_connect=False)
        print("Interface Enquêtes active sur " + ORIGINE, flush=True)
        serveur.serve_forever()


if __name__ == "__main__":
    main()
