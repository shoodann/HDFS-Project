from pathlib import Path
p=Path('/sys/kernel/tracing/kprobe_events')
def write(s):
 import os
 fd=os.open(p,os.O_WRONLY|os.O_APPEND)
 try:os.write(fd,(s+'\n').encode())
 finally:os.close(fd)
try:
 write('r:hdfs4/check filemap_get_read_batch nr=+0($arg4):u8')
 print('supported')
finally:
 if Path('/sys/kernel/tracing/events/hdfs4/check').exists():write('-:hdfs4/check')
