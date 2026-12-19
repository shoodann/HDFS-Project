import csv,re,statistics as st,collections,math,sys,random
from pathlib import Path
d=Path(sys.argv[1])
g=collections.defaultdict(list)
for r in csv.DictReader((d/'reads.csv').open()):g[int(r['trial'])].append(r)
assert len(g)==96 and all(len(v)==192 for v in g.values())
m={};stats=[]
for trial,rows in g.items():
 r=rows[0];k=tuple(r[x] for x in ['round','dose','state','tracing'])
 vals=sorted(float(x['us'])/1000 for x in rows);m[k]=(st.median(vals),vals[math.ceil(.95*len(vals))-1])
 if r['tracing']=='0':continue
 raw=(d/f'{trial}.trace').read_text()
 a,b=map(int,re.search(r'entries-in-buffer/entries-written: (\d+)/(\d+)',raw).groups());assert a==b
 events=[];pending={};sleeps=[];io={};ios=[]
 for line in raw.splitlines():
  x=re.search(r'-(\d+)\s+\[\d+\].*? (\d+\.\d+): (\w+): (.*)',line)
  if not x:continue
  tid,t,typ,body=x.groups();t=round(float(t)*1e9)
  if typ=='sched_switch':
   prev,state,nxt=re.search(r'prev_pid=(\d+).*?prev_state=(\S+) ==> .*?next_pid=(\d+)',body).groups()
   if nxt in pending:
    start,s=pending.pop(nxt);sleeps.append((nxt,start,t,s))
   pending[prev]=(t,state)
  elif typ=='iosched':io[tid]=t
  elif typ=='ioret' and tid in io:ios.append((tid,io.pop(tid),t))
  elif typ=='batch':
   idx,n=re.search(r'idx=(\d+) nr=(\d+)',body).groups()
   events.append((tid,t,int(idx),int(n)))
 for r in rows:
  start,end=int(r['start']),int(r['end']);x=int(r['pos']);idx=x//3145728*256+(x%1048576)//4096
  matched=[e for e in events if start-2000<=e[1]<=end+2000 and e[2]==idx];assert matched, (trial,r['pos'])
  tid=matched[0][0];assert len({e[0] for e in matched})==1
  def overlap(a,b):return max(0,min(b,end)-max(a,start))/1e6
  off=[(overlap(a,b),s) for t,a,b,s in sleeps if t==tid and a<end and b>start]
  stats.append({**r,'first_hit':matched[0][3]>0,'offcpu_ms':sum(v for v,s in off),'D_ms':sum(v for v,s in off if s.startswith('D')),'io_schedule_ms':sum(overlap(a,b) for t,a,b in ios if t==tid and a<end and b>start)})
with (d/'scheduler.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=stats[0]);w.writeheader();w.writerows(stats)
for dose in ['0','10']:
 for state in ['cold','hot']:
  a=[m[str(i),dose,state,'0'] for i in range(12)];b=[m[str(i),dose,state,'1'] for i in range(12)]
  diff=[y[0]-x[0] for x,y in zip(a,b)]
  diff95=[y[1]-x[1] for x,y in zip(a,b)]
  rng=random.Random(4)
  def ci(v):
   boot=sorted(st.median(rng.choices(v,k=len(v))) for _ in range(10000))
   return boot[249],boot[9749]
  print('paired p95 delta',st.median(diff95),'95% bootstrap',ci(diff95),'median CI',ci(diff))
  print(dose,state,'off/on medians',st.median(x[0] for x in a),st.median(x[0] for x in b),'paired delta',st.median(diff),'p95',st.median(x[1] for x in a),st.median(x[1] for x in b),'positive',sum(x>0 for x in diff))
for slow in [False,True]:
 s=[r for r in stats if r['dose']=='10' and r['state']=='cold' and r['first_hit'] and (float(r['us'])>10000)==slow]
 print('hit slow',slow,len(s),*[st.median(r[k] for r in s) for k in ['offcpu_ms','D_ms','io_schedule_ms']],sum(r['io_schedule_ms']>0 for r in s))
