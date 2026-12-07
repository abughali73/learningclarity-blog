"""Build linkedin-article.html: the linked blog post laid out as a LinkedIn article, ready to copy block by block.

Called by tools/make_social_drafts.py (linkedin). The page follows the blog post's own structure (label, title,
description, byline, hero picture, body with its headings and scene pictures and captions, FAQ, hashtags, author box,
link back to the blog). LinkedIn's article editor has no tables or fold-out FAQ, so tables become one bullet per row
and each FAQ question becomes a bold line with its answer. The pictures are embedded in the page (artifact pages
cannot load pictures from other sites); each has "Copy picture", and each text block between pictures has "Copy text",
so the article is assembled in LinkedIn by going down the page once.
"""
import base64
import html
import re
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://blog.learningclarity.ai"
EDIT = "https://github.com/abughali73/learningclarity-blog/edit/main/_social/linkedin/{folder}/meta.yml"


def _jpg_path(src, suffix=""):
    rel = re.sub(r"\.webp$", f"{suffix}.jpg", src)
    return rel, ROOT / rel.lstrip("/")


def _picture(src, alt, suffix=""):
    rel, path = _jpg_path(src, suffix)
    url = SITE + rel
    if path.exists():
        data = "data:image/jpeg;base64," + base64.b64encode(path.read_bytes()).decode()
    else:
        data = ""  # not generated yet: the page shows the alt text and the link instead
    return {"url": url, "data": data, "alt": alt}


def _rows_to_list(lines):
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in lines]
    header = rows[0]
    body = [r for r in rows[1:] if not all(re.fullmatch(r":?-{3,}:?", c) for c in r)]
    return ["", *[f"- **{r[0]}**: " + "; ".join(f"{h}: {c}" for h, c in zip(header[1:], r[1:]) if c) + "." for r in body], ""]


def _segments(fm, body):
    """The body as a list of ('text', markdown) and ('picture', dict) in reading order."""
    scenes = fm.get("scenes") or []
    segs, buf, table = [], [], []

    def flush_table():
        if table:
            buf.extend(_rows_to_list(table))
            table.clear()

    def flush_text():
        flush_table()
        text = "\n".join(buf).strip()
        if text:
            segs.append(("text", text))
        buf.clear()

    for line in body.strip("\n").split("\n"):
        if line.lstrip().startswith("|"):
            table.append(line)
            continue
        flush_table()
        m = re.fullmatch(r"\s*\{% include scene\.html n=(\d+) %\}\s*", line)
        if m:
            n = int(m.group(1))
            if 1 <= n <= len(scenes):
                flush_text()
                s = scenes[n - 1]
                pic = _picture(s["src"], s.get("alt", ""))
                pic["caption"] = s.get("caption", "")
                segs.append(("picture", pic))
            continue
        if re.search(r"\{%|<iframe|<figure", line):
            continue  # Liquid tags and embeds do not exist on LinkedIn
        buf.append(re.sub(r"\]\((/[^)]*)\)", lambda m: f"]({SITE}{m.group(1)})", line))
    flush_text()
    return segs


def _md(text):
    out = markdown.markdown(text, extensions=["sane_lists"])
    return out.replace("<a href=", '<a target="_blank" rel="noopener" href=')


def build(fm, body, url, folder, date_label, author=None, post_cutoff="17:47"):
    esc = html.escape
    hero = _picture(fm["hero_image"]["src"], fm["hero_image"].get("alt", ""), "-linkedin")
    blocks, n_text, n_pic = [], 0, 0

    def pic_block(p, label, caption=""):
        nonlocal n_pic
        n_pic += 1
        img = (f'<img src="{p["data"]}" alt="{esc(p["alt"])}" data-copy-img>' if p["data"]
               else f'<p class="missing">Picture not generated yet: {esc(p["alt"])}</p>')
        cap = f"<figcaption>{esc(caption)}</figcaption>" if caption else ""
        return (f'<figure class="blk pic" id="pic-{n_pic}"><div class="tools"><span class="tag">{label}</span>'
                f'<button type="button" data-act="img">Copy picture</button>'
                f'<a href="{esc(p["url"])}" target="_blank" rel="noopener">Open full size</a></div>{img}{cap}</figure>')

    def text_block(inner, label="Text"):
        nonlocal n_text
        n_text += 1
        return (f'<section class="blk txt" id="text-{n_text}"><div class="tools"><span class="tag">{label} {n_text}</span>'
                f'<button type="button" data-act="text">Copy text</button></div><div class="copy">{inner}</div></section>')

    # Header, as on the blog: label, title (LinkedIn's title field), description and byline open the body.
    eyebrow = (fm.get("ad") or {}).get("eyebrow")
    blocks.append(pic_block(hero, "Cover picture"))
    blocks.append(f'<section class="blk txt title" id="title"><div class="tools"><span class="tag">Title field</span>'
                  f'<button type="button" data-act="text">Copy title</button></div>'
                  f'<div class="copy"><h1>{esc(fm["title"])}</h1></div></section>')
    intro = []
    if eyebrow:
        intro.append(f"<p><strong>{esc(eyebrow)}</strong></p>")
    intro.append(f"<p><em>{esc(fm['description'])}</em></p>")
    if author:
        intro.append(f"<p>By {esc(author)} · first published on the LearningClarity blog</p>")
    segs = _segments(fm, body)
    first_text = True
    for kind, val in segs:
        if kind == "picture":
            blocks.append(pic_block(val, f"Picture {n_pic}", val.get("caption", "")))
        else:
            inner = _md(val)
            if first_text:
                inner, first_text = "".join(intro) + inner, False
            blocks.append(text_block(inner))
    # Closing: FAQ, hashtags, author box and the link back, in the blog's order.
    tail = []
    if fm.get("faq"):
        tail.append("<h2>" + esc(fm.get("faq_heading") or "Frequently asked questions") + "</h2>")
        for f in fm["faq"]:
            tail.append(f"<p><strong>{esc(f['q'])}</strong></p>" + _md(f["a"]))
    if fm.get("tags"):
        tail.append("<p>" + " ".join("#" + esc(str(t).replace(" ", "").lstrip("#")) for t in fm["tags"]) + "</p>")
    if author:
        tail.append(f"<p><strong>About the author</strong><br>{esc(author)}</p>")
    tail.append(f'<p><em>Originally published on the <a href="{esc(url)}">LearningClarity blog</a>.</em></p>')
    blocks.append(text_block("".join(tail), "Closing"))

    edit = EDIT.format(folder=folder)
    return TEMPLATE.format(
        title=f"LinkedIn Article {esc(date_label)}", post_title=esc(fm["title"]), blog=esc(url), edit=esc(edit),
        cutoff=post_cutoff, n_text=n_text, n_pic=n_pic, blocks="\n".join(blocks))


TEMPLATE = """<title>{title}</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&display=swap" rel="stylesheet">
<style>
/* VOICE work: a copy desk for one article
   IDEA LinkedIn's own article editor, so what is copied looks like what will be published
   PICTURE the article itself, cover first, each block with its copy button
   COLOUR white ground, near-black ink, LinkedIn blue #0a66c2 for actions, green for done
   TYPE Source Sans 3 throughout
   LAYOUT steps strip on top, then one 744px article column; on a phone the same column full width */
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#16191c);--ink:light-dark(#191919,#e9e9e9);--muted:light-dark(#5e5e5e,#a8a8a8);--line:light-dark(#e1e1e1,#33383d);--panel:light-dark(#f3f6f8,#1f2428);--blue:light-dark(#0a66c2,#70b5f9);--ok:light-dark(#057642,#5cc98a)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{background:var(--bg);color:var(--ink);font:17px/1.6 "Source Sans 3",system-ui,sans-serif;overflow-x:clip}}
.band{{padding-block:clamp(20px,3vw,40px);padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px))}}
.wrap{{max-width:744px;margin:0 auto}}
.desk{{background:var(--panel);border-bottom:1px solid var(--line)}}
.desk h1{{font-size:clamp(26px,4vw,34px);line-height:1.1;letter-spacing:-.02em;margin:0 0 4px}}
.desk .sub{{color:var(--muted);margin:0 0 16px}}
.steps{{margin:0;padding-left:1.3em;display:grid;gap:6px}}
.steps a{{color:var(--blue);font-weight:600}}
.note{{font-size:15px;color:var(--muted);margin:14px 0 0}}
.blk{{margin:0 0 28px}}
.tools{{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;padding:8px 0;border-top:1px solid var(--line);margin-bottom:10px;font-size:15px}}
.tag{{font-weight:600;color:var(--muted);margin-right:auto}}
button{{font:600 15px "Source Sans 3",system-ui,sans-serif;color:#fff;background:var(--blue);border:0;border-radius:999px;padding:8px 18px;min-height:40px;cursor:pointer}}
button:hover{{filter:brightness(1.1)}}button:focus-visible,a:focus-visible{{outline:2px solid var(--blue);outline-offset:3px}}
button.done{{background:var(--ok)}}button.fail{{background:#b24020}}
.tools a{{color:var(--blue);font-weight:600}}
.pic img{{display:block;width:100%;height:auto;border-radius:4px}}
figcaption{{text-align:center;color:var(--muted);font-size:15px;margin-top:8px}}
.copy h1{{font-size:clamp(30px,4.5vw,40px);line-height:1.15;letter-spacing:-.02em;margin:0}}
.copy h2{{font-size:24px;line-height:1.25;margin:1.2em 0 .4em}}
.copy p,.copy li{{overflow-wrap:anywhere}}
.copy a{{color:var(--blue)}}
.missing{{padding:24px;border:1px dashed var(--line);color:var(--muted)}}
#status{{position:fixed;left:50%;bottom:calc(16px + env(safe-area-inset-bottom,0px));transform:translateX(-50%);background:var(--ink);color:var(--bg);padding:8px 16px;border-radius:999px;font-size:15px}}
</style>

<header class="band desk"><div class="wrap">
  <h1>Today's LinkedIn article</h1>
  <p class="sub">{post_title}</p>
  <ol class="steps">
    <li>On the Learning Clarity LinkedIn page, start a new article.</li>
    <li>Cover: press <b>Copy picture</b> on the cover below and paste it into the cover slot, or use <b>Open full size</b>, save it and upload it.</li>
    <li>Title: press <b>Copy title</b> and paste it into the title field.</li>
    <li>Go down this page once: <b>Copy text</b> and paste, <b>Copy picture</b> and paste, in order ({n_text} text blocks, {n_pic} pictures in total).</li>
    <li>Publish, copy the article's address, and paste it after <code>article_url:</code> in <a href="{edit}" target="_blank" rel="noopener">meta.yml on GitHub</a> before {cutoff} Cairo time. The page post then links to your article; otherwise it links to <a href="{blog}" target="_blank" rel="noopener">the blog post</a>.</li>
  </ol>
  <p class="note">LinkedIn articles have no tables or fold-out questions, so tables appear here as one bullet per row and each FAQ question as a bold line.</p>
</div></header>

<main class="band"><div class="wrap">
{blocks}
</div></main>
<div id="status" role="status" aria-live="polite" hidden></div>

<script>
{{
const status = document.getElementById('status');
let timer = null;
const say = (msg) => {{ status.textContent = msg; status.hidden = false; clearTimeout(timer); timer = setTimeout(() => {{ status.hidden = true; }}, 2600); }};
const mark = (btn, ok, label) => {{ const old = btn.dataset.label || btn.textContent; btn.dataset.label = old; btn.textContent = ok ? 'Copied' : 'Copy failed'; btn.classList.toggle('done', ok); btn.classList.toggle('fail', !ok); say(label); }};
const toPng = (img) => new Promise((resolve, reject) => {{
  const c = document.createElement('canvas'); c.width = img.naturalWidth; c.height = img.naturalHeight;
  c.getContext('2d').drawImage(img, 0, 0); c.toBlob(b => b ? resolve(b) : reject(new Error('no image')), 'image/png');
}});
document.addEventListener('click', async (e) => {{
  const btn = e.target.closest('button[data-act]'); if (!btn) return;
  const blk = btn.closest('.blk');
  try {{
    if (btn.dataset.act === 'img') {{
      const img = blk.querySelector('img[data-copy-img]'); if (!img) throw new Error('missing');
      await navigator.clipboard.write([new ClipboardItem({{'image/png': toPng(img)}})]);
      mark(btn, true, 'Picture copied: paste it into LinkedIn');
    }} else {{
      const node = blk.querySelector('.copy');
      const htmlText = node.innerHTML, plain = node.innerText;
      await navigator.clipboard.write([new ClipboardItem({{'text/html': new Blob([htmlText], {{type: 'text/html'}}), 'text/plain': new Blob([plain], {{type: 'text/plain'}})}})]);
      mark(btn, true, 'Text copied: paste it into LinkedIn');
    }}
  }} catch (err) {{
    mark(btn, false, btn.dataset.act === 'img' ? 'Could not copy: use Open full size and upload the picture' : 'Could not copy: select the text and press Ctrl+C');
  }}
}});
}}
</script>
"""
