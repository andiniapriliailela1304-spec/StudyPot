from retry_fallback.service import execute_with_fallback


def run(errors):
    calls, delays = [], []

    def primary():
        calls.append(1)
        if errors:
            raise errors.pop(0)
        return "ok"

    result = execute_with_fallback(primary, lambda: "fallback", "test", sleep=delays.append)
    return result, len(calls), delays


def test_success_first_try():
    assert run([]) == ("ok", 1, [])


def test_recovers_after_temporary_failure():
    assert run([TimeoutError()]) == ("ok", 2, [0.25])


def test_non_retryable_goes_straight_to_fallback():
    assert run([ValueError()]) == ("fallback", 1, [])


def test_retries_three_times_then_uses_fallback():
    result, attempts, delays = run([TimeoutError(), TimeoutError(), TimeoutError(), TimeoutError()])
    assert result == "fallback"
    assert attempts == 4  # satu percobaan awal + tiga retry
    assert delays == [0.25, 0.5, 1.0]


def test_retry_limit_cannot_exceed_three():
    import pytest
    with pytest.raises(ValueError, match="antara 0 dan 3"):
        execute_with_fallback(lambda: "ok", lambda: "fallback", "test", max_retries=4, sleep=lambda _: None)


def test_fallback_error_is_propagated():
    import pytest
    def fail():
        raise RuntimeError("fallback unavailable")
    with pytest.raises(RuntimeError, match="fallback unavailable"):
        execute_with_fallback(lambda: (_ for _ in ()).throw(TimeoutError()), fail, "test", max_retries=0, sleep=lambda _: None)
