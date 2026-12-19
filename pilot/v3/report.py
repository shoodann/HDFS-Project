from pathlib import Path
import csv,statistics as st,math,json,re,collections
d=Path(__file__).parent/'results'
order=(d/'order').read_text().splitlines()
assert len(set(order))==len(order)==144
stats=[list(map(int,x.split())) for x in (d/'stats').read_text().splitlines()]
times=list(map(int,(d/'time').read_text().split()))
assert len(stats)==len(times)==288
assert re.findall('1910[1-5]',(d/'before').read_text())==re.findall('1910[1-5]',(d/'after').read_text())
rows=collections.defaultdict(list)
for r in csv.DictReader((d/'reads.csv').open()):
 assert r['ok']=='true'
 rows[r['trial']].append(r)
def save(name,table):
 with (d/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=table[0]);w.writeheader();w.writerows(table)
def q(x,p):return sorted(x)[math.ceil(p*len(x))-1]
def med(x):return round(st.median(x),3)
trials={}
for j,t in enumerate(order):
 seed,policy,pattern,c,delay=t.split('_')
 data=sorted(rows[t],key=lambda r:int(r['id']))
 pos=[int(r['pos']) for r in data]
 assert len(pos)==512 and pos==list(map(int,(d.parent/'input'/(seed+pattern)).read_text().split()))
 l=[(int(r['end_ns'])-int(r['start_ns']))/1e6 for r in data]
 seconds=(max(int(r['end_ns']) for r in data)-min(int(r['start_ns']) for r in data))/1e9
 a,b=stats[2*j:2*j+2]
 trials[t]=dict(trial=t,begin=times[2*j],end=times[2*j+1],unique=len(set(pos)),target=sum(policy=='rf' or x%(3<<20)>=2<<20 for x in pos),reads=b[0]-a[0],KiB=(b[2]-a[2])/2,read_ms=b[3]-a[3],p50=med(l),p95=q(l,.95),p99=q(l,.99),over10=sum(x>10 for x in l),MiBs=32/seconds,first128=st.mean(l[:128]),last128=st.mean(l[-128:]))
save('trials.csv',list(trials.values()))
table=[]
for policy in ['rf','ec']:
 for pattern in ['uniform','zipf','parquet']:
  for c in [1,8]:
   a,b=[[trials[f'{i}_{policy}_{pattern}_{c}_{x}'] for i in range(6)] for x in [0,10]]
   row=dict(policy=policy,pattern=pattern,workers=c)
   for k in ['unique','target','reads','KiB','p50','p95','p99','over10','MiBs','first128','last128']:
    for x,g in [(0,a),(10,b)]:row[k+'_'+str(x)]=med([r[k] for r in g])
   diff=[y['p95']-x['p95'] for x,y in zip(a,b)]
   row.update(delta=med(diff),positive=sum(x>0 for x in diff),minimum=min(diff),maximum=max(diff))
   table.append(row)
   print(policy,pattern,c,*[row[k] for k in 'unique_0 target_0 reads_10 p95_0 p95_10 delta positive MiBs_0 MiBs_10 over10_10'.split()])
save('summary.csv',table)
print('zero reads',sum(r['reads']==0 for r in trials.values()))
print('samples',sum(1 for x in (d/'metrics.jsonl').open() if json.loads(x)))
