# Rule 51 timings and the U63 smoothness runs (2026-11-29, idle PC)

The owner left the PC idle and asked for the performance work still owed: the timings
that decide whether N11 and N3 may be offered in the desktop (rule 51), highlight fusion's
share of a render (P3b), and the U63 smoothness harness's calibration and real-window
runs. Labels as in `AGENTS.md`. Author-run. Host load is in each arm's line (other
processes' mean share of the CPU during the arm: 3 to 10 %).

## How

`time-arm.py` runs one render shaped like the desktop's (`jobs.rs` `render_command` with
default settings and a retained master): every inherited `STREHL_*` removed, then
`STREHL_UI_PROGRESS=1`, `STREHL_TEMPORAL_ENERGY=off`, `STREHL_FOLD_TRACE=1`,
`STREHL_PIXEL_SHIFT=remosaic`, the fold device and an isolated `STREHL_CACHE_DIR` (one per
stack and alignment, so arms that share an alignment reuse its map, as the desktop's later
renders do). It records the wall time, the engine's stage lines, output hashes and the host
load, then deletes the TIFFs. `run-all.py` ran the arms one at a time; the capture folders
were only read (file counts checked). Engine: release build of `f837bf1b4`
(`5B29BD4A55D5FE57`); the N11 change below was timed with its own build.

Stacks: **s26** `stack-1795713444768-14989` (2026-11-26 dragonfly, 151 four-shot planes,
no refused group), **s28** `stack-1795860804269-14989` (2026-11-28 wing, 216 planes, 10
refused groups), **s29** `stack-1795947971615-23060` (2026-11-29 wing, 216 planes, error
correction off, 106 refused groups, 14 guide frames).

Results: `arms-main.jsonl`, `arms-n11-parallel.jsonl`, `u63/*.json`.

## N11 `refused` (STREHL_PIXEL_SHIFT_ASSEMBLY)

| Stack | Fold | Switch unset | `refused`, as merged | `refused`, after the change below |
| --- | --- | --- | --- | --- |
| s29 (106 refused) | GPU | 46.4, 45.7, 48.5 s | 179.8, 181.1 s | 164.4, 162.2 s |
| s29 | CPU | 249.2 s | 361.5 s | 366.4 s |
| s28 (10 refused) | GPU | 53.5, 52.6, 53.0 s | 90.9, 91.1 s | 69.7, 66.8 s |
| s28 | CPU | 264.6 s | 286.4 s | 274.4 s |
| s26 (none refused) | GPU | 38.0 s | 37.4 s | — |
| s26 | CPU | 193.2 s | 189.9 s | — |

- **Off costs nothing:** on s26 the switch changes neither the time nor the file (same
  SHA-256). VERIFIED.
- **GPU and CPU fold agree under N11:** the same file on s29 and on s28 (one of N11's owed
  items). VERIFIED.
- **What the trace showed:** on the GPU path each decoder thread runs its frame's work on a
  one-thread pool; a refused group's field fit and assembly (about 8 s of work) ran there
  while the fold waited (95 s of the s29 main pass) and the decoder threads idled. Commit
  `207bdfe9c` runs them on the shared pool and registers the field's 12 tiles in parallel.
  Photograph and master pixels identical to the build before on s28 (decoded arrays
  compared). VERIFIED.
- **What remains:** about 1.1 s (s29) to 1.5 s (s28) of render time per refused group on the
  GPU fold. The trace puts it in the assembly's own arithmetic (members 2 to 4: 904 s of
  decoder-thread time on s29 against 84 s unset), not in waiting. That is more than the
  irreducible work: the stencils and the two robustness passes are not optimized. Rule 51
  lets it be offered only if the owner accepts the cost; the desktop's option says it.

## N3 guide alignment (STREHL_GUIDE_ALIGN)

| s29 | Unset | `on` |
| --- | --- | --- |
| First render, GPU (fresh cache: alignment solved) | 77.7 s | 91.2 s (+13.5 s) |
| Later render, GPU (map cached) | 45.7 to 48.5 s | 46.3 s |
| Later render, CPU | 249.2 s | 243.4 s |

The cost is the guide edges in the first render's alignment (14 guide decodes and about
2.5 times the ladder's correlations, as N3's record predicted); later renders reuse the
guided map. Off reads nothing (no guide record is opened). GPU and CPU fold give the same
file. MEASURED.

## P3b highlight fusion (STREHL_HIGHLIGHT_FUSION)

| s29, later render | Fusion on (default) | Off |
| --- | --- | --- |
| GPU | 45.7 to 48.5 s | 18.4, 17.5 s |
| CPU | 249.2 s | 186.4 s |

On a stack with a highlight group every second plane, fusion is about 60 % of a GPU render
(28 s of 46 s): the fold trace's "highlight planning" (39 s of decoder time) and the
members' extra decodes. P3b's open question answered: it is the largest stage. MEASURED,
not optimized here.

## U63 smoothness (`scripts/check-smoothness.py`)

- **ABBA on the Capture fixture, offscreen** (A: the installed `desktop-32414ed9a9be1517`;
  B: this tree's release build), order a1 a2 b1 b2 a3, host idle (0 to 11 % before each):
  every pair passes the gate (A/A a1-a2, a2-a3; B/B b1-b2; A/B a1-b1, a2-b2, a3-b1, a1-b2).
  Scrub latency p95 18.4 to 18.8 ms (A) against 19.1 to 19.4 ms (B); frame time p95 2.9 to
  3.0 ms against 3.0 ms. The 10 % + 1 ms tolerance held every A/A pair, so it is not too
  tight for this machine; the 3 ms injected delay of the first record still fails it.
- **Stack station on a saved render**, offscreen (the 130-plane chia-seeds render; possible
  since `69ead9e31`), B twice: passes its A/A. Scrub latency p95 17.1 ms, frame time p95
  1.1 to 1.2 ms.
- **Real window** (B, Capture fixture, `--window`, DX12): latency to `present()` p95 7.7 to
  8.1 ms; latency to scanout (DXGI frame statistics) p95 19.9 to 20.2 ms over 238 of 242
  scrub inputs; frame time 4.1 ms (the monitor's refresh). The window's own trace fills
  the present and scanout stages.
