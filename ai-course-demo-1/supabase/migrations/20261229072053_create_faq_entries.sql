-- Sahaay demo: FAQ entries. All rows below are FICTIONAL.
-- Safe to run more than once.

create table if not exists public.faq_entries (
  id bigint generated always as identity primary key,
  question text not null unique,
  answer text not null,
  is_published boolean not null default false,
  created_at timestamptz not null default now()
);

-- Lock the table: no visitor can touch any row unless a policy allows it.
alter table public.faq_entries enable row level security;

-- Website visitors (signed out or signed in) may only read.
revoke all on table public.faq_entries from anon, authenticated;
grant select on table public.faq_entries to anon, authenticated;

-- ...and only the rows marked as published.
drop policy if exists "Public can read published FAQ entries" on public.faq_entries;
create policy "Public can read published FAQ entries"
  on public.faq_entries
  for select
  to anon, authenticated
  using (is_published = true);

-- Three fictional rows. The last one is an unpublished draft, to test the policy.
insert into public.faq_entries (question, answer, is_published)
select v.question, v.answer, v.is_published
from (values
  ('What are your support hours?',
   'Our pretend support team answers from 9 am to 6 pm, Monday to Saturday.',
   true),
  ('How do I return an item?',
   'In this demo, returns are free within 30 days of delivery.',
   true),
  ('Is there a festival sale coming?',
   'Draft: a made-up sale announcement that visitors should not see yet.',
   false)
) as v (question, answer, is_published)
-- Skip any question that is already in the table.
where not exists (
  select 1 from public.faq_entries e where e.question = v.question
);
