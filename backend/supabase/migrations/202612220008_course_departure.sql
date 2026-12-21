alter table public.enrollment add column if not exists left_at timestamptz;

create or replace function private.current_user_can_read_course(p_course_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1 from public.course c
    where c.id = p_course_id
      and (
        c.owner_id = (select auth.uid())
        or (
          c.status::text = 'published'
          and exists (
            select 1 from public.enrollment e
            where e.course_id = c.id
              and e.student_id = (select auth.uid())
              and e.left_at is null
          )
        )
      )
  );
$$;
