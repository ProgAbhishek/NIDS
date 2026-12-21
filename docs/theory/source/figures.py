from math import atan2,cos,sin,exp
O='#B44622';P='#FAE8DB';G='#EDF2F6'
def line(x,y,u,v,k=T,w=1.6,arrow=False):
 c.setStrokeColor(k);c.setLineWidth(w);c.line(x,y,u,v)
 if arrow:
  a=atan2(v-y,u-x)
  for d in [-.5,.5]:c.line(u,v,u-7*cos(a+d),v-7*sin(a+d))
def label(x,y,s,z=11,k=N):
 t(x-c.stringWidth(s,B,z)/2,y-4,s,z,B,k)
def node(x,y,s,w=122,k=N):
 box(x-w/2,y-16,w,32,k);label(x,y,s,min(11,(w-10)*10/c.stringWidth(s,B,10)),W)
def dot(x,y,k=T,r=4):
 c.setFillColor(k);c.circle(x,y,r,fill=1,stroke=0)
def fig(s):
 c.saveState();c.translate(47,352);box(0,0,501,210,'#F4F8FA')
 a,*d=s.split('|')
 def ar(x,y,u,v,k=T):line(x,y,u,v,k,1.8,True)
 if a=='path':
  for j,v in enumerate(d):
   x=66+j*123;node(x,104,v,101,T if j==3 else N);label(x,151,str(j+1),12,T)
   if j<3:ar(x+51,104,x+71,104)
 elif a=='seq':
  m=3 if len(d)==7 and d[2][0].isalpha() else 2
  xs=[70,250,430] if m==3 else [95,405]
  for x,v in zip(xs,d):node(x,183,v);line(x,165,x,12,'#ABC3CC')
  for j,v in enumerate(d[m:]):
   x,u=[xs[int(i)] for i in v[:2]];y=142-j*30
   ar(x,y,u,y,T if x<u else O);label((x+u)/2,y+10,v[3:],10)
 elif a=='time':
  for y,v in [(150,'Client'),(57,'Server')]:label(45,y,v);line(85,y,475,y)
  for j,(x,v) in enumerate(zip([110,195,280,450],[100,300,100,500])):
   ar(x,149 if j%2==0 else 58,x,58 if j%2==0 else 149,T if j%2==0 else O)
   label(x,178,str(v)+' B');label(x,29,str(j*.25 if j<3 else 1)+' s')
 elif a in ['tree','forest']:
  if a=='forest':d=['One flow','Tree A','Tree B','Tree C','0.51','0.52','0.05']
  node(250,178,d[0],155)
  for j,x in enumerate([88,250,412]):
   ar(250,161,x,123);node(x,105,d[j+1],145,T);label(x,68,d[j+4])
   if a=='forest':ar(x,56,250,39)
  if a=='forest':node(250,22,'Average  0.36',132,O)
 elif a=='net':
  for x,y,v in [(90,169,'Internet'),(250,169,'Gateway'),(250,94,'Local switch'),(414,132,'Sensor'),(108,29,'Laptop'),(393,29,'Printer')]:node(x,y,v)
  line(151,169,189,169);line(250,152,250,111);line(250,78,108,45);line(250,78,393,45)
  c.setDash(3,3);ar(250,132,352,132,O);c.setDash();label(302,145,'Copy',10,O)
 elif a=='bars':
  for j in range(5):
   y=172-j*34;label(62,y,d[j*2]);v=int(d[j*2+1]);box(127,y-9,v,18,T if j<4 else O);label(154+v,y,str(v))
 elif a=='window':
  box(156,70,325,76,'#D6EEE9')
  for j,v in enumerate('TTXTXTT'):
   x=60+65*j;dot(x,108,T if v=='T' else N,19);label(x,108,v,12,W)
  label(318,167,'Five most recent requests');label(250,39,'T = timetable      X = other service      /      newest at right')
 elif a=='split':
  x=30
  for v,n,k in [('Training',70,N),('Validation',20,T),('Test',10,O)]:
   w=n*4.4;box(x,78,w,54,k);label(x+w/2,105,str(n),14,W);label(x+w/2,156,v);x+=w
  label(250,44,'100 records in total')
 elif a=='prep':
  for y,v,q,r in [(151,'Train   2, 4','Learn mean 3','Output  -1, +1'),(50,'Future   6','Use mean 3','Output  +3')]:
   for x,l in zip([83,250,417],[v,q,r]):node(x,y,l,135,T if x==250 else N)
   for x in [153,320]:ar(x,y,x+27,y)
  ar(250,134,250,68,O);label(329,101,'Keep fixed',10,O)
 elif a=='curve':
  for j in [0,.5,1]:
   y=35+j*146;line(51,y,458,y,'#B7CFD5',1);label(28,y,str(j))
  for j in range(-4,5):label(251+j*50,16,str(j))
  for j in range(401):
   y=35+146/(1+exp(-(j-200)/50))
   if j:line(50+j,old,51+j,y,T,3)
   old=y
  dot(291,136,O,5);label(345,116,'(0.8, 0.69)',11,O);label(90,194,'Score');label(472,16,'z')
 elif a=='fork':
  node(250,170,'Duration <= 2 seconds?',190)
  for x,v,l in [(126,'Yes','1 attack, 4 normal'),(374,'No','4 attacks, 1 normal')]:
   ar(250,153,x,93);label(x,126,v);node(x,75,l,175,T);label(x,34,'Score 0.20' if x==126 else 'Score 0.80')
 elif a=='matrix':
  for x,v in [(210,'Alert'),(388,'No alert')]:label(x,181,v)
  for y,v in [(132,'Attack'),(65,'Normal')]:label(62,y,v)
  for j,v in enumerate(['90   TP','10   FN','20   FP','880   TN']):
   x=210+j%2*178;y=132-j//2*67;box(x-87,y-31,174,62,T if j in [0,3] else O);label(x,y,v,16,W)
 elif a=='queue':
  for y,v,f in [(143,'10% attacks',.909),(81,'0.1% attacks',.083)]:
   label(70,y,v);box(135,y-17,335,34,O);box(135,y-17,335*f,34,T);label(300,y,str(round(f*100,1))+'% true',11,W)
  label(170,31,'True alerts',11,T);label(320,31,'False alerts',11,O)
 elif a=='fold':
  for y,v,l in [(137,'ABCABC','Mixed'),(72,'AABBCC','Grouped')]:
   label(58,y,l)
   for j,h in enumerate(v):node(129+60*j,y,h,53,T if j<4 else O)
  label(218,181,'Training');label(398,181,'Test')
 elif a=='drift':
  c.setDash(4,3);line(250,26,250,180,O);c.setDash();label(202,186,'Rollout',10,O)
  for j,v in enumerate([2,3,2,4,20,22,19,21]):
   x=55+55*j;y=43+5*v
   if j:line(x-55,old,x,y)
   dot(x,y);old=y;label(x,y+16,str(v)+'%');label(x,20,'Day '+str(j+1),10)
 c.restoreState()
less=[p.strip().splitlines() for p in open('docs/theory/source/lessons.txt',encoding='utf8').read().split('~')]
def lesson(i):
 title,intro,graphic,caption,first,sub,*body=less[i]
 t(47,793,'ILLUSTRATED EXAMPLE    /    %02d'%i if i else 'START HERE    /    THE BASICS',10,B,T)
 t(47,743,title,25,B)
 def para(y,v,z=13,f='Times-Roman',k=N):
  for l in simpleSplit(v,f,z,499):
   t(47,y,l,z,f,k);y-=1.25*z
  return y-10
 assert para(704,intro)>558
 fig(graphic)
 y=para(331,caption,10.5,B,T)
 y=para(y-5,first)
 t(47,y-5,sub,14,B,T);y-=29
 for v in body:y=para(y,v)
 print('example',i,round(y));assert y>35
 t(47,30,'NETWORK INTRUSION DETECTION SYSTEMS',8,B,T);t(526,30,str(c.getPageNumber()),10,B)
 c.showPage()
lesson(0)
