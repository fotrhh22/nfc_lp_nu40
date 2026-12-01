from pathlib import Path
import json,csv,shutil
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[3];O=R/'projects/lp-player/design/current';v=json.loads((R/'projects/lp-player/design/current/validation.json').read_text())
F='/System/Library/Fonts/AppleSDGothicNeo.ttc'
def font(s):return ImageFont.truetype(F,s)
im=Image.new('RGB',(1640,1900),'#f7f6f2');d=ImageDraw.Draw(im)
def text(x,y,t,s=24,c='#263e48'):d.multiline_text((x,y),t,font=font(s),fill=c,spacing=7)
text(70,35,'NFC LP · 보조배터리 반영 배치도',44);text(70,100,'248 × 238 × 75mm 본체 | 전면이 위쪽 | 최신 CAD 좌표 기준',29)
text(70,144,'전면 왼쪽 버튼 · 오른쪽 TFT / 브레드보드1 아래 A1665 배치',24)
ox,oy,sc=100,260,4.8
P=lambda x,y:(ox+x*sc,oy+y*sc)
def box(x,y,w,h,fill,label='',size=24,outline='#314853'):
 a,b=P(x,y);d.rectangle((a,b,a+w*sc,b+h*sc),fill=fill,outline=outline,width=2)
 if label:
  bb=d.multiline_textbbox((0,0),label,font=font(size),spacing=5);tw,th=bb[2]-bb[0],bb[3]-bb[1];d.multiline_text((a+(w*sc-tw)/2,b+(h*sc-th)/2),label,font=font(size),fill='#263e48',align='center',spacing=5)
box(0,0,248,238,'#dbcba9');d.line([P(124,0),P(124,238)],fill='#a89c83',width=2)
# Real floor powerbank outline, then semi-transparent/hatched upper electronics footprint.
box(13.5,14,102,71,'#bfc4ec','',23)
for yy in range(17,84,5):
 a,b=P(14,yy);d.line((a,b,a+99*sc,b),fill='#929bcc',width=1)
box(41,18,166,55,'#dfe9e4','',24)
box(52,36,20,20,'#5599a9','DF',20);box(86,30,110,30,'#5599a9','NU40',28)
text(*P(43,19),'보드1 · 166×55 · z16',21)
text(*P(16,75),'A1665 · 102×71 (아래층)',22,'#424c8b')
box(30,3,81,6,'#a9c6c9','',15)
for x in [40.5,70.5,100.5]:
 a,b=P(x,6);d.ellipse((a-10,b-10,a+10,b+10),fill='#397f92')
text(*P(42,-10),'버튼 3개',21)
box(136,3,86,7,'#4694a8','',20);text(*P(151,-10),'TFT 86×50',21)
# Reference rotation envelope is now 150mm test LP, unlike attached old 105mm.
a,b=P(35,44);d.ellipse((a,b,a+150*sc,b+150*sc),outline='#b56858',width=3);text(*P(39,87),'LP Ø150 · 상부 회전 영역',22,'#9b5549')
box(132.5,89,40,60,'#62a2b3','RC522\n40×60',24)
a,b=P(104.5,105.5);d.ellipse((a,b,a+27*sc,b+27*sc),fill='#8b969c',outline='#344c56',width=2);text(*P(94,136),'모터 Ø27',23)
box(186,78,55,83,'#dfe9e4','보드2\n55×83',24)
box(10.5,145,82,82,'#afbbc0','스피커\n82×82×46',28)
box(108.5,177,40,32,'#569bad','ULN2003\n40×32',21)
box(163.5,171,50,40,'#d2a158','모터용\n리튬 배터리\n50×40×10',20)
box(164,216.5,37,17,'#79acbb','MT3608\n37×17',18)
text(1325,785,'238mm',27);text(620,206,'248mm',27)
text(85,1430,'적층 상세 · 전면 왼쪽 아래 (높이 z는 바닥 외측 기준)',27)
# Schematic side stack; intentionally not same XY scale.
x=160;y=1660
for y0,w,h,color,label in [(0,570,32,'#aab4d6','바닥 윗면 z3'),(-42,420,42,'#9fa7dc','A1665 z3.4~12.0'),(-78,670,15,'#ccb990','lp_09 받침 윗면 z16 / 밑면 z14'),(-126,670,48,'#c6d8cf','브레드보드1 z16~26')]:
 d.rectangle((x,y+y0,x+w,y+y0+h),fill=color,outline='#314853',width=2);text(x+w+22,y+y0,label,22)
text(85,1720,'보조배터리 위 2mm 틈 · 보드1/NU40/DFPlayer 기존 대비 +12.6mm',24)
text(85,1762,'A1665 → USB-C 케이블 → NU40 / 모터는 기존 리튬 배터리 → MT3608 → ULN2003',22)
text(85,1802,'USB-C B 모듈 제거 · 리튬 배터리 받침/폼 제거 · 실제 포트와 케이블 굽힘은 조립 시 확인',22)
text(85,1842,'색면은 부품 외곽의 평면 투영입니다. CAD 구조 변경이나 실물 조립 검증을 의미하지 않습니다.',20,'#677780')
im.save(O/'배치도.png')

im.save(R/'배치도.png')
