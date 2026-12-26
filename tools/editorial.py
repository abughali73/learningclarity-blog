#!/usr/bin/env python3
"""Blog-only editorial preflight: audience rotation, intent uniqueness, source/link checks."""
import argparse
from datetime import datetime
from pathlib import Path
import re
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo
import yaml

ROOT = Path(__file__).resolve().parents[1]
AUDIENCES = ("homeschooling", "high-school", "career-advancement", "parents", "private-tutors", "workplace-ai", "university", "adult-professionals")
PROFESSIONAL_AUDIENCES = {"career-advancement", "workplace-ai"}
PROFESSIONAL_LANDINGS = {"career-advancement": "young-professionals", "workplace-ai": "ai-skills-at-work"}
FORMATS = {"guide", "worked-example", "checklist", "faq", "story"}
HOST = "www.learningclarity.ai"
BLOG = "blog.learningclarity.ai"
TERMS = f"https://{HOST}/termsofservice/"
POST_LINK = re.compile(r"^/(en|ar|es|fr|de)/(\d{4})/(\d{2})/([a-z0-9-]+)/$")
LINKS = re.compile(r"\[[^\]]+\]\((https://[^\s)]+|/[^\s)]+)\)")
TODAY = lambda: datetime.now(ZoneInfo("Africa/Cairo")).date().isoformat()

def read_post(path):
    raw = path.read_text(encoding="utf8")
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n(.*)$", raw, re.S)
    if not match: raise ValueError(f"invalid front matter: {path.name}")
    return yaml.safe_load(match.group(1)), match.group(2)

def archive(root=ROOT):
    docs = []
    for path in sorted((root / "_posts/en").glob("*.md"), reverse=True):
        fm, _ = read_post(path)
        docs.append((path.name, fm))
    return docs

def audience_plan(docs):
    # Only explicit, prior editorial classifications are authoritative.
    # Bootstrap all six in priority order rather than guessing old stories.
    last = {}
    for name, fm in docs:
        a = fm.get("audience")
        if a in AUDIENCES and a not in last:
            last[a] = name
    return min(AUDIENCES, key=lambda a: (last.get(a, ""), AUDIENCES.index(a)))

def live_url(url):
    # Fixed hosts and HTTPS; no credential/cookie use. Redirects must end on
    # the same requested path/host (ignore harmless trailing slash).
    req = Request(url, headers={"User-Agent": "LearningClarityEditorialCheck/1.0"})
    with urlopen(req, timeout=15) as response:
        expected, actual = urlsplit(url), urlsplit(response.geturl())
        return (response.status == 200 and actual.scheme == "https"
                and expected.netloc == actual.netloc
                and expected.path.rstrip("/") == actual.path.rstrip("/"))

def validate(name, posts, root=ROOT, verify=live_url, today=None):
    errors = []
    today = today or TODAY()
    docs = [(n, fm) for n, fm in archive(root) if n != name]
    en = posts.get("en", ({}, ""))[0]
    a = en.get("audience")
    if a not in AUDIENCES:
        errors.append("en: invalid/missing audience")
    elif a != audience_plan(docs):
        errors.append(f"en: next audience is {audience_plan(docs)}, not {a}")
    key = en.get("intent_key")
    if not isinstance(key, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+){2,}", key):
        errors.append("en: intent_key needs a distinct hyphenated reader problem")
    elif any(fm.get("intent_key") == key for _, fm in docs):
        errors.append("en: intent_key already used")
    if en.get("editorial_format") not in FORMATS:
        errors.append("en: invalid/missing editorial_format")
    if a in PROFESSIONAL_AUDIENCES:
        skill = en.get("professional_skill")
        if not isinstance(skill, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)+", skill):
            errors.append("en: professional audience needs a specific hyphenated professional_skill")
        if en.get("workplace_data") != "synthetic-public-only":
            errors.append("en: professional content must declare workplace_data: synthetic-public-only")
    seen = {}
    for lang, (fm, body) in posts.items():
        def problem(msg): errors.append(f"{lang}: {msg}")
        for field in ("audience", "intent_key", "editorial_format", "date"):
            if fm.get(field) != en.get(field): problem(f"{field} differs from en")
        if a in PROFESSIONAL_AUDIENCES:
            for field in ("professional_skill", "workplace_data"):
                if fm.get(field) != en.get(field): problem(f"{field} differs from en")
        if fm.get("ref") != name[11:-3]: problem("ref must match post filename slug")
        keys = fm.get("keywords") or []
        if not isinstance(keys, list) or not 4 <= len(keys) <= 6 or not all(isinstance(k, str) and k.strip() for k in keys) or len(set(map(str.casefold, keys))) != len(keys):
            problem("keywords need primary phrase and 3–5 distinct related phrases")
        faq = fm.get("faq") or []
        if not 2 <= len(faq) <= 3 or len({str(f.get("q", "")).casefold() for f in faq}) != len(faq):
            problem("need 2–3 distinct FAQ questions")
        sources = fm.get("verified_sources") or []
        urls = set()
        for row in sources:
            if not isinstance(row, dict):
                problem("source must be mapping"); continue
            u = row.get("url", "")
            if not isinstance(u, str):
                problem("source URL must be text"); continue
            parts = urlsplit(u)
            if (parts.scheme != "https" or parts.netloc != HOST
                or not (parts.path.startswith("/help/") or parts.path == "/termsofservice/")
                or parts.query or parts.fragment):
                problem("source must be exact HTTPS LearningClarity Help or Terms page"); continue
            if str(row.get("checked_on")) != today or not str(row.get("claim", "")).strip():
                problem("source requires today's checked_on and factual claim note")
            urls.add(u)
        if TERMS not in urls or not any(urlsplit(u).path.startswith("/help/") and urlsplit(u).path != "/help/" for u in urls):
            problem("record current Terms and at least one exact Help article")
        links = set(LINKS.findall(body))
        if not links.intersection(urls - {TERMS}):
            problem("body needs contextual link to verified Help article")
        # Terms must be visible when account onboarding/eligibility is discussed.
        if a in ("homeschooling", "high-school", "parents", "private-tutors") and TERMS not in links:
            problem("family/teen/tutor body must link to Terms")
        internal = []
        for link in links:
            parts = urlsplit(link)
            if not parts.netloc or parts.netloc == BLOG:
                path = parts.path
                m = POST_LINK.fullmatch(path)
                if m:
                    if m.group(1) != lang:
                        problem(f"cross-language article link: {link}"); continue
                    paths = list((root / "_posts" / lang).glob(f"{m.group(2)}-{m.group(3)}-??-{m.group(4)}.md"))
                    if len(paths) != 1 or paths[0].name[:10] > today:
                        problem(f"missing or future article: {link}"); continue
                    if paths[0].name == name:
                        problem("self-link does not count as contextual internal link"); continue
                    internal.append(f"https://{BLOG}{path}")
                elif parts.netloc == BLOG:
                    problem(f"blog link not a localized article: {link}")
            if parts.netloc == HOST:
                if parts.scheme != "https" or parts.query or parts.fragment:
                    problem(f"unsupported product link: {link}"); continue
                if parts.path.startswith("/for/"):
                    sections = parts.path.strip("/").split("/")
                    if (lang == "en" and len(sections) != 2) or (lang != "en" and (len(sections) != 3 or sections[1] != lang)):
                        problem(f"wrong locale audience landing page: {link}")
                    if a in PROFESSIONAL_LANDINGS and sections[-1] != PROFESSIONAL_LANDINGS[a]:
                        problem(f"landing page does not match professional audience: {link}")
                urls.add(link)
        if docs and not internal:
            problem("need at least one earlier published same-language contextual article link")
        for url in sorted(urls | set(internal)):
            if url not in seen:
                try: seen[url] = verify(url)
                except Exception: seen[url] = False
            if not seen[url]: problem(f"URL not publicly verified at exact path: {url}")
    return errors

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["plan"])
    parser.parse_args()
    docs = archive()
    print("Next audience:", audience_plan(docs))
    print("Recent editorial intents:", [fm.get("intent_key") for _, fm in docs[:12] if fm.get("intent_key")])
    print("Recent capabilities:", [fm.get("capability") for _, fm in docs[:2]])

if __name__ == "__main__":
    main()
