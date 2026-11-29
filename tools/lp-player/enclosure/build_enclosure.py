"""V27 eight-piece prototype: integrated case joints and motor support.
Electronic PCB mounting pitches below are explicit estimates, not measured hardware.
"""
from pathlib import Path
import sys,json,zipfile,ast,math,shutil,tempfile,subprocess,os
import xml.etree.ElementTree as E
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import manifold3d as M
ROOT=Path(__file__).resolve().parents[3];SRC=ROOT/'projects/lp-player/design/reference';OUT=ROOT/'projects/lp-player/design/current';OUT.mkdir(exist_ok=True)
W,D,H=248,238,75;N=64;cream='#D8C8AC';dark='#293F49'
ns={'m':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'};E.register_namespace('',ns['m'])
def mesh(solid):
    assert solid.status()==M.Error.NoError,solid.status()
    assert solid.volume()>0
    m=solid.to_mesh()
    return np.array(m.vert_properties)[:,:3],np.array(m.tri_verts)

def export(path,objects):
    E.register_namespace('',ns['m'])
    def el(parent,tag,attrs={}):return E.SubElement(parent,'{'+ns['m']+'}'+tag,{k:str(v)for k,v in attrs.items()})
    root=E.Element('{'+ns['m']+'}model',{'unit':'millimeter','{http://www.w3.org/XML/1998/namespace}lang':'en-US'})
    el(root,'metadata',{'name':'Title'}).text='NFC LP V02 - separate parts / prototype mounting dimensions'
    res=el(root,'resources');mat=el(res,'basematerials',{'id':1});build=el(root,'build')
    colors=list(dict.fromkeys(c for _,_,c in objects))
    for c in colors:el(mat,'base',{'name':c,'displaycolor':c+'FF'})
    for i,(name,solid,color)in enumerate(objects,2):
        v,f=mesh(solid);o=el(res,'object',{'id':i,'type':'model','name':name,'pid':1,'pindex':colors.index(color)})
        me=el(o,'mesh');vs=el(me,'vertices');fs=el(me,'triangles')
        for p in v:el(vs,'vertex',dict(zip(('x','y','z'),[f'{a:.6f}'for a in p])))
        for p in f:el(fs,'triangle',dict(zip(('v1','v2','v3'),[int(a)for a in p])))
        el(build,'item',{'objectid':i})
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED)as z:
        z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels','<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model',E.tostring(root,encoding='utf-8',xml_declaration=True))

def box(x,y,z,a,b,c):return M.Manifold.cube((a,b,c)).translate((x,y,z))

def cyl(x,y,z,r,h):return M.Manifold.cylinder(h,r,circular_segments=N).translate((x,y,z))

def scene(ps, size=(900,650),under=False,cutaway=False):
    vv=[];ff=[];cols=[]
    for p in ps:
        if p['kind']=='fastener':continue
        s=p['solid']
        if cutaway and p['name'].startswith('Base shell'):
            s=s-box(-1,-1,25,W+2,7,H+5)-box(-1,-1,25,7,D+2,H+5)
        v,f=mesh(s)
        if under:v[:,2]*=-1
        off=sum(len(a)for a in vv);vv.append(v);ff.append(f+off);cols.extend([p['color']]*len(f))
    v=np.concatenate(vv);f=np.concatenate(ff);u=np.array([1,-.65,0.]);q=np.array([-.30,-.46,-1.]);cam=-np.cross(u,q);cam/=np.linalg.norm(cam)
    xy=np.stack((v@u,v@q),1);lo=xy.min(0);hi=xy.max(0);width,height=size
    scale=min((width-50)/(hi[0]-lo[0]),(height-70)/(hi[1]-lo[1]));xy=(xy-(lo+hi)/2)*scale+[width/2,height/2+15];zz=v@cam
    pixels=np.full((height,width,3),[244,243,239],np.uint8);depth=np.full((height,width),-np.inf)
    for tri,col in zip(f,cols):
        a,b,c=xy[tri];den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-9:continue
        x0=max(0,int(min(a[0],b[0],c[0])));x1=min(width-1,math.ceil(max(a[0],b[0],c[0])))
        y0=max(0,int(min(a[1],b[1],c[1])));y1=min(height-1,math.ceil(max(a[1],b[1],c[1])))
        if x1<x0 or y1<y0:continue
        x,y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
        aa=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den
        bb=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den;cc=1-aa-bb
        z=aa*zz[tri[0]]+bb*zz[tri[1]]+cc*zz[tri[2]];d=depth[y0:y1+1,x0:x1+1]
        mask=(aa>=-1e-6)&(bb>=-1e-6)&(cc>=-1e-6)&(z>d)
        normal=np.cross(v[tri[1]]-v[tri[0]],v[tri[2]]-v[tri[0]]);normal/=max(np.linalg.norm(normal),1e-10)
        rgb=np.array([int(col[k:k+2],16)for k in (1,3,5)]);shade=.65+.35*abs(normal@np.array([.3,-.4,.866]))
        pixels[y0:y1+1,x0:x1+1][mask]=(rgb*shade).astype(np.uint8);d[mask]=z[mask]
    return Image.fromarray(pixels)
with zipfile.ZipFile(SRC/'baseline.3mf')as z:files={n:z.read(n)for n in z.namelist()}
r=E.fromstring(files['3D/3dmodel.model']);res=r.find('m:resources',ns);parent=res.find("m:object[@id='"+r.find('m:build/m:item',ns).get('objectid')+"']",ns)
colors=[a.get('displaycolor')[:7]for a in res.find('m:basematerials',ns)];records={p['name']:p for p in json.loads((SRC/'baseline.json').read_text())['parts']};parts=[]
for ref in parent.find('m:components',ns):
 o=res.find("m:object[@id='"+ref.get('objectid')+"']",ns);name=o.get('name');v=np.array([[float(a.get(k))for k in ('x','y','z')]for a in o.findall('m:mesh/m:vertices/m:vertex',ns)])
 tf=np.array([float(x)for x in ref.get('transform').split()]);v=v@tf[:9].reshape((3,3))+tf[9:]
 f=np.array([[int(a.get(k))for k in ('v1','v2','v3')]for a in o.findall('m:mesh/m:triangles/m:triangle',ns)],np.uint32)
 parts.append(dict(name=name,id=o.get('id'),solid=M.Manifold(M.Mesh(v.astype(np.float32),f)),color=colors[int(o.get('pindex'))],kind=records[name]['kind'],group=records[name]['group']))
def find(prefix):return next(p for p in parts if p['name'].startswith(prefix))
left=find('Base shell LEFT');right=find('Base shell RIGHT');base=left['solid']+right['solid'];carrier=find('Floor-fixed motor bridge')['solid']
removed=[]
for p in list(parts):
 n=p['name'];remove=p['kind']=='print' and (p['group']in('reader','driver','speaker')or n.startswith(('Removable foot','Floor splice bar','Lid splice bar','USB-C B floor insulating pad','Floor-fixed motor bridge')))
 remove=remove or p['kind']=='fastener' and (p['group']in('reader','driver','speaker')or n.startswith(('Floor splice','Lid splice','Motor carrier fixing')))
 if remove:parts.remove(p);removed.append(n)
# Delete old PCB cradles and their tall posts. Motor pillars crossing the RFID region
# are reconstructed after this cut; the shaft and motor footprint are not moved.
base=base-box(126.4,82.9,3,52.2,72.2,70)
base=base-box(102.4,170.9,3,52.2,44.2,24)
# Delete old speaker perimeter screw posts, preserving cone seat and grille.
for x,y in [(7.5,142),(95.5,142),(7.5,230),(95.5,230)]:base=base-cyl(x,y,3,3.5,12)
# Seal obsolete vertical fastener holes and feet holes, without closing speaker grille.
for x,y in [(117,y)for y in (77,128,161)]+[(131,y)for y in (77,128,161)]+[(8,20),(240,20),(8,230),(240,230)]:base=base+cyl(x,y,0,1.73,3)
# Motor bridge now physically joined to the floor columns. No separate carrier screws.
for x,y in [(92.5,92),(104.5,92),(104.5,146),(136,146)]:
 base=base+cyl(x,y,2,4.3,46.1)
 carrier=carrier+cyl(x,y,47.99,1.72,4.12)
 # Remove former head recess without altering the original motor ear screw sockets.
 carrier=carrier+cyl(x,y,49.79,3.17,2.22)
# The speaker's square flange must pass down from the open case top. Relieve only
# the bridge's unused rear-left corner, leaving motor ears/columns unchanged.
carrier=carrier-box(0,144.4,47.9,93.1,100,30)
base=base+carrier
# Three blocks per side, integrated into the floor. Horizontal screws clamp the seam;
# this keeps the entire case's flat z0 floor on the build plate (no underside splice bars).
seam=[]
def hole_x(x,y,z,r,h):return M.Manifold.cylinder(h,r,circular_segments=N).rotate((0,90,0)).translate((x,y,z))
for y in [78,128,161]:
 a=box(112,y-4.5,2.9,11.8,9,9.1)-hole_x(111.9,y,7.5,1.7,12.1)-hole_x(111.9,y,7.5,3.15,2.5)
 b=box(124.2,y-4.5,2.9,11.8,9,9.1)-hole_x(124.1,y,7.5,1.3,10.0)
 base=base+a+b;seam.append(dict(y=y,z=7.5,axis='X',clearance_diameter=3.4,pilot_diameter=2.6,head_diameter=6.3,pilot_blind_end=1.9))
# Direct PCB mounting. These pitch assumptions are clearly labelled in the review.
mounts=[
 dict(group='reader',prefix='RC522 RFID reader PCB',points=[(135.5,92),(169.5,92),(135.5,146),(169.5,146)],seat=68.9,radius=3.5,depth=6,pitch=[34,54]),
 dict(group='driver',prefix='ULN2003A PCB',points=[(111.5,180),(145.5,180),(111.5,206),(145.5,206)],seat=18,radius=3.5,depth=6,pitch=[34,26]),
 dict(group='speaker',prefix='SAMMI CW-77B10K',points=[(15.5,150),(87.5,150),(15.5,222),(87.5,222)],seat=7,radius=4.5,depth=3.4,pitch=[72,72]),
]
for row in mounts:
 pcb=find(row['prefix'])
 for x,y in row['points']:
  # Bosses reach the existing component's underside; no change to its XY/Z location.
  base=base+cyl(x,y,2,row['radius'],row['seat']-2)
  base=base-cyl(x,y,row['seat']-row['depth'],1.3,row['depth']+.2)
  pcb['solid']=pcb['solid']-cyl(x,y,row['seat']-.1,1.7,2.3)
  if row['group']=='driver':
   envelope=find('ULN2003A component envelope');envelope['solid']=envelope['solid']-cyl(x,y,19.5,3.2,8)
# Convert the former floating USB power pad to adhesive direct on the floor as MT already is.
for p in parts:
 if p['name'].startswith(('USB-C module B loose','USB-C B foam tape')):p['solid']=p['solid'].translate((0,0,-1.6))
# Repair inherited disconnected front cradle islands by joining their existing screw
# seats to the case wall. Keep PCB and active display/button clearances unchanged.
for xs,zs in [([133,225],[9,65]),([23.5,117.5],[32,62])]:
 for x in xs:
  for z in zs:
   seat=M.Manifold.cylinder(6.6,3.5,circular_segments=N).rotate((-90,0,0)).translate((x,2.8,z))
   bore=M.Manifold.cylinder(5.2,1.3,circular_segments=N).rotate((-90,0,0)).translate((x,4.4,z))
   base=(base+seat)-bore
for z in [34,59.5]:base=base+box(25.5,2.8,z,90,3.4,.9)
frame=find('ILI9341 TFT - no touch wiring retaining')
for z in [6,66.4]:frame['solid']=frame['solid']+box(177,9.6,z,5,4.0,1.6)
left['solid']=base^box(0,0,0,124,D,H);right['solid']=base^box(124,0,0,124,D,H)
# Lid seam clamps are integral to the underside. Printed upside down to keep the
# broad external face on the plate. Do not extend any printed part below case z0.
for p in parts:
 if not p['name'].startswith('Lid -'):continue
 isleft='LEFT'in p['name'];s=p['solid']
 for y in [25,225]:
  for x in ([117]if isleft else[131]):s=s+cyl(x,y,75,1.72,3)
  lug=box(112 if isleft else 124.2,y-4.5,65.9,11.8,9,9.2)
  lug=lug-hole_x(111.9 if isleft else 124.1,y,70.5,1.7 if isleft else 1.3,12.1 if isleft else 10)
  if isleft:lug=lug-hole_x(111.9,y,70.5,3.15,2.5)
  s=s+lug
 p['solid']=s
# Eliminate numerical zero-volume surfaces from boolean operations. Enclosed void
# shells (negative volume) are kept; they do not count as separate printed bodies.
for p in parts:
 if p['kind']=='print':
  ds=[a for a in p['solid'].decompose()if abs(a.volume())>1e-4]
  p['solid']=M.Manifold.compose(ds)
# Reuse native assembly serialization without executing historical builders.
def write(dest,selected,cut=False):
 r=E.fromstring(files['3D/3dmodel.model']);resources=r.find('m:resources',ns);par=resources.find("m:object[@id='"+parent.get('id')+"']",ns)
 refs=par.find('m:components',ns);refs.clear();keep={p['id']for p in selected}
 cfg=E.fromstring(files['Metadata/model_settings.config']);co=cfg.find("object[@id='"+parent.get('id')+"']")
 for o in list(resources.findall('m:object',ns)):
  if o is not par and o.get('id') not in keep:resources.remove(o)
 for a in list(co.findall('part')):
  if a.get('id') not in keep:co.remove(a)
 for p in selected:
  obj=resources.find("m:object[@id='"+p['id']+"']",ns);old=obj.find('m:mesh',ns);obj.remove(old)
  s=p['solid']
  if cut and p['name'].startswith('Base shell'):s=s-box(-1,-1,25,W+2,7,H+5)-box(-1,-1,25,7,D+2,H+5)
  v,f=mesh(s);m=E.SubElement(obj,'{'+ns['m']+'}mesh');vs=E.SubElement(m,'{'+ns['m']+'}vertices');fs=E.SubElement(m,'{'+ns['m']+'}triangles')
  for xyz in v:E.SubElement(vs,'{'+ns['m']+'}vertex',{k:f'{a:.6f}'for k,a in zip(('x','y','z'),xyz)})
  for tri in f:E.SubElement(fs,'{'+ns['m']+'}triangle',{k:str(a)for k,a in zip(('v1','v2','v3'),tri)})
  E.SubElement(refs,'{'+ns['m']+'}component',{'objectid':p['id'],'transform':'1 0 0 0 1 0 0 0 1 0 0 0'})
 par.set('name','Eight-part enclosure prototype')
 data=dict(files);data['3D/3dmodel.model']=E.tostring(r,encoding='utf-8',xml_declaration=True);data['Metadata/model_settings.config']=E.tostring(cfg,encoding='utf-8',xml_declaration=True)
 # Remove stale saved thumbnails, which show old breadboard clamps.
 for n in list(data):
  if n.endswith('.png'):del data[n]
 with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED)as z:
  for n,d in data.items():z.writestr(n,d)
printed=[p for p in parts if p['kind']=='print'];assert len(printed)==7,[p['name']for p in printed]
internal=[p for p in parts if p['group']!='lid'];structure=[p for p in internal if p['kind']=='print']
write(OUT/'assembled.3mf',parts);write(OUT/'internal.3mf',internal,True);write(OUT/'structure-with-lid.3mf',printed);write(OUT/'structure-open.3mf',structure);write(OUT/'structure.3mf',structure,True)
for path in OUT.glob('*.3mf'):
 with zipfile.ZipFile(path)as zz:data={n:zz.read(n)for n in zz.namelist()}
 rr=E.fromstring(data['3D/3dmodel.model'])
 for a in rr.findall('m:metadata',ns):
  if a.get('name')=='Title':a.text='Eight printed parts - estimated direct PCB screw mounting'
 par=rr.find("m:resources/m:object[@id='"+parent.get('id')+"']",ns)
 par.set('name','Eight printed parts - prototype fit pending')
 data['3D/3dmodel.model']=E.tostring(rr,encoding='utf-8',xml_declaration=True)
 cfg=E.fromstring(data['Metadata/model_settings.config'])
 for a in cfg.find("object[@id='"+parent.get('id')+"']").findall('metadata'):
  if a.get('key')=='name':a.set('value','Eight printed parts - prototype fit pending')
 data['Metadata/model_settings.config']=E.tostring(cfg,encoding='utf-8',xml_declaration=True)
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED)as zz:
  for n,d in data.items():zz.writestr(n,d)
report=dict(actual_print_part_count=8,removed=removed,case_mm=[248,238,75],rubber_feet='Four purchased adhesive rubber feet >=6mm, not printed',mount_pitches_provisional=mounts,seam_blocks=seam,parts=[],print_overlaps=[],component_print_overlaps=[],component_pair_overlaps=[],print_connected_components={})
for p in parts:
 assert p['solid'].status()==M.Error.NoError and p['solid'].volume()>0,p['name']
 report['parts'].append({k:p[k]for k in ('name','kind','group')}|dict(bounds=p['solid'].bounding_box()))
 if p['kind']=='print':report['print_connected_components'][p['name']]=sum(a.volume()>1e-4 for a in p['solid'].decompose())
def pairs(aa,bb,key,same=False):
 for i,a in enumerate(aa):
  for b in (bb[i+1:]if same else bb):
   if key=='component_pair_overlaps'and a['group']==b['group']:continue
   v=(a['solid']^b['solid']).volume()
   if v>.05:report[key].append(dict(a=a['name'],b=b['name'],mm3=v))
components=[p for p in parts if p['kind']=='component'];pairs(printed,printed,'print_overlaps',True);pairs(components,printed,'component_print_overlaps');pairs(components,components,'component_pair_overlaps',True)
(OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps({k:report[k]for k in ['print_connected_components','print_overlaps','component_print_overlaps','component_pair_overlaps']},ensure_ascii=False),flush=True)
assert not any(report[k]for k in ('print_overlaps','component_print_overlaps','component_pair_overlaps'))
assert all(n==1 for n in report['print_connected_components'].values()),report['print_connected_components']
WORK=Path(tempfile.mkdtemp(prefix='lp-cad-build-'));ip=WORK/'individual-print-parts';ip.mkdir();rows=[]
for i,p in enumerate(printed,1):
 fn=f'{i:02d}.3mf';export(ip/fn,[(p['name'],p['solid'],p['color'])]);rows.append(dict(file=fn,name=p['name']))
shutil.copy2(SRC/'platter.3mf',ip/'08.3mf');rows.append(dict(file='08.3mf',name='Platter - full65mm printable disc'));(ip/'index.json').write_text(json.dumps(rows,indent=2))
scene(internal,size=(1500,1100),cutaway=True).save(OUT/'internal-preview.png');scene(structure,size=(1500,1100),cutaway=True).save(OUT/'structure-only-preview.png')
print('V27 eight-piece prototype generated',flush=True)

# One canonical output directory; intermediates live only in the OS temp folder.
shutil.copy2(SRC/'PRINT_README.txt',OUT/'PRINT_README.txt')
env=dict(os.environ,LP_CAD_WORK=str(WORK))
try:
 for script in ['package_x1c.py','review_enclosure.py']:
  subprocess.run([sys.executable,str(Path(__file__).parent/script)],check=True,env=env)
 if '--validate' in sys.argv:
  subprocess.run([sys.executable,str(Path(__file__).parent/'validate_x1c.py')],check=True,env=env)
 # Keep one review report instead of one report file per check.
 report=json.loads((OUT/'validation.json').read_text())
 for fn,key in [('assembly-motion-review.json','assembly_motion'),('production-mesh-review.json','production_meshes')]:
  report[key]=json.loads((OUT/fn).read_text());(OUT/fn).unlink()
 (OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 with zipfile.ZipFile(OUT/'print.zip','w',zipfile.ZIP_DEFLATED)as z:
  z.write(OUT/'PRINT_README.txt','PRINT_README.txt')
  for p in (OUT/'print').iterdir():
   if p.is_file():z.write(p,'print/'+p.name)
 print('Latest enclosure:',OUT)
finally:
 shutil.rmtree(WORK)
