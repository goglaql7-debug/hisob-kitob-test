begin;
create table if not exists public.bot_users (
 tg_id bigint primary key,
 first_seen timestamptz,
 last_seen timestamptz not null default now()
);
alter table public.bot_users enable row level security;
revoke all on public.bot_users from public, anon, authenticated;
grant select, insert, update on public.bot_users to service_role;
insert into public.bot_users(tg_id, first_seen, last_seen)
select tg_id, null, coalesce(max(created_at), now()) from public.records group by tg_id
on conflict (tg_id) do nothing;
create or replace function public.bot_stats()
returns jsonb language sql security invoker set search_path = public as $$
select jsonb_build_object(
 'known_users', (select count(*) from bot_users),
 'active_today', (select count(*) from bot_users where last_seen >= date_trunc('day', now() at time zone 'Asia/Tashkent') at time zone 'Asia/Tashkent'),
 'active_7d', (select count(*) from bot_users where last_seen >= now() - interval '7 days'),
 'active_30d', (select count(*) from bot_users where last_seen >= now() - interval '30 days'),
 'record_users', (select count(distinct tg_id) from records),
 'records', (select count(*) from records)
);
$$;
revoke all on function public.bot_stats() from public, anon, authenticated;
grant execute on function public.bot_stats() to service_role;
commit;
