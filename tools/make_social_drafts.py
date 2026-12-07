#!/usr/bin/env python3
"""Check the social drafts and build the LinkedIn article (AGENT.md, "Social media").

Usage:
  python3 tools/make_social_drafts.py facebook YYYY-MM-DD-<slug>.md
      checks the English album (_social/<ref>/facebook.md, facebook-cards.yml) and the Arabic album
      (facebook-ar.md, facebook-cards-ar.yml) for that blog post
  python3 tools/make_social_drafts.py linkedin YYYY-MM-DD-<idea-id>
      checks _social/linkedin/YYYY-MM-DD-<idea-id>/ (meta.yml, linkedin-page.md, linkedin-personal.md) and
      writes linkedin-article.md (the linked blog post as a LinkedIn article, same structure) and README.md

Exits with code 1 on any problem. Jekyll ignores folders that start with "_", so nothing here is published on
the blog. The Facebook cards are drawn by tools/make_facebook_cards.py in GitHub Actions.
"""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://blog.learningclarity.ai"
AUDIENCES = ("young-professional", "seasoned-professional", "parent")
PREVIEW_MIN, PREVIEW_MAX = 140, 230  # LinkedIn shows about the first three lines before "...more"
CARD_LIMITS = {"kicker": 30, "headline": 70}
POINT_LIMIT, MAX_POINTS = 45, 3


def load(path):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", path.read_text(encoding="utf-8").replace("\r\n", "\n"), re.S)
    return yaml.safe_load(m.group(1)), m.group(2)


def jpg(src, suffix=""):
    """The JPEG copy of a .webp picture (made by tools/generate_images.py), as an absolute URL."""
    return SITE + re.sub(r"\.webp$", f"{suffix}.jpg", src)


def table_to_list(lines):
    """LinkedIn articles have no tables: turn each row into one bullet, keeping every cell."""
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines]
    header, body = rows[0], [r for r in rows[1:] if not all(re.fullmatch(r":?-{3,}:?", c) for c in r)]
    out = []
    for r in body:
        parts = [f"{h}: {c}" for h, c in zip(header[1:], r[1:]) if c]
        out.append(f"- **{r[0]}**: " + "; ".join(parts) + ".")
    return out


def article(fm, body, url):
    scenes = fm.get("scenes") or []
    out, table = [f"*{fm['description']}*", ""], []

    def flush():
        if table:
            out.extend(table_to_list(table))
            table.clear()

    for line in body.strip("\n").split("\n"):
        if line.lstrip().startswith("|"):
            table.append(line)
            continue
        flush()
        m = re.fullmatch(r"\s*\{% include scene\.html n=(\d+) %\}\s*", line)
        if m:
            s = scenes[int(m.group(1)) - 1]
            out += [f"![{s['alt']}]({jpg(s['src'])})", f"*{s['caption']}*"]
            continue
        if re.search(r"\{%|<iframe|<figure", line):
            continue  # Liquid tags and embeds do not exist on LinkedIn
        out.append(re.sub(r"\]\((/[^)]*)\)", lambda m: f"]({SITE}{m.group(1)})", line))
    flush()
    if fm.get("faq"):
        out += ["", "## Frequently asked questions", ""]
        for f in fm["faq"]:
            out += [f"**{f['q']}**", "", f["a"], ""]
    out += ["", " ".join("#" + t for t in fm.get("tags") or []), "",
            f"*Originally published on the [LearningClarity blog]({url}).*"]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"


def post_url(name, lang="en"):
    m = re.match(r"(\d{4})-(\d{2})-\d{2}-(.+?)(\.md)?$", name)
    return f"{SITE}/{lang}/{m.group(1)}/{m.group(2)}/{m.group(3)}/"


def fictional_names(fm):
    """Names in the post's ad.footnote ("Bruno, Kasia and Hester are fictional."): a social text that uses one
    of them must say the people are fictional."""
    foot = (fm.get("ad") or {}).get("footnote") or ""
    return [w for w in re.findall(r"\b[A-Z][a-z]+\b", foot.split(" are ")[0]) if w not in ("The", "And")]


def check_text(path, url, fm, limit=3000, lang="en"):
    name = path.name
    if not path.exists():
        return [f"{name} is missing"]
    problems = []
    text = path.read_text(encoding="utf-8").strip()
    if not 300 <= len(text) <= limit:
        problems.append(f"{name}: {len(text)} characters (300 to {limit})")
    if url not in text:
        problems.append(f"{name}: add the link to the blog post ({url})")
    if not 3 <= len(re.findall(r"(?<!\w)#\w", text)) <= 6:
        problems.append(f"{name}: use 3 to 6 hashtags")
    if re.search(r"(?i)\bAI study app\b", text):
        problems.append(f'{name}: say "study platform", not "AI study app"')
    if re.search(r"^#+ ", text, re.M):
        problems.append(f"{name}: no Markdown headings; plain text only")
    if lang == "ar":
        if not re.search(r"[\u0600-\u06FF]", text):
            problems.append(f"{name}: write it in Arabic")
        if fm.get("story") and "خيال" not in text:
            problems.append(f"{name}: say that the people in the story are fictional (خيالي)")
        return problems
    names = [n for n in fictional_names(fm) if re.search(rf"\b{n}\b", text)]
    if names and "fictional" not in text.lower():
        problems.append(f"{name}: it mentions {', '.join(names)}; say that the people in the story are fictional")
    return problems


def check_cards(path, fm, lang="en"):
    if not path.exists():
        return [f"{path.name} is missing (the Facebook picture cards)"]
    cards = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("cards") or []
    problems = []
    if not 1 <= len(cards) <= 3:
        problems.append(f"{path.name}: {len(cards)} cards (1 to 3; 3 is the default album)")
    n_scenes = len(fm.get("scenes") or [])
    for i, c in enumerate(cards, 1):
        art = str(c.get("art") or "hero")
        m = re.fullmatch(r"scene-(\d+)", art)
        if art != "hero" and not (m and 1 <= int(m.group(1)) <= n_scenes):
            problems.append(f"card {i}: art must be hero or scene-1 to scene-{n_scenes}")
        if not c.get("headline"):
            problems.append(f"card {i}: headline is missing")
        for key, limit in CARD_LIMITS.items():
            if len(str(c.get(key) or "")) > limit:
                problems.append(f"card {i}: {key} is {len(str(c.get(key)))} characters ({limit} max)")
        points = c.get("points") or []
        if len(points) > MAX_POINTS or any(len(str(p)) > POINT_LIMIT for p in points):
            problems.append(f"card {i}: up to {MAX_POINTS} points of {POINT_LIMIT} characters or fewer")
        if not c.get("alt"):
            problems.append(f"card {i}: alt (the picture description) is missing")
        if lang == "ar" and not re.search(r"[\u0600-\u06FF]", str(c.get("headline") or "")):
            problems.append(f"{path.name} card {i}: write the headline in Arabic")
        text = " ".join(str(x) for x in [c.get("kicker"), c.get("headline")] + list(points))
        if re.search(r"(?i)\bAI study app\b", text):
            problems.append(f'card {i}: say "study platform", not "AI study app"')
    return problems


def facebook(name):
    path = ROOT / "_posts" / "en" / name
    if not path.exists():
        return [f"{path.relative_to(ROOT)} not found"], None
    fm, _ = load(path)
    folder = ROOT / "_social" / fm["ref"]
    problems = check_text(folder / "facebook.md", post_url(name), fm)
    problems += check_cards(folder / "facebook-cards.yml", fm)
    if not (ROOT / "_posts" / "ar" / name).exists():
        problems.append(f"_posts/ar/{name} not found (the Arabic album links to the Arabic post)")
    problems += check_text(folder / "facebook-ar.md", post_url(name, "ar"), fm, lang="ar")
    problems += check_cards(folder / "facebook-cards-ar.yml", fm, lang="ar")
    if (folder / "facebook-cards.yml").exists() and (folder / "facebook-cards-ar.yml").exists():
        n_en = len((yaml.safe_load((folder / "facebook-cards.yml").read_text(encoding="utf-8")) or {}).get("cards") or [])
        n_ar = len((yaml.safe_load((folder / "facebook-cards-ar.yml").read_text(encoding="utf-8")) or {}).get("cards") or [])
        if n_en != n_ar:
            problems.append(f"the English album has {n_en} cards and the Arabic one {n_ar}; use the same cards")
    return problems, f"Facebook drafts (English and Arabic) for {name} are in _social/{fm['ref']}/"


def linkedin(folder_name):
    folder = ROOT / "_social" / "linkedin" / folder_name
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})-(.+)", folder_name)
    if not m or not folder.is_dir():
        return [f"_social/linkedin/{folder_name}/ not found (name it YYYY-MM-DD-<idea-id>)"], None
    idea_id = m.group(2)
    lib = yaml.safe_load((ROOT / "_data" / "linkedin_library.yml").read_text(encoding="utf-8")) or {}
    ideas = {i.get("id"): i for i in lib.get("ideas") or []}
    problems = []
    if idea_id not in ideas:
        return [f"{idea_id!r} is not an idea in _data/linkedin_library.yml"], None
    if ideas[idea_id].get("audience") not in AUDIENCES:
        problems.append(f"idea {idea_id!r}: audience must be one of {', '.join(AUDIENCES)}")
    for other in (ROOT / "_social" / "linkedin").iterdir():
        if other.is_dir() and other.name != folder_name and other.name[11:] == idea_id:
            problems.append(f"idea {idea_id!r} was already posted in _social/linkedin/{other.name}/")
    meta_path = folder / "meta.yml"
    meta = yaml.safe_load(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    blog_ref = (meta or {}).get("blog_ref") or ideas[idea_id].get("blog_ref")
    if not blog_ref:
        return problems + ["meta.yml: set blog_ref to the blog post this LinkedIn post links to (YYYY-MM-DD-<slug>)"], None
    post = ROOT / "_posts" / "en" / f"{blog_ref}.md"
    if not post.exists():
        return problems + [f"meta.yml: blog_ref {blog_ref!r} is not a post in _posts/en/"], None
    fm, body = load(post)
    url = post_url(blog_ref)
    for f in ("linkedin-page.md", "linkedin-personal.md"):
        problems += check_text(folder / f, url, fm)
        if (folder / f).exists():
            first = (folder / f).read_text(encoding="utf-8").strip().split("\n\n")[0].strip()
            if not PREVIEW_MIN <= len(first) <= PREVIEW_MAX:
                problems.append(f"{f}: the opening paragraph (before the first blank line) is {len(first)} characters; "
                                f"make it {PREVIEW_MIN} to {PREVIEW_MAX} so the hook fills the lines LinkedIn shows before \"...more\"")
    if problems:
        return problems, None
    (folder / "linkedin-article.md").write_text(article(fm, body, url), encoding="utf-8")
    hero = fm["hero_image"]["src"]
    lines = [f"# LinkedIn: {ideas[idea_id]['angle']}", "",
             f"Audience: {ideas[idea_id]['audience']} · Idea: {idea_id} · Blog post: {url}", "",
             "## 1. LearningClarity page (posted automatically through Buffer)", "",
             (folder / "linkedin-page.md").read_text(encoding="utf-8").strip(), "",
             f"Picture: {jpg(hero, '-feed')}", "",
             "## 2. Your personal profile (post by hand)", "",
             (folder / "linkedin-personal.md").read_text(encoding="utf-8").strip(), "",
             "## 3. Optional LinkedIn article (publish by hand; LinkedIn does not allow articles to be automated)", "",
             f"Title: {fm['title']} · Cover: {jpg(hero, '-linkedin')} · Body: [linkedin-article.md](linkedin-article.md)", ""]
    (folder / "README.md").write_text("\n".join(lines), encoding="utf-8")
    return [], f"LinkedIn drafts are in _social/linkedin/{folder_name}/"


def main(argv):
    if len(argv) != 3 or argv[1] not in ("facebook", "linkedin"):
        sys.exit(__doc__)
    problems, ok = (facebook(Path(argv[2]).name) if argv[1] == "facebook" else linkedin(argv[2].strip("/").split("/")[-1]))
    if problems:
        print("Problems:\n- " + "\n- ".join(problems))
        return 1
    print(f"OK: {ok}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
