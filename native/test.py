"""Exercise the linked executable, including a simulated detector rejection."""
import os
from pathlib import Path
import subprocess as sp
import shutil
import tempfile

root = Path(__file__).resolve().parents[1]
os.chdir(root)
sp.run(['python3','tests/git.py'],check=True)
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    blob = base/'data'
    blob.write_bytes(b'hi')
    link = base/'symlink'
    link.symlink_to(blob)
    fifo = base/'fifo'
    os.mkfifo(fifo)
    big = base/'over-limit'
    with big.open('wb') as f:
        f.truncate(268435457)
    def invoke(binary,*paths):
        return sp.run([binary,'hash-object','--no-filters',*paths],
                      cwd=base,capture_output=True,timeout=5)
    expected = invoke('git',link)
    result = invoke(root/'rete',link)
    assert expected.returncode == result.returncode == 0 and result.stdout == expected.stdout
    for bad in (fifo,big):
        result = invoke(root/'rete',link,bad,blob)
        assert result.returncode==128 and result.stderr and result.stdout==expected.stdout
    # Force the existing nonzero detector result at link time in a throwaway copy.
    for d in ('native','vendor'):
        shutil.copytree(root/d,base/d)
    (base/'bridge.c').write_text("""
#include <stddef.h>
int rete_digest(const unsigned char *h, size_t nh, const unsigned char *p,
                size_t n, unsigned char *out, size_t cap) { return 1; }
""")
    sp.run(['python3','native/build.py'],cwd=base,check=True)
    for n in (0,4096,65536,1048576):
        blob.write_bytes(bytes(n))
        result = invoke(base/'rete',blob)
        assert result.returncode==128 and result.stderr and not result.stdout
print("linked CLI, file policy and simulated detector rejection passed")
