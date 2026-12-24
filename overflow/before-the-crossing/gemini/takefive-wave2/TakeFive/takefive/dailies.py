"""Generate a self-contained offline review.html dailies cockpit for any episode revision."""
from __future__ import annotations

import argparse
from html import escape
import json
from pathlib import Path
from typing import Any


def _load_json(path: Path, default: Any = None) -> Any:
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _rel(project: Path, target: Path) -> str | None:
    if not target.is_file():
        return None
    try:
        return target.resolve().relative_to(project.resolve()).as_posix()
    except ValueError:
        return target.as_posix()


def build_review_html(project: Path) -> Path:
    """Compile an episode revision directory into an interactive offline review.html."""
    project = project.resolve()
    scene = _load_json(project / "scene.json", {"title": project.name, "shots": []})
    run = _load_json(project / "run.json", {})
    selection = _load_json(project / "take-selection.json", {"attempts": {}, "selected": {}})
    motion = _load_json(project / "motion.json", {"shots": {}})
    reuse_map = _load_json(project / "reuse.json", {})

    edit_dir = project / run["edit"] if run.get("edit") else None
    total_gpu_wh = run.get("gpu_board_wh")
    peak_mib = run.get("peak_board_mib")
    api_usd = run.get("api_cost_usd", 0.0)
    lip_mode = run.get("lip_sync", "native")

    cards_html: list[str] = []
    for shot in scene.get("shots", []):
        sid = shot["id"]
        mshot = motion.get("shots", {}).get(sid, {})
        model_tag = mshot.get("model", "ref2va")
        seed = mshot.get("seed", "")
        attempts = selection.get("attempts", {}).get(sid, [])
        chosen_idx = selection.get("selected", {}).get(sid, 0)
        chosen = attempts[chosen_idx] if attempts and chosen_idx < len(attempts) else {}
        insp = chosen.get("inspection", {})
        dlg = insp.get("dialogue", {})
        reuse_info = reuse_map.get(sid, {})

        # Badges
        badges = [f'<span class="badge model">{escape(str(model_tag))}</span>']
        if reuse_info.get("motion") and reuse_info["motion"] != "generated":
            badges.append('<span class="badge ok">reused</span>')
        if dlg.get("speech_warning"):
            badges.append(f'<span class="badge warn">{escape(dlg["speech_warning"])}</span>')
        elif "zero_lag" in dlg:
            badges.append(f'<span class="badge ok">sync r={dlg["zero_lag"]:.2f}</span>')
        if insp.get("possible_cuts"):
            badges.append(f'<span class="badge warn">jump@{insp["possible_cuts"][0]}</span>')

        opening_rel = _rel(project, project / "looks" / f"{sid}.png")
        guide_rel = _rel(project, project / "blocking" / "guides" / f"{sid}.mp4")
        clip_rel = _rel(project, edit_dir / "shots" / f"{sid}.mp4") if edit_dir else None

        media_cells = []
        if opening_rel:
            media_cells.append(
                f'<div class="cell"><div class="lbl">Opening Still</div>'
                f'<img src="{escape(opening_rel, quote=True)}" loading="lazy"></div>'
            )
        if guide_rel:
            media_cells.append(
                f'<div class="cell"><div class="lbl">Blender Guide</div>'
                f'<video src="{escape(guide_rel, quote=True)}" controls muted loop playsinline></video></div>'
            )
        if clip_rel:
            media_cells.append(
                f'<div class="cell"><div class="lbl">Selected Take (#{chosen_idx + 1})</div>'
                f'<video src="{escape(clip_rel, quote=True)}" controls loop playsinline></video></div>'
            )

        retake_cmd = f"--retake {sid}={int(seed) + 1 if str(seed).isdigit() else 9001}"
        restage_cmd = f"--restage {sid}=9001"
        action_text = shot.get("action", "")
        lines_text = " / ".join(
            f"{d.get('speaker', '')}: \"{d.get('text', '')}\"" for d in shot.get("dialogue", [])
        )

        cards_html.append(f"""
        <section class="shot" data-shot="{escape(sid)}">
          <header>
            <h2>{escape(sid)} <small>{escape(shot.get("place", ""))} · {escape(shot.get("camera", ""))}</small></h2>
            <div class="badges">{"".join(badges)}</div>
          </header>
          <p class="desc">{escape(action_text)}</p>
          {f'<p class="lines">{escape(lines_text)}</p>' if lines_text else ''}
          <div class="media">{"".join(media_cells)}</div>
          <div class="actions">
            <button onclick="copyCmd(this, '{escape(retake_cmd, quote=True)}')">Copy {escape(retake_cmd)}</button>
            <button onclick="copyCmd(this, '{escape(restage_cmd, quote=True)}')">Copy {escape(restage_cmd)}</button>
          </div>
        </section>""")

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>TakeFive Dailies — {escape(scene.get("title", project.name))}</title>
<style>
  :root {{ --bg:#0f1318; --card:#171d26; --fg:#e8eef5; --muted:#93a4b8; --accent:#4ea1ff; --ok:#2ea043; --warn:#d29922; }}
  body {{ margin:0; padding:24px; background:var(--bg); color:var(--fg); font:14px/1.5 system-ui,Segoe UI,sans-serif; }}
  .top {{ display:flex; flex-wrap:wrap; justify-content:space-between; align-items:baseline; border-bottom:1px solid #263140; padding-bottom:14px; margin-bottom:20px; }}
  .stats {{ display:flex; gap:16px; color:var(--muted); font-size:13px; }}
  .shot {{ background:var(--card); border:1px solid #263140; border-radius:10px; padding:16px; margin-bottom:18px; }}
  .shot header {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; }}
  .shot h2 {{ margin:0; font-size:17px; }}
  .shot h2 small {{ color:var(--muted); font-weight:400; margin-left:8px; }}
  .badges {{ display:flex; gap:6px; flex-wrap:wrap; }}
  .badge {{ padding:2px 8px; border-radius:99px; font-size:12px; background:#263140; }}
  .badge.ok {{ background:rgba(46,160,67,.22); color:#7ee787; }}
  .badge.warn {{ background:rgba(210,153,34,.22); color:#f2cc60; }}
  .badge.model {{ background:rgba(78,161,255,.18); color:#79c0ff; }}
  .desc {{ color:#c9d6e5; margin:8px 0 4px; }}
  .lines {{ color:#f0d49b; margin:4px 0 12px; font-style:italic; }}
  .media {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(220px, 1fr)); gap:12px; margin:12px 0; }}
  .cell {{ background:#0b0e12; padding:8px; border-radius:8px; text-align:center; }}
  .lbl {{ font-size:11px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); margin-bottom:6px; }}
  img, video {{ max-width:100%; max-height:420px; border-radius:6px; background:#000; }}
  .actions {{ display:flex; gap:8px; flex-wrap:wrap; margin-top:8px; }}
  button {{ background:#222c3a; color:var(--fg); border:1px solid #35455a; border-radius:6px; padding:6px 10px; cursor:pointer; font-size:12px; }}
  button:hover {{ border-color:var(--accent); }}
</style>
</head>
<body>
  <div class="top">
    <div>
      <h1 style="margin:0;font-size:22px">{escape(scene.get("title", project.name))}</h1>
      <div style="color:var(--muted);font-size:13px">Revision {escape(project.name)} · Lip-Sync: {escape(str(lip_mode))}</div>
    </div>
    <div class="stats">
      <span>Shots: {len(scene.get("shots", []))}</span>
      <span>GPU Energy: {total_gpu_wh if total_gpu_wh is not None else "n/a"} Wh</span>
      <span>Peak VRAM: {peak_mib if peak_mib is not None else "n/a"} MiB</span>
      <span>API Spend: ${api_usd:.4f}</span>
    </div>
  </div>
  {"".join(cards_html)}
  <script>
    function copyCmd(btn, text) {{
      navigator.clipboard.writeText(text);
      const old = btn.textContent;
      btn.textContent = "Copied!";
      setTimeout(() => btn.textContent = old, 1200);
    }}
  </script>
</body>
</html>
"""
    out = project / "review.html"
    out.write_text(html, encoding="utf-8")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision", type=Path, help="Episode revision directory containing scene.json")
    args = parser.parse_args()
    print(build_review_html(args.revision))


if __name__ == "__main__":
    main()
