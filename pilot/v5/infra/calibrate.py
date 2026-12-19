import os,mmap,time,random,csv,subprocess as sp,sys,statistics,concurrent.futures
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
def dose(i,v):
 name=f'hdfs_pilot_dn{i}'; dev=sp.check_output(['losetup','-j',f'/var/tmp/hdfs-pilot-dn{i}.img'],text=True).split(':')[0]
 sectors=sp.check_output(['blockdev','--getsz',dev],text=True).strip()
 sp.run(['dmsetup','reload',name,'--table',f'0 {sectors} delay {dev} 0 {v} {dev} 0 0'],check=True)
 sp.run(['dmsetup','resume',name],check=True)
 return sp.check_output(['dmsetup','table',name],text=True).strip()
def read(fd,offset,size):
 with mmap.mmap(-1,size) as b:
  t=time.monotonic_ns();n=os.preadv(fd,[b],offset);elapsed=time.monotonic_ns()-t
  assert n==size
  return elapsed/1e6
try:
 with (out/'calibration.csv').open('w',newline='') as f,(out/'map.log').open('w') as maps:
  w=csv.writer(f);w.writerow(['dn','dose','phase','size','qd','mode','id','offset','ms'])
  for i in range(1,6):
   p=Path(f'/home/hdfslab/hdfs-lab/{i}/data/calibration-v5.bin')
   if not p.exists():
    with p.open('xb') as x:
     for _ in range(64):x.write(os.urandom(1048576))
     x.flush();os.fsync(x.fileno())
   assert p.stat().st_size==64*1048576
   fd=os.open(p,os.O_RDONLY|os.O_DIRECT); buffered=os.open(p,os.O_RDONLY)
   for phase,v in enumerate([0,4,10,25,0]):
    maps.write(f'{i},{phase},{v},{dose(i,v)}\n');maps.flush()
    for size in [4096,65536]:
     for qd,count in [(1,1000),(8,1000)]:
      rng=random.Random(2027+size+qd); offsets=[rng.randrange(p.stat().st_size//size)*size for _ in range(count)]
      if qd==1:values=[read(fd,o,size) for o in offsets]
      else:
       with concurrent.futures.ThreadPoolExecutor(qd) as e:values=list(e.map(lambda o:read(fd,o,size),offsets))
      for j,(o,ms) in enumerate(zip(offsets,values)):w.writerow([i,v,phase,size,qd,'direct',j,o,ms])
      f.flush();print(i,v,size,qd,round(statistics.median(values),3),flush=True)
    # Cold unique disjoint 64 KiB ranges and immediate repeats.
    for mode in ['cold','hot']:
     if mode=='cold':os.posix_fadvise(buffered,0,0,os.POSIX_FADV_DONTNEED)
     for j in range(150):
      o=j*65536*4;w.writerow([i,v,phase,65536,1,mode,j,o,read(buffered,o,65536)])
     f.flush()
   os.close(fd);os.close(buffered)
finally:
 for i in range(1,6):dose(i,0)
