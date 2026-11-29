"""Read back and slice current print projects in a temporary folder; never upload."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,json,re,sys,tempfile,shutil
REV='27'
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'projects/lp-player/design/current';PD=OUT/'print';VD=Path(tempfile.mkdtemp(prefix='lp-cad-slices-'))
CLI='/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
rows=json.loads((PD/'print-manifest.json').read_text())
def check(row):
 path=PD/row['file'];dest=VD/path.stem;dest.mkdir(exist_ok=True)
 result=subprocess.run([CLI,'--debug','2','--slice','1','--export-settings',str(dest/'settings.json'),'--outputdir',str(dest),str(path)],cwd=dest,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 (dest/'log.txt').write_text(result.stdout)
 g=dest/'plate_1.gcode';config=json.loads((dest/'settings.json').read_text()) if (dest/'settings.json').exists() else {}
 keys={'printer_model':'Bambu Lab X1 Carbon','printer_variant':'0.4','curr_bed_type':'Textured PEI Plate','layer_height':'0.2','wall_loops':'4','sparse_infill_pattern':'gyroid','sparse_infill_density':'25%'}
 valid=all(config.get(k)==v for k,v in keys.items())
 complete=g.exists() and '; total layer number:' in g.read_text()[:2000] and '; filament end gcode' in g.read_text() # refine after actual footer inspection
 if g.exists():
  txt=g.read_text();complete='; total layer number:' in txt[:2000] and 'EXECUTABLE_BLOCK_END' in txt
 else:txt=''
 row=dict(row,cli_exit_code=result.returncode,settings_readback_passed=valid,gcode_generated=g.exists(),gcode_complete=complete,warning_count=result.stdout.count('[warning]'),error_count=result.stdout.count('[error]'),gcode_header=txt[:430])
 print(path.name,result.returncode,'settings',valid,'gcode',g.exists(),flush=True)
 return row
with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(check,rows))
report=json.loads((OUT/'validation.json').read_text());report['slices']=results;(OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
assert all(r['cli_exit_code']==0 and r['settings_readback_passed'] and r['gcode_generated'] and r['gcode_complete'] and r['error_count']==0 for r in results), 'See report.json'
print('PASS',len(results),'X1C project readbacks and local slices')

shutil.rmtree(VD)
