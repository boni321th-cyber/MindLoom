"""Deployment preflight: the Vercel Python function must import and expose API routes."""
import unittest


class VercelEntrypointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from api.index import app
        cls.app = app

    def test_fastapi_app_is_exported(self):
        self.assertEqual(self.app.title, "MindLoom API")

    def test_required_api_routes_are_registered(self):
        paths = {getattr(route, "path", "") for route in self.app.routes}
        required = {
            "/api/health",
            "/api/health/libraries",
            "/api/lesson",
            "/api/progress",
            "/api/assessment/generate",
            "/api/assessment/submit",
        }
        self.assertTrue(required.issubset(paths), f"Missing routes: {sorted(required - paths)}")


if __name__ == "__main__":
    unittest.main()
