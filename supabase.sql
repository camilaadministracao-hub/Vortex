create table if not exists public.user_state(
  user_id uuid primary key references auth.users(id) on delete cascade,
  state jsonb not null default '{}',
  updated_at timestamptz default now());
alter table public.user_state enable row level security;
create policy "own select" on public.user_state for select using (auth.uid()=user_id);
create policy "own insert" on public.user_state for insert with check (auth.uid()=user_id);
create policy "own update" on public.user_state for update using (auth.uid()=user_id);
