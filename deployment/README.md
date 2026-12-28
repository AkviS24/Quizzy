# Quizzy – T-95 On-Demand Deployment

This directory contains the reproducible image recipes and the runtime Compose
definition for the isolated Quizzy demo. It follows the existing Host Agent
contract: the Agent starts the fixed service `quizzy-demo-web` with
`docker compose ... --profile on-demand up -d --no-build quizzy-demo-web`.
The web service starts the backend dependency and becomes healthy only after
the backend readiness endpoint responds.

## Fixed deployment identifiers

| Setting | Value |
|---|---|
| Slug | `quizzy` |
| Compose project | `quizzy-demo` |
| Host Agent service | `quizzy-demo-web` |
| Backend service | `quizzy-demo-backend` |
| Host loopback port | `127.0.0.1:8005` |
| Portfolio route | `/quizzy/` |
| API route | `/quizzy-api/` |
| Auto-stop | 1,800 seconds, managed by the Host Agent |

Port 8005 is the next candidate after the documented demo allocations
(KanMind 8003, El Pollo Loco 8004). It is not yet confirmed free: the host's
current listener and Nginx configuration must be checked before installation.

## Images

The Host Agent deliberately uses `--no-build`. Administrators must build and
verify both images before the Compose file is installed into the root-owned
Host Agent directory.

From the repository root:

```bash
docker build --platform linux/arm64 -f deployment/backend.Dockerfile -t quizzy-demo-backend:2026-12-27 .
docker build --platform linux/arm64 -f deployment/frontend.Dockerfile -t quizzy-demo-web:2026-12-27 .
```

The backend image installs the pinned Deno runtime together with FFmpeg,
PyTorch and Whisper. The Deno installer requires `unzip`, which is included
in the image's OS packages. The frontend build checks out the official
Developer Akademie frontend at the pinned commit
`ae8e8637e39d328e3b8a55670db77f121deffb49`. Its API base URL is rewritten to
the same-origin `/quizzy-api/` prefix and root-absolute asset paths are
scoped below `/quizzy/`. A build-time patch adds CSRF-token retrieval and
sends the token in the `X-CSRFToken` header for unsafe API requests. The
upstream repository remains pinned and is not modified; the patch is kept in
this repository at `deployment/patch-quizly-csrf.py`. The user confirms that
continuing permission for public demo use beyond the course period has been
granted. Preserve the upstream license and attribution files.

## Backend security and readiness

- The application runs with `DEBUG=False`, secure auth cookies, HTTPS
  redirects and HSTS. The initial HSTS max-age is one hour; increase it only
  after the HTTPS route and subdomain behavior have been verified.
- Unsafe API requests are checked by Django's CSRF middleware through the
  configured cookie authentication class, including login, registration,
  refresh and logout. The `GET /api/csrf/` endpoint issues the CSRF cookie
  and returns a masked token for the same-origin frontend. The frontend sends
  that token in `X-CSRFToken`; the authentication JWT cookies remain
  HTTP-only.
- Django trusts the `X-Forwarded-Proto: https` header from the internal
  reverse-proxy hop. The backend and frontend healthchecks set this header for
  their internal readiness requests so HTTPS redirects do not cause false
  healthcheck failures.
- Quizzy currently has no email-sending feature. Django's `MAILERS` setting
  is explicitly empty, rather than retaining the development-only console
  mailer. If email functionality is added later, configure a production SMTP
  mailer and test it separately.
- The backend image uses Python 3.12, FFmpeg, Deno, PyTorch and Whisper.
  ARM64 build success and real transcription performance still require CI/build
  verification on the target architecture; no runtime readiness is claimed here.

## Host preparation (not performed)

Create the following directories on the T-95 with owner/group UID/GID 10001 and
restrictive permissions (for example 0750):

- `/srv/storage/webhosting/projects/Quizzy/data`
- `/srv/storage/webhosting/projects/Quizzy/whisper-cache`

The database and downloaded Whisper model cache persist across demo stops.
Temporary audio is created in the container's `/tmp` and is discarded when
the container stops. No user media is persisted by the current application.

Place this Compose file and a root-owned `.env` file in the Host Agent's
project directory. The environment file must contain generated values for
`SECRET_KEY` and `GEMINI_API_KEY`; do not commit it. The application must
run with `DEBUG=False`, secure auth cookies and the listed allowed hosts.

The service publishes only on loopback. Both services use a dedicated user-defined
bridge network. The backend needs outbound Internet access for
YouTube retrieval, Gemini requests and initial Whisper model download. If
network egress is unavailable, generation will fail. No secrets are baked into
either image.

## Routes

The outer Nginx route template is in `deployment/nginx-quizzy.conf`. It must be
reviewed against the active T-95 server block before use.

The outer Nginx configuration must:

- proxy `/quizzy/` to `http://127.0.0.1:8005/` while stripping the
  `/quizzy/` prefix;
- proxy `/quizzy-api/` to `http://127.0.0.1:8005/quizzy-api/` without
  stripping that application prefix;
- forward the original Host and `X-Forwarded-Proto` headers;
- leave all existing demo locations unchanged.

The internal Nginx service serves the frontend and forwards only the API and
health paths to the backend.

## Important boundaries

- This is a prepared deployment definition, not permission to deploy or
  activate Quizzy.
- Quizzy remains `disabled` in the Permission Handler until image builds,
  tests, resource usage and server readiness have been verified.
- No server directories, images, Agent configuration, systemd units, Nginx
  files or database records have been changed by this repository work.
- The frontend repository's license/attribution notice must remain included in
  the deployed frontend distribution.
