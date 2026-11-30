"""Exercise pending MP3 registration and shared spectra in an isolated project."""
import importlib.util,json,shutil,subprocess,sys,tempfile,unittest,wave
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
class PendingAudioTest(unittest.TestCase):
 def test_packed_spectrum_preserves_every_original_pixel_height(self):
  spec=importlib.util.spec_from_file_location('lp_generator',ROOT/'tools/build-lp-player.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  raw=bytes(range(256))*5;packed=module.pack_display_heights(raw)
  self.assertEqual(len(packed),len(raw)*3//4)
  with tempfile.TemporaryDirectory(prefix='lp-spectrum-packing-') as folder:
   temp=Path(folder);(temp/'raw').write_bytes(raw);(temp/'packed').write_bytes(packed)
   subprocess.run(['c++','-std=c++11','-O2','-I'+str(ROOT/'tools/lp-player'),str(ROOT/'tests/lp-spectrum-packing.cpp'),'-o',str(temp/'verify')],check=True)
   subprocess.run([str(temp/'verify'),str(temp/'raw'),str(temp/'packed')],check=True)
  with self.assertRaises(ValueError):module.pack_display_heights(b'\x00')
 def test_christmas_titles_wrap_at_words(self):
  spec=importlib.util.spec_from_file_location('lp_generator',ROOT/'tools/build-lp-player.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  draw=ImageDraw.Draw(Image.new('L',(164,48)));font=ImageFont.truetype(str(module.FONT),22)
  for title in ['Make It To Christmas','Like It’s Christmas','Snow In California','All I Want for Christmas Is You']:
   lines=module.wrap_label(draw,title,font)
   self.assertEqual(' '.join(lines),title)
   self.assertTrue(all(draw.textlength(line,font=font)<=162 for line in lines))
   self.assertTrue(all(word in title.split() for line in lines for word in line.split()))
 def test_shared_reference_without_substituting_actual_audio(self):
  with tempfile.TemporaryDirectory(prefix='lp-pending-test-') as folder:
   root=Path(folder);(root/'tools').mkdir();shutil.copy2(ROOT/'tools/build-lp-player.py',root/'tools/build-lp-player.py')
   shutil.copytree(ROOT/'tools/lp-player',root/'tools/lp-player',ignore=shutil.ignore_patterns('__pycache__','enclosure'))
   (root/'config').mkdir();shutil.copy2(ROOT/'config/hardware.json',root/'config/hardware.json')
   library=root/'projects/lp-player';library.mkdir(parents=True)
   for name,seconds in [('reference.wav',1),('actual.wav',2)]:
    with wave.open(str(library/name),'wb') as f:
     f.setnchannels(1);f.setsampwidth(2);f.setframerate(8000);f.writeframes(b'\0'*(8000*seconds*2))
   Image.new('RGB',(8,8),'blue').save(library/'cover.png')
   catalog=library/'catalog.json';tracks=[]
   for i in range(2):tracks.append({'id':['pending','actual'][i],'uid':['11223344','55667788'][i],'trackNumber':i+1,'title':'Song','artist':'Artist','durationMs':(i+1)*1000,'audio':None if i==0 else 'actual.wav','audioPending':i==0,'durationIsPlaceholder':i==0,'spectrumAudio':'reference.wav','cover':'cover.png'})
   catalog.write_text(json.dumps({'version':1,'tracks':tracks}))
   command=[sys.executable,str(root/'tools/build-lp-player.py')]
   result=subprocess.run(command,capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stderr)
   assets=root/'firmware/lp_player/lp_assets.h';self.assertEqual(assets.read_text().count('const uint8_t lpSpectrum'),1)
   manifest=library/'validation.json';report=json.loads(manifest.read_text());self.assertTrue(report['tracks'][0]['audioPending']);self.assertFalse(report['tracks'][1]['audioPending'])
   for track in report['tracks']:self.assertEqual(track['spectrum']['storedBytes'],track['spectrum']['frameCount']*15)
   before=assets.read_bytes(),manifest.read_bytes()
   hardware=root/'config/hardware.json';original_hardware=hardware.read_text();settings=json.loads(original_hardware)
   settings['pins']['motor_in1']=settings['pins']['tft_cs'];hardware.write_text(json.dumps(settings))
   result=subprocess.run(command,capture_output=True,text=True);self.assertNotEqual(result.returncode,0);self.assertIn('distinct integers',result.stderr)
   self.assertEqual(before,(assets.read_bytes(),manifest.read_bytes()))
   hardware.write_text(original_hardware)
   for key,value in [('motorStartRpm',True),('motorTargetRpm',8),('motorTargetRpm',float('nan')),('motorAccelerationRpmPerSec',0),('motorHalfStepsPerRevolution',4096.5),('motorStartRpm',3)]:
    bad=json.loads(original_hardware);bad[key]=value
    if key=='motorStartRpm' and value==3:bad['motorTargetRpm']=2
    hardware.write_text(json.dumps(bad))
    result=subprocess.run(command,capture_output=True,text=True);self.assertNotEqual(result.returncode,0)
    self.assertEqual(before,(assets.read_bytes(),manifest.read_bytes()))
   hardware.write_text(original_hardware)
   result=subprocess.run(command+['--prepare-sd'],capture_output=True,text=True);self.assertNotEqual(result.returncode,0);self.assertIn('Actual MP3 files are pending',result.stderr)
   self.assertFalse((library/'sd-card').exists());self.assertEqual(before,(assets.read_bytes(),manifest.read_bytes()))
   # Supplying the real MP3/WAV clears pending flags while retaining the explicit spectrum reference.
   command=[sys.executable,str(ROOT/'tools/lp-catalog.py'),'--catalog',str(catalog),'add','--id','pending','--uid','11223344','--audio',str(library/'actual.wav'),'--title','Song','--artist','Artist','--replace']
   result=subprocess.run(command,capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stderr)
   track=json.loads(catalog.read_text())['tracks'][0];self.assertNotIn('audioPending',track);self.assertNotIn('durationIsPlaceholder',track);self.assertEqual(track['durationMs'],2000);self.assertEqual(track['spectrumAudio'],'reference.wav')
if __name__=='__main__':unittest.main()
