#!/usr/bin/env python3
"""Verify a Firefox release archive against Mozilla's signed SHA512 manifest."""

import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile

SIGNER = "14F26682D0916CDD81E37B6D61B7B526D98F0353"
KEY_URL = "https://archive.mozilla.org/pub/firefox/nightly/latest-mozilla-central/KEY"


def verify_digest(archive, manifest, version):
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,2}", version):
        raise ValueError("Version Firefox invalide")
    expected = f"linux-x86_64/fr/firefox-{version}.tar.xz"
    with manifest.open(encoding="utf-8") as source:
        entries = [fields[0] for line in source if len(fields := line.split()) == 2
                   and fields[1] == expected]
    if len(entries) != 1 or not re.fullmatch(r"[a-fA-F0-9]{128}", entries[0]):
        raise ValueError("Entrée SHA512 Firefox manquante, dupliquée ou invalide")
    sha = hashlib.sha512()
    with archive.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            sha.update(chunk)
    if sha.hexdigest() != entries[0].lower():
        raise ValueError("Somme SHA512 Firefox incorrecte")


def verify_release(archive, signature, manifest, version):
    """The supplied manifest must be signed by the pinned Mozilla primary key."""
    with tempfile.TemporaryDirectory(prefix="iozo-gpg-") as directory:
        work = Path(directory)
        home = work / "gnupg"
        home.mkdir(mode=0o700)
        key = work / "mozilla-public.key"
        subprocess.run(["curl", "-qfsSL", "--proto", "=https", "--proto-redir", "=https",
                        "--retry", "1", "--max-time", "30", "-o", str(key), KEY_URL], check=True)
        gpg = ["gpg", "--no-options", "--homedir", str(home), "--batch", "--no-tty"]
        subprocess.run([*gpg, "--quiet", "--import", str(key)], check=True)
        status = subprocess.check_output([
            *gpg, "--no-auto-key-retrieve", "--assert-signer", SIGNER,
            "--status-fd", "1", "--verify", str(signature), str(manifest),
        ], timeout=30)
        if not any(line.startswith(b"[GNUPG:] VALIDSIG ") for line in status.splitlines()):
            raise ValueError("Signature OpenPGP Firefox non validée")
        verify_digest(archive, manifest, version)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("signature", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("version")
    args = parser.parse_args()
    verify_release(args.archive.resolve(strict=True), args.signature.resolve(strict=True),
                   args.manifest.resolve(strict=True), args.version)
    print("Signature Mozilla et SHA512 de l'archive Firefox vérifiées.")


if __name__ == "__main__":
    main()
