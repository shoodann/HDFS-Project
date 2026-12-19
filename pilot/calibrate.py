import os,mmap,random,time,csv,subprocess,statistics
from pathlib import Path
d=Path('/home/hdfslab/hdfs-lab/5/data')
assert d.is_mount()
p=d/'pilot-calibration.bin'
if not p.exists():
 with p.open('xb') as f:
  for _ in range(32):f.write(os.urandom(1048576))
  os.fsync(f.fileno())
fd=os.open(p,os.O_RDONLY|os.O_DIRECT)
buf=mmap.mmap(-1,65536)
def delay(v):subprocess.run(['bash','pilot/storage.sh',str(v)],check=True)
with open('pilot/calibration.csv','w') as out:
 w=csv.writer(out);w.writerow(['phase','delay_ms','offset','latency_ms'])
 try:
  for phase,v in enumerate([0,10,0]):
   delay(v)
   times=[]
   for i in random.Random(42).sample(range(512),150):
    t=time.monotonic_ns()
    n=os.preadv(fd,[buf],65536*i)
    ms=(time.monotonic_ns()-t)/1e6
    assert n==65536
    w.writerow([phase,v,65536*i,ms]);times.append(ms)
   print(v,statistics.median(times))
 finally:delay(0)
