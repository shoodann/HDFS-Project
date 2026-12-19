import os,pathlib
for p in (pathlib.Path.home()/'hdfs-lab').glob('[1-5]/data/current/**/blk_*'):
 if p.is_file() and not p.name.endswith('.meta'):
  with p.open('rb') as f:
   os.fsync(f.fileno())
   os.posix_fadvise(f.fileno(),0,0,os.POSIX_FADV_DONTNEED)
