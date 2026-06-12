create table if not exists public.creator_projects (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  source_url text,
  status text not null default 'draft',
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table if not exists public.creator_clips (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.creator_projects(id) on delete cascade,
  owner_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  clip_path text,
  viral_score integer not null default 0 check (viral_score >= 0 and viral_score <= 100),
  moment jsonb not null default '{}'::jsonb,
  upload_status text not null default 'local',
  created_at timestamptz not null default now()
);

alter table public.creator_projects enable row level security;
alter table public.creator_clips enable row level security;

create policy "Users can read own projects"
on public.creator_projects for select
to authenticated
using (auth.uid() = owner_id);

create policy "Users can create own projects"
on public.creator_projects for insert
to authenticated
with check (auth.uid() = owner_id);

create policy "Users can update own projects"
on public.creator_projects for update
to authenticated
using (auth.uid() = owner_id)
with check (auth.uid() = owner_id);

create policy "Users can delete own projects"
on public.creator_projects for delete
to authenticated
using (auth.uid() = owner_id);

create policy "Users can read own clips"
on public.creator_clips for select
to authenticated
using (auth.uid() = owner_id);

create policy "Users can create own clips"
on public.creator_clips for insert
to authenticated
with check (auth.uid() = owner_id);

create policy "Users can update own clips"
on public.creator_clips for update
to authenticated
using (auth.uid() = owner_id)
with check (auth.uid() = owner_id);

create policy "Users can delete own clips"
on public.creator_clips for delete
to authenticated
using (auth.uid() = owner_id);
