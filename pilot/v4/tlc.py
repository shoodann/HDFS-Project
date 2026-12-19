import sys,io,hashlib,pathlib,csv
sys.path.insert(0,'work/arrow')
import pyarrow.parquet as pq
p=pathlib.Path('work/tlc-v4.parquet')
ranges=[]
class Reader(io.BytesIO):
 def read(self,n=-1):
  a=self.tell();b=super().read(n);ranges.append((a,len(b)));return b
b=p.read_bytes()
pf=pq.ParquetFile(Reader(b),pre_buffer=False)
t=pf.read(columns=['trip_distance','fare_amount','tpep_pickup_datetime','PULocationID','DOLocationID','total_amount','tip_amount','passenger_count'],use_threads=False)
pages=list(dict.fromkeys(i for a,n in ranges for i in range(a//65536,(a+n+65535)//65536) if i<1008 and i%48>=32))
print(hashlib.sha256(b).hexdigest(),t.shape,len(ranges),len(pages))
pathlib.Path('pilot/v4/tlc-pages').write_text('\n'.join(str((129<<20)+65536*i) for i in pages))
with open('pilot/v4/tlc-ranges.csv','w',newline='') as f:csv.writer(f).writerows(ranges)
