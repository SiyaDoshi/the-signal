-- The Signal v2: story structure, edition sections, reader preferences, momentum, feedback.
-- Idempotent: safe to run more than once.
begin;

alter table public.stories add column if not exists who_affects jsonb not null default '[]';
alter table public.stories add column if not exists trust jsonb not null default '{}';
alter table public.stories add column if not exists interests text[] not null default '{}';
alter table public.stories add column if not exists event_id text not null default '';
create index if not exists stories_event_idx on public.stories(event_id) where event_id <> '';

alter table public.editions add column if not exists sections jsonb not null default '{}';
alter table public.editions add column if not exists day_line text not null default '';
alter table public.editions add column if not exists career_signal text not null default '';
alter table public.editions add column if not exists log jsonb not null default '{}';

alter table public.subscribers add column if not exists role text not null default '';
alter table public.subscribers add column if not exists field text not null default '';
alter table public.subscribers add column if not exists interests text[] not null default '{}';
alter table public.subscribers add column if not exists waitlist boolean not null default false;
alter table public.subscribers drop constraint if exists subscribers_frequency_check;
alter table public.subscribers add constraint subscribers_frequency_check check (frequency in ('daily','weekly','both'));

-- First time each feed item was seen; used to measure momentum. Pruned after 4 days.
create table if not exists public.observed_items (
  id text primary key,
  first_seen timestamptz not null default now()
);

-- One-click "was this useful" from emails. Voter is a hash, never an email address.
create table if not exists public.feedback (
  edition_id text not null,
  voter text not null,
  useful boolean not null,
  created_at timestamptz not null default now(),
  primary key (edition_id, voter)
);

-- Daily cap for "Ask about this story" so the free model quota can't be drained.
create table if not exists public.ask_usage (
  day date primary key,
  count integer not null default 0
);

alter table public.observed_items enable row level security;
alter table public.feedback enable row level security;
alter table public.ask_usage enable row level security;
revoke all on public.observed_items, public.feedback, public.ask_usage from anon, authenticated;
grant select, insert, update, delete on public.observed_items, public.feedback, public.ask_usage to service_role;

drop function if exists public.match_stories(extensions.vector, integer);
create or replace function public.match_stories(query_embedding extensions.vector(384), match_count integer default 3)
returns table(id text, headline text, summary text, published_at timestamptz, event_id text, similarity double precision)
language sql stable security invoker set search_path = public, extensions
as $$
 select s.id, s.headline, s.summary, s.published_at, s.event_id, 1 - (s.embedding <=> query_embedding)
 from public.stories s
 where s.embedding is not null and not s.demo and s.published_at > now() - interval '30 days'
 order by s.embedding <=> query_embedding limit least(greatest(match_count, 1), 10);
$$;
revoke all on function public.match_stories(extensions.vector, integer) from public, anon, authenticated;
grant execute on function public.match_stories(extensions.vector, integer) to service_role;

-- Atomic counter for the Ask cap.
create or replace function public.bump_ask_usage(cap integer)
returns boolean language plpgsql security invoker set search_path = public as $$
declare n integer;
begin
  insert into public.ask_usage(day, count) values (current_date, 1)
  on conflict (day) do update set count = public.ask_usage.count + 1
  returning count into n;
  return n <= cap;
end $$;
revoke all on function public.bump_ask_usage(integer) from public, anon, authenticated;
grant execute on function public.bump_ask_usage(integer) to service_role;

notify pgrst, 'reload schema';
commit;
