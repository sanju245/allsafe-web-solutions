-- Run against a disposable PostgreSQL database after migration, as owner.
begin;
do $$
begin
 perform sales_private.suppress('blocked@example.com');
 if sales_private.reserve('blocked@example.com','blocked') then raise exception 'suppression failed'; end if;
 for i in 1..10 loop
  if not sales_private.reserve('test'||i||'@example.com','business'||i) then raise exception 'reservation failed'; end if;
 end loop;
 if sales_private.reserve('extra@example.com','extra') then raise exception 'quota failed'; end if;
 if sales_private.reserve('test1@example.com','different') then raise exception 'duplicate failed'; end if;
end;
$$;
rollback;
