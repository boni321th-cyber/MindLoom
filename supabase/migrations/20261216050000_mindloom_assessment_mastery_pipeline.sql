-- Server-graded assessments with automatic mastery, weakness and roadmap updates.
CREATE TABLE IF NOT EXISTS public.assessment_questions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  student_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  session_id uuid REFERENCES public.learning_sessions(id) ON DELETE SET NULL,
  subject text NOT NULL,
  topic_key text NOT NULL CHECK (char_length(topic_key) BETWEEN 1 AND 120),
  skill_key text NOT NULL CHECK (char_length(skill_key) BETWEEN 1 AND 120),
  question text NOT NULL CHECK (char_length(question) BETWEEN 1 AND 1200),
  options jsonb NOT NULL CHECK (jsonb_typeof(options) = 'array' AND jsonb_array_length(options) = 4),
  correct_option text NOT NULL CHECK (correct_option IN ('A','B','C','D')),
  explanation text NOT NULL CHECK (char_length(explanation) <= 1200),
  error_code text NOT NULL DEFAULT 'concept'
    CHECK (error_code IN ('concept','formula','calculation','unit','reasoning','careless','other')),
  difficulty text NOT NULL DEFAULT 'beginner'
    CHECK (difficulty IN ('beginner','intermediate','advanced')),
  created_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz NOT NULL DEFAULT (now() + interval '1 day'),
  submitted_at timestamptz
);
ALTER TABLE public.assessment_questions ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.assessment_questions FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.assessment_questions TO service_role;
CREATE INDEX IF NOT EXISTS assessment_questions_student_created_idx
  ON public.assessment_questions(student_id, created_at DESC);
ALTER TABLE public.assessment_attempts
  ADD COLUMN IF NOT EXISTS question_id uuid UNIQUE REFERENCES public.assessment_questions(id) ON DELETE SET NULL;
ALTER TABLE public.assessment_attempts DROP CONSTRAINT IF EXISTS assessment_attempts_subject_check;
ALTER TABLE public.assessment_attempts ADD CONSTRAINT assessment_attempts_subject_check
  CHECK (subject = ANY (ARRAY['mathematics','physics','chemistry','biology','geography','ict','statistics','economics','bangla','english','electronics','astronomy','music','general']));
ALTER TABLE public.skill_mastery DROP CONSTRAINT IF EXISTS skill_mastery_subject_check;
ALTER TABLE public.skill_mastery ADD CONSTRAINT skill_mastery_subject_check
  CHECK (subject = ANY (ARRAY['mathematics','physics','chemistry','biology','geography','ict','statistics','economics','bangla','english','electronics','astronomy','music','general']));
ALTER TABLE public.error_patterns DROP CONSTRAINT IF EXISTS error_patterns_subject_check;
ALTER TABLE public.error_patterns ADD CONSTRAINT error_patterns_subject_check
  CHECK (subject = ANY (ARRAY['mathematics','physics','chemistry','biology','geography','ict','statistics','economics','bangla','english','electronics','astronomy','music','general']));
ALTER TABLE public.learning_recommendations DROP CONSTRAINT IF EXISTS learning_recommendations_subject_check;
ALTER TABLE public.learning_recommendations ADD CONSTRAINT learning_recommendations_subject_check
  CHECK (subject = ANY (ARRAY['mathematics','physics','chemistry','biology','geography','ict','statistics','economics','bangla','english','electronics','astronomy','music','general']));
CREATE OR REPLACE FUNCTION public.record_assessment_result(
  p_question_id uuid, p_student_id uuid, p_session_id uuid, p_subject text,
  p_topic_key text, p_skill_key text, p_is_correct boolean, p_error_code text,
  p_difficulty text, p_response_time_ms integer
) RETURNS jsonb
LANGUAGE plpgsql
SECURITY INVOKER
SET search_path = public, pg_temp
AS $$
DECLARE v_mastery public.skill_mastery%ROWTYPE;
BEGIN
  INSERT INTO public.assessment_attempts
    (question_id, student_id, session_id, subject, topic_key, skill_key,
     is_correct, error_code, difficulty, response_time_ms)
  VALUES
    (p_question_id, p_student_id, p_session_id, p_subject, p_topic_key, p_skill_key,
     p_is_correct, CASE WHEN p_is_correct THEN NULL ELSE COALESCE(p_error_code,'concept') END,
     p_difficulty, p_response_time_ms);

  INSERT INTO public.skill_mastery
    (student_id, subject, skill_key, attempts_total, correct_total, mastery_score, last_practiced_at, updated_at)
  VALUES
    (p_student_id, p_subject, p_skill_key, 1, CASE WHEN p_is_correct THEN 1 ELSE 0 END,
     CASE WHEN p_is_correct THEN 100 ELSE 0 END, now(), now())
  ON CONFLICT (student_id, subject, skill_key) DO UPDATE SET
    attempts_total = public.skill_mastery.attempts_total + 1,
    correct_total = public.skill_mastery.correct_total + CASE WHEN p_is_correct THEN 1 ELSE 0 END,
    mastery_score = round(
      (public.skill_mastery.correct_total + CASE WHEN p_is_correct THEN 1 ELSE 0 END)::numeric
      / (public.skill_mastery.attempts_total + 1) * 100, 2
    ),
    last_practiced_at = now(), updated_at = now()
  RETURNING * INTO v_mastery;

  IF NOT p_is_correct THEN
    INSERT INTO public.error_patterns
      (student_id, subject, skill_key, error_code, occurrences, last_seen_at)
    VALUES (p_student_id, p_subject, p_skill_key, COALESCE(p_error_code,'concept'), 1, now())
    ON CONFLICT (student_id, subject, skill_key, error_code) DO UPDATE SET
      occurrences = public.error_patterns.occurrences + 1, last_seen_at = now();
  END IF;

  IF v_mastery.mastery_score < 70 THEN
    INSERT INTO public.learning_recommendations
      (student_id, subject, skill_key, recommendation_type, reason_code, status)
    SELECT p_student_id, p_subject, p_skill_key, 'practice', 'low_mastery', 'pending'
    WHERE NOT EXISTS (
      SELECT 1 FROM public.learning_recommendations
      WHERE student_id=p_student_id AND subject=p_subject AND skill_key=p_skill_key AND status='pending'
    );
  ELSIF v_mastery.mastery_score >= 85 THEN
    INSERT INTO public.learning_recommendations
      (student_id, subject, skill_key, recommendation_type, reason_code, status)
    SELECT p_student_id, p_subject, p_skill_key, 'next_topic', 'ready_to_advance', 'pending'
    WHERE NOT EXISTS (
      SELECT 1 FROM public.learning_recommendations
      WHERE student_id=p_student_id AND subject=p_subject AND skill_key=p_skill_key AND status='pending'
    );
  END IF;

  UPDATE public.assessment_questions SET submitted_at=now()
  WHERE id=p_question_id AND student_id=p_student_id;

  RETURN jsonb_build_object('attempts_total',v_mastery.attempts_total,
    'correct_total',v_mastery.correct_total,'mastery_score',v_mastery.mastery_score);
END;
$$;
REVOKE ALL ON FUNCTION public.record_assessment_result(uuid,uuid,uuid,text,text,text,boolean,text,text,integer)
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.record_assessment_result(uuid,uuid,uuid,text,text,text,boolean,text,text,integer)
  TO service_role;
