"""Tile screenshots into a contact sheet. usage: sheet.py <out.jpg> <img>..."""
import sys

from PIL import Image

out, paths = sys.argv[1], sys.argv[2:]
w, h = 640, 360
rows = (len(paths) + 1) // 2
sheet = Image.new("RGB", (w * 2, h * rows))
for i, p in enumerate(paths):
    sheet.paste(Image.open(p).convert("RGB").resize((w, h)), ((i % 2) * w, (i // 2) * h))
sheet.save(out, quality=85)
