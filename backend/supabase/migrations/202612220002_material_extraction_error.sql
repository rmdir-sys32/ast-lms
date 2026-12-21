alter table public.material
  add column if not exists extraction_error varchar;
