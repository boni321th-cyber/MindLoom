"""Keep the Next.js browser Supabase configuration aligned with deployment docs."""
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class FrontendSupabaseConfigurationTests(unittest.TestCase):
    def test_env_example_uses_next_public_browser_key(self):
        example = (ROOT / ".env.example").read_text(encoding="utf-8")
        self.assertIn("NEXT_PUBLIC_SUPABASE_URL=", example)
        self.assertIn("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=", example)
        self.assertNotIn("\nNEXT_SUPABASE_PUBLISHABLE_KEY=", example)

    def test_browser_client_uses_only_browser_safe_key_names(self):
        client = (ROOT / "lib" / "supabase.ts").read_text(encoding="utf-8")
        self.assertIn("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY", client)
        self.assertIn("NEXT_PUBLIC_SUPABASE_ANON_KEY", client)
        self.assertNotIn("SUPABASE_SERVICE_ROLE_KEY", client)
        self.assertNotIn("SUPABASE_SECRET_KEY", client)

    def test_browser_client_persists_and_refreshes_pkce_sessions(self):
        client = (ROOT / "lib" / "supabase.ts").read_text(encoding="utf-8")
        self.assertIn("persistSession: true", client)
        self.assertIn("autoRefreshToken: true", client)
        self.assertIn('flowType: "pkce"', client)


if __name__ == "__main__":
    unittest.main()
