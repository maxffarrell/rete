# SPDX-License-Identifier: GPL-2.0-only
# Adapted 2026-12-22 from Git v2.56.1 t/t0013-sha1dc.sh, Git contributors.
# See NOTICES.md. Both PDFs must be rejected by Rete's raw detector.
"""Differential tests for Rete's SHA1DC mode. Run from the repository root."""
import ctypes as ct
import hashlib
from pathlib import Path
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import urllib.request

REV = "a06f1adbe5522f3c939cd6a3f13d5ec7f4c1a988"
FIXTURES = {
    "sha-mbles-1.bin": "3ead211681cec93d265c8ac123dd062e105408cebf82fa6e2b126f4f40bcb88c",
    "sha-mbles-2.bin": "208feafe1c6a95c73f662514ac48761f25e1f3b74922521a98d9ce287f4a2197",
    "sha1_reducedsha_coll.bin": "f238052907fa3ce28e550806a61f30a73b3394185e63c290439053bef45b3216",
    "shattered-1.pdf": "2bb787a73e37352f92383abe7e2902936d1059ad9f1ba6daaa9c1e58ee6970d0",
    "shattered-2.pdf": "d4488775d29bdef7993367d541064dbdda50d383f89f0aa13a6ff2e0894ba5ff",
}

# Build a test-only driver. The production CLI cannot hash unframed data.
DRIVER = r'''
namespace rete

pub fn main() -> u8 needs { std.sys.Fs, std.sys.Stdio } fails { std.sys.IoError } {
    let records = std.sys.Fs.read_regular_bounded("records", 67108864)?
    let b = records.view_of()
    let pos: u64 = 0
    while pos < b.len {
        let size = std.bytes.load_u32_le(b, pos).to_u64()
        pos += 4
        let result = digest("", b[pos..pos+size]) ?? "reject"
        std.sys.Stdio.write_out("$result\n")?
        pos += size
    }
    let tests = std.sys.Fs.read_regular_bounded("checks", 67108864)?
    let v = tests.view_of()
    pos = 0
    while pos < v.len {
        let w: [u32; 80] = [0u32; 80]
        let i: u64 = 0
        while i < 80 {
            w[i] = std.bytes.load_u32_le(v, pos)
            pos += 4
            i += 1
        }
        if candidate_mask(w) != std.bytes.load_u32_le(v, pos) { return 1 }
        pos += 4
    }
    0
}
'''


def fixture(name):
    if len(sys.argv) > 1:
        data = (Path(sys.argv[1]) / name).read_bytes()
    else:
        url = f"https://raw.githubusercontent.com/cr-marcstevens/sha1collisiondetection/{REV}/test/{name}"
        with urllib.request.urlopen(url, timeout=30) as f:
            data = f.read()
    if hashlib.sha256(data).hexdigest() != FIXTURES[name]:
        raise ValueError(name)
    return data


def run(root):
    shutil.copy("package.blood", root)
    pure = Path("checks.blood").exists()
    if pure:
        for file in ["checks.blood", "detector.blood"]:
            shutil.copy(file, root)
        driver = DRIVER
    else:
        shutil.copy("bridge.c", root)
        shutil.copytree("vendor", root / "vendor")
        prefix = Path("main.blood").read_text().split("priv fn blob_id")[0]
        driver = prefix + DRIVER.split("namespace rete")[1].split("    let tests =")[0] + "    0\n}\n"
        driver = driver.replace("needs { std.sys.Fs,", "needs { Detector, std.sys.Fs,")
        driver = driver.replace("pub fn main()", "priv fn verify()")
        driver += """pub fn main() -> u8 {
    provide { Detector, std.sys.Host } {
        verify() catch { std.sys.IoError { .. } => 128 }
    }
}
"""
    (root / "main.blood").write_text(driver)
    subprocess.run(["blood", "build", "--release", "-o", "driver"], cwd=root, check=True)
    lib = root / "ref.so"
    subprocess.run(["cc", "-shared", "-fPIC", "-O3", "bridge.c", "vendor/sha1dc/sha1.c",
                    "vendor/sha1dc/ubc_check.c", "-o", lib], check=True)
    ref = ct.CDLL(str(lib))
    ref.rete_digest.argtypes = [ct.c_char_p, ct.c_size_t, ct.c_char_p, ct.c_size_t,
                                ct.c_void_p, ct.c_size_t]
    ref.ubc_check.argtypes = [ct.c_void_p, ct.POINTER(ct.c_uint32)]
    ref.ubc_check.restype = None
    rng = random.Random(20261223)
    expected = []
    with (root / "records").open("wb") as stream:
        def add(data):
            output = ct.create_string_buffer(20)
            status = ref.rete_digest(b"", 0, data, len(data), output, 20)
            if status not in (0, 1):
                raise RuntimeError(status)
            stream.write(struct.pack("<I", len(data)))
            stream.write(data)
            expected.append("reject" if status else output.raw.hex())
            return status

        for name in FIXTURES:
            result = add(fixture(name))
            # Git leaves the optional reduced-round test mode disabled.
            if result != int("reducedsha" not in name):
                raise RuntimeError(name)
        for size in range(1025):
            add(rng.randbytes(size))
            add(bytes(size))
        for _ in range(2048):
            add(rng.randbytes(rng.randrange(8192)))
    with (root / "checks").open("wb") as stream:
        for _ in range(100000 if pure else 0):
            words = rng.randbytes(320)
            mask = ct.c_uint32()
            ref.ubc_check(words, ct.byref(mask))
            stream.write(words + struct.pack("<I", mask.value))
    got = subprocess.check_output([root / "driver"], cwd=root, text=True).splitlines()
    if got != expected:
        raise RuntimeError("raw SHA1DC decisions or digests differ from C")
    print(f"{len(got)} raw messages including 5 fixtures and {100000 if pure else 0} filter checks matched C")


with tempfile.TemporaryDirectory() as folder:
    run(Path(folder))
