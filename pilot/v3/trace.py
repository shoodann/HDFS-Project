import sys,io,random,pathlib,itertools
sys.path.insert(0,'work/arrow')
import pyarrow as pa,pyarrow.parquet as pq
d=pathlib.Path('pilot/v3/input');d.mkdir(exist_ok=True)
r=random.Random(37)
f=io.BytesIO()
schema=pa.schema([(k,pa.int64()) for k in ['time','distance','fare','zone']])
with pq.ParquetWriter(f,schema,compression=None,use_dictionary=False) as w:
 for _ in range(120):
  w.write_table(pa.Table.from_arrays([pa.Array.from_buffers(pa.int64(),16384,[None,pa.py_buffer(r.randbytes(131072))]) for k in schema],schema=schema))
ranges=[]
class Reader(io.BytesIO):
 def read(self,n=-1):
  a=self.tell();b=super().read(n);ranges.append((a,len(b)));return b
pf=pq.ParquetFile(Reader(f.getvalue()),pre_buffer=False)
t=pf.read(columns=['distance','fare'],use_threads=False)
print(pa.__version__,t.shape,len(ranges))
(d/'ranges.csv').write_text('offset,length\n'+''.join(f'{a},{b}\n' for a,b in ranges))
pages=[i for a,b in ranges for i in range(a//65536,(a+b+65535)//65536)]
assert max(pages)<1008
order=[]
for i in range(6):
 rng=random.Random(100+i)
 ranks=list(range(1008));rng.shuffle(ranks)
 for name,seq in [('uniform',rng.choices(ranks,k=512)),('zipf',rng.choices(ranks,weights=[x**-1.2 for x in range(1,1009)],k=512)),('parquet',[pages[(j+i*89)%len(pages)] for j in range(512)])]:
  (d/f'{i}{name}').write_text(''.join(str((129<<20)+x*65536)+'\n' for x in seq))
 groups=list(itertools.product(['rf','ec'],['uniform','zipf','parquet'],[1,8]));rng.shuffle(groups)
 for p,n,c in groups:
  for x in ([0,10] if i%2==0 else [10,0]):order.append(f'{i}_{p}_{n}_{c}_{x}')
(d/'order').write_text('\n'.join(order)+'\n')
