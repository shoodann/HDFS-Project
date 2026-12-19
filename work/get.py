import urllib.request as u,concurrent.futures as cf,hashlib
from pathlib import Path
def get(url,f,h):
 def data(a,b):
  with u.urlopen(u.Request(url,headers={'Range':f'bytes={a}-{b}'}),timeout=90) as r:
   assert r.status==206
   return r.read(),int(r.headers['Content-Range'].split('/')[-1])
 n=data(0,1)[1]
 def chunk(a):
  b=min(n,a+4000000)-1
  p=Path(f+str(a))
  for i in range(4):
   if p.exists() and p.stat().st_size==b-a+1:return p
   try:p.write_bytes(data(a,b)[0])
   except Exception as e:print(e)
  assert p.stat().st_size==b-a+1
  return p
 with cf.ThreadPoolExecutor(12) as pool,open(f,'wb') as out:
  for p in pool.map(chunk,range(0,n,4000000)):out.write(p.read_bytes())
 assert hashlib.new('sha512' if len(h)==128 else 'sha256',Path(f).read_bytes()).hexdigest()==h
 print(f,'verified',flush=True)
get('https://dlcdn.apache.org/hadoop/common/hadoop-3.5.0/hadoop-3.5.0.tar.gz','work/h.tgz','04ab94496cc00c8b7a28d03f6308eff8d2a4e7f37a9da5e8e086e4d6fc990e7a94d661908f6a6136039536efb362614b8aecdef185b5fb8ed588f0b152c7aa16')
