"""Volatile UI fixture. No access to vault files or encryption commands."""
import coffres


class DemoVaults:
    """A deliberate simulation, never a storage or authentication backend."""

    def __init__(self):
        self.vaults = {"COFFRE_TEMOIN": "verrouillé"}

    def agir(self, operation, identifiant, phrase, confirmation=""):
        if operation not in coffres.OPERATIONS or not coffres.IDENTIFIANT.fullmatch(identifiant):
            return "invalide"
        if operation != "fermer" and phrase != "demo":
            return "phrase-demo"
        if operation == "creer":
            if phrase != confirmation:
                return "phrases-differentes"
            if identifiant in self.vaults:
                return "existe"
            if len(self.vaults) >= 20:
                return "limite-demo"
            self.vaults[identifiant] = "verrouillé"
            return "cree"
        if identifiant not in self.vaults:
            return "invalide"
        self.vaults[identifiant] = "déverrouillé" if operation == "ouvrir" else "verrouillé"
        return "ouvert" if operation == "ouvrir" else "ferme"

    def contenu(self, csrf):
        return coffres.contenu(csrf, dossiers=dict(self.vaults), demonstration=True)
