# Next steps

1. Confirm actual TFT VCC/backlight requirements, A1665 USB-C cable fit/output behavior and
   motor battery protection terminals, and breadboard/jumper current capacity before power-up.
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
   load. Defaults ramp1.8→7.3RPM at2RPM/s (4096 half steps/rev). These are
   commanded values, not measured RPM. Use serial m for timing diagnostics.
6. Test every sticker during rotation, UID replacement/unknown UID behavior,
   ready timeout, manual pause across missed reads and actual DFPlayer completion
   numbering. Cached UID cannot detect LP removal during a pause.
7. Before final printing, check chosen screws and
   support removal/assembly access. RFID/ULN2003/motor sockets use the original
   reference geometry; component outer sizes are user-confirmed. The Ø150×2mm LP trial and integral Ø3.2mm centering pin are implemented.
   Print one LP first; verify flatness, drive-dog fit and rotating RFID reads
   before printing the remaining eight. The case remains unchanged.

Use the existing sources and canonical output folders. Run npm run lp:enclosure
for current CAD exports, adding -- --validate for local X1C slicing. Historical CAD backups were removed at user request; do not create another version folder per edit.

Before full enclosure printing, try dovetail fit coupons and button PCB adhesive fixation.
The lid is lift-off, not a locking carrying handle.

LP torque transfer now uses two integral Ø4×0.8mm dogs at radius20mm and
Ø4.6×1mm LP pockets (0.3mm radial / 0.2mm roof clearance). Lift off to remove.

TFT now mounts directly via four Ø3.2mm PCB holes on76.08×44mm pitch,
M3×5mm screws4, engagement3.4mm. Rear frame lp_01 removed. Production6 pieces
(lp_03..lp_08), plus optional LP and fit coupons.

TFT 안착벽: 외측 평면 유지, TFT 구역 벽8mm / 버튼 구역6mm / 안쪽 경사 연결. PCB 받침 y4.5mm, 화면부 두께4mm 기준 표면0.5mm 함몰. 기판 및 LCD용 뒤쪽 안착 홈, 돌출 나사 기둥 없음. 홀 간격76.08×44mm(사용자 도면 상단3/하단6.92mm). 실제 화면부 두께는 참고 도면 기준.

Motor hardware handoff: current target7.3RPM, start1.8RPM, acceleration2RPM/s
(about2.75s ramp). First test the bare motor now; after printed parts arrive,
test hub/platter and then one Ø150mm LP. Repeat start/pause/resume and check
coils-off at stop. Measure actual RPM over multiple revolutions;7.3RPM commands
about8.22s/rev. Inspect rubbing and measure motor-supply5V under load. Run10min
and inspect vibration/temperature. Record m diagnostics before/after. If unstable,
reduce motorTargetRpm to5, regenerate/test/compile, and repeat. Software has no
rotor sensor and cannot detect physical stalls automatically.
Uploads require explicit target and recovery confirmation. Latest confirmed upload is0xb4c8736c.

A motor timingFault stops motor coils only; audio state is unchanged. Read m,
then pause/resume explicitly to retry from the starting command speed. Repeated
faults require timing/interrupt investigation, not an automatic speed increase.

2026-12-02 verification complete:0xb4c8736c uploaded; user confirmed screen,
sustained rotation and LP removal stop. Still test every album sticker, repeated
pause/resume and several cold starts; measured RPM/load/temperature remain
unverified. Current reader watchdog counts commanded steps, not shaft feedback.
