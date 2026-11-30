"""V27 seven-piece prototype: integrated case joints and motor support.
RFID/ULN2003 sockets use native reference geometry; speaker mounting follows the supplied dimensioned drawing.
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
            s=s-box(-1,-1,25,W+2,7,H+5)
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
original_parts=list(parts)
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
# Screw-free vertical dovetail joints. Right half lowers onto the left half.
seam=[]
def tongue(y,z,h):
 return M.CrossSection([[(122,y-3),(124,y-3),(131,y-5),(131,y+5),(124,y+3),(122,y+3)]]).extrude(h).translate((0,0,z))
def joint_socket(y,z,h,gap=.3):
 return M.CrossSection([[(123.7,y-3-gap),(124,y-3-gap),(131+gap,y-5-gap),(131+gap,y+5+gap),(124,y+3+gap),(123.7,y+3+gap)]]).extrude(h).translate((0,0,z))
# Reuse native reference screw sockets without approximating their internal grooves.
with zipfile.ZipFile(ROOT/'RFIDRecordPlayer.3mf') as rz:
 rr=E.fromstring(rz.read('3D/3dmodel.model'))
ro=rr.find("m:resources/m:object[@id='5']",ns)
rv=np.array([[float(a.get(k)) for k in ('x','y','z')] for a in ro.findall('m:mesh/m:vertices/m:vertex',ns)],np.float32)
rf=np.array([[int(a.get(k)) for k in ('v1','v2','v3')] for a in ro.findall('m:mesh/m:triangles/m:triangle',ns)],np.uint32)
reference_case=M.Manifold(M.Mesh(rv,rf))
reference_mounts={
 'reader':dict(points=[(-45.9,-22.5),(-11.3,-22.5),(-41.1,15.1),(-16.1,15.1)],center=(-28.6,-3.7),target=(152.5,119),top=6.75,depth=6),
 'driver':dict(points=[(16.4,-51.6),(46.7,-51.6),(16.4,-25.2),(46.7,-25.2)],center=(31.55,-38.4),target=(128.5,193),top=-6.25,depth=5.0),
}
# Keyed motor coupling and an integral LP centering spindle on the platter.
# Reference platter has a 5x3.4mm double-flat motor socket and diameter3.2 blind
# spindle bore. Reuse its socket profile with 0.1mm extra X-side clearance.
po_ref=rr.find("m:resources/m:object[@id='7']",ns)
vp_ref=np.array([[float(a.get(k))for k in ('x','y','z')]for a in po_ref.findall('m:mesh/m:vertices/m:vertex',ns)],np.float32)
fp_ref=np.array([[int(a.get(k))for k in ('v1','v2','v3')]for a in po_ref.findall('m:mesh/m:triangles/m:triangle',ns)],np.uint32)
platter_ref=M.Manifold(M.Mesh(vp_ref,fp_ref))
socket_profile=(M.Manifold.cylinder(3.2,3.5,circular_segments=128).translate((0,0,-3.85))-platter_ref).slice(-2).scale((1.04,1))
motor=find('28BYJ-48')
shaft=cyl(110,119,67.5,2.5,13.5)^box(107.5,117.5,67.5,5,3,13.5)
motor['solid']=(motor['solid']-box(107.4,116.4,67.5,5.2,5.2,13.6))+shaft
hub=find('Low-profile shaft hub')
hub_outer=cyl(110,119,75.2,4.1,5)^box(105.9,115.7,75.2,8.2,6.6,5)
hub['solid']=hub_outer-socket_profile.extrude(5.2).translate((110,119,75.1))
key_profile=(M.Manifold.cylinder(2.2,4.225,circular_segments=128)^box(-4.225,-3.425,0,8.45,6.85,2.2))
platter_assembly=cyl(110,119,78.2,32.5,4.2)-key_profile.translate((110,119,78.0))
platter_assembly=platter_assembly-cyl(110,119,80.19,2.7,1.01)
platter_assembly=platter_assembly+cyl(110,119,82.4,1.6,5)
# Two drive dogs transmit torque to the removable LP without friction reliance.
for dx in (-20,20):
 platter_assembly=platter_assembly+cyl(110+dx,119,82.3,2,.9)
find('Platter perimeter')['solid']=platter_assembly
find('LP disk perimeter')['solid']=cyl(110,119,82,75,2)-cyl(110,119,81.9,74.6,2.2)
find('NFC tag')['solid']=find('NFC tag')['solid'].translate((0,0,2.1))
# Preserve current assembly locations and reference mounting pitches.
mounts=[
 dict(group='reader',prefix='RC522 RFID reader PCB',points=[(135.5,92),(169.5,92),(135.5,146),(169.5,146)],seat=68.9,radius=3.5,depth=6,pitch=[34,54]),
 dict(group='driver',prefix='ULN2003A PCB',points=[(111.5,180),(145.5,180),(111.5,206),(145.5,206)],seat=18,radius=3.5,depth=6,pitch=[34,26]),
 dict(group='speaker',prefix='SAMMI CW-77B10K',points=[(51.5+dx*87/(2*math.sqrt(2)),186+dy*87/(2*math.sqrt(2))) for dx,dy in [(-1,-1),(1,-1),(-1,1),(1,1)]],seat=7,radius=4.5,depth=3.4,pitch=[87/math.sqrt(2)]*2,bolt_circle=87,slot=[4.5,6.5],source='User dimensioned CW-77B10K drawing'),
]
for row in mounts:
 spec=reference_mounts.get(row['group'])
 if spec:
  row['points']=[(round(x-spec['center'][0]+spec['target'][0],4),round(y-spec['center'][1]+spec['target'][1],4)) for x,y in spec['points']]
  row['pitch']=([34.6,25,37.6] if row['group']=='reader' else [30.3,26.4])
  row['source']='RFIDRecordPlayer.3mf object 5 native sockets'
 pcb=find(row['prefix'])
 for x,y in row['points']:
  # Bosses reach the existing component's underside; no change to its XY/Z location.
  base=base+cyl(x,y,2,row['radius'],row['seat']-2)
  base=base-cyl(x,y,row['seat']-row['depth'],1.3,row['depth']+.2)
  pcb['solid']=pcb['solid']-cyl(x,y,row['seat']-.1,1.7,2.3)
  if row['group']=='driver':
   envelope=find('ULN2003A component envelope');envelope['solid']=envelope['solid']-cyl(x,y,19.5,3.2,8)
# Speaker flange: four radial 4.5x6.5 slots on the drawing's diameter87 circle.
speaker=find('SAMMI CW-77B10K')
for x,y in mounts[2]['points']:
 angle=math.degrees(math.atan2(y-186,x-51.5))
 slot=(cyl(-1,0,0,2.25,2.4)+cyl(1,0,0,2.25,2.4)+box(-1,-2.25,0,2,4.5,2.4)).rotate((0,0,angle)).translate((x,y,6.9))
 speaker['solid']=speaker['solid']-slot
# User-confirmed 6mm front panel, with three body-clearance square openings.
base=base-box(19,2.8,27,103,7,48)
base=base+box(19,0,27,103,6,48)
for cx in [40.5,70.5,100.5]:base=base-box(cx-6.25,-.1,40.75,12.5,6.2,12.5)
# Three cut sections of the user's 17x17-hole, 1.6mm double-sided perfboard.
perf=find('Three-button perfboard PCB');boards=[]
for cx in [40.5,70.5,100.5]:
 board=box(cx-10.16,6,36.84,20.32,1.6,20.32)
 for i in range(8):
  for j in range(8):
   drill=M.Manifold.cylinder(1.8,.5,circular_segments=16).rotate((-90,0,0)).translate((cx-8.89+2.54*i,5.9,38.11+2.54*j))
   board=board-drill
 boards.append(board)
perf['solid']=M.Manifold.compose(boards)
for i,cx in enumerate([40.5,70.5,100.5],1):
 find(f'Tact switch {i} body')['solid']=box(cx-6,1.2,41,12,4.8,12)
 # Show the small switch actuator, removing the old oversized round cap.
 find(f'Tact switch {i} cap')['solid']=M.Manifold.cylinder(6,3.5,circular_segments=N).rotate((-90,0,0)).translate((cx,-4.8,47))
# Button boards are adhesive mounted; remove the separate lp_02 plate.
bf=find('Three-button perfboard retaining frame');parts.remove(bf);removed.append(bf['name'])
for p in list(parts):
 if p['name'].startswith('Three-button perfboard clamp screw'):parts.remove(p)
# No button clips, pads or retainers. PCB fronts contact the panel rear y6;
# adhesive bonds their perimeter to the panel. Switches install from the front
# through the 12.5mm openings and are soldered after board attachment.
# Replace the upper smooth-bore post sections with exact reference mesh sockets.
for row in mounts:
 if row['group'] not in reference_mounts:continue
 spec=reference_mounts[row['group']]
 for (sx,sy),(x,y) in zip(spec['points'],row['points']):
  depth=spec['depth'];seat=row['seat'];radius=row['radius']
  capture_extra=3.0 if row['group']=='reader' else 0.0
  socket=reference_case ^ cyl(sx,sy,spec['top']-depth,radius,depth+capture_extra)
  socket=socket.translate((x-sx,y-sy,seat-spec['top']))
  assert socket.status()==M.Error.NoError and socket.volume()>0
  # Reader includes the two original 3mm locating pins above the PCB seat.
  if row['group']=='reader':
   above=socket ^ cyl(x,y,seat+.001,radius,2.998)
   assert (above.volume()>1)==(sy>0), ('RFID locating pin mismatch',sx,sy)
  # Close the obsolete smooth pilot below the transplanted socket.
  base=base+cyl(x,y,seat-row['depth'],1.31,row['depth'])
  base=(base-cyl(x,y,seat-depth,radius+.01,depth+.05))+socket
  restored=base ^ cyl(x,y,seat-depth+.001,radius-.001,depth-.002)
  expected=socket ^ cyl(x,y,seat-depth+.001,radius-.001,depth-.002)
  assert abs(restored.volume()-expected.volume())<.01, ('Reference socket mismatch',row['group'],x,y)
# Speaker bosses retain their diameter9 support but receive the reference M3
# thread cavity, including its blind conical tip (5mm source capture).
for x,y in mounts[2]['points']:
 void=cyl(16.4,-51.6,-11.25,1.65,5)-reference_case
 void=void.translate((x-16.4,y+51.6,7-(-6.25)))
 base=base+cyl(x,y,3.6,1.31,3.4)
 base=base-void
 assert void.volume()>0
# Convert the former floating USB power pad to adhesive direct on the floor as MT already is.
for p in parts:
 if p['name'].startswith(('USB-C module B loose','USB-C B foam tape')):p['solid']=p['solid'].translate((0,0,-1.6))
# Recessed TFT mounting wall: outer front stays y0; PCB seat y4.5.
# User portrait drawing: upper row3mm, lower row6.92mm =>76.08mm pitch.
# Landscape connector edge is left. Official MSP2807 drawing: holes diameter3.2.
base=base-box(124,0,4,108,14,66)
base=base+box(128,0,4,104,8,71)
# Smooth inside transition from the unchanged 6mm button wall to 8mm TFT wall.
transition=M.CrossSection([[(122,0),(128,0),(128,8),(122,6)]]).extrude(71).translate((0,0,4))
base=base+transition
# PCB rear access pocket; the front bearing land remains at y4.5.
base=base-box(135.7,4.5,11.7,86.6,4,50.6)
# LCD envelope pocket leaves a 0.5mm front bezel lip around the viewing window.
base=base-box(146.1,.5,11.7,69.8,4.01,50.6)
base=base-box(154.6,-.1,14.9,58.6,1,44.2)
frame=find('ILI9341 TFT - no touch wiring retaining');parts.remove(frame);removed.append(frame['name'])
tft=find('ILI9341 TFT - no touch wiring PCB')
tft['solid']=tft['solid'].translate((0,-3.3,0))
tft_points=[(142.92,59),(219,59),(142.92,15),(219,15)]
for x,z in tft_points:
 cavity=(cyl(16.4,-51.6,-11.25,1.65,5)-reference_case).translate((-16.4,51.6,6.25)).rotate((-90,0,0)).translate((x,4.5,z))
 # Stop the reference bore at y0.6, preserving an unbroken exterior face.
 cavity=cavity^box(x-2,.6,z-2,4,4,4)
 base=base-cavity
 drill=M.Manifold.cylinder(1.8,1.6,circular_segments=N).rotate((-90,0,0)).translate((x,4.4,z))
 tft['solid']=tft['solid']-drill
# Include the actual front LCD stack in interference checks, not only the PCB.
lcd=dict(name='TFT LCD front stack - 4mm reference thickness',id='999',solid=box(146.4,.5,12,69.2,4,50),color='#18272D',kind='component',group='front')
# Existing serializers require baseline object records; render/check stack separately.
assert (lcd['solid']^base).volume()<.02
screw_bom=[
 dict(part='TFT',size='M3x5',quantity=4,pass_thickness_mm=1.6,engagement_mm=3.4,head_max_d_mm=6,head_max_h_mm=3.2),
 dict(part='Motor',size='M3x5',quantity=2,pass_thickness_mm=1.2,engagement_mm=3.8,head_max_d_mm=6,head_max_h_mm=3.2),
 dict(part='ULN2003',size='M3x5',quantity=4,pass_thickness_mm=1.6,engagement_mm=3.4,head_max_d_mm=6,head_max_h_mm=3.2),
 dict(part='Speaker',size='M3x5',quantity=4,pass_thickness_mm=2,engagement_mm=3,head_max_d_mm=6,head_max_h_mm=3.2),
 dict(part='RFID',size='M2.5x6',quantity=2,pass_thickness_mm=1.6,engagement_mm=4.4,head_max_d_mm=5,head_max_h_mm=3.2),
]
def screw_z(x,y,bearing,length,diameter,head_d):
 return cyl(x,y,bearing-length,diameter/2,length)+cyl(x,y,bearing,head_d/2,3.2)
# Replace the inherited arbitrary 7mm shanks with selected kit-length envelopes.
for p in parts:
 if p['name'].startswith('ILI9341') and p['kind']=='fastener':
  idx=int(p['name'].split('clamp screw ')[1].split()[0])-1;x,z=tft_points[idx]
  p['solid']=screw_z(x,0,6.1,5,3,6).rotate((-90,0,0)).translate((0,0,z))
 if p['name'].startswith('Motor ear screw'):
  bb=p['solid'].bounding_box();x=(bb[0]+bb[3])/2;y=(bb[1]+bb[4])/2
  p['solid']=screw_z(x,y,68.7,5,3,6)
for group,points,bearing,length,diameter,head_d in [
 ('reader',mounts[0]['points'][:2],70.5,6,2.5,5),
 ('driver',mounts[1]['points'],19.6,5,3,6),
 ('speaker',mounts[2]['points'],9,5,3,6)]:
 refs=[p for p in original_parts if p['group']==group and p['kind']=='fastener']
 for ref,(x,y) in zip(refs,points):
  ref['solid']=screw_z(x,y,bearing,length,diameter,head_d);parts.append(ref)
# Remove obsolete lid screw representations. Reuse existing post locations as
# loose locating sockets, not threaded fasteners.
lid_points=[]
for p in list(parts):
 if p['name'].startswith('Lid fixing'):
  bb=p['solid'].bounding_box();lid_points.append(((bb[0]+bb[3])/2,(bb[1]+bb[4])/2));parts.remove(p)
for x,y in lid_points:
 base=base+cyl(x,y,69.8,4.11,5.2)
 base=base-cyl(x,y,70,2.3,5.1)
# Full side grille: recessed 1.6mm lattice with a rounded, thick perimeter.
def grille_window(x,depth):
 q=box(x,18,12,depth,202,51)+box(x,12,18,depth,214,39)
 for yy in (18,220):
  for zz in (18,57):
   q=q+M.Manifold.cylinder(depth,6,circular_segments=48).rotate((0,90,0)).translate((x,yy,zz))
 return q
window=grille_window(-1,6)
# Recess exterior by 1.2mm; original wall is 2.8mm thick.
base=base-grille_window(-.1,1.3)
holes=[]
for row in range(11):
 for col in range(43):
  yy=12+col*5.2+(2.6 if row%2 else 0)
  zz=12+row*5.2
  holes.append(M.Manifold.cube((6,2.69,2.69),True).rotate((45,0,0)).translate((1.5,yy,zz)))
base=base-(M.Manifold.batch_boolean(holes,M.OpType.Add)^window)
# Delete lithium battery cradle and its mounting pad, retain the flat floor.
base=base-box(161.5,169,3,54,44,14)
for p in list(parts):
 if p['name'].startswith('Battery retaining foam'):parts.remove(p);removed.append(p['name'])
 elif p['name'].startswith('Battery 50'):p['solid']=p['solid'].translate((0,0,-2.6))
# Left-offset Anker A1665 power bank; independent raised breadboard stand.
base=base-box(13,12,3,103,75,15)
for p in list(parts):
 if p['name'].startswith(('USB-C module B','USB-C B foam')):parts.remove(p);removed.append(p['name'])
 elif p['name'].startswith(('MAIN breadboard','NU40','DFPlayer')):p['solid']=p['solid'].translate((0,0,12.6))
powerbank=box(13.5,14,3.4,102,71,8.6)
stand=box(41,18,14,166,55,2)+box(41,8,14,8,83,2)
for x,y in [(45,10),(45,89),(203,22),(203,69)]:stand=stand+cyl(x,y,3,2.5,11.1)
parts.append(dict(name='Anker A1665 powerbank102x71x8.6',id='9000',solid=powerbank,color='#6672C7',kind='component',group='powerbank'))
parts.append(dict(name='MAIN breadboard raised stand - removable',id='9001',solid=stand,color=cream,kind='print',group='main_stand'))
left['solid']=base^box(0,0,0,124,D,H);right['solid']=base^box(124,0,0,124,D,H)
for y in [82,128,161]:
 male=tongue(y,2.5,7)
 left['solid']=left['solid']+box(116,y-7,2,8,14,7.5)+male
 female=box(124,y-7,2,11,14,9.5)-joint_socket(y,-10,19.8)
 right['solid']=(right['solid']+female)-joint_socket(y,-10,19.8)
 seam.append(dict(y=y,type='vertical dovetail',side_gap_mm=.3,insertion_direction='right half down Z',engagement_mm=7))
# Lid halves likewise join vertically, then lower onto five case locating pegs.
for p in parts:
 if not p['name'].startswith('Lid -'):continue
 isleft='LEFT'in p['name'];s=p['solid']^box(-1,-1,75,W+2,D+2,3)
 for x,y in lid_points:
  if (x<124)!=isleft:continue
  s=s+cyl(x,y,75,3.3,3)
  peg=M.Manifold.cylinder(4.5,1.8,2,circular_segments=N).translate((x,y,70.5))
  s=s+peg
 # Fill obsolete splice holes; no screw openings in the new lid.
 for y in [25,225]:
  s=s+cyl(117 if isleft else 131,y,75,1.75,3)
  if isleft:s=s+tongue(y,75,3)
  else:s=s-joint_socket(y,74.9,3.2)
 p['solid']=s-cyl(110,119,74.9,4.5,3.2)
# Verify the complete empty case halves can approach vertically without overlap.
for offset in [0,.5,1,2,4,8,12]:
 assert (left['solid'] ^ right['solid'].translate((0,0,offset))).volume()<.01, ('Case insertion collision',offset)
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
  obj=resources.find("m:object[@id='"+p['id']+"']",ns)
  if obj is None:
   obj=E.SubElement(resources,'{'+ns['m']+'}object',{'id':p['id'],'type':'model','name':p['name'],'pid':'1','pindex':'0'})
   pc=E.SubElement(co,'part',{'id':p['id'],'subtype':'normal_part'});E.SubElement(pc,'metadata',{'key':'name','value':p['name']})
   mats=resources.find('m:basematerials',ns);idx=len(mats);E.SubElement(mats,'{'+ns['m']+'}base',{'name':p['color'],'displaycolor':p['color']+'FF'});obj.set('pindex',str(idx))
  else:obj.remove(obj.find('m:mesh',ns))
  if p['name'].startswith(('Anker A1665','Battery 50')):
   col='#6672C7' if p['name'].startswith('Anker A1665') else '#DA973F';mats=resources.find('m:basematerials',ns);idx=len(mats);E.SubElement(mats,'{'+ns['m']+'}base',{'name':col,'displaycolor':col+'FF'});obj.set('pindex',str(idx))
  s=p['solid']
  if cut and p['name'].startswith('Base shell'):s=s-box(-1,-1,25,W+2,7,H+5)
  v,f=mesh(s);m=E.SubElement(obj,'{'+ns['m']+'}mesh');vs=E.SubElement(m,'{'+ns['m']+'}vertices');fs=E.SubElement(m,'{'+ns['m']+'}triangles')
  for xyz in v:E.SubElement(vs,'{'+ns['m']+'}vertex',{k:f'{a:.6f}'for k,a in zip(('x','y','z'),xyz)})
  for tri in f:E.SubElement(fs,'{'+ns['m']+'}triangle',{k:str(a)for k,a in zip(('v1','v2','v3'),tri)})
  E.SubElement(refs,'{'+ns['m']+'}component',{'objectid':p['id'],'transform':'1 0 0 0 1 0 0 0 1 0 0 0'})
 par.set('name','Seven-part enclosure prototype')
 data=dict(files);data['3D/3dmodel.model']=E.tostring(r,encoding='utf-8',xml_declaration=True);data['Metadata/model_settings.config']=E.tostring(cfg,encoding='utf-8',xml_declaration=True)
 # Remove stale saved thumbnails, which show old breadboard clamps.
 for n in list(data):
  if n.endswith('.png'):del data[n]
 with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED)as z:
  for n,d in data.items():z.writestr(n,d)
printed=[p for p in parts if p['kind']=='print'];assert len(printed)==6,[p['name']for p in printed]
internal=[p for p in parts if p['group']!='lid'];structure=[p for p in internal if p['kind']=='print']
write(OUT/'assembled.3mf',parts);write(OUT/'internal.3mf',internal,True);write(OUT/'structure-with-lid.3mf',printed);write(OUT/'structure-open.3mf',structure);write(OUT/'structure.3mf',structure,True)
for path in [OUT/n for n in ['assembled.3mf','internal.3mf','structure-with-lid.3mf','structure-open.3mf','structure.3mf']]:
 with zipfile.ZipFile(path)as zz:data={n:zz.read(n)for n in zz.namelist()}
 rr=E.fromstring(data['3D/3dmodel.model'])
 for a in rr.findall('m:metadata',ns):
  if a.get('name')=='Title':a.text='Seven printed parts - estimated direct PCB screw mounting'
 par=rr.find("m:resources/m:object[@id='"+parent.get('id')+"']",ns)
 par.set('name','Seven printed parts - prototype fit pending')
 data['3D/3dmodel.model']=E.tostring(rr,encoding='utf-8',xml_declaration=True)
 cfg=E.fromstring(data['Metadata/model_settings.config'])
 for a in cfg.find("object[@id='"+parent.get('id')+"']").findall('metadata'):
  if a.get('key')=='name':a.set('value','Seven printed parts - prototype fit pending')
 data['Metadata/model_settings.config']=E.tostring(cfg,encoding='utf-8',xml_declaration=True)
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED)as zz:
  for n,d in data.items():zz.writestr(n,d)
report=dict(actual_print_part_count=7,removed=removed,case_mm=[248,238,75],rubber_feet='Four purchased adhesive rubber feet >=6mm, not printed',mount_details=mounts,screw_bom=screw_bom,seam_blocks=seam,parts=[],print_overlaps=[],component_print_overlaps=[],component_pair_overlaps=[],print_connected_components={})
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
# Full maximum head envelopes must clear all plastic and electronic bodies.
report['screw_head_overlaps']=[]
for p in parts:
 if p['kind']!='fastener':continue
 bb=p['solid'].bounding_box()
 if p['name'].startswith('ILI9341'):region=box(bb[0]-.1,bb[4]-3.2,bb[2]-.1,bb[3]-bb[0]+.2,3.3,bb[5]-bb[2]+.2)
 else:region=box(bb[0]-.1,bb[1]-.1,bb[5]-3.2,bb[3]-bb[0]+.2,bb[4]-bb[1]+.2,3.3)
 head=p['solid']^region
 for q in parts:
  if q['kind']=='fastener':continue
  v=(head^q['solid']).volume()
  if v>.02:report['screw_head_overlaps'].append(dict(screw=p['name'],part=q['name'],mm3=v))
assert not report['screw_head_overlaps'],report['screw_head_overlaps']
report['powerbank_layout']=dict(size_mm=[102,71,8.6],bounds=powerbank.bounding_box(),main_board_raise_mm=12.6,stand_deck_z_mm=[14,16],battery_to_stand_gap_mm=2,other_boards_moved=False,usb_module_B_removed=True,connector_cable_physical_check_pending=True)
report['tft_mount']=dict(hole_diameter_mm=3.2,pitch_mm=[76.08,44],positions_xz=tft_points,screw='M3x5',quantity=4,pcb_thickness_mm=1.6,thread_engagement_mm=3.4,source='https://www.lcdwiki.com/res/MSP2807/MSP2807_Size.pdf',pitch_source='User drawing:3mm upper/6.92mm lower row; landscape connector left',pcb_seat_y_mm=4.5,screen_recess_mm=.5,wall_thickness_mm=8,lcd_envelope_checked=True,retaining_frame_removed=True)
report['hub_fit_mm']=dict(hub_diameter=8.2,hub_flat_width=6.6,platter_bore=8.45,platter_flat_width=6.85,radial_gap=.125,spindle_diameter=3.2,spindle_projection=5,lp_center_hole=3.6)
(OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps({k:report[k]for k in ['print_connected_components','print_overlaps','component_print_overlaps','component_pair_overlaps']},ensure_ascii=False),flush=True)
assert not any(report[k]for k in ('print_overlaps','component_print_overlaps','component_pair_overlaps'))
assert all(n==1 for n in report['print_connected_components'].values()),report['print_connected_components']
WORK=Path(tempfile.mkdtemp(prefix='lp-cad-build-'));ip=WORK/'individual-print-parts';ip.mkdir();rows=[]
for i,p in enumerate(printed,1):
 number=9 if p['group']=='main_stand' else 3 if p['name'].startswith('Low-profile shaft hub') else (4 if p['name'].startswith('Base shell LEFT') else 5 if p['name'].startswith('Base shell RIGHT') else 6 if p['name'].startswith('Lid - LEFT') else 7)
 fn=f'{number:02d}.3mf';export(ip/fn,[(p['name'],p['solid'],p['color'])]);rows.append(dict(file=fn,name=p['name']))
platter=platter_assembly.translate((-110,-119,-78.2))
export(ip/'08.3mf',[('Platter - 65mm with integral 3.2mm spindle',platter,cream)])
rows.append(dict(file='08.3mf',name='Platter - 65mm with integral 3.2mm spindle'))
# Optional single LP trial. Preserve the original record's central groove geometry,
# extending only its outer annulus; fit the LP hole to the new diameter3.2 centering spindle.
with zipfile.ZipFile(ROOT/'RFIDRecordPlayer.3mf') as dz:dr=E.fromstring(dz.read('3D/3dmodel.model'))
do=dr.find("m:resources/m:object[@id='9']",ns)
dv=np.array([[float(a.get(k))for k in ('x','y','z')]for a in do.findall('m:mesh/m:vertices/m:vertex',ns)],np.float32)
df=np.array([[int(a.get(k))for k in ('v1','v2','v3')]for a in do.findall('m:mesh/m:triangles/m:triangle',ns)],np.uint32)
disc=M.Manifold(M.Mesh(dv,df)).translate((0,0,1.2))
def disc_cyl(x,y,z,r,h):return M.Manifold.cylinder(h,r,circular_segments=384).translate((x,y,z))
disc=disc+disc_cyl(0,0,0,75,.4)+(disc_cyl(0,0,0,75,2)-disc_cyl(0,0,-.1,52,2.2))
disc=disc-disc_cyl(0,0,-.1,1.8,2.2)
disc=disc-disc_cyl(0,0,-.1,32.8,.5)-disc_cyl(42.5,0,-.1,10.2,.4)
# 0.3mm radial clearance and 0.2mm roof clearance above each 0.8mm dog.
for dx in (-20,20):
 disc=disc-disc_cyl(dx,0,.39,2.3,1.01)
assert disc.status()==M.Error.NoError and sum(a.volume()>1e-4 for a in disc.decompose())==1
placed=disc.translate((110,119,82));clashes=[]
for p in parts:
 if p['name'].startswith(('LP disk perimeter','NFC tag')):continue
 v=(placed^p['solid']).volume()
 if v>.02:clashes.append(dict(part=p['name'],mm3=v))
assert not clashes,clashes
export(ip/'disc_150mm_test.3mf',[('LP TEST - 150mm record 2mm thick',disc,'#30383C')])
rows.append(dict(file='disc_150mm_test.3mf',output_file='disc_150mm_test.3mf',name='LP TEST - 150mm record 2mm thick'))
(ip/'index.json').write_text(json.dumps(rows,indent=2))
report['lp_drive_fit']=dict(dog_count=2,dog_diameter_mm=4,dog_projection_mm=.8,dog_radius_mm=20,pocket_diameter_mm=4.6,pocket_depth_from_seat_mm=1,radial_clearance_mm=.3,roof_clearance_mm=.2,remaining_lp_roof_mm=.6)
# Verify a straight lift-off path clears the dogs, spindle and fixed components.
for lift in (0,.2,.5,.8,1,3,6):
 lifted=placed.translate((0,0,lift))
 for p in parts:
  if p['name'].startswith(('LP disk perimeter','NFC tag')):continue
  assert (lifted^p['solid']).volume()<.02,(lift,p['name'])
report['lp_trial']=dict(file='disc_150mm_test.3mf',quantity=1,diameter_mm=150,thickness_mm=2,center_hole_mm=3.6,platter_pocket_diameter_mm=65.6,platter_pocket_depth_mm=.4,tag_pocket_diameter_mm=20.4,tag_pocket_depth_mm=.3,tag_radius_mm=42.5,placed_bottom_z_mm=82,volume_mm3=disc.volume(),static_clashes=clashes,physical_tested=False)
(OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
preview_parts=[p for p in internal if not p['name'].startswith(('LP disk perimeter','NFC tag'))]
preview_parts.append(dict(name='LP150 trial',solid=placed,color='#30383C',kind='component',group='mechanism'))
scene(preview_parts,size=(1500,1100),cutaway=True).save(OUT/'disc-150mm-preview.png')
# Enlarged cutaway of only the mechanism: half the LP is removed for visibility.
cut_disc=placed^box(34,119,81.9,152,76,4)
mechanism=[motor,hub,find('Platter perimeter'),dict(name='Half LP',solid=cut_disc,color='#30383C',kind='component')]
scene(mechanism,size=(1500,1100)).save(OUT/'disc-150mm-mechanism.png')
# Both faces of the actual trial mesh, without invented surface markings.
a=scene([dict(name='Trial top',solid=disc,color='#30383C',kind='component')],size=(750,650))
b=scene([dict(name='Trial underside',solid=disc,color='#88949B',kind='component')],size=(750,650),under=True)
plate=Image.new('RGB',(1500,700),'#F4F3EF');plate.paste(a,(0,40));plate.paste(b,(750,40));draw=ImageDraw.Draw(plate)
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',24)
draw.text((25,15),'TOP | diameter150 / thickness2 / hole3.6 mm',font=font,fill='#263F49')
draw.text((775,15),'UNDERSIDE | 2 drive pockets + NFC pocket at R42.5',font=font,fill='#263F49')
plate.save(OUT/'disc-150mm-faces.png')
scene(internal,size=(1500,1100),cutaway=True).save(OUT/'internal-preview.png');scene(structure,size=(1500,1100),cutaway=True).save(OUT/'structure-only-preview.png')
scene([left|dict(solid=left['solid']^box(0,0,0,3,238,75))],size=(1400,750)).save(OUT/'speaker-grille-preview.png')
print('Seven-piece powerbank prototype generated',flush=True)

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
