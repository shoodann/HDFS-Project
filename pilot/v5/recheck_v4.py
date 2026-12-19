import csv,re,collections,statistics as st
from pathlib import Path
d=Path('pilot/v4/v4.B7Mj')
rows=collections.defaultdict(list)
for r in csv.DictReader((d/'requests.csv').open()):
 if r['state']=='cold' and r['delay']=='10':rows[r['trial']].append(r)
summary=collections.Counter()
out=[]
for trial,rs in rows.items():
 raw=(d/(trial+'.trace')).read_text()
 events=[(round(float(a)*1e9),int(i),int(n)) for a,i,n in re.findall(r'(\d+\.\d+): batch: .* idx=(\d+) nr=(\d+)',raw)]
 for r in rs:
  start,end=int(r['start']),int(r['end'])
  x=int(r['pos']);idx=(x//3145728*256+(x%1048576)//4096 if r['policy']=='ec' else (x-134217728)//4096)
  ev=[(ts,i,n) for ts,i,n in events if start-2000<=ts<=end+2000 and idx<=i<idx+16]
  assert ev
  initial=int(r['nr'])>0;slow=float(r['us'])>10000
  empty=any(n==0 and i>idx for _,i,n in ev)
  repeated=any(ev[j][1]==ev[j-1][1] for j in range(1,len(ev)))
  gaps=[(b[0]-a[0])/1e6 for a,b in zip(ev,ev[1:])]
  key=(r['policy'],initial,slow,empty)
  summary[key]+=1
  out.append(dict(trial=trial,pos=x,policy=r['policy'],first_hit=initial,slow=slow,later_empty=empty,repeated_lookup=repeated,max_gap_ms=max(gaps,default=0),us=r['us']))
with open('pilot/v5/v4_recheck.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=out[0]);w.writeheader();w.writerows(out)
for k,n in sorted(summary.items()):print(k,n)
for p in ['ec','forced','natural']:
 for slow in (False,True):
  g=[r for r in out if r['policy']==p and r['first_hit'] and r['slow']==slow]
  if g:print(p,slow,'n',len(g),'repeated',sum(r['repeated_lookup'] for r in g),'max_gap median',st.median(r['max_gap_ms'] for r in g))
