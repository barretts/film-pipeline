# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Read first

- [AGENTS.md](AGENTS.md) holds the working limits and they are binding: one bounded request, render only when asked (one low-resolution run), stop after 15 minutes or the first completed render, report defects and stop, never hand-edit generated scenes, prompts, media or takes, fix problems in the generator instead.
- [TAKEFIVE-INTERNALS.md](TAKEFIVE-INTERNALS.md) is the machine contract (launchers, tests, runtimes, cache keys, run-folder layout). Correct a line there when it stops matching the source.
- [PRODUCER-GAPS.md](PRODUCER-GAPS.md) lists what is *not* known before producing a new film. Do not re-derive it; update an entry when it closes.
- [README.md](README.md), [TakeFive/README.md](TakeFive/README.md), [THE-CROSSING-REVIEW.md](THE-CROSSING-REVIEW.md) and [THE-CROSSING-EXECUTION.md](THE-CROSSING-EXECUTION.md) describe the current reference production and how it was made. [TIPS-AND-TRICKS.md](TIPS-AND-TRICKS.md) covers briefing the director.
- `.agents/skills/takefive-{script,director,blender,flux3,review}/` are task playbooks with reference notes and checker scripts. Read the matching `SKILL.md` before writing a screenplay, directing, staging in Blender, directing FLUX 3 endpoints or reviewing footage.

Preserve the active photo library (`TakeFive\work\direct-guide\last-gear-noise010-tdpcajpc`), `TakeFive\output\actors` and accepted media and takes. Handoffs give absolute Windows paths to the film and the comparison.

## Environment

Production runs on a Windows PC at `F:\film-pipeline`, from PowerShell in `TakeFive\`. Everything executable depends on the untracked `TakeFive\runtime\` folder (vendored Python at `runtime\inference-env\Scripts\python.exe`, private ComfyUI, model weights) and on untracked media under `TakeFive\work\`. A clone without `runtime\` can read and edit source but cannot run launchers or the test suite. Media, weights and `.env`/`*.key` files are gitignored.

There is no install step, `pyproject.toml`, CI, linter or `pytest`. `TakeFive\requirements.txt` is not the runtime manifest; `runtime\inference-packages.txt` is.

## Commands

All from `F:\film-pipeline\TakeFive`. Always use the vendored interpreter with `-B`.

~~~powershell
# Health check (about 4 s). Does not check the external Ume runtime.
.\Check-Studio.cmd

# Full test suite: stdlib unittest; both PYTHONPATH and -t tests are required
$env:PYTHONPATH = "$PWD"
.\runtime\inference-env\Scripts\python.exe -B -m unittest discover -s tests -t tests

# One file, one test
.\runtime\inference-env\Scripts\python.exe -B -m unittest discover -s tests -t tests -p test_allowance.py
.\runtime\inference-env\Scripts\python.exe -B -m unittest discover -s tests -t tests -p test_h3.py -k some_test_name

# Print the proposed Blender direction request; no paid call
.\Make-Film.cmd .\examples\floodline\the-crossing.txt
~~~

- Never run a test file directly (`python tests\test_x.py`): most files have no `unittest.main()` guard, so it exits 0 having run nothing.
- The suite is not green at HEAD. TAKEFIVE-INTERNALS.md records the baseline (25 errors from fixtures moved to `overflow\`, 2 unrelated failures). Compare against that baseline instead of expecting zero failures.
- The full production command is in [TakeFive/README.md](TakeFive/README.md). It makes paid DeepSeek calls on a cache miss and uses the GPU, so it falls under the render rule in AGENTS.md.

## Architecture

Pipeline: **script → DeepSeek direction (OpenRouter) → animated Blender scene → local FLUX 3 endpoint stills → local MiniMax H3 video and sound → edit**. DeepSeek is the only cloud step; Blender, FLUX, H3 and assembly are local.

Three source roots under `TakeFive\`, with no packaging and heavy `sys.path` mutation:

- `generation\` — flat scripts that import each other bare (`import h3`, `from make_film import exclusive`). `make_film.py` is the entry point behind `Make-Film.cmd` and `Make-Episode.cmd`; `direct_guide.py` and `build_direct_guide.py` request and build the directed Blender scene; `direct_production.py` drives the direct Blender-to-film path; `flux3.py` makes endpoint stills; `h3.py` makes video and audio; `local_engine.py` starts the private ComfyUI.
- `steering\` — Blender-side scene construction and the OpenRouter clients.
- `takefive\` — the only real package (screenplay parsing, staging, casting, review, finishing, `doctor`). It is not upstream of the others: several modules import `steering`.
- `assets\source\` builds the Blender prop library. `steering\furniture.py` and `assets\source\furniture.py` share a basename; whichever root is earlier on `sys.path` wins.

Things that span files and are easy to get wrong:

- **The `Make-Film` CLI is assembled from three parsers** (`make_film.py`, `episodes.py`, `direct_guide.py`). A flag missing from one file is probably defined in another.
- **Spend is opt-in.** Without `--direct-photos` or `--direct-sequence`, a direction cache miss stops and asks for review. `--reviewed-prompts` reuses approved prompts with no paid call. A changed payload on a paid stage raises and asks for a fresh `--out` instead of re-billing. `--submit` past `--through plan` also needs `--run-generated`, because the Blender Python that DeepSeek returns then runs unreviewed.
- **Every stage is content-addressed** with receipts, and cache hits are re-verified. Run folders are `work\direct-guide\<out>\film-<key[:16]>\`. The top-level film key does **not** hash `direct_guide_video.py`, `story_pictures.py`, `h3.py`, `episodes.py` or `takefive\*`: after editing those, the cached film is returned unless the hand-maintained version string in the `digest(...)` call is bumped.
- **Two ComfyUI runtimes.** H3 uses a private child process on an ephemeral port, started by the pipeline. FLUX 3 uses an external Ume install hardcoded to `E:/ume` on `127.0.0.1:8188`, which must be started by hand and be idle. A green `Check-Studio` says nothing about Ume.
- **`generation\README.md` and `steering\README.md` describe older routes** (LTX-2.3 / FLUX.2 klein, CPU steering draft) and reference launchers that now live in the archive.

## Archive

`overflow\before-the-crossing\` holds every pre-Crossing project, launcher, film and handoff, with `MOVED.csv` mapping original to archived paths. Archived docs keep their pre-move paths. Restore a project and its dependencies before running an archived launcher. `inbox\` and `Last-Gear-Originals\` hold source material and benchmark comparisons for the current production.
