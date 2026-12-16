-- MindLoom student data access hardening
-- Applied to Supabase project qegzcuofhstbywalmvxw on 2026-12-16.

REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA public FROM anon, authenticated;

GRANT SELECT ON TABLE
  public.student_profiles,
  public.learning_sessions,
  public.assessment_attempts,
  public.skill_mastery,
  public.error_patterns,
  public.learning_recommendations
TO authenticated;

GRANT INSERT (user_id, display_name, grade_level, preferred_language)
  ON TABLE public.student_profiles TO authenticated;
GRANT UPDATE (display_name, grade_level, preferred_language)
  ON TABLE public.student_profiles TO authenticated;

GRANT INSERT (student_id, subject, topic_key, topic_title, level, status)
  ON TABLE public.learning_sessions TO authenticated;
GRANT UPDATE (status, completed_at)
  ON TABLE public.learning_sessions TO authenticated;

GRANT INSERT (user_id, event_type, subject, resource_key, metadata)
  ON TABLE public.activity_events TO authenticated;

GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO service_role;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO service_role;

REVOKE ALL PRIVILEGES ON TABLE public.admin_audit_log, public.platform_settings
  FROM anon, authenticated;

DROP POLICY IF EXISTS activity_events_insert_own ON public.activity_events;
CREATE POLICY activity_events_insert_own
  ON public.activity_events
  FOR INSERT
  TO authenticated
  WITH CHECK ((SELECT auth.uid()) = user_id);

DROP POLICY IF EXISTS student_profiles_insert_own ON public.student_profiles;
CREATE POLICY student_profiles_insert_own
  ON public.student_profiles
  FOR INSERT
  TO authenticated
  WITH CHECK ((SELECT auth.uid()) = user_id);

DROP POLICY IF EXISTS learning_sessions_insert_own ON public.learning_sessions;
CREATE POLICY learning_sessions_insert_own
  ON public.learning_sessions
  FOR INSERT
  TO authenticated
  WITH CHECK ((SELECT auth.uid()) = student_id);

DROP POLICY IF EXISTS learning_sessions_update_own ON public.learning_sessions;
CREATE POLICY learning_sessions_update_own
  ON public.learning_sessions
  FOR UPDATE
  TO authenticated
  USING ((SELECT auth.uid()) = student_id)
  WITH CHECK ((SELECT auth.uid()) = student_id);
