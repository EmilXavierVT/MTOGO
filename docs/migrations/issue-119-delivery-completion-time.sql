-- Run with psql -v ON_ERROR_STOP=1 after a verified private database backup.
-- A claimed delivery has no completion time until the courier marks it delivered.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
ALTER TABLE public.deliveries ALTER COLUMN deliverytime DROP NOT NULL;
COMMIT;
