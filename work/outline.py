from pathlib import Path
import re,shutil,csv,hashlib
p=Path('hadoop_paper.tex')
backup=Path('work/IEEE-original.tex')
if not backup.exists():shutil.copy2(p,backup)
s=backup.read_text().split(r'\begin{document}')[0].replace(r'\IEEEoverridecommandlockouts',r'%\IEEEoverridecommandlockouts')
s+=r'''\usepackage{url}
\begin{document}
\title{Characterizing Tail Latency in Erasure-Coded HDFS under Fail-Slow Storage}
\author{\IEEEauthorblockN{Anonymous Authors}}
\maketitle
\begin{abstract}
% Write after the paired analysis. Include uncertainty and scope.
This study asks how a slow but responsive storage node affects positioned reads in HDFS. The proposed experiment holds request size constant and varies whether a request crosses a cell boundary.
\end{abstract}
\begin{IEEEkeywords}
HDFS, erasure coding, tail latency, fail-slow storage
\end{IEEEkeywords}
'''
for row in '''Introduction|Motivation|Research Questions and Contributions
Background|The HDFS Read Path|Replication and Erasure Coding|The Storage Path
Related Work|Metadata and Scalability|Fail-Slow Behavior|Striping, Repair and Hedging
Research Questions and Design|Competing Explanations|Exposure and Matched Comparisons
Experimental Setup|Cluster and Dataset|Storage Delay Calibration|Workload and Instrumentation|Statistical Analysis
Results|Intervention Checks|Latency by Policy|Cell Boundaries|Exposure and Load
Controlled Comparisons and Sensitivity Analysis|Cache and Parity Controls|Queueing and Tracing Overhead
Discussion and Takeaways|Interpretation|Operational Implications
Threats to Validity|Measurement Limits|Generalization
Conclusion|'''.splitlines():
 a,*b=row.split('|')
 s+='\\section{'+a+'}\n'
 for x in b:
  if x:s+='\\subsection{'+x+'}\n'
  s+=dict([('The HDFS Read Path',r'The client obtains block locations from the NameNode and reads data from DataNodes~\cite{hdfs}.'),('Replication and Erasure Coding',r'We plan to use the RS-3-2-1024k policy~\cite{ec}.'),('Metadata and Scalability',r'File count and internal traffic affect NameNode load~\cite{limits}.'),('Fail-Slow Behavior',r'Production studies document hardware that remains available while its performance deteriorates~\cite{gunawi}.'),('Striping, Repair and Hedging',r'We distinguish striping design~\cite{okapi}, repair efficiency~\cite{less} and client hedging in an industrial deployment~\cite{hubspot}.'),('Storage Delay Calibration',r'We plan to introduce block read delays with the Linux device mapper~\cite{delay}.')]).get(x,'% Follow PAPER_PLAN.md. Add verified evidence only.')+'\n'
s+=r'''\bibliographystyle{IEEEtran}
\bibliography{references/library}
\end{document}
'''
keys=set(re.findall(r'@\w+\{(\w+),',Path('references/library.bib').read_text()))
assert set(re.findall(r'\\cite\{(\w+)\}',s))<=keys
assert s.count('{')==s.count('}')
m=Path('references/manifest.tsv')
m.write_text(m.read_text().replace('https://docs.hetzner.com/general','https://docs.hetzner.com/de/general'))
rows=list(csv.DictReader(m.open(),delimiter='\t'))
assert keys=={r['key'] for r in rows}
for r in rows:
 if r['sha256_or_status']!='URL_ONLY':assert hashlib.sha256(Path(r['project_path']).read_bytes()).hexdigest()==r['sha256_or_status']
p.write_text(s)
print(len(keys),s.count('\\section{'),len(Path('PAPER_PLAN.md').read_text(encoding='utf8').split()))
