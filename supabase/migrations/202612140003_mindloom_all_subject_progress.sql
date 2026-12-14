-- Expand progress tracking to all registered MindLoom subjects.
-- Additive constraint replacement only; existing student data is preserved.
DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['learning_sessions','assessment_attempts','skill_mastery','error_patterns','learning_recommendations'] LOOP
   EXECUTE format('ALTER TABLE public.%I DROP CONSTRAINT IF EXISTS %I', t, t || '_subject_check');
   EXECUTE format('ALTER TABLE public.%I ADD CONSTRAINT %I CHECK (subject IN (''mathematics'',''physics'',''chemistry'',''biology'',''geography'',''ict'',''statistics'',''economics'',''bangla'',''english'',''electronics'',''astronomy'',''music''))', t, t || '_subject_check');
 END LOOP;
END $$;
