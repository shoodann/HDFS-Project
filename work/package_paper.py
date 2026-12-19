from pathlib import Path
import zipfile,re,hashlib,csv
root=Path('.')
tex=Path('hadoop_paper.tex').read_text()
bib=Path('references/library.bib').read_text()
keys=set(re.findall(r'@\w+\{(\w+),',bib))
used={k for m in re.findall(r'\\cite\{([^}]+)\}',tex) for k in m.split(',')}
assert used<=keys
labels=set(re.findall(r'\\label\{([^}]+)\}',tex))
assert set(re.findall(r'\\ref\{([^}]+)\}',tex))<=labels
targets=[Path(x) for x in re.findall(r'\\(?:includegraphics(?:\[[^\]]+\])?|input)\{([^}]+)\}',tex)]
assert len(targets)==9 and all(p.is_file() for p in targets)
for d in ('pilot/v4/v4.1pcD','pilot/v4/v4.B7Mj'):
 folder=Path(d)
 for row in (folder/'SHA256SUMS').read_text().splitlines():
  sha,name=row.split('  ',1)
  assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==sha,(d,name)
with zipfile.ZipFile('HDFS_Overleaf.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in [Path('hadoop_paper.tex'),Path('references/library.bib'),*targets]:
  z.write(p,p.as_posix())
with zipfile.ZipFile('HDFS_Overleaf.zip') as z:
 assert z.testzip() is None
 print('ZIP contents',z.namelist())
print('Validated figure and table paths, references, V4 hashes and ZIP integrity.')
