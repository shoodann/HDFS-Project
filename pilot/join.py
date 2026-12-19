"""Join complete one-second request windows to nearest counter intervals."""
import csv,json,sys,math,statistics as stats
from pathlib import Path
root=Path(sys.argv[1])
samples=[json.loads(s) for s in (root/'metrics.jsonl').read_text().splitlines()]
def fields(r):
 result={}
 for line in r['diskstats'].splitlines():
  x=line.split()
  if x[2].startswith(('dm-','loop','sd')):
   for n,k in [(3,'reads'),(5,'sectors'),(6,'read_ms'),(12,'busy_ms')]:
    result[x[2]+'_'+k]=int(x[n])
 for port,beans in r['jmx'].items():
  if isinstance(beans,dict):
   for bean,m in beans.items():
    for k in ['BytesRead','BlocksRead','GcTimeMillis','GcCount','ReadBlockOpNumOps']:
     if k in m:result[port+'_'+k]=m[k]
 cpu=list(map(int,r['cpu'].split()[1:9]))
 result.update(cpu_total=sum(cpu),cpu_idle=cpu[3],cpu_wait=cpu[4])
 return result
rows=[]
for policy in ['ec','rf']:
 requests=list(csv.DictReader((root/(policy+'.csv')).open()))
 for a,b in zip(samples,samples[1:]):
  t=a['epoch_us'];end=b['epoch_us']
  if t<int(requests[0]['scheduled_us'])-2000000:continue
  group=[r for r in requests if t<=int(r['scheduled_us'])<end]
  if not group:continue
  y=[(int(r['end_us'])-int(r['scheduled_us']))/1000 for r in group if r['status']=='ok']
  x,z=fields(a),fields(b)
  row=dict(policy=policy,epoch_us=t,seconds=(end-t)/1e6,scheduled=len(group),ok=len(y),mean_ms=stats.mean(y) if y else '',max_ms=max(y,default=''),sample_cost_s=a['elapsed'])
  row.update({k:z[k]-x[k] for k in x.keys()&z.keys() if z[k]>=x[k]})
  rows.append(row)
with (root/'joined.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=sorted(set().union(*(r.keys() for r in rows))))
 w.writeheader();w.writerows(rows)
print('Aligned windows',len(rows))
