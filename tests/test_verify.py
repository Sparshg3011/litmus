from agent.schemas import RunResult, Verdict
from agent.verify import check


def ok(value):
    return RunResult(exit_code=0, result={"metric": "acc", "value": value})


def test_within_tolerance_reproduces():
    assert check(ok(63.1), 62.4, 3.0) == Verdict.REPRODUCED


def test_outside_tolerance_fails():
    assert check(ok(70.0), 62.4, 3.0) == Verdict.NOT_REPRODUCED


def test_crash_is_error():
    run = RunResult(exit_code=1, stderr="boom")
    assert check(run, 62.4, 3.0) == Verdict.ERROR


def test_missing_result_is_error():
    assert check(RunResult(exit_code=0), 62.4, 3.0) == Verdict.ERROR


def test_non_numeric_value_is_error():
    assert check(RunResult(exit_code=0, result={"value": "n/a"}), 62.4, 3.0) == Verdict.ERROR
