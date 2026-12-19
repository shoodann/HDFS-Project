import csv,statistics as st,math,collections,sys
from pathlib import Path
root=Path(sys.argv[1])
def q(v,p):return sorted(v)[math.ceil(len(v)*p)-1]
def save(name,rows):
 with (root/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
g=collections.defaultdict(list)
for r in csv.DictReader((root/'calibration-run/calibration.csv').open()):
 k=tuple(r[x] for x in ['dn','dose','phase','size','qd','mode']);g[k].append(float(r['ms']))
rows=[]
for k,v in g.items():
 assert len(v)==(1000 if k[-1]=='direct' else 150)
 rows.append(dict(zip(['dn','dose','phase','size','qd','mode'],k))|dict(n=len(v),p50=st.median(v),p95=q(v,.95),p99=q(v,.99)))
assert len(rows)==150 and sum(x['n'] for x in rows)==107500
save('calibration-summary.csv',rows)
for x in rows:
 if x['size']=='65536' and x['qd']=='1' and x['mode']=='direct':print(x)
