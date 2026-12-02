-- Run with psql -v ON_ERROR_STOP=1 after a verified private database backup.
-- A courier can have multiple historical deliveries; order_id remains unique.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
DO $$
DECLARE obsolete record;
BEGIN
    FOR obsolete IN
        SELECT conname FROM pg_constraint
        WHERE conrelid = 'public.deliveries'::regclass AND contype = 'u'
          AND conkey = ARRAY[(SELECT attnum FROM pg_attribute
                              WHERE attrelid = 'public.deliveries'::regclass
                                AND attname = 'courier_id')]::smallint[]
    LOOP
        EXECUTE format('ALTER TABLE public.deliveries DROP CONSTRAINT %I', obsolete.conname);
    END LOOP;
END $$;
COMMIT;
