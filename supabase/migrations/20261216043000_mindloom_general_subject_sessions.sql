-- Permit a general-topic lesson to retain its real context in the student roadmap.
ALTER TABLE public.learning_sessions
  DROP CONSTRAINT IF EXISTS learning_sessions_subject_check;

ALTER TABLE public.learning_sessions
  ADD CONSTRAINT learning_sessions_subject_check
  CHECK (subject = ANY (ARRAY[
    'mathematics','physics','chemistry','biology','geography','ict',
    'statistics','economics','bangla','english','electronics','astronomy',
    'music','general'
  ]));
