# Next steps

1. Confirm actual TFT VCC/backlight requirements, USB-C module input/output and
   protection terminals, and breadboard/jumper current capacity before power-up.
2. With power off, wire physical buttons, series1kΩ UART resistor, shared SPI,
   common signal GND and ULN2003 inputs following docs/WIRING.md. Set/measure
   MT3608 output5V separately. Do not parallel the two modules'5V outputs.
3. Check the private catalog's pending audio and placeholder durations. Supply real
   media before lp:sd. No script automatically writes/formats a physical SD.
4. Run lp:generate, lp:test and lp:compile after source/config/media changes.
   When explicitly asked to upload, verify target NU40 and recovery first.
5. On actual hardware, verify boot without touch, all physical buttons, playback,
   pause/resume, track completion/error/SD removal and motor coils-off. Verify
   rotation direction, speed, timer scheduling under TFT transfers and mechanical
   load. The8ms setting is nominal~1.8rpm at4096 half steps/rev, not33⅓rpm.
6. Test every sticker during rotation, UID replacement/unknown UID behavior,
   ready timeout, manual pause across missed reads and actual DFPlayer completion
   numbering. Cached UID cannot detect LP removal during a pause.
7. Before final printing, measure the estimated PCB/speaker hole pitches and check
   support removal/assembly access. LP enlargement and RFID relocation remain
   discussion options; current eight-part CAD geometry was not enlarged.

Use the existing sources and canonical output folders. Run npm run lp:enclosure
for current CAD exports, adding -- --validate for local X1C slicing. Prior work is
recoverable from design/archive.zip; do not create another version folder per edit.
