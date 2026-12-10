#!/usr/bin/env python3
"""Reproduce sourced PARTIAL power comparison; Pillow only for raster export."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'scripts'))
from base_station_power_budget import load, calculate


def main():
    out = Path(__file__).resolve().parent
    image = Image.new('RGB', (1600, 1000), '#fafafa')
    draw = ImageDraw.Draw(image)
    font = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    def text(x, y, s, size=25, color='#202020'):
        f = ImageFont.truetype(font, size)
        box = draw.textbbox((x, y), s, font=f)
        if box[2] > 1580 or box[3] > 980:
            raise ValueError('off-canvas text: ' + s)
        draw.text((x, y), s, font=f, fill=color)
    text(40, 30, 'Base station: PARTIAL operating-data power budget', 39)
    text(40, 90, '433 MHz RX + 2.45 GHz TX + ESP32-S3 Wi-Fi TX; conditional 5 V → 3.3 V LDO topology', 25)
    text(40, 132, 'Baseline aa0bc975 • not a measured total, guaranteed maximum or regulator approval', 24, '#9b2226')
    data = load()
    colors = ['#277da8', '#e69f00', '#9370aa']
    for i, pops in enumerate([('small','small'),('small','f33'),('f33','small'),('f33','f33')]):
        r = calculate(data, pops)
        y = 235 + 135 * i
        text(40, y, f'{pops[0]} RX / {pops[1]} TX', 26)
        x = 440
        values = [r['load_known_w'], r['ldo_known_loss_w']['mcu'], r['ldo_known_loss_w']['radio']]
        for v, c in zip(values, colors):
            width = v * 120
            draw.rectangle((x, y, x + width, y + 34), fill=c)
            x += width
        text(440, y + 46, f"Known 5 V input: {r['five_v_known_w']:.3f} W / {r['five_v_known_a']:.3f} A", 23)
        text(440, y + 78, f"LDO losses: MCU {values[1]:.4f} W + radio {values[2]:.4f} W", 22)
        text(1280, y, '+ UNKNOWN', 24, '#9b2226')
    for x, c, label in [(40, colors[0], 'Load power'),(380, colors[1], 'MCU LDO heat'),(780, colors[2], 'Radio LDO heat')]:
        draw.rectangle((x, 790, x+25, 815), fill=c)
        text(x+38, 787, label, 23)
    text(40, 840, 'Unknown: SX1280 assembly, Ethernet, pressure integration, tracker, Iq, interfaces, startup.', 25)
    text(40, 882, 'Pump: separate VIN branch (2 A / 5 A pulse design envelope). Source efficiency is unknown.', 24)
    text(40, 927, 'Sources: NiceRF LoRa2021 V1.3 §4; F33 V1.1 §6; Espressif WROOM-1/1U v1.8 §6.4.1.', 23)
    image.save(out / 'partial-budget.png')
    print(out / 'partial-budget.png')


if __name__ == '__main__':
    main()
