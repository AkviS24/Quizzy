"""CSRF protection tests for cookie-authenticated API requests."""

from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken


class CSRFSecurityTests(APITestCase):
    """Verify unsafe API requests require a valid Django CSRF token."""

    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)
        self.user = User.objects.create_user(
            username="csrf-user",
            password="Testpassword123!",
        )

    def get_csrf_token(self):
        response = self.client.get("/api/csrf/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("csrftoken", response.cookies)
        return response.json()["csrfToken"]

    def set_auth_cookies(self):
        refresh = RefreshToken.for_user(self.user)
        self.client.cookies["quizzy_refresh_token"] = str(refresh)
        self.client.cookies["quizzy_access_token"] = str(refresh.access_token)

    def test_csrf_endpoint_sets_cookie_and_returns_token(self):
        response = self.client.get("/api/csrf/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("csrftoken", response.cookies)
        self.assertTrue(response.json()["csrfToken"])

    def test_login_rejects_request_without_csrf_token(self):
        response = self.client.post(
            "/api/login/",
            {"username": "csrf-user", "password": "Testpassword123!"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_login_accepts_valid_csrf_token(self):
        csrf_token = self.get_csrf_token()
        response = self.client.post(
            "/api/login/",
            {"username": "csrf-user", "password": "Testpassword123!"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_registration_rejects_request_without_csrf_token(self):
        response = self.client.post(
            "/api/register/",
            {
                "username": "new-user",
                "email": "new-user@example.test",
                "password": "Testpassword123!",
                "confirmed_password": "Testpassword123!",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_refresh_rejects_request_without_csrf_token(self):
        refresh = RefreshToken.for_user(self.user)
        self.client.cookies["quizzy_refresh_token"] = str(refresh)

        response = self.client.post("/api/token/refresh/")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_logout_rejects_request_without_csrf_token(self):
        self.set_auth_cookies()

        response = self.client.post("/api/logout/")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_logout_accepts_valid_csrf_token(self):
        csrf_token = self.get_csrf_token()
        self.set_auth_cookies()

        response = self.client.post(
            "/api/logout/",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_authenticated_safe_request_does_not_require_csrf_token(self):
        self.set_auth_cookies()

        response = self.client.get("/api/quizzes/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
