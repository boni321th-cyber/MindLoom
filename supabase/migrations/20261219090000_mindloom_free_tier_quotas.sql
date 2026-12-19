-- Atomic, account-scoped MindLoom Free Tier usage counters.
-- All periods use UTC. Clients cannot read or modify these counters directly.
CREATE TABLE IF NOT EXISTS public.mindloom_free_tier_usage_daily (
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  usage_date date NOT NULL,
  lessons_used integer NOT NULL DEFAULT 0 CHECK (lessons_used >= 0),
  assessments_used integer NOT NULL DEFAULT 0 CHECK (assessments_used >= 0),
  PRIMARY KEY (user_id, usage_date)
);

CREATE TABLE IF NOT EXISTS public.mindloom_free_tier_usage_monthly (
  user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
  usage_month date NOT NULL,
  lessons_used integer NOT NULL DEFAULT 0 CHECK (lessons_used >= 0),
  assessments_used integer NOT NULL DEFAULT 0 CHECK (assessments_used >= 0),
  PRIMARY KEY (user_id, usage_month)
);

ALTER TABLE public.mindloom_free_tier_usage_daily ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.mindloom_free_tier_usage_monthly ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.mindloom_free_tier_usage_daily FROM anon, authenticated;
REVOKE ALL ON public.mindloom_free_tier_usage_monthly FROM anon, authenticated;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.mindloom_free_tier_usage_daily TO service_role;
GRANT SELECT, INSERT, UPDATE, DELETE ON public.mindloom_free_tier_usage_monthly TO service_role;

CREATE OR REPLACE FUNCTION public.consume_mindloom_free_tier_quota(
  p_action text,
  p_consume boolean DEFAULT true
) RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
  v_user_id uuid := auth.uid();
  v_today date := (now() AT TIME ZONE 'UTC')::date;
  v_month date := date_trunc('month', now() AT TIME ZONE 'UTC')::date;
  v_daily_used integer;
  v_monthly_used integer;
  v_daily_limit integer;
  v_monthly_limit integer;
  v_allowed boolean := true;
  v_reason text := NULL;
BEGIN
  IF v_user_id IS NULL THEN
    RAISE EXCEPTION 'authentication_required' USING ERRCODE = '28000';
  END IF;
  IF p_action NOT IN ('lessons', 'assessments') THEN
    RAISE EXCEPTION 'invalid_usage_action' USING ERRCODE = '22023';
  END IF;

  IF p_action = 'lessons' THEN
    v_daily_limit := 5;
    v_monthly_limit := 50;
  ELSE
    v_daily_limit := 3;
    v_monthly_limit := 30;
  END IF;

  INSERT INTO public.mindloom_free_tier_usage_daily(user_id, usage_date)
  VALUES (v_user_id, v_today)
  ON CONFLICT (user_id, usage_date) DO NOTHING;
  INSERT INTO public.mindloom_free_tier_usage_monthly(user_id, usage_month)
  VALUES (v_user_id, v_month)
  ON CONFLICT (user_id, usage_month) DO NOTHING;

  SELECT CASE WHEN p_action = 'lessons' THEN lessons_used ELSE assessments_used END
    INTO v_daily_used
    FROM public.mindloom_free_tier_usage_daily
    WHERE user_id = v_user_id AND usage_date = v_today
    FOR UPDATE;

  SELECT CASE WHEN p_action = 'lessons' THEN lessons_used ELSE assessments_used END
    INTO v_monthly_used
    FROM public.mindloom_free_tier_usage_monthly
    WHERE user_id = v_user_id AND usage_month = v_month
    FOR UPDATE;

  IF v_daily_used >= v_daily_limit THEN
    v_allowed := false;
    v_reason := 'daily_limit_reached';
  ELSIF v_monthly_used >= v_monthly_limit THEN
    v_allowed := false;
    v_reason := 'monthly_limit_reached';
  ELSIF p_consume THEN
    IF p_action = 'lessons' THEN
      UPDATE public.mindloom_free_tier_usage_daily
        SET lessons_used = lessons_used + 1
        WHERE user_id = v_user_id AND usage_date = v_today;
      UPDATE public.mindloom_free_tier_usage_monthly
        SET lessons_used = lessons_used + 1
        WHERE user_id = v_user_id AND usage_month = v_month;
      v_daily_used := v_daily_used + 1;
      v_monthly_used := v_monthly_used + 1;
    ELSE
      UPDATE public.mindloom_free_tier_usage_daily
        SET assessments_used = assessments_used + 1
        WHERE user_id = v_user_id AND usage_date = v_today;
      UPDATE public.mindloom_free_tier_usage_monthly
        SET assessments_used = assessments_used + 1
        WHERE user_id = v_user_id AND usage_month = v_month;
      v_daily_used := v_daily_used + 1;
      v_monthly_used := v_monthly_used + 1;
    END IF;
  END IF;

  RETURN jsonb_build_object(
    'plan', 'free',
    'action', p_action,
    'allowed', v_allowed,
    'reason', v_reason,
    'used_today', v_daily_used,
    'daily_limit', v_daily_limit,
    'remaining_today', greatest(0, v_daily_limit - v_daily_used),
    'used_this_month', v_monthly_used,
    'monthly_limit', v_monthly_limit,
    'remaining_this_month', greatest(0, v_monthly_limit - v_monthly_used),
    'daily_resets_at', ((v_today + 1)::timestamp AT TIME ZONE 'UTC'),
    'monthly_resets_at', ((v_month + interval '1 month')::timestamp AT TIME ZONE 'UTC')
  );
END;
$$;

REVOKE ALL ON FUNCTION public.consume_mindloom_free_tier_quota(text, boolean)
  FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.consume_mindloom_free_tier_quota(text, boolean)
  TO authenticated, service_role;
