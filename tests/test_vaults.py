"""Tests unitaires : aucun vrai coffre n'est ouvert."""
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/web"))
import coffres


class CoffresTests(unittest.TestCase):
    def test_identifiant_invalide(self):
        for identifiant in ("../escape", "-option", "a/b", "", "a" * 65):
            with self.subTest(identifiant=identifiant), patch.object(coffres.subprocess, "run") as run:
                self.assertEqual(coffres.agir("creer", identifiant, "fixture", "fixture"), "invalide")
                run.assert_not_called()

    def test_phrase_et_confirmation(self):
        with patch.object(coffres.subprocess, "run") as run:
            self.assertEqual(coffres.agir("creer", "TEMOIN", "a", "b"), "phrases-differentes")
            self.assertEqual(coffres.agir("ouvrir", "TEMOIN", "a\nb"), "invalide")
            self.assertEqual(coffres.agir("inconnue", "TEMOIN", ""), "invalide")
            run.assert_not_called()

    def test_phrase_sur_stdin(self):
        with patch.dict(os.environ, {"ENQUETES_PORTABLE": "1"}), patch.object(
            coffres.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)
        ) as run:
            self.assertEqual(coffres.agir("ouvrir", "TEMOIN", "fixture"), "ouvert")
            args, kwargs = run.call_args
            self.assertEqual(args[0], [str(coffres.CLI), "open", "TEMOIN"])
            self.assertEqual(kwargs["input"], b"fixture\n")
            self.assertNotIn("fixture", args[0])
            self.assertFalse(kwargs.get("shell", False))
            self.assertEqual(kwargs["timeout"], 45)

    def test_echappement_html(self):
        with patch.object(coffres, "liste", return_value={"<script>": "verrouillé"}):
            html = coffres.contenu("jeton-fixture")
            self.assertIn("&lt;script&gt;", html)
            self.assertNotIn("<script>", html)

    def test_fermeture(self):
        with patch.object(coffres.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run:
            self.assertEqual(coffres.agir("fermer", "TEMOIN", ""), "ferme")
            self.assertEqual(run.call_args.kwargs["input"], b"")


if __name__ == "__main__":
    unittest.main()
