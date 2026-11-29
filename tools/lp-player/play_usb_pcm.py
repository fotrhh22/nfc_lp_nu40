#!/usr/bin/env python3
"""Stream a local MP3 to NFC LP firmware / PCM5102A over Mac USB. No SD writes."""
import argparse
import array
import fcntl
import glob
import os
from pathlib import Path
import select
import struct
import subprocess
import tempfile
import termios
import time
import tty

import json
ROOT = Path(__file__).resolve().parents[2]
RATE = 31250

def default_track():
    catalog = ROOT / 'projects/lp-player/catalog.json'
    data = json.loads(catalog.read_text())
    tracks = data.get('tracks', [])
    track = next((t for t in tracks if t['id'] == 'these-tears'), tracks[0] if tracks else None)
    if track is None:
        raise ValueError('Register a song in projects/lp-player/catalog.json first')
    if not track.get('audio') or track.get('audioPending'):
        raise ValueError('Actual MP3 is pending for this catalog song. Supply a local audio file explicitly, without --speaker.')
    return catalog.parent / track['audio'], track['trackNumber']

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', nargs='?', help='Local audio; defaults to These Tears if registered, otherwise the first catalog track')
    parser.add_argument('--speaker', action='store_true', help='Also play the default catalog song on DFPlayer; requires its existing SD file')
    parser.add_argument('--port')
    parser.add_argument('--volume', type=float, default=0.05, help='Amplitude 0..0.25; default 0.05')
    parser.add_argument('--seconds', type=float, help='Play only this many seconds')
    args = parser.parse_args()
    if not 0 <= args.volume <= 0.25:
        parser.error('--volume must be 0..0.25')
    if args.seconds is not None and args.seconds <= 0:
        parser.error('--seconds must be positive')
    ports = sorted(glob.glob('/dev/cu.usbmodem*'))
    if not args.port and len(ports) != 1:
        parser.error('Specify --port; detected: ' + ', '.join(ports))
    port = args.port or ports[0]
    try:
        default_file, track_number = default_track() if (args.file is None or args.speaker) else (None, 0)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    audio_file = Path(args.file).expanduser().resolve() if args.file else default_file
    if args.speaker and audio_file.resolve() != default_file.resolve():
        parser.error('--speaker is only supported with the default catalog audio')
    if not audio_file.is_file():
        parser.error('Audio file does not exist: ' + str(audio_file))
    with tempfile.TemporaryDirectory(prefix='lp-usb-pcm-') as temp:
        pcm = Path(temp) / 'song.pcm'
        cmd = ['ffmpeg','-v','error','-nostdin','-i',str(audio_file),'-map','0:a:0','-vn']
        if args.seconds: cmd += ['-t',str(args.seconds)]
        cmd += ['-af',f'volume={args.volume},afade=t=in:d=0.02','-ar','31250','-ac','2',
                '-c:a','pcm_s16le','-f','s16le',str(pcm)]
        subprocess.run(cmd, check=True)
        frames = pcm.stat().st_size // 4
        if not 0 < frames <= 0xffffffff: parser.error('Invalid audio length')
        print(f'{port}: {frames/31250:.2f}s, stereo16, volume={args.volume:.0%}', flush=True)
        fd = os.open(port,os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        def write_all(data):
            view = memoryview(data)
            deadline = time.monotonic()+5
            while view:
                if time.monotonic()>deadline: raise TimeoutError('USB write timed out')
                if select.select([], [fd], [], 0.2)[1]:
                    try: view = view[os.write(fd,view):]
                    except BlockingIOError: pass
        def read_until(end, timeout=5):
            result = bytearray(); deadline=time.monotonic()+timeout
            while time.monotonic()<deadline:
                if select.select([fd],[],[],0.2)[0]:
                    chunk=os.read(fd,1)
                    if not chunk: raise ConnectionError('NU40 disconnected')
                    result.extend(chunk)
                    if result.endswith(end): return bytes(result)
            raise TimeoutError(f'NU40 response timeout: {result!r}')
        try:
            tty.setraw(fd)
            attrs=termios.tcgetattr(fd)
            attrs[4]=attrs[5]=termios.B115200
            attrs[2] |= termios.CLOCAL | termios.CREAD | termios.HUPCL
            termios.tcsetattr(fd,termios.TCSANOW,attrs)
            fcntl.ioctl(fd,termios.TIOCMBIS,array.array('i',[termios.TIOCM_DTR]))
            time.sleep(0.3); termios.tcflush(fd,termios.TCIFLUSH)
            write_all(b'LPPCM1'+struct.pack('<IH',frames,track_number if args.speaker else 0))
            ready_deadline = time.monotonic() + 15
            while True:
                ready = read_until(b'\n', timeout=max(0.1, ready_deadline-time.monotonic()))
                if ready.strip() == b'READY 31250 stereo16':
                    break
                if ready.strip().startswith(b'ERROR'):
                    raise RuntimeError(ready.decode(errors='replace'))
                if time.monotonic() >= ready_deadline:
                    raise TimeoutError('NU40 did not enter USB PCM mode')
            print(ready.decode().strip(),flush=True)
            sent=0; next_report=0
            with pcm.open('rb') as audio:
                while chunk := audio.read(4096):
                    write_all(struct.pack('<H',len(chunk)//4)+chunk)
                    ack=read_until(b'K')
                    if ack != b'K': raise RuntimeError(f'Unexpected response: {ack!r}')
                    sent+=len(chunk)//4
                    if sent>=next_report:
                        print(f'Playing {sent/31250:.1f}/{frames/31250:.1f}s',flush=True)
                        next_report=sent+31250*10
            result=read_until(b'\n',5).decode().strip()
            print(result,flush=True)
            if not result.startswith(f'DONE frames={frames} underrun_frames=0'):
                raise RuntimeError('Playback incomplete or USB underrun; see device result above')
        except (TimeoutError, ConnectionError, RuntimeError, OSError) as error:
            raise SystemExit(str(error)) from error
        except KeyboardInterrupt:
            print('\nStopped. USB disconnect silences output after buffered data.',flush=True)
        finally:
            try:
                fcntl.ioctl(fd,termios.TIOCMBIC,array.array('i',[termios.TIOCM_DTR]))
            except OSError:
                pass
            os.close(fd)
if __name__=='__main__': main()
