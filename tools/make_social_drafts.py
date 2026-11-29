#!/usr/bin/env python3
"""Build the social-media drafts for one post and check them (AGENT.md step 9b).

Usage:
  python3 tools/make_social_drafts.py 2026-11-05-my-slug.md

From the English post it writes, in _social/<ref>/ (Jekyll ignores folders that start with "_",
so nothing here is published on the blog):
  linkedin-article.md  the LinkedIn article, structured exactly like the blog post: lead (description),
                       the same ## sections in the same order, every scene picture with its caption at the
                       same place, the FAQ, the hashtags and a link back to the original post
  README.md            the publishing checklist: title, cover picture, picture files, and the three posts

The agent writes these files itself, in English, before running this script (AGENT.md step 8b):
  meta.yml              linkedin_audience: young-professional | seasoned-professional | parent | none
                        linkedin_idea: <id from _data/linkedin_library.yml> (empty when the audience is none)
  facebook.md           the caption of the Facebook album post (every post)
  facebook-cards.yml    the 1 to 3 Facebook picture cards (tools/make_facebook_cards.py draws them in GitHub Actions)
  linkedin-page.md      the post for the LearningClarity LinkedIn page       (only when linkedin_audience is not none)
  linkedin-personal.md  the post for Maher's personal LinkedIn profile        (only when linkedin_audience is not none)

linkedin-article.md is only written when the post goes on LinkedIn. The script checks everything and exits with
code 1 on any problem. Picture copies sized for LinkedIn and Facebook are made in GitHub Actions.
"""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://blog.learningclarity.ai"
POSTS = {
    "linkedin-page.md": ("LearningClarity LinkedIn page", 3000),
    "linkedin-personal.md": ("Maher's personal LinkedIn profile", 3000),
    "facebook.md": ("LearningClarity Facebook Page", 3000),
}
LINKEDIN_FILES = ("linkedin-page.md", "linkedin-personal.md")
AUDIENCES = ("young-professional", "seasoned-professional", "parent")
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


def readme(fm, url, folder, linkedin, cards):
    hero = fm["hero_image"]["src"]
    ref = fm["ref"]
    lines = [
        f"# Social drafts: {fm['title']}", "",
        f"Blog post: {url}", "",
        "The LinkedIn page post and the Facebook album are posted automatically through Buffer (AGENT.md step 9b).", "",
    ]
    if not linkedin:
        lines += ["This post is not for LinkedIn (its audience is not professionals or parents), so there is no "
                  "LinkedIn article or LinkedIn post.", ""]
    else:
        lines += _linkedin_readme(fm, hero, folder)
    lines += ["## Facebook album", "",
              (folder / "facebook.md").read_text(encoding="utf-8").strip(), "", "Cards (1080 x 1350):", ""]
    for i, c in enumerate(cards, 1):
        lines.append(f"- Card {i}: [{ref}-fb-{i}.jpg]({SITE}/assets/img/posts/{ref}-fb-{i}.jpg): {c.get('headline')}")
    lines += ["", "Pictures appear a few minutes after the image workflow has run.", ""]
    return "\n".join(lines)


def _linkedin_readme(fm, hero, folder):
    lines = [
        "## 1. LinkedIn article (LearningClarity page and personal profile)", "",
        "LinkedIn does not allow articles to be published automatically, so publish it by hand: "
        "Write article (from the page's admin view for the LearningClarity page, or from your profile), then:", "",
        f"1. **Cover picture** (1920 x 1080, 16:9 JPEG, as LinkedIn recommends): [{Path(jpg(hero, '-linkedin')).name}]({jpg(hero, '-linkedin')})",
        f"2. **Title**: {fm['title']}",
        "3. **Body**: open [linkedin-article.md](linkedin-article.md), copy the rendered text and paste it under the title. "
        "Where a picture appears, upload the JPEG listed below at that place and paste its caption.",
        "4. Publish once on the LearningClarity page and once on your profile (or publish on one and share it from the other).", "",
        "Pictures, in order:", "",
    ]
    for i, s in enumerate(fm.get("scenes") or [], 1):
        lines.append(f"- Scene {i}: [{Path(jpg(s['src'])).name}]({jpg(s['src'])}): *{s['caption']}*")
    lines += ["", "## 2. LinkedIn posts", "",
              f"Feed picture (1200 x 627, 1.91:1 JPEG): [{Path(jpg(hero, '-feed')).name}]({jpg(hero, '-feed')})", ""]
    for name in LINKEDIN_FILES:
        lines += [f"### {POSTS[name][0]}", "", (folder / name).read_text(encoding="utf-8").strip(), ""]
    lines.append("The page post goes out automatically; post the personal one by hand.")
    lines.append("")
    return lines


def check_text(folder, name, url):
    where, limit = POSTS[name]
    path = folder / name
    if not path.exists():
        return [f"{name} is missing (the post for the {where})"]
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
    if "fictional" not in text.lower():
        problems.append(f"{name}: say that the people in the story are fictional")
    return problems


def check_meta(folder):
    """meta.yml decides whether the post goes on LinkedIn (AGENT.md step 8b)."""
    path = folder / "meta.yml"
    if not path.exists():
        return None, None, ["meta.yml is missing (linkedin_audience and linkedin_idea)"]
    meta = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    audience, idea = meta.get("linkedin_audience"), meta.get("linkedin_idea")
    problems = []
    if audience not in AUDIENCES + ("none",):
        return None, None, [f"meta.yml: linkedin_audience must be one of {', '.join(AUDIENCES)} or none"]
    if audience == "none":
        if idea:
            problems.append("meta.yml: leave linkedin_idea empty when linkedin_audience is none")
        for name in LINKEDIN_FILES:
            if (folder / name).exists():
                problems.append(f"{name}: delete it; this post is not for LinkedIn (linkedin_audience: none)")
        return False, meta, problems
    lib = yaml.safe_load((ROOT / "_data" / "linkedin_library.yml").read_text(encoding="utf-8")) or {}
    ideas = {i.get("id"): i for i in lib.get("ideas") or []}
    if idea not in ideas:
        problems.append(f"meta.yml: linkedin_idea {idea!r} is not an idea in _data/linkedin_library.yml")
    elif ideas[idea].get("audience") != audience:
        problems.append(f"meta.yml: idea {idea!r} is for {ideas[idea].get('audience')}, not {audience}")
    else:
        for other in (ROOT / "_social").glob("*/meta.yml"):
            if other.parent != folder:
                o = yaml.safe_load(other.read_text(encoding="utf-8")) or {}
                if o.get("linkedin_idea") == idea:
                    problems.append(f"meta.yml: idea {idea!r} was already used by _social/{other.parent.name}/")
    return True, meta, problems


def check_cards(folder, fm):
    path = folder / "facebook-cards.yml"
    if not path.exists():
        return [], ["facebook-cards.yml is missing (the Facebook picture cards)"]
    cards = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("cards") or []
    problems = []
    if not 1 <= len(cards) <= 3:
        problems.append(f"facebook-cards.yml: {len(cards)} cards (1 to 3; 3 is the default album)")
    n_scenes = len(fm.get("scenes") or [])
    for i, c in enumerate(cards, 1):
        art = str(c.get("art") or "hero")
        m = re.fullmatch(r"scene-(\d+)", art)
        if art != "hero" and not (m and 1 <= int(m.group(1)) <= n_scenes):
            problems.append(f"card {i}: art must be hero or scene-1 to scene-{n_scenes}")
        for key, limit in CARD_LIMITS.items():
            if key == "headline" and not c.get(key):
                problems.append(f"card {i}: headline is missing")
            if len(str(c.get(key) or "")) > limit:
                problems.append(f"card {i}: {key} is {len(str(c.get(key)))} characters ({limit} max)")
        points = c.get("points") or []
        if len(points) > MAX_POINTS or any(len(str(p)) > POINT_LIMIT for p in points):
            problems.append(f"card {i}: up to {MAX_POINTS} points of {POINT_LIMIT} characters or fewer")
        if not c.get("alt"):
            problems.append(f"card {i}: alt (the picture description) is missing")
        text = " ".join(str(x) for x in [c.get("kicker"), c.get("headline")] + list(points))
        if re.search(r"(?i)\bAI study app\b", text):
            problems.append(f'card {i}: say "study platform", not "AI study app"')
    return cards, problems


def main(name):
    path = ROOT / "_posts" / "en" / name
    if not path.exists():
        sys.exit(f"{path.relative_to(ROOT)} not found")
    fm, body = load(path)
    m = re.match(r"(\d{4})-(\d{2})-\d{2}-(.+)\.md$", name)
    url = f"{SITE}/en/{m.group(1)}/{m.group(2)}/{m.group(3)}/"
    folder = ROOT / "_social" / fm["ref"]
    folder.mkdir(parents=True, exist_ok=True)
    linkedin, _meta, problems = check_meta(folder)
    problems += check_text(folder, "facebook.md", url)
    cards, card_problems = check_cards(folder, fm)
    problems += card_problems
    article_path = folder / "linkedin-article.md"
    if linkedin:
        for f in LINKEDIN_FILES:
            problems += check_text(folder, f, url)
        article_path.write_text(article(fm, body, url), encoding="utf-8")
    elif article_path.exists():
        article_path.unlink()
    if problems:
        print("Problems:\n- " + "\n- ".join(problems))
        return 1
    (folder / "README.md").write_text(readme(fm, url, folder, linkedin, cards), encoding="utf-8")
    where = "LinkedIn and Facebook" if linkedin else "Facebook only"
    print(f"OK: social drafts for {name} are in _social/{fm['ref']}/ ({where})")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(Path(sys.argv[1]).name))
