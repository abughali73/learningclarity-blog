#!/usr/bin/env python3
"""Draw the Facebook picture cards for posts (AGENT.md step 8b, "Facebook").

Runs in GitHub Actions (.github/workflows/generate-images.yml) after the post pictures exist; never in the blog
agent's sandbox. The agent writes the card texts in _social/<ref>/facebook-cards.yml:

  cards:
    - art: hero            # the artwork: hero, or scene-N (the post's Nth scene)
      kicker: "The situation"
      headline: "The receipts lived in a biscuit tin."
      points: ["Short line", "Short line"]   # optional, 0 to 3
      alt: "What the card shows, for screen readers"

Every card becomes assets/img/posts/<ref>-fb-<n>.jpg, 1080 x 1350 (4:5, the size Facebook shows largest in the
mobile feed): the post's own AI artwork on top, and the words and the logo drawn below by this script, so the text
is always spelt correctly and the logo is always the brand file. Cards are redrawn when facebook-cards.yml changes
(a hash of each file is kept in assets/img/posts/fb-cards.json).

Usage:
  python tools/make_facebook_cards.py            # draw every missing or changed card set
  python tools/make_facebook_cards.py <ref>      # draw one set (for testing)
Fonts: Poppins, from FONT_DIR (the workflow downloads it); DejaVu is the fallback.
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SOCIAL = ROOT / "_social"
OUT_DIR = ROOT / "assets/img/posts"
MANIFEST = OUT_DIR / "fb-cards.json"
LOGO = ROOT / "assets/img/brand/lc-logo.png"
W, H, ART_H = 1080, 1350, 760
NAVY, DEEP, GOLD, WHITE, SOFT = (29, 59, 139), (18, 38, 92), (233, 169, 43), (255, 255, 255), (214, 223, 245)
PAD = 72


def font(name, size):
    for d in (os.environ.get("FONT_DIR", ""), str(ROOT / ".fonts")):
        p = Path(d) / name
        if d and p.exists():
            return ImageFont.truetype(str(p), size)
    fallback = "DejaVuSans-Bold.ttf" if "Bold" in name or "Semi" in name else "DejaVuSans.ttf"
    return ImageFont.truetype(fallback, size)


def front_matter(path):
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", path.read_text(encoding="utf-8"), re.S)
    return yaml.safe_load(m.group(1)) if m else {}


def post_for(ref):
    for path in (ROOT / "_posts/en").glob("*.md"):
        fm = front_matter(path)
        if fm.get("ref") == ref:
            return fm
    return None


def art_src(fm, art):
    if art in (None, "", "hero"):
        return (fm.get("hero_image") or {}).get("src")
    m = re.fullmatch(r"scene-(\d+)", str(art))
    scenes = fm.get("scenes") or []
    if m and 1 <= int(m.group(1)) <= len(scenes):
        return scenes[int(m.group(1)) - 1].get("src")
    return None


def cover(im, size, top_bias=0.35):
    tw, th = size
    scale = max(tw / im.width, th / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    x = (im.width - tw) // 2
    y = round((im.height - th) * top_bias)
    return im.crop((x, y, x + tw, y + th))


def wrap(draw, text, fnt, width):
    lines, line = [], ""
    for word in str(text).split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=fnt) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def draw_card(art, card, n, total):
    img = Image.new("RGB", (W, H), DEEP)
    img.paste(cover(art, (W, ART_H)), (0, 0))
    d = ImageDraw.Draw(img)
    # navy panel with a thin gold rule
    d.rectangle([0, ART_H, W, H], fill=NAVY)
    d.rectangle([0, ART_H, W, ART_H + 8], fill=GOLD)
    if total > 1:  # page counter, top right
        f = font("Poppins-SemiBold.ttf", 30)
        label = f"{n}/{total}"
        tw = d.textlength(label, font=f)
        d.rounded_rectangle([W - PAD - tw - 36, 40, W - PAD, 96], radius=28, fill=(18, 38, 92))
        d.text((W - PAD - tw - 18, 49), label, font=f, fill=WHITE)

    y = ART_H + 44
    kicker = str(card.get("kicker") or "").upper()
    if kicker:
        f = font("Poppins-SemiBold.ttf", 28)
        d.text((PAD, y), kicker, font=f, fill=GOLD)
        y += 50
    points = [p for p in (card.get("points") or []) if str(p).strip()][:3]
    room = H - 120 - y - (len(points) * 52 + (16 if points else 0))
    for size in (60, 54, 48, 42, 38):
        hf = font("Poppins-Bold.ttf", size)
        lines = wrap(d, card.get("headline", ""), hf, W - 2 * PAD)
        if len(lines) * size * 1.18 <= room:
            break
    for line in lines:
        d.text((PAD, y), line, font=hf, fill=WHITE)
        y += round(hf.size * 1.18)
    if points:
        y += 16
        pf = font("Poppins-Medium.ttf", 32)
        for p in points:
            d.ellipse([PAD, y + 15, PAD + 12, y + 27], fill=GOLD)
            d.text((PAD + 28, y), wrap(d, p, pf, W - 2 * PAD - 28)[0], font=pf, fill=SOFT)
            y += 52
    # footer: logo and site
    logo = Image.open(LOGO).convert("RGBA")
    lh = 56
    logo = logo.resize((round(logo.width * lh / logo.height), lh), Image.LANCZOS)
    plate = Image.new("RGBA", (logo.width + 24, lh + 16), (255, 255, 255, 255))
    img.paste(plate, (PAD - 12, H - 100), plate)
    img.paste(logo, (PAD, H - 92), logo)
    f = font("Poppins-SemiBold.ttf", 30)
    site = "learningclarity.ai"
    d.text((W - PAD - d.textlength(site, font=f), H - 84), site, font=f, fill=WHITE)
    return img


def render(ref, spec, fm):
    cards = (spec or {}).get("cards") or []
    arts = []
    for card in cards:
        src = art_src(fm, card.get("art"))
        path = ROOT / src.lstrip("/") if src else None
        if not path or not path.exists():
            return None  # wait until the post pictures exist (the next workflow round picks it up)
        arts.append(Image.open(path).convert("RGB"))
    outs = []
    for i, (card, art) in enumerate(zip(cards, arts), 1):
        out = OUT_DIR / f"{ref}-fb-{i}.jpg"
        draw_card(art, card, i, len(cards)).save(out, "JPEG", quality=88, optimize=True, progressive=True)
        outs.append(out)
    for stale in OUT_DIR.glob(f"{ref}-fb-*.jpg"):  # fewer cards than last time
        if stale not in outs:
            stale.unlink()
    return outs


def main(only=None):
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}
    made = 0
    for spec_path in sorted(SOCIAL.glob("*/facebook-cards.yml")):
        ref = spec_path.parent.name
        if only and ref != only:
            continue
        raw = spec_path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()[:16]
        if not only and manifest.get(ref) == digest and (OUT_DIR / f"{ref}-fb-1.jpg").exists():
            continue
        fm = post_for(ref)
        if not fm:
            print(f"::warning::{spec_path.relative_to(ROOT)}: no English post with ref {ref}")
            continue
        outs = render(ref, yaml.safe_load(raw), fm)
        if outs is None:
            print(f"waiting for the pictures of {ref}")
            continue
        manifest[ref] = digest
        made += len(outs)
        print(f"facebook cards -> {ref} ({len(outs)})")
    MANIFEST.write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n")
    if not made:
        print("No Facebook cards to draw.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else None))
