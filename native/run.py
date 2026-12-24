"""Run with paths to Blood, Metal and Omega builds. CSV goes to stdout."""
import csv
import os
from pathlib import Path
import random
import shutil
import subprocess as sp
import sys
import tempfile

_, blood, metal, omega = sys.argv
programs = dict(Git=shutil.which("git"), Blood=blood, Metal=metal, Omega=omega)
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
    for size,count in cases + [(4096,256),(1048576,16)]:
        data = random.Random(size)
        paths = [Path(tmp)/f'file{i}' for i in range(count)]
        for p in paths:
            p.write_bytes(data.randbytes(size))
        args = ['hash-object','--no-filters',*paths]
        expected = sp.check_output([programs['Git'],*args], cwd=tmp)
        for trial in range(-2, 21):
            order = list(programs)
            rng.shuffle(order)
            for name in order:
                result = sp.run([meter,programs[name],*args],cwd=tmp,check=True,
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
