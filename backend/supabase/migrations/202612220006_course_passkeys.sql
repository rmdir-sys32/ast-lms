alter table public.course
    add column if not exists passkey text;

update public.course
set passkey = 'AST-' || upper(substr(replace(gen_random_uuid()::text, '-', ''), 1, 10))
where passkey is null;

alter table public.course
    alter column passkey set not null,
    drop constraint if exists course_passkey_format,
    add constraint course_passkey_format check (passkey ~ '^AST-[A-Z0-9]{10}$');

create unique index if not exists course_passkey_unique on public.course (passkey);
