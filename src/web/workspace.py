"""One vault is one investigation. No migration of pre-existing vault contents."""
import contextlib
import hmac
from html import escape
import os
from pathlib import Path
import secrets
import stat
import subprocess

from coffres import IDENTIFIANT

DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC


class AccessError(Exception):
    pass


def identifier(value):
    if not isinstance(value, str) or not IDENTIFIANT.fullmatch(value):
        raise AccessError("Identifiant invalide.")
    return value


def private_dir(fd, device=None):
    info = os.fstat(fd)
    if (info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700
            or (device is not None and info.st_dev != device)):
        raise AccessError("Répertoire privé attendu.")
    return info


class MountedVault:
    """Verify the actual private gocryptfs mount without writing to it."""

    def __init__(self, vaults):
        self.vaults = vaults

    def identity(self, vault):
        identifier(vault)
        if self.vaults.liste().get(vault) != "déverrouillé":
            raise AccessError("Coffre verrouillé ou indisponible.")
        runtime = Path(os.environ["XDG_RUNTIME_DIR"])
        if not runtime.is_absolute():
            raise AccessError("Répertoire de session invalide.")
        with contextlib.ExitStack() as stack:
            def opened(path, parent=None):
                fd = os.open(path, DIR_FLAGS, dir_fd=parent)
                stack.callback(os.close, fd)
                return fd

            runtime_fd = opened(runtime)
            private_dir(runtime_fd)
            base = opened("enquetes", runtime_fd)
            base_info = private_dir(base)
            mount = opened(vault, base)
            mounted = private_dir(mount)
            path = runtime / "enquetes" / vault
            actual = os.stat(path, follow_symlinks=False)
            check = subprocess.run(
                ["findmnt", "-nr", "-M", str(path), "-o", "FSTYPE,SOURCE"],
                capture_output=True, text=True, timeout=3, check=False)
            if (mounted.st_dev == base_info.st_dev or check.returncode
                    or check.stdout.strip() != "fuse.gocryptfs enquetes:" + vault
                    or (actual.st_dev, actual.st_ino) != (mounted.st_dev, mounted.st_ino)):
                raise AccessError("Montage chiffré attendu.")
            info = Path(f"/proc/self/fdinfo/{mount}").read_text()
            mount_id = next((line.split()[1] for line in info.splitlines()
                             if line.startswith("mnt_id:")), None)
            if mount_id is None:
                raise AccessError("Identité du montage indisponible.")
            return mounted.st_dev, mount_id


class MemoryVault:
    """Synthetic identity of the unlocked demo vault."""

    def __init__(self, vaults):
        self.vaults = vaults

    def identity(self, vault):
        identifier(vault)
        if self.vaults.liste().get(vault) != "déverrouillé":
            raise AccessError("Coffre verrouillé ou indisponible.")
        return vault, self.vaults.generations[vault]


class Context:
    """One active investigation per application process; caller holds its lock."""

    def __init__(self, vaults, demonstration=False):
        self.vaults = vaults
        self.store = MemoryVault(vaults) if demonstration else MountedVault(vaults)
        self.clear()

    def clear(self):
        self.vault = None
        self.mount_id = None
        self.token = secrets.token_urlsafe(32)

    @property
    def route(self):
        return "/enquete" if self.vault else "/"

    def enter(self, vault):
        if self.vault is not None:
            raise AccessError("Une enquête est déjà ouverte.")
        identity = self.store.identity(identifier(vault))
        self.vault = vault
        self.mount_id = identity
        self.token = secrets.token_urlsafe(32)

    def refresh(self):
        if self.vault is None:
            return False
        try:
            identity = self.store.identity(self.vault)
        except (AccessError, OSError, subprocess.SubprocessError, ValueError, KeyError):
            self.clear()
            return False
        if self.mount_id != identity:
            self.clear()
            return False
        return True

    def matches(self, token):
        return isinstance(token, str) and hmac.compare_digest(token.encode(), self.token.encode())

    def action(self, action, target):
        token = self.token
        self.refresh()
        if self.token != token:
            raise AccessError("Contexte fermé.")
        if action == "entrer-enquete" and self.vault is None:
            self.enter(target)
        elif action == "quitter-enquete" and self.vault and not target:
            self.clear()
        elif action == "verrouiller" and self.vault and not target:
            vault = self.vault
            # Revoke access even if a busy mount prevents unmounting.
            self.clear()
            return self.vaults.agir("fermer", vault, "")
        else:
            raise AccessError("Action incompatible avec le contexte actif.")
        return ""


def action_form(csrf, token, action, label, target="", *, secondary=True, form_id=""):
    css = ' class="secondaire"' if secondary else ""
    form_id = f' id="{escape(form_id)}"' if form_id else ""
    return (f'<form method="post" action="/navigation"{form_id}>'
            f'<input type="hidden" name="csrf" value="{escape(csrf)}">'
            f'<input type="hidden" name="context" value="{escape(token)}">'
            f'<input type="hidden" name="id" value="{escape(target)}">'
            f'<button name="operation" value="{escape(action)}"{css}>{escape(label)}</button></form>')


def dashboard(ctx):
    return (f'<section class="fiche"><h2>{escape(ctx.vault)}</h2>'
            '<p>Cette enquête correspond à ton coffre déverrouillé. '
            'Sélectionne un module dans la navigation de gauche.</p></section>'
            '<div class="dashboard-grid"><a class="tool-card" href="/metadata">'
            '<span class="eyebrow">OUTIL DISPONIBLE</span><strong>Métadonnées</strong>'
            '<span>ExifTool · Lecture seule · Analyse locale</span></a>'
            '<div class="tool-card planned"><span class="eyebrow">À VENIR</span>'
            '<strong>Sources et preuves</strong><span>Inventaire et traçabilité</span></div>'
            '<div class="tool-card planned"><span class="eyebrow">À VENIR</span>'
            '<strong>Chronologie</strong><span>Organisation des événements</span></div></div>'
            '<p class="notice">Les résultats de métadonnées ne sont pas encore enregistrés automatiquement dans l’enquête. '
            'Les autres modules sont des éléments de navigation prévus, non des fonctions disponibles.</p>')


def sidebar(onglet):
    def link(path, label, active):
        current = ' aria-current="page"' if active else ""
        return f'<a href="{path}"{current}>{label}</a>'

    def planned(label):
        return f'<span class="planned-link" aria-disabled="true">{escape(label)} <small>À venir</small></span>'

    return ('<aside class="workspace-sidebar"><nav aria-label="Navigation de l’enquête">'
            '<h2>INVESTIGATION</h2>' + link("/enquete", "Tableau de bord", onglet == "enquete")
            + "".join(planned(t) for t in ("Dossiers", "Sources et preuves", "Chronologie", "Entités", "Notes", "Tâches / hypothèses"))
            + '<h2>OUTILS</h2>' + link("/metadata", "Métadonnées", onglet == "metadata")
            + "".join(planned(t) for t in ("Recherche d’images", "DNS / Domaines", "Cartographie", "Référentiel juridique"))
            + "</nav></aside>")
