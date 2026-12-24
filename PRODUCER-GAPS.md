# Producer knowledge gaps

What I did not know that kept me from being fully confident producing a film solo. Not a bug list, and not the facts I already recorded in [TakeFive internals](TAKEFIVE-INTERNALS.md) — this file is only the missing knowledge: unresolved premises, unmeasured numbers, contracts the repo states but does not resolve, and decisions that are not mine to make.

Stamped at commit `f012152` (2026-12-22). Read `Verdict` columns literally: **owner** means I need a decision, **GPU** means I need a measured observation, **source** means the answer is in code or docs and I have not found it yet.

## Verdict up front

Three gaps gate a solo film: **G16** (authoring the per-production Blender contract), **G11** (whether identity survives many cuts), **G01** (no acceptance threshold exists to produce against). Close those three and I would take a two-minute film alone. The rest are schedule risk and rework risk, not feasibility risk.

## A. Decisions only the owner can make

| Gap | Why it blocks me | Smallest check to close | Cost | Settled by |
|---|---|---|---|---|
| G01 no acceptance threshold | The skills give a failure taxonomy (`takefive-review`) and the reference cut got scores (7/10 workflow, 5/10 film), but nothing defines pass/fail. I cannot self-certify a cut, so every run ends by asking you anyway. | One written bar: identity/seat/prop ownership correct across each cut, camera side stable, no drift in the final second, dominant sound audible through the cut. | 10 min of your writing | owner |
| G02 render authority | `AGENTS.md` says render only when requested and default to one low-resolution run. A 26-shot film needs retakes, which are renders. Under the current limit I stall on every take. | An explicit retake budget per session (e.g. "three retakes per shot, no approval needed, preview resolution"). | one sentence | owner |
| G03 scope authority | 2:00 vs 90 s, landscape vs vertical, reuse the Last Gear look vs author a new one. Each changes the whole plan; I picked one and flagged it, which is a guess wearing a recommendation. | Approve or redirect the *Causeway* plan's three choices. | one reply | owner |
| G04 who starts Ume | I never found a command in this repo that starts Ume or proves the FLUX 3 models are loaded. `Check-Studio.cmd` checks the vendored ComfyUI, not `E:\ume`. If only you can start it, GPU time is scheduled around you, not me. | The start command, or confirmation that I may run it; plus whether `E:\ume` is fixed. | one line | owner |
| G05 key and spend ceiling | The direction key lives at `$HOME\Desktop/second/openrouter.txt` per the execution record. I do not know whether reading it is mine, what the account ceiling is, or whether a 26-shot direction payload is in scope (reference run: \$0.01816 for two shots). | Confirm the path is usable by me and the ceiling. | one line | owner |
| G06 fixture restoration | 25 test errors are deleted fixtures under `overflow/`. Restoring archived data into the tracked tree is your call, not mine. Until it happens I must treat the dialogue, floorplan and episode-continuity subsystems as unverified by execution. | Say restore, or say leave archived. | minutes | owner |
| G07 which engine is canonical for a dialogue film | Two engines are installed and both doctor-green: FLUX 3 + H3 (proven end to end at 6 s, landscape, no dialogue, H3 supplies sound) and `generation/realistic.py` FLUX.2 klein + LTX-2.3 (designed for dialogue and stereo from the original cut, 5 s and 8 s shots, launcher archived). Nothing states which route a dialogue film should take today. | One line: which route is live, which is legacy. | one line | owner |

## B. Numbers nobody has recorded (needs GPU)

| Gap | Why it blocks me | Smallest check to close | Cost | Settled by |
|---|---|---|---|---|
| G08 FLUX wall time per endpoint | Nothing records it: endpoint receipts hold `id`, `key`, `prompt`, `sha256` only. FLUX is likely the largest stage in a 26-shot film (52 stills) and I cannot schedule it. | Time four endpoints during the Gate 1 shot. | included in Gate 1 | GPU |
| G09 H3 cost beyond 72 frames | Measured: 245.49 s for two 72-frame takes at 640×352, `steps: 4`. Every longer-take figure I gave you is `[inferred: linear on frames]`. If scaling is superlinear, 8 s takes change the schedule materially. | One 8 s take in the same folder as a 3 s take; compare wall time. | ~10 min | GPU |
| G10 drift versus take length | The reference review leaves the cause open and notes drift appeared at preview size. I am designing shot length around drift without knowing its growth curve. | Same take rendered at 3 s, 6 s and 8 s, fixed seed, compare the last second against the guide. | ~15 min | GPU |
| G11 the anchor-still hypothesis | Your review's proposal #2 — carry one approved photograph into later stills so identity holds — has never been run. It is the difference between 26 cuts and 12. My whole two-minute structure depends on it. | Gate 1 A/B: one moving shot, identical seed/guide/prompt/padding/sampler, anchor present vs absent. | ~15 min | GPU |
| G12 direction payload size at 26 shots | One DeepSeek pass is built from endpoints, shot beats and per-shot picture maps. Proven at 2 shots; unknown whether a 52-endpoint / 26-shot payload fits, or whether `orientation_conflicts` behaves at that size. | `--direction-only` on the full 26-shot screenplay: text pass only, no frames. | cents | GPU (cheap) |
| G13 vertical end to end | Portrait renders and tests exist, but no finished vertical film is in the tree, and the review calls vertical dialogue and lip sync untested. | One 3-shot vertical proof. | ~20 min | GPU |
| G14 lip sync and episode continuity | `piper` voices, `rhubarb` word timing and `takefive/story_audio.py` are present and doctor-green, but the tests that would prove sync are among the fixture-blind errors, and the reference cut has no dialogue. | Restore fixtures (G06), then one short dialogue shot. | fixtures + ~20 min | owner then GPU |

## C. Contracts the repo states but does not resolve

| Gap | Why it blocks me | Smallest check to close | Cost | Settled by |
|---|---|---|---|---|
| G15 the review entry point does not exist | `takefive-review` tells me to start at `Projects/<series>/eNN/cut-NN/film.mp4` and follow the `published` entry of `TakeFive.json`. Verified: no `Projects/` at either root, and no `TakeFive.json` anywhere outside `overflow/`. So the skill describes an editable-production tree this checkout never published, while real output lives at `work/direct-guide/film-<key>/`. | State which tree is canonical going forward, or have one project published so the pointer resolves. | one line | owner / source |
| G16 authoring the per-production Blender contract | This is the one that decides whether I can work alone. The execution record calls the hand-written inline brief to `direct_guide.from_text` *"the main manual intervention"*: duration, cut frame, camera constraints, seat assignments, tail behavior, object naming, marker conventions. `direct-animation.md` gives the naming conventions (`M_<ID>_FRONT`, `M_<ID>_REAR`, `M_<ID>_TOP`, `M_LENA_HEAD`) but not how to choose a production's mesh prefixes, and the recipe's prefixes belong to the existing Jeep and jungle set. | Write the equivalent brief for one new shot from the skill alone, run `--direction-only`, and check the resulting scene's names against what `guide-export.json` needs. | CPU, ~2 min | source |
| G17 silent prop mis-binding | `check_script.py` bound the reference screenplay's `@Jeep` to catalog id `cinnamon_roll` (a kitchen mesh, `assets/source/kitchen.py:140`) at `Jungle road.bench.seat.center`, with no warning; only the unmatched `Allosaurus` warned. I do not know whether a wrong auto-binding reaches the render when no authored `.blend` is supplied. | Run the checker and diff every binding against the recipe's `references` and mesh prefixes; then confirm which of the two wins in `guide-export.json`. | CPU, ~2 min | source |
| G18 no status line on the second route | `generation/README.md` documents the LTX route and links `..\Generate-Realistic.cmd`, which now lives in `overflow/`. The module is still in place and its models verify, so I cannot tell live from retired. | One status line in that README. | one line | owner |
| G19 cast library provenance | `output/actors` has 18 entries, all named after archived series. I do not know who made those portraits, from what reference, or what made them acceptable — `takefive/casting.py:191` only *freezes* references from finished work. Without provenance I cannot safely add or replace a face. | One paragraph: how a cast entry is created and accepted. | 10 min | owner / source |
| G20 "did this rerun actually rebuild?" | The film cache key omits most pipeline source files and leans on a hand-bumped version string (`direct-blender-film-v6-preview-grid`). The appendix to the execution record shows that bump done as an uncommitted working-tree edit. There is no rule or changelog, so from artifacts alone I cannot tell a rebuild from a reused cut. | Adopt a convention: bump on any stage-file change, or self-hash the stage modules as `episodes.py:412` and `alignment.py:22` already do. | 5 min decision | owner / source |
| G21 hard sound cuts are structural | No crossfade or ambience bed exists in `takefive/finishing.py`, `story_audio.py` or `production.py`; `previous_mix` is used only in the Projects route (`episodes.py:491`, set by `project_edits.py:385`) and there is no `--edit-reference` flag on the direct route. So the reference cut's abrupt ambience is by construction, and 26 cuts means 25 jumps. I did not know whether that is intended style or a missing stage. | Confirm intent; if it is a gap, decide whether a bed stage belongs in the pipeline or in my edit. | one line, or a feature | owner |
| G22 a green receipt is not a correct film | `verify_film` (`takefive/production.py:46-56`) checks frame count, dimensions, 24/1 fps and audio *duration*. Nothing verifies identity, seats, prop ownership or camera side. I need to know what eyeball QC you expect me to run, because the machine will pass an incoherent film. | Agree the review pass I run before calling a cut done (pairs plus cut-adjacent frames is my proposal). | one line | owner |

## D. Operational unknowns

| Gap | Why it blocks me | Smallest check to close | Cost | Settled by |
|---|---|---|---|---|
| G23 who else owns port 8188 | The FLUX stage aborts with `Ume is busy. Resume this run when idle.` I do not know if the studio UI, another agent or you are expected to use it concurrently, so I cannot plan a two-hour session. | One line: exclusive during production, or coordinate how. | one line | owner |
| G24 machine baseline during a long render | Doctor reported 444.7 GiB free and an RTX 4060 Ti with 1393 of 16380 MiB free at check time. I do not know what normally runs beside a render (game, another model, the studio) and therefore cannot predict failure at hour two. | Confirm what must be closed for a long GPU session. | one line | owner |
| G25 what "preserve accepted takes" means mechanically | `AGENTS.md` requires it, and `--reviewed-prompts` reuses approved *direction*, but I found no artifact that marks approved *picture* as accepted so a later run cannot regress it. | Name the mechanism (a folder, a receipt field, a projects entry), or accept that acceptance lives in your head. | one line | owner / source |

## E. Closed while writing this file — do not re-dig

- **EEVEE guide throughput is now measured, not guessed.** `work/direct-guide/the-crossing/film-89d805222379dd22/guide-render.log`: 144 frames finished at `00:40.750`, so ~0.283 s/frame at 1280×704, which projects a 2880-frame guide to ~13.6 min plus startup. Guides render into a `.building-<hash>` scratch folder inside the run folder.
- **A killed run does not deadlock the next one.** `make_film.exclusive` uses `msvcrt.locking(..., LK_NBLCK)`; the `.lock` carrier file stays on disk (three under `work/`) but the OS releases the advisory lock at process exit, and a waiting launch reuses the result.
- **Per-shot audio and a mix exist and are duration-verified.** The run folder holds `mix.wav`; there is simply no crossfade logic anywhere, which is what turns G21 into a design question rather than a mystery.

## F. What I would need to reach full confidence

1. Four owner answers, under a minute each: G01 the acceptance bar, G02 the retake budget, G04 the Ume start command, G07 which engine is canonical.
2. Fifteen minutes of GPU on one shot: settles G11 (the hypothesis the film's shape depends on) and measures G08 in passing; G09 and G12 are within the same session.
3. The fixture restore (G06), which converts four subsystems from "code reviewed" to "tests green" in about a minute of work.
4. One source read I have not yet done, with your go-ahead: G16, authoring a new production's guide contract from the skills alone. It is CPU-only and it is the difference between "I can operate The Crossing" and "I can produce a new film".
