"""Authentication cookie security tests."""

from types import SimpleNamespace

from django.http import HttpResponse
from django.test import SimpleTestCase, override_settings

from auth_app.functions import set_auth_cookies


class AuthCookieSecurityTests(SimpleTestCase):
    """Ensure production cookies remain HTTP-only and same-site."""

    @override_settings(AUTH_COOKIE_SECURE=True)
    def test_auth_cookies_use_secure_http_only_lax_attributes(self):
        response = HttpResponse()
        refresh = SimpleNamespace(access_token="access-token")
        set_auth_cookies(response, refresh)

        for name in ("quizzy_access_token", "quizzy_refresh_token"):
            cookie = response.cookies[name]
            self.assertTrue(cookie["secure"])
            self.assertTrue(cookie["httponly"])
            self.assertEqual(cookie["samesite"], "Lax")
            self.assertEqual(cookie["path"], "/")
