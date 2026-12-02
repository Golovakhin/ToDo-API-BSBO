BEGIN;

ALTER TABLE public.tasks
    ADD COLUMN IF NOT EXISTS is_urgent BOOLEAN NOT NULL DEFAULT FALSE;

UPDATE public.tasks
SET is_urgent = (quadrant IN ('Q1', 'Q3'))
WHERE is_urgent IS DISTINCT FROM (quadrant IN ('Q1', 'Q3'));

COMMIT;
