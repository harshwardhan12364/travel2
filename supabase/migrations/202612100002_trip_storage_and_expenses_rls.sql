alter table public.trips
  add column if not exists itinerary jsonb;

drop policy if exists "expenses owner select" on public.expenses;
create policy "expenses owner select" on public.expenses for select
  using (
    exists (
      select 1 from public.trips t
      where t.id = expenses.trip_id and t.owner_id = auth.uid()
    )
  );

drop policy if exists "expenses owner insert" on public.expenses;
create policy "expenses owner insert" on public.expenses for insert
  with check (
    created_by = auth.uid()
    and exists (
      select 1 from public.trips t
      where t.id = expenses.trip_id and t.owner_id = auth.uid()
    )
  );

drop policy if exists "expenses owner update" on public.expenses;
create policy "expenses owner update" on public.expenses for update
  using (
    exists (
      select 1 from public.trips t
      where t.id = expenses.trip_id and t.owner_id = auth.uid()
    )
  )
  with check (
    exists (
      select 1 from public.trips t
      where t.id = expenses.trip_id and t.owner_id = auth.uid()
    )
  );

drop policy if exists "expenses owner delete" on public.expenses;
create policy "expenses owner delete" on public.expenses for delete
  using (
    exists (
      select 1 from public.trips t
      where t.id = expenses.trip_id and t.owner_id = auth.uid()
    )
  );

notify pgrst, 'reload schema';
