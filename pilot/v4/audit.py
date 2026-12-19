"""Rebuild the first lookup from the raw trace rather than trusting the collector labels."""
from pathlib import Path
import sys,csv,re,collections
d=Path(sys.argv[1])
files={}
for line in (d/'inodes').read_text().splitlines():
 dev,ino,dn,blk=re.match(r'\((\d+), (\d+)\) .*/hdfs-lab/(\d)/.*/blk_(-?\d+)',line).groups()
 files[dev,ino]=dn,('ec' if blk.startswith('-') else 'rf')
trials=list(csv.DictReader((d/'trials.csv').open()))
groups=collections.defaultdict(list)
for r in csv.DictReader((d/'requests.csv').open()):groups[r['trial']].append(r)
assert len(groups)==len(trials) and len(groups) in (216,72)
mapping=(d/'map').read_text().splitlines()
assert len(mapping)==len(groups)
tot=0
for t,mapper in zip(trials,mapping):
 assert mapper.split()[5]==t['delay'] and mapper.split()[-1]=='0'
 raw=(d/(t['trial']+'.trace')).read_text()
 a,b=map(int,re.search(r'entries-in-buffer/entries-written:\s*(\d+)/(\d+)',raw).groups())
 assert a==b
 events=re.findall(r'(\d+\.\d+): batch: .* dev=(\d+) ino=(\d+) idx=(\d+) nr=(\d+)',raw)
 assert len(events)==a
 for r in groups[t['trial']]:
  pos=int(r['pos']);kind='ec' if t['policy']=='ec' else 'rf'
  idx=(pos//3145728*256+(pos%1048576)//4096 if kind=='ec' else (pos-134217728)//4096)
  matches=[(files[dev,ino][0],nr) for ts,dev,ino,i,nr in events if int(r['start'])-2000<=round(float(ts)*1e9)<=int(r['end'])+2000 and files[dev,ino][1]==kind and int(i)==idx]
  assert matches[0]==(r['dn'],r['nr']) and len(set(x[0] for x in matches))==1
  assert t['policy']=='natural' or r['dn']=='5'
  tot+=1
print('raw matches',tot,'profile',(d/'profile').read_text().strip())
