alter table public.course
    add column if not exists passkey_hash text
    generated always as (encode(sha256(passkey::bytea), 'hex')) stored not null;
