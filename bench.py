"""Check compatibility, then measure paired CLI executions in a temporary directory."""
import pathlib
import sys
import random
import statistics
import subprocess
import tempfile
import time

binary = str(pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().with_name("rete"))
baseline = str(pathlib.Path(sys.argv[2]).resolve()) if len(sys.argv) > 2 else "git"
rng = random.Random(2026)


def compare(root, paths, label=None):
    commands = [[exe, "hash-object", "--no-filters", *paths] for exe in (baseline, binary)]
    expected, actual = [subprocess.check_output(cmd, cwd=root) for cmd in commands]
    if baseline != "git" and expected != subprocess.check_output(["git", *commands[0][1:]], cwd=root):
        raise RuntimeError("baseline differs from Git")
    if expected != actual or len(actual.splitlines()) != len(paths):
        raise RuntimeError(f"output mismatch for {label or 'edge cases'}")
    if not label:
        return
    samples = [[], []]
    for n in range(32):
        for idx in (n % 2, 1 - n % 2):
            start = time.perf_counter_ns()
            subprocess.run(commands[idx], cwd=root, stdout=subprocess.DEVNULL, check=True)
            elapsed = (time.perf_counter_ns() - start) / 1e6
            if n >= 2:
                samples[idx].append(elapsed)
    ref, rete = map(statistics.median, samples)
    print(f"{label}: {baseline} {ref:.3f} ms, Rete {rete:.3f} ms, reference/Rete {ref/rete:.2f}x")


with tempfile.TemporaryDirectory() as folder:
    root = pathlib.Path(folder)
    subprocess.run(["git", "init", "-q", "--object-format=sha1"], cwd=root, check=True)
    edges = []
    for size in [*range(130), 255, 256, 65534, 131071, 4095, 4096, 4097, 65535, 65536, 65537]:
        path = root / f"edge {size}"
        path.write_bytes(rng.randbytes(size))
        edges.append(path.name)
    compare(root, edges)
    for count, size in [(1, 1024), (1000, 1024), (1, 1048576), (1, 16777216), (32, 1048576)]:
        paths = [f"file-{i}" for i in range(count)]
        for name in paths:
            (root / name).write_bytes(rng.randbytes(size))
        compare(root, paths, f"{count} x {size} B")
