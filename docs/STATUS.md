# Status — 2026-11-28

Independent NU40DK UID album player. Normal operation uses DFPlayer SD audio,
RC522 and three physical buttons. TFT touch communication, calibration, filesystem
access and touch GPIO configuration have been removed from the generated sketch.

Pins are generated from config/hardware.json. ULN2003 IN1..IN4 use P1.08..P1.11.
The NU40 core SoftwareTimer advances the half-step sequence every8ms independently
of loop/TFT transfers. Play/resume UART dispatch starts the motor; pause, stop,
selection cancellation and audio failure release all four coils. USB PCM test mode
remains available with motor disabled and existing I2S pins unchanged.

Registered UID selects an album without autoplay. A physical play button starts
playback. Playback/manual pause survive RFID gaps. Unknown tags cancel the prior
selection. Ready-but-unstarted selection expires after60s. SD completion0x3D,
error0x40 and SD removal0x3B reset the session and motor; stale different-track or
pre-dispatch completion replies are ignored. Catalog-duration stopping remains a
fallback; placeholder durations are still estimates. Same-track delayed responses
cannot be uniquely associated with a playback generation by the module protocol.

Freshness, catalog, spectrum, pending-audio/generator validation, controller,
actual-sketch host tests and PCM buffer tests passed locally. NU40 compile passed:
Flash632008 bytes, static RAM202096 bytes, remaining RAM35472 bytes. No board
upload or physical SD write was performed during this work. These checks do not
prove physical motor speed, timer scheduling, load, audio synchronization, TFT
power, USB module protection, button alignment or rotation-time RFID performance.

Local CAD outputs are consolidated in projects/lp-player/design/current. The
reference inputs needed to reproduce the eight-part design live in design/reference;
previous outputs and obsolete scripts are backed up once in design/archive.zip.
All11 X1C projects (8 production parts and3 optional test coupons) sliced locally.
Their print meshes exactly match the pre-cleanup V27 outputs; this cleanup did not
change component placement or enlarge the LP.
CAD validation uses temporary folders for per-part G-code and renderer intermediates.
Wiring Word and diagrams remain together in design/wiring-review.
