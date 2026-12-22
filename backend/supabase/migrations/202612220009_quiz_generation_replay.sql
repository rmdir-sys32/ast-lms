create table if not exists public.quizgeneration (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null,
    course_id uuid not null,
    material_id uuid,
    quiz_id uuid,
    request_key varchar(128),
    request_fingerprint varchar(64) not null,
    provider_model text not null,
    status text not null default 'pending',
    raw_content text,
    finish_reason text,
    prompt_tokens integer,
    completion_tokens integer,
    response_payload text,
    error_detail text,
    created_at timestamptz not null default now(),
    constraint uq_quizgeneration_user_request_key unique (user_id, request_key)
);

create index if not exists ix_quizgeneration_user_id on public.quizgeneration(user_id);
create index if not exists ix_quizgeneration_course_id on public.quizgeneration(course_id);
create index if not exists ix_quizgeneration_material_id on public.quizgeneration(material_id);
create index if not exists ix_quizgeneration_quiz_id on public.quizgeneration(quiz_id);
create index if not exists ix_quizgeneration_request_fingerprint on public.quizgeneration(request_fingerprint);

alter table public.quizgeneration enable row level security;

drop policy if exists "quizgeneration backend only" on public.quizgeneration;
create policy "quizgeneration backend only" on public.quizgeneration
    for all using (false) with check (false);
