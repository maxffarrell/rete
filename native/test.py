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
    # Observe the actual CLI thread count, including its producer.
    large = base/'large'
    large.write_bytes(bytes(4*1024*1024))
    for count in (15,16,17,65):
        paths = [large if i%2 else blob for i in range(count)]
        ref = invoke('git',*paths)
        with sp.Popen([root/'rete','hash-object','--no-filters',*paths],
                      stdout=sp.PIPE,stderr=sp.PIPE) as child:
            peak = 0
            import time
            deadline = time.monotonic()+10
            while child.poll() is None and time.monotonic()<deadline:
                try:
                    peak = max(peak,len(os.listdir(f'/proc/{child.pid}/task')))
                except FileNotFoundError:
                    break
                time.sleep(.0005)
            out,err = child.communicate(timeout=1)
            assert child.returncode==ref.returncode==0 and out==ref.stdout and not err
            assert peak==(1 if count<16 else 5),(count,peak)
            print(count,'files, peak threads',peak)
    for i in (0,1,11,12,15,16,22,23,24,25,63):
        paths = [blob]*65
        paths[i] = base/'missing'
        ref = invoke('git',*paths)
        got = invoke(root/'rete',*paths)
        assert ref.returncode==got.returncode==128 and ref.stdout==got.stdout and got.stderr
    result = invoke(root/'rete',*([blob]*2048))
    assert result.returncode==0 and result.stdout==expected.stdout*2048
    # Force the existing nonzero detector result at link time in a throwaway copy.
    for d in ('native','vendor'):
        shutil.copytree(root/d,base/d)
    (base/'bridge.c').write_text("""
#include <stddef.h>
int rete_digest(const unsigned char *h, size_t nh, const unsigned char *p,
                size_t n, unsigned char *out, size_t cap) {
    if (n != 3) return 1;
    for (size_t i=0; i<cap; i++) out[i]=0xab;
    return 0;
}
""")
    sp.run(['python3','native/build.py'],cwd=base,check=True)
    for n in (0,4096,65536,1048576):
        blob.write_bytes(bytes(n))
        result = invoke(base/'rete',blob)
        assert result.returncode==128 and result.stderr and not result.stdout
        result = invoke(base/'rete',*([blob]*32))
        assert result.returncode==128 and result.stderr and not result.stdout
    good = base/'good'
    good.write_bytes(b'abc')
    for i in (1,12,16,22,23,24,25,63):
        paths = [good]*65
        paths[i] = blob
        result = invoke(base/'rete',*paths)
        assert result.returncode==128 and result.stderr
        assert result.stdout==(b'ab'*20+bytes([10]))*i
print("linked CLI, file policy and simulated detector rejection passed")
