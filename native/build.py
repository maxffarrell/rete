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
    src = Path(os.environ['OMEGA_ROOT']).resolve()
    verify(src/'seed/out/omc-x86_64','972f6b0b43804ce99f879ad2f4e0b7fc49d19fabe966174a87384ea0191cb284')
    verify(src/'seed/omc/omc.om','de85035c1b777368ada1aebd04a09e3a2e084d960df995edd405e2fba35e0b2a')
    core = tmp/'core.om'
    shutil.copyfile(src/'seed/omc/omc.om',core)
    # xio lowers read and write here. Bind read only to our C host.
    replace(core,'ximm 0 sub c 53\nemitb 15\nemitb 5',
            'if eq c 53\nximm 0 6291456\nemitb 255\nemitb 208\nelse\nximm 0 1\nemitb 15\nemitb 5\nend')
    compiler = tmp/'omc'
    with core.open('rb') as f, compiler.open('wb') as out:
        run(src/'seed/out/omc-x86_64','--target','x86linux',stdin=f,stdout=out)
    compiler.chmod(0o700)
    with open('native/rete.om','rb') as f, image.open('wb') as out:
        run(compiler,stdin=f,stdout=out)
    # The task is one self-contained RX segment with no dynamic relocations.
    data = image.read_bytes()
    assert data[:6]==b'\x7fELF\x02\x01'
    entry,ph = struct.unpack_from('<QQ',data,24)
    step,count = struct.unpack_from('<HH',data,54)
    loads = [struct.unpack_from('<II6Q',data,ph+i*step) for i in range(count)
             if struct.unpack_from('<I',data,ph+i*step)[0]==1]
    assert len(loads)==2 and loads[1][1:7]==(6,0,0x10000000,0x10000000,0,8388608), loads
    _,flags,off,base,_,size,mem,_ = loads[0]
    assert flags==5 and off==0 and base in (0,0x400000) and size==mem and size<=0x100000
    assert 0<=entry-base<size
    asm = tmp/'task.S'
    asm.write_text(f'.section .frontend,"ax",@progbits\n.incbin "{image}"\n.section .omstack,"aw",@nobits\n.space 8388608\n')
    if not __debug__:
        raise RuntimeError("build with Python assertions enabled")
    run('gcc','-O3','-fPIC','-pthread','-nostartfiles','-no-pie','-Wl,-z,noexecstack',
        '-Wl,-Ttext-segment=0x800000,--section-start=.frontend=0x400000,--section-start=.gate=0x600000,--section-start=.omstack=0x10000000',
        '-Wl,-e,'+hex(0x400000+entry-base),asm,'native/gate.S','native/host.c',
        'bridge.c','vendor/sha1dc/sha1.c','vendor/sha1dc/ubc_check.c','-o','rete')
with tempfile.TemporaryDirectory() as d:
    build(Path(d))
