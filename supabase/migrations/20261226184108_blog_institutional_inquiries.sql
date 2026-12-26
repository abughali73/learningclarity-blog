-- Private, opt-in institutional inquiry inbox. No outbound email, auto-subscription,
-- financial transaction, or organization creation is triggered by an inquiry.
begin;
create table public.blog_institutional_inquiries (
  id uuid primary key default gen_random_uuid(),
  email text not null check (char_length(email) between 3 and 254 and email = lower(email)),
  organization_name text not null check (char_length(organization_name) between 2 and 120),
  organization_type text not null check (organization_type in ('school','homeschool_group','tutoring_business','university','training_company','corporate','other')),
  role text not null check (role in ('owner','educator','training_manager','administrator','other')),
  size_range text not null check (size_range in ('1-10','11-50','51-250','251+','not_sure')),
  objective text not null check (objective in ('pilot','tutoring','staff_training','learning_assessment','other')),
  lang text not null check (lang in ('en','ar','de','es','fr')),
  source text not null check (source in ('newsletter','linkedin','youtube','partner','direct_or_unknown')),
  consent_at timestamptz not null default now(),
  created_at timestamptz not null default now(),
  status text not null default 'new' check (status in ('new','reviewed','qualified','closed')),
  email_verified boolean not null default false,
  dedupe_day date not null default (now() at time zone 'utc')::date,
  ip_hash text check (ip_hash is null or char_length(ip_hash) = 32),
  unique(email, dedupe_day)
);
alter table public.blog_institutional_inquiries enable row level security;
revoke all on public.blog_institutional_inquiries from public, anon, authenticated;
grant select, insert, update, delete on public.blog_institutional_inquiries to service_role;
create index blog_institutional_inquiries_created_idx on public.blog_institutional_inquiries(created_at);
create index blog_institutional_inquiries_ip_created_idx on public.blog_institutional_inquiries(ip_hash, created_at);
comment on table public.blog_institutional_inquiries is 'Opt-in institutional callback requests, unverified address until human review; not newsletter subscriptions.';
-- Serialize admission so simultaneous public requests cannot evade caps.
-- The function is invoker-rights, service-role executable only.
create function public.blog_insert_institutional_inquiry(p_inquiry jsonb, p_ip_hash text)
returns text language plpgsql security invoker set search_path = pg_catalog, public as $$
declare
  today date := (now() at time zone 'utc')::date;
begin
  perform pg_advisory_xact_lock(hashtext('blog-inquiry:' || today::text));
  if exists(select 1 from public.blog_institutional_inquiries
    where email = p_inquiry->>'email' and dedupe_day=today) then
    return 'ok';
  end if;
  if (select count(*) from public.blog_institutional_inquiries where dedupe_day=today) >= 100 then
    return 'rate';
  end if;
  if p_ip_hash is not null and
     (select count(*) from public.blog_institutional_inquiries
        where ip_hash=p_ip_hash and created_at>now()-interval '1 hour') >= 3 then
    return 'rate';
  end if;
  insert into public.blog_institutional_inquiries
    (email,organization_name,organization_type,role,size_range,objective,lang,source,dedupe_day,ip_hash)
  values (p_inquiry->>'email',p_inquiry->>'organization_name',p_inquiry->>'organization_type',
    p_inquiry->>'role',p_inquiry->>'size_range',p_inquiry->>'objective',p_inquiry->>'lang',
    p_inquiry->>'source',today,p_ip_hash)
  on conflict(email,dedupe_day) do nothing;
  return 'ok';
end $$;
revoke all on function public.blog_insert_institutional_inquiry(jsonb,text) from public, anon, authenticated;
grant execute on function public.blog_insert_institutional_inquiry(jsonb,text) to service_role;
commit;
