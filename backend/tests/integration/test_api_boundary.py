import unittest
from unittest.mock import patch
from uuid import uuid4

from httpx import ASGITransport, AsyncClient

from app.config import settings
from app.auth import Principal
from app.main import app
from app.models import Role


class ApiBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()

    async def test_health_is_public(self):
        response = await self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    async def test_api_requires_bearer_token(self):
        response = await self.client.get("/api/me")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"], "Bearer token required")

    async def test_student_is_denied_instructor_dashboard(self):
        student = Principal(uuid4(), Role.student, "Student")
        with (
            patch("app.auth.engine", object()),
            patch("app.auth.Session"),
            patch("app.auth.resolve_principal", return_value=student),
        ):
            response = await self.client.get(
                "/api/instructor/dashboard",
                headers={"Authorization": "Bearer test-token"},
            )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["detail"], "Insufficient role")

    async def test_cors_preflight_does_not_require_authentication(self):
        response = await self.client.options(
            "/api/courses/00000000-0000-0000-0000-000000000000/materials",
            headers={
                "Origin": settings.frontend_origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["access-control-allow-origin"], settings.frontend_origin)

    async def test_course_and_material_routes_are_published_in_openapi(self):
        paths = app.openapi()["paths"]

        self.assertIn("/api/courses/{course_id}", paths)
        self.assertIn("/api/courses/{course_id}/materials", paths)
        self.assertIn("/api/materials/{material_id}/download", paths)
        self.assertIn("/api/courses/{course_id}/quizzes", paths)
        self.assertIn("/api/quizzes/{quiz_id}/student-questions", paths)
        self.assertIn("/api/quizzes/{quiz_id}/attempts", paths)
        self.assertIn("/api/attempts/{attempt_id}/submit", paths)
        self.assertIn("/api/student/progress", paths)
        self.assertIn("multipart/form-data", paths["/api/courses/{course_id}/materials"]["post"]["requestBody"]["content"])


if __name__ == "__main__":
    unittest.main()
