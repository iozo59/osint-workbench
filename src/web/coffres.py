"""Module Coffres. Le chiffrement et les montages sont gérés par la CLI."""
import os
import re
import subprocess
from html import escape
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "enquetes"
IDENTIFIANT = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")

OPERATIONS = {
    "creer": ("create", "cree", "echec-creation"),
    "ouvrir": ("open", "ouvert", "echec-ouverture"),
    "fermer": ("close", "ferme", "echec-fermeture"),
}

def liste():
    result = subprocess.run([CLI, "list"], capture_output=True, text=True,
                            check=True, timeout=5)
    return dict(ligne.split("\t", 1) for ligne in result.stdout.splitlines())


def agir(operation, identifiant, phrase, confirmation=""):
    if operation not in OPERATIONS or not IDENTIFIANT.fullmatch(identifiant):
        return "invalide"
    if operation != "fermer" and not (
        0 < len(phrase) <= 1000 and not any(c in phrase for c in "\r\n\0")
    ):
        return "invalide"
    if operation == "creer" and phrase != confirmation:
        return "phrases-differentes"
    action, succes, echec = OPERATIONS[operation]
    commande = [str(CLI), action, identifiant]
    if operation == "ouvrir" and os.environ.get("ENQUETES_PORTABLE") != "1":
        # Le montage doit vivre dans son propre scope, même si le web s'arrête.
        commande = ["/usr/bin/systemd-run", "--user", "--scope", "--quiet", *commande]
    entree = (phrase + "\n").encode("utf-8") if operation != "fermer" else b""
    try:
        resultat = subprocess.run(commande, input=entree, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, timeout=45)
    except (OSError, subprocess.TimeoutExpired):
        return "indisponible"
    if resultat.returncode:
        if operation == "creer" and os.path.lexists(Path.home() / "Investigations" / identifiant):
            return "existe"
        return echec
    return succes


def formulaire_creation(csrf):
    return rf"""<section class="creation" aria-labelledby="titre-creation">
<h2 id="titre-creation">Nouveau coffre d’enquête</h2>
<p id="aide-identifiant">Un coffre = une enquête. Identifiant de 64 caractères maximum : lettres sans accent, chiffres, tirets et tirets bas.</p>
<form method="post" action="/coffres">
<input type="hidden" name="csrf" value="{csrf}">
<label>Identifiant<input name="id" required maxlength="64" autocomplete="off"
    pattern="[A-Za-z0-9][A-Za-z0-9_\-]{{0,63}}" aria-describedby="aide-identifiant"></label>
<label>Phrase de passe<input type="password" name="phrase" required
    autocomplete="new-password" maxlength="1000"></label>
<label>Confirmer la phrase<input type="password" name="confirmation" required
    autocomplete="new-password" maxlength="1000"></label>
<button name="operation" value="creer">Créer le coffre</button>
</form></section>"""


def contenu(csrf, dossiers=None, demonstration=False, context=None):
    if dossiers is None:
        dossiers = liste()
    creation = formulaire_creation(csrf)
    if not dossiers:
        return creation + '<section class="vide"><h2>Aucun coffre</h2></section>'
    lignes = []
    for identifiant, statut in dossiers.items():
        nom = escape(identifiant)
        if statut == "verrouillé":
            etat, classe = "Verrouillé", ""
            formulaire = ('<label>Phrase de passe'
                          '<input type="password" name="phrase" required autocomplete="off" maxlength="1000">'
                          '</label><button name="operation" value="ouvrir">Déverrouiller et ouvrir</button>')
        elif statut == "déverrouillé":
            etat, classe = "Déverrouillé", "ouverte"
            formulaire = '<button class="secondaire" name="operation" value="fermer">Verrouiller</button>'
        else:
            etat, classe, formulaire = "Montage inconnu", "", ""
        if formulaire:
            formulaire = (f'<form method="post" action="/coffres">'
                           f'<input type="hidden" name="csrf" value="{csrf}">'
                           f'<input type="hidden" name="id" value="{nom}">'
                           f'{formulaire}</form>')
        if classe and context:
            from workspace import action_form
            formulaire = ('<div class="vault-actions">'
                          + action_form(csrf, context, "entrer-enquete", "Ouvrir l’enquête", identifiant, secondary=False)
                          + formulaire + '</div>')
        chemin = ""
        if classe:
            if demonstration:
                chemin = '<code>Aucun montage réel — simulation.</code>'
            else:
                chemin = f'<code>{escape(str(Path(os.environ["XDG_RUNTIME_DIR"]) / "enquetes" / identifiant))}</code>'
        lignes.append(f'<article class="coffre"><div><h2>{nom}</h2>'
                      f'<p class="statut {classe}">{etat}</p>{chemin}</div>{formulaire}</article>')
    return creation + '<section class="liste" aria-label="Coffres existants">' + "".join(lignes) + '</section>'
