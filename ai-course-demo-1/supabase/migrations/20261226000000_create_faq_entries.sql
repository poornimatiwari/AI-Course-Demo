-- Sahaay demo: FAQ table with public read-only access to published rows.
-- All data is fictional.

create table public.faq_entries (
  id           uuid primary key default gen_random_uuid(),
  question     text not null,
  answer       text not null,
  is_published boolean not null default false,
  created_at   timestamptz not null default now()
);

-- Turn on Row Level Security: with no policy, nobody can touch the rows.
alter table public.faq_entries enable row level security;

-- Only allow reading (SELECT) at the permission level for visitors.
revoke all on public.faq_entries from anon, authenticated;
grant select on public.faq_entries to anon, authenticated;

-- Public visitors may read published rows only.
create policy "Public can read published FAQs"
  on public.faq_entries
  for select
  to anon, authenticated
  using (is_published = true);

-- No insert/update/delete policies are created, so those are denied.

insert into public.faq_entries (question, answer, is_published) values
  ('How do I track my order?',
   'Open "My Orders" and tap the demo order #DEMO-1001 to see a pretend tracking timeline.',
   true),
  ('How do I return an item?',
   'In this demo, returns are accepted within 30 days. Pick the item and choose "Start return".',
   true),
  ('Can I change my delivery address?',
   'Yes, before an order ships. Go to "My Orders", select it, and edit the sample address.',
   true);
