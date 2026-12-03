"""ExifTool tests use generated files only."""
import binascii
import hashlib
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src/web"))
import metadata


def png_fixture():
    original = (ROOT / "src/web/enquetes.png").read_bytes()
    text = b"Comment\x00<em>IOZO synthetic metadata</em>"
    chunk = struct.pack("!I", len(text)) + b"tEXt" + text
    chunk += struct.pack("!I", binascii.crc32(b"tEXt" + text) & 0xffffffff)
    # IEND has length zero and occupies the last 12 bytes.
    return original[:-12] + chunk + original[-12:]


class MetadataTests(unittest.TestCase):
    def test_duplicates_and_structure(self):
        tags = metadata.decode_output(b'[{"SourceFile":"/input/file","System:Directory":"/input","IFD0:Software":"x","IFD0:Copy1:Software":"y","XMP:List":["a","b"]}]')
        self.assertEqual(tags, {"IFD0:Software": "x", "IFD0:Copy1:Software": "y", "XMP:List": ["a", "b"]})

    def test_large_integer_retained(self):
        tags = metadata.decode_output(b'[{"File:Serial":9007199254740993}]')
        self.assertEqual(tags["File:Serial"], "9007199254740993")

    def test_invalid_output(self):
        for raw in (b'{}', b'[]', b'[{"File:Error":"bad"}]',
                    b'[{"File:Tag":1,"File:Tag":2}]', b'[{"File:Tag":NaN}]'):
            with self.subTest(raw=raw), self.assertRaises(metadata.MetadataError):
                metadata.decode_output(raw)

    def test_size_limits(self):
        for length in (0, metadata.MAX_INPUT + 1):
            with patch.object(metadata, "tools") as tools, self.assertRaises(metadata.MetadataError) as error:
                metadata.receive_and_analyze(io.BytesIO(), length, "/invalid", lambda _: None)
            self.assertEqual(error.exception.status, 413)
            tools.assert_not_called()

    def test_unavailable_fails_closed(self):
        with patch.object(metadata.shutil, "which", return_value=None), self.assertRaises(metadata.MetadataError) as error:
            metadata.tools()
        self.assertEqual(error.exception.status, 503)

    def test_sandbox_arguments(self):
        paths = {x: "/usr/bin/" + x for x in ("bwrap", "prlimit", "exiftool")}
        args = metadata.sandbox_command(Path("/private/fixture"), paths)
        self.assertIn("--unshare-all", args)
        self.assertNotIn("--share-net", args)
        self.assertIn("--clearenv", args)
        self.assertEqual(args[-2:], ["--", "/input/file"])
        self.assertEqual(args[args.index("-config") + 1], "")
        self.assertIn("--as=536870912", args)
        self.assertNotIn("/home", args)

    @unittest.skipUnless(all(metadata.shutil.which(x, path=metadata.TOOL_PATH)
                             for x in ("exiftool", "bwrap", "prlimit")),
                         "System ExifTool, bwrap and prlimit required")
    def test_real_extraction_and_cleanup(self):
        fixture = png_fixture()
        with tempfile.TemporaryDirectory() as runtime:
            data = metadata.receive_and_analyze(io.BytesIO(fixture), len(fixture), runtime, lambda _: None)
            self.assertEqual(data["sha256"], hashlib.sha256(fixture).hexdigest())
            self.assertEqual(data["size"], len(fixture))
            self.assertEqual(data["tags"]["PNG:ImageWidth"], 128)
            self.assertIn("<em>IOZO synthetic metadata</em>", data["tags"].values())
            self.assertFalse(any(key.startswith("System:") or key == "SourceFile" for key in data["tags"]))
            self.assertEqual(list(Path(runtime).iterdir()), [])

    @unittest.skipUnless(all(metadata.shutil.which(x, path=metadata.TOOL_PATH)
                             for x in ("exiftool", "bwrap", "prlimit")),
                         "System ExifTool, bwrap and prlimit required")
    def test_invalid_file_and_cleanup(self):
        fixture = b"\x00\x01\x02\x03"
        with tempfile.TemporaryDirectory() as runtime:
            with self.assertRaises(metadata.MetadataError):
                metadata.receive_and_analyze(io.BytesIO(fixture), len(fixture), runtime, lambda _: None)
            self.assertEqual(list(Path(runtime).iterdir()), [])

    @unittest.skipUnless(all(metadata.shutil.which(x, path=metadata.TOOL_PATH)
                             for x in ("exiftool", "bwrap", "prlimit")),
                         "System ExifTool, bwrap and prlimit required")
    def test_isolation_readonly_and_network(self):
        import socket
        import subprocess
        with tempfile.TemporaryDirectory() as runtime, socket.socket() as listener:
            selected = Path(runtime) / "selected"
            selected.write_bytes(b"synthetic input")
            private = Path(runtime) / "private"
            private.write_bytes(b"not selected")
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            port = listener.getsockname()[1]
            args = metadata.sandbox_command(selected, metadata.tools())
            index = args.index("--", args.index("--chdir") + 2)
            probe = """import os, socket, sys
assert not os.path.exists(sys.argv[1])
assert open('/input/file','rb').read() == b'synthetic input'
for path in ('/input/file', '/tmp/new'):
    try:
        with open(path, 'wb') as f:
            f.write(b'changed')
    except OSError:
        pass
    else:
        raise RuntimeError('Unexpected write access')
try:
    s = socket.create_connection(('127.0.0.1', int(sys.argv[2])), timeout=1)
except OSError:
    pass
else:
    s.close()
    raise RuntimeError('Unexpected access to host loopback')
"""
            result = subprocess.run(args[:index + 1] + ["/usr/bin/python3", "-I", "-B", "-c",
                                    probe, str(private), str(port)],
                                    capture_output=True, timeout=12)
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
            self.assertEqual(selected.read_bytes(), b"synthetic input")



if __name__ == "__main__":
    unittest.main()
