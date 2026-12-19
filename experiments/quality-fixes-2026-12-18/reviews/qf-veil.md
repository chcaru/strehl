# Review of qf-veil (quality fixes of 2026-12-18): the veil at a depth step

Independent review of lane `qf-veil` ([../qf-veil.md](../qf-veil.md), head `088f3cf10`), on branch
`impl/qf-review-veil`. Evidence under [qf-veil/](qf-veil/): `scripts/`, `results/`, `crops/` with
[captions.txt](qf-veil/crops/captions.txt). Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. No timings.
Research only: nothing here is product code.

## Verdicts

| Attack | Lane's claim | Verdict | In one line |
| --- | --- | --- | --- |
| 1 Cause | Coarse levels 3-6 take frames 0-20, whose light spills over the eye | **corrected** | A fold selection, yes; but most of the light enters through the **base** level (about two thirds), then levels 4-5; the veil is wider than the profile says and smaller near the edge; plane 47's own +0.2 to +0.37 is light in the scene |
| 2 The arms' failures | "No rule from per-coefficient energy and depth tells the eye from glitter" | **confirmed, sharpened** | The failure is the map, not the idea: on the glittering weevil the "nearest peak" lies 35-46 bins (140-180 frames) in front of the fold's choice on nearly every coefficient. Restricting coarse levels by a good map halves the band; no map built so far is good |
| 3 Experiment | (reviewer's own) | **negative** | "Compose only where the candidate is darker" keeps the eye's gain (+0.71 / +0.98 to +0.32 / +0.52 at 24 / 16 px) and removes arm 3's haze, but punches black voids round glints and costs hair ridges 9-15 % on the weevil |
| 4 The lane's limits | member-1 and fewer decoder threads stand in | **lowered, not refuted** | Member-1 carries the same band; the verdicts transfer in kind; the arms' numbers at the owner's settings stay UNVERIFIED. Threads: scheduling only (byte-identical, below) |
| 5 Off byte-identical | VERIFIED | **confirmed** | My own build of this branch, off, GPU and CPU (lane's low threads): `20e5e81d`, equal to the base candidate 19 |

## 1. The cause

**Method.** A fresh region dump of the member-1 fold (render `m1-dump-off`, the lane's executable, prototype off,
restoration off, the lane's two rectangles). Its master is `090726b8`, byte-identical to the lane's GPU render
`m1-today`: the dump forces the CPU fold and changes nothing (VERIFIED). `scripts/levels.py` reads everything on
**one set of edges**: the edge, per row, of the *eye composite* (every level from frames 36-55, today's weights kept
there), which is the eye's own silhouette where it is sharp. Every array is read at the same absolute columns. It then
splits `fold - eye composite` exactly by level and by frame group (`D = sum_k E^k(F_k - Fe_k)`; the levels add to
0.61 against 0.65 measured directly, the rest from coefficients the eye frames give no weight). Exit 0 throughout.

**The measure moved the band.** The hunt's and the lane's headline compares the fold on its own edges with plane 47
on its own edges. The fold's edge lies 5 plane px (10 master px) further out than any single frame's (lane's data:
fold 376, frames 370-375; `abs_positions.py`, results/abs-positions-lane-dump.txt), so "16 px" names different
places in the two. Its baseline, 100-150 px into the eye, also lies inside the veil. On common edges (MEASURED,
results/levels-m1.txt, master-px from the eye's edge):

| | 80 | 48 | 32 | 24 | 16 |
| --- | --- | --- | --- | --- | --- |
| fold rebuild, own baseline | +0.14 | +0.30 | +0.17 | +0.57 | +0.62 |
| master `090726b8` on the same edges (master_on_edges.py) | +0.12 | +0.30 | +0.22 | +0.56 | +0.65 |
| eye composite (frames 36-55) | +0.08 | +0.12 | -0.12 | +0.20 | +0.19 |
| fold over the eye composite, in the composite's own level | **+0.23** | **+0.43** | **+0.43** | **+0.56** | **+0.68** |

So the veil is a broad lift, +0.4 to +0.7 of the eye's level over 16-48 px and still +0.2 to +0.3 at 64-80 px,
not a 20-30 px band at +0.8 to +1.1 above a clean interior. The master matches the rebuild within 0.05 on these
edges: the ensemble blend, the hull and the steps after the fold add nothing (MEASURED; the lane's 0.04-0.2
rebuild gap was its edge placement).

**Which levels carry it** (band 8-24 master px / 32-48 master px, in the eye's level; results/levels-m1.json):

| Level | 8-24 | 32-48 | Supplied by |
| --- | --- | --- | --- |
| 0-2 | -0.01 | 0.00 | none |
| 3 | +0.01 | -0.01 | |
| 4 | **+0.16** | +0.01 | frames 0-11 (+0.10), 12-23 (+0.02) |
| 5 | **+0.09** | +0.06 | frames 0-23 |
| 6 | -0.08 | -0.10 | frames 0-23 (a dark lobe) |
| base | **+0.43** | **+0.39** | frames 0-11 (+0.28), 12-23 (+0.14) |

The base carries about two thirds of it. At the base cell beside the edge the fold gives frames 0-23 only 9 % of
the weight, but their base value is 24 % above the eye frames' (the defocused pronotum's light, spread at the
base's scale), and that 9 % is the largest single term. The lane's table of weight *shares* listed the base as
"eye 0.55, far 0.07" and so looked clean; shares hide what a small share of a much brighter value adds. Every
frame between 24 and 63 adds nothing measurable.

**Plane 47's own +0.29 / +0.21** (the hunt's reading; on common edges frame 47 reads +0.31 / +0.37 at 24 / 16 px).
Single frames 28-55 all read +0.04 to +0.31 at 24 px and +0.20 to +0.48 at 16 px (levels-m1.txt), flat through 28
planes of focus. Spill from a defocused surface would rise steeply towards the far frames (frames 0-12 read +0.83
to +1.25 and +1.39 to +1.89). So that part is light present at the eye's rim in every frame where the eye is near
focus: its own reflectance at the rim or veiling flare (not separated here; UNVERIFIED which). It is not a fold
product, and the right target for a fix is the eye composite, not zero.

**Verdict: corrected.** The band is a selection effect from frames 0-23, as the lane says. It is not mainly
levels 3-6: it is the base and levels 4-5. It is wider and, next to the edge, smaller than the headline. A fix
must reach the base level, which the lane's arms did (they composed from level 2 down, the base included), so the
arms were not aimed at the wrong levels.

## 2. The arms' failures

`scripts/candmap.py` rebuilds, at level 1, the map that every arm of the lane's family reads: the nearest bin
whose level-1 evidence is an interior peak above the lane's floor (4 x 3 noise units), its distance in front of
the fold's own selection, its own luminance over today's, and its coherence (the spread of that bin over a 9 x 9
neighbourhood). Read in the failing windows (`cand_read.py`; results/cand-read-*.txt, MEASURED):

| Place | Acts (gap 3) | In front of the fold, bins | Candidate darker than today | Coherence, bins |
| --- | --- | --- | --- | --- |
| close-up, eye band 8-24 px | 8 % | 5.4 | 82 % | 1.8 |
| close-up, eye band 32-48 px | 3 % | 4.3 | 67 % | 1.4 |
| close-up, fringe setae | 13 % | 5.1 | 50 % | 2.7 |
| weevil, dark gap (arm 3's haze) | 100 % | 46 | 12 % | 5.2 |
| weevil, arm 4's blotch places | 100 % | 41-42 | 27-37 % | 3.0-5.3 |
| weevil, elytron margin | 97 % | 35 | 8 % | 6.7 |

On the weevil (300 frames, 75 bins) a peak of fine evidence 140-180 frames in front of the surface exists almost
everywhere: glint bokeh rims. The gap rule ("the fold's choice lies 3 bins behind") then fires everywhere, which is
why arm 3 changed 21 % of the picture and why the support test had to strip it back. At the eye the same rule
fires rarely and on a candidate 4-5 bins in front, coherent and darker.

So the failures are products of **the map**, not of restricting coarse levels by depth: the lane's own
counterfactual (levels from 2 down from frames 44-63) and my re-implementation of arm 3 both halve the eye's band.
The map an arm would need: a near surface that is (a) coherent over the surface, (b) within a few depths of field
of the surface behind it rather than anywhere in front, and (c) darker than the veiled value where a veil is
claimed. The engine's own evidence supplies all three quantities and separates these two subjects on them
(ARGUED from the table; one edge and one other subject; no threshold here is validated, and picking one from this
table would be tuning against it).

Arm 4's blotches: seen again in the lane's crops; they sit where arm 3's candidate is 41-42 bins in front, so they
were not wrong today (today's pits are dark) and are the arm's own (confirmed).

## 3. The reviewer's experiment

**Choice, fixed before reading any result.** Physics says spill from a defocused bright surface behind only adds
light to a near opaque one; arm 3's failure on the weevil went the other way (its candidate, a bokeh rim in front of
a dark gap, made the gap lighter). So: arm 3 re-implemented on the dump (`front_darken.py`: bins of 4, level-1
evidence averaged over each coefficient's footprint, nearest interior peak over 12, gap 3, levels 2 to the base, no
support), plus **one** condition: compose only where the candidate bin's own low-pass is darker than today's at
that level. Arm 3 alone runs as the control of the re-implementation. Rebuilds compared with today's rebuild (no
ensemble blend, no hull in either).

**Variants tried: three, one setting each.** Arm 3 (control), arm 3 + darken (the experiment), and a second idea
written beforehand (`coarse_window.py`: coarse levels kept to 8 frames round an edge-aware smoothed level-1 depth,
confidence-weighted). Nothing was tuned. A float32 overflow in the first weevil run was fixed (sums now float64);
the close-up runs were repeated with the fix and gave the same numbers.

| Reading | Today | Arm 3 | Darken | Coarse window |
| --- | --- | --- | --- | --- |
| Eye, own edges, 48 / 32 / 24 / 16 px | +0.40 / +0.43 / +0.71 / +0.98 | +0.31 / +0.25 / +0.36 / +0.66 | **+0.33 / +0.25 / +0.32 / +0.52** | +0.30 / +0.32 / +0.51 / +0.86 |
| Bright side, arm over today, 4 / 8 / 32 px | | 0.96 / 0.97 / 1.23 | 0.94 / 0.94 / 0.97 | 0.98 / 0.98 / 0.96 |
| Close-up hairs, band-pass / ridge (worst) | | rim bristles 0.92 / 0.92 | fringe 0.97 / 1.00; rim bristles 1.08 / 0.96 | 1.02-1.07 / 0.99 |
| Close-up pixels moved (eye / club region) | | 24 % / 53 % | 14 % / 39 % | 38 % / not run |
| Weevil dark windows, mean over today | | gap 1.94, margin 2.51 (haze reproduced) | gap 0.49, pits 0.76, blotch 0.74, margin 0.59 | gap 1.11, margin 1.13 |
| Weevil hairs, band-pass / ridge | | tibia 1.05 / 0.87, tarsus 0.93 / 0.85 | tibia 1.26 / 0.85, tarsus 1.15 / 0.86, tarsomere 1.13 / 0.91 | not run |
| Weevil pixels moved | | 84 % | 65 % | 4 % |

Controls: the re-implemented arm 3 reproduces the lane's teal haze in the dark gap (crop), so the rebuild can show
the failure it is meant to catch (PASS). Ground: neither dump region holds open ground; not measured (NOT RUN).

**Result: negative.** The darken arm keeps the eye's gain (24 / 16 px from +0.71 / +0.98 to +0.32 / +0.52, near
the eye composite's +0.20 / +0.19) and removes arm 3's haze, but where its candidate is a spurious peak 40 bins
in front that happens to be darker, it composes black voids round glints that swallow the scales beside them
(crops `gw-...-x4670-y2150`, plain at 4x), and the weevil's hair ridges lose 9-15 %. It also darkens the pronotum
beside the eye by 5-6 % (4-16 px). Fails "no new edge" and "hairs keep their contrast". The coarse window is
safe-ish but weak (a third of the band at 24 px, a tenth at 16), like the lane's arm 4.

What it shows: the sign test fixes one of the map's three missing properties and not the other two. The voids
are exactly property (b): a candidate far in front of the surface.

## 4. The lane's limits

- **Member-1 for four-shot.** The band reads the same in both (lane: +1.18 against +1.135 at 16 px unrestored).
  The cause (a selection from frames 0-23, mostly through the base) and the map's failure on the weevil
  (single-shot, unaffected) do not depend on it. What does: four-shot noise is about half the amplitude, so
  evidence in noise units is about four times larger; the floor, the gap rule and the support test would fire
  differently. The arms' numbers at the owner's settings are UNVERIFIED; the verdicts are not weakened (ARGUED).
- **Fewer decoder threads.** Only speed: my build, CPU fold, with the lane's `STREHL_DECODE_THREADS=2`,
  `STREHL_PYRAMID_LOOKAHEAD=1`, `STREHL_PYRAMID_WORKERS=1`, `STREHL_HIGHLIGHT_LOADERS=1` gives the same master as
  the GPU fold at the README's values (below; VERIFIED on one stack).

## 5. Off is byte-identical

Weevil 107MSDCF, the owner's single-shot settings from the lane's driver (results in
[qf-veil/results/renders.txt](qf-veil/results/renders.txt), full SHA-256; every input listing unchanged):

| Render | Build | Fold | Exit | Master |
| --- | --- | --- | --- | --- |
| gw-base-c19-gpu | candidate 19 package (`strehl-cli.exe`) | GPU | 0 | `20e5e81d` |
| gw-review-off-gpu | **this branch, my build** | GPU | 0 | `20e5e81d` |
| gw-review-off-cpu-lowthreads | this branch, my build, lane's thread values | CPU | 0 | `20e5e81d` |
| gw-dump-off | the lane's executable, dump on | CPU | 0 | `20e5e81d` |
| m1-dump-off | the lane's executable, dump on, member-1 | CPU | 0 | `090726b8` (= lane's GPU `m1-today`) |

Build: `cargo build --locked --release -p strehl-cli --bin strehl -p strehl-ui --bin strehl-ui` with the round's
lean environment and NASM on `PATH`, exit 0, "Compiling strehl-core" in the log (a first try without NASM failed
in rav1e's build script, exit 101). Verdict: **confirmed**. Caveat: the base is candidate 19's package, the lane's
stated base; I did not build `f145d884d` myself.

## The plain answer

- **Is it fixable in this engine without harming hairs?** Not by a per-coefficient rule on today's evidence: six
  distinct arms (the lane's four, my two new ones; my third re-ran arm 3) either barely move the band or damage
  glitter and hairs. It is fixable in principle: the right coarse and base levels, taken from the eye's frames, bring the eye to its own frames' level
  (the counterfactuals). What is missing is a trustworthy near-surface map at depth steps.
- **Route to fund next.** F4's front layer, built on a coherent depth surface (not on evidence peaks), with the
  near layer's base and coarse levels taken only from frames within its depth of field and composed at full
  resolution with a matte. Acceptance: the eye against the eye composite on common edges, hairs over deeper
  surfaces, the glittering weevil, the ground. Size: about **6 to 9 days** (depth surface and matte 3-4, the fold
  hook on CPU and GPU 2, controls on three subjects and a review 1-2, timings 1); more if F4's mattes stay weak.
  Before it, half a day: put the common-edge measure (eye composite reference) into the round's veil script, so the
  next lane is judged on the right numbers.
- **What the log should say about Q15.** Defect confirmed and re-measured: on common edges the fold lifts the
  eye's margin by +0.4 to +0.7 of the eye's level over 16-48 px and +0.2 to +0.3 out to 80 px, against the eye's
  own frames; the light comes from frames 0-23, about two thirds of it through the base level, the rest through
  levels 4-5; restoration and the finishing steps add nothing. The +0.2 to +0.37 that plane 47 shows at 16-24 px is
  light in the scene. Six depth-step arms failed for one reason: their near-surface map takes glint bokeh 35-46
  bins in front of a surface for a surface. Status: open; route F4 with a coherent depth surface, about 6-9 days;
  not a fold-weight change.

## Commands and exit codes

- Renders (`scripts/render.py`, the lane's driver with this review's paths; start line 27 GB available on the
  root's word of 20:01, stop at 10 GB; ticket and lock; idle probe idle_s over 50 000, wow 0):
  `m1-dump-off` exit 0 (lowest 23.0 GB), `gw-dump-off` exit 0 (lowest 17.1 GB), `gw-base-c19-gpu` exit 0
  (lowest 12.9 GB: a Python run of mine overlapped it), `gw-review-off-gpu` exit 0 (24.8 GB),
  `gw-review-off-cpu-lowthreads` exit 0 (15.8 GB).
  A first attempt waited 85 minutes for 33 GB that the machine did not reach, then was stopped by me (its own pid)
  when the quiet flag rose; its ticket was withdrawn.
- Analysis, all exit 0: `abs_positions.py`, `levels.py`, `master_on_edges.py`, `candmap.py` and `cand_read.py` on
  both subjects, `front_darken.py` DARKEN=0/1 on the close-up regions 0 and 1 and the weevil regions 0, 1, 2,
  `coarse_window.py` on the close-up region 0 and the weevil region 0, `measure_arm.py` after each, `crops.py`.
  One Python process at a time, under about 3 GB.

## Kept and deleted

In git: scripts, result tables and crops (about 0.5 MB). Scratch `C:\strehl-scratch\impl\qf-review-veil\`: renders,
dumps (4.1 GB) and npz files deleted at the end, after the numbers above were recorded; the two executables
deleted. The worktree's `target` is left for the root. No file of `%LOCALAPPDATA%\strehl` was opened; captures
only read.
