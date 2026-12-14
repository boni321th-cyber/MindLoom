-- MindLoom student learning data foundation.
-- Additive only: preserves existing application data.
create table if not exists public.student_profiles (
  user_id uuid primary key references auth.users(id) on delete cascade,
  display_name text check (display_name is null or char_length(display_name) <= 80),
  grade_level text check (grade_level is null or grade_level in ('6','7','8','9','10','11','12','other')),
  preferred_language text not null default 'bn' check (preferred_language in ('bn','en')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create table if not exists public.learning_sessions (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references auth.users(id) on delete cascade,
  subject text not null check (subject in ('mathematics','physics','chemistry')),
  topic_key text not null check (char_length(topic_key) between 1 and 120),
  topic_title text not null check (char_length(topic_title) between 1 and 180),
  level text not null default 'beginner' check (level in ('beginner','intermediate','advanced')),
  status text not null default 'started' check (status in ('started','completed','abandoned')),
  started_at timestamptz not null default now(),
  completed_at timestamptz,
  created_at timestamptz not null default now()
);
create table if not exists public.assessment_attempts (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references auth.users(id) on delete cascade,
  session_id uuid references public.learning_sessions(id) on delete set null,
  subject text not null check (subject in ('mathematics','physics','chemistry')),
  topic_key text not null check (char_length(topic_key) between 1 and 120),
  skill_key text not null check (char_length(skill_key) between 1 and 120),
  is_correct boolean not null,
  error_code text check (error_code is null or error_code in ('concept','formula','calculation','unit','reasoning','careless','other')),
  difficulty text not null default 'beginner' check (difficulty in ('beginner','intermediate','advanced')),
  response_time_ms integer check (response_time_ms is null or response_time_ms between 0 and 3600000),
  created_at timestamptz not null default now()
);
create table if not exists public.skill_mastery (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references auth.users(id) on delete cascade,
  subject text not null check (subject in ('mathematics','physics','chemistry')),
  skill_key text not null check (char_length(skill_key) between 1 and 120),
  attempts_total integer not null default 0 check (attempts_total >= 0),
  correct_total integer not null default 0 check (correct_total >= 0 and correct_total <= attempts_total),
  mastery_score numeric(5,2) not null default 0 check (mastery_score between 0 and 100),
  last_practiced_at timestamptz,
  updated_at timestamptz not null default now(),
  unique(student_id, subject, skill_key)
);
create table if not exists public.error_patterns (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references auth.users(id) on delete cascade,
  subject text not null check (subject in ('mathematics','physics','chemistry')),
  skill_key text not null check (char_length(skill_key) between 1 and 120),
  error_code text not null check (error_code in ('concept','formula','calculation','unit','reasoning','careless','other')),
  occurrences integer not null default 1 check (occurrences > 0),
  last_seen_at timestamptz not null default now(),
  unique(student_id, subject, skill_key, error_code)
);
create table if not exists public.learning_recommendations (
  id uuid primary key default gen_random_uuid(),
  student_id uuid not null references auth.users(id) on delete cascade,
  subject text not null check (subject in ('mathematics','physics','chemistry')),
  skill_key text not null check (char_length(skill_key) between 1 and 120),
  recommendation_type text not null check (recommendation_type in ('review','practice','retest','next_topic')),
  reason_code text not null check (reason_code in ('low_mastery','repeated_error','ready_to_advance','spaced_review')),
  status text not null default 'pending' check (status in ('pending','completed','dismissed')),
  created_at timestamptz not null default now(),
  completed_at timestamptz
);
create index if not exists learning_sessions_student_recent_idx on public.learning_sessions(student_id, started_at desc);
create index if not exists assessment_attempts_student_skill_idx on public.assessment_attempts(student_id, subject, skill_key, created_at desc);
create index if not exists assessment_attempts_session_idx on public.assessment_attempts(session_id);
create index if not exists error_patterns_student_recent_idx on public.error_patterns(student_id, last_seen_at desc);
create index if not exists learning_recommendations_student_status_idx on public.learning_recommendations(student_id, status, created_at desc);

alter table public.student_profiles enable row level security;
alter table public.learning_sessions enable row level security;
alter table public.assessment_attempts enable row level security;
alter table public.skill_mastery enable row level security;
alter table public.error_patterns enable row level security;
alter table public.learning_recommendations enable row level security;

create policy "Students can read own profile" on public.student_profiles for select to authenticated using ((select auth.uid()) = user_id);
create policy "Students can update own profile" on public.student_profiles for update to authenticated using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);
create policy "Students can read own learning sessions" on public.learning_sessions for select to authenticated using ((select auth.uid()) = student_id);
create policy "Students can read own assessment attempts" on public.assessment_attempts for select to authenticated using ((select auth.uid()) = student_id);
create policy "Students can read own skill mastery" on public.skill_mastery for select to authenticated using ((select auth.uid()) = student_id);
create policy "Students can read own error patterns" on public.error_patterns for select to authenticated using ((select auth.uid()) = student_id);
create policy "Students can read own recommendations" on public.learning_recommendations for select to authenticated using ((select auth.uid()) = student_id);

create or replace function public.handle_new_mindloom_user()
returns trigger language plpgsql security definer set search_path = ''
as $$
begin
  insert into public.student_profiles (user_id) values (new.id)
  on conflict (user_id) do nothing;
  return new;
end;
$$;
revoke execute on function public.handle_new_mindloom_user() from public, anon, authenticated;
drop trigger if exists on_auth_user_created_mindloom on auth.users;
create trigger on_auth_user_created_mindloom after insert on auth.users
for each row execute procedure public.handle_new_mindloom_user();
grant select, update on public.student_profiles to authenticated;
grant select on public.learning_sessions, public.assessment_attempts, public.skill_mastery,
  public.error_patterns, public.learning_recommendations to authenticated;
