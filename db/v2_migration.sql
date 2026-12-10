begin;
create table if not exists public.budgets (
 tg_id bigint not null, month date not null, amount bigint not null check(amount>0), primary key(tg_id,month)
);
create table if not exists public.savings_goals (
 id bigint generated always as identity primary key, tg_id bigint not null, name text not null, target bigint not null check(target>0), saved bigint not null default 0 check(saved>=0)
);
alter table public.budgets enable row level security;
alter table public.savings_goals enable row level security;
revoke all on public.budgets,public.savings_goals from anon,authenticated;
grant select,insert,update,delete on public.budgets,public.savings_goals to service_role;
commit;
