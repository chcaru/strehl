# Lane qf-step34: step 34 at the close-up, stage zero (hunt log Q10)

Branch `impl/qf-step34`, worktree `C:\strehl-scratch\impl\wt\qf-step34`, based on main of 2026-12-20. Ledger row
`quality-fixes-qf-step34-2026-12-20`. Renders and analysis only: nothing in the engine or the desktop was
edited or built. Scripts, tables, maps and crops are under [qf-step34/](qf-step34/).

## The answer

**Neither.** At matched restoration, the self-aligned step-34 subset of night 11's close-up is not visibly
worse than step 17 at the antenna club or at fine scale edges, and the whole frame shows no focus banding
between its planes. Its measured costs are small: about 5 % of mid-band detail power in the sharpest cells,
the same on a kept plane as midway between two, and 1.8 times the finest band's noise power in smooth tones,
which does not show at native scale. In the owner's Web and HDR exports (GlitterWeevil develop without
its Adaptive part) the three arms look alike; at Web size even step 68 does. The deliberately worse arm
(step 68) and two planted defects fail the same measures, so they can see a loss of this kind.

Labels: the numbers are MEASURED (commands below); "not visible" is my eye on native crops, with a planted
0.5 px blur beside them as the eye's control; nothing here is a conclusion until an independent review. One
subject, one 64-plane slab (60,000 to 61,071), one lens, f/8.

## 1. The arms

Input: night 11's product close-up of the glitter weevil, `caps\night11\product\stack-1797591159745-115392`
(64 planes at step 17, 512 RAWs, read only; its listing of 516 files was equal before and after every job).

- Step 34 is every second plane (planes 0, 2, ..., 62: 32 planes, 384 RAWs); step 68 is every fourth (16
  planes, 192 RAWs). Built by `scripts/subset.py` (the hunt's, changed to **copy** the RAW archives: the sheet
  forbids links into a capture). Every copy is byte-identical to a source archive (`tables/verify-subset.txt`).
  Night 11 shot its highlight groups on every even plane, so both subsets carry rungs on every kept plane,
  as a real step-34 capture with rungs on each plane would.
- Each arm solved its own alignment in its own render, into a private `STREHL_CACHE_DIR` (a fresh map per
  arm). Step 17's census chose the ordinary map (S3); step 34's and step 68's chose the in-focus map (S4).
  Every later render of an arm named its own map through `STREHL_WARPMAP` (copied into that render's work
  folder). Identity control: step 17 rendered again through its named map gave the first render's master
  bit for bit (`cc01f466...`, MEASURED).
- Candidate 22's command line (`integration\c22b\package\strehl-cli.exe`), the desktop's environment for a
  four-shot capture with every setting at its default (`scripts/render.py`, from qf-restack's runner), GPU
  fold, `STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=2048`, `STREHL_PYRAMID_WORKERS=2`; each render
  under the queue ticket and `gpu.lock` with `wow=0` and 27 GB available at its start.

| Render | Planes | Map | Restoration (from its log) | Master SHA-256 | Lowest GB |
| --- | --- | --- | --- | --- | --- |
| `s17-def` | 64 | own solve (S3) | measured, cutoff R/G/B 0.414/0.464/0.534, "not stored: it fails the screen" | `cc01f466981193a7...` | 26.6 |
| `s17-id` | 64 | `s17-def`'s | as `s17-def` | `cc01f466981193a7...` (identity) | 30.9 |
| `s17-off` | 64 | `s17-def`'s | off (no restoration line) | `2aaf8af6cb702d6e...` | 31.1 |
| `s34-off` | 32 | own solve (S4) | off | `7ed3c3b753237446...` | 23.8 |
| `s68-off` | 16 | own solve (S4) | off | `730fba5ef1aef06f...` | 34.0 |
| `s17-giv` | 64 | `s17-def`'s | GIVEN 0.414/0.464/0.534 (its own fit: green 0.464) | `4c3aa13db955ba93...` | 32.8 |
| `s34-giv` | 32 | `s34-off`'s | GIVEN 0.414/0.464/0.534 (its own fit: green 0.460) | `d8cbb5a4e4ee6794...` | 32.5 |
| `s68-giv` | 16 | `s68-off`'s | GIVEN 0.414/0.464/0.534 (its own fit: green 0.424) | `ea27de3caebc771d...` | 28.9 |

Full hashes, commands and exit codes (all 0): `tables/render-ledger.txt`. The renders took about a minute
each; no timing is claimed.

## 2. Matched restoration

Two matched pairs: restoration off for every arm, and one cutoff for every arm. The cutoff is the full
depth's own measured fit (`s17-def`), given by `STREHL_OPTICAL_RESTORE_CUTOFF=0.414,0.464,0.534`. Each given
render's log reads "GIVEN by STREHL_OPTICAL_RESTORE_CUTOFF, not measured on this stack" and
`event=optical-restore state=given cutoff=0.464` (VERIFIED in all three logs). The off renders have no
restoration line and no `optical-restore` event (VERIFIED).

Why not a hand-written store, as qf-restack section 6 did (VERIFIED by reading
`choose_cutoffs_steady` in `merge_cmd/optical-restore.rs`): a stored fit is consulted only when the stack's
own fit is short, unmeasurable or (with the steady rule) fails its screen. On this capture every arm's own
joint fit measures, and `s17-def` used its own fit although it "fails the screen", so a store would not
have been read and each arm would have restored with its own cutoff. The given cutoff is the one route that
binds every arm. The owner's cutoff store was never opened.

The restoration's strength is close but not identical (from the logs' G lines): designed MTF at 0.2/0.3
cycles/px 0.67/0.41 for step 17 and 0.67/0.40 for step 34; blend transfer 0.98 against 0.93. Step 68's
noise budget held it lower (0.60/0.34).

## 3. Controls first, and how each measure can be fooled

All measures are on the linear masters, per 16 px cell, with difference-of-Gaussian bands B0 (sigma 0.5/1
px, the finest), B1 (1/2 px) and B2 (2/4 px) (`scripts/audit.py`). Powers, not correlations, because each arm
is aligned on its own and a sub-pixel placement difference must not read as a loss.

**Flat region first (smooth tones, the noise).** Smooth cells are subject cells at mid level with the least
B0 power. Step 34 against step 17, restoration matched: finest-band power **x1.80** (B1 x1.32, B2 x0.99); step
68 x3.26. Restoration off: x1.80 and x3.26. So noise power goes with the plane spacing, as averaging fewer
planes predicts (MEASURED; the hunt's x1.87 to 1.90 used cells chosen on the full render alone, which biases
upward, see below). At native scale in a smooth tone the three arms look alike at T1; a high-pass view
magnified 60 times shows step 68's grain and a little more in step 34 (crops below).

**The failing inputs** (each must read as a loss, and did; cube-root luma, glints left out):

| Input | All detailed B1 | Sharpest third B1 | Midway minus on-plane B1 |
| --- | --- | --- | --- |
| Step 68 at the given cutoff (a real, worse arm) | 0.857 | 0.845 | **-0.051** (farthest cells 0.819) |
| Step 68, restoration off | 0.919 | 0.907 | **-0.046** |
| Blur plant, 0.5 px everywhere | 0.904 | 0.904 | 0.000 |
| Banding plant, 0.7 px only midway between step-34 planes | 0.949 | 0.949 | **-0.192** |
| Fool plant: 0.5 px blur plus noise raising smooth B0 to x1.86 | 0.904 | 0.904 | 0.000 |

**How each measure can be fooled, found by running it:**

1. *Glints.* The glitter scales' specular glints change brightness between arms and dominate a cell's power.
   On linear luma with glints in, step 34 read B1 0.878 on a kept plane and 1.147 midway, a "phase effect"
   of +0.27 the wrong way (step 68 +0.22), and 64 px tiles from 0.23 (1st percentile) to 2.35 (95th); the
   lowest tiles were glints seen brighter in one arm, the scales around them the same
   (`tables/audit-giv-linear-symmetric.txt`; the first linear run, `audit-off-linear-refselected.txt`). Fix:
   cube root of luma, and cells with any pixel over 0.8 (linear, reference white 1) dilated by one cell
   left out (8.5 to 12 thousand of 89 thousand subject cells).
2. *Selecting on the reference.* Choosing cells by the step-17 render's own power favours cells where its
   noise happened to be low or high. Choosing "smooth" cells that way made the arms' noise read high: step 34
   x1.95 and step 68 x3.75 against x1.80 and x3.26 with fair selection; the detailed cells moved by under
   0.01 (`tables/audit-off-cbrt-refselected.txt` against `audit-off-cbrt-symmetric.txt`). A plant made from
   the reference cannot show this bias. Fix: cells chosen on the mean of the arm's and the reference's power.
3. *Noise refills the finest band.* The fool plant shows it does not here: with noise matching step 34's
   rise, the detailed cells read exactly as the blur alone (0.904), because the detail is far above the
   noise. On smooth cells it reads x1.86. So the finest band of detailed cells is not fooled by this noise
   level; smooth cells are only noise.
4. *The depth classes.* The depth map is `s17-def`'s (fractional sharpest plane per 16 px cell); it fills
   cells it cannot measure with one value (21.738; 415 of 9,470 detailed cells), which are left out of the
   distance classes. The detailed cells' depth spans the slab (10th, 50th and 90th percentile planes 8.7,
   30.7 and 50.7), so both phases are well sampled at every depth. Its peak contrast is nearly two-valued,
   so the "contrast" split holds only a low third and a top two thirds.
5. *Whole squares.* The per-place ratio over whole 384 px squares (`scripts/places-ratio.py`) reads step 34
   at 1.10 to 1.31 of step 17 in B1 at the four detail places, and step 68 at 1.04 to 1.39: it does **not**
   fail on the worse arm, so it is not used to show the absence of a loss (`tables/places-ratio-*.txt`).
   Its reading above 1 is not explained (ARGUED: out-of-focus parts of each square, where fewer planes
   average less blur, as the low-contrast cells in section 4 read 1.2).

## 4. The whole frame (banding and detail)

`tables/audit-giv-cbrt-symmetric.txt` (given cutoff) and `tables/audit-off-cbrt-symmetric.txt` (off).
Power ratio against step 17 over detailed cells, B0 / B1 / B2:

| Arm | Cells | All detailed | Sharpest two thirds | On a kept plane | Midway | Midway minus on (B1) |
| --- | --- | --- | --- | --- | --- | --- |
| Step 34, given | 9,481 | 0.983 / 0.960 / 0.954 | 0.975 / 0.951 / 0.944 | 0.980 / 0.958 / 0.957 | 0.987 / 0.961 / 0.955 | **+0.003** |
| Step 34, off | 11,781 | 0.977 / 0.960 / 0.960 | 0.970 / 0.952 / 0.950 | 0.960 / 0.952 / 0.962 | 0.976 / 0.957 / 0.958 | **+0.005** |
| Step 68, given | 9,488 | 0.794 / 0.857 / 0.908 | 0.784 / 0.845 / 0.893 | 0.838 / 0.886 / 0.932 | 0.765 / 0.834 / 0.896 | -0.051 |
| Step 68, off | 11,785 | 0.942 / 0.919 / 0.931 | 0.932 / 0.907 / 0.918 | 0.962 / 0.944 / 0.957 | 0.911 / 0.897 / 0.922 | -0.046 |

- **No banding at step 34.** Cells whose sharpest plane lies midway between two step-34 planes keep as much as
  cells on a kept plane (+0.003 and +0.005), where the banding plant reads -0.19 and step 68 -0.05. The maps
  of the B1 ratio per 64 px tile (`qf-step34/maps/`, log2 ratio, red lower, blue higher, grey equal, dark no
  detailed cells) show speckle and no contour that follows depth for step 34; step 68's are redder.
- **A small even loss at step 34**: 0.95 of B1 and B2 power in the sharpest cells (about 2.5 % of amplitude),
  the same restored or not and the same at every depth phase. Its band shape is not a blur's (the 0.5 px blur
  loses B0 0.77, B1 0.90, B2 0.97). The cause is not identified (ARGUED candidates: the arm's own in-focus
  alignment, its other highlight-rung fusion, its weaker blend transfer). Cells of low depth contrast (out of
  focus) read 1.2 in both subsets: fewer planes average less blur there.
- 64 px tiles (glints out): step 34 median 0.970, 5th percentile 0.73; step 68 median 0.867, 5th percentile
  0.61. The lowest step-34 tiles were looked at (crops `off-worst-*`): glint brightness and out-of-focus edges,
  the scales unchanged.

## 5. Native crops (rule 57, masters)

`qf-step34/crops/`, captions in `crops/captions.txt`. Linear masters through the review's `rv.py` T1
(master unit as reference white), the same transform for every panel; panels step 17 | step 34 | step 68
unless named; origins and sizes in the names. Places chosen by rule from the step-17 render before any arm
was looked at (`scripts/places.py`, `tables/places.txt`): the club at the hunt log's two places, the 99th
and 90th percentile squares of in-focus B1 detail, and the flattest lit square.

What I see:
- **Club** (`giv-club-a-*`, `giv-club-b-*`, `eyecal-club-*`): step 34 and step 17 cannot be told apart, at
  native and at 2x. The eye-calibration strips put step 17 blurred by 0.5 px third: it is the softest panel
  at both club places and on the edge square, so the eye can see a loss of that size here. Step 68 is a
  shade softer than step 17 in the brown scale texture at club A, not at club B.
- **Fine scale edges** (`giv-edge-p99-*`, `giv-edge-p90-*`, `eyecal-edge-p99-*`): the same.
- **Smooth tone** (`giv-smooth-*`): equal at T1; the x60 high-pass view (`giv-smooth-highpass-*-x60.png`)
  shows the grain rising from step 17 to 34 to 68.
- Glints differ in brightness between all arms (the arms fold different highlight groups); that is not a
  property of the step and is not judged here.

## 6. The owner's Web and HDR exports

Made the way the desktop makes them, by a scratch headless desktop of the candidate 22 package
(`Strehl.exe` from `integration\c22b\package\`, driven by `scripts/strehl-control.py` through
`scripts/export-drive.py`), one session per arm, each under a queue ticket and `gpu.lock`.
- Isolation: scratch catalogue (`scripts/cat-build.py`: the three arms as runs, copies of the develop and
  export presets with destinations emptied), scratch output, `LOCALAPPDATA` and `XDG_STATE_HOME` in the work
  folder, and a capture settings file whose controller is `127.0.0.1:9` with a zero key, so the session
  could reach neither the rig nor the heating. The export destination was checked to lie inside scratch
  before the export was started (it was each arm's run folder).
- Develop: the GlitterWeevil preset's adjustments as the recipe's global part (contrast 20, highlights 30,
  vibrance 50, saturation 10, the rest 0; VERIFIED in `tables/export-recipe-s34.json` and the session log),
  the ground key the desktop seeds itself. **Deviation:** the preset's Adaptive part was not applied; it
  needs the desktop's own analysis of the photograph, which no control operation reaches. The same for every
  arm.
- Export: the Web (AVIF, Rec.2020 PQ, long edge 2546, Mitchell, sharpen 0.5 / 0.8 px) and HDR (AVIF,
  Rec.2020 PQ, full size) presets, ticked and run with `export_ticked_presets`. Each session wrote two files;
  every master was unchanged (hash before and after); session log with the files' hashes in
  `tables/export-sessions.txt` (the first step-17 session at 12:07 was refused for a reused session path and
  exported nothing; its retry at 13:56 did).

Crops (`crops/web-*` and `crops/hdr-*`): decoded once with `rv.py cache`, shown through T1 (PQ to nits / 203,
Rec.2020 to Rec.709), panels step 17 | step 34 | step 68. Web crops are 160 px at 2x at the master places
scaled by 2546 / 9504; HDR crops are 384 px native at the master places.

What I see:
- **Web size:** the three arms cannot be told apart at the club, the edge squares or the smooth tone. The
  Web export's 3.7x reduction and sharpening hide even step 68's loss.
- **HDR:** as the masters: step 34 and step 17 alike at the club and the edges; no grain in the smooth tone
  in any arm at T1.

## 7. For the capture (DERIVED unless marked)

**The subject's depth.** From the records, the in-focus range at f/8 at the close-up:

| Source | In focus | Span (units) |
| --- | --- | --- |
| Night 11's survey replayed (`qf-survey.md` test 2c) | 56,152 to 62,137 | 5,985 |
| Day 12, pass 2 / pass 3 readouts (`rig-day12.md`) | 56,192 to 62,379 "and past an end" / 56,205 to 62,386 | 6,187 / 6,181 |
| Day 12, host marks after the passes | 56,086 to 62,257 (widest 56,036 to 62,234) | 6,171 |
| Hunt log Q10's low end (a sweep's first detail) | 54,082 to 62,100 | 8,018 |

So about 56,100 to 62,400 (6,300 units); the hunt's 54,082 is a sweep's first non-zero position, not a
measured in-focus end. Not found: a survey reading of the near end below 56,000 with detail, the far end
beyond 62,400 ("past an end" on day 12), and a depth reading on any other subject.

**Seconds and bytes a plane** (MEASURED from night 11's `events.jsonl` and files,
`tables/capture-figures.txt`): a plane with highlight rungs 48.8 s, without 35.2 s (41.99 s average with
rungs on every second plane); RAW archives 46.1 MB per base RAW and 30.9 MB per rung RAW, so 0.431 GB a plane
with rungs on every plane, 0.308 GB with rungs on every second plane.

| Range | Step | Planes | Minutes (rungs every plane / every second) | GB (rungs every plane / every second) |
| --- | --- | --- | --- | --- |
| 56,152-62,137 | 17 | 353 | 287 / 247 | 152 / 109 |
| 56,152-62,137 | 34 | **177** | **144 / 124** | **76 / 55** |
| 56,086-62,386 | 17 | 371 | 302 / 260 | 160 / 114 |
| 56,086-62,386 | 34 | **186** | **151 / 130** | **80 / 57** |
| 54,082-62,100 | 34 | 236 | 192 / 165 | 102 / 73 |

Plane counts are `floor(span / step) + 1`. Rungs on every kept plane is what this test rendered; rungs on
every second kept plane would put 68 units between rung planes, which this test did not render. Night 11's
step-17 rungs were also on every second plane, so the safe copy of night 11 is rungs on every kept plane.

Two facts the root needs before ordering it:
- **Time against the heating.** 144 to 151 minutes at step 34 with rungs on every plane is two holds of at
  most 75 minutes each, and this capture holds the heating off for that long (the hunt log's budget was
  170 minutes of heating off a night).
- **Disk.** The receiver writes to `D:\StrehlCaptures`; D: shows 56 GB free today with a 12 GB floor, so 44
  GB usable: a whole step-34 capture (55 to 80 GB) does not fit as D: stands (MEASURED `df` at 12:20).

**An intermediate step.** Night 11's 17-unit spacing allows only multiples of 17 as even steps: 34, 51, 68.
Steps of 24 or 26 cannot be made from it. A keep-two-skip-one subset has a mean step of 25.5 but gaps of 17
and 34, so at its worst depth phase it is step 34. Since step 34 shows no phase-dependent loss here, an
intermediate step buys no detail; it would buy noise: noise power measured x1.80 at step 34 and x3.26 at
step 68, about in proportion to the step, so about x1.5 at 25.5 (DERIVED from two points), for 235 planes
and about 190 minutes instead of 177 and 144. On this evidence step 34 is the better trade, and step 51 is
untested (the step-68 arm shows where the loss begins).

## 8. What I did not check

- Another subject or another slab; the club sits at about planes 4 to 13 of this slab and the edge squares
  at about 16 (median depth 15.7 and 15.9).
- A real step-34 capture: the subsets inherit step 17's per-plane timing, light and drift; a real capture
  takes half as long, so it drifts less per plane and its lamp wanders differently.
- The CPU fold (by rule, not run).
- The cause of step 34's even 5 % in B1 and B2 (section 4).
- The preset's Adaptive part in the exports (section 6).
- Rungs on every second kept plane (step 68 between rungs).

## Commands and exit codes

- Subsets: `python -I scripts/subset.py <capture> 2 <scratch>\arms\n11-k2` and `... 4 ...\n11-k4` (exit
  0); `python -I scripts/verify-subset.py` (exit 0; 384 and 192 copies, 0 differ; listing unchanged).
- Renders: `python -I scripts/render.py scripts/b1.txt`, `b2.txt`, `b3.txt` (exit 0; eight stacks, each exit
  0, input unchanged; `tables/render-ledger.txt`).
- Analysis under the lock (`scripts/lockrun.py`, a ticket and `gpu.lock` for each turn, the root's rule of
  11:00): `audit.py` runs (exit 0, 25 to 69 s a turn), `scripts/audits.py` for the final three.
- Crop-sized scripts (outside the lock): `places.py` (run once before the root's 11:00 rule, about 1 GB),
  `places-ratio.py`, `crops.py` with `crops-masters.txt`, `eyecal.py`, `rv.py`, `capture-figures.py` (each
  exit 0).

## Kept and deleted

Kept in scratch `C:\strehl-scratch\impl\qf-step34\` until the root's word: the eight renders' masters
(`runs\<arm>\master.tiff`), the six exported AVIFs beside the given-cutoff masters, logs, depth maps and
solved maps (`work\<arm>\`), the audit outputs, the scratch desktop's catalogue and session folders
(`desk\`). Scratch holds about 7 GB. Deleted
after the renders: the two subset folders (19.5 GB of copies; `subset.py` rebuilds them byte for byte), the
identity render's master and result, and four `result.tiff` files not needed. Kept in git: this record,
`qf-step34/` (scripts, tables, maps, crops and captions).
