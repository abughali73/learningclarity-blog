#!/usr/bin/env python3
"""Read-only confirmation of publication (never submits or changes posts)."""
import argparse
from html.parser import HTMLParser
import json
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from editorial import ROOT, BLOG, read_post

LANGS = ("en", "ar", "es", "fr", "de")
BASE = f"https://{BLOG}"

def get(url, image=False):
    with urlopen(Request(url, headers={"User-Agent": "LearningClarityEditorialCheck/1.0"}), timeout=15) as r:
        if r.status != 200 or urlsplit(r.geturl()).netloc != BLOG:
            raise ValueError("unexpected HTTP status or destination")
        if image:
            return r.headers.get_content_type().startswith("image/") and bool(r.read(32))
        return r.read().decode("utf8")

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = {}; self.canonical = ""; self.images = set()
        self.h1 = ""; self.in_h1 = False; self.json = False; self.buf = ""; self.blocks = []
        self.noindex = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "h1": self.in_h1 = True
        if tag == "link" and a.get("rel") == "canonical": self.canonical = a.get("href")
        if tag == "link" and a.get("rel") == "alternate" and a.get("hreflang"): self.links[a["hreflang"]] = a.get("href")
        if tag == "meta" and a.get("name") == "robots" and "noindex" in a.get("content", ""): self.noindex = True
        if tag == "img" and a.get("src"): self.images.add(a["src"])
        if tag == "script" and a.get("type") == "application/ld+json": self.json = True; self.buf = ""
    def handle_data(self, data):
        if self.in_h1: self.h1 += data
        if self.json: self.buf += data
    def handle_endtag(self, tag):
        if tag == "h1": self.in_h1 = False
        if tag == "script" and self.json:
            self.blocks.append(json.loads(self.buf)); self.json = False

def objects(o):
    if isinstance(o, dict):
        yield o
        for value in o.values(): yield from objects(value)
    elif isinstance(o, list):
        for value in o: yield from objects(value)

def check_page(html, url, fm, expected):
    p = Page(); p.feed(html)
    failures = []
    if p.h1.strip() != fm["title"]: failures.append("title")
    if p.canonical != url: failures.append("canonical")
    if any(p.links.get(lang) != target for lang, target in expected.items()): failures.append("hreflang")
    if p.noindex: failures.append("noindex")
    all_objects = [item for block in p.blocks for item in objects(block)]
    article = next((item for item in all_objects if item.get("@type") == "BlogPosting" and item.get("url") == url and item.get("headline") == fm["title"]), None)
    if not article: failures.append("BlogPosting")
    else:
        day = str(fm.get("last_modified_at", fm["date"]))[:10]
        if str(article.get("dateModified", ""))[:10] != day: failures.append("dateModified")
    faq = next((item for item in all_objects if item.get("@type") == "FAQPage"), None)
    if fm.get("faq") and (not faq or len(faq.get("mainEntity", [])) != len(fm["faq"])):
        failures.append("FAQPage")
    # The layout may select AVIF or a resized WebP. Ensure each expected
    # source image is actually rendered, not merely listed in front matter.
    for img in [fm.get("hero_image", {})] + fm.get("scenes", []):
        src = img.get("src")
        if src and not any(Path(i).stem.startswith(Path(src).stem) for i in p.images):
            failures.append("not rendered: " + src)
    return failures

def check(name, fetch=get):
    failures = []
    slug, year, month = name[11:-3], name[:4], name[5:7]
    expected = {lang: f"{BASE}/{lang}/{year}/{month}/{slug}/" for lang in LANGS}
    try:
        sm = ET.fromstring(fetch(BASE + "/sitemap.xml"))
        entries = {node.findtext("{*}loc"): node.findtext("{*}lastmod") for node in sm.findall("{*}url")}
    except Exception as exc:
        entries = {}; failures.append("sitemap fetch: " + type(exc).__name__)
    image_urls = set()
    for lang, url in expected.items():
        fm, _ = read_post(ROOT / "_posts" / lang / name)
        try:
            for failure in check_page(fetch(url), url, fm, expected): failures.append(f"{lang}: {failure}")
        except Exception as exc: failures.append(f"{lang}: page fetch/parse {type(exc).__name__}")
        if url not in entries: failures.append(f"{lang}: absent from sitemap")
        elif str(entries[url])[:10] != str(fm.get("last_modified_at", fm["date"]))[:10]:
            failures.append(f"{lang}: sitemap lastmod")
        try:
            feed = ET.fromstring(fetch(f"{BASE}/feed/{lang}.xml"))
            links = {e.attrib.get("href") for e in feed.findall(".//{*}entry/{*}link")}
            if url not in links: failures.append(f"{lang}: absent from feed")
        except Exception as exc: failures.append(f"{lang}: feed fetch/parse {type(exc).__name__}")
        for img in [fm.get("hero_image", {})] + fm.get("scenes", []):
            if img.get("src"): image_urls.add(BASE + img["src"])
    for url in sorted(image_urls):
        try:
            if not fetch(url, image=True): failures.append(f"image unavailable: {url}")
        except Exception as exc: failures.append(f"image unavailable: {url} ({type(exc).__name__})")
    return failures

def main():
    p = argparse.ArgumentParser()
    p.add_argument("name")
    p.add_argument("--attempts", type=int, default=12)
    p.add_argument("--interval", type=int, default=60)
    args = p.parse_args()
    for attempt in range(max(1, min(12, args.attempts))):
        problems = check(Path(args.name).name)
        if not problems:
            print("LIVE: all five pages, metadata, sitemap, feeds and image requests verified. Visual QA still required.")
            return 0
        print("PENDING:", "; ".join(problems), flush=True)
        if attempt + 1 < args.attempts: time.sleep(max(1, min(60, args.interval)))
    print("NOT FULLY VERIFIED: report pending/failed checks; do not claim fully live.")
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
