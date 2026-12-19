from pathlib import Path
import hashlib,subprocess,concurrent.futures,datetime
d=Path('references');d.mkdir(exist_ok=True)
rows="""hdfs|HDFS.pdf|https://doi.org/10.1109/MSST.2010.5496972
limits|HDFS_Limits-2.pdf|https://www.usenix.org/system/files/login/articles/1908-shvachko.pdf
pan|CurrentDFS-3.pdf|https://arxiv.org/abs/2403.15701
gunawi|gunawi.pdf|https://www.usenix.org/system/files/conference/fast18/fast18-gunawi.pdf
okapi|okapi.pdf|https://www.usenix.org/system/files/osdi25-athlur.pdf
less|less.pdf|https://www.usenix.org/system/files/fast26-cheng.pdf
hubspot|hubspot.html|https://hubspot.engineering/blog/hedging-erasure-coded-reads-in-hdfs/
ec|ec.html|https://hadoop.apache.org/docs/r3.5.0/hadoop-project-dist/hadoop-hdfs/HDFSErasureCoding.html
delay|delay.html|https://docs.kernel.org/6.2/admin-guide/device-mapper/delay.html
price|price.html|https://docs.hetzner.com/de/general/infrastructure-and-availability/price-adjustment/""".splitlines()
def fetch(row):
 k,f,u=row.split('|');p=Path(f) if k in ('hdfs','limits','pan') else d/f
 if not p.exists() and p.parent==d:
  tmp=p.with_suffix('.part')
  import urllib.request
  try:
   alt={'hubspot':'https://product.hubspot.com/blog/hedging-erasure-coded-reads-in-hdfs','price':'https://docs.hetzner.com/general/infrastructure-and-availability/price-adjustment/'}
   u=alt.get(k,u)
   tmp.write_bytes(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=15).read())
  except Exception as e: print(k,e)
  else:
   b=tmp.read_bytes()
   if b.startswith(b'%PDF') if f.endswith('pdf') else b'<html' in b.lower():tmp.replace(p)
 return '\t'.join([k,u,str(p),hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else 'URL_ONLY',str(datetime.date.today())])
with concurrent.futures.ThreadPoolExecutor(7) as pool:
 (d/'manifest.tsv').write_text('key\turl\tproject_path\tsha256_or_status\tchecked\n'+'\n'.join(pool.map(fetch,rows)),encoding='utf8')
