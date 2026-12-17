-- Run only against a freshly migrated disposable PostgreSQL database as owner.
begin isolation level read committed;
do $$
begin
 if exists(select 1 from sales_private.reservations) or exists(select 1 from sales_private.suppression) then
  raise exception 'Expected empty disposable database';
 end if;
 perform sales_private.suppress(' Blocked@Example.com ');
 if sales_private.reserve('blocked@example.com','blocked') is distinct from false then raise exception 'suppression failed'; end if;
 if sales_private.reserve('test1@example.com','business1') is distinct from true then raise exception 'initial reservation failed'; end if;
 -- Test duplicates while nine slots remain, independently of quota.
 if sales_private.reserve(' TEST1@Example.com ','different') is distinct from false then raise exception 'duplicate email failed'; end if;
 if sales_private.reserve('different@example.com',' BUSINESS1 ') is distinct from false then raise exception 'duplicate business failed'; end if;
 if (select count(*) from sales_private.reservations) <> 1 then raise exception 'rejected reservations consumed slots'; end if;
 for i in 2..10 loop
  if sales_private.reserve('test'||i||'@example.com','business'||i) is distinct from true then raise exception 'reservation failed'; end if;
 end loop;
 if sales_private.reserve('extra@example.com','extra') is distinct from false then raise exception 'quota failed'; end if;
 if (select count(*) from sales_private.reservations) <> 10 then raise exception 'unexpected reservation count'; end if;
end;
$$;
rollback;
