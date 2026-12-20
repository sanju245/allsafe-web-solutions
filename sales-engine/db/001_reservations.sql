-- Proposed private CRM reservation gate. Apply only to an approved private database.
begin;
create schema if not exists sales_private;
revoke all on schema sales_private from public;
create table sales_private.suppression (
 email text primary key check (email = lower(btrim(email))),
 created_at timestamptz not null default now()
);
create table sales_private.reservations (
 email text primary key check (email = lower(btrim(email))),
 business_key text not null unique,
 outreach_day date not null,
 created_at timestamptz not null default now()
);
alter table sales_private.suppression enable row level security;
alter table sales_private.reservations enable row level security;
revoke all on all tables in schema sales_private from public;
create function sales_private.reserve(p_email text,p_business_key text)
returns boolean language plpgsql security invoker set search_path = pg_catalog as $$
declare
 e text := lower(btrim(p_email));
 k text := lower(btrim(p_business_key));
 d date;
begin
 if e is null or e !~ '^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$' or k is null or k = '' then
   raise exception 'Invalid prospect';
 end if;
 -- One transaction-wide lock across all workers and days.
 perform pg_advisory_xact_lock(718293, 10);
 d := (clock_timestamp() at time zone 'America/New_York')::date;
 if current_setting('transaction_isolation') <> 'read committed' then
   raise exception 'Reservation requires read committed isolation';
 end if;
 if exists(select 1 from sales_private.suppression where email=e) then return false; end if;
 if (select count(*) from sales_private.reservations where outreach_day=d)>=10 then return false; end if;
 insert into sales_private.reservations(email,business_key,outreach_day) values(e,k,d) on conflict do nothing;
 return found;
end;
$$;
create function sales_private.suppress(p_email text)
returns void language plpgsql security invoker set search_path = pg_catalog as $$
begin
 perform pg_advisory_xact_lock(718293,10);
 insert into sales_private.suppression(email) values(lower(btrim(p_email))) on conflict do nothing;
end;
$$;
revoke all on all functions in schema sales_private from public;
commit;
