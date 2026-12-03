# Wiring — NU40 NFC LP player

Pin allocation is maintained in `config/hardware.json`; generation validates
collisions and inserts those constants into the sketch. P0/P1 names below are
NU40 header labels, not breadboard hole numbers. All signal levels are3.3V.

![Signal wiring](images/wiring-signals.png)

![Power paths](images/wiring-power.png)

The detailed wiring DOCX specifies TFT VCC -> NU40 VBUS and TFT LED/BL ->
NU403.3V. These are separate pins and separate rails. The diagrams represent
logical connections, not physical header order or breadboard hole coordinates.

| Module | Pin | NU40 |
|---|---|---|
| TFT | CS | P1.12 |
| TFT | DC | P0.03 |
| TFT | RST | P0.04 |
| TFT | VCC | VBUS5V |
| TFT | LED / BL | 3.3V |
| Shared SPI | MOSI | P1.13 |
| Shared SPI | MISO | P1.14 |
| Shared SPI | SCK | P1.15 |
| RC522 | SDA/SS | P0.26 |
| RC522 | RST | P0.27 |
| RC522 | VCC | 3.3V, never VBUS |
| Play button | normally-open contact to GND | P1.05 |
| Volume + | normally-open contact to GND | P1.06 |
| Volume - | normally-open contact to GND | P1.07 |
| DFPlayer | RX via series1kΩ | P1.02 TX |
| DFPlayer | TX | P1.01 RX |
| DFPlayer | VCC | VBUS5V in the existing USB-powered setup |
| ULN2003 | IN1 | P1.08 |
| ULN2003 | IN2 | P1.09 |
| ULN2003 | IN3 | P1.10 |
| ULN2003 | IN4 | P1.11 |
| Speaker | two terminals | DFPlayer SPK1 / SPK2; neither to GND |
| 28BYJ-48 | existing5-wire plug | ULN2003 motor socket |

TFT T_CS/T_CLK/T_DIN/T_DO/T_IRQ are not connected. Firmware does not initialize,
poll, calibrate or store touchscreen data. Physical switches use INPUT_PULLUP:
no positive supply or external pull-up resistor. On the small button perfboard,
solder three separate signals and a shared GND bus; a perfboard does not join pads
automatically. Use a continuity meter to identify the normally-open switch contacts.

Breadboard1 holds NU40, DFPlayer and the series1k resistor on distinct connected
strips. One spare socket per SPI pin feeds TFT; the second feeds breadboard2.
A common GND rail supplies TFT, DFPlayer and the button board. Bridge any split rail.
Breadboard2 provides distinct SPI/SS/RST/motor signal junctions plus3.3V and GND.
Do not join different signal strips together.

Anker A1665 USB-C output powers NU40 USB-C through a C-to-C cable. The previous
USB-C module B and its lithium-battery input branch are removed. A1665 lies on
the left floor under the independently supported breadboard1; lp_09 raises
breadboard1, NU40 and DFPlayer by12.6mm and keeps2mm above the powerbank.

The existing50x40x10mm lithium battery is retained for the motor only. Its
protected output feeds MT3608 IN+/IN-. Adjust and measure MT3608 OUT to5V before
connecting ULN2003 power+/GND. Do not parallel MT3608 and USB5V positive outputs.
Route motor power/return directly between MT3608 and ULN2003; share NU40 and
ULN2003 signal-reference GND without bypassing battery protection.

TFT VCC/LED connections above follow the existing detailed wiring manual; check
module ratings if using a different TFT. A1665 low-current output behavior and
actual C-to-C plug/bend clearance, battery protection, and jumper current capacity require
physical verification. No new charging/protection circuitry is specified.

Latest placement and wiring: projects/lp-player/design/current/배치도.png and
projects/lp-player/design/wiring-review/layout-wiring.png. Final component list
and placement DOCX are in design/current. Signal pin allocation above is unchanged.

Motor uses dedicated nRF TIMER4 at1MHz, priority6, with no SPI/UART/RTOS calls
in its ISR. Half-step commands ramp from1.8RPM to7.3RPM at2RPM/s. Pause/stop/error
release coils immediately. A missed full step deadline stops the motor (no catch-up
burst); this is a timing fault, not rotor-stall detection. No encoder is present.
Do not add another TIMER4 user. Actual speed/load/voltage remain unverified.

SD completion reply0x3D, errors0x40 and SD removal0x3B are handled after checksum
validation. Completion must match the dispatched/selected track and no transport
command may be pending. Confirm the module's completion track-number semantics
with the actual SD ordering. Delayed replies for an earlier playback of the SAME
track cannot be uniquely identified by this protocol. Duration-based stopping is
retained as a fallback and uses catalog durations, including any placeholder values.
Manufacturer protocol: https://www.dfrobot.com.cn/images/upload/File/201811051127329r3tdn.pdf

Optional USB PCM test mode remains separate. P0.05/P0.07/P0.28 are I2S pins, not
motor pins. It disables motor rotation and normal controls while streaming.

README diagram generation: `.venv/bin/python tools/render-lp-docs.py`. Signal pins
are read directly from `config/hardware.json`; power labels follow the detailed
wiring manual. No firmware generation or hardware I/O is performed.
