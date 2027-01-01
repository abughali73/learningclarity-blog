#!/usr/bin/env python3
"""Produce review-only, native-blog marketing drafts. No API or external sends."""
import sys, json, argparse, pathlib, urllib.parse, re
import yaml
BASE="https://blog.learningclarity.ai"
ROOT=pathlib.Path(__file__).resolve().parents[2]
DATA=json.loads(pathlib.Path(__file__).with_name("campaigns.json").read_text())
def url_for(path):
    date=path.name[:10]
    slug=path.name[11:-3]
    return f"{BASE}/en/{date[:4]}/{date[5:7]}/{slug}/"
def link(url,slug,source,medium):
    return url+"?"+urllib.parse.urlencode({"utm_source":source,"utm_medium":medium,"utm_campaign":"lc_blog","utm_content":slug})
def read_post(ref):
    paths=list((ROOT/"_posts/en").glob(f"*-{ref}.md"))
    if len(paths)!=1: raise ValueError(f"Expected exactly one published English post: {ref}")
    path=paths[0]
    _,front,_=path.read_text().split("---",2)
    meta=yaml.safe_load(front)
    if meta.get("ref")!=ref or meta.get("audience")!=DATA[ref]["audience"]: raise ValueError(f"Mismatch {ref}")
    return meta,url_for(path)
def render(ref, institutional=False):
    c=DATA[ref]; m,u=read_post(ref)
    institution=(BASE+"/institutions/?utm_source=partner&utm_medium=referral&utm_campaign=lc_blog&utm_content="+ref
                 if institutional else "https://www.learningclarity.ai/help/business/create-organization/")
    title=m["title"]; description=m["description"]
    body=f"""## {title}
Audience: {c['audience']} | Intended partner category: {c['partner']}
Canonical source: {u}

### Newsletter edition — draft for existing opt-in list only
Subject: {title}

{c['hook']}

{c['resource']} Read the article and try the example yourself. It uses fictional or approved learning material, not anyone's private data.

Read the practical guide: {link(u,ref,'learningclarity_newsletter','email')}

### LinkedIn — draft; approval required before posting
{c['hook']}

Try this: {c['resource']}

Learning Clarity is a study platform that helps learners practice concepts and check understanding. Real work, learning decisions and outcomes remain learner- or employer-controlled.

Read the guide: {link(u,ref,'linkedin','organic_social')}

### Short video creative — brief only, not generated
First 3 seconds: {c['hook']}
"""
    body+="\n".join(f"- {x}" for x in c["video"])
    body+=f"""

CTA: Read the complete practical guide: {link(u,ref,'youtube','organic_video')}

### Partner outreach — personalized email draft, no recipients selected or contacted
Subject: Free practical learning resource for your community

Hello [verified contact name],

I thought your work with {c['partner']} might make this new practical resource useful to your community: {title}.

{description}

It is free to read and the learning example can be tried without sharing private student or workplace material.

{link(u,ref,'partner','referral')}

If relevant to your audience, we would be glad to discuss a small, scoped Learning Clarity pilot and how your educators or training team could use their own approved materials.

Organization information: {institution}

Kind regards,
Dr Maher Abu Ghali
IntelliSYS / Learning Clarity

Review before sending: verify role and relationship; personalize the opening; do not contact minors or scraped private addresses; explain why this is relevant; only send through approved channels to verified contacts. No implied endorsement, institutional outcome, credential recognition or guaranteed performance.
"""
    return body
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--article",choices=list(DATA));p.add_argument("--institutional-live",action="store_true",help="Use inquiry page only after independently verifying public deployment.")
    a=p.parse_args(); print("# Review-only distribution kit\n\nNo publishing, mail, video generation, or provider API calls.\n")
    for ref in ([a.article] if a.article else DATA): print(render(ref,a.institutional_live))
if __name__=="__main__": main()
