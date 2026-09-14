# -*- coding: utf-8 -*-
"""Fetch curriculum pages from sravjti.in/robotics-study-group, extract slide
image lists in document order, download them to slide-picture/<week>/ and verify."""
import io
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests
from PIL import Image

BASE = "https://sravjti.in/robotics-study-group/curriculum/"
OUT = Path(__file__).resolve().parent
RAW = OUT.parent / "slide-picture"

WEEKS = [
    "week-01-introduction.html",
    "week-02-control-and-mdps.html",
    "week-04-reinforcement-learning-i.html",
    "week-05-reinforcement-learning-ii.html",
    "week-06-generative-models.html",
    "week-07-sequence-modeling.html",
    "week-08-world-models.html",
    "week-09-generalist-policies.html",
    "week-10-embodied-reasoning.html",
    "week-11-frontiers.html",
]

IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
ATTR_RE = re.compile(r"""(?:src|data-src)\s*=\s*["']([^"']+)["']""", re.I)
SLIDE_RE = re.compile(r"assets/lectures/(week-\d+)/([^/]+\.(?:jpg|jpeg|png|webp))", re.I)
TITLE_RE = re.compile(r"<title>(.*?)</title>", re.I | re.S)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def fetch(session, url, tries=3):
    last = None
    for i in range(tries):
        try:
            r = session.get(url, headers=HEADERS, timeout=60)
            r.raise_for_status()
            return r.content
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (i + 1))
    raise RuntimeError(f"failed {url}: {last}")


def parse_week(session, page_name):
    html = fetch(session, BASE + page_name).decode("utf-8", "replace")
    m = TITLE_RE.search(html)
    title = re.sub(r"\s+", " ", m.group(1)).strip() if m else page_name
    seen, slides = set(), []
    for tag in IMG_RE.findall(html):
        for url in ATTR_RE.findall(tag):
            m = SLIDE_RE.search(url)
            if m:
                rel = f"{m.group(1)}/{m.group(2)}"
                if rel not in seen:
                    seen.add(rel)
                    slides.append(rel)
    return {"page": page_name, "title": title, "slides": slides}


def download_one(session, rel):
    week, fname = rel.split("/", 1)
    dest = RAW / week / fname
    if dest.exists() and dest.stat().st_size > 0:
        data = dest.read_bytes()
    else:
        data = fetch(session, "https://sravjti.in/robotics-study-group/assets/lectures/" + rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    with Image.open(io.BytesIO(data)) as im:  # verify decodable
        im.load()
        w, h = im.size
    return rel, len(data), w, h


def main():
    manifest = {}
    with requests.Session() as session:
        print("parsing curriculum pages ...")
        for page in WEEKS:
            info = parse_week(session, page)
            week = info["page"].replace(".html", "")
            manifest[week] = info
            print(f"  {week}: {len(info['slides'])} slides  ({info['title']})")

        total = sum(len(v["slides"]) for v in manifest.values())
        print(f"total {total} images; downloading ...")
        done = 0
        with ThreadPoolExecutor(max_workers=8) as pool:
            futs = {pool.submit(download_one, session, rel): rel
                    for v in manifest.values() for rel in v["slides"]}
            for fut in as_completed(futs):
                rel, size, w, h = fut.result()
                done += 1
                if done % 50 == 0 or done == total:
                    print(f"  {done}/{total}  (last: {rel} {w}x{h}, {size} bytes)")

    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("manifest.json written")


if __name__ == "__main__":
    sys.exit(main())
