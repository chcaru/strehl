# Review of qf-depthwin (quality fixes of 2026-12-18): a per-place depth window on the fold

Independent review of lane `qf-depthwin` ([../qf-depthwin.md](../qf-depthwin.md), head `ca960d31d`, code `f6bc9aa75`
and the two commits before it), on branch `impl/qf-review-depthwin`. Scratch `C:\strehl-scratch\impl\qf-review-depthwin\`.
Scripts, tables and crops under [qf-depthwin/](qf-depthwin/). Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.
No timings. Work in progress: this section was written first, for the root, before the rest of the review.

## 1. Pass lines for stage one

Stage one (built by the author in another worktree): a window of about two depths per place, a rule for fused
highlights, a windowed ensemble mean, GPU fold only. Every line is read on GPU-fold renders at the owner's settings
(the desktop's four-shot defaults, `scripts/arms.py`), every arm of a capture pinned to one warp map, against
"today" = the same build with the switch unset. Captures: the ladder (`stack-1796555766941-2293`), the dragonfly
(`stack-1795713444768-14989`), and held out, run once each: the green scarab (`stack-1796268703331-23913`, fused
glints to 28 x white, used by the fusion review as its held-out capture) and the close-up (night 11 `product`). The
glittering weevil is no longer held out: the author has looked at it. Every number below in "failing input" and
"prototype" was run by me on the author's kept masters unless it says otherwise (scripts in `qf-depthwin/scripts/`,
outputs in `qf-depthwin/tables/`).

| # | Protects | Statistic, region | Line | Failing input (run) | Prototype | How it can be fooled |
| --- | --- | --- | --- | --- | --- | --- |
| 1a | The band beside the ladder's stripe: no speckle | Clamp-held share (clamped and unclamped render of the same build differ by over 2 %), edge box (5500, 4760, 80 x 230), against the mean of flat boxes 1 to 4 (`pl.py clamp`) | edge at most flats + 0.05 | today: edge 0.872, flats 0.357 | 0.215 against 0.30 (pair across builds w1/w2; to re-run same-build) | A band lifted bodily above the floor passes: 1b catches a lift |
| 1b | The band's level | Edge box median green, over plane 93 alone registered per box (`level17.py`) | 0.90 to 1.10 | today 0.84 (0.0445 / 0.0529) | 1.01 | A smooth band at the right level passes: 1a and 1c |
| 1c | No speckle anywhere else | `wfspeckle.py map`, any colour, per 64 px tile against today, whole frame | no tile up by 40 px or more | 40 planted points in one tile: +40 (the fusion review's control) | to run | Real glitter brightened reads as speckle (read by eye) |
| 2 | The fused stripe's own level, and every fused glint | Components of today's luma over 2, whole frame: peak arm / today, integrated arm / today over the component (`pl.py peaks`) | peak p50 0.98 to 1.02, p5 at least 0.93; integrated p95 at most 1.25 | today x 0.9 over luma 2: p50 0.900 | ladder p50 1.012, p5 0.951, integrated p95 1.157 (pass); dragonfly 1.012, 0.946, **1.376 (fail)** | A hue change at equal luma passes: lines 3 and 5 |
| 3a | The pink patch | Magenta px (the lane's rule) within 20 px of (4849, 4809) (`lines.py`) | at most 20 | `Lwin2` 53; the review's `Lw5` 110 | 53 (fail) | An orange shift counts as magenta under this rule: 3b is strict |
| 3b | No magenta elsewhere | Strict magenta (largest channel over 1, R and B over 1.25 G), whole frame; new = not within 2 px of today's; 8-connected components (`pl.py classes-strict`) | at most 3 components of 4 px or more, none over 16 px, per capture | `Lw5` many (largest 32) | ladder 11 (largest 12), **dragonfly 27 (largest 87)** (fail) | Magenta that moves by over 2 px counts as new (look at it) |
| 4 | The dragonfly's cluster | `scatter.py`: block (5776, 2752); box (5712, 2688, 128 x 128) maximum; whole-frame scan | block at most 0.50 and still scored (48 lit px); box at most 0.79; no block over 1.26 (today's p99.9); blocks over 0.9 not more than today's 10 | today 1.529; planted cluster (`scatter.py control`) high | block 0.629 (fail), box 0.768, scan max 1.103, 9 over 0.9 | A two-hue cluster on one hue line scores low; a glint dimmed under white is not scored |
| 5 | Colour at saturated glints (the blue rims) | Deep-blue class: within 8 px of a glint (largest channel over 1), B over 4 x max(R, G) and over 0.05; new as in 3b (`pl.py classes`) | at most 3 components of 4 px or more, none over 16 px, per capture | planted rims at three glints per strip in four: 16 components, largest 244 | **dragonfly 129 components (largest 181)** (fail); ladder 3 (largest 7); weevil 0 | Blue already present nearby is not counted; a shifted rim counts |
| 6 | Thin structures across a depth step | `audit.py` detail: textured 64 px tiles, band-pass rms arm / today, bands 0.7-1.4 and 1.4-2.8 px; plus the vein tile (7872, 1152) and filament tile (6784, 1664) | no tile under 0.85 in either band; at most 0.5 % of textured tiles under 0.92; the two named tiles at least 0.95 in band 2 | today blurred 0.7 px: 452 of 454 tiles under 0.85 | dragonfly 15 tiles under 0.85 (fail), ladder 9 (fail), weevil 0 | Added noise or false sparkle raises the rms: line 11 |
| 7 | Mid tones; how much of the picture moves | HDR export at the published recipe and speed against today's export: share of px moved by 4 codes or more; among today's mid tones (largest channel code 64 to 400) the mean signed change; 256 px tiles whose mid-tone mean moves by over 4 codes (`pl.py expdiff`) | at most 5 % moved; mean signed change within +-1.0 code; at most 10 tiles over +-4, each read against the in-focus witness | identity 0.0 (control); | **dragonfly 25.1 %, +8.72 codes, 301 tiles**; ladder 8.4 %, +1.66, 33; weevil 5.1 %, +0.78, 12 (all fail) | A move towards the truth fails too: the root may accept tiles where the in-focus witness agrees with the arm |
| 8 | Ground pure black | Keyed exports' four 256 px corners; master tiles with today's p99.9 luma under 0.002 | corners code 0; mean change under 1e-5; largest tile-mean change under 1e-4 | +0.001 planted on a ground tile (the fusion review's control, read 1.4e-4) | corners 0, mean 1.074e-3 both (pass) | A ground lifted under 1e-4 per tile but visible after the tone curve: the export corners |
| 9 | Off byte-identical | Master SHA-256, switch unset, against the base build | equal on the ladder, dragonfly, weevil (pinned) and the green scarab | (a switch that leaks reads unequal) | equal on three (the author's; mine to come) | A path that runs only with highlight frames or on the CPU fold: the CPU fold is owed (the root) |
| 10 | The gain itself: the defocused glare | Mean luma over the glare set (the 15 void components of 1 000 px or more of today against the prototype, 33 287 px, fixed now: `tables/glare-set-dfly.npz`) over today's | at most 0.60 | today (`Doff3`) 1.000 | 0.283 | A general darkening passes: line 7 and the witness (below) |
| 11 | Noise in smooth areas | `audit.py`: smoothest lit tenth of tiles, finest band arm / today | median at most 1.10; p90 at most 1.5; every smooth tile over 2 shown to be texture by the in-focus witness | white noise 0.008 planted: median 1.325, p90 1.96 | median 1.013 / 0.999 (pass); **p90 2.35 dragonfly, 2.61 ladder** (fail as written) | Real texture that today veiled or held at the floor reads as noise: the witness decides |
| 12 | The veil (report) | `veil_profile.py`, close-up rows 4100 to 4250, on today's edges | no worse than today by 0.05 at 16, 24, 32, 48 px | (stage one does not claim the veil) | not rendered by the author | Its edge placement (the veil review) |

Why these numbers:

- 1a: the fusion review measured the speckle as the clamp half engaged (held share 0.71 in its dumps); the flats show
  the clamp's ordinary share on this surface (about a third), so the line is "no more than ordinary surface". 1b: the
  band's in-focus spread of about 5 planes moves its level by a few per cent; today's -16 % is the visible darkening.
- 2: the fusion knee was refused at a median of 0.936 over 16 x white; 0.98 to 1.02 is about render-to-render noise
  on these medians; a glint holding a quarter more light shows as bloom.
- 3a: today 9; the review's patch at 39 was visible in its crops. 3b and 5: one or two isolated specks under 16 px
  are below notice at native scale (ARGUED); the author's own two visible rims are 26 and 46 px.
- 4: today's whole-frame median block reads 0.19 and p99 0.89; 0.5 puts the cluster among ordinary glints (the
  review's global window read 0.28).
- 6: the author's line, plus a softer one, because a vein that loses 10 % of its fine contrast is visible at native
  scale on the dragonfly (pair 09).
- 7: the refused fusion knee moved 3.6 % and 8.1 % of these exports; the gains this idea targets (band, cluster,
  glare) cover well under 1 % of the frame, so a quarter of the picture moving is not their side effect.
- 10: keeps over half of the prototype's removal; a stage that drops the harms by reopening the window reads near 1.
- 11: the planted-noise control reads p90 1.96; the median alone missed the prototype's tail.

Corrections to the author's lines carried in: line 2's medians were the dim surround (replaced by fused-glint peaks and
integrals); the void count could not tell a hole from glare removed (replaced by line 10 for the gain and lines 3b and
5 for the harms, which need no reference); the author's blue-rim judgement rested on two places, while the class
count finds 129 on the dragonfly.

### Line 7 restated (the root's question, 21:30)

The author held that the share of export pixels moved measures the area the idea touches, not a defect, because a
different frame set gives a different texture pixel by pixel. Refuted (MEASURED, `scripts/share.py decompose`,
[tables/share-null.txt](qf-depthwin/tables/share-null.txt)): the real HDR exports' difference, split into a
low-pass part (sigma 8 px) and the rest. On the dragonfly, texture-only moves (high-pass of 4 codes or more where the
low-pass stays under 2) are 0.84 % of the frame; level moves (low-pass of 4 codes or more) cover 21.5 % and hold 72 %
of the moved pixels. On the ladder: 1.03 % and 5.9 %. Every moved dragonfly pixel lies in a windowed cell. So the 25 %
is a change of level over large areas, not reshuffled texture. A null from master values (a fitted lookup to export
codes) did not reproduce the real export (its fit error was 228 codes), so it is not used. Line 7 now reads:

- 7a texture-only share at most 2 % (the prototype passes: 0.84 %, 1.03 %);
- 7b mid-tone mean signed change within +-1.0 code (prototype: +8.72, +1.66, +0.78);
- 7c level-moved area (low-pass of 4 codes or more) at most 5 % of the frame, not counting 256 px tiles whose mean
  lies nearer the registered in-focus single plane than today's does (prototype: 21.5 %, 5.9 %; the witness reading
  is section 4).

How 7c can be fooled: objects smaller than the low-pass (rims, specks) hide in it (lines 3b and 5 hold them); a
witness plane that is misregistered or from the wrong depth makes a wrong move look right (registration peaks are
recorded beside every witness reading, and a tile whose peak is under 0.05 does not count as agreement).

## 2. Build and identity

- Build `r1` at `ca960d31d` in this worktree (`scripts/build.sh`: `cargo build --locked --release -p strehl-cli
  --bin strehl -p strehl-ui --bin strehl-ui`, lean environment, NASM on `PATH`): exit 0, a full build (11 min 55 s
  of cargo's own report), "Compiling strehl-gpu" and "Compiling strehl-cli" in the log, no warning; `strehl.exe`
  SHA-256 `12c62add90f6a5eb...` (it differs from the author's `w3`, `e675a14c...`, as builds in different folders
  do; identity is shown on the masters).
- **Switch off equals the base build** (VERIFIED): `Roff`, the ladder pinned to `ladder-s4`, master
  `6816d8d2b1a51015...`, equal to the author's `Loff` and candidate 20's.

## 3. The author's six lines, re-measured

From the author's kept masters with the author's scripts unchanged (paths only), MEASURED, `tables/`:

| Line | Author | Mine | Verdict |
| --- | --- | --- | --- |
| 1 band edge / flat 1, unclamped (`Lwinu`) | 0.910 | 0.910; clamped `Lwin2` 0.907 | **confirmed**, with a note: `Lwinu` is build `w1` (preview pass windowed) and `Lwin2` build `w2`, so the "clamped and unclamped read the same" pair crosses builds |
| 2 stripe median / p99 | 1.100 / 1.020 body, 0.939 / 1.020 beside | the same | **confirmed** as failing by its statistic; my fused-glint line passes the ladder (peak p50 1.012) but **fails the dragonfly** (integrated p95 1.376: glints swell) |
| 3 pink patch | 53 | 53; unclamped `Lwinu` 93 | **confirmed**; the clamp already hides half of the magenta: the windowed reconstruction leaves the frames' range at the patch |
| 4 cluster | 0.629 | 0.629; `Dwin3u` 0.633; `Dglob3` 0.864 | **confirmed** |
| 5 audit | 15 / 9 / 0 tiles under 0.85; voids 1 405; holes 101; ground 1.0e-4 | the same to the digit (`audit-Dwin3-summary.txt`) | **confirmed as measured; lowered as judged**: the author's blue rims are 129 components, not two (`pl.py classes`); the noise median hides a p90 of 2.35 / 2.61; the "softer vein" tile (pair 09) loses bright cyan specks and gains fine texture (seen), so which is the harm is not settled by the tile ratio |
| 6 off identity | equal on three | `Roff` equal (`6816d8d2...`) | **confirmed** on the ladder with my build |

## 4. The gain: is the removed glare false light?

**Witness:** plane 55 of the dragonfly rendered alone (build `rv2`, the fusion review's plane window, own alignment,
master `d0701a38...`), registered per region by phase correlation of log green over 512 px. Plane 55 is the
depth-map focus of the two largest glare components (medians 55.5 and 55.6).

| Glare set (15 components, 33 287 px) | today | window | plane 55 alone |
| --- | --- | --- | --- |
| largest component, 10 221 px at (5311, 1564) | 0.0490 | 0.0107 (0.22) | 0.0121 (0.25) |
| the five components with a registration peak of 0.11 or more | 1.00 | 0.26 to 0.34 | 0.27 to 0.41 |
| union, all 15 (several are far from plane 55's depth) | 0.0505 | 0.283 | 0.419 |

Seen at native scale ([crops/01-glare-witness-*](qf-depthwin/crops/)): today draws a white, green and purple blob
across a vein into the next cell; the window and plane 55 alone both show the two cells clean, the glint confined to
its own cell, and the same fine membrane texture. **The glare is false light** (MEASURED at the components whose
registration holds; seen): light the fold takes from frames far from the cells' focus, absent from the frame in which
the cells are sharp. The window's level there is the in-focus frame's level within about 15 %.

## 5. The named causes, separated (after the restart, 22:21 onwards)

**Identity, window on** (VERIFIED, 22:30): my build `r1` with the author's ladder window gives `01ef5325...`, the
author's `Lwin2` bit for bit. With section 2's off identity, my arms compare with the author's kept masters.

### 5.1 The cluster: the ensemble blend toward the plain mean does not carry it

Arms on the dragonfly, pinned map `dfly-s4`: `Dens` (the author's window, `STREHL_PYRAMID_ENSEMBLE=off`; the run log
reads "ensemble gate : off") and `Doffens` (the switch alone). Table `tables/cause1-ensemble.txt`; difference
`scripts/mdiff.py`.

| Arm | cluster block (5776, 2752) | 128 px box max | glare set / today |
| --- | --- | --- | --- |
| `Doff` today | 1.529 | 1.529 | 1.000 |
| `Doffens` ensemble off | 1.530 | 1.530 | 1.000 |
| `Dwin3` window | 0.629 | 0.768 | 0.283 |
| `Dens` window, ensemble off | 0.629 | 0.768 | 0.283 |
| `Dglob3` selection-only global window | 0.864 | 1.072 | |

The switch acted (MEASURED: it moves 29 % of the frame's pixels by over 1 % against `Dwin3`, 4 % by over 5 %), but
inside the 128 px box no pixel moves by 0.1 % (largest 0.0018 absolute), with or without the window. At a glint
the gate already selects; the blend is 1 there. **The author's ARGUED cause (the blend toward the plain mean of
every frame) is refuted for the cluster**, and so stage one's windowed ensemble mean cannot be its cure. The hull
was already ruled out (0.633 unclamped). Still open: the mean fallback where every admitted weight is zero, the
glint layer, and the restoration (whose plan the fusion review's plane window also changed). Arms queued in
`scripts/r3.txt`.

### 5.2 Noise cause (b): the ensemble gate is inert on the dragonfly's subject today

The audit (`scripts/audit.py`, against `Doff`; `tables/audit-Dens-summary.txt`, `tables/audit-Doffens-summary.txt`):
`Doffens` changes a share of 0.0000 of the frame (by 3 % and 0.002), every detail and noise ratio 1.000; its most
changed tiles are ground (mean 0.0008). `Dens` equals `Dwin3` on every line: noise p90 2.349, 15 detail tiles,
1 405 voids, 101 holes, the same twenty most changed tiles. MEASURED: today the gate selects over the whole
subject; the window's noise excess arises under selection, with or without the gate. The author's cause (b)
(the gate reads far frames' signal, then trusts a selection over the admitted frames' noise) is consistent with
this but not shown by it. Its cure (a windowed decision, which would average the admitted frames where it then
reads noise) would average where today nothing on the subject is averaged: new behaviour with a detail risk, not
a return to today's. It is stage one's largest part (host blend in `strehl-core`) and stays UNVERIFIED.

### 5.3 An upper bound for a spatially targeted window (the root's question, 22:50; no render)

**A bound, not a product.** `scripts/composite.py` copies today's master (`Doff`, all its tags, today's
DisplayBaseline white included) and overwrites its pixels: the window's (`Dwin3`) inside a mask, feathered by a
Gaussian of 8 px, today's outside. Control `CN` (empty mask): master equal to `Doff` bit for bit, and its export
(c20, the author's copy of the recipe, speed 0) equal to the restack's published-recipe export bit for bit
(VERIFIED). Masks:

- `CG`: the glare set (line 10's 15 void components, **made from the answer**) grown by 32 px; 0.33 % of the frame.
- `CGF`: `CG` less today's fused cells (any channel over 1 in a 16 px cell, grown one cell).
- `CH`: **from today only**: within 128 px of today's glints (luma over 2), components of 1 000 px or more; 9.7 %
  of the frame. It holds 78 % of the glare set (`tables/composite-cover.txt`: within 64 px 45 %, 96 px 75 %; four
  components lie 335 to 935 px from any glint and no glint mask reaches them).
- `CHF`: `CH` less today's fused cells; 7.5 % of the frame.

Dragonfly only (`tables/comp-lines-G.txt`, `comp-lines-H.txt`); lines as in section 1:

| Line | `Dwin3` | `CG` | `CGF` | `CH` | `CHF` |
| --- | --- | --- | --- | --- | --- |
| 10 glare / today (at most 0.60) | 0.283 | 0.283 (by construction) | 0.478 | 0.399 | 0.561 |
| 4 cluster block (at most 0.50) | 0.629 | 1.529 | 1.529 | 0.629 | 1.529 |
| 5 deep-blue components (at most 3, none over 16 px) | 129 (181) | 4 (30) | 0 | 122 (181) | 3 (13) |
| 3b strict magenta components | 27 (87) | 0 | 0 | 23 (87) | 0 |
| 6 detail tiles under 0.85 | 15 | 0 | 0 | 14 | 0 |
| 11 noise median / p90 (at most 1.10 / 1.5) | 1.013 / 2.349 | 1.000 / 1.000 | 1.000 / 1.000 | 1.000 / 2.139 | 1.000 / 1.755 |
| 2 glints integrated p95 (at most 1.25) | 1.850 | 1.000 | 1.000 | 1.850 | 1.001 |
| holes (4 px or more) | 101 | 5 | 4 | 89 | 13 |
| 7 export | see below | | | | |

MEASURED: the harms (blue rims, magenta, glint swelling, lost detail, most of the noise tail) sit in and around
fused cells: a glint-neighbourhood mask that includes the fused cells (`CH`) carries nearly all of them, the same
mask without fused cells (`CHF`) almost none. The cluster sits in fused cells too, so a mask that keeps the harms
out also keeps the cluster as today's: location does not separate the cluster's cure from the harms. `CHF`, the
mask that needs no knowledge of the arm, keeps 44 % of the glare removal (0.561, inside line 10 by 0.04) and passes
lines 2, 3b, 5 and 6; it fails line 11's p90 (1.755) until the witness reads those tiles.

**The bound's largest flaw, found by the builder (02:40, its arm `Dfull`, not re-run here):** the composite mixes
finished pictures in pixel space, while a fold confines coefficients; a coarse coefficient outside the mask
reaches into it on reconstruction. With the full first pass's intervals inside the preview mask (identical to the
prototype's at every level on the glare cells) the glare reads 0.942 of today's, where `CHF` reads 0.561 and the
full window 0.283; whole cells over 48 px from fused cells keep 0.844 of today's light against 0.282. So `CHF` and
`CAF` are not reachable by a mask confined at every level: they bound a pixel-space blend, not a fold. My section
7 read them too far.

How the bound fools: `CG`/`CGF` are made from the arm's own voids, so line 10 passes by construction and harms
outside the set are excluded by construction; the 8 px feather and the 32 px margin hide the seam a fold would make
at a mask edge (a per-coefficient window has no feather in the picture, only a taper in frame index); today's tags
keep today's tone white (the window's own master has a lower white, 0.6893 against 0.7085: section 5.4); and the
fused-cell rule is read off today's master, which the product could do, but at 16 px cells it is coarser than a
fold's place.

**Line 11 under a mask** (`scripts/inmask.py`, 64 px tiles with at least half their pixels in the hard mask): the
frame-wide p90 dilutes. `CHF` reads median 1.000 and p90 1.755 frame-wide, but inside its mask the 116 smooth tiles
read **median 1.265, p90 2.793, 28 over 2**; outside, 1.000 / 1.000. The noise rise sits near glints, where the
targeted window still acts. Line 11 must be read inside the mask.

**Line 6 and glints** (the builder's finding; `scripts/line6glint.py`, `scripts/peaks2.py`; tables
`line6-glint-*.txt`, `peaks2-*.txt`). With glints masked (any channel over 1 in today or the arm, grown 6 px past
the bands' support), `Dwin3`'s 15 failing tiles fall to 4, the ladder's 9 to 5, `CHF`'s 0 become 1; the 0.7 px
blur still fails 878 of 893 kept tiles (the control holds). Masking also uncovers a loss the unmasked reading hid:
tile (6720, 1216) reads 0.78 / 0.73 masked against 0.89 / 0.83. The dimmed glints are mostly those where today
holds a negative channel (an overshoot no light makes): among glints of peak luma 1 to 2, 14.5 % of the 55 with a
negative channel dim under 0.8 against 1.3 % of the 232 without; over 2, 3.1 % against 1.1 % (control x 0.9: none
under 0.8). Ruling: line 6 is read masked and is not relaxed (`Dwin3` still fails it); a new line 2b carries the
glints it no longer sees: components of 2 px or more with any channel over 1 and no negative channel in today,
peak ratio p5 at least 0.93 and at most 2 % under 0.8; glints with a negative channel in today are reported and
judged against the in-focus witness (`Dwin3`: 1 to 2 x white p5 0.986 and 1.3 % pass; under 1 x white luma with a
channel over 1, p5 0.827 and 2.8 %, fail).

### 5.4 The white point and line 7

The window's master carries a lower display white than today's (DisplayBaseline 0.6893 against 0.7085, -2.7 %): the
tone's white follows the highlights the window removed, and lifts the whole export. Exports (c20, the author's copy
of the published recipe, speed 0; `CN`'s export equals today's bit for bit; tables `line7-*.txt`):

| Export against today | moved 4 codes or more | texture only (7a) | level area (7c) | mid-tone mean (7b) | tiles over +-4 |
| --- | --- | --- | --- | --- | --- |
| `Dwin3` (its own white) | 25.1 % | 0.84 % | 21.5 % | +8.72 | 289 / 12 |
| `C0`: `Dwin3`'s pixels, today's white | 12.2 % | 1.02 % | 11.8 % | +3.91 | 94 / 31 |
| `CHF` | 3.96 % | 0.26 % | 4.39 % | +1.95 | 59 / 11 |
| `CGF` | 0.30 % | 0.01 % | 0.32 % | -0.45 | 0 / 11 |

MEASURED: about half of line 7's moved share is the white point, not the fold (S3 below). The rest is a level
lift over the windowed area: the glare set alone (`CGF`) moves only its own tiles, darker (the gain itself, -50
codes at the largest component); the glint neighbourhood (`CHF`) lifts mid tones by +1.95 codes over the frame,
so 7b fails while 7a and 7c pass. Whether the lift is the in-focus level (the author's argument) is for the
witnesses at 61 and 82.

### 5.5 Lines for a targeted window (the root's request 2)

- **S1 seam** (`scripts/seam.py`): the high-pass (8 px) of arm less today, rms in a 3 px band each side of the
  mask's edge over the rms 8 to 24 px inside, glints excluded, per 256 px tile of edge: p90 at most 1.5, and crops
  of the four worst tiles. Failing input: `Dwin3` through `CHF`'s mask with a hard edge, p90 2.07 (overall 1.12);
  feathered 2 px 1.52, 8 px 1.36 (`tables/seam-CHF.txt`). Fooled: the margin is thin; an edge along a real edge
  the arm moves reads high; a fold has no feather, so the product's own master is read (`master` mode).
- **S2 provenance**: the mask the render writes is byte-identical with the window on and off, and its inputs are
  logged (preview depth, glint layer, fused-cell map). Failing input: `CG`'s mask, made from the arm's voids,
  changes with the arm.
- **S3 white**: the arm's display white within 0.5 % of today's, or a defined white the line names. Failing input:
  `Dwin3`, -2.7 %.
- **Meanings that change under a mask:** 11 is read inside the mask (above); 7 is read inside and outside, and
  outside the mask grown by the coarsest level's reach the export should not move; 10 keeps the fixed glare set
  and reports the mask's coverage of it (a glint-neighbourhood mask reaches 78 % at most); 4 is no longer claimed
  (the cluster stays today's under fused cells as today); 3b and 5 now test the fused-cell rule; 6 is read masked,
  with 2b beside it.

### 5.5b The second bound: the window everywhere, fused cells as today (the root's request, 00:30)

`CAF` (`composite.py make ... all-nofused`, feather 8 px; 97 % of the frame; today's tags and white; export
`XCAF`). Beside `CHF` (tables `comp-lines-CAF.txt`, `line6-glint-CAF.txt`, `peaks2-CAF.txt`, `seam-CAF.txt`,
`line7-XCAF.txt`):

| Line | `CAF` | `CHF` |
| --- | --- | --- |
| 10 glare (at most 0.60) | 0.478 | 0.561 |
| texture: smooth tiles over 2 kept (of the window's 43) | 43 | 35 |
| 2 / 2b glints | 1.000 / pass | 1.000 / pass |
| 3b strict magenta | 0 | 0 |
| 5 deep blue (at most 3, none over 16 px) | **5** (13) | 3 (13) |
| 6 masked (no tile under 0.85) | **1** (6720, 1216) | **1** (the same) |
| 11 inside the mask, median / p90 | 1.011 / 2.196 (38 over 2) | 1.265 / 2.793 (28 over 2) |
| 7a texture-only (at most 2 %) | 1.03 % | 0.26 % |
| 7c level area (at most 5 %) | **10.2 %** | 4.39 % |
| 7b mid-tone mean (+-1 code) | **+3.54** | **+1.95** |
| S1 seam p90 (feather 8; at most 1.5) | **1.85** | 1.36 |
| holes | 15 | 13 |

`CAF` buys 8 more witnessed-texture tiles and 0.08 more glare removal; it costs a seam around every fused cell, twice
the level-moved area, and two more blue components. Both fail 7b; the lift is witnessed true on six wing tiles
(below), not frame-wide. Both carry the same five undetermined smooth tiles.

### 5.6 The noise witness at two depths, and the vein

Plane 61 rendered alone (build `rv2`, master `f8be0d71...`) beside plane 55. `scripts/noisecorr.py`: the plane
registered to the arm (phase correlation over 512 px, refined by the band-pass correlation over 384 px, +-1 px
slack), then the normalised correlation of the finest band (sigma 0.7 to 1.4) over the 64 px tile: arm against
plane, today against plane, and a null (the plane displaced 9 px, the same slack). Tables `noisecorr-P55.txt`,
`noisecorr-P61.txt`.

- Control, the textured vein tile (7872, 1152): arm-plane 0.63, today-plane 0.66, null 0.04: the method sees
  shared texture when the registration holds.
- Smooth tiles whose finest band the window raises over 2 (line 11's tail), at their depth: three of eight
  readings share the plane's pattern (arm-plane 0.70, 0.69, 0.58; today-plane 0.44, 0.47, 0.27; null at most
  0.10): **texture present in focus that today flattens** (MEASURED at those three). Five read near 0 where the
  registration is not confirmed (one shift is plainly wrong, -95, -29): undetermined, not shown to be noise.
- The vein tile's fine energy: today 0.0133, arm 0.0084, plane 0.0077 (registration peak 0.11). The arm is nearer
  the in-focus plane; today's excess is the glint overshoot the builder found. Line 6's failure there was today's,
  not a loss.
- Glint peaks cannot be witnessed this way: the single-plane render clips near 1 (a 20.7 x white glint reads 1.02),
  so `scripts/glintwit.py` is inconclusive for line 2b's negative-channel class (70 of 98 components also failed
  registration).

- Plane 82 (master `b0766bdf...`, `noisecorr-P82.txt`): the three smooth wing tiles over 2 at that depth register
  well (band-pass correlation 0.79 to 0.82) and all three share the plane's pattern: arm-plane 0.54, 0.76, 0.66;
  today-plane 0.29, 0.23, 0.41; null at most 0.06. They include line 11's worst dragonfly tile (8384, 1664, ratio
  5.94). Wrong-depth control: the vein tile against plane 82 reads 0.04 (plane fine energy 0.0005): the test does
  not find texture where the plane is out of focus.
- Over the three planes: 6 of 11 readings are texture, none is shown to be noise, and the 5 undetermined are all
  at weak registration; where the registration is confirmed, every reading is texture.

**The level lift (line 7b) against the witness** (`witness.py tiles`, `tables/level-witness-P61.txt`,
`level-witness-P82.txt`): on six smooth wing tiles at their own depth the single in-focus plane is as light as the
window or lighter, and today is 15 to 30 % darker: at plane 82, (8320, 1664) 128 px today 0.0125, window 0.0163,
plane 0.0170; (8384, 1664) 0.0135 / 0.0164 / 0.0187; (8256, 1600) 256 px 0.0134 / 0.0168 / 0.0183; at plane 61,
(7232, 1152) 0.0103 / 0.0105 / 0.0126; (8000, 1152) 0.0123 / 0.0139 / 0.0171; (6400, 1344) 0.0269 / 0.0293 /
0.0355 (MEASURED; registration peaks 0.05 to 0.09, tolerable for 64 to 256 px means on smooth tiles). The lift is
towards the in-focus level there; 7b's tiles should be read against this witness, as section 1 allowed.

For line 11: the tail is largely real texture, so the line stands as written (p90 at most 1.5) with the pattern test
as its witness; tiles that correlate with the in-focus plane above the null by 0.3 or more are struck from the
count, the rest count.

### 5.7 Which levels carry the gain and which the harms (batch r5, 04:05 to 04:15 on 12-20)

Two arms on the dragonfly with the prototype's intervals (build `r1`, map `dfly-s4`, the restack's switches), the
window confined by level: `Dcoarse` windows levels 2 to 6 and leaves levels 0 and 1 open (master `9c667142...`);
`Dfine` windows levels 0 and 1 and leaves 2 to 6 open (master `7022636e...`). Lines against today's `Doff`, the
same scripts as section 5.3 (tables `cause-coarse.txt`, `cause-fine.txt`, `line6-glint-D*.txt`, `peaks2-D*.txt`,
`inmask-D*-CHF.txt`). MEASURED.

| Line | full window (`Dwin3`) | `Dcoarse` (2 to 6) | `Dfine` (0, 1) |
| --- | --- | --- | --- |
| glare, of today's light | 0.283 | 0.315 | 0.987 |
| cluster block / 128 px box | 0.629 / 0.768 | 0.658 / 0.763 | 1.368 / 1.368 |
| new magenta, lane mask (largest) | | 87 (299) | 53 (63) |
| new magenta, strict mask (largest) | | 12 (23) | 14 (50) |
| new deep blue (largest) | | 96 (183) | 55 (36) |
| detail tiles under 0.85, unmasked / glints masked | 15 / 4 | 14 / 2 | 8 / 7 |
| noise p90, frame / inside `CHF`'s mask (tiles over 2) | 2.349 / | 2.174 / 2.849 (30) | 1.076 / 1.151 (0) |
| holes (largest) | 101 | 59 (45) | 112 (23) |
| fused glints, integrated p95 / area p95 | | 1.570 / 1.848 | 1.475 / 1.772 |
| small glints with a negative channel dimmed under 0.8 | 14.5 % | 10.9 % | 7.3 % |
| small glints without one dimmed under 0.8 | 1.3 % | 2.2 % | 0 % |

What it separates: nearly all the glare removal (0.315 against 0.283) and all the smooth-tile texture lift (inside
p90 2.849) live in levels 2 to 6. Levels 0 and 1 windowed alone remove no glare and lift no texture, yet still make
55 blue and 14 strict magenta components, 7 masked detail tiles and twice the holes. Both arms harm fused glints:
the window at fused cells is harmful at every level, and fine levels add harm without gain. The seam line does not
apply (no mask).

Line 7 at today's white (composites `Dc0`, `Df0` of the whole master at margin 0; exports `XDc0` `0b61383e...`,
`XDf0` `66062a19...`, the published recipe, build `c20`; tables `line7-XD*.txt`), the full window's `XC0` in
brackets: moved 10.4 % / 4.3 % (12.2 %); 7a texture only 0.62 % / 1.09 % (1.02 %); 7c level 10.1 % / 2.9 %
(11.8 %); 7b mid-tone change +3.24 / +0.61 codes (+3.91), tiles over +4 and under -4 87 and 27 / 7 and 2 (94 and
31). Every moved pixel lies inside some window. MEASURED: the level move goes with the coarse levels' gain; the fine
levels' window changes the most texture and buys no glare.

## 6. The veil (close-up, night 11 `product`)

`Coff` (my build, own solve, master `cc01f466...`) and its warp map pinned (`maps/close-coff.warpmap.txt`, the two
maps the render wrote are equal in every placement); window `win/C-q` made from `Coff`'s depth map with the author's
parameters (known cells 9.8 %; at the veil's rows the eye side holds depth 47 and level 0 admits 41..52; across the
step the depth falls to 10 within 6 cells, and level 6 admits 8..54 there); `Cwin` (master `a2f42d4c...`);
`Cown0` (every level takes level 0's interval, `d311d1f8...`); plane 47 alone (`rv2`, `d4e5c488...`, registered
by (+25, -6) px, its edge searched at columns 725..785). `veil_profile.py`, rows 4100..4250, the excess over the
eye's own level 100 to 150 px into it (tables `veil-*.json`):

| Excess at d px from the edge | -48 | -32 | -24 | -16 | -8 |
| --- | --- | --- | --- | --- | --- |
| today `Coff` | 0.394 | 0.389 | 0.792 | 1.076 | 2.200 |
| window `Cwin` | 0.326 | 0.349 | 0.683 | 1.003 | 2.031 |
| window, no footprint `Cown0` | 0.310 | 0.349 | 0.678 | 0.994 | 1.985 |
| plane 47 alone | 0.145 | -0.008 | 0.176 | 0.218 | 0.880 |

MEASURED: the veil is false light (the eye's in-focus frame carries about a fifth of it at 16 to 32 px), and the
window removes about a seventh of it. Line 12 passes (no worse than today). The coarse levels' footprint across
the step is not the reason: taking level 0's interval at every level changes nothing (0.678 against 0.683). The
remainder therefore comes through what the window does not touch (the fold's all-frame mean and fallback, the
hull, the restoration, the glint layer) or from frames inside 41..52 other than 47.

Separation (all pinned to `Coff`'s map; absolute excess by `scripts/veilabs.py`, eye level 100 to 150 px in,
veil band 16 to 32 px from the edge, linear luma):

| Arm | what it changes | excess at -24 (ratio) | absolute excess | bright side |
| --- | --- | --- | --- | --- |
| `Coff` today | | 0.792 | 0.0177 | 0.144 |
| `Cwin` window | | 0.683 | 0.0160 | 0.145 |
| `Cens` window, ensemble off | blend and sums (builder's items 1, 2) | 0.683 | | |
| `Chu` window, hull unclamped | item 5 | 0.678 | | |
| `Crw` window, restoration off | item 7 | 0.691 | 0.0161 | 0.141 |
| `Crof` today, restoration off (master `2aaf8af6...`) | the control for item 7 | 0.843 (`veilabs`; `Coff` 0.824 there) | 0.0178 | 0.141 |
| `P41to52` plane window 41..52 (every mechanism) | the frame set | 0.213 | 0.0058 | 0.102 |
| plane 47 alone | | 0.176 | 0.0059 | 0.098 |

The builder's item 3 does not apply to this base (`DEFAULT_MEAN_COARSE` is 0, no level is averaged), item 4 is
wrong for it (the base band is weighted from the coarsest level's weight, which the window has already scaled;
`Cown0` narrowed it with no effect), and the den = 0 fallback of item 1 is 0 % from level 3 on this capture (the
run log's "averaged" line: 80.5 / 41.1 / 4.2 / 0 % at levels 0 to 3), so it cannot carry a 16 to 48 px veil
(DERIVED). MEASURED: no listed path carries the veil's remainder. The eye levels agree (0.019 to 0.022), so the
plane renders' smaller excess is not a black-level effect.

What remains (ARGUED, with a model): the Laplacian collapse across a depth step. The window gives the eye side its
own frames and the bright side the sharp pronotum's frames (bright side 0.145 against 0.10 in the defocused
frames); the bright side's coarse coefficients are large and their expansion kernels reach tens of pixels into the
eye. `scripts/veilblend.py` blends two truths per coefficient by side in a Python pyramid (sigma-1 Gaussian, factor
2), the eye from `P41to52` and the bright side from today, registered so that their edges coincide (+10, -4):
the hard composite reads an excess of 0.0037; the pyramid blend 0.0036 at 3 levels, 0.0078 at 5, 0.0109 at 7 (the
engine's 7 levels). So in the model the blend across the step alone triples the eye truth's veil and accounts for
about 60 % of the rise from the eye truth (0.0037) to the window (0.0160). It is a model with its own filters,
not the engine's, so the number is a direction, not a measure. Rerun with a truer bright side (04:30 on 12-20):
`P10to20`, the pronotum's own frames (build `rv2`, master `d10fea2c...`), registered on the pronotum alone at
(+54, -13) by `scripts/regveil.py` (four regions agree within 1 px; peaks 0.09 to 0.13): blend 0.0035 / 0.0079 /
0.0118 at 3 / 5 / 7 levels, the hard composite 0.0037 (tables `veilblend-P10to20-n*.txt`). About 66 % of the rise
from the eye truth to the window (DERIVED). For stage one: a depth window cannot remove this; a rule at depth
steps would have to govern how the coarse levels join the two sides (a seam rule), which is a different mechanism
from the window. The composite bounds say nothing about it: no glint reaches this edge, and the dragonfly's veil
was not measured.

## 7. Verdict

**Revised at 04:30 on 12-20, after the builder's `Dfull` and section 5.7.** The earlier reading, "sound
in the confined form", rested on `CHF`; `CHF` is a pixel-space blend, and a mask confined in the fold at every level
does not reach it (section 5.3's flaw paragraph). Section 5.7 says why: the gain is the coarse levels' coefficients,
and the glare far from a glint is the coarse spread of that glint's far-frame light, so the coefficients that carry
the gain are the coefficients at and around the fused cells, the same ones that carry the colour harms.

- **Not sound as a per-coefficient fold window in any form measured here.** Confined at every level it gains almost
  nothing (`Dfull` 0.942, round 2 0.885); at levels 2 to 6 everywhere it gains everything and keeps the glint harms
  (`Dcoarse`); at levels 0 and 1 it gains nothing and still harms (`Dfine`).
- **One form is sound in principle (ARGUED from measured bounds, not built):** two folds, today's and the window's
  at levels 2 to 6, blended in pixel space with a mask that excludes fused glints, as `CHF` (glare 0.561, 3 blue and
  0 magenta components, line 6 passes masked, S1 p90 1.52 with a 2 px feather). Its costs: a second GPU fold (rule
  51: the owner must accept the overhead; not timed here), a pixel seam that needs line S1, and a mask whose depth
  source must be checked against witness planes, not against the first-pass map.
- The 10 to 13 day product build should not start on the per-coefficient design. A two to three day gate first: the
  two-fold blend on the dragonfly and the held-out green scarab, all lines, with `Dcoarse` as the inner master.

**The earlier verdict (02:10), kept for the record:** sound enough to continue in the root's reshaped form, not as
the prototype. The window confined to where far frames carry false light, fused cells as today, today's white
point, the windowed mean and windowed decision removed.

- **The gain is real and larger than glare.** The removed glare is false light (plane 55, section 4). On smooth
  wing tiles the window's added fine structure is the in-focus frame's own texture (planes 55, 61, 82: six readings
  texture, none noise, five undetermined at weak registration; crop 03), and its level lift is towards the in-focus
  level (six tiles). Today flattens and darkens those places.
- **The harms are located.** False colour at saturated glints (blue rims, magenta), glint swelling and most of
  line 6's tile failures sit at or in fused cells (bounds `CHF`, `CAF`; line 6 with glints masked); about half of
  line 7 was the display white point, not the fold.
- **Refuted or not needed:** the ensemble blend as the cluster's cause and the windowed ensemble mean as its cure;
  the windowed decision for noise (the gate is inert on the subject, and the tail is mostly texture); the window as
  a cure for the veil (the remainder is not in any windowed path; ARGUED to be the pyramid's join across the depth
  step, a seam problem).
- **Not claimed any more:** the dragonfly's cluster stays today's under any shape that keeps fused cells as today.

**What would make me stop it:**

1. If the product's mask, made from pre-fold data, cannot reach the bound's glare removal (round 2 reads 0.885
   against `CHF`'s 0.561) without a depth that is itself inferred at the smooth glare cells: a depth inferred
   there and checked against a first-pass map that is wrong there proves nothing; check it against the witness
   planes (section 4's components) instead.
2. If the five undetermined smooth tiles, re-registered on textured neighbours, read as noise (arm-plane
   correlation at the null) and the inside-mask noise p90 stays over 1.5 after striking witnessed texture.
3. If the product's own master fails S1 around fused cells (the `CAF` bound already reads 1.85 with a feather the
   fold does not have).
4. If the held-out green scarab or the close-up fail lines 3b or 5 under the fused-cell rule.
5. If a mechanism is reintroduced for the veil or the cluster without an arm that shows it moves them: on the
   evidence here neither moves with the window.

## 8. On the author's design note (`qf-depthwin2.md` section 2)

- Line 2's statistic: agreed; the peaks and integrals replaced the box medians, and line 2b now carries the small
  glints line 6 no longer sees.
- Line 3 and the fused rule: the bounds support "fused cells as today" (`CHF`, `CAF` remove every magenta and all
  but three to five blue components). Candidate 21's pinned-hue lift was not tested here.
- Line 4, a windowed ensemble mean: refuted as the cluster's cure (section 5.1).
- Line 5, two depths per place: not needed for the vein tile; its window already admits the vein's depth, and
  the tile's failure was today's glint overshoot (today's fine energy 0.0133, the in-focus plane 0.0077, the arm
  0.0084).
- Line 5, mid tones as the in-focus level: witnessed true at six tiles (MEASURED); but half of the move was the
  white point, which the note does not mention.
- Line 11, causes (a) and (b): (a) is supported (texture today flattens); (b)'s cure is unneeded on this capture
  (the gate averages nothing on the subject).
- Line 7 mis-set: half right. The share did measure the area the idea touches, and the restated line (7a, 7b, 7c)
  keeps the defect measures; but half of the share was a real side effect (the white point) that the note's
  argument would have hidden.

## 8b. On the builder's round 2 (head `e076b0660`, code `141958545`; read from the root's summary, not re-run)

Round 2 passes S2, S1 (p90 1.29), the white point, lines 2, 2b, 3b, 5 and 6, and line 7 (3.0 %, +0.48 codes), with
noise p90 1.12 frame-wide and 1.40 inside its mask; its glare reads 0.885 against `CHF`'s 0.561. ARGUED: it passes
the harm lines largely because it does little, which is what section 5.7 predicts for a fold mask confined around
fused cells. Its preview-dump mask carries the root's warning: a depth inferred at smooth glare cells, checked
against a first-pass map that is itself wrong there (the far frames' glare is what made that map), can agree with
the map and both be wrong. The check that cannot be fooled this way is the witness planes: at section 4's glare
components the mask's depth must name a plane whose single-plane render (as `P55`) is dark there. Not run on round 2
(UNVERIFIED).

## 9. Check of lane qf-veilseam (the root's bounded request, 05:00 to 05:45 on 12-20)

The lane's head is `e280201af` (record `qf-veilseam.md`, read only). It builds on my veil model (section 6). Its
reproduction of my numbers matches mine; I judge here only what is new: the post-fold form and its depth.

Three new renders: plane windows 41..46 (`9e55ae8e...`), 47..52 (`251c7547...`) and 30..40 (`aadf435e...`), build
`rv2`, the close-up. Each is registered to today on the eye by `scripts/regveil.py`: (+27, -8), (+18, -6) and
(+32, -7), with regions agreeing within 2 px. `scripts/vs/vsbins.py` applies the lane's form (its operators
copied from `seam_lib.py`; plane level 2; the near side to 256 px with a ramp to 384 px). The label comes from
the **judge's** edges, and today's master is the input. Tables are `vs-*.txt`. With P41to52 as both stand-in and
judge, it reproduces the lane's reading exactly: +0.023 / +0.104 at 16 / 8 px.

1. **Circularity: the result is more than the truth pasted in (MEASURED).** Lift as a share of the judge's level,
   at 48 / 32 / 24 / 16 px:

   | Stand-in | Judge | Today | Post form | The two renders' own disagreement |
   | --- | --- | --- | --- | --- |
   | 41..46 | 47..52 | +0.25 / 0.33 / 0.49 / 0.53 | -0.04 / -0.06 / -0.01 / -0.03 | -0.03 / -0.08 / -0.05 / -0.07 |
   | 47..52 | 41..46 | +0.29 / 0.40 / 0.48 / 0.63 | -0.00 / +0.03 / +0.03 / +0.08 | +0.01 / +0.05 / +0.05 / +0.08 |
   | plane 47 | 41..52 | +0.30 / 0.44 / 0.48 / 0.60 | +0.02 / +0.03 / +0.04 / +0.07 | +0.04 / +0.05 / +0.04 / +0.06 |

   Judged against frames it did not use, the form removes the lift to within the truths' own disagreement. It still
   defines the eye's truth as its own frames. Bins filled as the engine would fill them were not built.
   UNVERIFIED: whether a plain mean of aligned frames' level-2 Gaussians equals the window render's level 2.
2. **The depth where it matters.** The engine's depth map (`result.depth.tif`, a focus-peak index per 16 px cell,
   not the fold's weighted depth the lane proposes) gives:
   - the eye interior (96..512 px in): median 48.2;
   - the band (8..48 px): 38.3, p10 to p90 30.6 to 47.4;
   - the step's midpoint: 16 to 30 px inside the eye.

   The witness (`scripts/vs/vsrim.py`, fine-band rms by distance from the edge) names no in-focus depth in the
   band. At 8 to 48 px every render's fine energy is low. The highest is the pronotum's frames (P10to20 0.0039 /
   0.0022 / 0.0021): the far surface seen through the near edge's blur. The eye frames win from 48 px inwards. So
   the band's 38 is a mixture, not a surface (ARGUED). What the form does with that error: with the 30..40 render
   as the stand-in, the residue against 41..52 is +0.02 / +0.02 / +0.01 / +0.01. On this capture a near depth taken
   at the band's value does not bring the veil back, unlike the lane's plant `/bad` (MEASURED here; the plant's
   larger error, 20 frames or more, was not rendered).
3. **"The missing third is the metric's baseline": half verified.** Today lifts its own 100..150 px baseline by
   0.06 to 0.12 of the eye's level against each eye-frame render (MEASURED), so my excess metric understates
   today's lift as well. The model's larger baseline lift (+0.0064 against +0.0026) comes from the lane's crops,
   which are no longer on disk, and was not reproduced (UNVERIFIED). Read pointwise, the lane's figure of 87 % is
   plausible.
4. **The harms.**
   - Holes (pixels under half of today's, rows 3600..4800): 2 100 to 2 950 with every stand-in, the halves
     included, so they are not only a wrong-depth effect. They are the mechanism of the veil-surface review: fine
     levels laid on a coarse level from other frames. The 5 x 5 median and the floor bring them to 2 to 31 and
     give back +0.02 to +0.15 at 16 px and +0.03 to +0.34 at 8 px (MEASURED).
   - Bright side: 0.997 to 0.999 of today's in every arm (MEASURED).
   - The black ground, a step with no brightness difference, and colour: not checked on real data (UNVERIFIED;
     the lane's plants only).
5. **Verdict.** A default-off CPU prototype is justified, but not a GPU form or any default. Its first lines:
   - with the switch off, the output is identical;
   - the close-up's eye, judged against plane renders of each half of the near frames, has a residue of at most
     0.10 of the eye's level at 16 to 48 px;
   - holes are no more than today's: the void count here, plus the whole-frame audit's holes and line 6 with
     glints masked, on the close-up and the five published pictures;
   - the bright side keeps at least 0.99 of today's, with a minimum of 0.95;
   - each ground tile's mean changes by at most 1e-4;
   - on a real step with no brightness difference, the change stays within noise;
   - the fold's weighted depth reads 48 ± 3 in the eye's dark interior. If it does not, stop: the label and near
     depth have no source.

   Rule 57 on a finished picture, and rule 51, come before any default.

### 9b. Rulings on two of section 9's lines (the root's request, about 09:30 on 12-20)

The arm is the lane's v5: `C:\strehl-scratch\impl\qf-veilseam\work\C5veil`, master `4f385cda...`, on the CPU
fold with today's map, so it sits on today's grid. I started no render. Scripts are `scripts/vs/vsbright.py`,
`vsrows.py` and `vsrule.py`; tables are `vs-bright-1.txt`, `vs-rows-1.txt` and `vs-rule-1.txt`. Crops 04 and 05
use one transform (linear to white 0.12, then sRGB). Crop 04 is 400 x 320 px at native scale; crop 05 is
200 x 100 px at x3, with the named rows ticked in red.

**A, the bright side (MEASURED).**
- On the rows the lane named, the window did not lie on the bright side. On rows 4153 and 4187, the judges'
  largest-rise edge sat on bright eye facets at x 704 and x 712. Those facets show in every render, the eye
  frames included: 0.065..0.093 at x 704..708 on row 4153, and 0.10 at x 716 on row 4187. The window (+4..+40 px)
  therefore lay on the eye's band. v5 changes nothing from x 744 onwards on these rows: its pixels equal today's
  there to 3 decimals.
- So its 0.775 and 0.91 readings are the cure at work in the band, not a loss on the pronotum.
- On the old rule the judges' edge misses the far edge by over 16 px on 12 to 13 rows. Today's own edge misses it
  on 87 rows.
- The line as written is ill-posed; restated (verbatim): **"Bright side: per row 4100..4250, the arm over today
  across [e + 4, e + 40] px. e is the far surface's edge, found on the far side's own plane-window render (P10to20
  here): the first column in 700..840 whose 5 px row mean passes the midpoint between that render's level at
  660..700 and its 60th percentile over 760..860, then a median over 9 rows. The median ratio must be at least
  0.99, with no row under 0.95. Neither the arm nor the eye judges place the edge."**
- With that rule e reads median 738 (p10 731, p90 750). Results as median / minimum / rows under 0.95 / rows
  under 0.99:

  | Input | Median | Minimum | Rows under 0.95 | Rows under 0.99 | Line |
  | --- | --- | --- | --- | --- | --- |
  | v5 | 1.000 | 0.966 | 0 | 33 | passes |
  | v4 | 1.000 | 0.999 | 0 | 0 | passes |
  | failing input: today x 0.93 over the window | 0.930 | | 150 | | fails |
  | failing input: a dark rim, x 0.80 over 8 px | 0.963 | 0.926 | 31 | | fails |
  | each eye judge (pronotum defocused) | 0.77 to 0.80 | | | | fails |

- v5's 33 rows under 0.99 are rows where e falls a few px inside the eye's rim, because the far surface shows
  through the near edge's blur (ARGUED).

**B, the halves (MEASURED).**
- On the same edge, the two judges differ by 0.093 at 16 px and 0.040 at 24 px in either direction.
- A perfect cure equal to one half would read 0.093 against the other at 16 px. The line as written ("0.10 or
  less against each half") leaves it a margin of 0.007, so the line is too tight to rule on.
- Restated (verbatim): **"Halves: at 16, 24, 32 and 48 px inside the same edge e, |arm minus the mean of the two
  half judges (P41to46, P47to52)| over that mean's level at 100..150 px in, median over rows, at most 0.10. Noise
  floor: each half differs from the mean by 0.046 / 0.020 / 0.039 / 0.022 there, so a perfect cure passes with
  0.05 to spare."**
- Readings at 16 / 24 / 32 / 48 px:

  | Input | 16 px | 24 px | 32 px | 48 px | Line |
  | --- | --- | --- | --- | --- | --- |
  | today | 0.534 | 0.465 | 0.320 | 0.251 | fails |
  | half cure (0.5 today + 0.5 the halves' mean) | 0.267 | 0.232 | 0.160 | 0.125 | fails |
  | v4 | 0.240 | 0.147 | 0.051 | 0.014 | fails |
  | **v5** | **+0.038** | **+0.004** | **-0.042** | **-0.031** | **passes** |

- On this edge v5 also passes the old form against each half: +0.078 / +0.034 / -0.005 / -0.013 against P41to46,
  and -0.010 / -0.018 / -0.058 / -0.024 against P47to52.
- The lane's +0.16 at 16 px against P41to46 came from the judge's own edges.
- **UNVERIFIED:** both rules on any capture other than the close-up; P10to20 stands in for the far bin.

## State at the end (04:45 on 12-20)

Every arm the root asked for has run and been measured: `Dcoarse`, `Dfine` and their exports (section 5.7),
`P10to20` and `Crof` (section 6); then the veil-seam check's three renders (section 9, batch `r6`, done 05:35).
No render of mine is queued or running. The section below is the earlier stop's
record, kept as it was.

## State at the stop of 2026-12-19 (22:10, the root's stop for a restart)

**Done and proven.** Section 1 (the pass lines, sent to the root at 21:13; line 7 restated at 21:30, section 1's
"Line 7 restated"); section 2 (my build `r1`, off identity on the ladder); section 3 (the author's six lines
reproduced from the kept masters); section 4 (plane 55 alone shows the removed glare is false light). Also measured,
not yet written up:

- Noise against the witness (`tables/noise-witness-P55.txt`): the five smooth tiles over 2 near depth 55 hold about
  twice today's finest band in plane 55 alone (median plane / today 2.01) and 0.80 of the window's (median plane / arm;
  two of five near 0.4). Reading (ARGUED): today is too smooth there (it flattens real texture), and the window adds
  some fine structure beyond the in-focus frame at a minority of tiles. A single plane is noisier and unrestored, so
  this witness is biased both ways; it does not settle the author's cause (b).
- Whole-frame speckle (line 1c, `tables/pl-speckle-map.txt`): prototype 234 ladder tiles and 587 dragonfly tiles up
  by 40 or more; the top ladder tiles are the band beside the stripe (gain by the fusion review's crops), the top
  dragonfly tiles are the same smooth wing tiles as line 11. Line 1c and line 11 must therefore be read against the
  witness, as line 11 already says; 1c should say so too.
- The window's intervals at the "softer vein" tile (7872..7900, 1152..1180) are 49..67 at level 0 and include the
  vein's own depth (58 to 63): the author's cause (vein in focus outside its cell's window) does not hold there. In
  pair 09 the tile loses bright cyan specks and gains fine texture; which is the harm needs plane 61 (below).
- The cluster (crop `look/cluster-off-win-glob.png`): the window and the selection-only global window both leave
  red and blue blocks and both show a new bluish bokeh ring beside the cluster (5790..5820, 2760..2790).

**Half done.** Renders queued in batch `scripts/r1.txt` (build `r1`): only `Roff` ran. `Rwin` was waiting in the
queue and never started. Batch `scripts/w2.txt` (build `rv2`, witnesses P61, P82, P78, P40) not started; `P61` of
batch `w1` was stopped at its start when the owner returned (`work/P61` holds no master: incomplete, not used).
Window variants for the cause tests are made and kept: `win/D-coarse`, `D-fine`, `D-own0`, `D-fused`, `L-coarse`,
`L-fine`, `L-own0`, `L-fused` (`scripts/winvar.py`).

**Nothing of mine is running**: the supervisor, the batch runner and every waiter were stopped by their task ids; my
queue ticket was removed; I held no lock.

**Next steps, in order** (all from `C:\strehl-scratch\impl\qf-review-depthwin`, quiet flag absent, owner away):

1. `python -I scripts/supervise.py scripts/r1.txt scripts/w2.txt` (it skips jobs the ledger shows done). Check
   `Rwin` equals `01ef5325...` (the author's `Lwin2`); then `python -I scripts/pl.py clamp work/Rwin/master.tiff
   work/Rwinu/master.tiff window` for line 1a on one build.
2. Causes: `scatter.py box 5776 2752 16 16` on `Dens` (ensemble blend off under the window) against `Doffens`
   (ensemble off alone) and `Dwin3`; if `Dens` falls near 0.3 the blend carries the cluster (the author's ARGUED
   cause), if not the windowed mean will not cure it. `Dcoarse` / `Dfine`: run `pl.py gain`, `pl.py classes`,
   `scatter.py box`, `audit.py` against `Doff` to see whether the gain sits in the coarse levels and the harms in the
   fine ones (a coarse-only window would then be a smaller product). `Dfused` / `Lfused`: the same, to see whether
   opening fused cells removes the classes of lines 3b and 5 and what it costs the cluster.
3. Witnesses: `witness.py tiles` and `noisewit.py` with `work/P61`, `P82`, `P78`, `P40` (depths in section 4's
   notes: vein 62, smooth tile 1 at 82, cluster 78, rim 1 at 40); `witness.py crop` at the vein (7800, 1100, 160).
4. The veil: after `Coff` (in `r1.txt`), `python -I scripts/window.py work/Coff/result.depth.tif win/C-q`, then render
   `Cwin` and `Cown0` pinned to `work/Coff`'s warp map, and plane 47 with `rv2`; read `veil_profile.py` at rows
   4100..4250, columns 700..760, on today's edges.
5. Write sections 5 (causes), 6 (the veil), 7 (verdict) and the comments on the author's design note
   (`C:\strehl-scratch\impl\wt\qf-depthwin2`, `qf-depthwin2.md` section 2); then the final report.

Paths that matter: `builds/r1/strehl-cli.exe` (my build), `builds/rv2/strehl-cli.exe` (the fusion review's plane-window
build, SHA-256 `c68b0b8b...`), `work/Roff`, `work/P55`, `win/`, `maps/`, `tables/`, `ledger.txt`, `logs/`. The
worktree's `target` is kept.

**Verdict so far (provisional):** the gain is real and large; the harms are wider than the author reported (false
colour at fused glints over the whole dragonfly, glints swelling, a level lift over a fifth of the dragonfly's export)
and two of the author's named causes are argued, not shown (the cluster's remainder; the vein). Stage one should not
start its 10 to 13 days until steps 2 and 3 above have separated the causes.
