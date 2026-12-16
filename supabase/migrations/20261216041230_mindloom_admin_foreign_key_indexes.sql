-- Add indexes for admin audit and platform-settings foreign keys.
CREATE INDEX IF NOT EXISTS admin_audit_log_admin_user_id_idx
  ON public.admin_audit_log (admin_user_id);

CREATE INDEX IF NOT EXISTS platform_settings_updated_by_idx
  ON public.platform_settings (updated_by);
