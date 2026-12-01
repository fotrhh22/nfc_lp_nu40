from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
P=Path(__file__).resolve().parents[3]/'projects/lp-player/design/wiring-review';P.mkdir(exist_ok=True)
FONT='/System/Library/Fonts/AppleSDGothicNeo.ttc'
C={'bg':'#F7F7F3','ink':'#233641','gnd':'#41464D','spi':'#297EA9','button':'#B67523','uart':'#8D56A1','gpio':'#6C8B35','v3':'#169D91','v5':'#DB5B34','bat':'#BC3951','light':'#DADDD9'}
im=Image.new('RGB',(2200,1800),C['bg']);d=ImageDraw.Draw(im)
def txt(x,y,s,size=25,col='ink'):
 s=s.replace('−','-')
 d.multiline_text((x,y),s,font=ImageFont.truetype(FONT,size),fill=C.get(col,col),spacing=7)
def box(b,title,fill='#FFFFFF',sub='',size=29):
 d.rounded_rectangle(b,16,fill=fill,outline='#8A999D',width=3);txt(b[0]+20,b[1]+15,title,size)
 if sub:txt(b[0]+20,b[1]+60,sub,22)
def line(points,col,width=5,dots=False):
 d.line(points,fill=C.get(col,col),width=width,joint='curve')
 if dots:
  for x,y in (points[0],points[-1]):d.ellipse((x-6,y-6,x+6,y+6),fill=C.get(col,col))
def ribbon(points,col,n=3,spacing=5):
 # A grouped cable, explicitly labelled; individual nets are not joined electrically.
 for i in range(n):line([(x,y+(i-(n-1)/2)*spacing)for x,y in points],col,3)
def note(x,y,s,col='ink',size=22):
 bb=d.multiline_textbbox((x,y),s,font=ImageFont.truetype(FONT,size),spacing=7);d.rectangle((bb[0]-5,bb[1]-3,bb[2]+5,bb[3]+4),fill=C['bg']);txt(x,y,s,size,col)
txt(60,28,'NU40 LP 플레이어 | 브레드보드 2개 배선 개념도',43)
txt(60,90,'네모 = 실제 부품 위치를 단순화한 표시 · 선 묶음은 각각 독립된 여러 가닥 · 실제 핀 순서/구멍 번호 도면은 아님',25)
box((80,175,430,345),'TFT 화면',sub='CS / DC / RST + SPI 3선\n터치 5핀은 연결 안 함',fill='#DFEFF5')
box((500,175,890,345),'버튼 판 — 만능기판',sub='스위치 3개를 납땜\n신호 3가닥 + 공통 GND 1가닥',fill='#FAECD9')
box((1750,175,2120,350),'RC522 / RFID',sub='SPI 3선 + SS / RST\n3.3V + GND',fill='#DFEFF5')
# Breadboards.
box((65,445,1020,1270),'브레드보드 1',fill='#EEF0E9',sub='NU40 + DFPlayer + 1kΩ / 전면 부품 연결')
box((1190,445,1650,1270),'브레드보드 2',fill='#EEF0E9')
box((430,550,700,1155),'NU40',fill='#2E4652')
# Overwrite dark-box label.
d.rectangle((450,565,675,617),fill='#2E4652');txt(455,570,'NU40',35,'#FFFFFF');txt(455,625,'핀 순서는\n기능별로 단순화',21,'#D4E4E9')
box((115,915,300,1110),'DFPlayer',fill='#E7E1EF',sub='microSD 삽입',size=25)
box((1750,865,2120,1080),'ULN2003',fill='#E9EFD9',sub='IN1 / IN2 / IN3 / IN4\n전원 5V + GND')
box((1750,1160,2120,1300),'28BYJ-48 모터',fill='#E9EFD9',sub='기존 5선 커넥터 사용',size=27)
ribbon([(1940,1080),(1940,1160)],'gpio',5,7);note(1958,1102,'모터 소켓에 꽂기',size=21)
box((1200,1450,1490,1610),'리튬 배터리',fill='#F6E0E3',sub='보호된 출력 + / −',size=28)
box((1690,1430,2025,1555),'MT3608',fill='#F6E0E3',sub='IN +/− → OUT 5V +/−',size=27)
box((1690,1640,2025,1760),'Anker A1665',fill='#E0EAF7',sub='독립 USB-C 출력 → NU40',size=27)
box((110,760,305,875),'스피커',fill='#E7E1EF',sub='SPK1 / SPK2',size=27)
line([(160,875),(160,915)],'uart',4)
line([(235,875),(235,915)],'uart',4)
# Main GND rail and common distribution.
line([(100,1220),(985,1220)],'gnd',9);txt(115,1232,'GND 분배 레일',22,'gnd')
line([(430,1120),(350,1120),(350,1220)],'gnd',5,True)
line([(210,1110),(210,1220)],'gnd',5,True)
line([(100,1220),(45,1220),(45,385),(530,385),(530,345)],'gnd',4)
line([(135,345),(135,385)],'gnd',4,True);note(170,360,'TFT·버튼 GND',size=21)
# TFT six-signal grouped cable and button three-signal grouped cable.
ribbon([(430,740),(340,740),(340,430),(355,430),(355,345)],'spi',4)
note(110,655,'화면 신호 6가닥\nCS P1.12 / DC P0.03\nRST P0.04 + SPI 3선','spi',21)
ribbon([(430,870),(390,870),(390,410),(750,410),(750,345)],'button',3)
note(450,360,'P1.05 / P1.06 / P1.07','button',22)
# DF UART/series resistor (explicit independent paths).
line([(430,985),(365,985)],'uart',5)
d.rectangle((327,973,365,997),fill='#FFF2CE',outline=C['uart'],width=3)
line([(327,985),(300,985)],'uart',5);note(305,940,'TX P1.02 → 1kΩ → RX','uart',19)
line([(300,1040),(430,1040)],'uart',5);note(310,1050,'TX → P1.01 RX','uart',19)
line([(430,1090),(320,1090),(320,915),(280,915)],'v5',4);note(105,1135,'VBUS 5V → DF VCC','v5',21)
# B2 terminals. Rows are electrically independent five-hole groups.
rows=[(650,'P1.13  MOSI','spi'),(700,'P1.14  MISO','spi'),(750,'P1.15  SCK','spi'),(800,'P0.26  SS','spi'),(850,'P0.27  RST','spi'),(920,'P1.08  IN1','gpio'),(970,'P1.09  IN2','gpio'),(1020,'P1.10  IN3','gpio'),(1070,'P1.11  IN4','gpio')]
for y,label,c in rows:
 line([(700,y),(1230,y)],c,4)
 # Main header plus exactly two available sockets, visually grouped.
 line([(707,y),(785,y)],'#B5BEBA',10)
 for x in [707,745,783]:d.ellipse((x-8,y-8,x+8,y+8),fill='#FFFFFF',outline=C[c],width=3)
 line([(783,y),(1230,y)],c,4)
 line([(1230,y),(1605,y)],'#B9C3BE',9)
 for x in [1250,1325,1400,1475,1550]:d.ellipse((x-7,y-7,x+7,y+7),fill='#FFFFFF',outline=C[c],width=3)
 txt(1250,y-31,label,20,c)
# SPI's second free socket is the TFT branch (3 separately labelled stubs).
for y in [650,700,750]:
 line([(745,y),(745,y-23),(815,y-23)],'spi',3)
note(810,587,'빈 구멍 ① → TFT\n빈 구멍 ② → 보드 2','spi',21)
note(865,1100,'위 신호 9가닥 +\n3.3V + GND = 11가닥',size=22)
# RC522 five independent nets.
for i,(y,_,c) in enumerate(rows[:5]):
 x=1670+14*i;endx=1800+60*i
 line([(1605,y),(x,y),(x,380+12*i),(endx,380+12*i),(endx,350)],c,3)
# Motor four independent signal wires.
for i,(y,_,c) in enumerate(rows[5:]):line([(1605,y),(1710,y),(1750,900+38*i)],c,4)
note(1710,790,'モ터 GPIO는 신규 배정\n펌웨어 추가 필요'.replace('モ','모'),'gpio',21)
# Power rails separated from battery rails.
line([(1210,520),(1625,520)],'v3',8);txt(1240,480,'3.3V — RFID용',23,'v3')
line([(700,590),(1115,590),(1115,520),(1210,520)],'v3',5)
line([(1625,520),(1730,520),(1730,225),(1750,225)],'v3',4)
line([(1210,575),(1625,575)],'gnd',8);txt(1240,581,'공통 GND',22,'gnd')
line([(985,1220),(1100,1220),(1100,575),(1210,575)],'gnd',5)
line([(1625,575),(1720,575),(1720,280),(1750,280)],'gnd',4)
line([(1625,575),(1665,575),(1665,1040),(1750,1040)],'gnd',4)
# BAT +/- rails and branching to two input modules.
line([(1210,1160),(1625,1160)],'bat',8);txt(1250,1120,'BAT+ : 배터리 입력 분기',22,'bat')
line([(1210,1240),(1625,1240)],'gnd',8);txt(1250,1195,'BAT− : 배터리 입력 분기',22,'gnd')
line([(1290,1450),(1290,1330),(1210,1330),(1210,1160)],'bat',5)
line([(1410,1450),(1410,1360),(1240,1360),(1240,1240)],'gnd',5)
line([(1625,1160),(1660,1160),(1660,1470),(1690,1470)],'bat',5,True)
# No lithium branch to A1665
line([(1625,1240),(1635,1240),(1635,1515),(1690,1515)],'gnd',5,True)
# No lithium branch to A1665
# MT output to motor supply, NOT tied to USB output.
line([(2025,1470),(2150,1470),(2150,1000),(2120,1000)],'v5',6)
line([(2025,1520),(2170,1520),(2170,1040),(2120,1040)],'gnd',5)
note(2040,1320,'OUT 5V\n+ / −','v5',22)
# USB-C physical cable from output B to NU40 port.
ribbon([(2025,1690),(2115,1690),(2115,1775),(1050,1775),(1050,1320),(600,1320),(600,1155)],'v5',2,8)
note(570,1340,'USB-C 케이블 → NU40 USB-C\nMT 5V와 A1665 USB 5V의 +출력은 연결하지 않음','v5',24)
# Bottom-left notes including unresolved power and detailed illustration reference.
box((70,1430,1050,1705),'그림을 읽는 기준',fill='#FFFFFF',size=28)
txt(95,1490,'• 보드 2의 가로 연결 묶음은 줄마다 서로 다른 신호입니다.\n• 여러 가닥 묶음은 전기적으로 한 선으로 합친다는 뜻이 아닙니다.\n• TFT VCC / LED는 실제 모듈 전압 확인 후 전원선 추가.\n• BAT−와 출력 GND의 관계는 실제 보호회로/모듈 단자 확인 필요.\n• 배터리·모터 전류를 감당하는 접점/점퍼선 규격은 별도 확인.',23)
im.save(P/'01-overview.png')
# Separate close-up of the exact two-spare-hole logic, without crossings.
im=Image.new('RGB',(1600,930),C['bg']);d=ImageDraw.Draw(im)
txt(50,25,'확대 | NU40 핀마다 남는 구멍 2개를 쓰는 방식',39)
txt(50,88,'한 가로 묶음 안에서만 연결됨 · 아래 3줄은 서로 연결되지 않음',25)
box((65,170,460,650),'NU40',fill='#DFE7E9',sub='납땜된 핀헤더가\n브레드보드에 꽂힘',size=35)
box((1100,175,1545,390),'TFT',fill='#DFEFF5',sub='MOSI / MISO / SCK',size=32)
box((1100,510,1545,760),'브레드보드 2 → RFID',fill='#E7EFE1',sub='MOSI / MISO / SCK\n각각 다른 연결 묶음 사용',size=30)
for i,(lab,c) in enumerate([('P1.13 MOSI','#297EA9'),('P1.14 MISO','#8D56A1'),('P1.15 SCK','#169D91')]):
 y=365+i*100;txt(95,y-16,lab,27)
 line([(450,y),(780,y)],'#BCC5C0',18)
 for x in [470,610,760]:d.ellipse((x-15,y-15,x+15,y+15),fill='#FFFFFF',outline=c,width=5)
 line([(610,y),(850+25*i,y),(850+25*i,235+50*i),(1100,235+50*i)],c,5)
 line([(760,y),(960+25*i,y),(960+25*i,575+50*i),(1100,575+50*i)],c,5)
 for x in [610,760]:d.ellipse((x-6,y-6,x+6,y+6),fill=c)
txt(425,665,'헤더 핀',24);txt(555,665,'남은 칸 ①',24);txt(715,705,'남은 칸 ②',24)
box((70,790,1545,905),'전용 신호는 한 칸만 사용하면 됨',sub='예: P1.05 → 재생 버튼 / P1.12 → TFT CS. GND는 긴 레일로 빼서 여러 곳으로 분배.',size=25)
im.save(P/'02-two-spare-holes.png')
print(P)

# Latest CAD placement overlaid with separated power and grouped signal routes.
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from docx import Document
from docx.shared import Inches
import json
R=Path(__file__).resolve().parents[3];O=R/'projects/lp-player/design/wiring-review';im=Image.open(R/'배치도.png').convert('RGB');d=ImageDraw.Draw(im);F='/System/Library/Fonts/AppleSDGothicNeo.ttc'
def f(n):return ImageFont.truetype(F,n)
def line(points,color,width=6):d.line(points,fill=color,width=width,joint='curve')
def label(x,y,t,color):
 b=d.multiline_textbbox((x,y),t,font=f(20),spacing=4);d.rectangle((b[0]-5,b[1]-3,b[2]+5,b[3]+3),fill='#fffdf7');d.multiline_text((x,y),t,font=f(20),fill=color,spacing=4)
red='#c45033';blue='#267fa9';green='#387b47';purple='#925391';orange='#b57920';gnd='#343b43'
# paths deliberately separated; lines are grouped signals, not a common conductor.
line([(225,600),(225,710),(1150,710),(1150,460),(1045,460)],red,8);label(455,672,'A1665 USB-C → NU40 USB-C',red)
line([(1010,430),(1010,322),(900,322),(900,295)],blue);label(815,330,'TFT：SPI＋CS/DC/RST・전원/GND'.replace('：',' ').replace('・전원',' + 전원'),blue)
line([(730,430),(730,308),(480,308),(480,285)],orange);label(470,370,'버튼 3신호 + 공통 GND',orange)
line([(520,502),(480,502),(480,980),(400,980)],purple);label(137,895,'DFPlayer SPK1/SPK2 → 스피커',purple)
line([(620,480),(1120,480),(1120,885)],blue);label(1110,490,'보드2로\nSPI/SS/RST\n모터 GPIO\n3.3V/GND',blue)
line([(1115,820),(970,820),(970,785),(925,785)],blue);label(958,743,'RC522\n3.3V 전용',blue)
line([(1120,900),(1140,900),(1140,1280),(790,1280),(790,1210)],green);label(810,1280,'P1.08~11 → ULN2003 IN1~4',green)
line([(1000,1180),(1150,1180),(1150,1332),(1064,1332)],red);label(1118,1186,'리튬 배터리\n보호 출력\n→ MT IN',red)
line([(895,1330),(830,1330),(830,1190),(807,1190)],red);label(830,1354,'MT OUT 5V → 드라이버',red)
line([(715,1135),(715,1000),(655,1000),(655,880)],green);label(455,1040,'드라이버 → 모터 5선 커넥터',green)
line([(1135,965),(1180,965),(1180,1230),(812,1230)],gnd,4);label(965,1000,'NU40 ↔ 드라이버\n신호 기준 GND 공유',gnd)
# Bottom legend replaces only explanatory margin; dimensional layout retained.
d.rectangle((70,1730,1600,1895),fill='#f7f6f2');label(85,1735,'빨강: 전원 경로 / 파랑: TFT·RFID·보드2 신호 / 초록: 모터 / 보라: 스피커 / 주황: 버튼',gnd)
label(85,1772,'전원 +와 −는 각각 별도 배선. USB 5V와 MT3608 5V의 +출력을 서로 연결하지 않음.',red)
label(85,1810,'신호 묶음은 여러 독립선이며 하나로 합치지 않음. 선 교차는 접속점이 아님. 실제 핀 번호는 DOCX 참조.',gnd)
label(85,1848,'보조배터리 → NU40 / 모터 리튬 배터리 → MT3608 → ULN2003. USB-C B 경로 삭제.',gnd)
im.save(O/'layout-wiring.png')
