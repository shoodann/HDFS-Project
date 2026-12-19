import csv,re,collections,statistics as st
from pathlib import Path
d=Path('pilot/v5/v5check.zIrR')
rows=collections.defaultdict(list)
for r in csv.DictReader((d/'requests.csv').open()):rows[r['trial']].append(r)
keys={}
for line in (d/'inodes').read_text().splitlines():
 a,b,dn,kind=re.match(r'\((\d+), (\d+)\) (\d+) (\w+)',line).groups()
 keys[int(a),int(b)]=int(dn),kind
results=[]
for trial,rr in rows.items():
 raw=(d/(trial+'.trace')).read_text()
 a,b=map(int,re.search(r'entries-in-buffer/entries-written: (\d+)/(\d+)',raw).groups());assert a==b
 records=[];pending={};waits=[]
 for line in raw.splitlines():
  m=re.search(r'-(\d+)\s+\[\d+\].*? (\d+\.\d+): (\w+): (.*)',line)
  if not m:continue
  tid,t,typ,body=m.groups();ts=round(float(t)*1e9)
  fields=dict(re.findall(r'(\w+)=(-?0x[0-9a-f]+|-?\d+)',body))
  if typ=='getpages':pending[tid]=(ts,fields)
  if typ=='getret' and tid in pending:
   start,f=pending.pop(tid);waits.append((start,ts,f,tid))
  records.append((ts,tid,typ,fields))
 for r in rr:
  start,end=int(r['start']),int(r['end']);x=int(r['pos']);p=r['policy']
  idx=x//3145728*256+(x%1048576)//4096 if p=='ec' else (x-134217728)//4096
  selected=[]
  for ts,tid,typ,f in records:
   if typ!='batch' or not start-2000<=ts<=end+2000:continue
   key=(int(f['dev']),int(f['ino']))
   if keys.get(key)!=(5,'ec' if p=='ec' else 'rf'):continue
   selected.append((ts,tid,f))
  assert selected and int(selected[0][2]['idx'])==idx
  assert len(set(tid for ts,tid,f in selected))==1
  observed={};large=0
  for ts,tid,f in selected:
   n=int(f['nr']);i=int(f['idx'])
   if n==0 and idx<=i<idx+16:observed.setdefault(i,'absent')
   for j in range(n):
    k=int(f[f'i{j}']);flags=int(f[f'f{j}'],16)
    if flags&(1<<6):large+=1;continue
    if idx<=k<idx+16:
     observed.setdefault(k,'ready' if flags&8 else ('locked_not_ready' if flags&1 else 'not_ready_unlocked'))
  assert not large
  c=collections.Counter(observed.values())
  intervals=[(b-a)/1e6 for a,b,f,tid in waits if start-2000<=a<=b<=end+2000 and tid==selected[0][1] and keys.get((int(f['dev']),int(f['ino'])))==(5,'ec' if p=='ec' else 'rf')]
  assert intervals
  q=[ts for ts,tid,typ,f in records if typ=='block_bio_queue' and start<=ts<=end]
  done=[ts for ts,tid,typ,f in records if typ=='block_bio_complete' and start<=ts<=end]
  results.append({**r,'first_n':int(selected[0][2]['nr']),'ready':c['ready'],'locked_not_ready':c['locked_not_ready'],'not_ready_unlocked':c['not_ready_unlocked'],'absent':c['absent'],'unobserved':16-len(observed),'getpages_calls':len(intervals),'getpages_sum_ms':sum(intervals),'getpages_max_ms':max(intervals),'bio_queues':len(q),'bio_completions':len(done)})
with (d/'observed.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=results[0]);w.writeheader();w.writerows(results)
for trial in rows:
 g=[r for r in results if r['trial']==trial]
 print(trial,g[0]['mode'],g[0]['policy'],g[0]['delay'],g[0]['state'],'n',len(g),'firsthit',sum(r['first_n']>0 for r in g),'med_ms',round(st.median(float(r['us'])/1000 for r in g),3),'pages',[sum(r[k] for r in g) for k in ['ready','locked_not_ready','not_ready_unlocked','absent','unobserved']],'getpages max median',round(st.median(r['getpages_max_ms'] for r in g),3))
for p in ['ec','forced']:
 for slow in [False,True]:
  g=[r for r in results if r['mode']=='hdfs' and r['policy']==p and r['delay']=='10' and r['state']=='cold' and r['first_n']>0 and (float(r['us'])>10000)==slow]
  if g:print('HIT',p,slow,'n',len(g),'locked requests',sum(r['locked_not_ready']>0 for r in g),'absent requests',sum(r['absent']>0 for r in g),'page time median',st.median(r['getpages_sum_ms'] for r in g),'bio completion requests',sum(r['bio_completions']>0 for r in g))
