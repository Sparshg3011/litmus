from agent.schemas import RunResult, Verdict


def check(run: RunResult, claim_value: float, tolerance: float) -> Verdict:
    if run.exit_code != 0 or not run.result:
        return Verdict.ERROR
    value = run.result.get("value")
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return Verdict.ERROR
    if abs(value - claim_value) <= tolerance:
        return Verdict.REPRODUCED
    return Verdict.NOT_REPRODUCED
