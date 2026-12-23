# SPDX-License-Identifier: GPL-2.0-only
# Adapted 2026-12-22 by Rete contributors from Git v2.56.1 t/t1007-hash-object.sh.
# Copyright Git contributors. Scope, changes and authorship in NOTICES.md.
import os
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

RETE = Path(__file__).resolve().parents[1] / "rete"


class BlobTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.git("init", "-q", "--object-format=sha1")
        (self.root / "hello").write_bytes(b"Hello World")
        (self.root / "example").write_bytes(b"This is an example")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, env=self.env)

    def compare(self, *names, success=True):
        args = ["hash-object", "--no-filters", *names]
        ref, got = [subprocess.run([exe, *args], cwd=self.root, env=self.env,
                                   capture_output=True, timeout=30) for exe in ("git", RETE)]
        self.assertEqual(ref.returncode == 0, success)
        self.assertEqual(got.returncode, ref.returncode, got.stderr)
        self.assertEqual(got.stdout, ref.stdout)
        self.assertEqual(bool(got.stderr), bool(ref.stderr))
        return got.stdout

    def test_known_ids_without_writes(self):
        self.assertEqual(self.compare("hello", "example"),
                         b"5e1c309dae7f45e0f39b1bf3ac3cd9db12e7d689\n"
                         b"ddd3f836d3e3fbb7ae289aa9ae83536f76956399\n")
        self.assertFalse(any(p.is_file() for p in (self.root / ".git/objects").rglob("*")))

    def test_no_filters(self):
        for name in ("file0", "file1"):
            (self.root / name).write_bytes(b"foo\r\n")
        (self.root / ".gitattributes").write_text("file0 -crlf\nfile1 crlf\n")
        self.git("config", "core.autocrlf", "true")
        self.assertNotEqual(self.git("hash-object", "file0"), self.git("hash-object", "file1"))
        self.assertEqual(self.compare("file0"), self.compare("file1"))

    def test_options_and_empty_list(self):
        self.compare()
        self.compare("--")
        self.compare("--path=foo", success=False)
        for name in ("--path=foo", "-file", "-", "a b", "a\nb", "雪"):
            (self.root / name).write_bytes(bytes(range(256)))
            self.compare("--", name)

    def test_errors_preserve_order(self):
        self.compare(".", success=False)
        for count in (0, 1, 15, 16, 64):
            self.compare(*(["hello"] * count), "missing", "example", success=False)

    def test_boundaries_and_batches(self):
        rng = random.Random(23)
        files = []
        for size in [*range(257), 4095, 4096, 4097, 65535, 65536, 65537, 1048576]:
            name = f"blob-{size}"
            (self.root / name).write_bytes(rng.randbytes(size))
            files.append(name)
        rng.shuffle(files)
        for count in (1, 15, 16, 17, len(files)):
            self.compare(*files[:count])


if __name__ == "__main__":
    unittest.main(verbosity=2)
