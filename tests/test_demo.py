"""Graphical demo uses the shared HTML renderer, not real vault operations."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/web"))
import coffres
from demo import DemoVaults


class DemoTests(unittest.TestCase):
    def setUp(self):
        self.fixture = DemoVaults()
        self.io = patch.object(coffres.subprocess, "run",
                               side_effect=AssertionError("Demo must not invoke CLI"))
        self.io.start()
        self.addCleanup(self.io.stop)

    def test_create_open_close(self):
        self.assertIn("COFFRE_TEMOIN", self.fixture.contenu("fixture"))
        self.assertEqual(self.fixture.agir("creer", "ESSAI", "demo", "demo"), "cree")
        self.assertEqual(self.fixture.agir("ouvrir", "ESSAI", "demo"), "ouvert")
        html = self.fixture.contenu("fixture")
        self.assertIn("Déverrouillé", html)
        self.assertIn("Aucun montage réel", html)
        self.assertEqual(self.fixture.agir("fermer", "ESSAI", ""), "ferme")
        self.assertNotIn("Aucun montage réel", self.fixture.contenu("fixture"))

    def test_no_real_password(self):
        self.assertEqual(self.fixture.agir("ouvrir", "COFFRE_TEMOIN", "other"), "phrase-demo")
        self.assertEqual(self.fixture.agir("creer", "X", "demo", "wrong"), "phrases-differentes")
        self.assertEqual(self.fixture.agir("creer", "../X", "demo", "demo"), "invalide")
        self.assertEqual(self.fixture.agir("creer", "COFFRE_TEMOIN", "demo", "demo"), "existe")
        self.assertEqual(self.fixture.agir("fermer", "ABSENT", ""), "invalide")

    def test_volatile_and_bounded(self):
        for i in range(19):
            self.assertEqual(self.fixture.agir("creer", "TEST_" + str(i), "demo", "demo"), "cree")
        self.assertEqual(self.fixture.agir("creer", "OVER_LIMIT", "demo", "demo"), "limite-demo")
        self.assertEqual(DemoVaults().vaults, {"COFFRE_TEMOIN": "verrouillé"})


if __name__ == "__main__":
    unittest.main()
