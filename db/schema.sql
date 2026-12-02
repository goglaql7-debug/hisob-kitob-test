create table if not exists records (
  id bigint generated always as identity primary key,
  tg_id bigint not null,
  kind text not null check (kind in ('in','out','to_me','i_owe')),
  amount numeric not null,
  note text default '',
  date date not null default current_date,
  paid boolean not null default false,
  created_at timestamptz default now()
);
create index if not exists records_owner_date on records (tg_id, date);
alter table records enable row level security;
drop policy if exists "app access" on records;
revoke all on records from anon, authenticated;
grant select, insert, update, delete on records to service_role;

create or replace function public.settle_debt(owner_id bigint, debt_id bigint, payment_date date)
returns void language sql security invoker set search_path = public as $$
  with settled as (
    update records set paid = true
    where id = debt_id and tg_id = owner_id and not paid and kind in ('to_me','i_owe')
    returning *
  )
  insert into records (tg_id,kind,amount,note,date)
  select tg_id, case when kind='to_me' then 'in' else 'out' end, amount,
         (case when kind='to_me' then 'Qarz qaytdi: ' else 'Qarz to‘landi: ' end) || note, payment_date
  from settled;
$$;
revoke all on function public.settle_debt(bigint,bigint,date) from public, anon, authenticated;
grant execute on function public.settle_debt(bigint,bigint,date) to service_role;
