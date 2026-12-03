#!/usr/bin/python3
"""Interface locale du projet Enquêtes."""
import hmac
import json
import os
import re
import secrets
import ssl
import subprocess
import threading
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import coffres
import metadata
import workspace
from html import escape
from demo import DemoVaults

HOTE, PORT = "127.0.0.1", int(os.environ.get("ENQUETES_PORT", "8447"))
ORIGINE = f"https://{HOTE}:{PORT}"
ICI = Path(__file__).resolve().parent
TLS = Path(os.environ.get("ENQUETES_TLS_DIR", ICI / "tls"))
CSRF = secrets.token_urlsafe(32)
STYLE = (ICI / "style.css").read_bytes()
ICONE = (ICI / "enquetes.png").read_bytes()
MANIFESTE = (ICI / "enquetes.webmanifest").read_bytes()
WIKI = (ICI / "wiki.html").read_text(encoding="utf-8")
METADATA = (ICI / "metadata.html").read_text(encoding="utf-8")
METADATA_JS = (ICI / "metadata.js").read_bytes()
WORKSPACE_JS = (ICI / "workspace.js").read_bytes()
MESSAGES = {
    "contexte-invalide": "Action refusée : enquête, identifiant ou coffre indisponible.",
    "ouvert-contexte-invalide": "Coffre déverrouillé, mais espace de travail indisponible. Vérifie son état.",
    "phrase-demo": "Simulation : utilise uniquement la phrase de passe demo.",
    "limite-demo": "Simulation limitée à 20 coffres.",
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

def page(contenu, notice="", onglet="coffres", demonstration=False, ctx=None):
    titre = {"coffres": "Coffres", "wiki": "Aide",
             "enquete": "Tableau de bord", "metadata": "Analyse des métadonnées"}[onglet]
    active = ctx is not None and ctx.vault is not None
    if active:
        path = (f'<span class="context-path">Enquête : <strong>{escape(ctx.vault)}</strong></span>'
                '<span class="context-status">Coffre déverrouillé</span>')
        actions = [
            workspace.action_form(CSRF, ctx.token, "quitter-enquete", "Quitter l’enquête", form_id="exit-case"),
            workspace.action_form(CSRF, ctx.token, "verrouiller", "Verrouiller le coffre", form_id="lock-vault"),
        ]
        navigation = f'<div class="context-bar">{path}</div><div class="context-actions">{"".join(actions)}</div>'
        context_meta = f'<meta name="iozo-context" content="{escape(ctx.token)}"><script src="/workspace.js" defer></script>'
    else:
        courant = ' aria-current="page"'
        navigation = (f'<nav aria-label="Accueil"><a href="/"{courant if onglet == "coffres" else ""}>Coffres</a>'
                      f'<a href="/wiki"{courant if onglet == "wiki" else ""}>Aide</a></nav>')
        context_meta = ""
    demo_banner = ('<aside class="notice demo" role="note"><strong>MODE DÉMONSTRATION</strong>'
                   '<p>Coffres d’enquête fictifs en mémoire. Phrase de passe : <code>demo</code>. '
                   'Les états disparaissent à la fermeture. Dans une enquête, ExifTool analyse réellement le fichier choisi.</p></aside>') if demonstration else ""
    if active:
        main = f'<div class="workspace-layout">{workspace.sidebar(onglet)}<main><h1>{titre}</h1>{demo_banner}{notice}{contenu}</main></div>'
    else:
        main = f'<main><h1>{titre}</h1>{demo_banner}{notice}{contenu}</main>'
    body_class = "workspace" if active else "home"
    return f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titre} · IOZO Workbench</title><link rel="stylesheet" href="/style.css">
<link rel="icon" type="image/png" sizes="128x128" href="/enquetes.png">
<link rel="manifest" href="/enquetes.webmanifest" crossorigin="use-credentials">
{context_meta}</head><body class="{body_class}">
<header><span class="marque">IOZO / WORKBENCH</span>{navigation}</header>
{main}</body></html>""".encode()


class ServeurLocal(ThreadingHTTPServer):
    """Nombre de connexions borné ; les opérations de coffre sont sérialisées."""

    request_queue_size = 16

    def __init__(self, address, handler, max_connections=8, demonstration=False):
        if not 1 <= max_connections <= 64:
            raise ValueError("Nombre de connexions invalide")
        self.slots = threading.BoundedSemaphore(max_connections)
        self.operation = threading.Lock()
        self.metadata_slot = threading.Lock()
        self.demonstration = demonstration
        self.vaults = DemoVaults() if demonstration else coffres
        self.context = workspace.Context(self.vaults, demonstration)
        super().__init__(address, handler)

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            # Ne pas créer de thread ni effectuer un handshake en saturation.
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


class Gestionnaire(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(10)
        super().setup()

    def handle(self):
        try:
            super().handle()
        except (ssl.SSLError, ConnectionError):
            # Certificat refusé ou requête interrompue (navigation/fermeture d'onglet).
            return

    def log_message(self, *_args):
        # Les requêtes et les saisies ne sont pas journalisées.
        pass

    def repondre(self, statut, data=b"", type_contenu="text/html; charset=utf-8", destination=None):
        self.send_response(statut)
        self.send_header("Content-Type", type_contenu)
        self.send_header("Content-Length", len(data))
        self.close_connection = True
        self.send_header("Connection", "close")
        self.send_header("Cache-Control", "no-store")
        # Native HTML form submissions must retain their same-origin Origin.
        # no-referrer serializes Origin as null for form navigations (Fetch).
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'self'; img-src 'self'; manifest-src 'self'; form-action 'self'; "
                         "base-uri 'none'; frame-ancestors 'none'; script-src 'self'; connect-src 'self'")
        if destination:
            self.send_header("Location", destination)
        self.end_headers()
        self.wfile.write(data)

    def send_error(self, code, message=None, explain=None):
        # Do not reflect untrusted request contents in error pages.
        self.repondre(code)

    def do_GET(self):
        if self.headers.get_all("Host") != [f"{HOTE}:{PORT}"]:
            return self.repondre(HTTPStatus.BAD_REQUEST)
        try:
            url = urlsplit(self.path)
        except ValueError:
            return self.repondre(HTTPStatus.BAD_REQUEST)
        if url.path == "/style.css":
            return self.repondre(HTTPStatus.OK, STYLE, "text/css; charset=utf-8")
        if url.path in ("/enquetes.png", "/favicon.ico"):
            return self.repondre(HTTPStatus.OK, ICONE, "image/png")
        if url.path == "/enquetes.webmanifest":
            return self.repondre(HTTPStatus.OK, MANIFESTE, "application/manifest+json")
        if not self.server.operation.acquire(timeout=2):
            return self.repondre(HTTPStatus.SERVICE_UNAVAILABLE)
        try:
            return self.get_view(url)
        finally:
            self.server.operation.release()

    def get_view(self, url):
        ctx = self.server.context
        ctx.refresh()
        if url.path == "/workspace/status":
            tokens = self.headers.get_all("X-Workspace-Token") or []
            if not ctx.vault or len(tokens) != 1 or not ctx.matches(tokens[0]):
                return self.metadata_response(HTTPStatus.FORBIDDEN, {"error": "Contexte fermé."})
            return self.metadata_response(HTTPStatus.OK, {"active": True})
        if url.path == "/workspace.js":
            if not ctx.vault:
                return self.repondre(HTTPStatus.FORBIDDEN)
            return self.repondre(HTTPStatus.OK, WORKSPACE_JS, "text/javascript; charset=utf-8")
        if url.path == "/metadata.js":
            if not ctx.vault:
                return self.repondre(HTTPStatus.FORBIDDEN)
            return self.repondre(HTTPStatus.OK, METADATA_JS, "text/javascript; charset=utf-8")
        if url.path in ("/metadata", "/enquete") and not ctx.vault:
            return self.repondre(HTTPStatus.SEE_OTHER, destination=ctx.route)
        if url.path == "/coffre":
            return self.repondre(HTTPStatus.SEE_OTHER, destination=ctx.route)
        if url.path in ("/", "/wiki") and ctx.vault:
            return self.repondre(HTTPStatus.SEE_OTHER, destination=ctx.route)
        if url.path == "/metadata":
            contenu = METADATA.format(csrf=CSRF)
            onglet = "metadata"
        elif url.path == "/enquete":
            contenu, onglet = workspace.dashboard(ctx), "enquete"
        elif url.path == "/wiki":
            contenu, onglet = WIKI, "wiki"
        elif url.path == "/":
            try:
                contenu = self.server.vaults.contenu(CSRF, context=ctx.token)
            except (OSError, subprocess.SubprocessError, ValueError):
                return self.repondre(HTTPStatus.SERVICE_UNAVAILABLE,
                                     page('<p role="alert">Le gestionnaire de coffres est indisponible.</p>'))
            onglet = "coffres"
        else:
            return self.repondre(HTTPStatus.NOT_FOUND)
        try:
            resultat = parse_qs(url.query, max_num_fields=4).get("resultat", [""])[0]
        except ValueError:
            return self.repondre(HTTPStatus.BAD_REQUEST)
        notice = f'<p role="status" class="notice">{MESSAGES[resultat]}</p>' if resultat in MESSAGES else ""
        return self.repondre(HTTPStatus.OK, page(contenu, notice, onglet, self.server.demonstration, ctx))

    def metadata_response(self, status, payload):
        data = json.dumps(payload, ensure_ascii=True, allow_nan=False).encode("utf-8")
        return self.repondre(status, data, "application/json; charset=utf-8")

    def current_workspace(self, token):
        # Caller holds operation lock. The actual vault mount and context are rechecked.
        ctx = self.server.context
        ctx.refresh()
        return bool(ctx.vault and ctx.matches(token))

    def post_metadata(self):
        token = self.headers.get_all("X-CSRF-Token") or []
        contexts = self.headers.get_all("X-Workspace-Token") or []
        if (len(token) != 1 or not hmac.compare_digest(token[0].encode(), CSRF.encode())
                or len(contexts) != 1):
            return self.metadata_response(HTTPStatus.FORBIDDEN, {"error": "Contexte ou jeton invalide."})
        types = self.headers.get_all("Content-Type") or []
        lengths = self.headers.get_all("Content-Length") or []
        if self.headers.get_all("Transfer-Encoding") or len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,10}", lengths[0]):
            return self.metadata_response(HTTPStatus.BAD_REQUEST, {"error": "Requête invalide."})
        if types != ["application/octet-stream"]:
            return self.metadata_response(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "Type de contenu invalide."})
        length = int(lengths[0])
        if not self.server.operation.acquire(timeout=2):
            return self.metadata_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Contexte occupé."})
        try:
            if not self.current_workspace(contexts[0]):
                return self.metadata_response(HTTPStatus.FORBIDDEN, {"error": "Ouvre une enquête dans un coffre déverrouillé."})
            if not 0 < length <= metadata.MAX_INPUT:
                return self.metadata_response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "Fichier vide ou supérieur à 32 Mio."})
            if not self.server.metadata_slot.acquire(blocking=False):
                return self.metadata_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Une analyse est déjà en cours."})
        finally:
            self.server.operation.release()
        try:
            result = metadata.receive_and_analyze(self.rfile, length, os.environ.get("XDG_RUNTIME_DIR", ""), self.request.settimeout)
            if not self.server.operation.acquire(timeout=2):
                return self.metadata_response(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Contexte occupé, résultat écarté."})
            try:
                if not self.current_workspace(contexts[0]):
                    return self.metadata_response(HTTPStatus.FORBIDDEN, {"error": "Enquête fermée, résultat écarté."})
                return self.metadata_response(HTTPStatus.OK, result)
            finally:
                self.server.operation.release()
        except metadata.MetadataError as error:
            return self.metadata_response(error.status, {"error": str(error)})
        except (OSError, ValueError, RecursionError):
            return self.metadata_response(HTTPStatus.UNPROCESSABLE_ENTITY, {"error": "Analyse impossible."})
        finally:
            self.server.metadata_slot.release()

    def do_POST(self):
        if (self.headers.get_all("Host") != [f"{HOTE}:{PORT}"]
                or self.headers.get_all("Origin") != [ORIGINE]
                or self.path not in ("/coffres", "/navigation", "/metadata")):
            return self.repondre(HTTPStatus.FORBIDDEN)
        if self.path == "/metadata":
            return self.post_metadata()
        if self.headers.get_all("Transfer-Encoding"):
            return self.repondre(HTTPStatus.BAD_REQUEST)
        types = self.headers.get_all("Content-Type") or []
        if len(types) != 1 or self.headers.get_content_type() != "application/x-www-form-urlencoded":
            return self.repondre(HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
        lengths = self.headers.get_all("Content-Length") or []
        if len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,10}", lengths[0]):
            return self.repondre(HTTPStatus.BAD_REQUEST)
        longueur = int(lengths[0])
        if not 0 < longueur <= 32000:
            return self.repondre(HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
        try:
            body = self.rfile.read(longueur)
            if len(body) != longueur:
                return self.repondre(HTTPStatus.BAD_REQUEST)
            champs = parse_qs(body.decode("utf-8"), max_num_fields=6,
                              errors="strict", keep_blank_values=True, strict_parsing=True)
            allowed = ({"csrf", "id", "operation", "context"} if self.path == "/navigation"
                       else {"csrf", "id", "operation", "phrase", "confirmation"})
            if not set(champs) <= allowed:
                return self.repondre(HTTPStatus.BAD_REQUEST)
            jeton, = champs["csrf"]
            identifiant, = champs["id"]
            operation, = champs["operation"]
            phrase, = champs.get("phrase", [""])
            confirmation, = champs.get("confirmation", [""])
            context_token, = champs.get("context", [""])
            if not hmac.compare_digest(jeton.encode(), CSRF.encode()):
                return self.repondre(HTTPStatus.FORBIDDEN)
            if self.path == "/coffres" and operation not in coffres.OPERATIONS:
                return self.repondre(HTTPStatus.BAD_REQUEST)
        except (KeyError, ValueError):
            return self.repondre(HTTPStatus.BAD_REQUEST)
        if not self.server.operation.acquire(timeout=2):
            return self.repondre(HTTPStatus.SERVICE_UNAVAILABLE,
                                 page('<p role="alert">Une opération est déjà en cours. Réessaye.</p>'))
        try:
            ctx = self.server.context
            ctx.refresh()
            if self.path == "/navigation":
                if not ctx.matches(context_token):
                    return self.repondre(HTTPStatus.FORBIDDEN)
                try:
                    resultat = ctx.action(operation, identifiant)
                except (workspace.AccessError, OSError, subprocess.SubprocessError, ValueError, KeyError):
                    resultat = "contexte-invalide"
                destination = ctx.route
                if resultat:
                    destination += "?resultat=" + resultat
            else:
                if ctx.vault:
                    return self.repondre(HTTPStatus.FORBIDDEN)
                resultat = self.server.vaults.agir(operation, identifiant, phrase, confirmation)
                if operation == "ouvrir" and resultat == "ouvert":
                    try:
                        ctx.enter(identifiant)
                        destination = "/enquete"
                    except (workspace.AccessError, OSError, subprocess.SubprocessError, ValueError, KeyError):
                        destination = "/?resultat=ouvert-contexte-invalide"
                else:
                    destination = "/?resultat=" + resultat
            return self.repondre(HTTPStatus.SEE_OTHER, destination=destination)
        finally:
            self.server.operation.release()


def main(demonstration=False):
    global PORT, ORIGINE
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(TLS / "serveur.crt", TLS / "serveur.key")
    context.load_verify_locations(TLS / "clients-ca.crt")
    context.verify_mode = ssl.CERT_REQUIRED
    with ServeurLocal((HOTE, PORT), Gestionnaire, demonstration=demonstration) as serveur:
        PORT = serveur.server_port
        ORIGINE = f"https://{HOTE}:{PORT}"
        serveur.socket = context.wrap_socket(serveur.socket, server_side=True,
                                            do_handshake_on_connect=False)
        print("Interface Enquêtes active sur " + ORIGINE, flush=True)
        serveur.serve_forever()


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--demo"]):
        raise SystemExit("Option attendue : --demo")
    main(demonstration=sys.argv[1:] == ["--demo"])
