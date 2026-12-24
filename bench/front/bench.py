"""Run from this directory on Linux. All binary fixtures are disposable."""
import csv, os, random, subprocess, tempfile
from pathlib import Path

programs = dict(Git='git', Rete='../../rete-gcc', Blood='./bf', Metal='./met',
                Omega='./om', Sweat='./swt', BuildLang='./bld')
sizes = [0, 4096, 65535, 65536, 65537, 1048576, 16777216, 67108864]
rng = random.Random(411)
os.environ.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null',
                  GIT_DEFAULT_HASH='sha1')
with tempfile.TemporaryDirectory() as temp, open('runs.csv','w',newline='') as out:
    path = Path(temp) / 'blob'
    log = csv.writer(out)
    log.writerow(['bytes','round','program','ns','rss_kib','backend_kib'])
    for size in sizes:
        path.write_bytes(random.Random(size).randbytes(size))
        expected = subprocess.check_output(['git','hash-object','--no-filters',path])
        for trial in range(-2, 15):
            order = list(programs)
            rng.shuffle(order)
            for name in order:
                mode = 'direct' if name in ('Git','Rete') else 'stream'
                proc = subprocess.run(['./measure',mode,programs[name],path],
                                      capture_output=True, check=True)
                if proc.stdout != expected:
                    raise ValueError((name,size,proc.stdout,expected))
                if trial >= 0:
                    log.writerow([size,trial,name,*map(int,proc.stderr.split())])
        out.flush()
        print(size, flush=True)
