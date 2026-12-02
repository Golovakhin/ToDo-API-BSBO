BEGIN;

CREATE TABLE IF NOT EXISTS public.users (
    id SERIAL PRIMARY KEY,
    nickname VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(10) NOT NULL DEFAULT 'user',
    CONSTRAINT users_role_check CHECK (role IN ('user', 'admin'))
);

ALTER TABLE public.tasks
    ADD COLUMN IF NOT EXISTS user_id INTEGER
    CONSTRAINT fk_tasks_user_id REFERENCES public.users(id) ON DELETE CASCADE;

CREATE INDEX IF NOT EXISTS ix_tasks_user_id ON public.tasks(user_id);

-- Only the trusted backend database role should have access to password hashes.
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE public.users FROM PUBLIC, anon, authenticated;
REVOKE ALL ON SEQUENCE public.users_id_seq FROM PUBLIC, anon, authenticated;

-- A dedicated DATABASE_URL role needs a policy and column grants. See README.

COMMIT;
