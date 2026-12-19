"""Qısa testlər (şifahi müdafiədə göstərmək üçün): pytest -q"""
import random

import pytest

from src import extract
from src.extract import ExtractError, RetryPolicy, backoff_delay, fetch_page, parse_retry_after


class FakeResp:
    def __init__(self, code, headers=None, body=None):
        self.status_code, self.headers, self._body = code, headers or {}, body or {"items": []}
        self.text = "{}"

    def json(self):
        return self._body


class FakeSession:
    def __init__(self, codes):
        self.codes, self.calls = list(codes), 0

    def get(self, *a, **k):
        self.calls += 1
        code = self.codes.pop(0)
        return FakeResp(code, {"Retry-After": "2"} if code == 429 else {}, {"items": [1]})


def test_backoff_grows_and_is_capped():
    p = RetryPolicy(base_delay=1, max_delay=8)
    rng = random.Random(1)
    d = [backoff_delay(i, p, rng) for i in range(1, 8)]
    assert all(x <= 8 for x in d) and d[0] <= 1 and d[3] >= 4


def test_retry_after_parsing():
    assert parse_retry_after("2") == 2.0
    assert parse_retry_after(None) is None


def test_retries_then_succeeds_and_honors_retry_after():
    waits = []
    s = FakeSession([429, 503, 200])
    payload, _ = fetch_page(s, "2026-11-01", 1, policy=RetryPolicy(max_retries=5), sleep=waits.append)
    assert s.calls == 3 and payload["items"] == [1]
    assert waits[0] >= 2.0          # 429 -> Retry-After=2 hörmət edildi


def test_gives_up_after_max_retries():
    s = FakeSession([503] * 3)
    with pytest.raises(ExtractError):
        fetch_page(s, "2026-11-01", 1, policy=RetryPolicy(max_retries=2), sleep=lambda w: None)
    assert s.calls == 3


def test_404_is_not_retried():
    s = FakeSession([404])
    with pytest.raises(ExtractError):
        fetch_page(s, "2026-11-01", 1, sleep=lambda w: None)
    assert s.calls == 1
