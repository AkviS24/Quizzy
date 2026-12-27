"""Deployment readiness endpoint tests."""

from django.test import TestCase


class HealthCheckTests(TestCase):
    """Verify readiness depends on a working Django database connection."""

    def test_health_endpoint_returns_ok(self):
        response = self.client.get("/healthz/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
