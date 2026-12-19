import csv,statistics as st,math,json,re
from pathlib import Path
d=Path(__file__).parent/'results'
order=(d/'order').read_text().splitlines()
stats=[list(map(int,x.split())) for x in (d/'stats').read_text().splitlines()]
rows=list(csv.DictReader((d/'reads.csv').open()))
assert len(rows)==2016 and len(stats)==96 and all(r['ok']=='true' for r in rows)
assert re.findall('1910[1-5]',(d/'before').read_text())==re.findall('1910[1-5]',(d/'after').read_text())
def group(t,phase,k):
 return [int(r['latency_us'])/1000 for r in rows if r['trial']==t and int(r['pass'])==phase and (int(r['stripe'])+int(t.split('_')[0]))%3==k]
with (d/'io.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['trial','reads','KiB','read_ms'])
 for i,t in enumerate(order):
  a,b=stats[2*i:2*i+2]; assert b[0]>a[0]
  w.writerow([t,b[0]-a[0],(b[2]-a[2])/2,b[3]-a[3]])
with (d/'summary.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['policy','pass','range','median0','median10','p95_0','p95_10','over10_0','over10_10','paired_median_delta','positive_pairs'])
 for p in ['rf','ec']:
  for phase in [0,1]:
   for k,label in enumerate(['right','cross','left']):
    pairs=[[group(f'{i}_{p}_{x}',phase,k) for i in range(12)] for x in [0,10]]
    a,b=[sorted(sum(v,[])) for v in pairs]
    assert len(a)==len(b)==84
    dif=[st.median(y)-st.median(x) for x,y in zip(*pairs)]
    w.writerow([p,phase,label,*[round(z,4) for z in [st.median(a),st.median(b),a[79],b[79],sum(x>10 for x in a),sum(x>10 for x in b),st.median(dif),sum(x>0 for x in dif)]]])
print((d/'summary.csv').read_text())
print(len((d/'metrics.jsonl').read_text().splitlines()))
