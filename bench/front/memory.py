"""Sample frontend RSS separately while its first payload write is blocked."""
import csv, random, subprocess, tempfile, time
from pathlib import Path

with tempfile.TemporaryDirectory() as temp, open('samples.csv','w',newline='') as out:
    path = Path(temp) / 'blob'
    log = csv.writer(out)
    log.writerow(['bytes','round','program','sample_kib'])
    for size in [4096,65535,65536,65537,1048576,16777216,67108864]:
        data = random.Random(size).randbytes(size)
        path.write_bytes(data)
        for name, exe in dict(Blood='bf',Metal='met',Omega='om',Sweat='swt',BuildLang='bld').items():
            for trial in range(3):
                with path.open('rb') as src, subprocess.Popen(
                    ['./'+exe,str(size)],stdin=src,stdout=subprocess.PIPE,pipesize=4096
                ) as proc:
                    try:
                        root = Path('/proc') / str(proc.pid)
                        for _ in range(2000):
                            if (root/'stat').read_text().split()[2] == 'S':
                                break
                            time.sleep(.0005)
                        else:
                            raise RuntimeError('producer did not block')
                        rss = int((root/'smaps_rollup').read_text().split('Rss:')[1].split()[0])
                        if proc.stdout.read() != b'blob '+str(size).encode()+b'\0'+data or proc.wait():
                            raise ValueError((name,size))
                        log.writerow([size,trial,name,rss])
                    finally:
                        if proc.poll() is None:
                            proc.kill()
