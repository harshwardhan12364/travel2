drop policy if exists "trip owner or collaborator read" on public.trips;
drop policy if exists "trip owner read" on public.trips;
create policy "trip owner read" on public.trips for select
  using (owner_id = auth.uid());

notify pgrst, 'reload schema';
