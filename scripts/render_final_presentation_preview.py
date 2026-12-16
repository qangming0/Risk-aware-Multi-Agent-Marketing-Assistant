"""Render a source-layout PDF preview; does NOT claim Office rendering of the PPTX."""
from pathlib import Path
import json
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from PIL import Image
R=Path(__file__).resolve().parents[1];O=R/'output/presentation';slides=json.loads((O/'slide-content.json').read_text());font=Path('/usr/share/fonts/truetype/dejavu')
pdfmetrics.registerFont(TTFont('VI',str(font/'DejaVuSans.ttf')));pdfmetrics.registerFont(TTFont('VIBold',str(font/'DejaVuSans-Bold.ttf')))
W,H=960,540;c=canvas.Canvas(str(O/'CS311_Final_Presentation.pdf'),pagesize=(W,H));c.setTitle('CS311 Final Presentation — source-layout preview');c.setAuthor('CS311 project team')
def text(txt,x,y,size=20,bold=False,width=855):
 f='VIBold' if bold else 'VI';c.setFont(f,size);c.setFillColorRGB(.09,.23,.31)
 for para in txt.split('\n'):
  line=''
  for word in para.split():
   test=(line+' '+word).strip()
   if pdfmetrics.stringWidth(test,f,size)>width and line:c.drawString(x,y,line);y-=size*1.25;line=word
   else:line=test
  if line:c.drawString(x,y,line);y-=size*1.25
 return y
for s in slides:
 c.setFillColorRGB(1,1,1);c.rect(0,0,W,H,fill=1,stroke=0);text('CS311 · NHÓM 8 · AI AGENT COORDINATION',40,510,11,True);text(s['title'],40,462,30,True)
 for j,b in enumerate(s['bullets']):text('• '+b,54,365-j*55,21 if s['slide']!=1 else 18)
 for j,name in enumerate(s['figures']):
  p=R/'docs/report/figures/final'/name;im=Image.open(p);w=864 if len(s['figures'])==1 else 432;h=324;scale=min(w/im.width,h/im.height);iw,ih=im.width*scale,im.height*scale;x=47+j*432+(w-iw)/2;y=72+(h-ih)/2;c.drawImage(ImageReader(im),x,y,iw,ih)
 text(s['note'],40,48,11,width=870);text('Source-layout preview · Office rendering pending',40,14,8,width=800);text(f"{s['slide']:02} / 16",883,14,9,width=80);c.showPage()
c.save();print('16-page source-layout PDF preview generated; not an Office-render verification.')
