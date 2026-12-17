-- Run once in the new The Signal project's SQL editor. Safe to rerun.
begin;
create extension if not exists vector with schema extensions;

create table if not exists public.stories (
  id text primary key,
  headline text not null,
  summary text not null,
  significance text not null,
  detail jsonb not null default '[]',
  category text not null,
  depth text not null check (depth in ('lead','standard','brief')),
  score integer not null check (score between 0 and 100),
  sources jsonb not null default '[]',
  facts jsonb not null default '[]',
  published_at timestamptz not null default now(),
  demo boolean not null default false,
  embedding extensions.vector(384)
);
create index if not exists stories_published_idx on public.stories(published_at desc);
create table if not exists public.editions (
  id text primary key,
  kind text not null check (kind in ('daily','weekly')),
  date date not null,
  title text not null,
  story_ids text[] not null,
  trend text not null default '',
  demo boolean not null default false,
  unique(kind,date)
);
create table if not exists public.subscribers (
  email text primary key,
  frequency text not null check (frequency in ('daily','weekly')),
  topics text[] not null default '{}',
  confirmed boolean not null default false,
  token_hash text not null unique,
  subscribed_at timestamptz not null default now(),
  unsubscribed_at timestamptz
);
create table if not exists public.deliveries (
  edition_id text not null references public.editions(id),
  subscriber_email text not null references public.subscribers(email),
  sent_at timestamptz not null default now(),
  primary key (edition_id,subscriber_email)
);
create table if not exists public.seen_sources (
  source_id text primary key,
  seen_at timestamptz not null default now()
);

-- All reads and writes pass through trusted backend code.
alter table public.stories enable row level security;
alter table public.editions enable row level security;
alter table public.subscribers enable row level security;
alter table public.deliveries enable row level security;
alter table public.seen_sources enable row level security;
revoke all on public.stories, public.editions, public.subscribers, public.deliveries, public.seen_sources from anon, authenticated;
grant select, insert, update, delete on public.stories, public.editions, public.subscribers, public.deliveries, public.seen_sources to service_role;
grant usage on schema public, extensions to service_role;

create or replace function public.match_stories(query_embedding extensions.vector(384), match_count integer default 3)
returns table(id text, headline text, summary text, published_at timestamptz, similarity double precision)
language sql stable security invoker set search_path = public, extensions
as $$
 select s.id,s.headline,s.summary,s.published_at,1-(s.embedding <=> query_embedding)
 from public.stories s where s.embedding is not null and not s.demo
 order by s.embedding <=> query_embedding limit least(greatest(match_count,1),10);
$$;
revoke all on function public.match_stories(extensions.vector,integer) from public, anon, authenticated;
grant execute on function public.match_stories(extensions.vector,integer) to service_role;
commit;
