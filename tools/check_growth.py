#!/usr/bin/env python3
"""Read-only validation for native audience hubs and ungated resources."""
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit
import yaml
ROOT = Path(__file__).resolve().parents[1]
LANGS = ("en", "ar", "es", "fr", "de")
FIELDS = {"title", "intro", "checklist", "example", "blank_prompt", "cta_label"}
AUDIENCES = {"homeschooling", "high-school", "career-advancement", "parents", "private-tutors", "workplace-ai", "university", "adult-professionals"}

def fm(path):
    s = path.read_text(encoding="utf8")
    m = re.match(r"^---\r?\n(.*?)\r?\n---", s, re.S)
    if not m:
        raise ValueError(f"Missing front matter: {path}")
    return yaml.safe_load(m.group(1))

def load(name):
    return json.loads((ROOT / "_data" / name).read_text(encoding="utf8"))

def check():
    hubs, resources, cta = load("growth_hubs.json"), load("growth_resources.json"), load("growth_cta.json")
    errors = []
    allposts = {l: {} for l in LANGS}
    for l in LANGS:
        for path in (ROOT / "_posts" / l).glob("*.md"):
            p = fm(path)
            if p.get("ref"):
                allposts[l][p["ref"]] = p
    if set(hubs) != AUDIENCES - {"adult-professionals"}:
        errors.append("Expected seven native audience hubs")
    for key, hub in hubs.items():
        if set(hub["locales"]) != set(LANGS):
            errors.append(f"{key}: hub locales")
        refs = [hub["featured"], *hub["related"]]
        if len(set(refs)) != len(refs) or len(refs) < 3:
            errors.append(f"{key}: duplicate or too few curated stories")
        for l in LANGS:
            url = ("/" if l == "en" else f"/{l}/") + f"topics/{key}/"
            path = ROOT / url.lstrip("/") / "index.html"
            if not path.is_file() or fm(path).get("permalink") != url:
                errors.append(f"{key}/{l}: native hub source absent")
            for ref in refs:
                if ref not in allposts[l]:
                    errors.append(f"{key}/{l}: no corresponding post {ref}")
        if hub["featured"] not in resources:
            errors.append(f"{key}: featured post needs an ungated resource")
    for ref, record in resources.items():
        if record.get("audience") not in AUDIENCES or set(record.get("locales", {})) != set(LANGS):
            errors.append(f"{ref}: resource audience/locales")
            continue
        url = urlsplit(record.get("help_url", ""))
        if url.scheme != "https" or url.netloc != "www.learningclarity.ai" or not url.path.startswith("/help/") or url.query or url.fragment:
            errors.append(f"{ref}: resource needs an exact Help URL")
        for l, r in record["locales"].items():
            p = allposts[l].get(ref, {})
            if p.get("audience") != record["audience"]:
                errors.append(f"{ref}/{l}: article/audience mismatch")
            if record["help_url"] not in {x.get("url") for x in p.get("verified_sources", []) if isinstance(x, dict)}:
                errors.append(f"{ref}/{l}: Help source not verified in article")
            if set(r) != FIELDS or any(not isinstance(r.get(f), str) or not r[f].strip() for f in FIELDS - {"checklist"}):
                errors.append(f"{ref}/{l}: invalid resource fields")
                continue
            if not isinstance(r["checklist"], list) or not 3 <= len(r["checklist"]) <= 5 or any(not isinstance(x, str) or not x.strip() for x in r["checklist"]):
                errors.append(f"{ref}/{l}: checklist needs 3–5 actions")
            if "__" not in r["blank_prompt"] or len(r["example"]) < 60:
                errors.append(f"{ref}/{l}: missing fill-in fields or worked example")
            if re.search(r'https?://', " ".join(r.get(f,"") for f in FIELDS - {"checklist"})):
                errors.append(f"{ref}/{l}: unauthorized URL in resource")
    if cta.get("url") != "https://www.learningclarity.ai/learn-from-blog" or set(cta.get("articles", [])) != {hub["featured"] for hub in hubs.values()}:
        errors.append("Unexpected app CTA allowlist contract")
    if len(sys.argv) > 1:
        name = Path(sys.argv[1]).name
        p = fm(ROOT / "_posts/en" / name)
        if p.get("layout") != "feature-update" and p.get("ref") not in resources:
            errors.append(f"{name}: missing practical resource in five languages")
    if errors:
        print("\n".join(errors))
        return 1
    print(f"PASS: {len(hubs)} native hubs, {len(resources)} complete five-locale resources; curated references and Help sources exist.")
    return 0
if __name__ == "__main__":
    sys.exit(check())
