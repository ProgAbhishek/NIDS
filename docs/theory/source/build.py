from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
import pymupdf as pdf
from PIL import Image
pages=[p.strip().splitlines() for p in open('docs/theory/source/book.txt',encoding='utf8').read().split('~')]
file='docs/theory/NIDS.pdf'
c=Canvas(file,pagesize=(595,842));c.setTitle('NIDS | Network Intrusion Detection Systems')
N='#102A40';T='#007369';M='#89E8CF';W='#FFFFFF';L='#E6F5F1';B='Helvetica-Bold';H='Helvetica'
def box(x,y,w,h,k):
 c.setFillColor(k);c.rect(x,y,w,h,stroke=0,fill=1)
def t(x,y,s,z=11,f=H,k=N):
 c.setFillColor(k);c.setFont(f,z);c.drawString(x,y,s)
box(0,0,595,842,N)
t(48,770,'NETWORK SECURITY     /     STUDY EDITION',11,B,M)
t(43,620,'NIDS',114,B,W)
t(50,560,'Network Intrusion',37,B,W);t(50,515,'Detection Systems',37,B,W)
t(51,464,'From packets to machine learning decisions',18,H,M)
for i in range(41):
 h=12+(i*47%83)*(1+int(12<i<24))
 box(52+i*12,259-h/2,5,h,M if i%4 else '#FFAB73')
t(50,92,'UNSW-NB15    /    LOGISTIC REGRESSION    /    RANDOM FORESTS',11,B,W)
c.showPage()
t(48,782,'NIDS     /     READING GUIDE',10,B,T);t(48,723,'Contents',34,B)
t(48,690,'Select a chapter to jump to it. Try the closing question before checking the key.',12)
for i,p in enumerate(pages):
 y=642-i*26
 t(48,y,'%02d'%(i+1),10,B,T);t(88,y,p[0],13,B if i in [0,3,6,8,13,16,18,19,21] else H);t(521,y,str(i+3),11,B,T)
 c.linkRect('',str(i),(44,y-5,547,y+15),relative=0,thickness=0)
c.showPage()
for i,p in enumerate(pages):
 c.bookmarkPage(str(i));c.addOutlineEntry(p[0],str(i))
 t(48,795,'NIDS    /    '+('CHAPTER %02d'%(i+1) if i<19 else 'APPENDIX'),10,B,T)
 t(48,741,p[0],26,B)
 box(48,718,499,2,T)
 def run(z,draw):
  y=687
  for s in p[1:]:
   a=s[0]
   if a in '|@':
    row=s[1:].split('|')
    if a=='@':head=True
    else:head=s.startswith(('|OSI','|Elapsed','|Approach','|Family','|Field','|Quantity','|Tree','|Actual class','|Outcome','|Experiment'))
    if draw:
     for j,v in enumerate(row):
      x=48+j*167
      box(x,y-7,165,23,N if head else L)
      t(x+7,y,v,min(10,1500/c.stringWidth(v,B,10)),B if head else H,W if head else N)
    y-=25
   elif a in '#!':
    y-=6
    if draw:
     t(48,y,s[1:].split('|')[0],13,B,T)
     if a=='!':c.linkURL(s.split('|')[1],(48,y-3,548,y+14))
    y-=21
   else:
    q=a=='?'
    if q:s='CHECK    /    '+s[1:]
    lines=simpleSplit(s,B if q else 'Times-Roman',z-1 if q else z,470 if q else 498)
    if q:
     y-=10
     if draw:box(48,y-len(lines)*z*1.29,499,len(lines)*z*1.29+21,L)
    for line in lines:
     if draw:t(60 if q else 48,y,line,z-1 if q else z,B if q else 'Times-Roman',T if q else N)
     y-=z*1.29
    y-=10
  return y
 z=14
 while run(z,False)<57:z-=.25
 print(i+1,z,round(run(z,True)))
 t(48,30,'NETWORK INTRUSION DETECTION SYSTEMS',8,B,T);t(526,30,str(i+3),10,B)
 c.showPage()
c.save()
d=pdf.open(file)
