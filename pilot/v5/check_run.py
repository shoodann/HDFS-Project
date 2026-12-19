import os,sys,subprocess as sp,random,time,csv,mmap,ctypes as ct
from pathlib import Path
from probe import probe,root
d=Path(sys.argv[1]);base=Path('/home/hdfslab/hdfs-lab')
files={}
for dn,kind,block in [(1,'rf','1073741826'),(3,'rf','1073741826'),(5,'rf','1073741826'),(5,'ec','-9223372036854775790')]:
 f=next((base/str(dn)/'data').rglob('blk_'+block))
 st=f.stat();key=(os.major(st.st_dev)<<20|os.minor(st.st_dev),st.st_ino)
 fd=os.open(f,os.O_RDONLY);m=mmap.mmap(fd,0,access=mmap.ACCESS_COPY)
 files[key]=(dn,kind,fd,m)
 (d/'inodes').open('a').write(f'{key} {dn} {kind} {f}\n')
lib=ct.CDLL(None,use_errno=True)
def residency(m,off):
 vec=(ct.c_ubyte*16)()
 addr=ct.addressof(ct.c_char.from_buffer(m,off))
 if lib.mincore(ct.c_void_p(addr),65536,vec):raise OSError(ct.get_errno())
 return sum(x&1 for x in vec)
def offset(p,x):return x-(128<<20) if p!='ec' else (x//(3<<20)<<20)+x%(1<<20)
def delay(v):
 sp.run(['bash','pilot/storage.sh',str(v)],stdout=(d/'map').open('a'),check=True)
def evict(fd):os.fsync(fd);os.posix_fadvise(fd,0,0,os.POSIX_FADV_DONTNEED)
proc=sp.Popen(['runuser','-u','hdfslab','--','java','-cp',os.environ['CLASSPATH'],'-Xmx512m','Read4'],stdin=sp.PIPE,stdout=sp.PIPE,text=True)
assert proc.stdout.readline().strip()=='READY'
try:
 with probe(files) as inst,(d/'requests.csv').open('w') as fp:
  w=csv.writer(fp);w.writerow('trial mode policy delay state pos start end us pre_dn5'.split())
  case=0
  # Small calibration of kernel flags and timing using a single isolated range.
  dn,kind,fd,m=next(v for v in files.values() if v[:2]==(5,'rf'))
  delay(10)
  for state in ['cold','hot']:
   if state=='cold':evict(fd)
   before=residency(m,0)
   (inst/'trace').write_text('')
   a=time.monotonic_ns();assert len(os.pread(fd,65536,0))==65536;b=time.monotonic_ns()
   case+=1;w.writerow([case,'pread','forced',10,state,128<<20,a,b,(b-a)/1000,before])
   (d/f'{case}.trace').write_text((inst/'trace').read_text())
  # Eight short batches, 24 requests each. Same ordered TLC-derived subset.
  positions=list(map(int,Path('pilot/v4/tlc-pages').read_text().split()))[:24]
  assert all(p%(3<<20)>=2<<20 for p in positions)
  for policy in ['ec','forced']:
   for dose in [0,10]:
    delay(dose)
    for state in ['cold','hot']:
     case+=1;pre={}
     for key,(dn,kind,fd,m) in files.items():
      if (kind=='ec')!=(policy=='ec'):continue
      evict(fd)
      if state=='hot':
       for x in positions:os.pread(fd,65536,offset(policy,x))
      if dn==5:
       pre={x:residency(m,offset(policy,x)) for x in positions}
     (inst/'trace').write_text('')
     proc.stdin.write(policy+' '+' '.join(map(str,positions))+'\n');proc.stdin.flush()
     pairs=proc.stdout.readline().split()
     assert len(pairs)==24
     (d/f'{case}.trace').write_text((inst/'trace').read_text())
     for x,pair in zip(positions,pairs):
      a,b=map(int,pair.split(','));w.writerow([case,'hdfs',policy,dose,state,x,a,b,(b-a)/1000,pre[x]])
     fp.flush()
  (d/'profile').write_text((root/'kprobe_profile').read_text())
finally:
 proc.stdin.close()
 proc.wait(timeout=5)
 delay(0)
