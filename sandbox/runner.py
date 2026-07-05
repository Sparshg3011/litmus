import json
import shutil
import subprocess
import uuid
from pathlib import Path

from agent import config
from agent.schemas import RunResult

IMAGE = "repro-sandbox"
TAIL = 8000


def run_pipeline(script: str, data_files: list, timeout: int = 900) -> RunResult:
    # work dir lives under results/ so colima can mount it (macos /var tmp isn't
    # shared into the vm) and so every run leaves an inspectable trail
    name = f"repro-{uuid.uuid4().hex[:8]}"
    work = config.RESULTS_DIR / "runs" / name
    work.mkdir(parents=True)

    (work / "pipeline.py").write_text(script)
    for f in data_files:
        shutil.copy(f, work / Path(f).name)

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
        return RunResult(exit_code=-1, stderr=f"timed out after {timeout}s")

    (work / "stdout.txt").write_text(proc.stdout)
    (work / "stderr.txt").write_text(proc.stderr)

    result = None
    out_file = work / "result.json"
    if out_file.exists():
        try:
            result = json.loads(out_file.read_text())
        except json.JSONDecodeError:
            pass
    return RunResult(
        exit_code=proc.returncode,
        stdout=proc.stdout[-TAIL:],
        stderr=proc.stderr[-TAIL:],
        result=result,
        run_dir=str(work),
    )
