"""Step 10e: the Gemini wrapper without spending quota; a fake client stands in for the API."""
import json
from types import SimpleNamespace

import pytest
import yaml
from google.genai import errors
from shapely import affinity

import run as run_module
from gemini_llm import GeminiLLM, QuotaExhausted, is_daily_quota, retry_delay
from geometry import geometry_to_svg
from groundtruth import ROOT, load_countries, load_reference
from llm import LLM, Budget, make_llm
from render import drawing_png
from shapely.geometry import box

MODEL = {"name": "gemini-3.6-flash", "max_tokens": 16000, "effort": "high", "thinking": False}


def response(text="OK", thoughts=None, reason="STOP"):
    return SimpleNamespace(
        text=text, response_id="resp_test",
        candidates=[SimpleNamespace(finish_reason=SimpleNamespace(value=reason))],
        usage_metadata=SimpleNamespace(prompt_token_count=300, candidates_token_count=900,
                                       thoughts_token_count=thoughts))


def rate_limited(delay="3s", per_day=False):
    quota = "GenerateRequestsPerDayPerProjectPerModel" if per_day else "GenerateRequestsPerMinutePerProjectPerModel"
    return errors.ClientError(429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message": "quota", "details": [
        {"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{"quotaId": quota}]},
        {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": delay}]}})


class FakeGemini:
    """Replies in order from `script` (a response or an exception), then draws the requested country."""

    def __init__(self, script=(), thoughts=None):
        self.script, self.thoughts, self.requests = list(script), thoughts, []
        self.models = self

    def generate_content(self, **kw):
        self.requests.append(kw)
        if self.script:
            step = self.script.pop(0)
            if isinstance(step, Exception):
                raise step
            return step
        text = "\n".join(p for p in kw["contents"] if isinstance(p, str))
        if "<rating>" in text:
            return response("<reason>fine</reason><rating>6</rating>", self.thoughts)
        name = next(c["name"] for c in load_countries() if f"outline of {c['name']} " in text)
        spec = next(c for c in load_countries() if c["name"] == name)
        svg = geometry_to_svg(affinity.scale(load_reference(spec), 1.1, 1.0))
        return response(f"<critique>- fine</critique>\n{svg}" if "<critique>" in text else svg, self.thoughts)


def test_make_llm_picks_the_provider():
    assert isinstance(make_llm(MODEL, client=FakeGemini()), GeminiLLM)
    assert isinstance(make_llm({"name": "claude-haiku-5-5"}, client=object()), LLM)


def test_request_turns_thinking_off_and_sends_the_image(tmp_path):
    png = drawing_png(box(0, 0, 2, 1), tmp_path / "d.png", {"size_px": 64, "fill": "#9ab6d6", "stroke": "#1f2d3d"})
    kw = GeminiLLM(MODEL, client=FakeGemini()).request_kwargs([png, "Describe it."])
    assert kw["model"] == "gemini-3.6-flash"
    assert kw["config"] == {"max_output_tokens": 16000, "thinking_config": {"thinking_budget": 0}}
    image, text = kw["contents"]
    assert image.inline_data.mime_type == "image/png" and image.inline_data.data == png.read_bytes()
    assert text == "Describe it."
    assert "thinking_config" not in GeminiLLM({**MODEL, "thinking": True}, client=FakeGemini()).request_kwargs("hi")["config"]


def test_reply_counts_tokens_and_thinking():
    llm = GeminiLLM(MODEL, client=FakeGemini([response("hi"), response("hi", thoughts=250)]))
    a, b = llm.call("x", budget=Budget(1.0)), llm.call("x", budget=Budget(1.0))
    assert (a.text, a.stop_reason, a.input_tokens, a.output_tokens, a.thinking_tokens) == ("hi", "stop", 300, 900, 0)
    assert (b.output_tokens, b.thinking_tokens) == (1150, 250)  # thoughts are part of output, as for Claude
    assert a.cost_usd == 0 and a.request_id == "resp_test"


def test_rate_limit_is_retried_after_the_suggested_delay():
    waits = []
    llm = GeminiLLM(MODEL, client=FakeGemini([rate_limited("3s"), errors.ServerError(503, {"error": {}}),
                                               response("done")]), sleep=waits.append)
    assert llm.call("x", budget=Budget(1.0)).text == "done"
    assert waits == [4.0, 4.0]  # suggested 3 s + 1 s margin; then backoff for attempt 1 (2 * 2)


def test_dropped_connection_is_retried():
    import httpx2
    waits = []
    llm = GeminiLLM(MODEL, client=FakeGemini([httpx2.ReadError("connection aborted"), response("done")]),
                    sleep=waits.append)
    assert llm.call("x", budget=Budget(1.0)).text == "done" and waits == [2.0]


def test_daily_quota_stops_and_other_errors_raise():
    assert is_daily_quota(rate_limited(per_day=True)) and not is_daily_quota(rate_limited())
    assert retry_delay(errors.ServerError(503, {"error": {}}), 10) == 120.0  # capped
    with pytest.raises(QuotaExhausted):
        GeminiLLM(MODEL, client=FakeGemini([rate_limited(per_day=True)]), sleep=lambda s: None).call(
            "x", budget=Budget(1.0))
    bad = errors.ClientError(400, {"error": {"code": 400, "status": "INVALID_ARGUMENT", "message": "no"}})
    with pytest.raises(errors.ClientError):
        GeminiLLM(MODEL, client=FakeGemini([bad]), sleep=lambda s: None).call("x", budget=Budget(1.0))


def test_rpm_spaces_calls():
    waits = []
    llm = GeminiLLM({**MODEL, "rpm": 60}, client=FakeGemini([response(), response()]), sleep=waits.append)
    llm.call("x", budget=Budget(1.0))
    llm.call("x", budget=Budget(1.0))
    assert len(waits) == 1 and 0 < waits[0] <= 1.0


@pytest.fixture
def cfg_file(tmp_path, monkeypatch):
    cfg = yaml.safe_load((ROOT / "configs" / "default.yaml").read_text(encoding="utf-8"))
    cfg["runs_dir"] = str(tmp_path / "runs")
    path = tmp_path / "cfg.yaml"
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    monkeypatch.setattr(run_module, "ROOT", tmp_path)
    return path


def read_log(tmp_path, run):
    return [json.loads(line) for line in (tmp_path / "runs" / run / "calls.jsonl").read_text(encoding="utf-8").splitlines()]


def test_runner_logs_a_gemini_trial(cfg_file, tmp_path):
    fake = FakeGemini()
    run_module.main(["--config", str(cfg_file), "--model", "gemini-3.6-flash", "--countries", "Poland", "--samples", "1",
                     "--conditions", "C0", "C1"], client=fake)
    rows = read_log(tmp_path, "main_gemini-3.6-flash")
    assert len(rows) == 2 + 3 * 2 == len(fake.requests)  # round 0 + judge, 3 x (revise + judge)
    assert all(r["model"] == "gemini-3.6-flash" and r["cost_usd"] == 0 and r["thinking_tokens"] == 0 for r in rows)
    draws = [r for r in rows if r["call_type"] != "judge"]
    assert all(r["valid"] and 0.8 < r["iou"] < 1 for r in draws)
    assert all(r["judge_rating"] == 6 for r in rows if r["call_type"] == "judge")


def test_runner_stops_cleanly_on_daily_quota(cfg_file, tmp_path, capsys):
    args = ["--config", str(cfg_file), "--model", "gemini-3.6-flash", "--countries", "Poland", "--samples", "2",
            "--conditions", "C0"]
    run_module.main(args, client=FakeGemini([response(geometry_to_svg(load_reference(load_countries()[0]))),
                                             rate_limited(per_day=True)]))
    assert "daily free-tier quota" in capsys.readouterr().out
    assert len(read_log(tmp_path, "main_gemini-3.6-flash")) == 1  # the finished call is kept
    run_module.main(args, client=FakeGemini())  # a later rerun finishes the rest
    assert len(read_log(tmp_path, "main_gemini-3.6-flash")) == 4
