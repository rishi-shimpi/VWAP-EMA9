"""The lock on the out-of-sample period.

Real data after the development period can only be loaded once the settings are
frozen, and only while the config and code still match what was frozen.
"""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FREEZE_FILE = ROOT / "results" / "m5_freeze.json"


def fingerprints(root: Path = ROOT) -> dict[str, str]:
    """SHA-256 of the config and of every script that affects a result."""
    paths = [root / "config" / "default.yaml", *(root / "src" / "vwap_ema9").glob("*.py"),
             *(root / "scripts").glob("run_*.py")]
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def changed_since_freeze() -> list[str] | None:
    """Files that differ from the freeze, or None if nothing has been frozen."""
    if not FREEZE_FILE.exists():
        return None
    then, now = json.loads(FREEZE_FILE.read_text())["files"], fingerprints()
    return sorted(k for k in then.keys() | now.keys() if then.get(k) != now.get(k))
