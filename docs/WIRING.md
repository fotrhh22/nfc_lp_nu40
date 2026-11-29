# Wiring — physical buttons and ULN2003 motor

Pin allocation is maintained in `config/hardware.json`; generation validates
collisions and inserts those constants into the sketch. P0/P1 names below are
NU40 header labels, not breadboard hole numbers. All signal levels are3.3V.

| Module | Pin | NU40 |
|---|---|---|
| TFT | CS | P1.12 |
| TFT | DC | P0.03 |
| TFT | RST | P0.04 |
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

Battery protected output +/− branches on dedicated BAT+/BAT− strips on breadboard2
into BOTH MT3608 IN+/IN− and the USB-C power module's battery input. Adjust and
measure MT3608 output to5V before connecting ULN2003 power +/GND. The USB module's
5V output feeds NU40 USB-C. These two5V output positives must never be paralleled.
Route MT3608-to-driver power/return directly rather than through the NU40 signal
GND jumper. Connect NU40 and driver signal-reference GND at the protected output
side appropriate to the actual modules; do not bypass a battery protection switch.

TFT VCC/backlight voltage, the USB module's actual input/output/protection terminals,
and breadboard/jumper current capacity still require hardware verification.
No battery charging/protection circuit or physical power performance is certified.

Motor firmware uses the NU40 core SoftwareTimer at8ms per half step, independent
of loop/TFT transfers. Assuming4096 half steps/revolution gives about1.8rpm, NOT
33⅓rpm; actual gear ratio, direction, load and timer scheduling need hardware tests.
Motor starts when a play/resume UART command is dispatched, stops immediately on
pause/stop/session cancellation, and releases all four coils when stopped.
This is command-time coordination, not measured audio synchronization.

SD completion reply0x3D, errors0x40 and SD removal0x3B are handled after checksum
validation. Completion must match the dispatched/selected track and no transport
command may be pending. Confirm the module's completion track-number semantics
with the actual SD ordering. Delayed replies for an earlier playback of the SAME
track cannot be uniquely identified by this protocol. Duration-based stopping is
retained as a fallback and uses catalog durations, including any placeholder values.
Manufacturer protocol: https://www.dfrobot.com.cn/images/upload/File/201811051127329r3tdn.pdf

Optional USB PCM test mode remains separate. P0.05/P0.07/P0.28 are I2S pins, not
motor pins. It disables motor rotation and normal controls while streaming.
