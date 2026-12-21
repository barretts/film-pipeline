"""Prepare a direct direction request for an editable Blender animation."""
import argparse
import json
from pathlib import Path


BLENDER_INSTRUCTIONS = (
    "Return self-contained Blender Python source for an editable animated scene. "
    "Use the writer's brief to direct the scene, movement and cameras. "
    "Set the frame range, playback rate and active camera. "
    "If you cut between cameras, bind them to Blender timeline markers. "
    "Return only Python source. The local runner will save the Blender file. "
    "Do not save or render anything in the source you return."
)


def main():
    parser = argparse.ArgumentParser(
        description="Print the proposed DeepSeek messages for a Blender guide to standard output."
    )
    parser.add_argument("script", type=Path, help="The writer's UTF-8 prompt file")
    args = parser.parse_args()

    try:
        prompt = args.script.read_bytes().decode("utf-8")
    except (OSError, UnicodeError) as exc:
        parser.error(f"Could not read {args.script} as UTF-8. {exc}")
    if not prompt.strip():
        parser.error(f"The prompt file is empty or contains only whitespace. {args.script}")

    messages = [
        {"role": "system", "content": BLENDER_INSTRUCTIONS},
        {"role": "user", "content": prompt},
    ]
    print(json.dumps({"messages": messages}, indent=2))


if __name__ == "__main__":
    main()
