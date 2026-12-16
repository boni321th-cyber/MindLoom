-- Tighten assessment subject taxonomy and keep roadmap recommendations adaptive.
ALTER TABLE public.assessment_questions
  DROP CONSTRAINT IF EXISTS assessment_questions_subject_check;
ALTER TABLE public.assessment_questions
  ADD CONSTRAINT assessment_questions_subject_check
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
    UPDATE public.learning_recommendations SET status='dismissed'
    WHERE student_id=p_student_id AND subject=p_subject AND skill_key=p_skill_key
      AND status='pending' AND reason_code='ready_to_advance';
    INSERT INTO public.learning_recommendations
      (student_id, subject, skill_key, recommendation_type, reason_code, status)
    SELECT p_student_id, p_subject, p_skill_key, 'practice', 'low_mastery', 'pending'
    WHERE NOT EXISTS (
      SELECT 1 FROM public.learning_recommendations
      WHERE student_id=p_student_id AND subject=p_subject AND skill_key=p_skill_key
        AND status='pending' AND reason_code='low_mastery'
    );
  ELSE
    UPDATE public.learning_recommendations SET status='completed', completed_at=now()
    WHERE student_id=p_student_id AND subject=p_subject AND skill_key=p_skill_key
      AND status='pending' AND reason_code='low_mastery';
    IF v_mastery.mastery_score >= 85 THEN
      INSERT INTO public.learning_recommendations
        (student_id, subject, skill_key, recommendation_type, reason_code, status)
      SELECT p_student_id, p_subject, p_skill_key, 'next_topic', 'ready_to_advance', 'pending'
      WHERE NOT EXISTS (
        SELECT 1 FROM public.learning_recommendations
        WHERE student_id=p_student_id AND subject=p_subject AND skill_key=p_skill_key
          AND status='pending' AND reason_code='ready_to_advance'
      );
    END IF;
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
