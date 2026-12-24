#!/usr/bin/env python3
"""Harvest verified TakeFive directing runs into Unsloth Studio ChatML JSONL training pairs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def collect_examples(series_root: Path, skill_prompt: str) -> list[dict[str, Any]]:
    """Scan output/series for completed revisions that have both run.json and scene_direction."""
    examples: list[dict[str, Any]] = []
    for director_file in sorted(series_root.rglob("director.json")):
        rev = director_file.parent
        run_file = rev / "run.json"
        if not run_file.is_file():
            continue
        plan = json.loads(director_file.read_text(encoding="utf-8-sig"))
        sd = plan.get("scene_direction")
        if not sd or not sd.get("decisions"):
            continue
        # Only export runs directed by a real model or explicitly edited/approved
        if sd.get("model") == "local":
            continue
        beats = [
            {
                "id": s["id"],
                "place": s["place"],
                "visible": s["visible"],
                "action": s["action"],
                "props": s.get("props", {}),
                "camera": s["camera"],
                "lines": [{k: l[k] for k in ("id", "speaker", "text", "mode", "delivery")} for l in s.get("lines", [])],
            }
            for s in plan.get("shots", [])
        ]
        user_payload = json.dumps(
            {"cast": list(plan["state"]["people"]), "beats": beats},
            ensure_ascii=False,
        )
        assistant_payload = json.dumps(sd["decisions"], ensure_ascii=False)
        examples.append({
            "messages": [
                {"role": "system", "content": skill_prompt.strip()},
                {"role": "user", "content": user_payload},
                {"role": "assistant", "content": assistant_payload},
            ],
            "meta": {"revision": rev.name, "model": sd.get("model"), "title": plan.get("title", "")},
        })
    return examples


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series_root", type=Path, help="Path to TakeFive/output/series")
    parser.add_argument("--skill", type=Path, default=Path("TakeFive/takefive/scene-direction.md"))
    parser.add_argument("--out", type=Path, default=Path("work/unsloth-director-sft.jsonl"))
    args = parser.parse_args()
    skill_text = args.skill.read_text(encoding="utf-8-sig") if args.skill.is_file() else "Direct this scene."
    rows = collect_examples(args.series_root.resolve(), skill_text)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Exported {len(rows)} approved directing examples -> {args.out}")


if __name__ == "__main__":
    main()
