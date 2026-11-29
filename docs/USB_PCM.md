# Mac USB headphone playback

Run from the project root after generating, testing, compiling and uploading the
LP firmware. Requires macOS Python 3 and ffmpeg. No other project is used at run
time. The default audio is These Tears if registered, otherwise the first song in this project's private catalog.

```sh
python3 tools/lp-player/play_usb_pcm.py
python3 tools/lp-player/play_usb_pcm.py /absolute/path/song.mp3
python3 tools/lp-player/play_usb_pcm.py --speaker
```

Use `--port /dev/cu.usbmodem101` if more than one board is attached.
`--volume 0.05` is the default PCM amplitude (5%, maximum 25%).
`--seconds 10` limits a test. Ctrl+C ends USB transmission and stops output after
the device notices disconnection or a bounded packet timeout.

Format: 31,250 Hz, two signed 16-bit little-endian channels: 125,000 bytes/s.
An 8,192-frame ring plus two 256-frame DMA blocks absorbs USB jitter. Underruns
are counted as missing stereo frames, not inferred from audible listening.
The final `DONE frames=... underrun_frames=...` is emitted only after DMA plays
the final block. A nonzero underrun count makes the sender fail.

Wiring (separate from RFID): BCK=P0.05, LCK=P0.07, DIN=P0.28; common GND.
SCK-to-GND and VIN-to-5V apply to the user's previously working PCM5102A module,
not to a bare 3.3V chip. Leave RFID CS=P0.26 and RST=P0.27 unchanged.

USB playback is an explicit test mode. During it, TFT redraws, RFID scanning and
normal physical button controls are suspended to prioritize streaming. Motor coils are off throughout this test mode. At the end
or on error, I2S and DFPlayer stop and the normal LP UI returns. The stream owns
the serial port: close Arduino/other serial monitors before starting.

`--speaker` also starts the default song's DFPlayer track after PCM prefill.
The SD must already contain its matching `/mp3/NNNN.mp3`; this command neither
writes the card nor streams PCM from it. Alternate arbitrary files cannot use
`--speaker` to avoid pairing unrelated audio. Two independent playback engines
have different startup latency/clocks; sample-accurate synchronization is not
promised. Speaker volume remains the existing DFPlayer volume; `--volume` only
scales the USB PCM path. The PCM5102A output is line level; use an appropriate
headphone amplifier where required.

The earlier 47,619 Hz / 31,250 Hz whole-song results were supplied by the user
from a different implementation. They do not establish zero underruns for this
integrated firmware; its own device report and listening must be checked.
