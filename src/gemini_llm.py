"""Gemini API wrapper with the same call() and Reply as llm.LLM, for the second-provider extension (D-036).

Free-tier limits are handled here: a per-minute limit, a busy model or a dropped connection is retried
with backoff, and a used-up daily quota stops the run (QuotaExhausted), which a rerun on a later day continues.
"""
import os
import re
import time
from pathlib import Path

import httpx2

from llm import Budget, Reply, StopRun, cost_usd, thinking_off

RETRY_CODES = (429, 500, 503)
NETWORK_ERRORS = (httpx2.TransportError, ConnectionError)   # the SDK sends requests through httpx2
MAX_ATTEMPTS = 8
MAX_DELAY_S = 120.0


class QuotaExhausted(StopRun):
    pass


def _error_details(err) -> list[dict]:
    body = getattr(err, "details", None)
    if not isinstance(body, dict):
        return []
    return body.get("error", body).get("details", []) or []


def is_daily_quota(err) -> bool:
    """True when a 429 names a per-day quota."""
    for d in _error_details(err):
        if str(d.get("@type", "")).endswith("QuotaFailure"):
            if any("PerDay" in str(v.get("quotaId", "")) for v in d.get("violations", [])):
                return True
    return False


def retry_delay(err, attempt: int) -> float:
    """The server's suggested wait if it gives one, else exponential backoff from 2 s, capped."""
    for d in _error_details(err):
        if str(d.get("@type", "")).endswith("RetryInfo"):
            m = re.match(r"([\d.]+)s", str(d.get("retryDelay", "")))
            if m:
                return min(float(m.group(1)) + 1.0, MAX_DELAY_S)
    return min(2.0 * 2 ** attempt, MAX_DELAY_S)


def to_parts(content) -> list:
    """A string, or parts: str -> text, Path -> PNG image."""
    from google.genai import types
    if isinstance(content, str):
        return [content]
    return [types.Part.from_bytes(data=Path(p).read_bytes(), mime_type="image/png") if isinstance(p, Path) else p
            for p in content]


def finish_reason(resp) -> str:
    """Lower-case finish reason of the first candidate, e.g. 'stop', 'max_tokens', 'safety'."""
    cands = getattr(resp, "candidates", None) or []
    reason = getattr(cands[0], "finish_reason", None) if cands else None
    if reason is None:
        return "no_candidate"
    return str(getattr(reason, "value", reason)).lower()


def reply_text(resp) -> str:
    try:
        return resp.text or ""
    except ValueError:  # blocked or empty candidate
        return ""


class GeminiLLM:
    def __init__(self, model_cfg: dict, client=None, sleep=time.sleep):
        self.model = model_cfg["name"]
        self.max_tokens = model_cfg.get("max_tokens", 16000)
        self.thinking = model_cfg.get("thinking", False)
        self.min_interval = 60.0 / model_cfg["rpm"] if model_cfg.get("rpm") else 0.0
        self.sleep, self.last_call = sleep, None
        if client is None:
            from google import genai
            client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        self.client = client

    def request_kwargs(self, content) -> dict:
        config = {"max_output_tokens": self.max_tokens}
        if not self.thinking:
            config["thinking_config"] = thinking_off(self.model)
        return {"model": self.model, "contents": to_parts(content), "config": config}

    def _pace(self):
        if self.min_interval and self.last_call is not None:
            wait = self.min_interval - (time.monotonic() - self.last_call)
            if wait > 0:
                self.sleep(wait)
        self.last_call = time.monotonic()

    def _generate(self, kw):
        from google.genai import errors
        for attempt in range(MAX_ATTEMPTS):
            self._pace()
            try:
                return self.client.models.generate_content(**kw)
            except errors.APIError as e:
                if e.code == 429 and is_daily_quota(e):
                    raise QuotaExhausted(f"{self.model}: daily free-tier quota used up") from e
                if e.code not in RETRY_CODES or attempt == MAX_ATTEMPTS - 1:
                    raise
                delay = retry_delay(e, attempt)
                print(f"    {e.code} {e.status}; retrying in {delay:.0f} s")
                self.sleep(delay)
            except NETWORK_ERRORS as e:
                if attempt == MAX_ATTEMPTS - 1:
                    raise
                delay = min(2.0 * 2 ** attempt, MAX_DELAY_S)
                print(f"    network error ({type(e).__name__}); retrying in {delay:.0f} s")
                self.sleep(delay)

    def call(self, content, *, budget: Budget) -> Reply:
        """One user turn. Same contract as llm.LLM.call; thinking_tokens counts Gemini's thought tokens.

        Gemini leaves thoughts_token_count out when the model did not think, so a missing count is 0.
        output_tokens is answer plus thought tokens, matching how Claude bills thinking.
        """
        budget.check()
        resp = self._generate(self.request_kwargs(content))
        u = resp.usage_metadata
        thoughts = (u.thoughts_token_count or 0) if u is not None else None
        inp = (u.prompt_token_count or 0) if u is not None else 0
        out = ((u.candidates_token_count or 0) + (thoughts or 0)) if u is not None else 0
        usd = cost_usd(self.model, inp, out)
        budget.add(usd)
        return Reply(reply_text(resp), finish_reason(resp), inp, out, usd,
                     getattr(resp, "response_id", None), thoughts)
