from pathlib import Path
import csv,sys,statistics as st,collections,random,re,hashlib,math
d=Path(sys.argv[1])
def load(name):return list(csv.DictReader((d/name).open()))
def save(name,rows):
 with (d/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
data=load('requests.csv');tr=load('trials.csv')
assert len(data)==84*len(tr)
assert re.findall('1910[1-5]',(d/'before').read_text())==re.findall('1910[1-5]',(d/'after').read_text())
by=collections.defaultdict(list);seq={};table={}
print('routes',collections.Counter((x['policy'],x['dn']) for x in data))
print('cache',collections.Counter((x['state'],x['pre_pages'],int(x['nr'])>0) for x in data))
for x in data:by[x['trial']].append(x)
def median(a):return round(st.median(a),4)
for t in tr:
 g=by[t['trial']];assert len(g)==84
 offsets=[x['pos'] for x in g]
 assert seq.setdefault(t['round'],offsets)==offsets
 ms=sorted(float(x['us'])/1000 for x in g)
 hits=sum(int(x['nr'])>0 for x in g)
 t.update(hits=hits,misses=len(g)-hits,median_ms=median(ms),p95_ms=ms[79],over10=sum(z>10 for z in ms),dn5=sum(x['dn']=='5' for x in g))
 table[int(t['round']),t['policy'],int(t['delay']),t['state']]=t
save('by_trial.csv',tr)
rng=random.Random(918)
summary=[];effects=[]
for p in ['forced','ec','natural']:
 for delay in [0,4,10]:
  for state in ['hot','cold']:
   a=[table[i,p,delay,state] for i in range(len(seq))]
   row=dict(policy=p,delay=delay,state=state)
   for key in ['hits','misses','dn5','over10','reads','median_ms','p95_ms']:
    values=[float(t[key]) for t in a]
    row[key]=sum(values) if key in ['hits','misses','dn5','over10'] else median(values)
   row['nonzero_io_trials']=sum(int(t['reads'])>0 for t in a)
   summary.append(row)
   print(p,delay,state,row['median_ms'],row['p95_ms'],row['reads'],row['nonzero_io_trials'])
  if delay:
   def y(i,x,s):return table[i,p,x,s]['median_ms']
   dif=[(y(i,delay,'cold')-y(i,0,'cold'))-(y(i,delay,'hot')-y(i,0,'hot')) for i in range(len(seq))]
   boot=sorted(median(rng.choices(dif,k=len(dif))) for _ in range(10000))
   effects.append(dict(policy=p,delay=delay,interaction_ms=median(dif),low=boot[249],high=boot[9749],positive=sum(z>0 for z in dif)))
save('summary.csv',summary);save('effects.csv',effects)
print((d/'effects.csv').read_text())
with (d/'SHA256SUMS').open('w') as f:
 for p in sorted(d.iterdir()):
  if p.is_file() and p.name!='SHA256SUMS':f.write(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n')
