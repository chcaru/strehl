# Night of 2026-12-07, desktop lane: X1, X8, X15, X17

Items 5.6 of the night list: X1, X8, X15 and X17 of
`docs/proposals/2026-12-improvement-opportunities-2.md` (section 11). Built in the worktree
`C:\strehl-wt\desktop` (branch `night/desktop`, from `6e5da304a`). Owner's rules held: square,
ruled rows; the plane-region hover, region popover and bar-chart filmstrip untouched; black
ground; smoothness measured before and after.

## What each item does now

### X1: checks leave the Stack inspector

The Stack station's checks are computed once, from what the engine reported, by
`run-record.rs` (`checks_of`, moved out of `app-station-stack.rs` unchanged apart from one new
row), and kept as a `RunRecord` with the numbers the rig log compares (`RunFigures`: planes,
placed, refused, four-shot, one-shot, rebuilt, held-out error, census, stillness by tier,
highlight use, restoration cutoff and source, total seconds, build).

- **Where it lives.** In the depth-signature cache beside the catalog
  (`depth-signatures.json`), filled by the same idle-time replay that computes a render's
  signature (one replay a render, never while a stack renders or Quiet holds), or offered
  directly by the Stack station when a saved render is shown (no replay). Never in a run or
  capture folder. Entries carry `record_version`; an older entry is replayed once.
- **Library.** A card whose stacks' newest saved renders have rows marked for a look shows
  "N checks need a look" (after "to check" for a failed render). Grid cards now ask for their
  stacks' records as list rows did for signatures.
- **Subject page.** Each render tile carries a square plate (a warn mark and the count, or an
  ok mark); hovering lists the tally and the ruled rows.
- **Export.** "Render 2 of stack-…: 1 of 9 checks need a look (optical restoration)" with
  **Show the checks**, which opens the Stack station.
- **Stack Checks.** A new fact row, **Stand stillness** (I6's `stillness` line); no mark (no
  threshold has been validated). The summary line is also shown in Activity.

### X8: the capture's events follow the stack

`run-events.rs` reads the capture's `events.jsonl` once per stack on a worker, joining the
groups with `strehl run-report`'s reader (`strehl_cli::run_report_cmd::read`, C16), so kept and
superseded mean what they mean there. Events are weighed: **Look** (retakes exhausted, error
correction switched off, retakes dropped, a capture that did not finish, a focus move that did
not complete), **Note** (each retake and its reason, a pause well above the usual step, the
camera's power age, error correction's setting); routine events are counted, not listed.

- **Stack inspector, Capture tab**, between Checks and Recipe, with a badge for Look events: a
  verdict numeral, the headline ("135 planes in 16 min 34 s · 0 retakes · error correction
  on"), groups by tier with shutter and the camera's time a group, retakes by kind, planes a
  minute, then ruled rows; a row's plane link holds that plane.
- **Held plane.** The control strip reads "Holding plane 62 · 2 capture events" (warn colour
  when one needs a look) and lists them on hover.

### X15: "why does this region look like this"

Pin a core sample and the inspector shows a **Why** tab (shown only while pinned, chosen on the
pin, the previous tab restored on unpin): "Why this region looks like this", where it is pinned
and at what detail size, then eight ruled rows, each one fact, its scope ("this region", "these
planes", "whole stack") and at most one action (`region-provenance.rs`,
`app-station-stack-region.rs`). The rows are built from the pinned region, not the live sample,
and rebuilt at most four times a second while a zoom changes the region (once a second
otherwise); the photograph's samples and the depth cells are read on a regular lattice of at
most 65,536 pixels and 16,384 cells, and the row says when it was sampled.

| Row | Source | Scope |
| --- | --- | --- |
| Capture | per leading plane: four shots, one shot (and why) or rebuilt (render log); retaken N times (journal, X8) | these planes; **Show plane N** |
| Depth | the render's depth map under the region: focus plane, 10th-90th percentile, cell count; frames are named not planes when some were refused | this region; **Shoot these planes again** |
| Placement | census, held-out error, members' stillness, said as whole-stack: the engine records no placement per region | whole stack |
| Merge | the core sample's sentence: planes passing the noise gate at the detail size, the fallback average's share | this region |
| Highlights | per leading plane from the highlight report: fused with which group, ratio, rungs, sites; or refused and why; "which sites were replaced is not recorded" | these planes |
| Restoration | measured / stored / given / off, cutoff, tiles; "one cutoff for the whole picture" | whole stack |
| Clipping | the photograph's samples in the region: share at or above white (headroom on a master), share outside sRGB, the gamut knee's share | this region |
| Develop | the recipe at the region's centre: global adjustments, regions acting and their weight, glints, the ground key, heals (not located) | this region; **Develop** |

**Engine fields.** None new. The desktop now sets two existing default-off engine switches on
its renders: `STREHL_DEPTH_MAP=on` (O1: writes the depth map the restoration already measures,
`result.partial.depth.tif` + `.json`, beside the photograph) and
`STREHL_HIGHLIGHT_REPORT=<run>/highlight-report.jsonl` (one JSON line per fused or refused
highlight plane). Neither changes a pixel. CLI output and the byte-freeze are untouched (no
engine code changed). Older renders have neither file and their rows say so.

**Cost (rule 51), MEASURED.** The engine the desktop carries (`base/Strehl.exe
--engine-worker stack`, built from `6e5da304a`; no engine code changed), on the butterfly
capture `D:\StrehlCaptures\stack-1796590004308-2293` (99 four-shot planes with highlight
groups, restored: the case where both files are written), with the desktop's default render
environment (`STREHL_UI_PROGRESS=1`, `STREHL_TIFF_COMPRESS=deflate`, `STREHL_PIXEL_SHIFT=remosaic`,
`STREHL_PIXEL_SHIFT_ASSEMBLY=refused`, `STREHL_RESTORE_GLINTS=carry`, `STREHL_ALIGN_TILES=infocus`,
`STREHL_HIGHLIGHT_SHIFT=fallback`, `STREHL_TONE_GROUND=key`, `STREHL_TEMPORAL_ENERGY=off`,
`--linear-master`), `STREHL_FOLD_TRACE=1`, caches and outputs in scratch
(`STREHL_CACHE_DIR`, `LOCALAPPDATA`), one discarded warm-up, then ABBA per fold, holding the
host-quiet lock (03:53-04:12; no other cargo/rustc/strehl process besides the owner's
Strehl.exe, no Wow.exe; CPU load 0-3 % after each run; python processes were not checked
then, the load readings are the only evidence that none was busy). Script:
`C:\strehl-scratch\night\desktop\time-x15.sh` (scratch, deleted).

| Fold | Off (wall s) | On (wall s) | Off engine total | On engine total | Fold trace off / on |
| --- | --- | --- | --- | --- | --- |
| GPU | 52.70, 51.70 | 52.71, 53.32 | 43.1, 42.4 s | 42.6, 43.7 s | 29.93, 28.90 / 29.54, 30.30 s |
| CPU (`STREHL_GPU_FOLD=off`) | 168.83, 166.20 | 166.49, 167.77 | 153.6, 150.7 s | 150.9, 152.6 s | 134.77, 132.13 / 132.51, 133.33 s |

Means: GPU wall +0.8 s (+1.6 %), engine total +0.9 %; CPU wall -0.4 s (-0.2 %), engine total
-0.3 %. Both within the runs' own spread (about 1 s GPU, 2.6 s CPU); the irreducible work is two
small writes (a 1.9 MB float TIFF of 594 x 396 cells and a 140 KB JSON-lines file) after the
map is measured anyway. Off the fold's critical path: both are written once, at the end of the
pass that measured them. **Pixels VERIFIED identical**: every run's photograph and master hashed
the same (`result` 2e9fb29000005fe7..., `master` 190b632f27536375...), on and off, GPU and
CPU. Within the 5 % rule, so on by default in the desktop.

### X17: the rig log

**Rig log** in the Library's side list (also `--route rig-log`) opens a page in the Library's
canvas (`rig-log.rs`, `app-rig-log.rs`). One point per stack with a capture journal:

- from the journal: start, setup (camera, lens, aperture, shots a plane, base and highlight
  shutter, error correction), retakes per plane, planes per minute;
- from the newest saved render's record (X1): members' stillness by tier (I6), the in-focus
  census, the held-out error.

Seven small ruled charts over time, colours by setup. **Honest about what is comparable**:
each metric names the setup it is compared within (stillness by tier and shutter, retakes
only with error correction on, planes per minute only with the same exposures and error
correction, census by camera, shots, lens and aperture, with the caution that subject and
magnification matter too). **Drift per minute** is shown as not measured (needs twin or
sentinel planes), never as zero. The owner's notes of changes ("rigid frame") are kept in
`rig-log.json` beside the catalog and drawn as rules; choosing one compares, per setup, the
medians of up to 5 stacks each side (ranges and counts shown), refusing a side with fewer
than 2. No significance test is claimed.

## Smoothness

MEASURED with `scripts/check-smoothness.py run` (offscreen, 1680 x 1050, Dx12): `base` built
from `6e5da304a`, `cand` the lane's final code, both `--release --locked`, on the owner's
butterfly render `C:\Users\chris\Pictures\Strehl\strehl-1796591045375-41072-0` (the harness
copies it; catalog the owner's `projects.json`, read and copied, `LOCALAPPDATA` in scratch).
Two scripts: the harness's default (scrub, zoom, pan, with no pin) and a pinned script (click to
pin the core sample, then zoom, pan and scrub with the **Why** tab showing). Arms alternated
(ABBA), host-quiet lock held (06:02-06:06), and before every run a check that no cargo or rustc
ran and no python or strehl* process used 10 % of a core over 2 s; CPU load 0-5 % before each
run. Frame-time and latency p95 in ms, each run, median in brackets:

| Script | Phase | Frame time base | Frame time cand | Latency base | Latency cand |
| --- | --- | --- | --- | --- | --- |
| default | scrub | 1.11-1.14 (1.12) | 1.11-1.13 (1.13) | 17.06-17.24 (17.23) | 17.10-17.43 (17.30) |
| default | zoom | 1.44-7.14 (6.54) | 1.55-7.47 (6.83) | 16.72-21.87 (16.99) | 16.33-23.52 (17.29) |
| default | pan | 1.26-1.35 (1.28) | 1.26-1.32 (1.31) | 17.13-17.48 (17.27) | 17.10-17.30 (17.15) |
| pinned | pin | 1.07-1.14 (1.09) | 1.09-1.15 (1.12) | 16.80-18.26 (17.30) | 17.28-17.83 (17.32) |
| pinned | zoom | 5.03-6.76 (6.65) | 6.28-6.74 (6.72) | 21.07-22.12 (21.69) | 15.91-23.07 (20.55) |
| pinned | pan | 1.25-1.30 (1.25) | 1.26-1.33 (1.30) | 16.92-17.21 (16.97) | 17.09-17.25 (17.21) |
| pinned | scrub | 1.29-1.33 (1.30) | 1.29-1.32 (1.31) | 16.93-17.31 (17.10) | 17.03-17.40 (17.33) |

Five runs an arm on the default script, three on the pinned one. The harness's own `compare`
flags p95/p99 "regressions" between two **base** runs as often as between base and cand
(REGRESSED lines, run k against run k: base vs cand 0, 0, 4, 1, 0 and 1, 0, 0; base vs the next
base run 3, 0, 2, 2, 0 and 0, 1, 1), all in the zoom phase or a single-frame p99: zoom frame time
is bimodal (about 1.5 ms or about 6.7 ms) in both arms. Read as no measurable change; scrub, pan
and pin differ by at most 0.05 ms in median frame-time p95.

**Earlier rounds.** An earlier cand (before the two fixes below) regressed the pinned zoom:
latency p95 up to 34.3 ms against 15.7-23.9 ms (05:19-05:21, 8 runs, each preceded by the busy
check). Cause: while pinned, a zoom changes the pinned region every frame and the Why rows
re-read every pixel of it (millions when zoomed out). Fixed by rebuilding the rows at most four
times a second and reading the region on a lattice of at most 65,536 pixels (16,384 depth
cells); a second round (05:39-05:42, 3 runs an arm) and the table above are after the fix.
**Discarded:** one default-script run at 05:15-05:16, taken under my lock while another lane's
release build and a python RAW decode were still running (the root's notice; nothing from it is
reported). The X15 render timings above (03:53-04:12) predate that window.

## Tests

- `cargo test --release --locked -p strehl-ui`: **1680 passed, 0 failed, 57 ignored** (exit 0,
  final code); after rebasing onto `26a4956a2`, **1687 passed, 0 failed, 57 ignored** (exit 0). New test files: `run-record-tests.rs` (stillness parsing with controls, tally
  words, record round trip, figures), `run-events-tests.rs` (quiet capture, exhausted retake and
  stop, pause, half-written line, shutter codes), `region-provenance-tests.rs` (every row's scope,
  depth cells under the region, highlight words per plane, a whole report over a partial one,
  pixel counts and the sampled lattice, develop at a point), `rig-log-tests.rs` (stillness
  compared only within a shutter, retakes only with error correction, drift never a number, the
  nearest stacks a side, notes round trip, three-figure numbers). Updated: library grid cards now ask for records;
  `want_subjects` expects pending (X1 asks for every stack's newest render); the held-plane
  strip reads "Holding plane 100".
- `cargo clippy --release --locked -p strehl-ui --all-targets --no-deps`: 0 warnings, exit 0.
  `cargo fmt -p strehl-ui -- --check`: exit 0 (strehl-ui only; no strehl-cli or strehl-core file
  changed).
- Offscreen, `scripts/strehl-control.py screenshot` with the lane's build on copies of the
  owner's catalog and the butterfly render (the routes `library`, `subject:green-scarab`,
  `rig-log`, and `stack` with a pin script). Not exercised: a live capture (no rig tonight), so
  the Capture tab and the held-plane events were checked on recorded journals only.

## Screenshots for the owner

Four offscreen screenshots, 1680 x 1050, in `C:\strehl-scratch\night\shared\desktop\`:

- `final-why.png`: the butterfly render pinned at its centre; the **Why** tab with all eight
  rows (in focus at plane 37.2, planes 32.5-42.5 over 2,916 cells; highlights fused at ratio
  24.4 with 2 rungs; restoration measured at 0.876 cycles/px; 1.9 % of the region above white).
- `final-riglog.png`: the rig log over 13 stacks with journals (2026-11-21 to 2026-12-06), the
  note "Camera link SuperSpeed" selected; most comparisons refused for too few stacks a side.
- `final-library.png`: library cards with "N checks need a look" (X1).
- `final-subject.png`: the green scarab's subject page: the render tiles' plates (3 and 1 checks need a
  look); the tiles are blank because the fixture copied no render previews.

## Left

- **X15**: placement is whole-stack only (the engine records no placement per region); which
  sites a highlight group replaced, and where heals sit, are not recorded, and the rows say so.
  The depth map and highlight report exist only for renders made by this build; older renders'
  rows say the file is missing. A per-region placement or site map would be new engine output.
- **X17**: drift per minute is not measured by these stacks (needs twin or sentinel planes);
  no significance test; older journals without a recorded shutter group as "base ?". Notes live
  only in the desktop's `rig-log.json`.
- **X1**: Stand stillness has no mark until a threshold is validated.
- Not rig-tested; the desktop is not installed (it needs this build; no engine change, the
  Pi needs nothing).
