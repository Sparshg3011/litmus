import json
import os
import resource
import shutil
import signal
import subprocess
import sys
import uuid
from pathlib import Path

from agent import config
from agent.schemas import RunResult

IMAGE = "repro-sandbox"
TAIL = 8000
MEM_LIMIT = 2 * 1024 * 1024 * 1024   # 2 GiB address space
CPU_LIMIT = 1800                     # cpu-seconds, backstop under the wall clock
FSIZE_LIMIT = 256 * 1024 * 1024      # 256 MiB per file the pipeline writes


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
    # best-effort caps on the child: address space, cpu-seconds, and the size of
    # any file it writes. these bound runaway generated code; they are not an
    # isolation boundary, so a cap that can't be applied is skipped rather than
    # aborting the run.
    for res_id, cap in (
        (resource.RLIMIT_AS, MEM_LIMIT),
        (resource.RLIMIT_CPU, CPU_LIMIT),
        (resource.RLIMIT_FSIZE, FSIZE_LIMIT),
    ):
        try:
            resource.setrlimit(res_id, (cap, cap))
        except (ValueError, OSError):
            pass


def _run_subprocess(work: Path, timeout: int) -> RunResult:
    # reduced-isolation fallback for hosts without docker. the child gets a
    # scrubbed environment and the resource caps above, in its own process
    # group so a timeout kills the whole tree. unlike docker mode this does NOT
    # isolate the network or filesystem, so only run trusted (or already
    # docker-sandboxed) code here — see the deploy notes in the readme.
    env = {"PATH": os.environ.get("PATH", ""), "HOME": "/tmp", "PYTHONUNBUFFERED": "1"}
    posix = os.name == "posix"
    proc = subprocess.Popen(
        [sys.executable, "pipeline.py"], cwd=work,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env,
        start_new_session=posix, preexec_fn=_limit if posix else None,
    )
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_tree(proc, posix)
        stdout, stderr = proc.communicate()
        return _collect(work, -1, stdout or "", f"timed out after {timeout}s")
    return _collect(work, proc.returncode, stdout or "", stderr or "")


def _kill_tree(proc: subprocess.Popen, posix: bool):
    if posix:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            return
        except (ProcessLookupError, PermissionError, OSError):
            pass
    proc.kill()


def run_pipeline(script: str, data_files: list, timeout: int = 900) -> RunResult:
    work = _prepare(script, data_files)
    if config.SANDBOX_MODE == "subprocess":
        return _run_subprocess(work, timeout)
    return _run_docker(work, timeout)
