"""Fast local environment & hardware health check: python -m takefive.doctor."""
from __future__ import annotations

import importlib
import json
from pathlib import Path
import shutil
import sys


def run_doctor(root: Path | None = None) -> dict[str, object]:
    root = (root or Path(__file__).resolve().parents[1]).resolve()
    checks: list[dict[str, object]] = []

    def record(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "ok": ok, "detail": detail})

    record("python", sys.version_info >= (3, 11), f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")

    for pkg in ("pydantic", "numpy", "PIL", "scipy", "av"):
        try:
            mod = importlib.import_module(pkg)
            record(f"pkg:{pkg}", True, getattr(mod, "__version__", "installed"))
        except ImportError:
            record(f"pkg:{pkg}", False, "missing")

    for exe in ("ffmpeg", "ffprobe", "blender"):
        found = shutil.which(exe)
        record(f"bin:{exe}", bool(found), found or "not on PATH (check TAKEFIVE_* env)")

    usage = shutil.disk_usage(root)
    free_gb = round(usage.free / (1024 ** 3), 1)
    record("disk_free_gb", free_gb >= 15.0, f"{free_gb} GB free")

    h3_models = root / "runtime" / "h3-models"
    record("h3_installed", (h3_models / "installed.json").is_file(), str(h3_models))
    record("h3_fl2va", (h3_models / "fl2va.json").is_file(), "FL2VA dialogue checkpoint receipt")

    ok = all(c["ok"] for c in checks if not str(c["name"]).startswith("h3_"))
    return {"root": str(root), "ok": ok, "checks": checks}


def main() -> None:
    report = run_doctor()
    print(json.dumps(report, indent=2))
    if not report["ok"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
