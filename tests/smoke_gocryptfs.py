#!/usr/bin/env python3
"""Optional integration smoke test with real gocryptfs and synthetic data."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gocryptfs", required=True, type=Path,
                        help="Explicit path to a trusted installed gocryptfs executable")
    args = parser.parse_args()
    engine = args.gocryptfs.resolve(strict=True)
    if os.getuid() == 0 or not engine.is_file() or not os.access(engine, os.X_OK):
        parser.error("Use an unprivileged user and an executable gocryptfs")
    runtime = Path(os.environ["XDG_RUNTIME_DIR"])
    if not runtime.is_absolute() or runtime.stat().st_uid != os.getuid():
        parser.error("A private user runtime directory is required")
    os.umask(0o077)
    cli = Path(__file__).resolve().parents[1] / "src/enquetes"
    work = Path(tempfile.mkdtemp(prefix="iozo-workbench-vault-test-", dir=runtime))
    home, run = work / "home", work / "runtime"
    (home / "Investigations").mkdir(mode=0o700, parents=True)
    run.mkdir(mode=0o700)
    env = dict(os.environ, HOME=str(home), XDG_RUNTIME_DIR=str(run),
               ENQUETES_GOCRYPTFS=str(engine), ENQUETES_PORTABLE="1")
    point = run / "enquetes/TEMOIN"
    phrase = b"IOZO synthetic fixture only\n"
    data = b"IOZO TEST DATA - NOT A REAL INVESTIGATION\n"

    def command(*params, password=False):
        # The daemon may retain inherited descriptors; do not capture PIPEs.
        with tempfile.TemporaryFile(dir=work) as out, tempfile.TemporaryFile(dir=work) as err:
            result = subprocess.run([str(cli), *params], env=env,
                                    input=phrase if password else b"",
                                    stdout=out, stderr=err, timeout=25)
            out.seek(0)
            err.seek(0)
            if result.returncode:
                raise RuntimeError(f"{params[0]}: exit {result.returncode}: "
                                   + err.read(400).decode(errors="replace"))
            return out.read().decode()

    def mounted():
        return subprocess.run(["findmnt", "-nr", "-M", str(point)],
                              stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL).returncode == 0

    try:
        command("create", "TEMOIN", password=True)
        if "TEMOIN\tverrouillé" not in command("list"):
            raise RuntimeError("New vault is not locked")
        print("OK: synthetic vault created and locked", flush=True)
        command("open", "TEMOIN", password=True)
        if not mounted() or "TEMOIN\tdéverrouillé" not in command("list"):
            raise RuntimeError("Vault not mounted")
        (point / "fixture.txt").write_bytes(data)
        print("OK: mounted; synthetic data written", flush=True)
        command("close", "TEMOIN")
        if mounted():
            raise RuntimeError("Vault still mounted")
        print("OK: locked and unmounted", flush=True)
        command("open", "TEMOIN", password=True)
        if (point / "fixture.txt").read_bytes() != data:
            raise RuntimeError("Data mismatch after reopening")
        command("close", "TEMOIN")
        if mounted():
            raise RuntimeError("Vault still mounted after final close")
        print("OK: data recovered after reopening, vault locked", flush=True)
    finally:
        if mounted():
            subprocess.run([str(cli), "close", "TEMOIN"], env=env, input=b"",
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=15)
        if mounted():
            raise RuntimeError(f"Test mount still active; refusing deletion: {work}")
        shutil.rmtree(work)
        print("Temporary test data removed.", flush=True)


if __name__ == "__main__":
    main()
