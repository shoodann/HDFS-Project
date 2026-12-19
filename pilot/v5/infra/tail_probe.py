import contextlib,os
from pathlib import Path
root=Path('/sys/kernel/tracing')
def cmd(text):
 fd=os.open(root/'kprobe_events',os.O_WRONLY|os.O_APPEND)
 try:os.write(fd,(text+'\n').encode())
 finally:os.close(fd)
@contextlib.contextmanager
def probe(keys, mode='full'):
 inst=root/'instances/hdfs5check'
 inst.mkdir()
 names=[]
 try:
  (inst/'tracing_on').write_text('0')
  (inst/'trace_clock').write_text('mono')
  (inst/'buffer_size_kb').write_text('2048')
  fields=' '.join(f'i{j}=+32(+{8+j*8}($arg4)):u64 f{j}=+0(+{8+j*8}($arg4)):x64' for j in range(15))
  definitions=[
   ('batch',f'r512:hdfs5/batch filemap_get_read_batch dev=+16(+56(+0($arg1))):u32 ino=+80(+0($arg1)):u64 idx=$arg2:u64 nr=+0($arg4):u8 {fields}'),
   ('getpages','p:hdfs5/getpages filemap_get_pages dev=+16(+56(+168(+0($arg1)))):u32 ino=+80(+168(+0($arg1))):u64 pos=+8($arg1):u64 count=$arg2:u64'),
   ('getret','r512:hdfs5/getret filemap_get_pages ret=$retval:s32'),
   ('wait', 'p:hdfs5/wait folio_wait_bit_killable dev=+16(+56(+0(+24($arg1)))):u32 ino=+80(+0(+24($arg1))):u64 idx=+32($arg1):u64 flags=+0($arg1):x64 bit=$arg2:u32'),
   ('waitret','r512:hdfs5/waitret folio_wait_bit_killable ret=$retval:s32'),
   ('iosched','p:hdfs5/iosched io_schedule'),
   ('ioret','r512:hdfs5/ioret io_schedule')]
  if mode=='minimal':
   definitions=[('batch', 'r512:hdfs5/batch filemap_get_read_batch dev=+16(+56(+0($arg1))):u32 ino=+80(+0($arg1)):u64 idx=$arg2:u64 nr=+0($arg4):u8 f0=+0(+8($arg4)):x64'), *[item for item in definitions if item[0] in ('iosched','ioret')]]
  for n,definition in definitions:
   cmd(definition);names.append(n)
   ev=inst/'events/hdfs5'/n
   if n not in ('waitret','getret','iosched','ioret'):
    (ev/'filter').write_text(' || '.join(f'(dev == {dev} && ino == {ino})' for dev,ino in keys))
   (ev/'enable').write_text('1')
  # Track target device BIOs (timestamps, not unique request IDs).
  for n in (('block_bio_queue','block_bio_complete') if mode=='full' else ()):
   ev=inst/'events/block'/n
   (ev/'filter').write_text(' || '.join(f'dev == {dev}' for dev in sorted({k[0] for k in keys})))
   (ev/'enable').write_text('1')
  ev=inst/'events/sched/sched_switch'
  (ev/'filter').write_text('prev_comm == "DataXceiver for" || next_comm == "DataXceiver for"')
  (ev/'enable').write_text('1')
  (inst/'tracing_on').write_text('1')
  yield inst
 finally:
  (inst/'tracing_on').write_text('0')
  inst.rmdir()
  for n in reversed(names):cmd('-:hdfs5/'+n)
if __name__=='__main__':
 f=next(Path('/home/hdfslab/hdfs-lab/5/data').rglob('blk_1073741826'))
 st=f.stat();key=(os.major(st.st_dev)<<20|os.minor(st.st_dev),st.st_ino)
 with f.open('rb') as file,probe([key]) as t:
  os.posix_fadvise(file.fileno(),0,0,os.POSIX_FADV_DONTNEED)
  for i in range(2):os.pread(file.fileno(),65536,0)
  print((t/'trace').read_text()[-2500:])
