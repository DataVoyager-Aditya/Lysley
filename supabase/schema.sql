-- Lysley waitlist: run this once in Supabase → SQL Editor → New query → Run.
-- Visitors prove they own their email with a 6-digit code (Supabase Auth email OTP).
-- Only a verified, signed-in visitor can add a row, only for their own email, and only once.

create table if not exists public.waitlist (
  id          bigint generated always as identity primary key,
  user_id     uuid not null unique default auth.uid() references auth.users (id) on delete cascade,
  email       text not null,
  name        text not null check (char_length(name) between 1 and 80),
  gender      text not null check (gender in ('Woman', 'Man', 'Non-binary', 'Prefer not to say')),
  job         text not null check (char_length(job) between 1 and 60),
  theme       smallint not null default 0 check (theme between 0 and 4),
  created_at  timestamptz not null default now()
);

-- one row per email, whatever the letter case
create unique index if not exists waitlist_email_once on public.waitlist (lower(email));

alter table public.waitlist enable row level security;

-- signed-in (verified) visitors may add exactly their own row
drop policy if exists "add own row" on public.waitlist;
create policy "add own row" on public.waitlist
  for insert to authenticated
  with check (user_id = auth.uid() and lower(email) = lower(auth.jwt() ->> 'email'));

-- ...see only their own row (to show their ticket again)...
drop policy if exists "read own row" on public.waitlist;
create policy "read own row" on public.waitlist
  for select to authenticated
  using (user_id = auth.uid());

-- ...and change only their ticket colour
drop policy if exists "update own row" on public.waitlist;
create policy "update own row" on public.waitlist
  for update to authenticated
  using (user_id = auth.uid())
  with check (user_id = auth.uid());

revoke all on public.waitlist from anon, authenticated;
grant select on public.waitlist to authenticated;
grant insert (email, name, gender, job, theme) on public.waitlist to authenticated;
grant update (theme) on public.waitlist to authenticated;
grant usage, select on sequence public.waitlist_id_seq to authenticated;
