import tempfile
import unittest
from pathlib import Path
from editorial import audience_plan, validate, TERMS, AUDIENCES, read_post, ROOT
from verify_live_post import check_page
import json
import yaml

class EditorialTests(unittest.TestCase):
    def test_rotation(self):
        self.assertEqual(audience_plan([]), "homeschooling")
        self.assertEqual(audience_plan([("new", {"audience":"homeschooling"})]), "high-school")
        docs = [(str(i), {"audience": a}) for i,a in enumerate(AUDIENCES)]
        self.assertEqual(audience_plan(docs), "homeschooling")

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for lang in ("en","ar","es","fr","de"):
            d = self.root / "_posts" / lang
            d.mkdir(parents=True)
            (d / "2026-12-01-old-guide.md").write_text("---\naudience: adult-professionals\nintent_key: adult-study-guide\n---\nold")
        self.name = "2026-12-26-new-guide.md"
        self.help = "https://www.learningclarity.ai/help/credits/"
        self.posts = {}
        for lang in ("en","ar","es","fr","de"):
            fm = {"audience":"homeschooling","editorial_format":"guide","intent_key":"homeschool-practice-review","ref":"new-guide","date":"2026-12-26 10:00:00 +0200","keywords":["AI study app","review","homeschool","quiz"],"faq":[{"q":"How?"},{"q":"When?"}],"verified_sources":[{"url":TERMS,"checked_on":"2026-12-26","claim":"age"},{"url":self.help,"checked_on":"2026-12-26","claim":"trial"}]}
            body = f"[previous](/"+lang+"/2026/12/old-guide/) [terms]("+TERMS+") [help]("+self.help+")"
            self.posts[lang] = fm, body
    def tearDown(self): self.tmp.cleanup()
    def errors(self, verify=lambda u: True):
        return validate(self.name,self.posts,self.root,verify,today="2026-12-26")
    def test_valid(self):
        self.assertEqual(self.errors(),[])
    def test_dead_link(self):
        self.assertTrue(any("not publicly verified" in e for e in self.errors(lambda u: u != self.help)))
    def test_stale_source(self):
        self.posts["ar"][0]["verified_sources"][0]["checked_on"]="2026-12-25"
        self.assertTrue(any("today" in e for e in self.errors()))
    def test_duplicate_intent(self):
        for fm, _ in self.posts.values(): fm["intent_key"]="adult-study-guide"
        self.assertTrue(any("already used" in e for e in self.errors()))
    def test_missing_localized_link(self):
        fm,b = self.posts["de"]; self.posts["de"]=fm,b.replace("/de/","/en/")
        self.assertTrue(any("cross-language" in e for e in self.errors()))
    def test_wrong_landing_locale(self):
        fm,b=self.posts["ar"];self.posts["ar"]=fm,b+" [landing](https://www.learningclarity.ai/for/homeschooling/)"
        self.assertTrue(any("wrong locale" in e for e in self.errors()))
    def test_wrong_rotation(self):
        for fm,_ in self.posts.values(): fm["audience"]="university"
        self.assertTrue(any("next audience" in e for e in self.errors()))
    def test_professional_rotation_and_safety(self):
        self.assertEqual(len(AUDIENCES), 8)
        for target in ("career-advancement", "workplace-ai"):
            docs = [(str(i), {"audience": a}) for i,a in enumerate(AUDIENCES) if a != target]
            self.assertEqual(audience_plan(docs), target)
            for lang in self.posts:
                for i,a in enumerate(AUDIENCES):
                    if a == target: continue
                    (self.root / "_posts" / lang / f"2026-11-{i+1:02}-prior-{a}.md").write_text(f"---\naudience: {a}\n---\nprior")
                fm,_=self.posts[lang]
                fm["audience"]=target
                fm["professional_skill"]="evaluate-ai-summaries" if target=="workplace-ai" else "stakeholder-communication"
                fm["workplace_data"]="synthetic-public-only"
            self.assertEqual(self.errors(),[])
            fm,b = self.posts["en"]
            wrong = "ai-skills-at-work" if target == "career-advancement" else "young-professionals"
            self.posts["en"] = fm,b+f" [wrong](https://www.learningclarity.ai/for/{wrong}/)"
            self.assertTrue(any("does not match professional audience" in e for e in self.errors()))
            self.posts["en"] = fm,b
            self.posts["ar"][0]["workplace_data"]="unrestricted"
            self.assertTrue(any("workplace_data" in e for e in self.errors()))
            self.posts["ar"][0]["workplace_data"]="synthetic-public-only"
            self.posts["en"][0]["professional_skill"]="generic"
            self.assertTrue(any("professional_skill" in e for e in self.errors()))
            for lang in self.posts:
                for path in (self.root / "_posts" / lang).glob("2026-11-*-prior-*.md"): path.unlink()
    def test_corrected_localized_upload_claims(self):
        stale = {
            "en": ("can't be uploaded directly", "YouTube links aren't supported", "scanned PDF without a text layer"),
            "ar": ("لا يمكن رفع مستندات Word", "لا يدعم ملفات الفيديو وروابط YouTube", "بلا طبقة نصية"),
            "es": ("no se pueden subir directamente", "No admite video ni enlaces de YouTube", "sin capa de texto"),
            "fr": ("ne peuvent pas être importés directement", "Vidéos et liens YouTube non pris en charge", "sans couche de texte"),
            "de": ("lassen sich nicht direkt hochladen", "Keine Videos und keine YouTube-Links", "ohne Textebene"),
        }
        for lang, phrases in stale.items():
            fm, body = read_post(ROOT / "_posts" / lang / "2026-10-23-study-your-own-pdfs-with-ai.md")
            self.assertTrue(all(word in body for word in (".docx", ".pptx", "https://www.learningclarity.ai/help/own-notes/", "https://www.learningclarity.ai/help/create-topic/", "2", "60")))
            self.assertTrue(str(fm["last_modified_at"]).startswith("2026-12-26"))
            faq, faq_body = read_post(ROOT / "_posts" / lang / "2026-10-23-learningclarity-ai-study-app-faq.md")
            self.assertTrue(str(faq["last_modified_at"]).startswith("2026-12-26"))
            for phrase in phrases:
                self.assertNotIn(phrase, str(fm["ad"]) + body + str(faq["faq"]) + faq_body)
            self.assertTrue(any("https://www.learningclarity.ai/help/own-notes/" in item.get("a","") for item in faq["faq"]))
    def test_rendered_page_check(self):
        url="https://blog.learningclarity.ai/en/2026/12/new-guide/"
        expected={"en":url,"ar":url.replace("/en/","/ar/")}
        fm={"title":"A guide","date":"2026-12-26","hero_image":{"src":"/assets/img/posts/new-cinematic.webp"},"faq":[{"q":"How?"}]}
        schema=[{"@type":"BlogPosting","url":url,"headline":fm["title"],"dateModified":"2026-12-26"},{"@type":"FAQPage","mainEntity":[{}]}]
        html=f'<h1>A guide</h1><link rel="canonical" href="{url}"><link rel="alternate" hreflang="en" href="{url}"><link rel="alternate" hreflang="ar" href="{expected["ar"]}"><script type="application/ld+json">{json.dumps(schema)}</script><img src="/assets/img/posts/new-cinematic.webp">'
        self.assertEqual(check_page(html,url,fm,expected),[])
        self.assertIn("hreflang",check_page(html.replace('hreflang="ar"','hreflang="fr"'),url,fm,expected))
        self.assertIn("not rendered: /assets/img/posts/new-cinematic.webp",check_page(html.replace("<img","<div"),url,fm,expected))

if __name__=="__main__": unittest.main()
