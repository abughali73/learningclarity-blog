# Blog email subscription (Supabase Edge Functions)

Deployed to the **Learning_Clarity_Production** Supabase project (`xlkexogyodwnblladuvj`), all with `verify_jwt = false`.
Jekyll ignores this folder (`exclude:` in `_config.yml`).

| Function | Called by | Does |
|---|---|---|
| `blog-subscribe` | the subscribe box on every blog page | stores a pending subscriber and emails a confirmation link (double opt-in) |
| `blog-verify` | the link in the confirmation email | activates the subscriber, redirects to `/<lang>/subscribed/` |
| `blog-unsubscribe` | the form on `/<lang>/unsubscribe/?t=…` (linked from every new-post email) | unsubscribes, saves the reason in `blog_unsubscribe_feedback` and appends it to `unsubscribe_feedback.csv` (private Storage bucket `blog-feedback`) |
| `blog-notify` | the database job `blog-notify-subscribers__every_15m` (pg_cron, at :07, :22, :37 and :52), header `x-notify-secret` | emails active subscribers about new posts listed in `/subscribe-feed.json`, in their language |

Mail goes through Microsoft Graph (`/users/learningclarity.ai@intellisys.sk/sendMail`) with the same Graph app and
project secrets as the LearningClarity app's GRAPHMAIL setup: `MS_TENANT_ID`, `MS_CLIENT_ID`, `MS_CLIENT_SECRET`,
`MS_SENDER_EMAIL`. Outside mailboxes (Gmail, Yahoo) only accept it once intellisys.sk's SPF, DKIM and DMARC pass
(Tutor_Me `Resources/Reports/GRAPHMAIL_Production_Configuration.md`, section 1).

Tables (RLS on, no policies; only the functions' service role reads them): `blog_subscribers`, `blog_notified_posts`,
`blog_post_deliveries`, `blog_unsubscribe_feedback`, `blog_settings` (`notify_secret`, which the
pg_cron job reads directly, so the secret never leaves the database).

Deploy a function: `supabase functions deploy blog-notify --project-ref xlkexogyodwnblladuvj --no-verify-jwt`
(each function imports `../_shared/blog.ts`).

Send a test new-post email (only the sender mailbox is accepted), from the SQL editor:
`select net.http_post(url:='https://xlkexogyodwnblladuvj.supabase.co/functions/v1/blog-notify', body:='{"test_to":"learningclarity.ai@intellisys.sk","lang":"en"}'::jsonb, headers:=jsonb_build_object('content-type','application/json','x-notify-secret',(select value from blog_settings where key='notify_secret')));`

## Newsletter topic choices and private institutional inquiries (proposed release)

Apply the two additive migrations in order to a disposable test database first; the existing subscriber consent remains
all posts (interest is NULL). The private inquiry table does not subscribe anyone or create an organization. No new
public table grants. The anonymous Edge functions use the server-side service role, strict origin, input allowlists
and an atomic database rate cap for inquiries. New inquiry email addresses are **unverified**, never automatically
classified as qualified. Only review in an approved role-protected internal workflow.

**Coordinated production order, only after approval:** apply the exact approved migrations first; deploy
`blog-preferences` and `blog-institutional-inquiry` with the same project `--no-verify-jwt` pattern and deploy the
updated `blog-subscribe` and `blog-notify` (each includes shared helpers). Verify code/version and read-only database
privileges/schema without creating an actual subscriber, real inquiry or sending an email. Only then merge/deploy the
native website form, preference page, privacy notices and feed audience field. Roll back the website before the functions
if needed; retain additive data for user preferences until a separately approved migration. Existing cron and all
social workers are unchanged. The existing notifier uses language + selected interest; all-topic subscriber semantics,
double opt-in, unsubscribe and delivery idempotency remain. Missing/unrecognized audience sends only to all-topic
subscribers. New signup supports old cached form requests for backward compatibility; new form requires explicit
versioned eligibility confirmation and validated preference. Active subscribers cannot be overwritten by an unauthenticated
resubscription request. New emails include a dedicated token link for topic preferences; read is non-mutating, save
is an explicit POST; token fragment is removed before any network request. No subscriber identifier in article UTM links.
The inquiry form requires adult status and callback-only consent; no newsletter opt-in or automatic reply.
Review retention and honor deletion requests via authorized internal support. Do not expose the inquiry table to public
or authenticated data APIs. Do not activate or test live sends as part of this deployment.
