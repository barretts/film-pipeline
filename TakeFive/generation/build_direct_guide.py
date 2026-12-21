"""Build and reopen an unrendered Blender guide from reviewed Python."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import mkdtemp

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from takefive.script import WORK, binary, dump

DRIVER = ROOT / "steering" / "direct_guide_scene.py"
METADATA_PREFIX = "TAKEFIVE_GUIDE "


def run_blender(blender, arguments, log):
    command = [
        blender, "--background", "--factory-startup", "--disable-autoexec",
        "--python-exit-code", "2", *arguments,
    ]
    with log.open("wb") as output:
        result = subprocess.run(command, cwd=log.parent, stdin=subprocess.DEVNULL,
                                stdout=output, stderr=subprocess.STDOUT)
    if result.returncode:
        raise ValueError(f"Blender exited with code {result.returncode}. See {log}")


def build(source, blender, expected_seconds=None):
    runs = WORK / "direct-guide"
    runs.mkdir(parents=True, exist_ok=True)
    folder = Path(mkdtemp(prefix="build-", dir=runs))
    original = folder / "generated.py"
    original.write_bytes(source.read_bytes())
    blend = folder / "guide.blend"
    print(f"Build folder {folder}", flush=True)
    run_blender(blender, ["--python", str(DRIVER), "--", str(original), str(blend)], folder / "build.log")
    if not blend.is_file():
        raise ValueError(f"Blender did not save {blend}. See {folder / 'build.log'}")

    log = folder / "reopen.log"
    run_blender(blender, [str(blend), "--python", str(DRIVER), "--"], log)
    records = [line[len(METADATA_PREFIX):] for line in log.read_text(encoding="utf-8", errors="replace").splitlines()
               if line.startswith(METADATA_PREFIX)]
    if len(records) != 1:
        raise ValueError(f"Could not confirm the guide reopened. See {log}")
    metadata = json.loads(records[0])
    dump(folder / "guide.json", metadata)
    seconds = metadata["duration_seconds"]
    if expected_seconds is not None and not math.isclose(seconds, expected_seconds, abs_tol=1e-6):
        raise ValueError(f"Guide duration is {seconds:g} s. Expected {expected_seconds:g} s. Saved guide at {blend}")
    print(f"Verified {blend} ({metadata['frames']} frames, {seconds:g} seconds)")
    return blend


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Reviewed Blender Python script")
    parser.add_argument("--blender", type=Path, help="Path to the existing Blender executable")
    parser.add_argument("--expect-seconds", type=float, help="Check the duration of the reopened guide")
    args = parser.parse_args()
    if args.expect_seconds is not None and (not math.isfinite(args.expect_seconds) or args.expect_seconds <= 0):
        parser.error("--expect-seconds must be finite and positive")
    try:
        build(args.source.resolve(strict=True), str(args.blender.resolve(strict=True)) if args.blender
              else binary("blender"), args.expect_seconds)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
