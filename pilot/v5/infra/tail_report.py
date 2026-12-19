import csv,math,statistics as st,random,collections,re,sys,bisect
from pathlib import Path
d=Path(sys.argv[1])
def q(a,p):return sorted(a)[math.ceil(len(a)*p)-1]
def ci(values):
 rng=random.Random(703);n=len(values)
 b=sorted(st.median(rng.choices(values,k=n)) for _ in range(10000))
 return b[249],b[9749]
groups=collections.defaultdict(list);trials=collections.defaultdict(list)
for r in csv.DictReader((d/'reads.csv').open()):
 r['ms']=float(r['us'])/1000
 groups[int(r['round']),int(r['dose']),r['mode']].append(r)
 trials[int(r['trial'])].append(r)
assert len(groups)==72 and len(trials)==648
assert all(len(g)==1728 for g in groups.values())
assert all(len(g)==192 for g in trials.values())
for r in range(12):
 for dose in (0,10):
  baseline=groups[r,dose,'off']
  for mode in ('minimal','full'):
   assert [(x['chunk'],x['id'],x['pos']) for x in baseline]==[(x['chunk'],x['id'],x['pos']) for x in groups[r,dose,mode]]
matched=0;misses=0
for t,g in trials.items():
 if g[0]['mode']=='off':continue
 raw=(d/f'{t}.trace').read_text()
 a,b=map(int,re.search(r'entries-in-buffer/entries-written: (\d+)/(\d+)',raw).groups())
 assert a==b,(t,a,b)
 prof=(d/f'{t}.profile').read_text()
 misses+=sum(int(line.split()[-1]) for line in prof.splitlines() if line.strip())
 by=collections.defaultdict(list)
 for line in raw.splitlines():
  m=re.search(r'-(\d+)\s+\[\d+\].*? (\d+\.\d+): batch: .* idx=(\d+) nr=(\d+)',line)
  if m:
   tid,ts,idx,n=m.groups();by[int(idx)].append((round(float(ts)*1e9),tid))
 for r in g:
  x=int(r['pos']);idx=x//3145728*256+(x%1048576)//4096
  a,b=int(r['start']),int(r['end'])
  tids={tid for ts,tid in by[idx] if a-2000<=ts<=b+2000}
  assert len(tids)==1,(t,x,a,b,tids)
  matched+=1
assert misses==0
print('matched',matched,'probe misses',misses)
with (d/'round_summary.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['round','dose','mode','n','p50','p95','p99','throughput_mibs','resident_pages'])
 vals={}
 for k,g in sorted(groups.items()):
  a=[r['ms'] for r in g]
  # Sum active batch intervals; excludes eviction/trace setup between chunks.
  times=sum((max(int(x['end']) for x in g if int(x['chunk'])==c)-min(int(x['start']) for x in g if int(x['chunk'])==c))/1e9 for c in range(9))
  v=[st.median(a),q(a,.95),q(a,.99),len(g)/16/times]
  vals[k]=v;w.writerow([*k,len(g),*v,st.mean(int(x['resident']) for x in g)])
with (d/'effects.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['dose','mode','metric','off','on','paired_delta_ms','relative_pct','relative_ci_low','relative_ci_high','equivalence_5pct'])
 for dose in [0,10]:
  for mode in ['minimal','full']:
   for j,metric in enumerate(['p50','p95','p99','throughput']):
    a=[vals[r,dose,'off'][j] for r in range(12)]
    b=[vals[r,dose,mode][j] for r in range(12)]
    pct=[100*(y/x-1) for x,y in zip(a,b)];lo,hi=ci(pct)
    row=[dose,mode,metric,st.median(a),st.median(b),st.median(y-x for x,y in zip(a,b)),st.median(pct),lo,hi,lo>=-5 and hi<=5]
    w.writerow(row);print(*row)
