# -*- coding: utf-8 -*-
"""Build one 16:9 PPTX per curriculum week: one full-bleed slide image per slide.

Images within 2% of the 16:9 canvas are "cover"-fitted with a symmetric crop
(no distortion, no border hairlines); anything farther off is contain-fitted
and centered on a white background.
"""
import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.util import Emu

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent
RAW = ROOT / "slide-picture"
PPTX_DIR = ROOT / "pptx"

SLIDE_W, SLIDE_H = Emu(12192000), Emu(6858000)  # 13.333" x 7.5"
SLIDE_AR = SLIDE_W / SLIDE_H
TOLERANCE = 0.02


def add_full_bleed(slide, img_path):
    with Image.open(img_path) as im:
        w, h = im.size
    ar = w / h
    if abs(ar - SLIDE_AR) / SLIDE_AR <= TOLERANCE:  # cover: fill, symmetric crop
        if ar > SLIDE_AR:  # too wide -> crop left/right
            frac = 1 - SLIDE_AR / ar
            crop = (frac / 2, frac / 2, 0.0, 0.0)
        else:  # too tall -> crop top/bottom
            frac = 1 - ar / SLIDE_AR
            crop = (0.0, 0.0, frac / 2, frac / 2)
        pic = slide.shapes.add_picture(str(img_path), 0, 0, width=SLIDE_W, height=SLIDE_H)
        pic.crop_left, pic.crop_right = crop[0], crop[1]
        pic.crop_top, pic.crop_bottom = crop[2], crop[3]
    else:  # contain: fit inside, centered
        img_w, img_h = w * 9525, h * 9525  # px @96dpi -> EMU
        scale = min(SLIDE_W / img_w, SLIDE_H / img_h)
        disp_w, disp_h = int(img_w * scale), int(img_h * scale)
        slide.shapes.add_picture(
            str(img_path), int((SLIDE_W - disp_w) / 2), int((SLIDE_H - disp_h) / 2),
            width=disp_w, height=disp_h)


def main():
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    PPTX_DIR.mkdir(exist_ok=True)
    for week, info in manifest.items():
        prs = Presentation()
        prs.slide_width, prs.slide_height = SLIDE_W, SLIDE_H
        blank = prs.slide_layouts[6]
        for rel in info["slides"]:
            img = RAW / rel
            slide = prs.slides.add_slide(blank)
            add_full_bleed(slide, img)
        prs.core_properties.title = info["title"]
        prs.core_properties.author = "SRA VJTI Robotics Study Group"
        prs.core_properties.subject = "https://sravjti.in/robotics-study-group/"
        dest = PPTX_DIR / f"{week}.pptx"
        prs.save(dest)
        # verify: reopen, count slides
        check = Presentation(str(dest))
        n = len(check.slides)
        status = "OK" if n == len(info["slides"]) else "MISMATCH"
        print(f"{week}.pptx: {n}/{len(info['slides'])} slides, "
              f"{dest.stat().st_size / 1e6:.1f} MB  [{status}]")


if __name__ == "__main__":
    main()
