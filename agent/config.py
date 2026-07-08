import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"

MODEL = os.getenv("REPRO_MODEL", "claude-sonnet-5")
MAX_ATTEMPTS = 4

# how the sandbox runs a pipeline: "docker" (network-isolated throwaway
# container, the local default) or "subprocess" (a resource-capped child
# process, for hosts without docker — reduced isolation, see sandbox.runner)
SANDBOX_MODE = os.getenv("SANDBOX_MODE", "docker")

# the public "bring your own paper" explorer runs model-generated code from an
# uploaded pdf. an optional shared token locks it down; uploads are size-capped
# and live runs are bounded so an open deployment can't be run up as a bill.
ADHOC_TOKEN = os.getenv("ADHOC_TOKEN", "")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))
MAX_LIVE_RUNS = int(os.getenv("MAX_LIVE_RUNS", "4"))
