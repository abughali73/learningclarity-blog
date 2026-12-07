# Blog agent instructions

These are the instructions for the scheduled task that publishes a new post on blog.learningclarity.ai every two days. The site is Jekyll on GitHub Pages: pushing to `main` publishes.

Every post is published in **five languages**: English (`en`), Arabic (`ar`), Spanish (`es`), French (`fr`) and German (`de`). The languages are listed under `languages:` in `_config.yml`. Each language has its own folder (`_posts/<code>/`), home page (`/`, `/ar/`, `/es/`, `/fr/`, `/de/`), author page and feed (`/feed/<code>.xml`). All five files of a post share the same file name and the same `ref`; the layouts use the `ref` to cross-reference the languages automatically (the header language menu, the "Also available in" links under the title, `hreflang` tags, and `workTranslation`/`translationOfWork` in the schema). Never publish a post in fewer than five languages.

## Brand

- **Logo:** the LearningClarity logo is the navy-and-gold "brain of two speech bubbles" (navy bubble with text lines,
  gold bubble with "AI"). The master files are `assets/img/brand/lc-logo.svg` and `assets/img/brand/lc-logo.png`
  (transparent). Never draw, describe or recreate the logo in an image prompt or in a post; AI images never contain
  logos. Brand colours (the same as the web app at www.learningclarity.ai and the blog theme): navy `#1D3B8B`
  (deep navy `#12265C`), gold `#E9A92B`, slate text `#1E293B`. When an `ad.color` is picked, `purple` now shows
  gold and `pink` shows teal; `blue` is the navy brand colour.
- **Channel banner:** `assets/img/og-default.png` (1200 x 630) is the blog's channel banner and the default share
  image for every page without its own picture, for example the home, search and What's new pages. It carries the
  logo. It is made only by the "Generate channel banner" workflow (`tools/generate_brand_banner.py`): the artwork comes
  from the OpenAI image model (the same model as the post images), and the logo and words are drawn on top from the
  master file. Never edit, replace or regenerate it in a run; to change it, Maher runs that workflow.

## Each run

0. **Scheduled queue first.** If any post in `_posts/en/` has a `date:` later than now (the owner's scheduled posts, published one a day by `.github/workflows/publish-scheduled.yml`), do not write a post in this run: stop and report that scheduled posts are queued until the latest of those dates. Resume normal runs once no post in `_posts/en/` is dated in the future.

1. **Pick the capability.** Read `_data/capabilities.yml`. Look at the `capability:` field of every file in `_posts/en/`. Skip capabilities marked `hold: true`, and ignore posts whose `capability:` is not in the file (such as `faq`). Choose the capability used least often; break ties by the one used longest ago, then by the order in the file. Never feature the same capability as the two most recent posts.
2. **Pick a story from the library, and follow the story guide.** Read `STORY_GUIDE.md` (what makes our stories engaging, and the honesty rules) and `_data/story_library.yml`. Take the first entry under `ideas:` with `status: idea` whose `capability` matches the capability from step 1 and whose `id` is not already used by any post's `story:` field (`grep -rh "^story:" _posts/en`). If there is none, pick any unused `status: idea` entry whose capability was not featured in the two most recent posts, and use its capability instead. Never write `flagged` or `scheduled` ideas, and keep clear of every angle listed under `covered:`. Write the post from the idea's audience, challenge, hook, features, outline, takeaway and call to action, in your own words, and set `story: <id>` in the front matter of all five files. Change the character name if it is already used. Only if no unused idea exists, write an original story that follows the guide.
2b. **Tell it as a story.** Look at the titles of earlier posts on that capability so the angle is new. By default, write the post as a short story about one fictional learner (a student before an exam, a parent helping a child, a teacher, a professional starting a new job, a team lead training staff): a real situation with something at stake, a few moments over days or a week, a setback, and an ending where the learning pays off. Weave the product into the story as things the character does (for example tapping Simplify when a term is confusing, or turning a subtopic into a podcast for the train), not as a feature list; show the featured capability in depth and 2 to 4 related capabilities along the way. Write for individual learners, parents and teachers, and training teams in Europe and English-speaking markets.
   - **Character.** Give the character a first name not used in any earlier post: check the names in earlier posts and in their `scenes` prompts (`grep -ohE "[A-Z][a-z]+, a (fictional|[0-9])" -r _posts/en | sort -u` lists most of them; also read the recent posts). Vary age, background and situation from the last few posts. Say once in the body that the person is fictional, and set `ad.footnote` to say so too.
3. **Write the English post** at `_posts/en/YYYY-MM-DD-<slug>.md`, using the current Cairo date. The slug is short, in English, lowercase and hyphenated, and not used by any earlier post. Set `date:` in the front matter to the current Cairo time minus 5 minutes, with Cairo's current UTC offset. Get both from `TZ=Africa/Cairo date -d '-5 min' '+%Y-%m-%d %H:%M:%S %z'`, because the offset changes with daylight saving. Jekyll skips future-dated posts, so the date must not be later than now.
   - 550 to 800 words, plain and friendly, short paragraphs, 3 to 6 `##` sections (for a story, one per moment, for example "Sunday: ..."), and a short closing line that invites the reader to start. No title heading in the body; the layout shows the title. Don't add app-store links or QR codes; the layout shows them at the end of every page.
   - **Name and wording.** Call the product "LearningClarity" and describe it as an AI-powered study platform (for example "the LearningClarity study platform"), never as an "AI study app". In other languages use the same idea: منصة Learning Clarity للدراسة, plataforma de estudio, plateforme d'étude, Lernplattform.
   - Every product claim must come from that capability's `facts` (or another capability's facts). Never invent features, numbers, prices, testimonials, statistics or study results.
4. **Write the Arabic post** at `_posts/ar/` with the same file name. Write it in natural Modern Standard Arabic; don't translate word for word. Keep the product name "LearningClarity" and the feature names in English the first time they appear, with an Arabic explanation (for example "وضع الشرح (Explain Mode)"). Use the same Arabic feature names as earlier Arabic posts (for example وضع الاختبار القصير (Quiz Mode), وضع الامتحان (Exam Mode)). Use Western digits.
4b. **Write the Spanish, French and German posts** at `_posts/es/`, `_posts/fr/` and `_posts/de/`, again with the same file name. Write each one natively for readers in Spain and Latin America, France, Belgium and Switzerland, and Germany, Austria and Switzerland; don't translate word for word. Keep "LearningClarity" and the feature names in English the first time they appear, followed by a short explanation in brackets (for example "Explain Mode (modo explicación)", "Explain Mode (mode explication)", "Explain Mode (Erklärmodus)"). Use the polite form in German (Sie) and French (vous), and "tú" in Spanish. Use correct typography: French puts a space before `:`, `?` and `!` and uses « guillemets »; German uses „Anführungszeichen“. Every claim must still come from `_data/capabilities.yml`.
5. **Front matter.** All five files use the same `ref` (the slug), `capability`, `ad.color`, `ad.items[].icon`, `hero_image` `src` and `prompt`, and `scenes` `src` and `prompt`. Use the `ad` block shape exactly as below. Write all text in that post's own language. Use exactly 4 `items`, each with 2 short `bullets` of under 60 characters. Choose `color` from blue, purple, pink or orange, and use a different one from the last post. Choose each `icon` from: upload, pencil, hierarchy, route, bulb, diagram, question, check, headphones, mic, people, bell, clipboard, chat, clock, award, globe, translate, swap, mail, user-plus, chart, gift, list, dollar, share, flame, star, device, layers, target.

```yaml
---
title: "Under 70 characters"
description: "One sentence, under 160 characters"
date: 2026-10-22 09:00:00 +0300   # from the command in step 3
lang: en            # ar for the Arabic file
ref: same-slug-in-both-files
capability: explain-mode
image: /assets/img/posts/<slug>-cinematic.webp   # always the hero_image src (step 7)
keywords: ["AI study tutor", "step-by-step explanations", "learn at your own pace"]
tags: [LearningClarity, LearningClarityAI, ExplainMode, AITutor, StudyTips, OnlineLearning, EdTech, AIinEducation, Students, LifelongLearning]
ad:
  color: purple
  eyebrow: "Explain Mode"
  headline: "An AI tutor that explains"
  highlight: "step by step"      # the gradient part, the end of the headline
  subtitle: "One short sentence."
  items:
    - icon: bulb
      title: "Simplify or go deeper"
      bullets: ["First bullet", "Second bullet"]
  footnote: "Lena is a fictional learner."   # name the fictional character; add any required note
hero_image:                      # required AI illustration, generated after you push (see step 5b)
  src: /assets/img/posts/<slug>-cinematic.webp    # same src in all five language files
  alt: "Describe the picture in this post's language"
  prompt: "In English: what to draw. A scene, not a diagram. No text, logos or real people."
scenes:                          # required: 4 to 7 in-post scene images, generated after you push (see step 5b)
  - src: /assets/img/posts/<slug>-scene-1.webp  # same src and prompt in all five language files
    alt: "Describe the picture in this post's language"
    caption: "A short caption in this post's language"
    prompt: "In English: one story moment, staged like a film shot. No text, logos or real people."
faq:                             # 2 or 3 short questions a reader would search for
  - q: "A question in this post's language?"
    a: "A 1 to 3 sentence answer that uses only facts from capabilities.yml."
---
```

   The author (Dr. Maher Abu Ghali) is set automatically for every post; do not add an `author:` field. Set the `image:` field as described in step 7. Look at `_posts/en/2026-10-27-online-learning-certificate-journey.md` for a complete example of a story post with its hero image and scenes.

5a. **How the post is listed.** The home pages and the search pages (`/search/`, `/ar/search/` and so on) list every post as a card: the hero picture on the left, then `ad.eyebrow` as a small coloured label, the `title`, the `description` and the date. So keep `ad.eyebrow` short (36 characters or fewer, a feature or theme name such as "Exam Mode" or "From sign-up to certificate"), and write the `description` as a one-sentence reason to read that makes sense on its own. The search box searches the title, description, keywords, hashtags, FAQ and full text, so use the words a reader would actually type.

5b. **Images (required): bright, inspirational and tech-savvy, and plenty of them.** Every post is visual. It has one `hero_image` (shown at the top, and used as the preview image) and 4 to 7 `scenes` (shown inside the post). All of them are generated with OpenAI's image model (the model behind ChatGPT image generation) in a bright, inspirational, tech-savvy photorealistic style: light-filled modern spaces, blue accent light, and glowing holographic panels of abstract learning visuals around the learner. You cannot call the image API from your sandbox, and you must never draw, render or commit images yourself. After you push, a GitHub Actions workflow (`.github/workflows/generate-images.yml`) generates every missing picture and commits it; each picture appears once its file exists.
   - Every image `src` ends in `.webp`. The workflow saves each picture as AVIF (the lightest format) with a WebP fallback, in two sizes (1280 and 640 pixels wide, so pages load fast) and the hero also as a JPEG for social-media previews; the layouts pick the right file automatically.
   - Use the same `src` and `prompt` for each image in all five language files, so one image serves every language. Write `alt` and `caption` in each post's own language. Name scene files `<slug>-scene-1.webp`, `<slug>-scene-2.webp` and so on.
   - Place each scene in the body with `{% include scene.html n=1 %}` (n is its position in `scenes:`), on its own line, usually right after a `##` heading or between paragraphs, so a picture appears every few paragraphs. Put the includes at the same places in all five languages.
   - Write every `prompt` in English as a shot description for a film: who (a fictional person, age, clothing), the exact moment and action, the place, the time of day and the light (for example golden hour through a window, a cool blue train interior at dawn), the mood, and the framing (wide, mid-shot, close-up, over-the-shoulder, eye level or low angle). Vary the framing and light across the scenes, keep the same character consistent (repeat their description in every prompt) and make each scene a different moment. The workflow adds the house style (bright, optimistic, tech-savvy, often with a floating holographic panel of abstract learning visuals), so don't describe the art style; favour well-lit settings and moments where the learner is engaged with their material.
   - Keep prompts safe: no text in the image, no readable screens, no logos, no real or recognisable people, nothing that looks like a screenshot of the product.

6. **SEO and hashtags.** Apply these to all five languages. Research the primary phrase separately for each language (what a Spanish, French or German learner would actually type), rather than translating the English one.
   - **Keyword:** pick one primary search phrase a learner would type, such as "AI study tutor", "how to revise for exams", or "تطبيق تعليمي بالذكاء الاصطناعي" for Arabic. Add 3 to 5 related phrases. Put them in `keywords:`, primary first, written in that post's language.
   - **Title:** 50 to 70 characters, with the primary phrase near the start.
   - **Description:** 140 to 160 characters, with the primary phrase, written as a reason to click.
   - **Slug:** 3 to 6 English words that include the primary phrase.
   - **Body:**
     - Use the primary phrase in the first 2 sentences and in at least one `##` heading.
     - Use the related phrases naturally, never stuffed.
     - Add one internal link to an earlier post in the same language (relative URL, descriptive anchor text, for example `/es/2026/10/<slug>/`) when one exists. Never link from one language to a post in another language in the body; the layout adds the cross-language links.
     - Add one link to https://www.learningclarity.ai with descriptive anchor text, not "click here".
   - **Hashtags:** add `tags:` with 10 to 15 hashtags, written without the `#` (the layout adds it), in CamelCase with no spaces. Mix these kinds:
     - brand: LearningClarity, LearningClarityAI;
     - feature: for example ExplainMode, AIPodcast;
     - topic: for example StudyTips, ExamPrep, OnlineLearning, EdTech, AIinEducation;
     - audience: for example Students, Teachers, Parents, LifelongLearning, CorporateTraining.

     Spanish, French and German posts mix hashtags in that language (written without accents where that is the common usage, for example AprendizajeOnline, ApprentissageEnLigne; German keeps umlauts, for example KünstlicheIntelligenz) with the 2 brand hashtags and 2 or 3 English ones (EdTech, AIinEducation, LifelongLearning).

     Arabic posts mix Arabic hashtags (use `_` between words, for example تعلم_ذاتي, الذكاء_الاصطناعي, نصائح_دراسية, التعليم_الإلكتروني) with the 2 brand hashtags and 2 or 3 English ones. Use only real, commonly used hashtags. Never repeat a hashtag within one post.
7. **Preview image.** Set `image:` in the front matter of all five files to the `hero_image.src`, so search results and social shares use the illustration. Do not run `tools/render_previews.py` and do not create infographic PNGs; that script is retired.
8. **Check before publishing.** Run `python3 tools/check_post.py YYYY-MM-DD-<slug>.md`. It checks all five files against these rules (YAML parses, titles and descriptions, tags, the `ad` block, the FAQ, the date, the hero image and scenes, that every scene is included once, that shared values match across languages, and that nothing under `assets/img/` changed). Fix every problem it lists and run it again until it prints OK. Quote strings that contain a colon or a quote.
8b. **Social media is not part of the blog run.** LinkedIn, Facebook and the Reels are written and posted by their own scheduled tasks (see "Social media" below). Do not write anything in `_social/` during a blog run. Keep every hero prompt's subject near the centre of the frame, because the social tasks crop the hero for LinkedIn and the Facebook cards.
9. **Publish.** Commit the five post files (and nothing in `assets/img/` or `_social/`) to `main` with the message `post: <slug>`, then push. Never edit the layouts, includes, CSS, `_config.yml` (including the AdSense settings), `_data/`, `CNAME`, `tools/`, `.github/`, the search pages (`search.html` and `<code>/search.html`), `ads.txt`, `llms.txt`, `robots.txt`, the language home, author and privacy pages (`privacy/` and `<code>/privacy/`), or this file during a scheduled run. Never add ad code to a post; ads are placed by the layouts.
10. **Report.** End with the post title, the character, the five live URLs: `https://blog.learningclarity.ai/<code>/YYYY/MM/<slug>/` for `en`, `ar`, `es`, `fr` and `de`, and the character. GitHub Pages takes about a minute to update; the images appear after the image workflow finishes, a few minutes later.

## Social media

Three scheduled tasks post through the Buffer connector, and a fourth turns blog posts into videos ("Videos" below) (organization "My organization"; channels from `list_channels`: the LinkedIn page "Learning Clarity", the Facebook page "Learning Clarity", the Instagram account "learningclarity.ai" and, once Maher connects it, a TikTok account). Each task follows the section below that names it. Every product claim comes from `_data/capabilities.yml`; never invent features, numbers, prices, results or testimonials; never say "AI study app"; when a text names people from a blog story, say they are fictional. All texts are in English, plain text (no Markdown headings; short paragraphs and "•" bullets are fine), 300 to 3,000 characters, open with a concrete hook and carry 3 to 6 hashtags at the end. A social task may edit only `_social/` and, for LinkedIn, append ideas to `_data/linkedin_library.yml`; it never touches the posts, layouts, tools, workflows or any other file. Commit with the author "LearningClarity Blog Agent" <maher.abughali@intellisys.sk>; if the push is rejected because main moved, fetch, rebase and push again (up to 3 times). Post each item exactly once: before `create_post`, check with `list_posts` that it is not already there, and never repeat a call that may have gone through. If Buffer is missing or refuses, stop and report it; never retry endlessly.

### LinkedIn: one post a day on the LearningClarity page

LinkedIn is only for three audiences: `young-professional` (early-career people learning new skills to move ahead: a new role, a promotion, a change of field), `seasoned-professional` (experienced people and business owners keeping their skills current and following new developments in their field) and `parent` (parents supporting their children's learning affordably while following their progress: Supervision reports, the free first week and the real plan prices, never invented tutoring costs or savings).
1. Pick the idea: in `_data/linkedin_library.yml`, the first idea not yet used by a folder in `_social/linkedin/` (folders are named `YYYY-MM-DD-<idea-id>`), taking the audiences in turn (not the same audience as the last LinkedIn post when another one has an unused idea). If fewer than 5 unused ideas remain, first append 6 new ideas (2 per audience) in the same format, each linked by `blog_ref` to the existing blog post that fits best, with new angles that do not repeat earlier ones.
2. Choose the blog post to link: the idea's `blog_ref`, or else the English post (any date) that best shows the idea's capabilities to that audience. Write `_social/linkedin/<today>-<idea-id>/meta.yml` with `blog_ref: YYYY-MM-DD-<slug>`.
3. Write `linkedin-page.md` (the LearningClarity voice, "we"; ends on the career or parenting point and the idea's call to action, then the blog post URL) and `linkedin-personal.md` (Maher's first-person voice as the founder, a different hook, never invented personal anecdotes). In both, the opening paragraph (everything before the first blank line) is the hook in 140 to 230 characters, because LinkedIn shows only about the first three lines before "...more" and always places the picture below the text; never open with a one-line sentence followed by a blank line. Run `python3 tools/make_social_drafts.py linkedin <today>-<idea-id>` until it prints OK (it also writes the optional LinkedIn article from the blog post and README.md). Commit "linkedin: <idea-id>" and push.
4. `create_post` to the LinkedIn channel: text = `linkedin-page.md` unchanged, one image asset `https://blog.learningclarity.ai/assets/img/posts/<blog-slug>-cinematic-feed.jpg` (the linked post's hero feed picture) with the English hero alt as `altText`, `schedulingType: automatic`, `mode: shareNow`. Never post to Maher's personal profile or as a LinkedIn article; those stay in README.md for him.

### Facebook: two posts a day on the LearningClarity page

Facebook does not retell the blog story: each post takes the idea behind one blog post and explains the use case and its value for an ordinary reader, as an album of picture cards. Every blog post is eligible (students, parents, professionals, teachers). Each slot posts **two albums about the same blog post: one in English and one in Arabic** (Maher, 29 Nov 2026), so 4 posts a day in total.
1. Pick the blog post: the newest English post that has never been on Facebook (not listed in `_social/facebook-log.yml`); if every post has been, the post whose last Facebook appearance is oldest, if that was at least 60 days ago (write new cards and a new caption with a different angle); otherwise stop and report that there is nothing to post.
2. Write `_social/<ref>/facebook-cards.yml`: 3 cards by default (the situation, how LearningClarity helps, what the person gets), or 1 card when the message is one simple idea:
   ```yaml
   cards:
     - art: hero                 # hero, or scene-N: the post picture used as the card artwork
       kicker: "The situation"   # 30 characters or fewer
       headline: "Great at your craft. Lost in your own numbers?"   # 70 characters or fewer
       points: ["Receipts piling up", "Questions that feel too basic to ask"]   # 0 to 3, 45 characters or fewer each
       alt: "What the card shows, including its words"
   ```
   and `_social/<ref>/facebook.md`, the album caption: friendly and short, ending with the English post URL. Then write the Arabic album natively (not word for word) in `_social/<ref>/facebook-cards-ar.yml` (the same number of cards with the same `art`, kicker, headline, points and alt in natural Modern Standard Arabic, Western digits, feature names in English the first time with the Arabic name as on the Arabic blog, for example وضع الاختبار القصير (Quiz Mode)) and `_social/<ref>/facebook-ar.md` (ending with the Arabic post URL `https://blog.learningclarity.ai/ar/YYYY/MM/<slug>/`, saying the people are fictional, with Arabic hashtags such as تعلم_ذاتي plus #LearningClarity). Run `python3 tools/make_social_drafts.py facebook YYYY-MM-DD-<slug>.md` until it prints OK. Commit "facebook: <ref>" and push.
3. The image workflow draws the cards (`tools/make_facebook_cards.py`, 1080 x 1350) as `/assets/img/posts/<ref>-fb-<n>.jpg` and the Arabic ones, right to left, as `/assets/img/posts/<ref>-fb-ar-<n>.jpg`. Wait for them: every minute for up to 20 minutes, run `git fetch -q origin main` and check that the cards were redrawn after your commit: `c=$(git log -1 --format=%H origin/main -- assets/img/posts/<ref>-fb-ar-1.jpg)` is not empty and `git merge-base --is-ancestor <your facebook commit> "$c"` succeeds.
4. `create_post` to the Facebook channel twice: the English album (text = `facebook.md` unchanged, the card images `https://blog.learningclarity.ai/assets/img/posts/<ref>-fb-<n>.jpg` in order, each with its card `alt` as `altText`), then the Arabic album (text = `facebook-ar.md`, images `<ref>-fb-ar-<n>.jpg`, Arabic alts); each with `metadata.facebook.type: post`, `schedulingType: automatic`, `mode: shareNow`. If the cards are not there after 20 minutes, post each caption with `metadata.facebook.linkAttachment` = its post URL (English or Arabic) instead.
5. Append `- {date: YYYY-MM-DD, slot: morning|evening, ref: <ref>, en: <buffer id>, ar: <buffer id>}` to `_social/facebook-log.yml`, commit "facebook log: <ref>" and push.

### Videos: every blog post becomes a main video and two shorts (Maher, 7 Dec 2026)

The blog posts are the main source of video ideas. The scheduled task "LearningClarity videos from blog posts" hands each new post to LC Video Director (the `lc-video-director` plugin), which makes one 16:9 main video under 70 seconds and two 9:16 shorts of 10 to 15 seconds from it. No app screens or screen captures anywhere: app features come only through dialogue and actors using laptops and phones without breaking the drama, and device screens are never readable. The LearningClarity logo badge is on every frame from first to last (top-right): a white rounded rectangle with the logo, "Learning" in the logo's blue and "Clarity" in the logo's yellow. Every script's dialogue makes clear, in one way or another, that the student or professional decided to use LearningClarity to solve their problem. Every video ends with the usual CTA end card.
- **Which posts:** every English post in `_posts/en/` dated 2026-12-08 or later that has no entry in `_social/videos.yml`, oldest first. Older posts only when Maher adds them to the log with `status: queued`.
- **One at a time:** never start a post while another entry is `in-production`.
- **No human approval (Maher, 7 Dec 2026):** LC Video Director's room of ten experts (the viewer, scriptwriter, camera, sound FX, visual FX, lighting, the director who manages the room, social media marketing, a social media and training psychologist, and a cynic; the plugin's `references/the-room.md`) plans the whole cut in eight rounds, starting from the published post, each round answering every criticism of the round before, and then gives the final go or no-go. Production makes the final room decision; nobody else approves.
- **Delivery after the room's final go:** both shorts (`LC_<ref>_short1_9x16.mp4` and `LC_<ref>_short2_9x16.mp4`), each with a caption file of the same name ending in `.txt`, go to the Drive folder "Ready to post (Reels)" (`1GTbzAxzWtsvRPX91dWrUM-btxQlT4iQ0`), where the Reels task picks them up. The main video (`LC_<ref>_main_16x9.mp4`) goes to the Drive folder "Videos" (`1hq07ufcwbJfJVpGESx26HKx-h2rolqTI`), never to the Reels folder. The main video and both shorts are uploaded to the Learning Clarity YouTube channel as Private; Maher makes them public.
- **Log:** `_social/videos.yml`, one entry per post: `- {ref, post_date, status, session, updated, credits, main_drive_id, short1_drive_id, short2_drive_id, youtube_main, youtube_short1, youtube_short2, note}`. Add `room_round` (1 to 8) and `room_verdict` (go or no-go, with the scores). Statuses: `queued`, `in-production`, `delivered`, `rejected-by-room` (with the room's reasons in `note`), `skipped` (with a `note`), `failed` (with a `note`). Update the entry, commit "videos: <ref> <status>" and push at every status change. Only `_social/videos.yml` may change.

### Reels: Instagram, Facebook and TikTok, whenever LC Video Director makes a short

The Reels task checks the Drive folder every few hours and posts each new short as a Reel on Instagram and on the Facebook page, and as a video on TikTok (Maher, 7 Dec 2026).
- **Source:** the Google Drive folder "Ready to post (Reels)" (`https://drive.google.com/drive/folders/1GTbzAxzWtsvRPX91dWrUM-btxQlT4iQ0`, inside Videos). It is shared "anyone with the link can view", so every file in it has a public download link. Maher (or LC Video Director) puts each finished short there as an `.mp4` (9:16, 90 seconds or shorter) with a caption file of the same name ending in `.txt`.
- **Which videos:** only `.mp4` files in that folder that have a `.txt` caption and are not yet listed in `_social/reels-posted.yml`. Never post videos from any other Drive folder.
- **Posting:** the video URL is `https://drive.usercontent.google.com/download?id=<FILE_ID>&export=download&confirm=t`. From the caption file write two captions: Instagram (no links; end with "Link in bio" and 3 to 8 hashtags) and Facebook (may end with https://www.learningclarity.ai). Buffer `create_post` to the Instagram channel (`metadata.instagram.type: reel`, `shouldShareToFeed: true`) and to the Facebook channel (`metadata.facebook.type: reel`), `schedulingType: automatic`, `mode: shareNow`, one new short per run so they are spaced out. Then add the file to `_social/reels-posted.yml` (`- {file_id, name, posted: YYYY-MM-DD, instagram: <buffer post id>, facebook: <buffer post id>, tiktok: <buffer post id>}`), commit with the message `reels: <name>` and push.
- **TikTok:** only when `list_channels` shows a connected channel with `service: tiktok` (Buffer's plan allowed 3 channels, all in use on 7 Dec 2026, so Maher has to upgrade the plan or free a slot and connect TikTok in Buffer). Until then, skip TikTok silently, post Instagram and Facebook as above and leave `tiktok` out of the entry. Once it is connected, a run posts to TikTok as well: `create_post` to the TikTok channel with the same video URL, `metadata.tiktok.title` (the short's hook, 90 characters or fewer), text = a TikTok caption (no links; 2 to 4 sentences, then "Link in bio" and 3 to 6 hashtags), `schedulingType: automatic`, `mode: shareNow`. **Backfill:** in a run with no new short to post, take the oldest entry in `_social/reels-posted.yml` that has no `tiktok:` field, post that video to TikTok only (read its caption file again from the folder; if the .mp4 or .txt is gone, record `tiktok: skipped-missing-file`), add `tiktok: <buffer post id>` to that entry, commit with the message `reels tiktok: <name>` and push. One TikTok backfill per run, so they are spaced out.
