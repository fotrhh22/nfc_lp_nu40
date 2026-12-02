# Status — 2026-12-02

Independent NU40DK UID album player. Normal operation uses DFPlayer SD audio,
RC522 and three physical buttons. TFT touch communication, calibration, filesystem
access and touch GPIO configuration have been removed from the generated sketch.

Pins are generated from config/hardware.json. ULN2003 IN1..IN4 use P1.08..P1.11.
Dedicated TIMER4 runs at1MHz with absolute half-step deadlines independently
of loop/TFT transfers. Commands ramp1.8→7.3RPM at2RPM/s. Timer lateness of one
whole current step interval faults/stops coils; no catch-up bursts or physical
stall detection. The serial m command reports commanded speed and timing counters. Play/resume UART dispatch starts the motor; pause, stop,
selection cancellation and audio failure release all four coils. USB PCM test mode
remains available with motor disabled and existing I2S pins unchanged.

Registered UID selects an album without autoplay. A physical play button starts
playback. Playback permits one commanded revolution plus300ms without RFID; manual pause remains latched. Unknown tags cancel the prior
selection. Ready-but-unstarted selection expires after60s. SD completion0x3D,
error0x40 and SD removal0x3B reset the session and motor; stale different-track or
pre-dispatch completion replies are ignored. Catalog-duration stopping remains a
fallback; placeholder durations are still estimates. Same-track delayed responses
cannot be uniquely associated with a playback generation by the module protocol.

Freshness, catalog, spectrum, pending-audio/generator validation, controller,
actual-sketch host tests and PCM buffer tests passed locally. NU40 compile passed:
Flash634392 bytes, static RAM202172 bytes, remaining RAM35396 bytes. Package
0xb4c8736c uploaded to the confirmed NU40; no physical SD was written. User
confirmed screen, sustained rotation and LP removal stopping audio/motor. These checks do not
prove physical motor speed, timer scheduling, load, audio synchronization, TFT
power, USB module protection, button alignment or rotation-time RFID performance.

Local CAD outputs remain in projects/lp-player/design/current; baseline inputs
are in design/reference; historical CAD archive was removed at user request. Current
production count is six (lp_03..lp_08); lp_01 and lp_02 were removed. Case halves
join by three vertical dovetails, lid halves by two. Five loose locating pegs
connect the lift-off lid to the case. Nominal mating clearance is 0.3mm; optional
actual-joint fit coupons provide 0.2/0.3/0.4mm alternatives. No case/lid joining
screws remain. A lid or one case half is not a carrying handle.

Component outlines retain user-confirmed dimensions, including battery50x40x10,
TFT86x50, speaker82x82x46, motor diameter27 and ULN2003 40x32mm. Battery,
modules and breadboards use insulating adhesive. RFID includes both original3mm
locating pins and two M2.5 sockets. ULN2003 and speaker preserve the reference
M3 cavity including its blind conical tip (measured4.757mm deep); motor ear
sockets retain original geometry. TFT posts now also use the reference M3 cavity.
Speaker mounting uses the supplied diameter87 bolt circle, square pitch61.518mm,
and radial4.5x6.5mm slots. Other component locations and LP diameter are unchanged.

The6mm button panel has three12.5mm square apertures. Three20.32mm perfboard
pieces (1.6mm thick,2.54mm pitch) attach directly to the rear face of the panel
with adhesive. No clips or support pads remain. Glue boards first, then install
and solder the switches. Actual adhesive strength remains untested.

Static solid connectivity/interference and sampled case-half vertical insertion
are checked locally. CAD slicing uses temporary G-code/intermediate directories.
Wiring Word and diagrams remain together in design/wiring-review. See current
validation.json for the latest X1C slice results; no physical print was performed.

An illustrated seven-page assembly manual is saved in design/current/조립설명서.docx.
It renders the current assembled.3mf snapshot, explains the TFT frame and remaining
screw/hub decisions, and separates geometric checks from physical verification.

Fasteners are now assigned within the user kit: M3x5 qty14 (TFT4, motor2,
ULN2003 4, speaker4) and M2.5x6 qty2 (RFID). Flat-bearing pan/socket head
envelopes: M3 <=6mm diameter/3.2mm high; M2.5 <=5mm/3.2mm. TFT counterbores
are6.6mm wide/2.4mm deep, admitting0.8mm rear head protrusion. No washers assumed.
Platter has a keyed8.45mm bore over the8.2mm hub, with0.125mm clearance.

Print-guide feedback audit: hub bore8.45/hub8.2 gives0.125mm radial clearance;
button mounting is adhesive-only with no clips. lp_03 now uses3mm outer brim.
Actual spool selection, external spool and bed leveling remain print-job actions.

Optional disc_150mm_test trial added separately from the seven enclosure parts.
150mm diameter,2mm thick,3.6mm centre hole,65.6x0.4mm underside platter seat,
and20.4x0.3mm tag pocket at42.5mm radius. Print top-face down. Existing65mm
platter retained; positive drive dogs added; physical fit, NFC and flatness remain untested.

LP spindle update: original reference platter has a3.2mm blind rod seat. Our
lp_08 instead prints a3.2x5mm locating spindle integrally with the65x4.2mm
platter, projecting3.4mm over the2mm LP. lp_03 reuses the reference motor
socket double-flat profile (X widened to5.2mm), with keyed8.2/6.6mm exterior
and matching8.45/6.85mm platter pocket. LP hole is3.6mm; tag radius stays42.5.
Motor shaft reference mesh now shows diameter5/flat width3. No metal rod added.

LP torque transfer now uses two integral Ø4×0.8mm dogs at radius20mm and
Ø4.6×1mm LP pockets (0.3mm radial / 0.2mm roof clearance). Lift off to remove.

Speaker-side wall has a full rounded 214×51mm recessed diamond grille;
1.6mm lattice thickness, 1.2mm recess and 5.2mm pitch. Bottom grille retained.

TFT now mounts directly via four Ø3.2mm PCB holes on76.08×44mm pitch,
M3×5mm screws4, engagement3.4mm. Rear frame lp_01 removed. Production6 pieces
(lp_03..lp_08), plus optional LP and fit coupons.

TFT 안착벽: 외측 평면 유지, TFT 구역 벽8mm / 버튼 구역6mm / 안쪽 경사 연결. PCB 받침 y4.5mm, 화면부 두께4mm 기준 표면0.5mm 함몰. 기판 및 LCD용 뒤쪽 안착 홈, 돌출 나사 기둥 없음. 홀 간격76.08×44mm(사용자 도면 상단3/하단6.92mm). 실제 화면부 두께는 참고 도면 기준.

전면 상단 턱 제거: 버튼 구역6mm, TFT 구역8mm 및 중간 경사를 케이스 상단 z75까지 연장. 버튼 구멍과 TFT 안착 위치는 유지.

A1665 powerbank102×71×8.6mm added at left, main assembly raised12.6mm
on separate lp_09 stand; clearance2mm over powerbank. USB-C moduleB removed;
motor lithium battery and MT3608 retained. Production7 pieces(lp_03..lp_09).
Cable plug fit and physical power behavior remain untested.

Lithium battery cradle, floor pad and foam placeholder removed.
Battery body remains at z3.4 as an orange placement reference on a flat floor.
Production count stays7; latest11 projects passed local slicing.

Cleanup: old CAD archive, These Tears media and older recovery packages removed.
Latest recorded uploaded recovery65fcab2a retained. Current print7 extraction retained.

TFT orientation is rotation3 (180 degrees from rotation1) for the printed enclosure.

## Verified firmware — 2026-12-02

Package0xb4c8736c was uploaded to the confirmed NU40. User confirmed screen,
sustained rotation and LP removal stopping audio and motor. Local recovery DFU
and report are projects/recovery/lp-player-b4c8736c; earlier recovery retained.
No physical SD was written and no physical RPM measurement was performed.

Removal detection is separate from LpState. It counts one commanded revolution
since the last successful UID read, then allows300ms for scan scheduling. It arms
when the motor actually starts; acceleration and queued UART start delay cannot
consume a fixed steady-speed timeout. Manual pause keeps its selection.

Shared SPI is explicitly initialized/reset/remapped with RC522 held in reset while
TFT initializes at16MHz. Reader reset is driven low/high with50ms settling, and
failed initialization retries each second. Serial d reads TFT ID/power at1MHz;
SDO/MISO is required. Actual TFT returned0x93/0x41, RC522 returned0x82, and
repeated successful UID reads were observed before user functional confirmation.

Regression evidence:
- The discarded8220ms watchdog stopped at3581/4096 commanded steps during the
  ramp; the first full revolution takes9.254s. Tests now couple RFID to motor
  motion and cover grace, repeated reads, pause/restart and counter wrap.
- Blocking RFID work advances millis. Loop refreshes now after pollRfid so a
  new scan timestamp is never compared against the older pre-SPI clock. Host
  stubs model wake/select delays; removing the refresh fails the selection test.
- A single failed reader init previously latched ready=false permanently. Tests
  now cover repeated init failures followed by automatic recovery.

The original blank-screen trigger was not isolated to one low-level cause;
working reset/SPI initialization is now verified on this board. Reference
record_player.py uses SimpleMFRC522.read_id_no_block and a separate Hall sensor
for stop/start; it has no RFID-removal timeout or shared TFT/RC522 bus:
https://github.com/fatihak/RFID-Record-Player/blob/main/record_player.py

Remaining hardware checks: every sticker, repeated pause/resume and cold starts,
measured RPM, loaded mechanical fit and extended temperature/timing stability.
