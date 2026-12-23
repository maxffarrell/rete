"""Compare installed Rete and stock Git with independent disposable repositories."""
from pathlib import Path
import os
import random
import subprocess
import tempfile

binary = Path(__file__).resolve().parents[1] / ".build/runtime/bin/rete"
env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
           GIT_AUTHOR_NAME="Tester", GIT_COMMITTER_NAME="Tester",
           GIT_AUTHOR_EMAIL="test@example.org", GIT_COMMITTER_EMAIL="test@example.org",
           GIT_AUTHOR_DATE="2026-01-01T00:00:00Z", GIT_COMMITTER_DATE="2026-01-01T00:00:00Z",
           LC_ALL="C", TZ="UTC")
rng = random.Random(42)
count = 0
for fmt in ("sha1", "sha256"):
    with tempfile.TemporaryDirectory() as tmp:
        pairs = [(Path(tmp) / label, exe) for label, exe in (("git", "git"), ("rete", binary))]
        for path, _ in pairs:
            path.mkdir()
            (path / "foo").write_bytes(b"hello\r\n")
            (path / "a b").write_bytes(b"\x00\xff\n")

        def compare(*args, data=b"", ok=True):
            global count
            results = []
            for path, exe in pairs:
                p = subprocess.run([exe, *args], cwd=path, env=env, input=data,
                                   capture_output=True, timeout=20)
                results.append((p.returncode, p.stdout, p.stderr))
            if results[0] != results[1] or (results[0][0] == 0) != ok:
                raise AssertionError((args, results))
            count += 1
            return results[0][1].strip().decode("ascii", errors="replace")

        compare("init", "-q", "-b", "main", "--object-format=" + fmt)
        compare("hash-object", "--stdin", "foo", data=b"xyz")
        compare("hash-object", "--stdin-paths", data=b'foo\n"a b"')
        compare("hash-object", "-t", "tree", "--stdin", data=b"")
        compare("hash-object", "--literally", "-t", "tree", "--stdin", data=b"bad tree")
        for opts in (("--stdin", "--stdin"), ("--stdin-paths", "foo"),
                     ("--stdin", "--stdin-paths"), ("--path=x", "--no-filters"),
                     ("--stdin-paths", "--path=x")):
            compare("hash-object", *opts, ok=False)
        oid = compare("hash-object", "-w", "--stdin", data=b"abc\x00\xff")
        compare("cat-file", "-p", oid)
        compare("add", ".")
        compare("commit", "-q", "-m", "Initial   \n\n\nmessage ")
        compare("rev-parse", "HEAD")
        compare("branch", "topic")
        compare("status", "--porcelain=v2")
        compare("ls-files", "--stage", "-z")
        compare("log", "--format=raw")
        compare("fsck", "--no-progress")
        for i in range(64):
            raw = rng.randbytes(8 * i) + b"  \n\n#skip\n\n\nmore\t\r"
            compare("stripspace", data=raw)
            compare("stripspace", "-s", data=raw)
            compare("check-ref-format", "--normalize", "/" * i + "refs/" * (i + 1) + "//a")
print(f"{count} matched exit statuses and byte-exact stdout/stderr pairs")
