import csv
from pathlib import Path
from statistics import median

with Path(__file__).with_name('runs.csv').open() as stream:
    rows = list(csv.DictReader(stream))
names = ['Git','Blood','Blood4','Metal','Omega','MetalSerial','OmegaSerial']
for column,unit in [('elapsed_ns','Elapsed time (ms)'),('peak_kib','Peak RSS (KiB)')]:
    print('## '+unit+'\n')
    print('| Bytes per file | Files | Git | Blood | Blood 4 | Metal | Omega | Serial Metal | Serial Omega |')
    print('|---:'*9+'|')
    for size,count in dict.fromkeys((r['bytes_each'],r['files']) for r in rows):
        values=[]
        for name in names:
            if int(count)<16 and (name.endswith("Serial") or name=="Blood4"):
                values.append("—")
                continue
            trials = [r for r in rows if (r['bytes_each'],r['files'],r['program'])==(size,count,name)]
            assert sorted(int(r['trial']) for r in trials)==list(range(21))
            m = median(int(r[column]) for r in trials)
            values.append(f'{m/1e6:.3f}' if column=='elapsed_ns' else str(m))
        print('|',' | '.join([size,count,*values]),'|')
    print()
