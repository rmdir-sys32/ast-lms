insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'course-materials',
  'course-materials',
  false,
  15728640,
  array['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document']
)
on conflict (id) do update
set name = excluded.name,
    public = false,
    file_size_limit = excluded.file_size_limit,
    allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists "Instructors upload course materials" on storage.objects;
create policy "Instructors upload course materials" on storage.objects
  for insert to authenticated
  with check (
    bucket_id = 'course-materials'
    and (storage.foldername(name))[1] ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    and exists (
      select 1
      from public.course c
      join public.user_profiles p on p.id = c.owner_id
      where c.id = ((storage.foldername(name))[1])::uuid
        and c.owner_id = (select auth.uid())
        and p.role::text = 'instructor'
    )
  );

drop policy if exists "Course owners and enrolled students read materials" on storage.objects;
create policy "Course owners and enrolled students read materials" on storage.objects
  for select to authenticated
  using (
    bucket_id = 'course-materials'
    and (storage.foldername(name))[1] ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    and exists (
      select 1
      from public.course c
      where c.id = ((storage.foldername(name))[1])::uuid
        and (
          c.owner_id = (select auth.uid())
          or (
            c.status::text = 'published'
            and exists (
              select 1 from public.enrollment e
              where e.course_id = c.id and e.student_id = (select auth.uid())
            )
          )
        )
    )
  );

drop policy if exists "Course owners delete their materials" on storage.objects;
create policy "Course owners delete their materials" on storage.objects
  for delete to authenticated
  using (
    bucket_id = 'course-materials'
    and (storage.foldername(name))[1] ~* '^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    and exists (
      select 1
      from public.course c
      join public.user_profiles p on p.id = c.owner_id
      where c.id = ((storage.foldername(name))[1])::uuid
        and c.owner_id = (select auth.uid())
        and p.role::text = 'instructor'
    )
  );
