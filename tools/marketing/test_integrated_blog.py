#!/usr/bin/env python3
"""Verify integrated native blog output and actual local browser controls. No live requests."""
import argparse
import json
import pathlib
import re
import xml.etree.ElementTree as ET
from collections import Counter
from urllib.parse import urlsplit, parse_qs
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
import yaml

ROOT=pathlib.Path(__file__).resolve().parents[2]
LANGS=('en','ar','de','es','fr')
ORIGIN='https://blog.learningclarity.ai'
HUBS=json.loads((ROOT/'_data/growth_hubs.json').read_text())
REFS=json.loads((ROOT/'_data/growth_cta.json').read_text())['articles']
NEW_IDS={'subscribe','subscribe-title','subscribe-email','subscribe-interest','lc-blog-measurement','lc-blog-measurement-title','practice-resource','growth-blank-template','growth-copy','growth-print','institutional-form','pref-form','pref-load'}
MEAS_KEY='lc.blog.measurement.v1'
EXAMPLE_ID='11111111-1111-4111-8111-111111111111'
FEATURED={}
for l in LANGS:
 for f in (ROOT/'_posts'/l).glob('*.md'):
  m=re.match(r'^---\r?\n(.*?)\r?\n---',f.read_text(),re.S)
  if not m:continue
  meta=yaml.safe_load(m.group(1))
  ref=meta.get('ref')
  if ref in REFS:
   y,mon=f.name.split('-')[:2]
   FEATURED[l,ref]=f'/{l}/{y}/{mon}/{f.name[11:-3]}/'
assert len(FEATURED)==35

def local(l,p=''):return ('/' if l=='en' else f'/{l}/')+p
def soup(site,path):
 f=site/path.lstrip('/')/'index.html'
 assert f.is_file(),f
 return BeautifulSoup(f.read_text(),'html.parser')
def links_once(s,selector):
 vals=[x.get('href') for x in s.select(selector)]
 assert len(vals)==len(set(vals)),(selector,vals)
 return vals
def structure(s,lang,style=True,subscribe=None):
 assert s.html.get('lang')==lang
 assert s.html.get('dir')==('rtl' if lang=='ar' else 'ltr')
 assert len(s.select('link[rel=stylesheet][href*="/assets/css/newsletter.css"]'))==int(style)
 ids=Counter(x['id'] for x in s.select('[id]') if x['id'] in NEW_IDS)
 assert max(ids.values(),default=1)==1,ids
 if subscribe is not None:assert len(s.select('form.subscribe-form'))==subscribe
def canonical(s,path,alternates):
 assert len(s.select('link[rel=canonical]'))==1
 assert s.select_one('link[rel=canonical]')['href']==ORIGIN+path
 actual={x['hreflang']:x['href'] for x in s.select('head link[rel=alternate][hreflang]')}
 assert actual=={**{l:ORIGIN+p for l,p in alternates.items()},'x-default':ORIGIN+alternates['en']},(path,actual)
def asset(site,url):
 assert url.startswith('/assets/'),url
 assert (site/urlsplit(url).path.lstrip('/')).is_file(),url
def article_images(site,s,path):
 figs=s.select('figure.hero-image,figure.scene-image')
 assert len(figs)>=5,(path,len(figs))
 assert len(s.select('figure.hero-image'))==1,path
 for fig in figs:
  img=fig.select_one('img');assert img and img.get('alt','').strip(),path
  assert int(img.get('width',0))>0 and int(img.get('height',0))>0,path
  asset(site,img['src'])
  for el in fig.select('[srcset]'):
   for item in el['srcset'].split(','):asset(site,item.strip().split()[0])
def html_checks(site,enabled):
 urls={x.text for x in ET.parse(site/'sitemap.xml').iter() if x.tag.rsplit('}',1)[-1]=='loc'}
 assert not any('/preferences/' in u for u in urls)
 assert not any('learn-from-blog' in u for u in urls)
 checked=[]
 for l in LANGS:
  s=soup(site,local(l));structure(s,l,subscribe=1)
  assert len(links_once(s,'.growth-hub-links a'))==7
  for hub,h in HUBS.items():
   path=local(l,f'topics/{hub}/');s=soup(site,path);structure(s,l,subscribe=1)
   canonical(s,path,{k:local(k,f'topics/{hub}/') for k in LANGS})
   assert ORIGIN+path in urls
   assert len(links_once(s,'.growth-hub-featured .search-card a,.growth-hub-related .search-card a'))>=3
   assert s.select_one('.growth-hub-featured a[href="'+FEATURED[l,h['featured']]+'"]')
   assert len(s.select('.growth-hub-featured img'))==1
   checked.append(path)
  for ref in REFS:
   path=FEATURED[l,ref];s=soup(site,path);structure(s,l,subscribe=1)
   canonical(s,path,{k:FEATURED[k,ref] for k in LANGS})
   assert ORIGIN+path in urls and len(s.select('article.post h1'))==1
   assert len(s.select('#practice-resource'))==1 and len(s.select('#growth-blank-template'))==1
   assert len(s.select('#lc-blog-measurement'))==1
   assert s.select_one('#lc-blog-measurement')['data-enabled']==str(enabled).lower()
   assert s.select_one('#lc-blog-measurement')['data-article']==ref
   assert s.select_one('#lc-blog-measurement')['data-locale']==l
   assert s.select_one('#lc-blog-measurement').has_attr('hidden')
   article_images(site,s,path)
   links_once(s,'.continue-reading .cr-card a')
   links_once(s,'.growth-post-links a')
   cta=s.select_one('.growth-contextual-cta a.btn')['href']
   u=urlsplit(cta)
   assert u.netloc=='www.learningclarity.ai'
   if enabled:assert u.path=='/learn-from-blog' and parse_qs(u.query)=={'intent':['lc-blog-v1'],'article':[ref],'lng':[l]},cta
   else:assert u.path=='/auth/signup' and parse_qs(u.query)=={'lng':[l]},cta
   checked.append(path)
  path=local(l,'institutions/');s=soup(site,path);structure(s,l,subscribe=0)
  canonical(s,path,{k:local(k,'institutions/') for k in LANGS})
  assert ORIGIN+path in urls and len(s.select('#institutional-form'))==1
  assert len(s.select('input[name=adult_confirmed],input[name=consent]'))==2
  p=soup(site,local(l,'privacy/'));structure(p,l,subscribe=1)
  canonical(p,local(l,'privacy/'),{k:local(k,'privacy/') for k in LANGS})
  pref=soup(site,local(l,'preferences/'));structure(pref,l,subscribe=0)
  assert pref.select_one('meta[name=robots]')['content']=='noindex,nofollow'
  assert pref.select_one('meta[name=referrer]')['content']=='no-referrer'
  assert len(pref.select('#pref-form'))==1 and not pref.select('#lc-blog-measurement')
  assert not pref.select('script[src]')
 assert len(checked)==70
 print('PASS integrated HTML: 35 hubs + 35 illustrated articles, five locale institutions/preferences/privacy, exact canonicals/hreflang, sitemap, unique controls/CSS/forms and CTA', 'enabled' if enabled else 'disabled',flush=True)

def browser_checks(base,enabled,screenshots):
 with sync_playwright() as p:
  browser=p.chromium.launch()
  cases=[(l,w) for l in LANGS for w in ([390,1440] if l in ('en','ar') else [390])]
  checks=[]
  for lang,width in cases:
   page=browser.new_page(viewport={'width':width,'height':900})
   calls=[];failed=[False]
   def route(r):
    u=r.request.url
    if u.startswith(base+'/'):r.continue_();return
    if urlsplit(u).path.endswith('/blog-measure-session'):
     if r.request.method=='OPTIONS':
      r.fulfill(status=204,headers={'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'POST, OPTIONS','Access-Control-Allow-Headers':'content-type'});return
     data=r.request.post_data_json;calls.append(data)
     ok=not (failed[0] and data.get('action')=='forget')
     r.fulfill(status=200 if ok else 503,content_type='application/json',body=json.dumps({'ok':ok}),headers={'Access-Control-Allow-Origin':'*'});return
    r.abort()
   page.route('**/*',route)
   def overflow():
    if not page.evaluate('document.documentElement.scrollWidth<=document.documentElement.clientWidth+1'):
     details=page.evaluate('''()=>({width:document.documentElement.scrollWidth,client:document.documentElement.clientWidth,
     elements:[...document.querySelectorAll('h1,h2,h3,main,article,button,.growth-hub-links,.growth-contextual-cta')].filter(e=>e.scrollWidth>e.clientWidth+1||e.getBoundingClientRect().right>innerWidth+1).map(e=>({tag:e.tagName,cls:e.className,text:e.textContent.slice(0,100),width:e.clientWidth,scroll:e.scrollWidth}))})''')
     raise AssertionError((lang,width,page.url,details))
   def mark():return page.locator('#lc-blog-measurement')
   # Visit every native hub and featured article for this exact locale/viewport before opt-in.
   # In particular, long German compound headings and enabled CTA labels must wrap naturally.
   for topic in HUBS:
    page.goto(base+local(lang,f'topics/{topic}/'));overflow()
   for ref in REFS:
    page.goto(base+FEATURED[lang,ref]);overflow()
   assert not calls and page.evaluate(f'sessionStorage.getItem("{MEAS_KEY}")') is None
   hub=local(lang,'topics/homeschooling/')
   page.goto(base+hub);overflow();assert page.locator('.growth-hub-featured .search-card img').evaluate('(img)=>img.complete && img.naturalWidth>0')
   assert page.locator('form.subscribe-form').count()==1
   if screenshots and not enabled and lang in ('en','ar'):page.screenshot(path=str(screenshots/f'{lang}-{width}-hub.png'))
   path=FEATURED[lang,'homeschool-weekly-learning-portfolio']
   page.goto(base+path+'?utm_source=learningclarity_newsletter&utm_medium=email&utm_campaign=lc_blog&email=hidden%40example.invalid')
   overflow();assert page.locator('.hero-image img').evaluate('(img)=>img.complete && img.naturalWidth>0')
   assert page.locator('.practice-resource').is_visible();assert page.locator('#growth-print').is_visible()
   page.locator('.practice-resource').scroll_into_view_if_needed()
   if screenshots and not enabled and lang in ('en','ar'):page.screenshot(path=str(screenshots/f'{lang}-{width}-worksheet.png'))
   assert page.locator('form.subscribe-form').count()==1 and not calls
   assert page.evaluate(f'sessionStorage.getItem("{MEAS_KEY}")') is None
   if enabled:
    assert mark().locator('[data-prompt]').is_visible()
    mark().locator('[data-decline]').click();page.wait_for_timeout(100);assert not calls
    mark().locator('[data-change]').click()
    mark().locator('[data-allow]').click()
    page.wait_for_function(f'JSON.parse(sessionStorage.getItem("{MEAS_KEY}")).sent===true')
    assert len(calls)==1 and calls[0]['action']=='observe'
    assert set(calls[0])=={'action','session','article','locale','source','consent','version'}
    assert calls[0]['article']=='homeschool-weekly-learning-portfolio' and calls[0]['locale']==lang
    assert calls[0]['source']=='newsletter' and calls[0]['consent'] is True
    assert 'hidden@example' not in json.dumps(calls)
    page.goto(base+FEATURED[lang,'verify-ai-meeting-summaries']);page.wait_for_timeout(100);assert len(calls)==1
    failed[0]=True;mark().locator('[data-revoke]').click()
    page.wait_for_function(f'JSON.parse(sessionStorage.getItem("{MEAS_KEY}")).choice==="erase"')
    page.wait_for_timeout(200);assert calls[-1]['action']=='forget' and mark().locator('[data-revoke]').is_visible()
    failed[0]=False;mark().locator('[data-revoke]').click()
    page.wait_for_function(f'JSON.parse(sessionStorage.getItem("{MEAS_KEY}")).choice==="decline"')
    assert all(set(c)=={'action','session'} for c in calls[1:])
   else:
    assert mark().is_hidden() and not calls
    page.evaluate(f'''sessionStorage.setItem("{MEAS_KEY}",JSON.stringify({{choice:"allow",id:"{EXAMPLE_ID}",created:Date.now(),sent:false}}))''')
    page.reload();assert mark().locator('[data-revoke]').is_visible()
    assert not calls
    mark().locator('[data-revoke]').click()
    page.wait_for_function(f'JSON.parse(sessionStorage.getItem("{MEAS_KEY}")).choice==="decline"')
    assert calls==[{'action':'forget','session':EXAMPLE_ID}]
   overflow();checks.append((lang,width,len(calls)));page.close()
  page=browser.new_page()
  page.add_init_script("Object.defineProperty(navigator,'globalPrivacyControl',{value:true})")
  invoked=[]
  def gpc_route(r):
   if r.request.url.startswith(base+'/'):r.continue_()
   else:
    if '/blog-measure-session' in r.request.url:invoked.append(r.request.url)
    r.abort()
  page.route('**/*',gpc_route)
  page.goto(base+FEATURED['en',REFS[0]]);assert page.locator('#lc-blog-measurement').is_hidden()
  assert not invoked and page.evaluate(f'sessionStorage.getItem("{MEAS_KEY}")') is None
  browser.close()
 print('PASS integrated browser: local/mocked collection', 'enabled' if enabled else 'disabled (erase only)',checks, 'all 98 locale/viewport hub + article route layouts; GPC denied',flush=True)

def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('--site',type=pathlib.Path,required=True);parser.add_argument('--base',required=True)
 parser.add_argument('--enabled',action='store_true');parser.add_argument('--screenshots',type=pathlib.Path)
 a=parser.parse_args()
 if a.screenshots:a.screenshots.mkdir(parents=True,exist_ok=True)
 html_checks(a.site,a.enabled);browser_checks(a.base,a.enabled,a.screenshots)
if __name__=='__main__':main()
