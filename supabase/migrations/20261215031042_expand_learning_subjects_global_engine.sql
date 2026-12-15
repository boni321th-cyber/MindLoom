-- Keep learning analytics aligned with the single Global Learning Engine.
-- These are subject labels, not separate engine instances.
ALTER TABLE public.learning_sessions DROP CONSTRAINT learning_sessions_subject_check;
ALTER TABLE public.learning_sessions ADD CONSTRAINT learning_sessions_subject_check
  CHECK (subject = ANY (ARRAY['mathematics','physics','chemistry','biology','geography','ict','statistics','economics','bangla','english','electronics','astronomy','music']::text[]));

ALTER TABLE public.assessment_attempts DROP CONSTRAINT assessment_attempts_subject_check;
ALTER TABLE public.assessment_attempts ADD CONSTRAINT assessment_attempts_subject_check
  CHECK (subject = ANY (ARRAY['mathematics','physics','chemistry','biology','geography','ict','statistics','economics','bangla','english','electronics','astronomy','music']::text[]));

ALTER TABLE public.skill_mastery DROP CONSTRAINT skill_mastery_subject_check;
ALTER TABLE public.skill_mastery ADD CONSTRAINT skill_mastery_subject_check
  CHECK (subject = ANY (ARRAY['mathematics','physics','chemistry','biology','geography','ict','statistics','economics','bangla','english','electronics','astronomy','music']::text[]));

ALTER TABLE public.error_patterns DROP CONSTRAINT error_patterns_subject_check;
ALTER TABLE public.error_patterns ADD CONSTRAINT error_patterns_subject_check
  CHECK (subject = ANY (ARRAY['mathematics','physics','chemistry','biology','geography','ict','statistics','economics','bangla','english','electronics','astronomy','music']::text[]));

ALTER TABLE public.learning_recommendations DROP CONSTRAINT learning_recommendations_subject_check;
ALTER TABLE public.learning_recommendations ADD CONSTRAINT learning_recommendations_subject_check
  CHECK (subject = ANY (ARRAY['mathematics','physics','chemistry','biology','geography','ict','statistics','economics','bangla','english','electronics','astronomy','music']::text[]));
