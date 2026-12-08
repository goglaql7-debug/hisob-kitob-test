create table if not exists records (
  id bigint generated always as identity primary key,
  tg_id bigint not null,
  kind text not null check (kind in ('in','out','to_me','i_owe')),
  amount numeric not null,
  category text not null default 'Boshqa',
  note text default '',
  date date not null default current_date,
  paid boolean not null default false,
  created_at timestamptz default now()
);
alter table records add column if not exists category text not null default 'Boshqa';
alter table records add column if not exists remaining_amount numeric;
alter table records add column if not exists source_debt_id bigint references records(id) on delete set null;
update records set remaining_amount = case when paid then 0 else amount end
where kind in ('to_me','i_owe') and remaining_amount is null;
create index if not exists records_owner_date on records (tg_id, date);
alter table records enable row level security;
drop policy if exists "app access" on records;
revoke all on records from anon, authenticated;
grant select, insert, update, delete on records to service_role;

create table if not exists recurring_records (
  id bigint generated always as identity primary key,
  tg_id bigint not null,
  amount numeric not null check (amount > 0),
  note text not null default '',
  category text not null default 'Boshqa',
  frequency text not null check (frequency in ('weekly','monthly')),
  next_date date not null,
  active boolean not null default true,
  created_at timestamptz not null default now()
);
create index if not exists recurring_owner_next on recurring_records (tg_id, active, next_date);
alter table recurring_records enable row level security;
revoke all on recurring_records from anon, authenticated;
grant select, insert, update, delete on recurring_records to service_role;

create table if not exists monthly_budgets (
  id bigint generated always as identity primary key,
  tg_id bigint not null,
  month date not null,
  category text not null,
  amount numeric not null check (amount > 0),
  unique (tg_id, month, category)
);
alter table monthly_budgets enable row level security;
revoke all on monthly_budgets from anon, authenticated;
grant select, insert, update, delete on monthly_budgets to service_role;

create table if not exists processed_telegram_updates (
  update_id bigint primary key,
  created_at timestamptz not null default now()
);
alter table processed_telegram_updates enable row level security;
revoke all on processed_telegram_updates from anon, authenticated;
grant select, insert, delete on processed_telegram_updates to service_role;

create or replace function public.claim_telegram_update(update_id bigint)
returns boolean language plpgsql security invoker set search_path = public as $$
begin
  insert into processed_telegram_updates(update_id) values ($1)
  on conflict do nothing;
  return found;
end;
$$;
revoke all on function public.claim_telegram_update(bigint) from public, anon, authenticated;
grant execute on function public.claim_telegram_update(bigint) to service_role;

create or replace function public.process_recurring_record(recurring_id bigint, run_date date)
returns void language plpgsql security invoker set search_path = public as $$
declare
  item recurring_records%rowtype;
  occurrence date;
begin
  select * into item from recurring_records
  where id = recurring_id and active and next_date <= run_date
  for update;
  if not found then return; end if;
  occurrence := item.next_date;
  insert into records (tg_id, kind, amount, category, note, date)
  values (item.tg_id, 'out', item.amount, item.category, item.note, occurrence);
  update recurring_records
  set next_date = case when item.frequency = 'weekly'
    then item.next_date + 7
    else (item.next_date + interval '1 month')::date end
  where id = item.id;
end;
$$;
revoke all on function public.process_recurring_record(bigint,date) from public, anon, authenticated;
grant execute on function public.process_recurring_record(bigint,date) to service_role;

create or replace function public.repay_debt(owner_id bigint, debt_id bigint, pay_amount numeric, payment_date date)
returns numeric language plpgsql security invoker set search_path = public as $$
declare
  debt records%rowtype;
  left_amount numeric;
begin
  select * into debt from records
  where id = debt_id and tg_id = owner_id and kind in ('to_me','i_owe') and not paid
  for update;
  if not found then raise exception 'Qarz topilmadi yoki yopilgan'; end if;
  left_amount := coalesce(debt.remaining_amount, debt.amount);
  if pay_amount <= 0 or pay_amount > left_amount then raise exception 'To‘lov summasi noto‘g‘ri'; end if;
  update records set remaining_amount = left_amount - pay_amount, paid = (left_amount = pay_amount)
  where id = debt_id;
  insert into records (tg_id, kind, amount, category, note, date, source_debt_id)
  values (owner_id, case when debt.kind = 'to_me' then 'in' else 'out' end, pay_amount,
          'Qarz', case when debt.kind = 'to_me' then 'Qarz qaytdi: ' else 'Qarz to‘landi: ' end || debt.note, payment_date, debt.id);
  return left_amount - pay_amount;
end;
$$;
revoke all on function public.repay_debt(bigint,bigint,numeric,date) from public, anon, authenticated;
grant execute on function public.repay_debt(bigint,bigint,numeric,date) to service_role;

create or replace function public.settle_debt(owner_id bigint, debt_id bigint, payment_date date)
returns void language sql security invoker set search_path = public as $$
  with settled as (
    update records set paid = true, remaining_amount = 0
    where id = debt_id and tg_id = owner_id and not paid and kind in ('to_me','i_owe')
    returning *
  )
  insert into records (tg_id,kind,amount,note,date,source_debt_id)
  select tg_id, case when kind='to_me' then 'in' else 'out' end, amount,
         (case when kind='to_me' then 'Qarz qaytdi: ' else 'Qarz to‘landi: ' end) || note, payment_date, id
  from settled;
$$;
revoke all on function public.settle_debt(bigint,bigint,date) from public, anon, authenticated;
grant execute on function public.settle_debt(bigint,bigint,date) to service_role;
