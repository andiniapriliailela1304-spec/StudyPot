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
