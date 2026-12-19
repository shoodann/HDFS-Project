import time,json,urllib.request,pathlib,concurrent.futures
P=pathlib.Path
def read(p):
 try:return P(p).read_text()
 except OSError:return ''
def sample(port):
 try:
  with urllib.request.urlopen(f'http://127.0.0.1:{port}/jmx',timeout=.8) as r:
   return {b['name']:{k:v for k,v in b.items() if isinstance(v,(float,int))} for b in json.load(r)['beans'] if any(x in b['name'] for x in ['JvmMetrics','DataNodeActivity','FSNamesystem','OperatingSystem','RpcActivity','GarbageCollector'])}
 except Exception as e:return str(e)
ports=[19001,*range(19201,19206)]
with concurrent.futures.ThreadPoolExecutor(6) as pool:
 while True:
  t=time.monotonic()
  row={'epoch_us':time.time_ns()//1000}
  for key in ['diskstats','meminfo','net/dev','pressure/io','pressure/cpu','pressure/memory','vmstat']:
   row[key]=read('/proc/'+key)
  row['cpu']=read('/proc/stat').splitlines()[0]
  row['processes']={str(p):{k:read(p/k) for k in ['stat','io','status']} for p in P('/proc').glob('[0-9]*') if read(p/'comm').strip()=='java'}
  row['jmx']=dict(zip(ports,pool.map(sample,ports)))
  row['elapsed']=time.monotonic()-t
  print(json.dumps(row),flush=True)
  time.sleep(max(0,1-row['elapsed']))
