import os,contextlib
from pathlib import Path
root=Path('/sys/kernel/tracing')
def command(s):
 fd=os.open(root/'kprobe_events',os.O_WRONLY|os.O_APPEND)
 try:os.write(fd,(s+'\n').encode())
 finally:os.close(fd)
@contextlib.contextmanager
def trace(inodes):
 inst=root/'instances/hdfslab4'
 inst.mkdir()
 try:
  (inst/'trace_clock').write_text('mono')
  command('r512:hdfs4/batch filemap_get_read_batch dev=+16(+56(+0($arg1))):u32 ino=+80(+0($arg1)):u64 idx=$arg2:u64 nr=+0($arg4):u8')
  ev=inst/'events/hdfs4/batch'
  (ev/'filter').write_text(' || '.join(f'(dev == {dev} && ino == {ino})' for dev,ino in inodes))
  (ev/'enable').write_text('1')
  yield inst
 finally:
  (inst/'tracing_on').write_text('0')
  inst.rmdir()
  if (root/'events/hdfs4/batch').exists():command('-:hdfs4/batch')
if __name__=='__main__':
 f=next(Path('/home/hdfslab/hdfs-lab/5/data').rglob('blk_1073741826'))
 with f.open('rb') as file,trace([(254<<20,f.stat().st_ino)]) as inst:
  fd=file.fileno()
  os.posix_fadvise(fd,0,0,os.POSIX_FADV_DONTNEED)
  for i in range(2):os.pread(fd,65536,0)
  print((inst/'trace').read_text()[-850:])
