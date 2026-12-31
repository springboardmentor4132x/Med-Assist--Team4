"""Reads Module 3's prediction over HTTP. Configure with environment variables (no code change needed):
  MODULE3_URL      base URL of Module 3, e.g. http://localhost:9000   (unset = Module 3 not connected)
  MODULE3_PATH     path template, default /api/v1/predictions/{symptom_assessment_id}   (a GUESS: set Module 3's real one)
  MODULE3_TIMEOUT  seconds, default 3
The signed-in user's Authorization header is forwarded. Only GET by assessment id; no health data is sent in the request.
Whatever comes back is validated by prediction_adapter; this class never interprets it."""
import logging
from urllib.parse import quote

import httpx

log = logging.getLogger("risk_assessment")
DEFAULT_PATH = "/api/v1/predictions/{symptom_assessment_id}"
MAX_BYTES = 1_000_000


class PredictionServiceError(Exception):
    """Module 3 could not be used (down, slow, refused). The message is safe to show and store."""


class HttpPredictionProvider:
    def __init__(self, base_url: str, path_template: str = DEFAULT_PATH, timeout: float = 3.0, auth_header: str | None = None, transport=None):
        if not base_url.startswith(("http://", "https://")):
            raise ValueError("MODULE3_URL must start with http:// or https://")
        if not path_template.startswith("/") or "{symptom_assessment_id}" not in path_template:
            raise ValueError("MODULE3_PATH must start with / and contain {symptom_assessment_id}")
        self.base, self.path, self.timeout, self.auth, self.transport = base_url.rstrip("/"), path_template, timeout, auth_header, transport

    def fetch(self, user_id: int, assessment_id: str):
        if not assessment_id or ".." in assessment_id or "/" in assessment_id:
            raise PredictionServiceError("Invalid symptom assessment reference.")
        url = self.base + self.path.format(symptom_assessment_id=quote(assessment_id, safe=""))
        headers = {"Accept": "application/json", **({"Authorization": self.auth} if self.auth else {})}
        try:
            with httpx.Client(timeout=self.timeout, transport=self.transport, follow_redirects=False) as c:
                r = c.get(url, headers=headers)
        except httpx.HTTPError as e:
            log.warning("module 3 unreachable (%s)", type(e).__name__)
            raise PredictionServiceError("The prediction service could not be reached.")
        if r.status_code == 404:
            return None                                    # no prediction exists (yet): normal, not an error
        if r.status_code in (401, 403):
            log.warning("module 3 rejected the request (%s)", r.status_code)
            raise PredictionServiceError("The prediction service rejected the request.")
        if r.status_code >= 400:
            log.warning("module 3 error status %s", r.status_code)
            raise PredictionServiceError("The prediction service returned an error.")
        if len(r.content) > MAX_BYTES:
            return "oversized response"                    # not a dict: the adapter marks it invalid
        try:
            return r.json()
        except ValueError:
            return "not json"                              # the adapter marks it invalid
