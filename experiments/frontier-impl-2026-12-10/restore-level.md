# Lane restore-level: the restoration's clip level stops at eight tiles (rig night 7, F2)

Lane of 2026-12-16 (morning). Worktree `C:\strehl-scratch\impl\wt\restore-level`, branch `impl/restore-level`,
from main 2e64fa116. Code commit f8432816b. Scripts, results and crops in [restore-level/](restore-level/).
**Unreviewed.** No rig, Pi, installed build or owner file was touched.

## The answer

- **The rule is confirmed; the capture is not the cause.** Under the default `STREHL_RESTORE_CLIP=step` the
  restoration takes the first level of the fused ladder with 8 cool tiles and never looks at the next. F2 had
  exactly 8 at the base's range and stopped there (3.8 effective tiles, the fit failing the screen and applied);
  F1, C1 and P had fewer than 8 there and stepped to the 0.5 s groups' ceiling, keeping 56 to 59. VERIFIED (code,
  logs, a unit test that reproduces the cliff).
- **F2 itself could not be rendered again.** It is 368 RAWs; today's memory rule allows 128. F2's next-level
  tiles and fit are therefore not measured on F2. Every F2 window of 128 RAWs has only 2 cool tiles at the base
  and steps up by itself: the fault does not appear in a window. MEASURED (three windows).
- **The clip level explains little of the F1 to F2 spread, and not in the reported direction.** On one 21-plane
  window of F2, F2's installed parameters (its 8-tile cutoffs and target) restore mid-band detail 1.349 times the
  unrestored; the twins' parameters give 1.373 (F1), 1.383 (C1) and 1.400 (P). So the 8-tile fit is the
  **gentlest** of the four, by 1.7 to 3.6 %. With the same parameters given, F2's window still restores 4.2 % more
  than F1's window, as the review of step-pair found (8.9 % on its window): the remainder is each capture's own
  measurement of its halves. MEASURED (gain against restoration-off renders of the same frames).
- **In a finished picture the parameter part of the fault is not visible.** At native size F2's window with its
  8-tile parameters and with F1's differ by 0.19 display codes on average (99th percentile 1 code); F2 against
  F1, both restored as installed, differ by 3.3 (99th percentile 21). MEASURED; I see no difference. ARGUED.
- **How often it bites:** one capture of the twelve highlight-ladder captures in our records (F2). MEASURED.
- **The change:** `STREHL_RESTORE_CLIP=pass`, off by default (the off value is `step`, also unset or empty).
  `pass` takes step's level unless that leaves fewer than 16 cool tiles and a higher level leaves more. Off is
  byte-identical (MEASURED on a window, against a build of 2e64fa116). `pass` leaves every captured window of F1,
  F2 and C1 byte-identical (MEASURED, five windows); on the full F1, C1 and P it cannot move (DERIVED).
- **Recommendation (the lane's, unreviewed): keep `pass` off; do not make it a default.** It removes a real cliff,
  but on the only capture it bites the effect is invisible and smaller than what the restoration varies between
  captures anyway (rule 57: measurable and not visible is a reason to stop). Before any default: one full render
  of F2 with `STREHL_RESTORE_CLIP=fused` (on night 7 the same level as `pass`; the installed build can run it) on a
  machine where 368 RAWs fit, and the timing cell below. The capture-to-capture spread itself is the larger
  question and is not this rule.

## The question

The restoration measures the stack's blur on in-focus tiles and refuses a tile when a merged sample in it is
"near clipping". On a stack with highlight groups the merged planes reach the fused ceiling, so the engine
tries the clip level step by step. Rig night 7 shot four captures of one band of the weevil. Three kept 56 to
59 tiles; F2 kept 8. Is that the rule or the capture? If the rule, how much of F2's different strength does it
explain, how often does it bite, and what is the smallest change that brings a bitten capture back to its twins'
strength without making anything stronger in general? The owner prefers today's strength.

## The rule as the code has it

Read at 2e64fa116 (`crates/strehl-cli/src/merge_cmd/optical-restore.rs`). VERIFIED (code read; four night-7 logs).

1. Windows-first (the default) plans the tiles from member 1 of every group. A tile is hot when member 1 of its
   reference frames has a sample over `CLIP_FRACTION` = 0.80 of the base exposure's range
   (`refuse_hot_tiles_in`, `member_hot`).
2. If member 1 leaves fewer than `MIN_TILES` = 8 tiles cool, the member fallback (`STREHL_RESTORE_MEMBER_FALLBACK`,
   on) counts the same tiles on the merged planes at `near_clip`'s level. If that count is 8 or more, the merged
   planes decide; otherwise member 1's verdicts stand.
3. `near_clip` (`STREHL_RESTORE_CLIP`, default `step`) takes the ladder from
   `highlight_fusion::fused_ceilings_by_frame`: the base's range first, then each fused exposure's ceiling,
   ascending. Under `step` (`clip_level`) it takes **the first level at which at least 8 tiles are cool** and
   stops. With no level reaching 8 it takes the last. A tile whose frames include a plane the highlight fusion
   refused is held at the base's range. `base` always takes the base's range; `fused` always the last.
4. At the write (`restore`), the tiles cool at that level and with both reference frames give the spectra. With
   8 or more usable tiles the stack fits its own cutoff (`choose_cutoffs_short`). The fit is screened
   (`gear_rules::screen`: at least 8 effective tiles by power, red's fit at most 1.10 x green's, no green signal
   past the cutoff, the joint fit off its grid's ends). **A fit that fails the screen is not stored, but it is
   applied to this stack** (`Some(s) => "not stored: it fails the screen"`, then `cutoffs: from_green(joint)`).
   The blend transfer and the noise that sets the target come from the same tiles.
5. With 1 to 7 usable tiles (`STREHL_RESTORE_STORED_WHEN_SHORT`, on): the value an earlier render of this capture
   recorded, else the nearest screened stored fit of the same lens set-up within 1 000 focus units, with a blend
   transfer of 1; otherwise not restored.

Night 7 has one rung (0.5 s groups under a 5 s base): the ladder is x1 and about x9.9. The rig lane's logs
(`C:\strehl-scratch\impl\rig-night7\render\out\<arm>\log.txt`, also `rig-night/results/night7/render-*.txt`):

| Capture | Member 1 cool | Chosen level (merged) | Tiles used | Effective | Screen | Target | Cutoffs R/G/B |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F1 | 2 of 88 | x9.89 | 59 | 19.8 | pass, stored | 0.61 | 0.646/0.724/0.833 |
| C1 | 2 of 85 | x9.98 | 56 | 17.4 | pass, stored | 0.69 | 0.556/0.624/0.718 |
| P | 1 of 81 | x9.96 | 59 | 19.4 | pass, stored | 0.67 | 0.564/0.632/0.727 |
| F2 | 2 of 86 | **x1 (base)** | **8** | **3.8** | **fails, applied** | 0.67 | 0.599/0.672/0.773 |

F2's log: "only 2 cool in member 1 ... and 8 in the merged planes: judged on the merged planes", then "78 of 86
planned tiles near clipping in the merged planes", with no "near clipping = over 0.8 of a fused exposure's
ceiling" line. Its G blend transfer at 0.2/0.3/0.4 cycles/px is 0.89/0.87/0.85 (F1 0.93/0.93/0.93); its R blend
transfer 0.99, against 0.94 to 0.95 in every other render here.

**A switch that forces the level already exists.** `STREHL_RESTORE_CLIP=base` forces the base's range,
`=fused` the last ceiling. On night 7's two-level ladder `fused` is "the next level", so no new forcing switch was
needed. `STREHL_RESTORE_PLAN_LOG=1` (existing) logs the plan; this lane adds the cool count at every level to it.

**No route re-runs the restoration on a saved fold.** The CLI has `STREHL_HALVES_DUMP` (writes the two
half-stacks) and `STREHL_OPTICAL_RESTORE_DUMP` (writes the measured spectra), but nothing that loads them and
restores again; the restoration runs only at the write of a full render. VERIFIED (code search).

## Measurements

### Inputs, builds and renders

| What | Identity |
| --- | --- |
| Captures (read only) | night 7 F1 `stack-1797418181422-52011`, C1 `...419796505...`, F2 `...422515933...` |
| Arms | `scripts/arm.py` (the step-pair review's, unchanged), hard links in `C:\strehl-scratch\impl\restore-level\arms`; groups manifest `rig-night/results/night7/groups-manifest.tsv` |
| Windows | F2w1, F2w2, F2w3: F2 planes 1-21, 21-41, 41-61 (focus 24 023-24 183, 24 183-24 343, 24 343-24 503, step 8, groups on every second plane, 128 RAWs); F1w2, F1w3: F1's planes 21-41, 41-61; C1w: C1 planes 14-29 (24 179-24 359, step 12, groups on every plane, 128 RAWs) |
| Base build | 2e64fa116, release, `--locked`, the lane's two files checked out from HEAD (`scripts/build-base.ps1`): `strehl-cli-base.exe` SHA-256 `F1229441D0FB331C3D1B0694D2534D5F7300041BEF03DE8C9A3756920F5A8288` |
| Lane build | f8432816b's tree, release, `--locked` (`scripts/build-both.ps1`, whose copy step named the wrong file; the build itself was kept by `build-base.ps1`): `strehl-cli-level.exe` SHA-256 `F57E7367953413EE10F39FF0AD42DF294C29CF81B515FEE6FCF69399518F8B7F` |
| Both report | "strehl 0.1.0-alpha.6 (2e64fa1166a1)"; told apart by hash; kept in `C:\strehl-scratch\impl\restore-level\bin\` for the review |
| Render | `scripts/render.py` (the step-pair review's, paths changed): `strehl stack <arm> --merge pyramid --srgb --out result.tiff --linear-master master.tiff`, the desktop's four-shot environment, an empty private `STREHL_CACHE_DIR` per render (the restoration store lives there), GPU fold, `gpu.lock`, a watchdog at 10 GB |

22 renders, 07:04 to 07:16, every one exit 0, every arm listing unchanged (`results/batch.log`,
`results/renders.txt`). Each started at 33.6 to 34.8 GB available with the owner away (idle 19 605 to 20 349 s) and
no quiet flag; lowest available 11.1 GB (C1w), peak private 36.0 to 39.8 GB. No timings. Masters deleted after
measuring (rule 58: each is rebuilt by its command, build and hash in `results/renders.txt`).

Isolation: listings of the six night-7 capture folders, `%LOCALAPPDATA%\strehl` (1 405 files) and
`D:\StrehlCaptures` (17 658) before and after: UNCHANGED (`results/listing-diff.txt`). VERIFIED.

### 1. The fault on F2, and why a window cannot show it

The lane build logs the cool tiles at every level under `STREHL_RESTORE_PLAN_LOG=1` (no pixel depends on it).
Windows of F2, as the product renders them (`results/lines.txt`):

| Window | Member 1 cool | Cool at x1 | Cool at the ceiling | Chosen | Used | Effective | Target | G cutoff |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F2w1 | 0 of 5 | - | - | member 1's (5 merged at any level) | 0, not restored | - | - | - |
| F2w2 | 0 of 17 | 2 | 14 (x9.89) | x9.89 | 14 | pass | 0.64 | 0.708 |
| F2w3 | 0 of 31 | 2 | 13 (x10.02) | x10.02 | 13 | 7.0, fails | 0.63 | 0.708 |

- In every window F2 has 2 tiles cool at the base and steps up, as F1, C1 and P did on the full band. The full
  F2 had 8 at the base: the base-cool tiles are spread over the band, and a window holds a few of them. So the
  fault cannot be reproduced under the 128-RAW rule on F2. MEASURED.
- F2's next-level tiles and fit on the full band are therefore **not measured**. What it would take is fixed by
  the code: `pass` (and `fused`) judge at x9.89, where every tile cool at x1 is still cool, so F2 would measure on
  8 or more tiles. Its twins kept 56 to 59 there and F2's own thinned arms 52 and 53 (step-pair). DERIVED, not
  VERIFIED.
- F2w3 shows the other half of the problem without any clip fault: 13 tiles at the top level, 7.0 effective, the
  fit fails the screen and is applied. `pass` cannot help there (no higher level). MEASURED.

### 2. How much of the spread the clip level explains

Measure (`scripts/gain.py`): the restoration's amplitude gain on each 64 px tile, `sqrt(P(restored) / P(off))`,
against a render of the **same frames with the restoration off**, so no registration is needed. Bands B2 0.15 to
0.30 and B3 0.30 to 0.41 cycles per master px. Tiles chosen on the off render alone, before any restored render
was read: subject level, B2 power over 100 x a level floor (4 618 tiles in F2w2). Controls first: flat subject
tiles (5 620 in F2w2) read 1.00 to 1.06 in every render, the noise gate leaving them nearly alone; the ground's
crops differ by at most 1 code.

Window 2 (planes 21-41), median gain over the detail tiles (`results/gain-summary.jsonl`):

| Render | Cutoffs and target | B2 | B3 |
| --- | --- | --- | --- |
| F2w2 as rendered | its own (14 tiles): 0.631/0.708/0.815, 0.64 px | 1.351 | 1.320 |
| F2w2, F2's installed fit given | F2's 8-tile fit: 0.599/0.672/0.773, 0.67 px | **1.349** | 1.301 |
| F2w2, F1's fit given | 0.646/0.724/0.833, 0.61 px | 1.373 | 1.390 |
| F2w2, C1's fit given | 0.556/0.624/0.718, 0.69 px | 1.383 | 1.371 |
| F2w2, P's fit given | 0.564/0.632/0.727, 0.67 px | 1.400 | 1.423 |
| F1w2 as rendered | its own (13 tiles): 0.581/0.652/0.750, 0.68 px | 1.305 | 1.268 |
| F1w2, F2's installed fit given | as above | 1.295 | 1.250 |
| F1w2, F1's fit given | as above | 1.318 | 1.335 |

Window 3 (planes 41-61), as rendered: F2w3 1.233 (B3 1.272), F1w3 1.228 (B3 1.279).

- **The parameters the fault gave F2 are the gentlest of the four.** On F2's frames, F2's 8-tile cutoffs and
  target restore B2 1.7 % less than F1's, 2.5 % less than C1's and 3.6 % less than P's; on F1's frames 1.7 % less
  than F1's. The twins' own parameters spread 2.0 % among themselves. MEASURED.
- **The remainder is the capture.** With the same parameters given, F2's window restores 4.2 % more B2 than F1's
  (1.373 / 1.318 with F1's fit; 1.349 / 1.295 with F2's). The blend transfers are equal here (G 0.85 and 0.86),
  so the difference is in the halves' signal and noise spectra the Wiener filter is built from, and in the tiles'
  content. MEASURED (the ratio); the cause DERIVED from the logs. The step-pair review found 8.9 % on its window
  (24 215 to 24 375) with another measure.
- Own against own, where neither is bitten: +3.5 % (window 2) and +0.4 % (window 3). As installed on the full
  band, F2 against F1 reads T2 1.074 (step-pair, a registered transfer, not this measure). MEASURED (each); the
  comparison across measures is ARGUED.
- **Not shown:** the part of the fault carried by the 8 tiles' own blend transfer (G 0.89 against F1's 0.93, R
  0.99) and noise on the full band. A window cannot hold F2's 8 base-cool tiles, so that part needs the full
  render. On the parameters alone, the fault made F2 a little gentler, not stronger. ARGUED.

So, as far as the data shows: the clip level is not what makes F2 restore more than F1. Most of the spread is
each capture's own measurement, which `pass` does not touch.

### 3. How often it bites (records only, nothing rendered for it)

`scripts/scan_logs.py` read every `.txt` and `.log` under 20 MB in `C:\strehl-scratch\impl\` (each lane's
scratch; not `rig\caps`, no folder named `caps`), `C:\strehl-scratch\frontier\` (not its `caps`) and this
worktree's `experiments\`: 287 restoration reports. `scripts/summarise_scan.py` merged copies and repeats and
sorted them (`results/scan-summary.txt`). Logs from before the stepped level (2026-12-09) are listed apart. The
counts are the logs' own (MEASURED); the class is DERIVED from them.

Renders since the stepped level, with highlight fusion, by capture (12 captures):

| Capture | Level | Used / planned | Class |
| --- | --- | --- | --- |
| night 7 F2 | base | **8 / 86** | **stopped early: 78 near clipping at the base** |
| `g` (`stack-1797014497191-1156`) | base | 13 / 13 | under 16, but every planned tile used |
| product stack (`...903300319-8919`) | base | 33 or 35 / 40 | 16 or more |
| product B, product 1 s (frontier rig) | base | 37 / 40, 40 / 41 | 16 or more |
| green scarab ladder (`...268703331-23913`) | base (member 1) | 21 / 200; 37 / 200 windows off | 16 or more |
| butterfly (`...648455445-2293`) | base | 42 / 200; 53 / 200 windows off | 16 or more |
| green scarab 12-06 ladder (`...555766941-2293`) | base | 116 / 200 | 16 or more |
| night 7 F1, C1, P | x9.89 to x9.98 | 59, 56, 59 | raised to the top |
| E1 (`...817766087-6379`) | x4.00 | 83 / 200 | raised to the middle rung |

- **One capture of twelve stopped at a level with fewer than 16 tiles while tiles stood near clipping: F2.** `g`
  stopped at 13 with no tile left to gain. MEASURED (logs).
- The same cliff exists one step earlier, on the member-1 path (8 to 15 cool in member 1 keeps member 1's few).
  No record shows it: member 1 left 0 to 2 cool on night 7, 21 on the scarab, 35 on the product stack, 42 on the
  butterfly, 116 on the 12-06 ladder. MEASURED (logs). `pass` does not change that path. ARGUED as acceptable for
  now.
- The fault needs a capture to land on 8 to 15 cool tiles at a low level. F1, C1 and P had under 8 at the base;
  F2 exactly 8; F2's windows and thinned arms under 8. It is a knife edge, not a property of a subject. ARGUED.
- Our test captures only; the owner's library was not read. Its share of edge cases is UNVERIFIED.

## The change and its switch

`STREHL_RESTORE_CLIP=pass` (commit f8432816b, `optical-restore.rs`; declared in `scripts/check-defaults.py`).

- **Off value:** `step`, which is also what unset and empty mean. Default unchanged.
- **`pass`** (`clip_level`'s `Pass` arm, `pass_index`): count the cool tiles at every level; take `step`'s level
  (the first with 8) if it leaves at least `PASS_TILES` = 16; else the first higher level with 16; else the lowest
  level from `step`'s up with the most. No level with 8: the last, as `step`. Held tiles stay at the base's range.
- **Why 16, not "the screen's pass count":** the screen asks for 8 effective tiles by power, known only after the
  references are gathered. Effective tiles were 0.31 to 0.68 of the tiles used in the records (F1 59 to 19.8,
  product 35 to 22.0, `g` 13 to 8.8, F2 8 to 3.8), every stack with fewer than 13 tiles failed on it
  (restore-gear), and restore-gear asked 16 usable tiles of its own seed stacks. ARGUED, not fitted.
- **Candidates weighed.** (a) "keep stepping up while under the pass count": `pass` is (a), stopping at the lowest
  level that already holds the most when none reaches 16, so it never climbs for nothing. (b) "the level with the
  most usable tiles": cool counts rise with the level, so (b) is `fused` on every ladder. `fused` is the arm the
  highlights lane rejected (G blend transfer 0.93 to 0.79 on E1 arm A, 0.96 to 0.81 on the butterfly: the fused
  glints' tiles disagree between halves and references). `pass` moves only a stack whose `step` level is short.
- **Log:** under `pass` or `STREHL_RESTORE_PLAN_LOG=1`, "reference tiles : cool tiles by clip level (x the base's
  range): x1.00 2, x9.89 14; step takes x9.89, pass takes x9.89 (...)".
- **Not changed:** the member-1 path, the screen, the short path, and a failing fit's use (below).
- New private functions: `held_tiles`, `cool_tiles`, `level_counts`, `pass_index`; constant `PASS_TILES`.

### Off-identity, and what `pass` leaves alone (MEASURED, GPU fold)

| Arm | Base build, switch unset | Lane build, `step` (unset) | Lane build, `pass` |
| --- | --- | --- | --- |
| F2w2 | `907aa9c4...` | `907aa9c4...` | `907aa9c4...` |
| F2w3 | | `108a5285...` | `108a5285...` |
| F1w2 | | `fdaec330...` | `fdaec330...` |
| F1w3 | | `3c301b75...` | `3c301b75...` |
| C1w | | `4b086a00...` | `4b086a00...` |

- Off is byte-identical to 2e64fa116 on F2w2 (the lane build also had the plan log on: no pixel depends on it).
  The CPU fold was not run (the brief's memory rule: GPU fold only). ARGUED for the CPU fold: the change is in the
  restoration's tile choice, after either fold, and its `step` arm is the old code.
- `pass` leaves every window byte-identical: each one's `step` level is already the top. MEASURED.
- **F1, C1 and P on the full band are unchanged by `pass`:** each stepped to its last level with 56 to 59 tiles;
  `pass_index` returns `step`'s level whenever it holds 16 or more (unit-tested over every ladder of up to three
  levels from nine counts). DERIVED (code, logs, test); not rendered (368 to 492 RAWs).

## The pictures (rule 57)

Strips of 384 px native crops, one display transform (linear master x1, the sRGB curve, 8 bits; 1.0 = white),
labels burnt in (`scripts/crops.py`, origins in [crops.json](restore-level/crops/crops.json)). Panels:
**F2w2 with F2's installed 8-tile fit | F2w2 with F1's fit | F2w2 as rendered | F1w2 as rendered**. F1 is placed
on F2 by whole-pixel phase correlation (2 to 3 px). Places chosen by rule before looking: the two detail tiles
where the first two panels' B2 gain differs most (at least 1 000 px apart), and the darkest 384 px box (ground).

| Place | Strip | 8-bit difference, panel 1 against 2 / 3 / 4 (mean, 99th percentile) |
| --- | --- | --- |
| Largest change (x 7 920, y 3 120) | [largest](restore-level/crops/largest-x7920-y3120-384px.png) | 0.19, 1 / 0.09, 1 / 3.32, 21 |
| Second (x 1 200, y 3 824) | [second](restore-level/crops/second-x1200-y3824-384px.png) | 0.17, 1 / 0.07, 1 / 3.06, 20 |
| Ground, nothing should change (x 400, y 5 520) | [ground](restore-level/crops/ground-x400-y5520-384px.png) | 0.00, 0 / 0.00, 0 / 0.21, 1 |

- MEASURED (`scripts/stripdiff.py`): where F2's parameters matter most, they move the picture by a fifth of a
  display code on average; the other capture moves it by 3 codes.
- What I see: the three F2 panels look the same to me at every place; F1 differs as another capture does (glint
  dots and out-of-focus sparkle). The ground is black in all four. ARGUED.
- **Not shown, and owed:** F2 before and after on the full band. That needs F2 rendered with
  `STREHL_RESTORE_CLIP=fused` (or `pass`) and as installed, 368 RAWs each, crops at these rules; F1 as installed is
  `24537c2e...` (rig lane). The installed build can run the `fused` arm.

## A fit that fails the screen (analysed, not built)

What the code does (VERIFIED, code read):

- **1 to 7 usable tiles** (`STREHL_RESTORE_STORED_WHEN_SHORT` on): the stack's own fit is neither used nor stored.
  It takes the value an earlier render of the capture recorded, else the nearest screened stored fit of the same
  lens set-up within 1 000 focus units, with a blend transfer of 1; its own spectra still set the Wiener noise and
  the target. With none, it is written unrestored and the report says why.
- **8 or more:** the stack fits its own cutoff; the screen decides only whether it is stored. A failing fit is
  applied with the stack's own blend transfer.

Does the short path's fallback belong here? In my opinion yes in principle, not in this change. ARGUED.

- The screen is the engine's statement that a fit is too weak to stand for the lens; it is no stronger for the
  stack that made it (restore-gear: green's left-out errors within 4.2 % from 8 effective tiles up).
- After `pass`, a failing fit remains only on stacks short at every level. F2w3 here (13 tiles, 7.0 effective) and
  `rp-dn1` (`stack-1797018102476-643`: 8 of 8, 7.4 effective, no fusion) are such stacks; neither is a clip-level
  case. Whether a stored fit restores them better is not shown.
- Two choices come first: does such a stack keep its own blend transfer (it has 8 or more tiles) or take 1 as the
  short path does; and with no screened fit near, today's answer (its own fit) is the conservative one.
- So: its own switch in its own lane (for example `STREHL_RESTORE_SCREEN_FAILED=stored`), measured on F2w3,
  `rp-dn1` and a full F2.

## Cost (rule 51; no timings: the owner uses this PC today)

ARGUED from the code. **The timing cell is owed.**

- **Off:** nothing new runs. The `Step` arm is the old lazy search; `tile_levels`' count is the same arithmetic
  split into two functions. The log line runs only under `pass` or the existing plan log.
- **On:** a count at every level instead of stopping at the first with 8, two or three times a render (the
  plan's refusal, the member fallback, the write) plus once for the log. A count tests each planned tile's crop
  (136 x 136 x 4 samples) against the level: at most 200 tiles, under 15 M comparisons a level, on the CPU, after
  the fold, on resident planes. Night 7 has two levels, E1 three.
- **When `pass` moves the level:** more tiles are cool, so more reference rows are gathered again and more tile
  spectra taken. That is the work of measuring on more tiles, which F1, C1 and P already do by default (F2's log:
  10 frames again in 1.1 s for 8 tiles; F1's: 41 frames in 3.6 s for 59; the rig lane's logs, not a timing).
  Nothing is added to the fold's critical path.
- Owed before any default: rule 51's wall times, GPU and CPU fold, `STREHL_FOLD_TRACE=1`, on a stack `pass` moves
  and one it does not, with peak memory (rule 53).

## Tests and checks

- New unit tests in `optical-restore.rs`:
  - `pass_does_not_stop_at_eight_tiles_when_the_next_level_has_sixty`: 8 tiles cool at the base, 60 at x9.89;
    `step` takes the base (the fault, asserted), `pass` x9.89; held tiles stay at the base; 16 at the base keep
    the base bit for bit under both; a ladder of one level gives the base.
  - `pass_index_moves_only_when_step_is_short_and_a_higher_level_adds`: cases, and every ascending ladder of up
    to three levels from nine counts against `step`.
- **Both fail on the old rule:** with `pass_index` forced to return `step`'s level, exit 101, "left: Some(0)
  right: Some(1)" and the clip level's bits (`results/test-old-rule.log`). VERIFIED. The probe was removed before
  the commit.
- `cargo test --locked -p strehl-cli --lib`: 671 passed, 14 failed, 31 ignored, exit 101; `optical_restore`: 48
  passed, 0 failed. The 14 are the private-corpus set in `gatefloor` and `known_scene_benchmark` (m194c, m194f,
  m194g, the native probes), none in a file this lane touched; restore-plan reported 13 of the same set.
  `cargo test --locked -p strehl-cli` (all targets) stops compiling the example `native-cfa-develop` (missing
  field `body`), which this lane did not touch. "Compiling strehl-cli" seen. MEASURED.
- `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings`: exit 101 on 37 findings, none in
  `optical-restore.rs` (the lib test target was linted: findings in `sensor-master-tests.rs`). Pre-existing.
- `cargo fmt -p strehl-cli -- --check`: exit 1, in `guide-tone.rs`, `image_out.rs`, `lib.rs`, `merge_cmd.rs`,
  `merge-ui-observer-tests.rs` and four `session-*.rs`, not this lane's files. `rustfmt --edition 2024 --check` on
  `optical-restore.rs`: exit 0. (A first `cargo fmt` run rewrote those nine files; they were checked out again,
  untouched.)
- `python scripts/check-defaults.py`: exit 1 with "the partition does not sum to the total found", the same as the
  2e64fa116 copy run from the same place; the only difference is the `STREHL_RESTORE_CLIP` line.

## What is not shown

- F2 on the full band with the level raised: its tiles, fit, strength and crops (368 RAWs, over the memory rule).
- The full-band part of the fault carried by the 8 tiles' blend transfer and noise.
- The CPU fold's off-identity; any timing; the owner's library.
- Whether a stored fit restores a failing-screen stack better than its own fit.
- The member-1 path's cliff (8 to 15 cool in member 1): not seen in any record, not changed.

## Recommendation (the lane's, unreviewed)

- **Do not make `pass` the default now.** The cliff is real and `pass` removes it without touching any stack the
  cliff did not bite. But the one bitten capture is not visibly different for it, its parameters came out gentler
  rather than stronger, and the spread the owner saw is mostly each capture's own measurement.
- **Next, in order:** (1) the full F2 render with `STREHL_RESTORE_CLIP=fused` and as installed, with these crops;
  only if F2 then moves visibly toward its twins is `pass` worth a default, after (2) rule 51's timing. (3) The
  per-capture spread (halves' noise and signal, blend transfer) is the larger lever for "same subject, same
  strength" and deserves its own lane. (4) The failing-screen fallback, as above.

## Files

- [scripts/](restore-level/scripts/): `scan_logs.py`, `summarise_scan.py` (records); `arm.py`, `render.py`,
  `batch.py`, `listing.py`, `lines.py` (renders); `gain.py`, `crops.py`, `stripdiff.py` (measures);
  `build-both.ps1`, `build-base.ps1`, `checks.ps1`; `locate_tiles.py` and `probe_master.py` (an offline replay of
  the plan on F2's master, abandoned: it counts ground tiles the engine does not plan).
- [results/](restore-level/results/): `scan.tsv`, `scan-summary.txt`, `batch.log`, `renders.txt`, `lines.txt`,
  `gain-summary.jsonl`, `listing-diff.txt`, `test-old-rule.log`, `build.log`, `build-base.log`.
- [crops/](restore-level/crops/): three strips and `crops.json`.
