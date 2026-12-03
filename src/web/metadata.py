"""Local read-only ExifTool adapter, with bounded input and isolated execution."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import time

MAX_INPUT = 32 * 1024 * 1024
MAX_OUTPUT = 4 * 1024 * 1024
MAX_TAGS = 3000
TOOL_PATH = "/usr/bin:/usr/bin/vendor_perl:/usr/local/bin"


class MetadataError(Exception):
    def __init__(self, message, status=422):
        super().__init__(message)
        self.status = status


def tools():
    found = {name: shutil.which(name, path=TOOL_PATH)
             for name in ("bwrap", "prlimit", "exiftool")}
    if not all(found.values()):
        raise MetadataError("ExifTool, Bubblewrap et prlimit doivent être installés.", 503)
    return found


def sandbox_command(input_file, binaries):
    paths = []
    for path in ("/bin", "/lib", "/lib64"):
        if Path(path).is_symlink():
            paths += ["--symlink", os.readlink(path), path]
        elif Path(path).is_dir():
            paths += ["--ro-bind", path, path]
    return [
        binaries["prlimit"], "--as=536870912", "--cpu=8", f"--fsize={MAX_OUTPUT}",
        "--nofile=64", "--core=0", "--", binaries["bwrap"],
        "--unshare-all", "--die-with-parent", "--new-session", "--cap-drop", "ALL",
        "--clearenv", "--ro-bind", "/usr", "/usr", *paths,
        "--ro-bind-try", "/etc/ld.so.cache", "/etc/ld.so.cache",
        "--dev", "/dev", "--dir", "/tmp", "--dir", "/home/iozo",
        "--setenv", "HOME", "/home/iozo", "--setenv", "PATH", "/usr/bin:/bin",
        "--setenv", "LANG", "C.UTF-8", "--ro-bind", str(input_file), "/input/file",
        "--remount-ro", "/", "--chdir", "/input", "--", binaries["exiftool"], "-config", "",
        "-j", "-G1:4", "-a", "-s", "-struct", "-x", "System:all", "--", "/input/file",
    ]


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def decode_output(raw):
    try:
        records = json.loads(raw, object_pairs_hook=unique_pairs,
                             parse_int=lambda value: str(value) if abs(int(value)) > 9007199254740991 else int(value))
        if not isinstance(records, list) or len(records) != 1 or not isinstance(records[0], dict):
            raise ValueError("Unexpected output")
        tags = {key: value for key, value in records[0].items()
                if key != "SourceFile" and key.split(":", 1)[0] != "System"}
        if not tags or len(tags) > MAX_TAGS or any(key.rsplit(":", 1)[-1] == "Error" for key in tags):
            raise ValueError("No usable metadata")
        json.dumps(tags, allow_nan=False)
        return tags
    except (ValueError, RecursionError, UnicodeError) as error:
        raise MetadataError("Métadonnées indisponibles ou volume de résultats excessif.") from error


def receive_and_analyze(stream, length, runtime, set_timeout):
    if not 0 < length <= MAX_INPUT:
        raise MetadataError("Fichier vide ou supérieur à 32 Mio.", 413)
    binaries = tools()
    runtime = Path(runtime)
    if (not runtime.is_absolute() or runtime.is_symlink() or not runtime.is_dir()
            or runtime.stat().st_uid != os.getuid()
            or stat.S_IMODE(runtime.stat().st_mode) != 0o700):
        raise MetadataError("Répertoire temporaire privé indisponible.", 503)
    with tempfile.TemporaryDirectory(prefix="iozo-metadata-", dir=runtime) as directory:
        work = Path(directory)
        input_file = work / "file"
        digest = hashlib.sha256()
        remaining = length
        deadline = time.monotonic() + 30
        try:
            with input_file.open("xb") as target:
                while remaining:
                    duration = deadline - time.monotonic()
                    if duration <= 0:
                        raise TimeoutError
                    set_timeout(min(10, duration))
                    chunk = stream.read1(min(65536, remaining))
                    if not chunk:
                        raise MetadataError("Envoi interrompu.", 400)
                    target.write(chunk)
                    digest.update(chunk)
                    remaining -= len(chunk)
        except TimeoutError as error:
            raise MetadataError("Délai de réception dépassé.", 408) from error
        finally:
            set_timeout(10)
        input_file.chmod(0o400)
        with tempfile.TemporaryFile(dir=work) as output:
            try:
                result = subprocess.run(sandbox_command(input_file, binaries),
                                        stdin=subprocess.DEVNULL, stdout=output,
                                        stderr=subprocess.DEVNULL, timeout=12, check=False)
            except subprocess.TimeoutExpired as error:
                raise MetadataError("Temps d'analyse dépassé.") from error
            except OSError as error:
                raise MetadataError("Analyse isolée indisponible.", 503) from error
            if result.returncode:
                raise MetadataError("Analyse impossible : format non reconnu, erreur ou limite atteinte.")
            output.seek(0)
            raw = output.read(MAX_OUTPUT + 1)
        if len(raw) > MAX_OUTPUT:
            raise MetadataError("Volume de résultats excessif.")
        return {"sha256": digest.hexdigest(), "size": length, "tags": decode_output(raw)}
