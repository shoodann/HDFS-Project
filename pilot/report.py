import csv,sys,math,json,statistics as st
from pathlib import Path
root=Path(sys.argv[1])
def q(rows,p):
 return sorted(rows)[math.ceil(len(rows)*p)-1]/1000 if rows else None
with (root/'summary.csv').open('w') as f,(root/'seconds.csv').open('w') as g:
 w=csv.writer(f); v=csv.writer(g)
 w.writerow(['policy','shape','n','failed','p50_ms','p95_ms','p99_ms','service_p99_ms','queue_p99_ms'])
 v.writerow(['policy','epoch_s','n_ok','mean_ms','max_ms'])
 for policy in ['rf','ec']:
  rows=list(csv.DictReader((root/(policy+'.csv')).open()))
  assert sorted(int(r['id']) for r in rows)==list(range(len(rows)))
  seconds={}
  for shape in ['within','cross']:
   group=[r for r in rows if r['shape']==shape]
   total=[];service=[];queue=[]
   for r in group:
    if r['status']!='ok':continue
    a,b,c=[int(r[k+'_us']) for k in ['scheduled','start','end']]
    total.append(c-a);service.append(c-b);queue.append(b-a)
    seconds.setdefault(a//1000000,[]).append(c-a)
   w.writerow([policy,shape,len(group),len(group)-len(total),*[q(total,p) for p in [.5,.95,.99]],q(service,.99),q(queue,.99)])
  for s,x in sorted(seconds.items()):v.writerow([policy,s,len(x),st.mean(x)/1000,max(x)/1000])
print((root/'summary.csv').read_text())
