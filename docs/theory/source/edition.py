s=open('docs/theory/source/build.py').read().replace('NIDS.pdf','NIDS-Illustrated.pdf').replace('STUDY EDITION','ILLUSTRATED EDITION').replace('Select a chapter to jump to it. Try the closing question before checking the key.','Start on page 3. Each lesson is followed by an illustrated example.').replace('str(i+3)','str(4+i+min(i,19))')
s=s.replace('c.showPage()\nfor i,p','c.showPage()\nexec(open("docs/theory/source/figures.py").read())\nfor i,p').replace('c.showPage()\nc.save()', 'c.showPage()\n if i<19:lesson(i+1)\nc.save()').replace('6*213','8*213').replace('900,852','900,1704').replace('check.png','new.png')
s=s.replace("file='docs", "pages.extend(p.strip().splitlines() for p in open('docs/theory/source/gloss.txt').read().split('~') if p.strip())\nfile='docs").replace('642-i*26','658-i*25')
exec(s)
for i,p in enumerate(d):
 for w in p.get_text("words"):
  assert w[2]<565,(i,w)
print(len(d),[x["page"]+1 for x in d[1].get_links()])
