import os,sys,subprocess as sp,random,time,ctypes as ct,mmap,csv,re,itertools
from pathlib import Path
from kernel import trace,root
d=Path(sys.argv[1]); rounds=int(sys.argv[2])
base=Path('/home/hdfslab/hdfs-lab')
files={}
for dn,name in [(1,'rf'),(3,'rf'),(5,'rf'),(5,'ec')]:
 f=next((base/str(dn)/'data').rglob('blk_'+('1073741826' if name=='rf' else '-9223372036854775790')))
 st=f.stat();key=(os.major(st.st_dev)<<20|os.minor(st.st_dev),st.st_ino)
 fd=os.open(f,os.O_RDONLY)
 files[key]=(dn,name,fd,mmap.mmap(fd,0,access=mmap.ACCESS_COPY))
 (d/'inodes').open('a').write(f'{key} {f}\n')
lib=ct.CDLL(None,use_errno=True)
def resident(m,off):
 vec=(ct.c_ubyte*16)()
 addr=ct.addressof(ct.c_char.from_buffer(m,off))
 if lib.mincore(ct.c_void_p(addr),65536,vec):raise OSError(ct.get_errno())
 return sum(x&1 for x in vec)
dev=Path('/sys/block')/Path('/dev/mapper/hdfs_pilot_dn5').resolve().name/'stat'
def stats():return list(map(int,dev.read_text().split()))
proc=sp.Popen(['runuser','-u','hdfslab','--','java','-cp',os.environ['CLASSPATH'],'-Xmx512m','Read4'],stdin=sp.PIPE,stdout=sp.PIPE,text=True)
assert proc.stdout.readline().strip()=='READY'
def offset(p,x):return x-(128<<20) if p!='ec' else (x//(3<<20)<<20)+x%(1<<20)
with trace(files) as inst,(d/'requests.csv').open('w') as fp,(d/'trials.csv').open('w') as ft:
 w=csv.writer(fp);v=csv.writer(ft)
 w.writerow('trial round policy delay state pos dn pre_pages nr start end us'.split())
 v.writerow('trial round policy delay state reads sectors read_ms start end'.split())
 trial=0
 for r in range(rounds):
  rng=random.Random(1400+r)
  positions=[(3*s+2)*1048576+65536*j for s in range(43,64) for j in rng.sample(range(16),4)]
  rng.shuffle(positions)
  if os.getenv('V4_TLC')=='1':
   trace_pages=list(map(int,Path('pilot/v4/tlc-pages').read_text().split()))
   positions=[trace_pages[(r*49+j)%len(trace_pages)] for j in range(84)]
  order=list(itertools.product(['forced','ec','natural'],[0,4,10],['cold','hot']))
  rng.shuffle(order)
  for p,delay,state in order:
   trial+=1
   sp.run(['bash','pilot/storage.sh',str(delay)],stdout=(d/'map').open('a'),check=True)
   pre={}
   for key,(dn,kind,fd,m) in files.items():
    if (kind=='ec')!=(p=='ec'):continue
    os.fsync(fd);os.posix_fadvise(fd,0,0,os.POSIX_FADV_DONTNEED)
    if state=='hot':
     for x in positions:os.pread(fd,65536,offset(p,x))
    for x in positions:pre[key,x]=resident(m,offset(p,x))
   (inst/'trace').write_text('')
   a=stats();t=time.monotonic_ns()
   proc.stdin.write(p+' '+' '.join(map(str,positions))+'\n');proc.stdin.flush()
   pairs=proc.stdout.readline().split()
   end=time.monotonic_ns();b=stats()
   assert len(pairs)==len(positions)
   raw=(inst/'trace').read_text()
   (d/f'{trial}.trace').write_text(raw)
   events={}
   for ts,device,ino,idx,nr in re.findall(r'([0-9.]+): batch: .* dev=(\d+) ino=(\d+) idx=(\d+) nr=(\d+)',raw):
    events.setdefault(int(idx),[]).append((int(float(ts)*1e9),(int(device),int(ino)),int(nr)))
   for x,pair in zip(positions,pairs):
    start,stop=map(int,pair.split(','))
    matches=[e for e in events.get(offset(p,x)//4096,[]) if start-2000<=e[0]<=stop+2000 and (e[1],x) in pre]
    if not matches:raise ValueError((trial,p,x,start,stop,raw[:700]))
    _,key,nr=matches[0]; dn=files[key][0]
    assert p=='natural' or dn==5
    w.writerow([trial,r,p,delay,state,x,dn,pre[key,x],nr,start,stop,(stop-start)/1000])
   v.writerow([trial,r,p,delay,state,b[0]-a[0],b[2]-a[2],b[3]-a[3],t,end])
   fp.flush();ft.flush()
   if trial%6==0:print(trial,flush=True)
 (d/'profile').write_text((root/'kprobe_profile').read_text())
proc.stdin.close();proc.wait()
