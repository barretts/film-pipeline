# TakeFive upgrade log

## Baseline, 19 December 2026

Production starts at 1585453 on a 16 GiB RTX 4060 Ti. Existing series, film
copies and their receipts stay in place. The current director pilot already
supports native H3 dialogue, word cuts and reuse of neighboring decisions.
See [director results](director-results.md) for the visual and audio controls.

| Existing revision | Elapsed | GPU board | Peak MiB | Reused motion |
| --- | ---: | ---: | ---: | ---: |
| The Guest 19bb2df5b0e77209 | 21.61 s | 0.011 Wh | 989 | 8/8 |
| Last Train 186670371596edce | 13.80 s | 0.011 Wh | 989 | 5/5 |
| Six Minutes 974b75249ecd0b6d | 4320.66 s | 139.02 Wh | 15896 | 5/21 |

The first two rows are cached replays. The third includes 16 generated takes.
Do not compare the first two directly to cold generation.

## Proposal review

Read Carbon and Neon alongside the chat exports and the installed code.
The pre-wave transcript includes copies of earlier source. The three drop-in
bundles and the later generators describe different interfaces.

- All 112 baseline tests passed. Standalone Wave 1, 2 and 3 passed 6, 5 and
  5 tests respectively in the inference environment.
- Parsed the five generator files without executing their build or deletion
  commands. The first embeds invalid Python in voice_providers and audio.
  The second prints environment information. Extracted the final three
  generators' 14 replacements into an isolated copy alongside the bundles.
  Wave 1 tests there could not import FRAME from the replacement voice module.
  Two H3 fixture tests also lacked the original film folders in that copy.
- Reject the cleanup script. It deletes entire folders without verifying
  duplicates, contains a split path and moves useful launchers.
- Adopt scene cast scoping, named beats, better audio conversion, persistent
  set layouts, camera-aware portraits, local checks and review pages.
- Adapt reuse across the entire pipeline. The proposed ID alone leaves
  positional filenames in FLUX and H3 graph hashes and receipt lookups.
  Verify voice, staging, guide and reference content before reusing a take.
- Benchmark pacing, local expressive voices, clay mouth motion, GPU caching,
  guided sampling and local direction independently. No vendor speed or
  quality claims are acceptance evidence.
- Keep the existing paid text limit and receipt history. The proposed ledger
  can release a settled entry and its example providers do not all reserve
  before billing. Keep paid media off. Check actual installed node contracts
  before using the proposed RefMod graph.
- Defer wholesale schema migration, remote image providers, package moves
  and model training. These add dependencies without demonstrating a better
  episode. Preserve offline replay.

## Changes and checks

Beat names now survive renumbering through direction, image and motion
seeds, guide comparison, edit reports and shot-specific controls. The FLUX
and H3 cache compares actual input bytes per node and preserves legacy lookup.
The existing eight-shot DeepSeek file still validates offline. The local
benchmark now resolves its scratch directory before changing process folders.

The installed audio.cpp and Kokoro Q8_0 generated two distinct mono 24 kHz
performances. The Guest rehearsal with af_heart and am_michael produced nine
lines across eight shots in 465 frames. H3 gets dry speech at 48 kHz.
Natural timing follows the recording. A classic option preserves the old
Piper treatment. GPU trials use separate job directories, fixed model inputs
and independent energy measurements.

Whisper base.en ran in an isolated CPU process, aligning the Kokoro word
“my” to 0.32 s within Eli's recording. Free transcription of the full mix
estimated 0.305 s after the scheduled onset. The reference-reading method
cut at 0.48 s. The new alignment is opt-in. One full-mix transcription
confused “I know” with “No”, but the isolated recording transcribed as
written. Never use a transcript alone as a lip movement check.

### Four-shot H3 trial

Used the first four Last Train cuts (39 frames each), fixed images, guides,
seeds and audio. Each run generated all four videos in its own cache.

| Schedule | Wall seconds | Prompt seconds | Peak MiB | Board Wh |
| --- | ---: | ---: | ---: | ---: |
| Original order, safe | 352.66 | 269.05 | 15860 | 4.8464 |
| Grouped, retained models | 212.26 | 188.68 | 15843 | 4.4886 |

PyAV decoded all 156 frames and NumPy found exact RGB equality for each pair.
No black frames, frozen takes or suspected cuts. The second run was 39.8%
shorter overall and used 7.4% less GPU board energy. Warm filesystem caches
and startup time may explain some of the difference. This is one preview
trial. Keep safe mode available and record the operating mode with each job.
Trial folders under `work/upgrade-checks` are control/478c14ef06fec5ee and
batch/d83a5e1c91681d77.

### Local production checks

Run `Check-Studio.cmd` in TakeFive to list local dependencies, remaining disk,
and free GPU memory. Add `--deep` for H3 and FL2VA checkpoint hashes or
`--json` for tools. On this machine all 27 initial checks passed, including
the optional face, voice and timing tools. Free VRAM changes during each
render. The check never starts a server or downloads a missing model.

The bundled CPU model returned a valid eight-shot Guest plan on its second
attempt. Its first answer had a control character inside JSON. Use
`--director-model local` for constrained scene decisions. With
`--reuse-unchanged` it gets only changed beats and neighboring context.
After repeated invalid responses the launcher identifies the fallback
in the log and records the rules in director.json.

## Implementation order

1. Beat identity, scene cast, dependency checks and take-bound framing.
2. Dialogue pacing, timing handles, local voices and word cuts.
3. Measure H3 scheduling, memory and quality profiles.
4. Persistent room layouts, camera geometry, handoffs and endpoints.
5. Review, selective repair and local environment checks.
6. Actor views, local direction and spending controls.
7. Compare The Guest, continue The Spare Key, then produce two connected
   original episodes of at least 60 seconds each. Log commands, actual costs,
   visible issues and any unverified capabilities.
