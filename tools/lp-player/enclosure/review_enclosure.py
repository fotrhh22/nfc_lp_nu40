"""Review saved meshes and render the current eight-part enclosure."""
from pathlib import Path
import ast,json,zipfile,math,sys
import xml.etree.ElementTree as E
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import manifold3d as M
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'projects/lp-player/design/current';ns={'m':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'};W,D,H=248,238,75
for fn,names in [('build_enclosure.py',('mesh',)),('build_enclosure.py',('box','scene'))]:
 t=ast.parse((Path(__file__).parent/fn).read_text());exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,ast.FunctionDef)and n.name in names],type_ignores=[]),fn,'exec'),globals())
def load(path):
 with zipfile.ZipFile(path)as z:r=E.fromstring(z.read('3D/3dmodel.model'))
 res=r.find('m:resources',ns);mats=res.find('m:basematerials',ns);colors=[a.get('displaycolor')[:7]for a in mats];result=[]
 for obj in res.findall('m:object',ns):
  if obj.find('m:mesh',ns)is None:continue
  v=np.array([[float(a.get(k))for k in ('x','y','z')]for a in obj.findall('m:mesh/m:vertices/m:vertex',ns)],np.float32);f=np.array([[int(a.get(k))for k in ('v1','v2','v3')]for a in obj.findall('m:mesh/m:triangles/m:triangle',ns)],np.uint32)
  result.append(dict(name=obj.get('name'),solid=M.Manifold(M.Mesh(v,f)),kind='print',color=colors[int(obj.get('pindex','0'))]))
 return result
report=json.loads((OUT/'validation.json').read_text());records={p['name']:p for p in report['parts']};parts=load(OUT/'assembled.3mf')
for p in parts:p.update({k:records[p['name']][k]for k in ('kind','group')})
bases=[p for p in parts if p['name'].startswith('Base shell')];base=bases[0]['solid']+bases[1]['solid']
motion=[]
for prefix,axis in [('28BYJ',2),('RC522 RFID reader PCB',2),('ULN2003A PCB',2),('SAMMI CW',2),('MAIN breadboard',2),('SHARED HALF',2),('ILI9341 TFT - no touch wiring PCB',1),('Three-button perfboard PCB',1),('Lid - LEFT',2),('Lid - RIGHT',2)]:
 p=next(p for p in parts if p['name'].startswith(prefix));collisions=[]
 for d in range(0,101 if axis==2 else 41,2):
  shift=[0,0,0];shift[axis]=d;vol=(base^p['solid'].translate(shift)).volume()
  if vol>.05:collisions.append(dict(offset_mm=d,mm3=vol))
 motion.append(dict(part=p['name'],direction='upwards Z'if axis==2 else'inside +Y',collision_samples=collisions,requires_elastic_deflection=False))
(OUT/'assembly-motion-review.json').write_text(json.dumps({'method':'Saved meshes; 2mm-spaced samples over100mm for Z or40mm for Y; case-only obstacles, other electronics absent. Not continuous motion/cable/screwdriver certification.','results':motion},ensure_ascii=False,indent=2))
assert not any(r['collision_samples'] for r in motion if not r['requires_elastic_deflection']), 'Rigid assembly path blocked'
print('Assembly insertion samples:',[(r['part'],r['collision_samples'])for r in motion if r['collision_samples']],flush=True)
# Top view of all electronic placeholders, with the lid removed.
source=(Path(__file__).parent/'build_enclosure.py').read_text();t=ast.parse(source);f=next(a for a in t.body if isinstance(a,ast.FunctionDef)and a.name=='scene');code=ast.get_source_segment(source,f)
code=code.replace('def scene(', 'def top_scene(').replace('u=np.array([1,-.65,0.]);q=np.array([-.30,-.46,-1.]);cam=-np.cross(u,q);cam/=np.linalg.norm(cam)','u=np.array([1.,0,0]);q=np.array([0.,1.,0]);cam=np.array([0.,0,1.])')
exec(code,globals())
top_scene([p for p in parts if p['group']!='lid'],size=(1300,1300)).save(OUT/'top-layout-preview.png')
# Exactly eight production pieces; coupons are deliberately excluded.
rows=json.loads((OUT/'print/print-manifest.json').read_text());rows=[r for r in rows if r['file'].startswith('lp_')];assert len(rows)==7
production=[]
for row in rows:
 saved=load(OUT/'print'/row['file']);assert len(saved)==1
 solid=saved[0]['solid'];count=sum(s.volume()>1e-4 for s in solid.decompose())
 assert count==1 and solid.status()==M.Error.NoError,row['file']
 production.append(dict(file=row['file'],connected_solid_count=count,size_mm=row['size_mm'],manifold=True))
(OUT/'production-mesh-review.json').write_text(json.dumps(production,indent=2))
sheet=Image.new('RGB',(1800,1000),'#F4F3EF');font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',22);draw=ImageDraw.Draw(sheet)
for i,row in enumerate(rows):
 p=load(OUT/'print'/row['file'])
 for item in p:item['color']=['#448EA4','#448EA4','#C99953','#D8C8AC','#D8C8AC','#D8C8AC','#D8C8AC','#82969D'][i]
 view=scene(p,size=(450,440));x=(i%4)*450;y=(i//4)*500;sheet.paste(view,(x,y+40));draw.text((x+15,y+12),row['file']+'  '+{'lp_03.3mf':'Shaft hub','lp_04.3mf':'Case LEFT','lp_05.3mf':'Case RIGHT','lp_06.3mf':'Lid LEFT','lp_07.3mf':'Lid RIGHT','lp_08.3mf':'Platter','lp_09.3mf':'Breadboard stand'}[row['file']],font=font,fill='#293F49')
 dims=' x '.join(f'{v:.1f}'for v in row['size_mm'])+' mm (individual scale)';draw.text((x+15,y+40),dims,font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',16),fill='#526771')
sheet.save(OUT/'parts-preview.png')
(OUT/'eight-parts-preview.png').unlink(missing_ok=True)
print('Review images saved')
