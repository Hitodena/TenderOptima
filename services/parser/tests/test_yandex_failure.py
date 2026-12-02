"""What the admin sees when Yandex refuses, and the 429 back-off."""

from yandex_parser import _backoff, _remember, describe_failure


def test_the_refusal_is_described() -> None:
    failure: dict = {}
    _remember(failure, 429, '{"code": 8, "message": "Too many requests"}')
    assert describe_failure(failure).startswith("status=429:")
    assert "Too many requests" in describe_failure(failure)


def test_no_response() -> None:
    failure: dict = {}
    _remember(failure, None, "timeout")
    assert describe_failure(failure) == "no response: timeout"
    assert describe_failure({}) == ""


def test_backoff_grows() -> None:
    assert [_backoff(a) for a in (1, 2, 3, 4)] == [30, 60, 60, 60]
