import csv
from statistics import median
names = ['Git','Rete','Blood','Metal','Omega','Sweat','BuildLang']
for path,column,divisor in [('runs.csv','ns',1e6),('runs.csv','rss_kib',1),('samples.csv','sample_kib',1)]:
    rows = list(csv.DictReader(open(path)))
    print(column)
    print('| Bytes | '+' | '.join(names)+' |')
    print('|---:'*8+'|')
    for size in sorted({int(r['bytes']) for r in rows}):
        cells = []
        for name in names:
            values = [int(r[column]) for r in rows if int(r['bytes'])==size and r['program']==name]
            cells.append(f'{median(values)/divisor:.3f}' if values and divisor>1 else str(median(values)) if values and median(values) else '—')
        print('|',size,'|',' | '.join(cells),'|')
    print()
