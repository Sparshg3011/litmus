import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"

MODEL = os.getenv("REPRO_MODEL", "claude-sonnet-5")
MAX_ATTEMPTS = 4

# how the sandbox runs a pipeline: "docker" (isolated, local default) or
# "subprocess" (a locked-down child process, for hosts without docker)
SANDBOX_MODE = os.getenv("SANDBOX_MODE", "docker")
