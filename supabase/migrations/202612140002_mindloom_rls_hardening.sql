-- Security/performance hardening for the student learning schema.
revoke execute on function public.handle_new_mindloom_user() from public, anon, authenticated;

drop policy if exists "Students can read own profile" on public.student_profiles;
create policy "Students can read own profile" on public.student_profiles
for select to authenticated using ((select auth.uid()) = user_id);
drop policy if exists "Students can update own profile" on public.student_profiles;
create policy "Students can update own profile" on public.student_profiles
for update to authenticated using ((select auth.uid()) = user_id)
with check ((select auth.uid()) = user_id);

drop policy if exists "Students can read own learning sessions" on public.learning_sessions;
create policy "Students can read own learning sessions" on public.learning_sessions
for select to authenticated using ((select auth.uid()) = student_id);
drop policy if exists "Students can read own assessment attempts" on public.assessment_attempts;
create policy "Students can read own assessment attempts" on public.assessment_attempts
for select to authenticated using ((select auth.uid()) = student_id);
drop policy if exists "Students can read own skill mastery" on public.skill_mastery;
create policy "Students can read own skill mastery" on public.skill_mastery
for select to authenticated using ((select auth.uid()) = student_id);
drop policy if exists "Students can read own error patterns" on public.error_patterns;
create policy "Students can read own error patterns" on public.error_patterns
for select to authenticated using ((select auth.uid()) = student_id);
drop policy if exists "Students can read own recommendations" on public.learning_recommendations;
create policy "Students can read own recommendations" on public.learning_recommendations
for select to authenticated using ((select auth.uid()) = student_id);

create index if not exists assessment_attempts_session_idx on public.assessment_attempts(session_id);
