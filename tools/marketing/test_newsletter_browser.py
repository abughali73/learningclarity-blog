"""Actual rendered local Jekyll pages, all external requests mocked or blocked."""
from playwright.sync_api import sync_playwright
import json
BASE="http://127.0.0.1:8766"
TOKEN="5ed4a5ad-f72d-4b94-940d-e709dc792dd8"
with sync_playwright() as p:
    browser=p.chromium.launch()
    counts=[]
    for lang in ["en","ar","de","es","fr"]:
        sub="" if lang=="en" else lang+"/"
        for width in ([390,1440] if lang in ["en","ar"] else [390]):
            page=browser.new_page(viewport={"width":width,"height":900})
            captured=[]
            def route(r):
                url=r.request.url
                if url.startswith(BASE):
                    r.continue_();return
                name=url.split("/")[-1].split("?")[0]
                if name in ("blog-subscribe","blog-preferences","blog-institutional-inquiry"):
                    if r.request.method=="OPTIONS":
                        r.fulfill(status=204,headers={"Access-Control-Allow-Origin":"*","Access-Control-Allow-Methods":"POST, OPTIONS","Access-Control-Allow-Headers":"content-type"});return
                    body=r.request.post_data_json
                    captured.append((name,body))
                    response={"ok":True}
                    if name=="blog-preferences":
                        response["interest"]="parents" if body["action"]=="read" else body["interest"]
                    r.fulfill(status=200, content_type="application/json",body=json.dumps(response),headers={"Access-Control-Allow-Origin":"*"})
                    return
                r.abort()
            page.route("**/*",route)
            def overflow():
                size=page.evaluate("({scroll:document.documentElement.scrollWidth,client:document.documentElement.clientWidth})")
                assert size["scroll"]<=size["client"]+1,(lang,width,page.url,size)
            page.goto(BASE+"/"+sub,wait_until="domcontentloaded")
            assert page.locator("form.subscribe-form").count()==1
            assert page.locator('a[href="/'+sub+'institutions/"]').count()>=1
            assert page.locator("#subscribe-interest option").count()==9
            page.locator("#subscribe-email").fill("fiction@example.invalid")
            page.locator("#subscribe-interest").select_option("parents")
            page.locator("form.subscribe-form button").click()
            assert not captured
            page.locator('form.subscribe-form input[name="eligible"]').check()
            with page.expect_response(lambda x:"blog-subscribe" in x.url and x.request.method=="POST"): page.locator("form.subscribe-form button").click()
            assert captured[-1][0]=="blog-subscribe" and captured[-1][1]["interest"]=="parents" and captured[-1][1]["newsletter_version"]==2 and captured[-1][1]["eligible"] is True
            overflow()
            page.goto(BASE+"/"+sub+"preferences/#t="+TOKEN,wait_until="domcontentloaded")
            assert "#" not in page.url
            n=len(captured)
            assert page.locator('meta[name="robots"]').get_attribute("content")=="noindex,nofollow"
            assert page.locator("#pref-form").is_hidden()
            assert len(captured)==n
            with page.expect_response(lambda x:"blog-preferences" in x.url and x.request.method=="POST"):page.locator("#pref-load").click()
            assert captured[-1][1]=={"action":"read","token":TOKEN}
            page.locator("#pref-interest").select_option("career-advancement")
            with page.expect_response(lambda x:"blog-preferences" in x.url and x.request.method=="POST"):page.locator("#pref-form button").click()
            assert captured[-1][1]=={"action":"save","token":TOKEN,"interest":"career-advancement"}
            overflow()
            page.goto(BASE+"/"+sub+"institutions/?utm_source=linkedin",wait_until="domcontentloaded")
            assert page.locator("form.subscribe-form").count()==0
            assert page.locator('a[href="https://org.learningclarity.ai/signup"]').count()>=1
            f=page.locator("#institutional-form")
            f.locator('input[name="email"]').fill("fiction@example.invalid")
            f.locator('input[name="organization_name"]').fill("Synthetic School")
            for key,value in {"organization_type":"school","role":"educator","size_range":"11-50","objective":"pilot"}.items():f.locator(f"select[name='{key}']").select_option(value)
            n=len(captured);f.locator("button").click();assert len(captured)==n
            f.locator('input[name="adult_confirmed"]').check();f.locator('input[name="consent"]').check()
            with page.expect_response(lambda x:"blog-institutional-inquiry" in x.url and x.request.method=="POST"):f.locator("button").click()
            assert captured[-1][0]=="blog-institutional-inquiry"
            assert captured[-1][1]["source"]=="linkedin" and captured[-1][1]["lang"]==lang and captured[-1][1]["consent"] is True
            overflow()
            counts.append((lang,width,len(captured)));page.close()
    browser.close()
print("PASS all locale/preference/inquiry/subscribe browser routes; mocks only:",counts)
