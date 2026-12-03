"""One investigation per vault; state and mount verification tests."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/web"))
import workspace
from demo import DemoVaults


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.vaults = DemoVaults()
        self.ctx = workspace.Context(self.vaults, True)

    def test_one_vault_one_investigation(self):
        self.vaults.agir("creer", "AUTRE", "demo", "demo")
        self.vaults.agir("ouvrir", "AUTRE", "demo")
        self.ctx.enter("AUTRE")
        self.assertEqual(self.ctx.route, "/enquete")
        self.assertEqual(self.ctx.vault, "AUTRE")
        self.assertTrue(self.ctx.refresh())
        with self.assertRaises(workspace.AccessError):
            self.ctx.action("creer-enquete", "CAS")
        with self.assertRaises(workspace.AccessError):
            self.ctx.action("entrer-enquete", "COFFRE_TEMOIN")
        self.ctx.action("quitter-enquete", "")
        self.assertEqual(self.ctx.route, "/")
        self.assertEqual(self.vaults.liste()["AUTRE"], "déverrouillé")
        self.vaults.agir("ouvrir", "COFFRE_TEMOIN", "demo")
        self.ctx.action("entrer-enquete", "COFFRE_TEMOIN")
        self.assertEqual(self.ctx.vault, "COFFRE_TEMOIN")

    def test_mount_loss_revokes(self):
        self.vaults.agir("ouvrir", "COFFRE_TEMOIN", "demo")
        self.ctx.enter("COFFRE_TEMOIN")
        old = self.ctx.token
        self.vaults.agir("fermer", "COFFRE_TEMOIN", "")
        self.vaults.agir("ouvrir", "COFFRE_TEMOIN", "demo")
        self.assertFalse(self.ctx.refresh())
        self.assertIsNone(self.ctx.vault)
        self.assertFalse(self.ctx.matches(old))

    def test_lock_failure_still_revokes_context(self):
        self.vaults.agir("ouvrir", "COFFRE_TEMOIN", "demo")
        self.ctx.enter("COFFRE_TEMOIN")
        old = self.ctx.token
        with patch.object(self.vaults, "agir", return_value="echec-fermeture"):
            self.assertEqual(self.ctx.action("verrouiller", ""), "echec-fermeture")
        self.assertEqual(self.ctx.route, "/")
        self.assertFalse(self.ctx.matches(old))

    def test_plaintext_mountpoint_is_never_used(self):
        with tempfile.TemporaryDirectory() as runtime:
            base = Path(runtime) / "enquetes"
            base.mkdir(mode=0o700)
            point = base / "COFFRE_TEMOIN"
            point.mkdir(mode=0o700)
            self.vaults.agir("ouvrir", "COFFRE_TEMOIN", "demo")
            with patch.dict(os.environ, {"XDG_RUNTIME_DIR": runtime}):
                with self.assertRaises(workspace.AccessError):
                    workspace.MountedVault(self.vaults).identity("COFFRE_TEMOIN")
            self.assertEqual(list(point.iterdir()), [])

    def test_symlink_mountpoint_is_never_followed(self):
        with tempfile.TemporaryDirectory() as runtime:
            base = Path(runtime) / "enquetes"
            base.mkdir(mode=0o700)
            target = Path(runtime) / "private"
            target.mkdir(mode=0o700)
            (base / "COFFRE_TEMOIN").symlink_to(target, target_is_directory=True)
            self.vaults.agir("ouvrir", "COFFRE_TEMOIN", "demo")
            with patch.dict(os.environ, {"XDG_RUNTIME_DIR": runtime}):
                with self.assertRaises(OSError):
                    workspace.MountedVault(self.vaults).identity("COFFRE_TEMOIN")
            self.assertEqual(list(target.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
