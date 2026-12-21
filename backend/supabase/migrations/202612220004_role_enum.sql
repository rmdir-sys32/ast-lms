do $$
begin
  if not exists (
    select 1
    from pg_type t
    join pg_namespace n on n.oid = t.typnamespace
    where n.nspname = 'public' and t.typname = 'role'
  ) then
    create type public.role as enum ('instructor', 'student');
  end if;
end;
$$;

do $$
declare
  current_type text;
begin
  select udt_name into current_type
  from information_schema.columns
  where table_schema = 'public'
    and table_name = 'user_profiles'
    and column_name = 'role';

  if current_type <> 'role' then
    alter table public.user_profiles alter column role drop default;
    alter table public.user_profiles
      alter column role type public.role using role::text::public.role;
    alter table public.user_profiles alter column role set default 'student'::public.role;
  end if;
end;
$$;
