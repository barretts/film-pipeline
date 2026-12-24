"""Unified USD budget ledger with pre-flight reservation locks across all paid API providers.

Generalizes steering/openrouter_client.py::budgeted_request so paid director, TTS,
still-image, and video API calls share one atomic spending cap under work/budget.json.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
from typing import Any, Iterator
from uuid import uuid4


class BudgetExceededError(ValueError):
    """Raised before a paid API call when spent + reserved + estimate > cap_usd."""


class BudgetLedger:
    def __init__(self, ledger_path: Path, cap_usd: float):
        if not math.isfinite(cap_usd) or cap_usd < 0:
            raise ValueError(f"Budget cap must be a finite nonnegative USD amount, got {cap_usd!r}")
        self.path = Path(ledger_path)
        self.cap_usd = float(cap_usd)

    def _lock_path(self) -> Path:
        return self.path.with_suffix(self.path.suffix + ".lock")

    def _read_entries(self) -> dict[str, Any]:
        if not self.path.is_file():
            return {"version": 1, "entries": {}}
        return json.loads(self.path.read_text(encoding="utf-8-sig"))

    def _write_entries(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_name(f".{self.path.name}.{uuid4().hex}.tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, self.path)

    @contextmanager
    def _exclusive(self) -> Iterator[None]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        lock = self._lock_path()
        fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        try:
            yield
        finally:
            os.close(fd)
            lock.unlink(missing_ok=True)

    def totals(self) -> dict[str, float]:
        data = self._read_entries()
        spent = 0.0
        reserved = 0.0
        for item in data["entries"].values():
            if item.get("status") == "settled":
                spent += float(item["actual_usd"])
            else:
                reserved += float(item["reserved_usd"])
        return {
            "spent_usd": round(spent, 6),
            "reserved_usd": round(reserved, 6),
            "committed_usd": round(spent + reserved, 6),
            "remaining_usd": round(max(0.0, self.cap_usd - spent - reserved), 6),
        }

    def reserve(self, provider: str, stage: str, estimate_usd: float, *, request_id: str | None = None) -> str:
        """Atomically reserve an upper-bound USD estimate before issuing a paid HTTP request."""
        if not math.isfinite(estimate_usd) or estimate_usd < 0:
            raise ValueError(f"Invalid estimate_usd: {estimate_usd!r}")
        token = request_id or uuid4().hex
        with self._exclusive():
            data = self._read_entries()
            if token in data["entries"]:
                return token
            committed = sum(
                float(e["actual_usd"] if e.get("status") == "settled" else e["reserved_usd"])
                for e in data["entries"].values()
            )
            if committed + estimate_usd > self.cap_usd + 1e-9:
                raise BudgetExceededError(
                    f"Budget cap ${self.cap_usd:.4f} exceeded: committed ${committed:.4f} + estimate ${estimate_usd:.4f}"
                )
            data["entries"][token] = {
                "provider": provider,
                "stage": stage,
                "reserved_usd": round(estimate_usd, 6),
                "actual_usd": None,
                "status": "reserved",
                "utc": datetime.now(timezone.utc).isoformat(),
            }
            self._write_entries(data)
        return token

    def settle(self, token: str, actual_usd: float, *, provider_receipt_id: str | None = None) -> None:
        """Replace a reservation with the provider's actual billed cost (including failed/rejected calls)."""
        if not math.isfinite(actual_usd) or actual_usd < 0:
            raise ValueError(f"Invalid actual_usd: {actual_usd!r}")
        with self._exclusive():
            data = self._read_entries()
            if token not in data["entries"]:
                raise KeyError(f"Unknown budget reservation token: {token}")
            entry = data["entries"][token]
            entry["actual_usd"] = round(actual_usd, 6)
            entry["status"] = "settled"
            if provider_receipt_id:
                entry["provider_receipt_id"] = provider_receipt_id
            self._write_entries(data)

    def release(self, token: str) -> None:
        """Release a reservation only when the request was definitively rejected pre-billing (e.g. HTTP 400/401)."""
        with self._exclusive():
            data = self._read_entries()
            data["entries"].pop(token, None)
            self._write_entries(data)
