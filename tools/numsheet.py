"""Numbered contact sheet of every jpg in a folder (for picking shots). usage: numsheet.py <dir> <out.jpg>"""
import os
import sys

from PIL import Image, ImageDraw

d, out = sys.argv[1:3]
files = sorted(f for f in os.listdir(d) if f.endswith(".jpg") and not f.startswith("warmup"))
w, h, cols = 320, 180, 4
rows = (len(files) + cols - 1) // cols
sheet = Image.new("RGB", (w * cols, h * rows))
draw = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
    x, y = (i % cols) * w, (i // cols) * h
    sheet.paste(Image.open(os.path.join(d, f)).convert("RGB").resize((w, h)), (x, y))
    draw.rectangle([x, y, x + 24, y + 16], fill=(0, 0, 0))
    draw.text((x + 4, y + 2), str(i), fill=(255, 255, 0))
sheet.save(out, quality=80)
print("\n".join("%d %s" % (i, f) for i, f in enumerate(files)))
