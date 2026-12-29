from types import SimpleNamespace

import pytest

import httpx
from openai import RateLimitError

from kafeo.llm import make_llm


def fake_client(headers, seen):
    def create(**kwargs):
        seen.update(kwargs)
        done = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="ok"))])
        return SimpleNamespace(headers=headers, parse=lambda: done)
    completions = SimpleNamespace(with_raw_response=SimpleNamespace(create=create))
    return SimpleNamespace(chat=SimpleNamespace(completions=completions))


def test_every_request_disables_fallbacks():
    seen = {}
    assert make_llm(fake_client({}, seen), "groq-fast")([]) == "ok"
    assert seen["extra_body"] == {"disable_fallbacks": True}


def test_an_answer_coming_from_a_fallback_model_is_refused():
    llm = make_llm(fake_client({"x-litellm-attempted-fallbacks": "1"}, {}), "groq-fast")
    with pytest.raises(RuntimeError):
        llm([])


def rate_limit(message, headers=None):
    response = httpx.Response(429, headers=headers or {}, request=httpx.Request("POST", "http://x"))
    return RateLimitError(message, response=response, body=None)


def flaky_client(errors):
    ok = fake_client({}, {})
    create = ok.chat.completions.with_raw_response.create

    def flaky(**kwargs):
        if errors:
            raise errors.pop(0)
        return create(**kwargs)
    ok.chat.completions.with_raw_response.create = flaky
    return ok


@pytest.mark.parametrize("error, wait", [
    (rate_limit("Please try again in 6s. Need more"), 7),
    (rate_limit("try again in 1m2.5s"), 63.5),
    (rate_limit("No deployments available. Try again in 60 seconds"), 61),
    (rate_limit("try again in 450ms"), 1.45),
    (rate_limit("slow down", {"retry-after": "12"}), 13),
    (rate_limit("slow down"), 20),
])
def test_rate_limit_waits_as_asked_then_retries(error, wait):
    waits = []
    assert make_llm(flaky_client([error]), "m", sleep=waits.append)([]) == "ok"
    assert waits == [pytest.approx(wait)]


def test_gives_up_after_four_retries():
    waits = []
    llm = make_llm(flaky_client([rate_limit("try again in 6s") for _ in range(9)]), "m", sleep=waits.append)
    with pytest.raises(RateLimitError):
        llm([])
    assert len(waits) == 4


def test_does_not_wait_for_a_daily_quota():
    waits = []
    llm = make_llm(flaky_client([rate_limit("try again in 14m3s")]), "m", sleep=waits.append)
    with pytest.raises(RateLimitError):
        llm([])
    assert waits == []
