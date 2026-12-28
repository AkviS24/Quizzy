"""JWT authentication using HTTP-only cookies with CSRF protection."""

from django.middleware.csrf import CsrfViewMiddleware
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework_simplejwt.authentication import JWTAuthentication

from .functions import is_access_token_revoked


class CSRFCheck(CsrfViewMiddleware):
    """Return CSRF rejection reasons instead of an HTTP response."""

    def _reject(self, request, reason):
        return reason


class CookieJWTAuthentication(JWTAuthentication):
    """Authenticate cookie JWTs and protect unsafe requests against CSRF."""

    def enforce_csrf(self, request):
        """Apply Django's CSRF validation to every unsafe API request."""
        check = CSRFCheck(lambda current_request: None)
        check.process_request(request)
        reason = check.process_view(request, None, (), {})
        if reason:
            raise PermissionDenied(f"CSRF Failed: {reason}")

    def authenticate(self, request):
        """Validate CSRF first, then authenticate and check token revocation."""
        self.enforce_csrf(request)
        access_token = request.COOKIES.get("quizzy_access_token")

        if not access_token:
            return None

        validated_token = self.get_validated_token(access_token)

        if is_access_token_revoked(validated_token["jti"]):
            raise AuthenticationFailed("Access token has been revoked.")

        return self.get_user(validated_token), validated_token
