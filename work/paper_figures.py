from pathlib import Path
import csv,math,statistics as st
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor,black
root=Path('.');out=root/'figures';out.mkdir(exist_ok=True)
def read(path):return list(csv.DictReader(open(path)))
def figure(name,w=340,h=178):
 c=canvas.Canvas(str(out/(name+'.pdf')),pagesize=(w,h));c.setFont('Helvetica',9);return c
blue=HexColor('#21639A');orange=HexColor('#BF6B28');gray=HexColor('#868686')
def axes(c,x,y,w,h,maxv,ystep,caption):
 c.setStrokeColor(gray);c.setLineWidth(.35)
 for n in range(0,maxv+1,ystep):
  yy=y+n*h/maxv;c.line(x,yy,x+w,yy);c.setFillColor(black);c.drawRightString(x-4,yy-3,str(n))
 c.setFillColor(black);c.drawString(x,y+h+7,caption)
def bar(c,x,y,w,h,col):
 c.setFillColor(col);c.rect(x,y,w,h,fill=1,stroke=0)
def legend(c,items,x,y):
 for label,col in items:
  bar(c,x,y,10,8,col);c.setFillColor(black);c.drawString(x+13,y,label);x+=len(label)*5+26
# Architecture diagram, vector.
c=figure('architecture',340,150)
def box(x,y,w,h,s,col):
 c.setStrokeColor(col);c.setFillColor(HexColor('#F2F5F8'));c.roundRect(x,y,w,h,4,stroke=1,fill=1)
 c.setFillColor(black);c.drawCentredString(x+w/2,y+h/2-3,s)
def line(x,y,X,Y):
 c.setStrokeColor(gray);c.line(x,y,X,Y)
box(115,118,110,22,'HDFS client',blue);box(244,118,87,22,'NameNode',gray)
line(225,129,244,129)
for i in range(5):
 x=7+i*67;box(x,74,58,22,'DN '+str(i+1),orange if i==4 else blue);line(170,118,x+29,96)
box(274,39,58,22,'dm-delay',orange);line(303,74,303,61)
box(274,6,58,22,'Loop disk',orange);line(303,39,303,28)
box(7,6,239,22,'Shared WSL2 CPU, RAM and backing storage',gray);line(246,17,274,17)
c.save()
# all v4 p95 lines/bars with scale
r=read('pilot/v4/v4.1pcD/summary.csv');c=figure('v4_p95',340,180)
axes(c,39,34,290,115,25,5,'Median trial p95 (ms)')
for i,p in enumerate(['natural','forced','ec']):
 for j,delay in enumerate(['0','4','10']):
  x=48+i*97+j*28
  for z,state in enumerate(['cold','hot']):
   n=float(next(a for a in r if a['policy']==p and a['delay']==delay and a['state']==state)['p95_ms'])
   bar(c,x+z*10,34,9,n*115/25,orange if z==0 else blue)
  c.setFillColor(black);c.setFont('Helvetica',8);c.drawCentredString(x+9,23,delay)
 c.setFont('Helvetica',9);c.drawCentredString(81+i*97,10,['Natural RF3','Pinned RF3','EC'][i])
legend(c,[('Evicted',orange),('Preloaded',blue)],195,161);c.save()
# CDF tail from raw traces
rows=read('pilot/v4/v4.B7Mj/requests.csv');c=figure('tlc_ccdf',340,194)
x0,y0,w,h=48,32,280,115
c.setFillColor(black);c.drawString(x0,y0+h+8,'Fraction exceeding latency')
for val in [0,5,10,15,20,25,30]:
 x=x0+w*val/30;c.setStrokeColor(gray);c.setLineWidth(.3);c.line(x,y0,x,y0+h);c.setFillColor(black);c.drawCentredString(x,y0-12,str(val))
for val in [0,.25,.5,.75,1]:
 y=y0+h*val;c.setStrokeColor(gray);c.line(x0,y,x0+w,y);c.drawRightString(x0-5,y-3,f'{val:.2f}')
for pol,col in [('ec',blue),('forced',orange),('natural',gray)]:
 a=sorted(float(r['us'])/1000 for r in rows if r['policy']==pol and r['state']=='cold' and r['delay']=='10')
 c.setStrokeColor(col);c.setLineWidth(1.35);path=c.beginPath();path.moveTo(x0,y0+h)
 for i,v in enumerate(a):
  if v>30:break
  x=x0+w*v/30;path.lineTo(x,y0+h*(1-i/len(a)));path.lineTo(x,y0+h*(1-(i+1)/len(a)))
 path.lineTo(x0+w,y0+h*sum(v>30 for v in a)/len(a));c.drawPath(path)
c.setFillColor(black);c.drawCentredString(188,4,'Latency (ms)');legend(c,[('EC',blue),('Pinned RF3',orange),('Natural',gray)],56,179);c.save()
# V3 exposure and device reads
r=read('pilot/v3/results/summary.csv');c=figure('v3_exposure',340,190)
axes(c,38,28,288,115,200,50,'Median count per 512 requests')
for i,pat in enumerate(['uniform','zipf','parquet']):
 a=next(x for x in r if x['policy']=='ec' and x['workers']=='1' and x['pattern']==pat)
 x=65+i*95
 bar(c,x,28,25,float(a['target_10'])*115/200,gray)
 bar(c,x+29,28,25,float(a['reads_10'])*115/200,blue)
 c.setFillColor(black);c.drawCentredString(x+27,13,pat.title())
legend(c,[('Planned DN5 requests',gray),('Device reads',blue)],42,176);c.save()
# Tables generated from CSV, with all earlier numerical data traceable.
def tab(name,rows):
 macros={'v1_table':'VOneRows','v2_table':'VTwoRows','v3_table':'VThreeRows','v4_table':'VFourRows','tlc_table':'TlcRows'}
 body='\n'.join(' & '.join(map(str,row))+r' \\' for row in rows)
 (out/(name+'.tex')).write_text(r'\newcommand{\%s}{%%'%macros[name]+'\n'+body+'%\n}\n')
def f(x):return f'{float(x):.3f}'
v1=[read('pilot/results/run-'+n+'/summary.csv') for n in ['1797587108','1797587162']]
tab('v1_table',[[a['policy'].upper(),a['shape'],f(a['p50_ms']),f(b['p50_ms']),f(a['p95_ms']),f(b['p95_ms']),f(a['p99_ms']),f(b['p99_ms'])] for a,b in zip(*v1)])
tab('v2_table',[[a['policy'].upper(), ['first','repeat'][int(a['pass'])],a['range'],f(a['median0']),f(a['median10']),f(a['p95_0']),f(a['p95_10']),a['positive_pairs']] for a in read('pilot/v2/results/summary.csv')])
tab('v3_table',[[a['policy'].upper(),a['pattern'],a['workers'],f(a['p95_0']),f(a['p95_10']),f(a['MiBs_0']),f(a['MiBs_10']),a['over10_10']] for a in r])
for n,name in [('v4.1pcD','v4_table'),('v4.B7Mj','tlc_table')]:
 tab(name,[[a['policy'],a['state'],a['delay'],f(a['median_ms']),f(a['p95_ms']),int(float(a['hits'])),int(float(a['misses'])),int(float(a['over10']))] for a in read('pilot/v4/'+n+'/summary.csv')])
print('Generated vector figures and tables')
