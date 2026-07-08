import json
import os
import resource
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

from agent import config
from agent.schemas import RunResult

IMAGE = "repro-sandbox"
TAIL = 8000
MEM_LIMIT = 2 * 1024 * 1024 * 1024  # 2 GiB


def _prepare(script: str, data_files: list) -> Path:
    # work dir lives under results/ so every run leaves an inspectable trail
    # (and so colima can mount it on macos, where /var tmp isn't shared)
    work = config.RESULTS_DIR / "runs" / f"repro-{uuid.uuid4().hex[:8]}"
    work.mkdir(parents=True)
    (work / "pipeline.py").write_text(script)
    for f in data_files:
        shutil.copy(f, work / Path(f).name)
    return work


def _collect(work: Path, exit_code: int, stdout: str, stderr: str) -> RunResult:
    (work / "stdout.txt").write_text(stdout)
    (work / "stderr.txt").write_text(stderr)
    result = None
    out_file = work / "result.json"
    if out_file.exists():
        try:
            result = json.loads(out_file.read_text())
        except json.JSONDecodeError:
            pass
    return RunResult(
        exit_code=exit_code,
        stdout=stdout[-TAIL:],
        stderr=stderr[-TAIL:],
        result=result,
        run_dir=str(work),
    )


def _run_docker(work: Path, timeout: int) -> RunResult:
    name = work.name
    cmd = [
        "docker", "run", "--rm", "--name", name,
        "--network", "none",
        "--memory", "2g", "--cpus", "2",
        "-v", f"{work}:/work", "-w", "/work",
        IMAGE, "python", "pipeline.py",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "kill", name], capture_output=True)
        return _collect(work, -1, "", f"timed out after {timeout}s")
    return _collect(work, proc.returncode, proc.stdout, proc.stderr)


def _limit():
    try:
        resource.setrlimit(resource.RLIMIT_AS, (MEM_LIMIT, MEM_LIMIT))
    except (ValueError, OSError):
        pass


def _run_subprocess(work: Path, timeout: int) -> RunResult:
    # for hosts without docker: run the pipeline in a child process with a
    # scrubbed environment (no api key to exfiltrate), a memory cap and a
    # timeout. the pipeline only needs the local csv, never the network.
    env = {"PATH": os.environ.get("PATH", ""), "HOME": "/tmp", "PYTHONUNBUFFERED": "1"}
    try:
        proc = subprocess.run(
            [sys.executable, "pipeline.py"],
            cwd=work, capture_output=True, text=True, timeout=timeout,
            env=env, preexec_fn=_limit if os.name == "posix" else None,
        )
    except subprocess.TimeoutExpired:
        return _collect(work, -1, "", f"timed out after {timeout}s")
    return _collect(work, proc.returncode, proc.stdout, proc.stderr)


def run_pipeline(script: str, data_files: list, timeout: int = 900) -> RunResult:
    work = _prepare(script, data_files)
    if config.SANDBOX_MODE == "subprocess":
        return _run_subprocess(work, timeout)
    return _run_docker(work, timeout)
