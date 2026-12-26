-- Run against a disposable Postgres service ONLY. Fictional fixture.
\set ON_ERROR_STOP on
create role anon nologin;
create role authenticated nologin;
create role service_role nologin bypassrls;
create table public.blog_subscribers (
  id uuid primary key default gen_random_uuid(), email text unique not null,
  lang text not null default 'en', status text not null default 'pending',
  verify_token uuid default gen_random_uuid(), verify_sent_at timestamptz,
  unsubscribe_token uuid not null default gen_random_uuid(),
  signup_source text, signup_ip_hash text, created_at timestamptz not null default now(),
  verified_at timestamptz, unsubscribed_at timestamptz, updated_at timestamptz not null default now()
);
alter table public.blog_subscribers enable row level security;
grant select,insert,update,delete on public.blog_subscribers to service_role,anon,authenticated;
insert into public.blog_subscribers(email,status) values ('existing@example.invalid','active');
\i supabase/migrations/20261226183800_blog_newsletter_preferences.sql
\i supabase/migrations/20261226184108_blog_institutional_inquiries.sql
do $$
begin
  if not exists(select 1 from public.blog_subscribers where email='existing@example.invalid' and status='active' and interest is null and preferences_token is not null)
    then raise exception 'existing consent not preserved'; end if;
  if has_table_privilege('anon','public.blog_subscribers','select') or has_table_privilege('authenticated','public.blog_subscribers','select')
    or has_table_privilege('anon','public.blog_institutional_inquiries','insert')
    or has_table_privilege('authenticated','public.blog_institutional_inquiries','select')
    or has_function_privilege('anon','public.blog_insert_institutional_inquiry(jsonb,text)','execute')
    or has_function_privilege('authenticated','public.blog_insert_institutional_inquiry(jsonb,text)','execute')
    then raise exception 'public data exposure'; end if;
  if not has_function_privilege('service_role','public.blog_insert_institutional_inquiry(jsonb,text)','execute')
    then raise exception 'service role cannot process inquiry'; end if;
end $$;
set role service_role;
do $$
declare b jsonb := '{"email":"fiction@example.invalid","organization_name":"Example School","organization_type":"school","role":"educator","size_range":"11-50","objective":"pilot","lang":"en","source":"partner"}';
  ip text:=repeat('a',32);
begin
  if public.blog_insert_institutional_inquiry(b,ip)<>'ok' then raise exception 'valid inquiry'; end if;
  if public.blog_insert_institutional_inquiry(b,ip)<>'ok' then raise exception 'duplicate should return generic success'; end if;
  if (select count(*) from public.blog_institutional_inquiries)<>1 then raise exception 'duplicate lead'; end if;
  if exists(select 1 from public.blog_institutional_inquiries where email_verified or status<>'new')
    then raise exception 'false verification/qualification'; end if;
  perform public.blog_insert_institutional_inquiry(jsonb_set(b,'{email}','"second@example.invalid"'),ip);
  perform public.blog_insert_institutional_inquiry(jsonb_set(b,'{email}','"third@example.invalid"'),ip);
  if public.blog_insert_institutional_inquiry(jsonb_set(b,'{email}','"fourth@example.invalid"'),ip)<>'rate'
    then raise exception 'per-IP cap not enforced'; end if;
  if (select count(*) from public.blog_institutional_inquiries)<>3 then raise exception 'incorrect cap'; end if;
  begin
    update public.blog_subscribers set interest='invalid';
    raise exception 'invalid interest accepted';
  exception when check_violation then null; end;
end $$;
reset role;
select 'PASS: existing opt-ins, constraints, service-only privileges, idempotent and capped leads' result;
