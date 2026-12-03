"""Volatile UI fixture. No access to vault files or encryption commands."""
import coffres


class DemoVaults:
    """A deliberate simulation, never a storage or authentication backend."""

    def __init__(self):
        self.vaults = {"COFFRE_TEMOIN": "verrouillé"}
        self.generations = {"COFFRE_TEMOIN": 0}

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
            self.generations[identifiant] = 0
            return "cree"
        if identifiant not in self.vaults:
            return "invalide"
        state = "déverrouillé" if operation == "ouvrir" else "verrouillé"
        if self.vaults[identifiant] != state:
            self.generations[identifiant] += 1
        self.vaults[identifiant] = state
        return "ouvert" if operation == "ouvrir" else "ferme"

    def liste(self):
        return dict(self.vaults)

    def contenu(self, csrf, context=None):
        return coffres.contenu(csrf, dossiers=dict(self.vaults), demonstration=True, context=context)
