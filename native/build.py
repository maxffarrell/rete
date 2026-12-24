"""Build a private compiler in a temporary directory, then link the native task."""
import hashlib, os, shutil, struct, subprocess, tempfile
from pathlib import Path
root = Path(__file__).resolve().parents[1]
os.chdir(root)
def run(*args, **kw):
    return subprocess.run(args,check=True,**kw)
def replace(path,old,new):
    s = path.read_text()
    assert s.count(old)==1, 'unsupported compiler revision'
    path.write_text(s.replace(old,new))

def verify(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(f"wrong compiler revision: {path}")

def build(tmp):
    image = tmp/'task'
    src = Path(os.environ['METAL_ROOT']).resolve()
    verify(src/'native/task/io-x86_64.s','8e5ed104d4b82b5c64160de558bbc5b78cefa0178d585c9482b2b3e01ae5fa39')
    for name in ('src','native'):
        shutil.copytree(src/name,tmp/name)
    replace(tmp/'native/task/io-x86_64.s','    xor eax, eax\n    syscall',
            '    mov eax, 0x600000\n    call rax')
    replace(tmp/'native/task/io-x86_64.s','mov edx, 0x80000','mov edx, 0x80800')
    run('as','--64','src/kern.s','-o','kern.o',cwd=tmp)
    run('ld','-z','noexecstack','kern.o','-o','metal',cwd=tmp)
    run(tmp/'metal','build','native/rete.kn','--io','-o',image)
    # The task is one self-contained RX segment with no dynamic relocations.
    data = image.read_bytes()
    assert data[:6]==b'\x7fELF\x02\x01'
    entry,ph = struct.unpack_from('<QQ',data,24)
    step,count = struct.unpack_from('<HH',data,54)
    loads = [struct.unpack_from('<II6Q',data,ph+i*step) for i in range(count)
             if struct.unpack_from('<I',data,ph+i*step)[0]==1]
    assert len(loads)==1, loads
    _,flags,off,base,_,size,mem,_ = loads[0]
    assert flags==5 and off==0 and base in (0,0x400000) and size==mem and size<=0x100000
    assert 0<=entry-base<size
    asm = tmp/'task.S'
    asm.write_text(f'.section .frontend,"ax",@progbits\n.incbin "{image}"\n')
    if not __debug__:
        raise RuntimeError("build with Python assertions enabled")
    run('gcc','-O3','-fPIC','-pthread','-nostartfiles','-no-pie','-Wl,-z,noexecstack',
        '-Wl,-Ttext-segment=0x800000,--section-start=.frontend=0x400000,--section-start=.gate=0x600000',
        '-Wl,-e,'+hex(0x400000+entry-base),asm,'native/gate.S','native/host.c',
        'bridge.c','vendor/sha1dc/sha1.c','vendor/sha1dc/ubc_check.c','-o','rete')
with tempfile.TemporaryDirectory() as d:
    build(Path(d))
