import os,sys,subprocess as sp,random,time,csv,mmap,ctypes as ct,contextlib,itertools
from pathlib import Path
from tail_probe import probe,root
d=Path(sys.argv[1]);base=Path('/home/hdfslab/hdfs-lab')
f=next((base/'5/data').rglob('blk_-9223372036854775790'))
st=f.stat();key=(os.major(st.st_dev)<<20|os.minor(st.st_dev),st.st_ino)
fd=os.open(f,os.O_RDONLY);m=mmap.mmap(fd,0,access=mmap.ACCESS_COPY)
lib=ct.CDLL(None,use_errno=True)
def offset(x):return x//3145728*1048576+x%1048576
def resident(x):
 vec=(ct.c_ubyte*16)()
 assert lib.mincore(ct.c_void_p(ct.addressof(ct.c_char.from_buffer(m,offset(x)))),65536,vec)==0
 return sum(v&1 for v in vec)
proc=sp.Popen(['runuser','-u','hdfslab','--','taskset','-c','0-3','java','-cp',os.environ['CLASSPATH'],'-Xmx512m','Read4'],stdin=sp.PIPE,stdout=sp.PIPE,text=True)
assert proc.stdout.readline().strip()=='READY'
pp=list(map(int,Path('pilot/v4/tlc-pages').read_text().split()))
assert len(pp)>=192
modes=['off','minimal','full']
try:
 with (d/'reads.csv').open('w') as fp:
  w=csv.writer(fp);w.writerow('round trial dose mode chunk id pos start end us resident'.split())
  trial=0
  for r in range(12):
   rng=random.Random(8712+r);doses=[0,10];rng.shuffle(doses)
   for dose in doses:
    sp.run(['bash','pilot/storage.sh',str(dose)],stdout=(d/'map').open('a'),check=True)
    # All modes traverse identical address windows; balance six orders across two passes.
    order=list(itertools.permutations(modes))[r%6]
    for chunk in range(9):
     positions=[pp[(r*37+chunk*19+j)%len(pp)] for j in range(192)]
     for mode in order:
      trial+=1
      os.fsync(fd);os.posix_fadvise(fd,0,0,os.POSIX_FADV_DONTNEED)
      pre=[resident(x) for x in positions]
      with (probe([key],mode) if mode!='off' else contextlib.nullcontext()) as inst:
       if inst:(inst/'trace').write_text('')
       proc.stdin.write('ec '+' '.join(map(str,positions))+'\n');proc.stdin.flush()
       pairs=proc.stdout.readline().split();assert len(pairs)==192
       if inst:
        (d/f'{trial}.trace').write_text((inst/'trace').read_text())
        (d/f'{trial}.profile').write_text((root/'kprobe_profile').read_text())
      for j,(x,pair,n) in enumerate(zip(positions,pairs,pre)):
       a,b=map(int,pair.split(','));w.writerow([r,trial,dose,mode,chunk,j,x,a,b,(b-a)/1000,n])
      fp.flush()
    print('round',r+1,'dose',dose,flush=True)
finally:proc.stdin.close();proc.wait(timeout=5)
