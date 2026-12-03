# LP album player firmware

Delivery: lp_player.ino and lp_assets.h, kept together. Generated from this
project's tools/lp-player/ sources and private projects/lp-player/catalog.json.
There is no lyric animation or runtime dependency on another project.

## Compile after cloning

Keep both committed files in this directory. They can be compiled without the
private catalog, source audio/covers, Python or regenerated assets.
Install Arduino IDE or Arduino CLI, the NUCODE NU40DK nRF52840 board package
(`nucode:nrf52:nu40dk`, tested core1.0.2), and these Arduino libraries:
Adafruit GFX Library, Adafruit ILI9341, Adafruit BusIO and MFRC522 (tested1.4.12).
Use the board vendor's NU40 package; choosing an unrelated nRF52840 board can
change pin routing. The NU40 core includes SoftwareTimer. No separate DFPlayer
library is required because the sketch implements its UART commands directly.

In Arduino IDE open lp_player.ino, select NU40DK nRF52840, then Verify.
With Arduino CLI installed and the board/libraries installed:

```sh
arduino-cli compile --fqbn nucode:nrf52:nu40dk firmware/lp_player
```

With Node.js installed, `npm run lp:compile` also works. Without the private
validation.json it verifies the two files' package identifiers and compiles the
committed pair. This does not certify freshness against unavailable private
sources. If validation.json exists, the full source/output freshness check is
mandatory and failures are not bypassed. After editing the generator or catalog,
use the original-media environment to regenerate the pair before compilation.
Compiling neither uploads firmware nor writes the physical SD.


## Source development

Edit the catalog/source, then run lp:generate, lp:test, lp:preview and lp:compile
from the project root. Do not directly edit the generated pair. Stale-output
checks include catalog, audio, cover, source, font and spectrum inputs.

The album screen, NFC presence gate, manual pause reset, P1.05 play/pause,
P1.06/07 volume and DFPlayer Serial1 audio are included. TFT touch is disabled.
ULN2003 motor IN1..IN4 use P1.08..P1.11; pause/stop/error release the coils.
Cover/title are embedded in Flash. Actual MP3s must be copied manually to the
DFPlayer microSD as /mp3/0001.mp3, etc. The spectrum uses precomputed source FFT
frames; its progress clock is estimated from command timing.

See ../../README.md and ../../docs/WIRING.md for setup, commands and wiring.
Building does not upload. Before any requested upload verify the connected
board and preserve its recovery path. Existing-board recovery is under
projects/recovery/ relative to the project root.

Motor defaults: ramp1.8 to7.3 commanded RPM at2RPM/s, dedicated TIMER4. Serial m
reports command/timing counters only, not measured speed or stalls. See the main
README and docs/WIRING.md for setup and hardware connections; no automatic upload.
