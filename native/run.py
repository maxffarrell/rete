"""Run with paths to Blood, Metal and Omega builds. CSV goes to stdout."""
import csv
import os
from pathlib import Path
import random
import shutil
import subprocess as sp
import sys
import tempfile

_, blood, metal, omega, metal_old, omega_old = sys.argv
programs = dict(Git=shutil.which("git"), Blood=blood, Blood4=blood, Metal=metal, Omega=omega, MetalSerial=metal_old, OmegaSerial=omega_old)
programs = {k: str(Path(v).resolve()) for k,v in programs.items()}
rng = random.Random(411)
os.environ.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null',
                  GIT_DEFAULT_HASH='sha1')
log = csv.writer(sys.stdout, lineterminator='\n')
log.writerow(['bytes_each','files','trial','program','elapsed_ns','peak_kib'])
with tempfile.TemporaryDirectory() as tmp:
    meter = Path(tmp)/'measure'
    sp.run(['gcc','-O2',Path(__file__).with_name('measure.c'),'-o',meter],check=True)
    cases = [(s,1) for s in (0,4096,65535,65536,65537,1048576,16777216,67108864)]
    for size,count in cases + [(4096,16),(4096,256),(65536,64),(1048576,15),(1048576,16),(1048576,17),(1048576,64)]:
        data = random.Random(size)
        paths = [Path(tmp)/f'file{i}' for i in range(count)]
        for p in paths:
            p.write_bytes(data.randbytes(size))
        args = ['hash-object','--no-filters',*paths]
        expected = sp.check_output([programs['Git'],*args], cwd=tmp)
        for trial in range(-2, 21):
            order = [k for k in programs if count>=16 or (not k.endswith("Serial") and k!='Blood4')]
            rng.shuffle(order)
            for name in order:
                env = os.environ.copy()
                env.pop('BLOOD_THREADS',None)
                if name=='Blood4':
                    env['BLOOD_THREADS']='4'
                result = sp.run([meter,programs[name],*args],cwd=tmp,env=env,check=True,
                                capture_output=True,timeout=30)
                if result.stdout != expected:
                    raise ValueError((size,count,trial,name))
                ns,rss = map(int,result.stderr.split())
                if rss <= 0:
                    raise ValueError('missing peak RSS')
                if trial >= 0:
                    log.writerow([size,count,trial,name,ns,rss])
        sys.stdout.flush()
        print(size,count,file=sys.stderr,flush=True)
