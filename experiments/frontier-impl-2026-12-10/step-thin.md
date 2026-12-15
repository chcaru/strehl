# Lane step-thin: would the owner's pictures look the same with fewer planes

Brief: [briefs/step-thin.md](briefs/step-thin.md). Worktree `C:\strehl-scratch\impl\wt\step-thin`, branch
`impl/step-thin`, from b3d76ea8c. A measurement lane: no product code changed, no rig. Scripts, configurations,
logs, measurements and pictures are in [step-thin/](step-thin/). Reviewed: [reviews/step-thin.md](reviews/step-thin.md)
(branch `impl/review-step`, 76694d20f). The review's corrections are below: the statements it overturned are kept,
struck through, with the correction beside them. The planner change the coordinator then asked for is section 9.

## Corrections after the review (2026-12-14)

- **The margin.** ~~About 0.7 of the measured width.~~ After rounding down, 0.7 lands exactly on the tested step on
  three of the four stacks; W3's signal over noise is 1.3 against a floor of 1.0 on the scarab and the golden
  beetle; and when the estimator falls back to W2, 0.7 plans 0.81 to 0.88 of the finest width, which nothing
  tested. The coordinator's ruling, from the review: **0.6 of the finest band's width** (steps 10 to 12 here, 33 to
  42 % fewer planes), bounded on a fallback (section 9). DERIVED (review, section 7).
- **Highlight groups at the coarser step cost something the rung-free arms do not show.** On the scarab at full
  depth, with groups on every second plane of the halved plan, the subject keeps 0.975 of the whole's mid band as
  installed (0.958 restoration off), against 0.993 without groups; at native size the only visible change is a
  crenellated green fringe along a clipped glint. With groups on every plane of the halved plan (window) the glint
  tiles come back to 0.994. MEASURED by the review (section 3).
- **That cure costs most of the time saved on stacks with groups.** By the host's own timing
  (`strehl_capture::timing`, 500 ms settle, four shots), step 0.6 of W3 with groups on every plane against today's
  plan: ~~butterfly (two-rung ladder) 1 % less time, scarab 14 %, golden beetle 29 %, weevil (no groups) 41 %~~
  (wrong: the model overcounted a highlight group; second round: 8, 18, 31 and 41 % by the journals, section 9).
  With groups left on every second plane it would be 34 to 41 %. DERIVED.
- **Every third plane.** ~~"Inside the null spread".~~ The null I used (two every-third arms against each other)
  is lowered by noise the two do not share, so it is not a like quantity. The right spread is the same estimator's
  difference between phases, 0.3 to 1.1 %, and every third's loss (1.0 to 3.6 %) lies outside it on every stack: a
  small real loss. Every second (-0.2 to 1.1 %) lies inside it. Every sixth is far outside, not "at its edge".
  MEASURED / DERIVED (review, section 4).
- **A row this record left out:** every second plane over planes 27 to 66 against the full-depth whole reads B2
  0.979 [0.939] (`bK2-nr vs bW0-nr`), against 0.989 [0.969] window against window. Window comparisons order arms;
  they do not give 1 to 2 % absolute figures. MEASURED (review, section 2).
- **Window ends.** Two of the worst tiles (butterfly hair, weevil) are window-end artefacts: a tile focused past the
  window's end reads near the end on the window's depth map, so the 40-unit filter does not remove it. The medians
  stand; worst-tile places and crops from windows do not. MEASURED (review, section 1).
- **The scarab's cutoff renders** failed because the command line refuses a blue cutoff of 1.008 (range 0.2 to
  1.0), ~~not because of the incident~~ (section 8 corrected).
- **New risk: the halved weevil window lost the restoration entirely** (5 usable in-focus tiles of the 8 needed, no
  screened stored fit), 0.869 against its restored whole. ~~"The window's fault, not the step's."~~ A small subject
  at full depth could fall under 8 the same way. UNVERIFIED at full depth; section 9 says what the planner does.
- **The owner's crops:** owner-1 and owner-3 are rung-free and from windows and should not be shown as they are;
  owner-2 (hair) is fair. The replacements, with highlight groups at full depth, are the review's pictures 2 and 4
  (`reviews/step-thin/`).

## The answer

- **`plan.step` as built would save little on the owner's stacks.** On their own base groups the C2 estimator
  (`strehl coherent-width`) reads a finest-band width of 18 to 21 lens units, so it offers steps of 8 or 9 where
  the owner shot 6 to 8. That is 11 to 24 % fewer planes, not two thirds. The beetle's 43-unit width (night 5)
  came from focus near 56 500; the owner shoots near 19 500 to 25 900, where the width is half as large.
  MEASURED.
- **Every second plane (steps 12 to 16, 0.66 to 0.76 of the width): no visible change on any of the four
  stacks.** Restoration off, the green mid band (B2, 0.15 to 0.30 cycles/px) keeps 0.989 to 0.996 of the whole
  stack's content (median tile), 0.969 to 0.988 at the 10th percentile. I could not tell the two apart at native
  size at any place chosen by rule. MEASURED (numbers); ARGUED (my eye).
- **Every third plane: measurable, not visible at native size.** B2 0.977 to 0.991 (a real loss: see the corrections). Faint softening only when the
  worst tile is enlarged twice.
- **Every fourth plane: 0.955 to 0.979; every sixth (the failing input): 0.885 to 0.943**, visible enlarged twice
  on the butterfly and the scarab, at the edge of visible at native size. MEASURED / ARGUED.
- **At the owner's Web size no thinning, every sixth plane included, can be told from the whole** (butterfly,
  SDR emulation). The band that survives a 3.7-fold reduction (B1, 0.06 to 0.15 cycles/px) keeps 0.96 to 1.00 up
  to every fourth plane and 0.91 to 0.99 at every sixth. MEASURED / ARGUED.
- **Noise at equal shutter costs nothing where something is in focus, and up to k times the power where nothing
  is.** On in-focus subject tiles the own power in B3 moves by under 1.25x at every thinning up to every fourth
  plane. In defocused areas and on the ground it rises about with the thinning factor: 1.6 to 2.0x at every second
  plane, 2.2 to 3.3x at every third. No grain is visible there at native size with the stacks' own display gain.
  MEASURED (powers); ARGUED (why, and visibility).
- ~~**Recommendation: offer `plan.step` with a different margin, about 0.7 of the measured width instead of 0.45**~~
  (overturned: 0.6, see the corrections)
  (steps 12 to 14 on these stacks). That halves the planes: capture time about 19 to 11 min (butterfly), 17 to 8
  (scarab), 49 to 25 (golden beetle), 21 to 11 (weevil). DERIVED from the journals. Not a third of the planes:
  every third plane is measurable on every stack. Two conditions, both untested here for lack of disk: highlight
  groups at the coarser step (see "Rungs") and a full-depth render of the halved plan.

## 1. What `plan.step` would plan (C2's rule on each stack's own records)

`strehl coherent-width D:\StrehlCaptures\<stack>` (installed CLI, CPU, every base position, exit 0 each,
[logs](step-thin/results/logs/)); capture time from the journals, first focus to last group
(`scripts/capture_time.py`, [results-capture-time.txt](step-thin/results/results-capture-time.txt)). The step
offered is `floor(0.45 x W3)` as the desktop's `coherent_step` takes it. Every capture folder's listing was equal
before and after (VERIFIED, `scripts/listing.py`).

| Stack | Subject, settings | Step, planes, minutes | W3 width (in-focus SNR) | C2 offers | Saves | Every 2nd plane |
| --- | --- | --- | --- | --- | --- | --- |
| `...6648455445-2293` (12-07) | butterfly, wing scales and body hair; 1 s, f/8, rungs 1/10 + 1/100 s on every 2nd plane | 8, 99, 19.2 | 21.1 (2.1) | 9 | 11 % (17 min) | 16: 49 % (10 min) |
| `...6516720085-650` (12-05) | striped green scarab, glossy; 0.4 s, f/5.6, rungs 1/15 s | 6, 135, 16.6 | 18.2 (1.3) | 8 | 24 % (13 min) | 12: 50 % (8 min) |
| `...6268703331-23913` (12-02) | sculpted golden beetle, setae on the legs; 2.5 s, f/5.6, rungs 1/30 s, 8 retakes | 7, 182, 49.3 | 21.0 (1.3) | 9 | 22 % (38 min) | 14: 49 % (25 min) |
| `...5460665629-8651` (11-23) | blue weevil, matte scales; 1/4 s, f/5.6, no rungs | 7, 199, 21.4 | 20.4 (1.8) | 9 | 22 % (17 min) | 14: 50 % (11 min) |

The DERIVED worst-half-step amplitude of C2's own formula, `exp(-(step / 2s)^2 / 2)`, is 0.93 to 0.95 at every
second plane and 0.85 to 0.89 at every third. The measured losses below are about half of that, as step-gap found
(the fold blends neighbours).

## 2. Deviations from the brief, and why

- **Stacks.** Only three subjects were shot since 2026-12-02 (the butterfly twice). The fourth is the 11-23
  weevil (matte, no rungs, 2.2 stops under). Only the butterfly is at f/8.
- **Slabs, not whole stacks, for most arms: disk.** C: held 107 to 115 GB free during the work (other lanes
  write too), against the 105 GB stop. A thinned arm is a copy of its frames (no links allowed), and the
  whole stacks are 21 to 36 GB. So each stack was compared inside a **window of consecutive planes**: the whole
  window (every plane, "Ww") against every 2nd, 3rd (two phases: the null), 4th and 6th plane of the same window,
  all copied, all without highlight groups. Windows: butterfly planes 33 to 60 (28 planes, 216 units), scarab 79
  to 119 (41, 240), golden 118 to 142 (25, 168), weevil 116 to 137 (22, 147). Only tiles whose focus lies at
  least 40 units (two widths) inside the window are read. The butterfly also has full-depth arms (every 3rd, 4th,
  6th plane, 99-plane whole rendered in place), which agree with its window arms (section 3).
- **ROIs.** Two windows of the master a stack, chosen by rule before any arm was measured: the butterfly's from
  the depth map (wing scales; hair at depth); the others' by fine-band energy of the whole render
  (`pick_roi_energy.py`). On the golden beetle and the weevil the rule's second window fell on the noisy ground;
  I placed it by hand on legs with setae (stated in the configs). Few of those tiles fall inside the narrow
  windows (3 and 0 textured tiles), so the second ROI says little for those two stacks.
- **Rungs.** The comparison is rung-free on both sides (section 5 shows why and what that leaves open).
- **Restoration in narrow windows.** The golden window is not restored in any arm (5 usable tiles, no stored fit
  near), and the weevil's thinned windows are not restored while its whole window is (stored fit). Those are the
  window's fault, not the step's (ARGUED), so for those two stacks only the restoration-off reading counts.

## 3. Results (green B2 transfer of the arm against the whole, median tile [10th percentile])

`T = Re sum C(W, X) / sum P(W)` over 256 px tiles of the linear master, X placed on W by an affine fit (residual
0.03 to 0.2 px); textured tiles only (classes from the null pair, `measure.py select`). 1 means X holds W's
content; noise X does not share with W does not raise it. B3 (0.30 to 0.41) is noise-limited on these stacks and
is in the logs. Logs: `step-thin/results/<b|s|g|w>/pairs.log`.

**Restoration off** (the step alone):

| Stack (ROI) | 2nd | 3rd (a) | 3rd (b) | 4th | 6th (failing input) | Null: 3rd b against 3rd a |
| --- | --- | --- | --- | --- | --- | --- |
| Butterfly scales, window | 0.989 [0.969] | 0.979 [0.941] | | | | |
| Butterfly hair, window | 1.002 [0.990] | 0.977 [0.945] | | | | |
| Butterfly scales, full depth | | 0.963 [0.908] | | 0.955 [0.907] | 0.900 [0.799] | 0.967 [0.906] (planes 17 to 76) |
| Butterfly hair, full depth | | 0.979 [0.941] | | 0.969 [0.920] | 0.910 [0.820] | 0.977 [0.936] |
| Scarab elytra | 0.995 [0.983] | 0.977 [0.949] | 0.981 [0.963] | 0.960 [0.924] | 0.885 [0.818] | 0.990 [0.978] |
| Scarab second ROI | 0.996 [0.988] | 0.981 [0.970] | 0.977 [0.966] | 0.974 [0.962] | 0.888 [0.856] | 0.983 [0.966] |
| Golden elytra | 0.996 [0.986] | 0.985 [0.971] | 0.974 [0.871] | 0.979 [0.943] | 0.943 [0.868] | 0.958 [0.868] |
| Weevil (13 tiles) | 0.995 [0.986] | 0.991 [0.973] | 0.988 [0.974] | 0.957 [0.933] | 0.927 [0.897] | 0.959 [0.943] |

- ~~**The null:** two arms at every third plane, phases 0 and 1, differ from each other by 1 to 4 % in B2 (median),
  as much as either differs from the whole.~~ (Overturned: not a like quantity; the phase spread is 0.3 to 1.1 %.) The losses at every third plane sit inside that spread; every second
  plane is closer to the whole than the two phases are to each other. Every sixth plane falls outside it on the
  butterfly and the scarab and at its edge on the other two. MEASURED.
- **The failing input** reads lower on every stack, and the eye sees it when enlarged twice
  ([fail-butterfly-whole-every-4th-every-6th.png](step-thin/pictures/fail-butterfly-whole-every-4th-every-6th.png):
  the bright scale at the centre loses its sparkle grain at every sixth plane). So the measure and the crops can
  fail. MEASURED / ARGUED.
- **Window against full depth** (butterfly, the same every-third planes): 0.970 [0.948] in B2, about as far as the
  null. Every second plane over planes 27 to 66 against the full-depth whole: 0.979 [0.939] (row added after the
  review). The window arms agree with the full-depth arms in their ordering and size. ARGUED that the windows stand
  for the whole stacks; the halved plan itself is not rendered at full depth (section 7).

**As installed** (the reading the owner gets), against the whole as installed:

| Stack | 2nd | 3rd | 4th | 6th |
| --- | --- | --- | --- | --- |
| Butterfly window (scales / hair) | 0.995 / 1.005 | 0.962 / 0.949 | | |
| Butterfly full depth (scales / hair) | | 0.966 / 0.976 | 0.926 / 0.918 | 0.874 / 0.863 |
| Scarab (elytra / second) | 1.005 / 1.010 | 1.003 / 1.013 | 0.983 / 0.998 | 0.756 / 0.738 |
| Golden, weevil | (not restored or restored on one side only: see section 2) | | | |

- **The restoration chooses a crisper target as planes thin, which can pass for kept detail.** Its Detail budget
  picked a target of 0.68 / 0.66 / 0.60 / 0.58 / 0.49 px (butterfly: whole, 2nd, 3rd, 4th, 6th) and 0.51 / 0.48 /
  0.42 / 0.35 / 0.35 px (scarab). The fitted cutoff moved the other way from night 5 here: up slightly (green 0.620
  whole, 0.636 to 0.648 thinned, butterfly full depth). On the scarab every third plane reads 1.003 installed
  against 0.977 with the restoration off. MEASURED (logs); the cause of the target choice is not separated.
- **Third reading, at the whole's own strength** (target and, where fitted, cutoff given:
  `STREHL_OPTICAL_RESTORE_SIGMA`, `STREHL_OPTICAL_RESTORE_CUTOFF`): scarab every fourth plane 0.878 / 0.874,
  lower than restoration off (0.960), because the Wiener filter is designed on each arm's own noise and the
  thinner arm is noisier. Cutoff alone given (butterfly full depth): every third 0.963 / 0.974, every fourth
  0.935 / 0.929, the same as installed within 1 %. The other strength renders were lost (section 8). The scarab's
  cutoff renders (`-c`) failed because the CLI refuses its stored blue cutoff 1.008 (corrected after the review). So the three
  readings bracket the loss; the restoration-off one is the step's own. MEASURED.

## 4. Noise at equal shutter

Own power in B3 of the arm over the whole's, restoration off, on the least-structured fifth of subject tiles
("quiet"), on low-signal tiles and on the ground (`pairs.log`, columns "quiet", "low", "ground"):

| Stack | Where | 2nd | 3rd | 4th | 6th |
| --- | --- | --- | --- | --- | --- |
| Butterfly | quiet subject (scales) | 1.01 | 1.05 | 1.09 | 1.47 |
| Scarab | quiet elytra (ROI 0) | 1.05 | 0.91 | 0.99 | 0.96 |
| Scarab | defocused leg area (ROI 1) | 1.72 | 2.56 | 3.16 | 4.67 |
| Scarab | ground | 1.16 | 1.43 | 1.77 | 2.31 |
| Golden | low-signal elytra | 1.06 | 1.12 | 1.23 | 1.23 |
| Golden | defocused (ROI 1) | 1.87 | 2.69 | 3.43 | 4.94 |
| Weevil | low-signal subject | 0.97 | 0.99 | 0.93 | 0.91 |
| Weevil | defocused (ROI 1) / ground | 1.86 / 1.64 | 2.57 / 2.15 | 3.44 / 2.65 | 5.23 / 3.77 |

- MEASURED. Control first: the null pair (the two every-third phases) reads 0.64 to 1.21 against each other in
  these columns (scarab, golden, weevil), so a ratio inside that range is not a change.
- ARGUED: in-focus detail comes from the sharpest frame or two (the fold's fine bands are near winner-take-all),
  so it does not depend on how many planes there are. Where nothing is in focus the fold averages every plane,
  so the noise power there follows the plane count.
- Visibility: in the stacks' own display transform the defocused areas are dark and smooth; I saw no grain at
  native size at every second or third plane, and faint grain only at every sixth plane enlarged twice (weevil,
  display gain 4.7). ARGUED. A brighter defocused background than these would show it first; UNVERIFIED.

## 5. Rungs (highlight groups)

- **How the arms keep a valid pattern** (`make_arm.py`, rule `every2`): a kept plane keeps its highlight groups
  only when the arm plane before it did not, so every arm carries them on every second arm plane, as the planner
  would place them (manifest `plan.highlight.every` 2). For odd thinnings this is the capture's own pattern; for
  even thinnings it drops every second kept plane's groups.
- **The detail comparison is rung-free on both sides**, for disk (rung groups add 40 to 120 % to an arm). Leaving
  them out is the same as the render switch `STREHL_HIGHLIGHT_FUSION=off`: a butterfly arm with rungs rendered
  with fusion off against the same arm copied without rungs reads T = 1.000 in every band and differs by 0.15 of
  an 8-bit level rms. MEASURED.
- **How much they matter:** on the butterfly the rungs change the glinting wing a lot (whole with fusion on
  against off: display difference 16 levels rms in the scales ROI, 0.9 in the hair). And with rungs on every
  second plane at every sixth plane, a plane without its own group borrows one 48 units away: that arm against the
  whole with rungs reads B2 0.55 (scales) against 0.87 rung-free. MEASURED.
- So at a coarser step the borrowed highlight group lies twice as far in focus from the plane it serves. Whether
  that is visible at every second plane is **UNVERIFIED** (the arm with rungs did not fit on disk). If it is, the
  plan must put highlight groups on every plane, which gives back part of the time saved (DERIVED for the
  butterfly: about 15 s a plane instead of 11.6, so 25 % saved instead of about 45 %).

## 6. What the owner sees

Places chosen by rule on the whole's grid before any crop was looked at (`places.py`: the tile with the lowest B2
transfer of the arm, the fine tile farthest from the arm's planes, the finest tile of the second ROI, the 3rd
percentile of level, the quietest tile, the brightest glint). One display transform per stack for every crop:
the whole's subject p99.5 luminance to 0.9 in linear light, then sRGB, 8 bit (`crops.py`). Native 384 px panels,
4 px gaps, whole on the left; origins and sizes in the `crops-*.json` beside the pictures. Web: the whole linear
master resized to 2546 px (Mitchell, linear light), the preset's output sharpening, sRGB (an SDR emulation of the
HDR AVIF preset, as the expose-long review did).

**For the owner (whole | every second plane, as installed, rung-free, native):**
- ~~[owner-1-butterfly-scales-whole-vs-every-2nd.png](step-thin/pictures/owner-1-butterfly-scales-whole-vs-every-2nd.png)
  (the scales tile with the lowest B2 transfer, 0.91);~~ rung-free and from a window: not to be shown (review);
- [owner-2-butterfly-hairs-whole-vs-every-2nd.png](step-thin/pictures/owner-2-butterfly-hairs-whole-vs-every-2nd.png)
  (the hair tile with the lowest transfer, 0.94);
- ~~[owner-3-scarab-whole-vs-every-2nd.png](step-thin/pictures/owner-3-scarab-whole-vs-every-2nd.png)
  (the scarab tile with the lowest transfer, 0.97).~~ Rung-free: replaced by the review's
  `reviews/step-thin/2-scarab-halved-rungs-glint-native.png` and `4-scarab-halved-rungs-detail-native.png`.

Supporting strips (whole, 2nd, 3rd, 4th, 6th): scarab, weevil (restoration off), butterfly hair, butterfly at Web
size, and the failing input. What I see (ARGUED): the owner's three pairs are alike at native size; the strips
change visibly only at every sixth plane, and only enlarged.

## 7. What is not shown

- **A full-depth render of the halved plan** (every second plane over the whole stack, with rungs). Disk. The
  window arms and the butterfly's full-depth arms agree, but the restoration's plan on 50 to 100 planes at the
  coarser step is not seen.
- **Rungs at every second plane** (section 5): the one thing most likely to show a loss on glinting subjects.
- **Repeat captures.** Every arm shares frames with the whole, so agreement is optimistic for noise, not for
  signal (as step-gap said); the disjoint null phases are the only independent pair.
- **Few textured tiles** in the golden and weevil windows (48 and 13).
- **Whether `plan.step` would read the same width from a Calibrate survey** as from the stack itself: the surveys
  are deleted at Start. The estimator's W3 in-focus SNR is 1.3 to 2.1 here, near its floor.

## 8. Method notes and incidents

- **Arms** (`make_arm.py`): the selected groups' archived RAWs copied (never linked) into
  `C:\strehl-scratch\impl\step-thin\arms\<arm>`, retakes included in recording order, renamed in order; their
  `capture_buffered` events with each file's name and plane renumbered; receipts binding the new names to the
  recorded SHA-256; the capture's manifest with the arm's start, end, step and positions. A dry run refused any copy
  that would take C: under 105 GB with 1.5 GB for a render's outputs (1.1 GB, the measured figure, for the weevil's
  whole window). Each arm was deleted after its renders.
- **Renders** (`render.py`): the installed CLI copied to scratch (SHA-256 `8cb96750786e...`, equal to
  `integration\c10\package\strehl-cli.exe`; "strehl 0.1.0-alpha.6 (desktop-4d02a6766be6b4b2)"); the desktop's
  environment for a four-shot capture and the owner's saved settings (every field at its default,
  `projects.json`); a fresh `STREHL_CACHE_DIR` per render seeded with a copy of the owner's store (SHA-256
  `e5fb8436...`, `c67b6a05...`); GPU lock, quiet flag, 35 GB memory floor and a game check before each; capture
  listings compared before and after (all equal). 74 renders, every exit 0 except four strength renders
  (`renders.txt`). No timings.
- **Deleted renders** (rule 58): masters and display results were deleted after extraction (ROIs of the linear
  master as float16, the Web-size master, the depth map, logs). Each is rebuilt by its config in
  `step-thin/results/cfg/` and `run_stack.py`; its master SHA-256 is in `results/renders.txt`. The extracts of the
  renders the crops use are kept in `C:\strehl-scratch\impl\step-thin\out\` for a review (about 4 GB).
- **Incident, mine:** a shell loop I believed dead ran a second copy of two configurations beside the first. One
  deleted the other's arm folder in mid-render (`sK3aw-s`, exit 1, capture listing "changed" because the folder
  was gone) and both skipped arms for disk. Only the scarab every-fourth strength render survived; the other
  strength renders are not in the record. The scarab's `-c` renders are not part of this incident: the CLI refused
  their blue cutoff (1.008 > 1.0). No capture folder was touched (listings equal, VERIFIED).
- **A Web difference measure** (`web_diff.py`) was tried and dropped: whole-pixel placement at Web scale
  dominates it (the null reads 7 to 14 levels rms). The Web claim rests on B1 and the crops.

## 9. The planner behind `plan.step` (built after the review)

The coordinator's ruling, built on this branch (no merge needed: main is b3d76ea8c, this branch's base). The switch
is the existing one, `capture-plan.json` `"plan_step": "coherent-width"`, default `"as-today"`. Off, nothing new is
called: `plan_fill` returns exactly `fill_with`, so the plans the desktop writes are unchanged (tests
`off_the_fill_is_unchanged_with_any_pace`, `c2_step_is_used_only_behind_its_switch_and_not_when_held` off part,
and the exposure rule's `switch_off_the_recorded_plan_is_unchanged`, all passing).

| Piece | Where |
| --- | --- |
| The rule | `crates/strehl-ui/src/capture-step-plan.rs` (module `capture_workspace::step_plan`): `choose`, ~~`every_plane`~~ `group_spacing`, `stack_seconds`, `line`, `planes`, `planned`; constants `SHARE` 0.6, ~~`MIN_PLANES` 16~~ `MIN_PLANES` 20; types `Pace`, `Bound`, `StepChoice` |
| Wiring | `capture-measure.rs`: `plan_step` (replaces `coherent_step`) and `plan_fill`, which gains a `pace: Option<step_plan::Pace>` argument; `capture-workspace.rs` `step_plan_pace` (the plan's settle, else 500 ms; shots; the shutter now), passed at the pass's end and by "Take the calibration's value" (`capture-station.rs`) |
| Tests | `capture-step-plan-tests.rs` (11), the existing C2 test's "on" part rewritten for the new rule, `plan_fill` calls in `capture-exposure-rule-tests.rs` given `None` |

What it does, exactly:
1. **Step.** `floor(0.6 x width)`, at least 1, where `width` is `step.coherent.width` (the finest band with
   signal). The estimator's own refusal stands: with no `step_offered` (fewer than 10 fitted tiles) or no width,
   the calibration's step is kept and the words say why ("step not from the coherent width: ...").
2. **Fallback.** When the band used is not the finest (a finer band had too little signal), the step is at most
   `floor(0.6 x` ~~the next finer band's fitted width~~ the finest fitted width above the band used`)` (second
   round: the review's hardening for "only W1 has signal"); if no band above has a fitted width, at most the
   calibration's own step ("today's"). A finer step than today's from the rule stands (more planes).
3. **Plane floor.** When the step is coarser than today's and Start to End is known (the survey's bounds, else the
   marks), it keeps at least ~~16 planes~~ 20 base planes from Start to End (second round: the weevil window's 5
   tiles from 11 planes, about 0.45 a plane, need about 18 for 8): the step is cut to `max(span / 19, today)`.
4. **Highlight groups.** ~~When the step is coarser than today's, every exposure intent that plans highlight
   groups gets `every = 1`.~~ Second round, the review's rule: groups spaced no wider in focus than today's,
   `every = max(1, floor(every_today x today / step))` (at most today's `every`), on `UseAdvice` or C1's
   `UseExposure`, after C1. On the owner's stacks (today every 2nd plane): butterfly 8 to 12, floor(16/12) = 1;
   scarab 6 to 10, 1; golden beetle 7 to 12, 1; weevil, no groups. So the same groups as "every plane" there.
   Only a little coarser, 7 to 8: floor(14/8) = 1, every plane too: every second would be 16 units apart against
   14 today. The rule gives every second plane again only at today's step or finer, and thins groups below every
   plane only when today's spacing was wider than every second plane (every 4th at 6 gives every 3rd at 8). So a
   step only a little coarser with groups still costs time: at 7 to 8 the plan has 12 % fewer planes but 75 % more
   groups, and on group-heavy plans it takes longer than today; the line then says "minutes more" (the root's or
   owner's choice whether the planner should then keep today's step). Groups only where the clipping is in focus:
   not built (rig night). Test `highlight_groups_are_spaced_no_wider_in_focus_than_today`. With the exposure held
   the line says to space them no further apart in focus than today's.
5. **The line**, replacing "Step N" in what the calibration set, for example (test
   `the_plan_sets_the_step_the_groups_and_one_line_for_the_owner`, the scarab's W3 and bounds, the fixture's own
   step T): ~~"Step 10 instead of T: 0.6 of the depth this subject's finest detail stays sharp over (18 units,
   measured); ..."~~ second round: "Step 10 instead of T, from how deep the finest detail stays sharp here (18
   units); 82 planes instead of P, about N minutes less; highlight groups on every plane". On a fallback it is one
   true sentence naming the width the step was held to: "Step 10 instead of T: the finest detail's sharp depth
   could only be read roughly here (18 units), so the step is 0.6 of that; ..." or "Step T kept: the finest
   detail's sharp depth could not be read here; ..." (the first version named the coarser band's width as the
   finest detail's and then said the finest could not be measured: a contradiction the review found). It adds the
   plane floor when it acts, "about the
   same time" or "minutes more" when that is the truth, and "minutes not known: no shutter" when no shutter is
   known. Minutes come from the host's own timing (`initial_plane`, `highlight_group`, `initial_setup`) with the
   groups' spacing before and after.
6. **The restoration's own fit (the weevil risk).** The planner cannot know whether a plan leaves 8 usable in-focus
   tiles: that depends on how much of the subject is in focus per plane at the render, which nothing before the
   render measures (the halved weevil window kept 5 tiles at 11 planes, while the butterfly's every-third window,
   10 planes, kept enough). What it does: the 16-plane floor of point 3, above the engine's own minimum of 7 placed
   frames for a depth map (16 at first; 20 since the second round). Whether that is enough is left for the rig check (review, section 9); a render already
   says on its Checks line when the restoration was not applied.

Checks (lean settings: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, line-tables-only debug; NASM on the path):
- `cargo test --locked -p strehl-ui --bin strehl-ui`: "Compiling strehl-ui" seen, exit 0, 1849 passed, 0 failed,
  58 ignored (1851 after the row change; clippy "Checking strehl-ui" exit 0; fmt exit 0).
- `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings`: exit 0.
- `cargo fmt -p strehl-ui -- --check`: exit 0 (after `cargo fmt`, which touched only this change's files).
- No test reads the owner's store or any cache: the new tests are pure functions over JSON written in the test.
- Second round: `cargo test --locked -p strehl-capture` exit 0, 267 passed ("Compiling strehl-capture" seen);
  `cargo test --locked -p strehl-ui --bin strehl-ui` exit 0, 1852 passed, 0 failed, 58 ignored; clippy
  (`--all-targets --no-deps -D warnings`) exit 0 on both ("Checking" seen for each); `cargo fmt -- --check` exit 0
  on both. New off test: `the_desktops_row_and_step_marker_follow_the_planner_behind_its_switch` now also asserts,
  with the switch off, that `Pass::rows` gives the exact old "Coherent width" row (the estimator's step, "0.45",
  the old plane count) and that the marker is the calibration's own step.

~~Left as it was, for the root to decide: the Calibrate readout row "Coherent width: ... step N (0.45 of it)" still
reports the estimator's own 0.45 figure.~~ Changed on the coordinator's word: with the switch on, the row states
the planner's step and its share from `step_plan::SHARE` (no second literal), its planes counted as the plan counts
positions, and the column's step marker is the planner's step (`step_plan::planned`) instead of the estimator's
`step_offered`. Off, `Pass::rows` builds the row exactly as before and the view removes it as before. Tests:
`the_readout_row_states_the_planners_margin_only_with_the_switch_on` (off: the exact old row; on: the constant's
share) and `the_desktops_row_and_step_marker_follow_the_planner_behind_its_switch` (the Plan fixture in a temporary
settings folder, off and on). Not changed: C1's `exposure_rule::depth_for` still takes `step_offered` as the
coherent step when both switches are on (lane C1's code).

**The timing model's bug (second round).** `strehl_capture::timing::highlight_group` counted 6.0 s around a
four-shot group (plus two shutter changes, 0.7 s), from one capture of 2026-11-24 before the capture's round-4
speed-ups. The owner's journals of 12-02 to 12-07 (`step-thin/scripts/journal_cadence.py`, read only;
`step-thin/results/journal-cadence.json`): a plane with its groups took 4.43 s (butterfly, per group of a two-group
ladder), 5.08 s (scarab) and 5.69 s (golden) more per group than a plane without; a group took 3.8 to 4.2 s from
intent to last RAW; base planes are modelled within 1 % (7.18 / 7.2, 4.80 / 4.8, 13.15 / 13.2 s). So the term was
the 6.0 s overhead. Fixed to 4.1 s (single shots unchanged at 3.5 s, not measured since). A second bug on the way:
the plan's own minutes (`capture-plan.rs` `stack_seconds_at`) counted only a ladder's first group; it now counts
every rung, as the plan's highlight row already did. Tests built from the journals' numbers (copied into the tests;
no test reads a capture or the owner's store): `strehl-capture` `timing::tests::a_whole_capture_is_modelled_within
_ten_percent_of_its_journal` (with the control that 6.0 s fails on the butterfly) and `strehl-ui`
`the_plans_minutes_match_the_owners_journals`. The weevil (11-23) predates the speed-ups and cannot test the model.

Which binaries change: **the desktop only**. `timing::highlight_group` lives in the `strehl-capture` library, but
no host binary calls it (`grep`: its only callers are `capture-plan.rs` and `capture-step-plan.rs` in `strehl-ui`;
the host's countdown uses `initial_plane` alone). So no Pi deploy is needed for the fix. The library change is
committed on its own all the same.

**Capture time from the fixed model and from the journals, side by side** (DERIVED; minutes, saved against today's
plan; "journal" = each capture's own measured plane-without-groups and per-group cost, which reproduce its total;
the weevil's journal is its pre-speed-up 6.5 s a plane; step 0.6 of W3):

| Stack | Journal total | Today: model / journal | Step, planes | Groups every 2nd: model / journal | Groups spaced as today (every plane): model / journal |
| --- | --- | --- | --- | --- | --- |
| Butterfly | 19.2 | 20.2 / 19.2 | 8 to 12, 99 to 66 | 13.4 (34 %) / 12.8 (34 %) | 19.0 (6 %) / 17.6 (8 %) |
| Scarab | 16.6 | 16.5 / 16.6 | 6 to 10, 135 to 82 | 10.0 (39 %) / 10.0 (39 %) | 13.5 (18 %) / 13.5 (18 %) |
| Golden beetle | 49.3 | 47.5 / 48.5 | 7 to 12, 182 to 107 | 28.0 (41 %) / 28.6 (41 %) | 32.3 (32 %) / 33.6 (31 %) |
| Weevil | 21.4 | 14.3 / 21.6 | 7 to 12, 199 to 117 | 8.4 (41 %) / 12.7 (41 %) | 8.4 (41 %) / 12.7 (41 %) |

The review's figures with groups on every plane (12, 23, 34, 41 %) priced a group at its intent-to-last-RAW time
(3.8 to 4.1 s); the planes with and without groups in the same journals show a group adds 4.4 to 5.7 s to its
plane (shutter changes and the lost overlap of the lens move included), and that decomposition reproduces each
journal's total (scarab: 67 x 4.80 + 68 x 9.88 = 993 s, recorded 993 s). So I read 8, 18, 31 and 41 %. Either way
not 1, 14, 29: the first table below is withdrawn.

~~**Capture time, groups on every plane against every second** (DERIVED). Model: the host's own timing,
`strehl_capture::timing::initial_plane` (four shots, a 500 ms settle) for each base group, `highlight_group` for each
highlight group (one per rung shutter), every stack's own base and rung shutters from its journal; setup left out
(equal in all columns). The model reads high against the journals (butterfly 23.4 min modelled, 19.2 recorded), so
the shares are the figures to read.

| Stack (groups) | Today: step, planes, min | 0.6 of W3: step, planes | Groups every 2nd: min, saved | Groups every plane: min, saved |
| --- | --- | --- | --- | --- |
| Butterfly (1/10 + 1/100 s ladder) | 8, 99, 23.4 | 12, 66 | 15.5, 34 % | 23.1, 1 % |
| Scarab (1/15 s) | 6, 135, 18.7 | 10, 82 | 11.3, 39 % | 16.1, 14 % |
| Golden beetle (1/30 s) | 7, 182, 50.4 | 12, 107 | 29.7, 41 % | 35.7, 29 % |
| Weevil (none) | 7, 199, 14.3 | 12, 117 | 8.4, 41 % | 8.4, 41 % |~~ (withdrawn: the model overcounted groups)

~~What the time figures mean for the owner (DERIVED, section "Corrections"): with groups on every plane the coarser
step saves 1 % (butterfly, two-rung ladder), 14 % (scarab), 29 % (golden beetle) and 41 % (weevil, no groups).
So on stacks with highlight groups most of the saving goes to the groups.~~ Corrected: 8, 18, 31 and 41 % by the
journals (6, 18, 32, 41 % by the fixed model); the groups take back between a quarter and four fifths of the
saving. Whether every second plane of the coarse
plan would do for the groups (the review measured a visible fringe only at the brightest glints, and nothing at
Web size) is the owner's choice of look against time; the planner as asked puts them on every plane.

**Third round: today's plan stands unless the planned one saves 5 %** (the coordinator's ruling: the switch never
plans a capture longer than today's). `step_plan::decide`, called by `plan_fill` after the groups are spaced: when
the step differs from today's and the fixed timing model (`times`: the exposure intent's shutter, else the camera's
now; its highlight groups at today's spacing and at the planned one) gives a saving under `MIN_SAVING` (5 %), or
cannot work it out (no Start and End, no shutter or no pace), the step is put back to today's and the groups are
left as the calibration filled them; the owner's line is then one sentence: "Step 7 kept, with today's highlight
groups: step 8 would not save at least 5 % of the capture time" (or "... the time step 8 would save could not be
worked out"). A finer step than today's always takes longer and is never planned. The column's step marker now
reads the step the fill sets (`CaptureWorkspace::planned_step`), and with the switch on the "Coherent width" row adds
"today's plan kept: it would save too little time" when that happens. Test
`todays_plan_stands_unless_the_planned_one_saves_five_percent`: the 7 to 8 case with groups (every plane at 8 takes
longer: kept, step and groups unchanged), the same without groups (12 % saved: planned), either side of the line
without groups (20 to 21 over 800 units saves under 5 %: kept; 19 to 20 saves over it: planned), a finer step
(kept), no Start and End (kept), and the scarab through the fill (planned). The old C2 test's "on" part now gives
marks and a shutter. `cargo test --locked -p strehl-ui --bin strehl-ui` exit 0, 1853 passed, 58 ignored; clippy
("Checking strehl-ui") and fmt exit 0.

Final plans on the owner's four stacks (0.6 of W3; saving by the journals, by the fixed model in brackets): butterfly
step 12, groups on every plane, 8 % (6 %): planned, near the line; scarab step 10, groups on every plane, 18 % (18 %);
golden beetle step 12, groups on every plane, 31 % (32 %); weevil step 12, no groups, 41 % (41 %). DERIVED.

**Fourth round.** (1) The threshold is 10 %, not 5 (`MIN_SAVING` 0.10; the coordinator's ruling: the butterfly
reads 6 % by the model and 8 % by its journal, so at 5 % the choice flipped inside the model's error). The line
reads "... would not save at least 10 % of the capture time" from the constant. Tests: 9 to 10 over 800 units
without groups saves just under 10 % (kept), 8 to 9 over it (planned), the 7 to 8 case with groups (kept), and the
butterfly's own plan (step 8 to 12 with its 1/10 + 1/100 s groups on every plane, about 6 % by the model: kept).
Final plans: butterfly today's plan (step 8, groups every 2nd plane); scarab step 10, groups on every plane, 18 %
by the journal; golden beetle step 12, groups on every plane, 31 %; weevil step 12, no groups, 41 %. ~~Butterfly
step 12, 8 %: planned.~~ `cargo test --locked -p strehl-ui --bin strehl-ui` exit 0, 1853 passed; clippy and fmt exit 0.

(2) What the timing fix (`timing::highlight_group`, 6.0 to 4.1 s) changes with the switch off. Every caller, read
from the source (`grep` over `crates/`):

| Caller | Uses it for | Displays or decides |
| --- | --- | --- |
| `capture-plan.rs` `stack_seconds_at` / `stack_seconds` | the step table's minutes and its row text, the calibration card's plan line, the marks' "planes and minutes it saves" lines | displays |
| `capture-plan.rs` `seconds_to_end`, `footer_lines` | the footer's "Ends about" | displays |
| `capture-plan.rs` highlight row (line about 2760) | "+N min" beside the highlight groups | displays |
| `capture-guide.rs` exposure, settle and warm-up rows | each row's stack minutes and "+N a stack" against now | displays |
| `capture-rig-settings.rs` `plan_seconds` | the warm-up slider's note ("px of the walk during this plan") | displays |
| `capture-schedule.rs` `schedule_timing` | the schedule dialog's end time; the `ScheduleStack` command carries only `start_at`, `power` and `warmup_seconds` | displays |
| `capture-step-plan.rs` `stack_seconds`, `times`, `decide` | the owner's line, and the 10 % rule that keeps or changes the plan | decides, only with `plan.step` on |
| host (`strehl-capture` bins) | not called: the host's countdown and plan estimate use `initial_plane` and `initial_setup` only | none |

So with `plan.step` off every use only displays a number; nothing starts, stops, refuses or warns on it (no hold
cap, schedule or warning threshold reads it). The one deciding use is the new rule behind `plan.step`, which is
built on the fixed figure. So the fix has no off value and is not declared in `scripts/check-defaults.py`.
ARGUED from the source read; VERIFIED that no host file calls it.

**Fifth round: the restoration's guard is the travel past the subject, not a plane count** (review of lane
restore-short: 20 planes over 171 units planned no tiles; on the night 5 beetle steps 9, 18, 27, 36 planned 79, 19,
4, 0). ~~The 20-plane floor~~ is replaced:
- **What the engine needs** (`crates/strehl-cli/src/merge_cmd/axial-colour.rs` `peak`, read): a curve of at least 7
  frames; after two [1 2 1] smoothings, the peak frame `kstar` with `kstar >= 2` and `kstar + 3 <= n` (at least 2
  frames before it and 2 after it, so no later than the third frame from the last); at least 4 contiguous frames
  above 30 % of the peak; the peak at least its floor above the floor; and for the depth map's confident cells a
  contrast of at least 5 (`depth-guide.rs`). So a surface at the subject's end is read only with **2 frames of
  travel past it at the plan's step** (`step_plan::PAST_FRAMES`). Start at or below the subject's first surface less
  2 steps and End at or above its last plus 2 steps is sufficient for the positions `Plan::positions` gives (its
  third frame from the last is then at or beyond the last surface). DERIVED from the code. The step stays at most 0.6
  of the width (the rule), which keeps about 4 frames above 30 % of the peak.
- **Where the subject ends:** the planner knows only the calibration's readout, `depth.in_focus_first` and `_last`
  (the first and last sweep frames holding the subject in focus). The most cautious reading widens each by half the
  sweep's spacing on its outward side (a surface may lie that far beyond). Where the subject reaches past the sweep
  (`reaches_first` or `reaches_last`) or there is no readout, the planner cannot check: today's plan stands.
- **What it does** (`step_plan::ends`, `decide`): when the calibration fills Start and End itself (the bounds are not
  held), it widens its own bounds to what the new step needs, and the 10 % rule then counts the wider span (the line
  says "Start and End N units further out so the subject's ends are seen in focus"). When Start and End are the
  owner's marks it never moves them: today's plan stands and the line says, in one sentence, how far out to set
  them ("Step 9 kept, with today's highlight groups: step 20 needs Start at or below 62460 and End at or above 62940
  for the subject's ends to be seen in focus; set them further out to use it").
- **Last resort:** at least 7 base planes (`MIN_FRAMES`), because the engine's focus test refuses a curve of fewer
  frames and the depth map needs 7 placed frames. It is not the restoration's guard.
- **Tests** (`the_subjects_ends_need_two_steps_of_travel_at_the_new_step`): the failing input (night 5's D1 and P: a
  140-unit middle of a beetle in focus from 62 500 to 62 900, owner's marks, step 9 to 20: kept, with the sentence
  above); enough travel with the owner's marks (planned, marks untouched); the calibration's own bounds too narrow
  (widened 1 090 to 1 710 into 1 076 to 1 724, planned, 55 planes instead of 105); the subject reaching past the
  sweep and no readout (kept); the cautious reading of the sweep's spacing. The floor test now checks 7. The 10 %
  tests run with a subject well inside their bounds. The switch-off tests are unchanged and pass. `cargo test
  --locked -p strehl-ui --bin strehl-ui` exit 0, 1854 passed, 58 ignored; clippy ("Checking strehl-ui") and fmt exit
  0.
- **Not known:** what this does on the owner's four stacks, because their calibration readouts were deleted at Start
  (the surveys are not kept). The calibration's own bounds pad the in-focus range by the larger of half the sharp
  width and half the sweep's spacing; where that is under 2 steps of the new step (20 to 24 units here) the planner
  widens them by the difference, a few planes. UNVERIFIED until a calibration on the rig.

**Sixth round: the engine's whole focus test, with the review's margin.** The fifth round's guard (2 steps of
travel) was the bare minimum and would have passed the night 5 beetle at 0.6 of its width. ~~Travel of 2 steps.~~
Now, at the new step (`capture-step-plan.rs`):
- **Travel** past each end of the subject of at least 3 steps and at least 1.5 measured widths, whichever is more
  (`PAST_STEPS`, `PAST_WIDTHS`, `ends`).
- **Five frames above 30 % of a surface's peak** (`RUN_FRAMES`, `run_step`). The planner has no energy curve of its
  own, only the calibration's coherent width per 0.02 cycles/px ring (the sigma `s` of a detail's amplitude through
  focus). The engine's curve is an energy, so its sigma is `s / sqrt 2`; its two 1-2-1 passes add 1 frame squared of
  variance; the part above 30 % of the peak is `2 sqrt(2 ln(1/0.3))` = 3.10 smoothed sigmas long; at the worst phase
  a run of `L` frames holds `floor(L)`. So 5 frames need `step <= 0.559 s`. The narrowest ring of the band used is
  taken (0.89 to 0.91 of the band's width on the owner's stacks), else 0.85 of the width (cautious). DERIVED from the
  code and a Gaussian model; UNVERIFIED against the engine's own curves. Consequence: since 0.559 is under 0.6 and the
  narrowest ring is under the band's width, this bound always acts on these subjects: the planner's step is in effect
  about 0.5 of the width (butterfly 10, scarab 9, golden beetle 10, weevil 10), and the line says "held to N so a sharp
  surface stays above 30 % of its peak over 5 frames". The 10 % rule applies to that step.
- **The pairing made explicit:** a side with no suggested Start or End is read as the subject reaching past the
  sweep and refused, whatever the reach flags say; bounds are owned per side (`Bounds::lo_owner`, `hi_owner`: a side
  `measured_bounds` filled from the owner's mark is the owner's), so widening moves only the calibration's own side
  and never shortens a span. Tests `no_suggested_end_is_read_as_reaching_past_the_sweep` (both sides, and through
  the fill with the owner's End kept by `measured_bounds`), and the per-side and never-shorter cases in
  `the_subjects_ends_need_three_steps_and_one_and_a_half_widths_of_travel`.
- **The 20 planes over 171 units** inside the beetle (restore-short's "middle 20", which planned no tiles): passes the
  7-plane floor, refused by the travel guard (`twenty_planes_over_171_units_inside_the_subject_are_refused`).
- **The night 5 beetle** (W3 43.1, rings 44.6 / 42.5 / 41.9 / 42.2; a 270-unit part in focus from 62 600 to 62 870;
  marks 75 units past each end, full travel at 0.6): 0.6 x 43.1 = 25 fails the five frames; the coarsest passing step
  is 23; travel 75 >= max(69, 65): **planned at step 23** (`the_night_5_beetle_with_full_travel_at_six_tenths`).
  That night step 18 kept 19 tiles and step 27 kept 4; 23 lies between and was not rendered. UNVERIFIED whether 23
  keeps 8.
- **Final plans on the owner's four stacks** (step and groups only; any widening of the calibration's bounds for
  travel would add planes and is not known, the readouts being deleted): butterfly step 10 with groups on every plane
  would take 10 to 12 % longer: **today's plan stands**; scarab step 9, groups on every plane, 10.5 % by the journal
  and the model, **at the line** (any widening would put it under); golden beetle step 10, groups on every plane,
  17 % by the journal (19 % model); weevil step 10, no groups, 30 %. DERIVED.
- Checks: `cargo test --locked -p strehl-ui --bin strehl-ui` exit 0, 1858 passed, 0 failed, 58 ignored ("Compiling
  strehl-ui"); clippy `-D warnings` exit 0; fmt exit 0. Switch-off tests unchanged and passing.

**Seventh round: the five-frame rule on the measured focus curves.** The review checked the sixth round's arithmetic
and found its premise wrong: it took the engine's curve to be as narrow as the finest band's narrowest ring, while
the stacks' own fitted curves are about twice as wide at the narrowest tile, and the scarab's plan flipped on one
ring near its signal floor. ~~The narrowest ring of the band used (else 0.85 of the width).~~ Now:
- **The curve widths:** `step.coherent.tile_fits[].energy_sigma`, the sigma of each fitted tile's through-focus
  energy in 0.06 to 0.30 cycles/px (lens units), which the estimator already records. The model: the engine's two
  1-2-1 passes add 1 frame squared; above 30 % of the peak lies 3.10 smoothed sigmas; the worst phase holds floor(L)
  frames; so 5 frames need `step <= 0.792 x` the energy sigma (`run_step`). DERIVED.
- **Robust narrow end:** the 10th percentile of the fitted tiles (`FIT_PERCENTILE`), only with at least 10 fitted
  tiles (`MIN_FITS`, the estimator's own floor for offering a step). With 10 to 24 tiles that is the 2nd or 3rd
  narrowest, never the single narrowest, so one noisy tile cannot decide a plan; no ring is used at all. On the
  owner's stacks it reads 28.6 (butterfly), 23.7 (scarab), 23.5 (golden beetle), 25.8 (weevil) units, allowing steps
  22, 18, 18, 20: 0.6 of the width (12, 10, 12, 12) passes on all four. MEASURED (widths, `results/logs/*.json`);
  DERIVED (steps).
- **Fallback** with fewer than 10 fitted tiles or none: the band's own energy width, `W / sqrt 2`, narrower than any
  measured tile curve on the owner's stacks (1.0 to 1.3 W3 at the narrowest); it holds the step to about 0.56 W.
- ~~**ARGUED, not measured:** that the engine's own peak curve (its depth guide's finest band) is at least as wide as
  the estimator's fitted tile curve.~~ Overturned by measurement (eighth round, below): the engine's curve is 20 to
  36 % narrower than the tile fits.
- **Kept as built:** travel of the larger of 3 steps and 1.5 widths past each end; per-side ownership; a missing
  suggested end read as reaching past the sweep.
- **Wording:** no rings and no percentages of a peak in the owner's line. Held branch: ", held to 9 so the
  restoration can still find where each surface is sharpest" (the review's words). Kept with the owner's marks,
  shortened: "Step 9 kept: step 25 needs Start at 62425 or lower and End at 62975 or higher".
- **The night 5 beetle** (curves 43 to 73 units) now passes the five frames at 0.6 of its width, step 25; with marks 75
  units past each end it is planned at 25, and one unit less is refused. UNVERIFIED whether 25 keeps 8 tiles with full
  travel (the review expects it to; not rendered).
- **The owner's four stacks** (DERIVED; step and groups only, any widening of the calibration's bounds unknown):
  butterfly step 12, groups on every plane, 6 % by the model and 8 % by the journal: under 10 %, **today's plan
  stands**; scarab **step 10**, groups on every plane, **18 %**; golden beetle **step 12**, **31 %** (journal; 32 %
  model); weevil **step 12**, no groups, **41 %**. These match the review's figures; my sixth round's 9, 10, 10 (and
  10.5, 17, 30 %) differed only because of the ring premise.
- Tests: `five_frames_above_thirty_percent_bound_the_step` (the four owner stacks with their real tile widths plan 0.6
  of the width; one noisy tile cannot decide; narrow curves do and the line says so in plain words; the fallback with
  9 tiles and with none; the beetle), the beetle and failing-input tests at step 25. `cargo test --locked -p
  strehl-ui --bin strehl-ui` exit 0, 1858 passed, 58 ignored ("Compiling strehl-ui"); clippy ("Checking strehl-ui")
  and fmt exit 0; switch-off tests unchanged.

**Eighth round: the engine's curve, measured, and a span guard.** Lane restore-short measured the engine's own focus
curve and its review checked it (`reviews/restore-short-2.md`, impl/review-step a751db730; `restore-short.md`
sections 9 and 10): the engine's curve is 20 to 36 % narrower than the estimator's tile fits; in energy sigma the
narrowest tile is 0.72 W (weevil) and 0.77 W (beetle). MEASURED (by that lane and its review). So:
- **The five-frame rule reads `W / sqrt 2` (0.71 W) always** (`curve_width`), just under the engine's narrowest tile
  curve; it holds the step to 0.56 W. ~~The 10th percentile of `tile_fits[].energy_sigma`.~~ The tile-fit path and its
  tests are removed rather than kept as a "more cautious of the two": the tile fits are wider than the engine's
  curve on every measured stack, so the minimum of the two would always be `W / sqrt 2`, and code that can never
  decide is only a trap. The 0.6 margin still bounds a fallback band's step; on the owner's stacks the five-frame
  bound is the one that acts.
- **Span guard:** a coarser step is planned only when Start to End, on the plan's final bounds (after any widening of
  the calibration's own), spans at least 20 measured widths (`MIN_SPAN_WIDTHS`); otherwise today's plan stands and the
  line reads "Step 6 kept, with today's highlight groups: Start to End is too shallow for a coarser step". Why: the
  engine's contrast test (a peak at least twice the curve's lowest sample in the stack) fails on shallow stacks and
  the calibration records no contrast; everything that lost the restoration spanned 8 widths or less, everything at
  10 or more kept it; the owner's four span 37 to 68 (ARGUED from eight cases by that review). The night 5 beetle's A1
  was a 6.3-width slab inside the subject.
- **The row** with the switch on states the planner's step and its share of the width computed from them (0.55 on
  the butterfly), and "today's plan kept" whenever the plan stands for any reason.
- **Tests:** `five_frames_above_thirty_percent_bound_the_step` (the owner's four stacks plan 11, 10, 11, 11 with and
  without their tile fits; the held line in plain words; the beetle 24), `a_coarser_step_needs_twenty_widths_from_
  start_to_end` (19 widths kept, 20 planned, counted after widening, the beetle's 270-unit part with full travel and
  its A1 slab kept), `the_night_5_beetle_with_full_travel` (kept, too shallow; the whole beetle at 22 widths
  planned), the failing-input sentence at step 24, the desktop test (the fixture spans under 20 widths: marker today's,
  row "today's plan kept"). `cargo test --locked -p strehl-ui --bin strehl-ui` exit 0, 1859 passed, 0 failed, 58
  ignored ("Compiling strehl-ui"); clippy `-D warnings` exit 0; fmt exit 0; switch-off tests unchanged.
- **The owner's four stacks** (step and groups; spans 37 to 68 widths, all over 20; any widening of the
  calibration's bounds unknown, the readouts deleted): butterfly step 11 with groups on every plane would save
  nothing (journal -0.1 %, model -2 %): **today's plan stands**; scarab **step 10**, groups on every plane, **18 %**;
  golden beetle **step 11**, groups on every plane, **24 %** (journal; 26 % model); weevil **step 11**, no groups,
  **36 %**. DERIVED; these match the review's 11, 10, 11, 11 and 0, 18, 24, 36 %.

## Labels

| Claim | Label |
| --- | --- |
| C2 offers 8 or 9 on the owner's stacks; saves 11 to 24 % | MEASURED (estimator); DERIVED (time) |
| Every 2nd plane: B2 0.989 to 0.996, restoration off; within the null | MEASURED |
| Every 2nd plane: no visible change at native size | ARGUED (my eye, rule-chosen places) |
| Every 3rd: measurable, not visible at native; every 6th visible enlarged | MEASURED / ARGUED ("within the null" overturned) |
| Web size: no thinning distinguishable | MEASURED (B1) / ARGUED (emulated crops) |
| Noise: in focus unchanged, defocused up to k times | MEASURED; cause ARGUED |
| Thinner arms get a crisper restoration target | MEASURED |
| Leaving rungs out equals fusion off | MEASURED |
| Rungs borrowed across a coarse step spoil glints | MEASURED at every 6th plane; at every 2nd MEASURED by the review (0.975, fringe), cured by groups on every plane (window) |
| Windows stand for whole stacks | ARGUED (butterfly window and full-depth arms agree) |
| ~~Margin 0.7 of the width halves capture time~~ | overturned: 0.6 (ruling); with groups on every plane 1 to 41 % less time (DERIVED) |
