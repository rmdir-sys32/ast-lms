create schema if not exists private;
revoke all on schema private from public;
grant usage on schema private to authenticated;

create or replace function private.current_user_owns_course(p_course_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1
    from public.course c
    join public.user_profiles p on p.id = c.owner_id
    where c.id = p_course_id
      and c.owner_id = (select auth.uid())
      and p.role::text = 'instructor'
  );
$$;

create or replace function private.current_user_can_read_course(p_course_id uuid)
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1
    from public.course c
    where c.id = p_course_id
      and (
        c.owner_id = (select auth.uid())
        or (
          c.status::text = 'published'
          and exists (
            select 1
            from public.enrollment e
            where e.course_id = c.id and e.student_id = (select auth.uid())
          )
        )
      )
  );
$$;

revoke all on function private.current_user_owns_course(uuid) from public;
revoke all on function private.current_user_can_read_course(uuid) from public;
grant execute on function private.current_user_owns_course(uuid) to authenticated;
grant execute on function private.current_user_can_read_course(uuid) to authenticated;

drop policy if exists "Instructors upload course materials" on storage.objects;
create policy "Instructors upload course materials" on storage.objects
  for insert to authenticated
  with check (
    bucket_id = 'course-materials'
    and (storage.foldername(name))[1] ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    and private.current_user_owns_course(((storage.foldername(name))[1])::uuid)
  );

drop policy if exists "Course owners and enrolled students read materials" on storage.objects;
create policy "Course owners and enrolled students read materials" on storage.objects
  for select to authenticated
  using (
    bucket_id = 'course-materials'
    and (storage.foldername(name))[1] ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    and private.current_user_can_read_course(((storage.foldername(name))[1])::uuid)
  );

drop policy if exists "Course owners delete their materials" on storage.objects;
create policy "Course owners delete their materials" on storage.objects
  for delete to authenticated
  using (
    bucket_id = 'course-materials'
    and (storage.foldername(name))[1] ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    and private.current_user_owns_course(((storage.foldername(name))[1])::uuid)
  );
