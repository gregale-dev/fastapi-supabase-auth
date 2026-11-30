-- Run only in a disposable Supabase project. Use a new table.
begin;
create table public.gregale_guide_notes (
  id bigint generated always as identity primary key,
  owner_id uuid not null references auth.users (id),
  title text not null
);
alter table public.gregale_guide_notes enable row level security;
revoke all on public.gregale_guide_notes from anon, authenticated;
grant select on public.gregale_guide_notes to authenticated;
create policy "Users read their own guide notes"
  on public.gregale_guide_notes for select to authenticated
  using ((select auth.uid()) = owner_id);
commit;

-- In the SQL editor, replace the UUID placeholder with test user A's Auth ID.
-- insert into public.gregale_guide_notes (owner_id, title)
-- values ('<USER_A_UUID>'::uuid, 'Gregale Supabase demo');
