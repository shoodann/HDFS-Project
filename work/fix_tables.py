from pathlib import Path
p=Path('hadoop_paper.tex')
s=p.read_text()
names={'v1_table':'VOneRows','v2_table':'VTwoRows','v3_table':'VThreeRows','v4_table':'VFourRows','tlc_table':'TlcRows'}
for n,macro in names.items():
 f=Path('figures')/(n+'.tex')
 rows=f.read_text()
 if not rows.startswith(r'\newcommand'):
  f.write_text(r'\newcommand{\%s}{%%'%macro+'\n'+rows.rstrip()+'%\n}\n')
 call=r'\input{figures/%s.tex}'%n
 if call in s:
  s=s.replace(call,'\\'+macro)
  s=s.replace(r'\begin{document}',call+'\n'+r'\begin{document}',1)
p.write_text(s)
