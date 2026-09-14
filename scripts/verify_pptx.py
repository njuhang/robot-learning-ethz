# -*- coding: utf-8 -*-
"""Verify built PPTX decks: slide count, embedded image bytes vs source JPGs
(sha256, in order), full-bleed geometry, and slide size."""
import hashlib
import json
from pathlib import Path

from pptx import Presentation
from pptx.util import Emu

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent
RAW = ROOT / "slide-picture"
PPTX_DIR = ROOT / "pptx"
SLIDE_W, SLIDE_H = 12192000, 6858000


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    problems = []
    records = []
    for week, info in manifest.items():
        deck = PPTX_DIR / f"{week}.pptx"
        start_problems = len(problems)
        prs = Presentation(str(deck))
        if prs.slide_width != SLIDE_W or prs.slide_height != SLIDE_H:
            problems.append(f"{week}: wrong slide size")
        if len(prs.slides) != len(info["slides"]):
            problems.append(f"{week}: wrong slide count")
        for i, sl in enumerate(prs.slides, 1):
            if len(sl.shapes) != 1 or sl.shapes[0].shape_type != 13:
                problems.append(f"{week} slide {i}: expected exactly one picture")
        pics = [sh for sl in prs.slides for sh in sl.shapes if sh.shape_type == 13]  # PICTURE
        if len(pics) != len(info["slides"]):
            problems.append(f"{week}: {len(pics)} pictures vs {len(info['slides'])} expected")
            continue
        for i, (pic, rel) in enumerate(zip(pics, info["slides"]), 1):
            src = (RAW / rel).read_bytes()
            if sha(pic.image.blob) != sha(src):
                problems.append(f"{week} slide {i}: embedded bytes differ from {rel}")
            # geometry: picture must cover the slide (within 1px) or be centered inside
            l, t, w, h = pic.left, pic.top, pic.width, pic.height
            covers = l <= 9525 and t <= 9525 and l + w >= SLIDE_W - 9525 and t + h >= SLIDE_H - 9525
            centered = abs(l - (SLIDE_W - w) / 2) <= 9525 and abs(t - (SLIDE_H - h) / 2) <= 9525
            if not (covers or centered):
                problems.append(f"{week} slide {i}: picture not full-bleed/centered")
        n_ok = len(pics)
        passed = len(problems) == start_problems
        records.append({"file": deck.name, "slides": len(prs.slides),
                        "sha256": sha(deck.read_bytes()), "passed": passed})
        print(f"{week}: {n_ok} slides, all bytes match, geometry OK" if passed else f"{week}: validation failed")
    audit = ROOT / "content" / "_audit"
    audit.mkdir(parents=True, exist_ok=True)
    (audit / "pptx-verification.json").write_text(
        json.dumps({"decks": records, "problems": problems}, ensure_ascii=False, indent=2),
        encoding="utf-8")
    print("\n" + ("ALL CHECKS PASSED" if not problems else "PROBLEMS:\n" + "\n".join(problems)))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
