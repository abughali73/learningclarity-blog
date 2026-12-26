-- Narrow additive newsletter update. The default preserves all existing opt-ins.
-- No new public API privileges or subscriber exports.
begin;
alter table public.blog_subscribers
  add column interest text,
  add column preferences_token uuid not null default gen_random_uuid();
alter table public.blog_subscribers
  add constraint blog_subscribers_interest_check check
    (interest is null or interest in (
      'homeschooling','high-school','career-advancement','parents',
      'private-tutors','workplace-ai','university','adult-professionals'
    )),
  add constraint blog_subscribers_preferences_token_key unique(preferences_token);
alter table public.blog_subscribers enable row level security;
revoke all on table public.blog_subscribers from public, anon, authenticated;
comment on column public.blog_subscribers.interest is
  'Optional subscriber-selected newsletter topic; null preserves existing all-article subscription.';
comment on column public.blog_subscribers.preferences_token is
  'Separate opaque bearer for active subscriber preference read/change only; service-role access.';
commit;
