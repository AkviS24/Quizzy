"""Apply the Quizzy CSRF integration to the pinned upstream frontend."""

from pathlib import Path
import sys


auth_file = Path(sys.argv[1])
source = auth_file.read_text(encoding="utf-8")


def replace_once(old, new, description):
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(
            f"Expected exactly one match for {description}, found {count}."
        )
    source = source.replace(old, new, 1)


csrf_helper = """async function getCsrfToken() {
  const response = await fetch(`${API_BASE_URL}csrf/`, {
    method: "GET",
    credentials: "include",
  });
  if (!response.ok) {
    throw new Error("Unable to obtain CSRF token");
  }
  const data = await response.json();
  return data.csrfToken;
}

"""
replace_once(
    "async function loginUser(event) {",
    csrf_helper + "async function loginUser(event) {",
    "loginUser insertion point",
)

content_headers = """headers: {
        "Content-Type": "application/json",
      },"""
csrf_headers = """headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": await getCsrfToken(),
      },"""
if source.count(content_headers) != 3:
    raise SystemExit(
        "Expected exactly three JSON request header blocks for login, "
        "registration and logout."
    )
source = source.replace(content_headers, csrf_headers)

replace_once(
    """method: "POST",
      credentials: "include",
    });""",
    """method: "POST",
      credentials: "include",
      headers: {
        "X-CSRFToken": await getCsrfToken(),
      },
    });""",
    "refresh-token request",
)

old_api_fetch = """async function apiFetch(endpoint, options = {}) {
  const doRequest = () =>
    fetch(`${API_BASE_URL}${endpoint}`, {
      credentials: "include",
      method: options.method || "GET",
      body: options.body,
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
    });

  let response = await doRequest();

  if (response.status === 401 || response.status === 403) {
    const refreshed = await refreshToken();
    if (!refreshed) {
      window.location.href = "/pages/login.html";
      return null;
    }

    response = await doRequest();

    if (response.status === 401 || response.status === 403) {
      window.location.href = "/pages/login.html";
      return null;
    }
  }

  return response;
}"""
new_api_fetch = """async function apiFetch(endpoint, options = {}) {
  const doRequest = async () => {
    const method = options.method || "GET";
    const headers = {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    };

    if (!["GET", "HEAD", "OPTIONS", "TRACE"].includes(method.toUpperCase())) {
      headers["X-CSRFToken"] = await getCsrfToken();
    }

    return fetch(`${API_BASE_URL}${endpoint}`, {
      credentials: "include",
      method,
      body: options.body,
      headers,
    });
  };

  let response = await doRequest();

  if (response.status === 401 || response.status === 403) {
    const refreshed = await refreshToken();
    if (!refreshed) {
      window.location.href = "/pages/login.html";
      return null;
    }

    response = await doRequest();

    if (response.status === 401 || response.status === 403) {
      window.location.href = "/pages/login.html";
      return null;
    }
  }

  return response;
}"""
replace_once(old_api_fetch, new_api_fetch, "apiFetch implementation")

auth_file.write_text(source, encoding="utf-8")
