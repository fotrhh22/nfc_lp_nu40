"""Package the current eight-part enclosure for X1C; invoked by build_enclosure.py."""
import sys,json,zipfile,struct,ast,math,os
from pathlib import Path
import xml.etree.ElementTree as E
import numpy as np
import manifold3d as M
REV='27' # Current eight-part geometry, no per-version output folders
ROOT=Path(__file__).resolve().parents[3]; OUT=ROOT/'projects/lp-player/design/current'; PD=OUT/'print';PD.mkdir(exist_ok=True)
for stale in list(PD.glob('lp_*.3mf'))+list(PD.glob('lp_*.stl')):stale.unlink()
ns={'m':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
tree=ast.parse((Path(__file__).parent/'build_enclosure.py').read_text())
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('mesh','export')],type_ignores=[]),'helpers','exec'))
with zipfile.ZipFile(ROOT/'RFIDRecordPlayer.3mf') as z:settings=json.loads(z.read('Metadata/project_settings.config'))
settings.update({'printer_model':'Bambu Lab X1 Carbon','printer_variant':'0.4','printer_settings_id':'Bambu Lab X1 Carbon 0.4 nozzle','print_settings_id':'0.20mm Standard @BBL X1C','filament_settings_id':['Bambu PLA Basic @BBL X1C'],'filament_type':['PLA'],'filament_colour':['#FFFFFF'],'filament_map':['1'],'filament_map_mode':'Manual','curr_bed_type':'Textured PEI Plate','nozzle_diameter':['0.4'],'layer_height':'0.2','wall_loops':'4','sparse_infill_density':'25%','sparse_infill_pattern':'gyroid','enable_prime_tower':'0','enable_support':'1','support_type':'tree(auto)','support_threshold_angle':'40','brim_type':'outer_only','brim_width':'4','printable_area':['0x0','256x0','256x256','0x256']})
# Existing reference settings already select X1C / PLA; clear inherited assembly-only state.
settings.pop('filament_colour_type',None)
(PD/'x1c-settings.json').write_text(json.dumps(settings,indent=2))
def readsolid(path):
 with zipfile.ZipFile(path) as z:r=E.fromstring(z.read('3D/3dmodel.model'))
 o=r.find('m:resources/m:object',ns)
 # export helper emits basematerials then direct mesh object(s).
 if o.find('m:mesh',ns) is None:o=next(a for a in r.findall('m:resources/m:object',ns) if a.find('m:mesh',ns) is not None)
 v=np.array([[float(a.get(k)) for k in ('x','y','z')] for a in o.findall('m:mesh/m:vertices/m:vertex',ns)],np.float32)
 f=np.array([[int(a.get(k)) for k in ('v1','v2','v3')] for a in o.findall('m:mesh/m:triangles/m:triangle',ns)],np.uint32)
 return M.Manifold(M.Mesh(v,f))
def project(path,name,solid,support=True,brim=4):
 v,f=mesh(solid);lo=v.min(0);hi=v.max(0);size=hi-lo
 assert max(size)<=250,(name,size)
 # All objects share a single extruder; reference component colors are NOT printable filament maps.
 shift=np.array([128-size[0]/2,128-size[1]/2,0])-lo
 if size[0]>230 and size[1]>220:
  shift[0]=20-lo[0];brim=0 # clear X1C front-left excluded18x28 region
 if 210<size[0]<=230 and size[1]>220:shift[0]=24-lo[0] # 4mm brim clear of X1C18x28 excluded corner
 solid=solid.translate(shift)
 export(path,[(name,solid,'#FFFFFF')])
 with zipfile.ZipFile(path) as z:items={n:z.read(n) for n in z.namelist()}
 conf=dict(settings);conf['enable_support']='1' if support else '0';conf['brim_width']=str(brim);conf['brim_type']='outer_only' if brim else 'no_brim'
 if int(REV)>=13 and ('Base shell' in name or name.startswith('Lid -')):
  conf['wall_generator']='arachne';conf['top_surface_pattern']='monotonic'
 items['Metadata/project_settings.config']=json.dumps(conf).encode()
 r=E.fromstring(items['3D/3dmodel.model'])
 E.SubElement(r,'{'+ns['m']+'}metadata',{'name':'Application'}).text='BambuStudio-02.09.02.62'
 E.SubElement(r,'{'+ns['m']+'}metadata',{'name':'BambuStudio:3mfVersion'}).text='1'
 items['3D/3dmodel.model']=E.tostring(r,encoding='utf-8',xml_declaration=True)
 config=E.Element('config');obj=E.SubElement(config,'object',{'id':'2'});E.SubElement(obj,'metadata',{'key':'name','value':name});E.SubElement(obj,'metadata',{'key':'extruder','value':'1'})
 part=E.SubElement(obj,'part',{'id':'2','subtype':'normal_part'});E.SubElement(part,'metadata',{'key':'name','value':name})
 plate=E.SubElement(config,'plate');E.SubElement(plate,'metadata',{'key':'plater_id','value':'1'});E.SubElement(plate,'metadata',{'key':'plater_name','value':name})
 instance=E.SubElement(plate,'model_instance');E.SubElement(instance,'metadata',{'key':'object_id','value':'2'});E.SubElement(instance,'metadata',{'key':'instance_id','value':'0'});E.SubElement(instance,'metadata',{'key':'identify_id','value':'1'})
 items['Metadata/model_settings.config']=E.tostring(config,encoding='utf-8',xml_declaration=True)
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
  for n,b in items.items():z.writestr(n,b)
 # STL uses local mm coordinates on z0, not the translated plate coordinates.
 v,f=mesh(solid);v=v-v.min(0)
 with path.with_suffix('.stl').open('wb') as out:
  out.write(f'NFC LP V{REV} | units mm'.encode().ljust(80,b' '));out.write(struct.pack('<I',len(f)))
  for tri in f:
   a,b,c=v[tri];n=np.cross(b-a,c-a);n/=max(np.linalg.norm(n),1e-12)
   out.write(struct.pack('<12fH',*n,*a,*b,*c,0))
 return {'file':path.name,'name':name,'size_mm':size.tolist(),'support_enabled':support,'brim_mm':brim,'single_extruder':True}
report=[]
for row in json.loads((Path(os.environ['LP_CAD_WORK'])/'individual-print-parts/index.json').read_text()):
 solid=readsolid(Path(os.environ['LP_CAD_WORK'])/'individual-print-parts'/row['file']);name=row['name']
 # Vertical PCB frame parts are laid with their broad planar face on the bed.
 if 'Three-button' in name or 'ILI9341' in name:solid=solid.rotate((90,0,0))
 if REV=='27' and name.startswith('Lid -'):solid=solid.rotate((180,0,0))
 # Battery straps have underside flat; other broad structural trays stay in assembly orientation.
 support=any(a in name for a in ['Base shell','motor bridge','tray','Deck'])
 report.append(project(PD/('lp_'+Path(row['file']).stem+'.3mf'),name,solid,support,4 if support else 0))
# Three interchangeable sliding-fit coupons. Fixed electronic footprints are never globally scaled.
def box(x,y,z,w,d,h):return M.Manifold.cube((w,d,h)).translate((x,y,z))
for code,gap in [('A',.15),('B',.20),('C',.30)]:
 if REV in ('26','27'):
  # Test the revised mounting mechanism, not an unrelated sliding joint.
  pilot={'A':2.4,'B':2.6,'C':2.8}[code]
  boss=M.Manifold.cylinder(12,4.3,circular_segments=64)-M.Manifold.cylinder(12,pilot/2,circular_segments=64).translate((0,0,1.6))
  boss=boss+box(-6,-6,0,12,12,2)
  cap=box(14,-7,0,16,14,4.4)-M.Manifold.cylinder(6,1.7,circular_segments=64).translate((22,0,-.1))-M.Manifold.cylinder(3,3.15,circular_segments=64).translate((22,0,2))
  report.append(project(PD/f'screw_fit_{code}_pilot{pilot:.1f}mm.3mf',f'SCREW FIT {code}: pilot {pilot:.1f}mm / head recess6.3mm',boss+cap,False,0))
  continue
 # 10mm tongue into 10+2gap socket, each socket/tongue separate bodies for testing.
 female=box(0,0,0,20,18,5)-box(5-gap,3-gap,1.6,10+2*gap,12+2*gap,5)
 male=box(26,0,0,16,3,5)+box(29,3,0,10,12,3)
 report.append(project(PD/f'fit_{code}_side-gap{gap:.2f}mm.3mf',f'FIT {code}: side gap {gap:.2f}mm',female+male,False,0))
(PD/'print-manifest.json').write_text(json.dumps(report,indent=2))
print('Packaged',len(report),'projects. Maximum part dimension',max(max(r['size_mm']) for r in report))
