"""Render the built-in sample documents as realistic test files in sample_docs/.

Creates, for each sample:
  <id>_photo.jpg   a phone-photo-like image (slight tilt, shadow, noise), to test Scan/Upload
  <id>.pdf         a clean digital PDF (bank statement and lab report), to test PDF upload
plus dark_photo.jpg (too dark) to demo the spoken retake guidance.

All data is fake. Run:  python tools/make_sample_docs.py
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.samples import SAMPLES  # noqa: E402

OUT = ROOT / "sample_docs"
FONT_DIRS = ["/usr/share/fonts/truetype/dejavu", "/Library/Fonts", "C:/Windows/Fonts"]


def font(names, size):
    for d in FONT_DIRS:
        for n in names:
            p = Path(d) / n
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


MONO = font(["DejaVuSansMono.ttf", "consola.ttf", "cour.ttf"], 30)
BOLD = font(["DejaVuSans-Bold.ttf", "arialbd.ttf"], 40)


def render_page(text: str) -> Image.Image:
    lines = text.rstrip("\n").splitlines()
    char_w = MONO.getbbox("M")[2]
    width = max(1400, 120 + char_w * max(len(l) for l in lines))
    height = 160 + 46 * len(lines) + 120
    page = Image.new("RGB", (width, height), (252, 251, 247))
    d = ImageDraw.Draw(page)
    d.rectangle([0, 0, width, 14], fill=(30, 60, 120))
    y = 60
    for i, line in enumerate(lines):
        if i == 0:
            d.text((60, y), line, fill=(20, 30, 60), font=BOLD)
            y += 70
            d.line([60, y - 10, width - 60, y - 10], fill=(120, 130, 150), width=2)
            continue
        d.text((60, y), line, fill=(25, 25, 25), font=MONO)
        y += 46
    return page


def as_photo(page: Image.Image, seed: int, dark: bool = False) -> Image.Image:
    rnd = random.Random(seed)
    w, h = page.size
    bg = Image.new("RGB", (w + 240, h + 240), (92, 70, 52))           # a wooden table
    bg.paste(page.rotate(rnd.uniform(-2.0, 2.0), expand=False, fillcolor=(92, 70, 52)), (120, 120))
    shade = Image.linear_gradient("L").resize(bg.size).rotate(rnd.choice([0, 90, 180, 270]))
    shadow = Image.new("RGB", bg.size, (0, 0, 0))
    bg = Image.composite(bg, Image.blend(bg, shadow, 0.25), shade.point(lambda v: 160 + v * 95 // 255))
    bg = bg.filter(ImageFilter.GaussianBlur(0.7))
    noise = Image.effect_noise(bg.size, 14).convert("RGB")
    bg = Image.blend(bg, noise, 0.05)
    if dark:
        bg = bg.point(lambda v: v * 0.12)
    bg.thumbnail((2000, 2000))
    return bg


def main():
    OUT.mkdir(exist_ok=True)
    for i, (sid, s) in enumerate(SAMPLES.items()):
        page = render_page(s["text"])
        as_photo(page, seed=i).save(OUT / f"{sid}_photo.jpg", quality=82)
        if sid in ("bank", "lab"):
            page.save(OUT / f"{sid}.pdf", "PDF", resolution=150)
    as_photo(render_page(SAMPLES["medicine"]["text"]), seed=99, dark=True).save(OUT / "dark_photo.jpg", quality=82)
    print("Wrote files to", OUT)


if __name__ == "__main__":
    main()
