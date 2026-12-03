"""Render README diagrams from the canonical pin map; no hardware access."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/images'
OUT.mkdir(parents=True, exist_ok=True)
PINS = json.loads((ROOT / 'config/hardware.json').read_text())['pins']
FONT = next(p for p in [Path('/System/Library/Fonts/AppleSDGothicNeo.ttc'),
                       Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')] if p.exists())
INK, GREEN, BLUE, PURPLE, ORANGE, RED = '#213b35', '#25816a', '#247fa8', '#8360a5', '#bb7a29', '#c35543'


def pin(key):
    value = PINS[key]
    return f'P{value // 32}.{value % 32:02d}'


class Diagram:
    def __init__(self, height, title, subtitle):
        self.im = Image.new('RGB', (1800, height), '#f7f8f5')
        self.d = ImageDraw.Draw(self.im)
        self.text(55, 30, title, 39)
        self.text(55, 88, subtitle, 22, '#63756e')

    def text(self, x, y, text, size=24, color=INK):
        self.d.multiline_text((x, y), text, font=ImageFont.truetype(str(FONT), size), fill=color, spacing=9)

    def box(self, bounds, title, subtitle='', fill='#ffffff', title_color=INK):
        self.d.rounded_rectangle(bounds, 18, fill=fill, outline='#bfccc4', width=2)
        self.text(bounds[0]+22, bounds[1]+18, title, 29, title_color)
        if subtitle:
            self.text(bounds[0]+22, bounds[1]+64, subtitle, 21, '#63756e')

    def line(self, points, color=GREEN, width=4, arrow=False):
        self.d.line(points, fill=color, width=width, joint='curve')
        if arrow:
            x, y = points[-1]
            px, py = points[-2]
            dx, dy = x-px, y-py
            length = (dx*dx+dy*dy)**.5
            ux, uy = dx/length, dy/length
            self.d.polygon([(x, y), (x-13*ux+6*uy, y-13*uy-6*ux),
                            (x-13*ux-6*uy, y-13*uy+6*ux)], fill=color)

    def node(self, x, y, color=GREEN):
        self.d.ellipse((x-5, y-5, x+5, y+5), fill=color)

    def save(self, name):
        self.im.save(OUT/name)


def system():
    a = Diagram(790, 'NFC LP TABLE / SYSTEM OVERVIEW', 'Choose a Christmas record. Press play. Swap records to select another album.')
    a.box((55, 260, 320, 450), 'LP + NFC TAG', 'UID identifies\nthe selected album', '#edf3e7')
    a.box((395, 260, 660, 450), 'RC522', 'SPI / 3.3V\nReads the tag UID', '#e7f1f5')
    a.box((735, 235, 1065, 480), 'NU40DK', 'UID album mapping\nPlayback state\nMotor + display control', '#e1eee7')
    a.line([(320, 355), (395, 355)], BLUE, arrow=True)
    a.line([(660, 355), (735, 355)], BLUE, arrow=True)
    a.box((735, 565, 1065, 710), '3 BUTTONS', 'Play / pause, volume + / -', '#fcf0df')
    a.line([(900, 565), (900, 480)], ORANGE, arrow=True)
    outputs = [(150, 'ILI9341 TFT', 'Album art + track info\nPrecomputed spectrum', BLUE),
               (355, 'DFPlayer + SPEAKER', 'microSD MP3 playback\nUART control', PURPLE),
               (560, 'ULN2003 + MOTOR', '28BYJ-48 half-step drive\nRamped rotation', GREEN)]
    for y, title, desc, color in outputs:
        a.box((1245, y, 1745, y+155), title, desc)
        a.line([(1065, 355), (1150, 355), (1150, y+77), (1245, y+77)], color, arrow=True)
    a.text(55, 630, 'LP removed during playback?', 25)
    a.text(55, 678, 'No UID for one commanded turn + 300 ms:\nstop music and motor, clear selection.', 22)
    a.save('system-overview.png')


def signals():
    a = Diagram(1560, 'WIRING / SIGNAL CONNECTIONS', 'Logical pin map, not header order. Power and common GND are shown in the separate power diagram.')
    a.box((700, 155, 1110, 1400), 'NU40DK / nRF52840', '3.3V GPIO logic', '#e1eee7')
    a.d.rounded_rectangle((850, 780, 995, 915), 10, fill='#284b40')
    a.text(878, 814, 'NU40', 28, '#ffffff')
    a.text(865, 855, 'CONTROL', 19, '#d2e7d8')
    a.box((55, 155, 420, 610), 'ILI9341 TFT', '2.8 inch / SPI / touch unused', '#e7f1f5')
    tft = [('CS', 'tft_cs', BLUE), ('DC', 'tft_dc', '#498d90'), ('RST', 'tft_reset', '#7f739f'),
           ('SDI / MOSI', 'spi_mosi', BLUE), ('SDO / MISO', 'spi_miso', '#9566a5'), ('SCK', 'spi_sck', '#36916e')]
    for i, (label, key, color) in enumerate(tft):
        y = 295+i*48
        a.text(80, y-16, label, 23)
        a.line([(420, y), (700, y)], color)
        a.node(420, y, color); a.node(700, y, color)
        a.text(725, y-16, pin(key), 23, color)
    a.box((55, 755, 420, 1180), 'RC522 RFID', 'SDA pin = SPI chip select', '#e7f1f5')
    rfid = [('SDA / SS', 'rfid_cs', BLUE), ('RST', 'rfid_reset', '#7f739f'),
            ('MOSI', 'spi_mosi', BLUE), ('MISO', 'spi_miso', '#9566a5'), ('SCK', 'spi_sck', '#36916e')]
    for i, (label, key, color) in enumerate(rfid):
        y = 895+i*48
        a.text(80, y-16, label, 23)
        a.line([(420, y), (700, y)], color)
        a.node(420, y, color); a.node(700, y, color)
        a.text(725, y-16, pin(key), 23, color)
    a.box((1330, 155, 1745, 425), '3 TACT SWITCHES', 'Each switch connects GPIO to GND', '#fcf0df')
    for i, (label, key) in enumerate([('PLAY / PAUSE', 'button_play'), ('VOLUME +', 'button_volume_up'), ('VOLUME -', 'button_volume_down')]):
        y = 290+i*48
        a.text(975, y-16, pin(key), 23, ORANGE)
        a.line([(1110, y), (1330, y)], ORANGE)
        a.text(1350, y-16, label, 22)
    a.box((1330, 510, 1745, 750), 'DFPlayer MINI', 'microSD audio / UART 9600', '#efeaf4')
    for y, label, key in [(645, 'RX  (via 1k ohm)', 'dfplayer_uart_tx'), (697, 'TX', 'dfplayer_uart_rx')]:
        a.text(945, y-17, pin(key), 23, PURPLE)
        a.line([(1110, y), (1330, y)], PURPLE)
        a.text(1350, y-17, label, 23)
    a.text(1135, 605, 'TX -> RX', 18, PURPLE)
    a.text(1135, 711, 'RX <- TX', 18, PURPLE)
    a.box((1330, 805, 1745, 935), 'SPEAKER', 'SPK1 + SPK2; neither goes to GND', '#efeaf4')
    for x in [1450, 1620]:
        a.line([(x, 750), (x, 805)], PURPLE)
    a.box((1330, 1020, 1745, 1375), 'ULN2003 + 28BYJ-48', 'Existing 5-wire motor plug', '#edf3e7')
    for i in range(1, 5):
        y = 1150+(i-1)*53
        a.text(975, y-16, pin(f'motor_in{i}'), 23, GREEN)
        a.line([(1110, y), (1330, y)], GREEN)
        a.text(1350, y-16, f'IN{i}', 23, GREEN)
    a.text(55, 1260, 'SHARED SPI', 28, BLUE)
    a.text(55, 1310, 'TFT and RC522 share MOSI / MISO / SCK.\nRepeated NU40 pin labels are the SAME electrical net.\nEach device has its own CS and reset pins.', 22)
    a.text(55, 1460, 'Switches: INPUT_PULLUP, no external pull-up resistor. TFT touch pins and RC522 IRQ are unused.', 23)
    a.save('wiring-signals.png')


def power():
    a = Diagram(1120, 'WIRING / TWO POWER PATHS', 'Based on the detailed wiring manual: TFT VCC = VBUS, TFT LED/BL = 3.3V.')
    a.box((55, 205, 390, 355), 'USB-C POWER BANK', 'Anker A1665 / C-to-C cable', '#e7eef6')
    a.box((560, 205, 895, 355), 'NU40DK USB-C', 'VBUS 5V + regulated 3.3V', '#e1eee7')
    a.line([(390, 280), (560, 280)], RED, arrow=True)
    a.text(415, 235, 'USB-C', 21, RED)
    a.box((1255, 170, 1745, 335), 'TFT VCC + DFPlayer VCC', 'NU40 VBUS 5V', '#fbede7')
    a.line([(895, 255), (1255, 255)], RED, arrow=True)
    a.text(985, 208, 'VBUS / 5V', 25, RED)
    a.box((1255, 430, 1745, 595), 'RC522 VCC + TFT LED/BL', 'NU40 3.3V', '#e5f2ec')
    a.line([(895, 310), (1060, 310), (1060, 512), (1255, 512)], GREEN, arrow=True)
    a.text(1082, 463, '3.3V', 25, GREEN)
    a.box((55, 790, 390, 960), 'MOTOR BATTERY', 'Protected lithium battery output', '#f6e8e8')
    a.box((560, 790, 895, 960), 'MT3608', 'IN +/- -> adjusted OUT 5V +/-', '#fbede7')
    a.box((1080, 790, 1380, 960), 'ULN2003', '5V + GND power input', '#edf3e7')
    a.box((1510, 790, 1745, 960), '28BYJ-48', '5-wire plug', '#edf3e7')
    a.line([(390, 875), (560, 875)], RED, arrow=True)
    a.line([(895, 875), (1080, 875)], RED, arrow=True)
    a.text(925, 826, '5V OUT', 24, RED)
    a.line([(1380, 875), (1510, 875)], GREEN, arrow=True)
    # GND is a reference connection; the positive supply paths stay separate.
    a.line([(730, 355), (730, 680), (1230, 680), (1230, 790)], '#404d49', 5)
    a.node(730, 355, '#404d49'); a.node(1230, 790, '#404d49')
    a.text(770, 629, 'COMMON SIGNAL GND', 25, '#404d49')
    a.text(55, 440, 'GND connections', 27)
    a.text(55, 492, 'NU40 / TFT / RC522 / DFPlayer / switches / ULN2003\nshare signal-reference GND. Motor power return stays\nbetween MT3608 and ULN2003; preserve battery protection.', 23)
    a.text(55, 1030, 'Keep USB VBUS 5V and MT3608 5V positive outputs separate. RC522 VCC is 3.3V only.', 25, RED)
    a.save('wiring-power.png')


if __name__ == '__main__':
    system(); signals(); power()
    print(OUT)
