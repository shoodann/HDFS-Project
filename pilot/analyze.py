from pathlib import Path
import csv,statistics as st,math
root=Path(__file__).parent/'results'
with (root/'exposure.csv').open('w',newline='') as dst:
 w=csv.writer(dst);w.writerow(['delay','shape','dn5_planned','n','p99_ms','over_10ms'])
 for delay,d in zip([0,10],sorted(root.glob('run-17975871*'))):
  rows=list(csv.DictReader((d/'ec.csv').open()))
  for shape in ['within','cross']:
   for exposed in [False,True]:
    x=sorted((int(r['end_us'])-int(r['scheduled_us']))/1000 for r in rows if r['shape']==shape and ((int(r['offset'])%(3<<20)+65536>2<<20)==exposed))
    w.writerow([delay,shape,exposed,len(x),x[math.ceil(.99*len(x))-1],sum(t>10 for t in x)])
  for policy in ['rf','ec']:
   samples=[r for r in csv.DictReader((d/'joined.csv').open()) if r['policy']==policy and int(r['scheduled'])>=90]
   print(delay,policy,len(samples),sum(int(r['dm-0_reads']) for r in samples))
print((root/'exposure.csv').read_text())
