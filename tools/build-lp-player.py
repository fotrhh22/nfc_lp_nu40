#!/usr/bin/env python3
"""Generate the two-file LP player, raster assets and source-aware manifest locally."""
import argparse,hashlib,json,math,re,subprocess,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
ROOT=Path(__file__).resolve().parent.parent
FONT=Path('/System/Library/Fonts/AppleSDGothicNeo.ttc')
MONO=Path('/System/Library/Fonts/Menlo.ttc')
sys.path.insert(0,str(ROOT/'tools/lp-player'))
from spectrum import analyze_spectrum,pack_display_heights
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def packed(image):
 bits=[1 if v>100 else 0 for v in image.convert('L').tobytes()];out=bytearray((len(bits)+7)//8)
 for i,v in enumerate(bits):
  if v:out[i//8]|=0x80>>(i%8)
 return out

def wrap_label(draw,text,font,width=162):
 lines=['']
 for word in text.split():
  candidate=(lines[-1]+' '+word).strip()
  if draw.textlength(candidate,font=font)<=width:lines[-1]=candidate;continue
  if lines[-1]:lines.append('')
  # Preserve normal words; split only a word that cannot fit on its own.
  for ch in word:
   if lines[-1] and draw.textlength(lines[-1]+ch,font=font)>width:lines.append('')
   lines[-1]+=ch
 return lines

def label(text,size,height):
 im=Image.new('L',(164,height));draw=ImageDraw.Draw(im);font=ImageFont.truetype(str(FONT),size)
 # Wrap to pixel width and scale font down when a long title needs more room.
 for font_size in range(size,9,-1):
  font=ImageFont.truetype(str(FONT),font_size);lines=wrap_label(draw,text,font)
  if len(lines)*(font_size+2)<=height:break
 if len(lines)*(font_size+2)>height:raise ValueError('Title/artist too long for display: '+text)
 for i,line in enumerate(lines):draw.text((0,i*(font_size+2)),line,font=font,fill=255)
 return packed(im)

def placeholder(index):
 im=Image.new('RGB',(112,112));p=im.load()
 for y in range(112):
  for x in range(112):
   t=(x+y)/222;p[x,y]=(int(82+118*t),int(194-104*t),int(243-23*t))
 d=ImageDraw.Draw(im)
 for radius in [43,39,35,31,27,23]:d.ellipse((56-radius,56-radius,56+radius,56+radius),outline=(184,220,255),width=1)
 d.ellipse((43,43,69,69),fill=(90,135,230));d.ellipse((53,53,59,59),fill=(225,243,255))
 return im

def arr(name,values,ctype='uint8_t'):
 values=list(values);digits=4 if ctype=='uint16_t' else 2
 lines=[f'const {ctype} {name}[] = {{']
 for i in range(0,len(values),20):lines.append(','.join(f'0x{x:0{digits}x}' for x in values[i:i+20])+',')
 return '\n'.join(lines+['};'])

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--catalog',default='projects/lp-player/catalog.json');parser.add_argument('--prepare-sd',action='store_true');args=parser.parse_args()
 hardware=json.loads((ROOT/'config/hardware.json').read_text());pins=hardware['pins']
 required=['tft_cs','tft_dc','tft_reset','spi_mosi','spi_miso','spi_sck','button_play','button_volume_up','button_volume_down','rfid_cs','rfid_reset','dfplayer_uart_rx','dfplayer_uart_tx']+[f'motor_in{i}'for i in range(1,5)]
 values=[pins[k]for k in required]
 if hardware.get('touchEnabled') is not False:raise ValueError('This build supports physical buttons only; touchEnabled must be false')
 if any(type(v)!=int or not 0<=v<48 for v in values)or len(values)!=len(set(values)):raise ValueError('NU40 pins must be distinct integers0..47')
 def motor_number(key,lo,hi):
  value=hardware[key]
  if type(value) not in (int,float) or not math.isfinite(value) or not lo<=value<=hi:raise ValueError(f'{key} must be finite {lo}..{hi}')
  scaled=round(value*1000)
  if abs(scaled/1000-value)>1e-9:raise ValueError(f'{key} supports at most3 decimal places')
  return scaled
 motor_start=motor_number('motorStartRpm',.5,3)
 motor_target=motor_number('motorTargetRpm',.5,7.5)
 motor_accel=motor_number('motorAccelerationRpmPerSec',.1,5)
 if motor_start>motor_target:raise ValueError('motorStartRpm must not exceed motorTargetRpm')
 motor_steps=hardware['motorHalfStepsPerRevolution']
 if type(motor_steps)!=int or not 4000<=motor_steps<=4200:raise ValueError('motorHalfStepsPerRevolution must be4000..4200')
 # SPI/Serial1 currently use the board routing below; reject silent remapping.
 for k,v in {'spi_mosi':45,'spi_miso':46,'spi_sck':47,'dfplayer_uart_rx':33,'dfplayer_uart_tx':34}.items():
  if pins[k]!=v:raise ValueError('Unsupported SPI/UART remap: '+k)
 if type(hardware.get('rotation'))!=int or hardware['rotation'] not in (1,3):raise ValueError('Landscape TFT rotation must be1 or3')
 hardware_cpp='\n'.join([
  f"constexpr uint8_t TFT_ROTATION={hardware['rotation']};",
  f"constexpr uint8_t TFT_CS={pins['tft_cs']},TFT_DC={pins['tft_dc']},TFT_RESET={pins['tft_reset']},RFID_CS={pins['rfid_cs']},RFID_RESET={pins['rfid_reset']};",
  f"constexpr uint8_t PLAY_BUTTON={pins['button_play']},VOLUME_UP_BUTTON={pins['button_volume_up']},VOLUME_DOWN_BUTTON={pins['button_volume_down']};",
  'constexpr uint8_t MOTOR_PINS[4]={'+','.join(str(pins[f'motor_in{i}'])for i in range(1,5))+'};',
  f'constexpr uint32_t MOTOR_START_MILLI_RPM={motor_start},MOTOR_TARGET_MILLI_RPM={motor_target},MOTOR_ACCEL_MILLI_RPM_S={motor_accel},MOTOR_HALF_STEPS_REV={motor_steps};'])
 catalog=(ROOT/args.catalog).resolve()
 if not catalog.exists():catalog=ROOT/'config/lp-catalog.example.json'
 data=json.loads(catalog.read_text());tracks=data.get('tracks',[]);seen=set();numbers=set();ids=set();asset_bytes=0
 if args.prepare_sd and any(not track.get('audio') or track.get('audioPending') for track in tracks):raise ValueError('Actual MP3 files are pending; cannot prepare SD audio from a spectrum reference')
 inputs=[Path(__file__),catalog,FONT,MONO,ROOT/'config/hardware.json']+[ROOT/'tools/lp-player'/name for name in ['player.ino.template','rfid_watch.h','motor.h','motor.inc','controller.h','ui.h','audio.inc','spectrum.py','spectrum.h','pcm.inc','pcm_buffer.h']]
 cpp=['#pragma once','#include <stdint.h>','#include <stddef.h>','#include <string.h>','#include <stdlib.h>','#include <stdio.h>']
 rows=[];manifest_tracks=[];spectra={}
 for i,track in enumerate(tracks):
  if track['id'] in ids:raise ValueError('Duplicate song ID '+track['id'])
  ids.add(track['id'])
  uid=re.sub(r'[\s:-]','',track['uid']).upper()
  if not re.fullmatch(r'[0-9A-F]+',uid) or len(uid) not in (8,14,20):raise ValueError('UID must contain 4, 7 or 10 bytes')
  if uid in seen:raise ValueError('Duplicate UID '+uid)
  seen.add(uid);number=track['trackNumber'];duration=track['durationMs']
  if type(number)!=int or not 1<=number<=3000 or number in numbers:raise ValueError('Each track needs a distinct MP3 number 1..3000')
  if type(duration)!=int or not 0<duration<86400000:raise ValueError('Invalid durationMs')
  numbers.add(number)
  cover=(catalog.parent/track['cover']).resolve() if track.get('cover') else None
  if cover:inputs.append(cover)
  image=ImageOps.fit(Image.open(cover).convert('RGB'),(112,112)) if cover else placeholder(i)
  raw=image.tobytes();pixels=[((raw[j]>>3)<<11)|((raw[j+1]>>2)<<5)|(raw[j+2]>>3) for j in range(0,len(raw),3)]
  cpp.extend([arr(f'lpCover{i}',pixels,'uint16_t'),arr(f'lpTitle{i}',label(track['title'],22,48)),arr(f'lpArtist{i}',label(track['artist'],13,18))])
  uid_bytes=list(bytes.fromhex(uid));uid_values=','.join(str(v) for v in uid_bytes+[0]*(10-len(uid_bytes)))
  cpp_id=json.dumps(track['id'],ensure_ascii=True)
  audio=(catalog.parent/track['audio']).resolve() if track.get('audio') else None
  if not audio and not track.get('audioPending'):raise ValueError('Missing audio without audioPending: '+track['id'])
  if audio:inputs.append(audio)
  spectrum_path=(catalog.parent/(track.get('spectrumAudio') or track.get('audio') or '')).resolve()
  if not spectrum_path.is_file():raise ValueError('Missing spectrum audio: '+track['id'])
  inputs.append(spectrum_path)
  if spectrum_path not in spectra:
   spectrum=analyze_spectrum(spectrum_path);spectrum_name=f'lpSpectrum{len(spectra)}'
   packed_spectrum=pack_display_heights(spectrum['data']);spectrum['storage']='6-bit exact rendered heights';spectrum['storedBytes']=len(packed_spectrum)
   spectra[spectrum_path]=(spectrum_name,spectrum);cpp.append(arr(spectrum_name,packed_spectrum));asset_bytes+=len(packed_spectrum)
  spectrum_name,spectrum=spectra[spectrum_path]
  if audio:
   actual_duration=spectrum['sourceDurationMs'] if audio==spectrum_path else round(float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(audio)],text=True))*1000)
   if abs(actual_duration-duration)>1000:raise ValueError('durationMs differs from actual audio by more than 1s: '+track['id'])
  asset_bytes+=len(pixels)*2+len(label(track['title'],22,48))+len(label(track['artist'],13,18))
  if asset_bytes>600*1024:raise ValueError('Album covers/spectra exceed the 600KiB asset budget; reduce catalog size before compiling')
  rows.append(f'{{{{{uid_values}}},{len(uid_bytes)},{number},{duration}u,lpCover{i},lpTitle{i},lpArtist{i},{spectrum_name},{spectrum["frameCount"]}u,{cpp_id}}}')
  manifest_tracks.append({'id':track['id'],'trackNumber':number,'uid':uid,'durationMs':duration,'audioPending':bool(track.get('audioPending') or not audio),'durationIsPlaceholder':bool(track.get('durationIsPlaceholder')),'spectrumAudio':str(spectrum_path.relative_to(catalog.parent)) if spectrum_path.is_relative_to(catalog.parent) else str(spectrum_path),'placeholderCover':cover is None or track.get('coverKind')=='placeholder','spectrum':{k:v for k,v in spectrum.items() if k!='data'}})
  if args.prepare_sd:
   target=ROOT/f'projects/lp-player/sd-card/mp3/{number:04d}.mp3';target.parent.mkdir(parents=True,exist_ok=True)
   subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(audio),'-map','0:a:0','-c:a','libmp3lame','-b:a','192k','-ar','44100','-ac','2','-map_metadata','-1',str(target)],check=True)
 font=ImageFont.truetype(str(MONO),9);glyphs=[]
 for code in range(32,127):
  im=Image.new('L',(6,11));ImageDraw.Draw(im).text((0,-1),chr(code),font=font,fill=255)
  glyphs.append([sum((1<<x) for x in range(6) if im.getpixel((x,y))>100) for y in range(11)])
 cpp.append('const uint8_t lpFont[95][11]={'+','.join('{'+','.join(map(str,row))+'}' for row in glyphs)+'};')
 cpp.append('constexpr uint8_t LP_SPECTRUM_BANDS=20;')
 cpp.append('constexpr uint16_t LP_SPECTRUM_FRAME_MS=100;')
 cpp.append('constexpr uint8_t LP_SPECTRUM_FRAME_BYTES=15;')
 cpp.append('struct LpTrack {uint8_t uid[10],uidLength;uint16_t trackNumber;uint32_t durationMs;const uint16_t* cover;const uint8_t* titleMask;const uint8_t* artistMask;const uint8_t* spectrum;uint32_t spectrumFrames;const char* songId;};')
 cpp.append('const LpTrack lpTracks[] = {'+(','.join(rows) if rows else '{}')+'};')
 cpp.append(f'constexpr uint16_t LP_TRACK_COUNT={len(rows)};')
 cpp.extend((ROOT/'tools/lp-player'/name).read_text() for name in ['rfid_watch.h','controller.h','spectrum.h','ui.h'])
 hashes={str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p):digest(p) for p in inputs}
 package=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()[:8]
 cpp.append(f'constexpr uint32_t LP_PACKAGE_ID=0x{package}u;')
 out=ROOT/'firmware/lp_player';out.mkdir(parents=True,exist_ok=True)
 (out/'lp_assets.h').write_text('\n'.join(cpp)+'\n')
 template=(ROOT/'tools/lp-player/player.ino.template').read_text()
 template=template.replace('@HARDWARE_CONSTANTS@',hardware_cpp).replace('@AUDIO_IMPLEMENTATION@',(ROOT/'tools/lp-player/audio.inc').read_text()).replace('@PACKAGE_ID@','0x'+package)
 template=template.replace('@MOTOR_IMPLEMENTATION@',(ROOT/'tools/lp-player/motor.h').read_text().replace('#pragma once','')+'\n'+(ROOT/'tools/lp-player/motor.inc').read_text())
 template=template.replace('@PCM_IMPLEMENTATION@',(ROOT/'tools/lp-player/pcm.inc').read_text().replace('@PCM_BUFFER@',(ROOT/'tools/lp-player/pcm_buffer.h').read_text()))
 (out/'lp_player.ino').write_text(template)
 manifest={'packageId':'0x'+package,'tracks':manifest_tracks,'sourceHashes':hashes,'outputHashes':{str(p.relative_to(ROOT)):digest(p) for p in [out/'lp_assets.h',out/'lp_player.ino']},'sharedRasterRenderer':True,'uploaded':False}
 private=ROOT/'projects/lp-player';private.mkdir(parents=True,exist_ok=True);(private/'validation.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
 print(json.dumps({'packageId':'0x'+package,'tracks':len(rows),'output':str(out),'sdFilesPrepared':args.prepare_sd}))
if __name__=='__main__':main()
