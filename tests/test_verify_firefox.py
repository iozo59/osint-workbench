"""Checks of the portable manifest parser with synthetic archives only."""
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packaging/portable"))
from verify_firefox import verify_digest


class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="iozo-manifest-test-")
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.archive = root / "archive"
        self.manifest = root / "SHA512SUMS"
        self.archive.write_bytes(b"synthetic archive only")
        self.digest = hashlib.sha512(self.archive.read_bytes()).hexdigest()
        self.line = self.digest + "  linux-x86_64/fr/firefox-160.0.1.tar.xz\n"

    def test_digest_matches(self):
        self.manifest.write_text(self.line)
        verify_digest(self.archive, self.manifest, "160.0.1")

    def test_tampered_archive(self):
        self.manifest.write_text(self.line)
        self.archive.write_bytes(b"modified")
        with self.assertRaises(ValueError):
            verify_digest(self.archive, self.manifest, "160.0.1")

    def test_ambiguous_manifest(self):
        self.manifest.write_text(self.line * 2)
        with self.assertRaises(ValueError):
            verify_digest(self.archive, self.manifest, "160.0.1")

    def test_wrong_path(self):
        self.manifest.write_text(self.line.replace("/fr/", "/en-US/"))
        with self.assertRaises(ValueError):
            verify_digest(self.archive, self.manifest, "160.0.1")

    def test_invalid_version(self):
        self.manifest.write_text(self.line)
        with self.assertRaises(ValueError):
            verify_digest(self.archive, self.manifest, "../")


if __name__ == "__main__":
    unittest.main()
