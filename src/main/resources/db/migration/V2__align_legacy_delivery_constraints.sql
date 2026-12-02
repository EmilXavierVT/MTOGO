-- Reconcile known pre-Flyway status, completion-time and courier-history constraints.
-- Flyway owns this transaction and records its checksum after successful completion.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
LOCK TABLE public.orders, public.deliveries IN ACCESS EXCLUSIVE MODE;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM public.orders WHERE status IS NULL OR status NOT IN (
            'PENDING', 'ACCEPTED', 'REJECTED', 'UNDER_DELIVERY',
            'DELIVERED', 'CANCELLED', 'CLAIMED', 'READY_FOR_DELIVERY')) THEN
        RAISE EXCEPTION 'Unexpected order statuses require investigation; no data was changed';
    END IF;
    IF EXISTS (SELECT 1 FROM public.deliveries WHERE status IS NULL OR status NOT IN (
            'PENDING', 'ACCEPTED', 'REJECTED', 'UNDER_DELIVERY',
            'DELIVERED', 'CANCELLED', 'CLAIMED', 'READY_FOR_DELIVERY')) THEN
        RAISE EXCEPTION 'Unexpected delivery statuses require investigation; no data was changed';
    END IF;
END $$;

ALTER TABLE public.orders DROP CONSTRAINT IF EXISTS orders_status_check;
ALTER TABLE public.orders ADD CONSTRAINT orders_status_check CHECK (status IN (
    'PENDING', 'ACCEPTED', 'REJECTED', 'UNDER_DELIVERY',
    'DELIVERED', 'CANCELLED', 'CLAIMED', 'READY_FOR_DELIVERY'));

ALTER TABLE public.deliveries DROP CONSTRAINT IF EXISTS deliveries_status_check;
ALTER TABLE public.deliveries ADD CONSTRAINT deliveries_status_check CHECK (status IN (
    'PENDING', 'ACCEPTED', 'REJECTED', 'UNDER_DELIVERY',
    'DELIVERED', 'CANCELLED', 'CLAIMED', 'READY_FOR_DELIVERY'));

ALTER TABLE public.deliveries ALTER COLUMN deliverytime DROP NOT NULL;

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
