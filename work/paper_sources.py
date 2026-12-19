from pathlib import Path
import urllib.request as u, hashlib, datetime
sources={
'dong':('https://www.usenix.org/system/files/atc25-dong.pdf','dong.pdf'),
'xia':('https://www.usenix.org/system/files/conference/fast15/fast15-paper-xia.pdf','xia.pdf'),
'filemap':('https://raw.githubusercontent.com/torvalds/linux/v6.6/mm/filemap.c','filemap.c'),
'mincore':('https://man7.org/linux/man-pages/man2/mincore.2.html','mincore.html'),
'survey':('https://keyuncheng.github.io/files/publications/tos24ecsurvey.pdf','survey.pdf'),
}
m=Path('references/manifest.tsv')
lines=m.read_text().splitlines()
for key,(url,name) in sources.items():
 path=Path('references')/name
 try:
  if not path.exists():path.write_bytes(u.urlopen(url,timeout=20).read())
  if name.endswith('.pdf'):assert path.read_bytes().startswith(b'%PDF')
  status=hashlib.sha256(path.read_bytes()).hexdigest()
 except Exception as e:
  print(key,e);status='URL_ONLY'
 lines=[x for x in lines if not x.startswith(key+'\t')]
 lines.append('\t'.join([key,url,str(path),status,str(datetime.date.today())]))
key='tlc';p=Path('work/tlc-v4.parquet')
lines=[x for x in lines if not x.startswith(key+'\t')]
lines.append('\t'.join([key,'https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2025-01.parquet',str(p),hashlib.sha256(p.read_bytes()).hexdigest(),str(datetime.date.today())]))
m.write_text('\n'.join(lines)+'\n')
