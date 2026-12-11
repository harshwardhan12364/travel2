create table if not exists public.trips (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  destination text not null,
  starting_location text,
  departure_date date not null,
  return_date date not null,
  constraint trips_dates_ordered check (return_date >= departure_date),
  status text not null default 'planned',
  total_budget numeric(12,2) check (total_budget is null or total_budget >= 0),
  currency text not null default 'INR' check (char_length(currency) = 3),
  sharing_enabled boolean not null default false,
  share_token uuid unique default gen_random_uuid(),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.expenses (
  id uuid primary key default gen_random_uuid(),
  trip_id uuid not null references public.trips(id) on delete cascade,
  category text not null,
  description text,
  amount numeric(12,2) not null check (amount > 0),
  expense_date date,
  created_by uuid not null references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);

create index if not exists trips_owner_idx on public.trips(owner_id);
create index if not exists expenses_trip_idx on public.expenses(trip_id);

alter table public.trips enable row level security;
alter table public.expenses enable row level security;

drop policy if exists "trip owner or collaborator read" on public.trips;
drop policy if exists "trip owner write" on public.trips;
drop policy if exists "trip owner read" on public.trips;
drop policy if exists "trip owner insert" on public.trips;
drop policy if exists "trip owner update" on public.trips;
drop policy if exists "trip owner delete" on public.trips;

create policy "trip owner read" on public.trips for select
  using (owner_id = auth.uid());
create policy "trip owner insert" on public.trips for insert
  with check (owner_id = auth.uid());
create policy "trip owner update" on public.trips for update
  using (owner_id = auth.uid())
  with check (owner_id = auth.uid());
create policy "trip owner delete" on public.trips for delete
  using (owner_id = auth.uid());

grant usage on schema public to authenticated;
grant select, insert, update, delete on public.trips, public.expenses to authenticated;

notify pgrst, 'reload schema';
