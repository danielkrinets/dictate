"""Draws the installer window background (660x400 pt) as a retina TIFF: title, hint and an arrow
from the app icon to the Applications folder. Usage: python make_background.py out.tiff"""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 660, 400
APP_X, APPS_X, ICON_Y = 170, 490, 190
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
ACCENT = (222, 56, 62)


def render(scale):
    img = Image.new("RGB", (W * scale, H * scale))
    px = img.load()
    for y in range(H * scale):   # soft vertical gradient
        t = y / (H * scale - 1)
        colour = tuple(round(a + (b - a) * t) for a, b in zip((248, 248, 250), (232, 232, 238)))
        for x in range(W * scale):
            px[x, y] = colour
    draw = ImageDraw.Draw(img)
    title = ImageFont.truetype(FONT_BOLD, 26 * scale)
    hint = ImageFont.truetype(FONT, 15 * scale)
    draw.text((W * scale / 2, 56 * scale), "Install Dictate", font=title, fill=(28, 28, 30), anchor="mm")
    draw.text((W * scale / 2, 90 * scale), "Drag Dictate into the Applications folder", font=hint,
              fill=(110, 110, 118), anchor="mm")
    # arrow between the two icons
    y = ICON_Y * scale
    x0, x1 = (APP_X + 78) * scale, (APPS_X - 78) * scale
    draw.line([(x0, y), (x1 - 10 * scale, y)], fill=ACCENT, width=5 * scale)
    draw.polygon([(x1, y), (x1 - 22 * scale, y - 14 * scale), (x1 - 22 * scale, y + 14 * scale)], fill=ACCENT)
    draw.text((W * scale / 2, 366 * scale), "The first launch opens a short permissions setup", font=hint,
              fill=(140, 140, 148), anchor="mm")
    return img


def main(out):
    with tempfile.TemporaryDirectory() as tmp:
        one, two = Path(tmp, "bg.png"), Path(tmp, "bg@2x.png")
        render(1).save(one)
        render(2).save(two)
        # a multi-resolution TIFF: Finder picks the 2x image on retina screens
        subprocess.run(["/usr/bin/tiffutil", "-cathidpicheck", str(one), str(two), "-out", out], check=True)


if __name__ == "__main__":
    main(sys.argv[1])
