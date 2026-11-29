-- Apply before deploying the additive language API. Existing names and orders stay unchanged.
BEGIN;
ALTER TABLE restaurants ADD COLUMN IF NOT EXISTS nameen varchar(255);
ALTER TABLE restaurants ADD COLUMN IF NOT EXISTS descriptionda text;
ALTER TABLE restaurants ADD COLUMN IF NOT EXISTS descriptionen text;
ALTER TABLE menues ADD COLUMN IF NOT EXISTS nameen varchar(255);
ALTER TABLE orderline ADD COLUMN IF NOT EXISTS productnameen varchar(255);
COMMIT;
