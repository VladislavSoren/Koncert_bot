#!/bin/bash

while ! nc -z $DB_HOST $DB_PORT; do
  echo "Waiting for Postgres at $DB_HOST:$DB_PORT..."
  sleep 2
done

echo "Run migrations"
alembic upgrade head

exec "$@"

