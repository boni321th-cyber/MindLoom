-- Persist each generated lesson with its student's learning session.
ALTER TABLE public.learning_sessions
  ADD COLUMN IF NOT EXISTS lesson_content jsonb NOT NULL DEFAULT '{}'::jsonb;

ALTER TABLE public.learning_sessions
  ADD CONSTRAINT learning_sessions_lesson_content_object_check
  CHECK (
    jsonb_typeof(lesson_content) = 'object'
    AND pg_column_size(lesson_content) <= 262144
  );

GRANT INSERT (lesson_content)
  ON TABLE public.learning_sessions TO authenticated;
