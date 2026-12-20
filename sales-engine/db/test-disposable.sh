#!/usr/bin/env bash
# Run only inside an isolated disposable PostgreSQL environment.
set -euo pipefail
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
# Require a local Unix socket and a fresh database; never use ambient PG connection settings.
unset PGHOST PGHOSTADDR PGPORT PGDATABASE PGUSER PGPASSWORD PGSERVICE PGSERVICEFILE PGOPTIONS PGSSLROOTCERT PGSSLCERT PGSSLKEY PGSSLMODE PGCLIENTENCODING PGPASSFILE
db="allsafe_test_${BASHPID}_${RANDOM}"
createdb -h /var/run/postgresql "$db"
trap 'dropdb -h /var/run/postgresql --if-exists "$db"; rm -rf "$tmp"' EXIT
psql -X -h /var/run/postgresql -d "$db" -v ON_ERROR_STOP=1 -f 001_reservations.sql -f 001_reservations.test.sql
# Separate sessions contend for the same global quota.
pids=()
for i in $(seq 1 20); do
  psql -X -h /var/run/postgresql -d "$db" -v ON_ERROR_STOP=1 -Atc "select sales_private.reserve('worker$i@example.com','worker$i')" > "$tmp/$i" &
  pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
test "$(grep -hxc t "$tmp/"* | awk '{s+=$1} END {print s}')" = 10
test "$(psql -X -h /var/run/postgresql -d "$db" -v ON_ERROR_STOP=1 -Atc 'select count(*) from sales_private.reservations')" = 10
echo 'Concurrent quota: 10 of 20 reservations accepted'
