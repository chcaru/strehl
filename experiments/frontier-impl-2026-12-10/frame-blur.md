# Lane frame-blur (2026-12-12): frames smeared by vibration, found and dealt with

A measurement round. No product code changed and no product behaviour built. Brief:
[briefs/frame-blur.md](briefs/frame-blur.md). Scripts, result files and the crop are in
[frame-blur/](frame-blur/). Worktree `C:\strehl-scratch\impl\wt\frame-blur`, branch `impl/frame-blur`, started
at `91344ff1d`, with `impl/review-gear` (327727684) and `impl/rig-day2` merged in (`0acad6d47`; neither merge
touches `crates/`: `git diff --stat 91344ff1d 0acad6d47 -- crates` is empty).

## The answer

- **A detector that needs no reference picture works on the members of a group.** Per member, on 16 in-focus
  tiles of one green lattice, the detail in four directions against the group's sharpest member. A member is
  smeared when its weakest direction is under 0.94 of the sharpest member's and that direction is under 0.96 of
  its own strongest (a loss along one axis). It catches every frame the reviewer's measure called smeared but two
  (68 of 70) and every deep one (21 of 21), a planted smear of 1 photosite every time (24 of 24) and one of half a
  photosite a third of the time. It raised no false alarm on 604 frames never used to set it (the dense stack, the
  kept product stack and its highlight frames, the glinting scarab, defocused flats). MEASURED.
- **It is fooled by a vibration that smears every member alike.** On day 2, frames taken while the furnace ran
  lost three quarters of their detail along x and the in-group test passed some of them; on night 2 the furnace's
  running phase raised no flag at all. A second, absolute check is needed for that case. MEASURED.
- **Leaving the smeared frames out brings little back.** The vibrating beetle stacks keep 0.63 to 0.68 of the
  clean stack's detail along y relative to x (B2), 0.41 to 0.45 in B3. Leaving the flagged members out (each group
  rebuilt from its sharper members by the product's own path) lifts that by 14 to 36 % of the loss; random members
  left out in the same numbers move it by -16 to +23 %. So the detector's choice is worth about 5 to 11 points of
  balance over a random choice, at 1.1 to 2.2 times the noise power. Dropping whole planes does less (3 to 14 %).
  The smear is everywhere in those stacks: even the unflagged frames are softer along y than the still stack's.
  MEASURED.
- **The records do not support the furnace as the cause.** The beetle's smear is along y, in a third to a half
  of all frames, at a flat rate for 26 minutes after furnace calls of 15 to 30 s. Everything the furnace was
  recorded doing on this stand looks different: while it runs, every frame smears, along x and 135 degrees;
  within two minutes of a stop the frames are back within 5 %, with a few single dips. ARGUED from MEASURED. What
  did shake the beetle is not established.
- **Build first:** the measure in the capture's group check, reporting only (a line in the report and the
  journal; no retake, no frame left out), plus the hold's state read during a capture. The rig must show the
  cause before any retake or settle rule is built.

## Inputs and identities

- **Build.** `cargo build --release --locked -p strehl-cli -p strehl-raw-codec --bin strehl --bin
  strehl-raw-archive` in the worktree at `0acad6d47`, NASM on the path, exit 0, 36 crates **Compiling**
  (strehl-cli, strehl-raw-codec among them). `strehl 0.1.0-alpha.6 (0acad6d476e5)`, not dirty. Copied to scratch:
  `strehl.exe` SHA-256 `68c44a09...`, `strehl-raw-archive.exe` `8d027414...`. VERIFIED.
- **The reviewer's measure, reused unchanged.** [frame-blur/scripts/fb_measure.py](frame-blur/scripts/fb_measure.py)
  imports `reviews/restore-gear/frames.py` and calls its `green_plane`, `tiles`, `fine_tiles` and `frame_map`. On
  n2's frame 29 its values equal the reviewer's `frames2.jsonl.gz` exactly (relative difference 0 in all four
  arrays; `results/check-reuse.txt`). My restatement of `member_blur.py` reproduces the reviewer's table: n1 0.00
  / 0.00, n2 0.15 / 0.03, n3 0.23 / 0.11, n4 0.23 / 0.05 under 0.90 / 0.80, on 108 / 120 / 116 / 108 frames.
  VERIFIED.
- **Frames measured** (each archive restored by the build's `strehl-raw-archive` into scratch, read with rawpy,
  `raw_image_visible` copied inside the context, deleted; below-normal priority):

| Set | Folder (read only) | Frames | Truth from the records |
| --- | --- | --- | --- |
| n1 to n4, beetle, f/8, 1 / 3.2 / 1 / 3.2 s | `impl\rig\caps\night3\stack-17970{77710177,78314399,78967033,79348439}-12054` | 128 / 128 / 132 / 132 | n1 still; n2 to n4 smeared (the reviewer) |
| held, furnace (day 2) | `impl\rig\caps\day2\stack-1797021511920-643`, `-1797021674712-643` | 80 / 80 | held settled 30 min; furnace running throughout |
| dense, run 2 (day 2) | `day2\stack-1797018380337-643` | 152 | held 23 to 32 min after the furnace's last run |
| settle series a1, a2 (day 2) | 236 single frames at 59 824 (`D2-a1-settle`, `D2-a2-settle`) | 236 | furnace released and held at known times |
| night 2 probes, 1 s arm | `N-control` (30 groups), `N-furnace` (30 groups) | 240 | control held; furnace H1 held, R running, H2 held |
| night 2 stack 2 | `stack-1796984585152-8919` | 184 | held to plane 25, furnace running from about plane 26 |
| product (kept) | `frontier\caps\stack-1796903300319-8919` | 208 + 104 highlight | unknown |
| scarab B5, glinting | `stack-1796952361956-8919` | 128 | unknown |
| flats and darks (no focus) | `stack-1796950370542/414529/443361-8919`, `frontier\caps\stack-1796905771911-8919` | 12 + 12 | nothing in focus |

  Kept in the repository: `results/rows-slim.jsonl.gz` (every frame's four-sector tile powers, clipped shares,
  identity and time, and the full-resolution ring 2 where measured: enough to rerun `fb_detect.detector` on
  any group) and
  `results/members-*.jsonl.gz` (every member's scores under the detector and the reviewer's measure).
  Night 2's probes and the settle series were measured at half resolution only (`FB_HALF=1`: the detector's
  measure; the full-resolution rings were skipped to save time). Dense run 2 only, not all four runs: time.

- **Captures read only.** Every file of the six capture folders rendered from (names, sizes, modification
  times) was the same after the lane as before (`snap.py`, `cmp` equal). Every render's own listing check:
  unchanged. VERIFIED.

## 1. The detector

### The measure (fixed before any vibrating stack was read)

Per group (the four members of one exposure group; at the same focus, so focus cancels):

- One green site lattice of each member (half resolution, black subtracted), the reviewer's grid of 256 px tiles
  (160 a frame).
- Per tile and member, power in 0.15 to 0.45 cycles per lattice pixel over the tile's mean squared (exposure
  cancels), in four 45-degree sectors of the frequency plane: detail along x, along 45 degrees, along y, along
  135 degrees.
- Witness tiles: no clipped site in any member; at least 4 times the group's 20th-percentile tile; the 16
  strongest. Fewer than 4: no verdict.
- q[m, k] = median over witness tiles of member m's power in sector k over the group's largest in that tile and
  sector. Score s = sqrt(min over k of q). Anisotropy a = sqrt(min q / max q). The lost axis is the k of the
  minimum.
- **Rule 1 (a priori):** smeared if s < 0.94. **Rule 2 (after night 2, below):** smeared if s < 0.94 and a < 0.96.
  Both thresholds are the smallest value on the calibration set (n1 and held, 208 frames, the two stacks the
  records call still), floored to 0.01. So both rules raise no flag there by construction.
- A cheaper witness choice (tiles ranked on member 1 alone) gives the same verdict on every one of 1 928 members
  (largest score difference 0.25 on one settle pseudo-group, none crossing the threshold). MEASURED.

### Controls first

| Control | What must happen | Result |
| --- | --- | --- |
| Dark frames (lamp off, 12) | no verdict | no witness tiles, no verdict. MEASURED |
| Defocused field, nothing in focus, ISO 100 / 1600 / 6400 (12) | no flag | s 0.974 to 0.989, no flag. MEASURED |
| Highlight frames (the product's 26 highlight groups, 104) | no flag | none, both rules. MEASURED |
| Glinting subject (scarab B5, 128) | no flag on a still stack | rule 1: 7 flags, isotropic; rule 2: none. MEASURED |
| Planted smear along y (below) | caught, lost axis y | caught from 1 photosite, axis y every time. MEASURED |
| An input that fools it | named and run | equal smear in all members (below). MEASURED |

### Planted smears

On 24 clean frames (16 groups of n1, 8 of held; one member a group, members 1 to 4 in turn), every colour
lattice of the mosaic is convolved along y with a box (or a sine vibration's arcsine profile) of known length in
photosites. The noise the blur removed is put back with its own spectrum: white noise shaped by
sqrt(1 - |K(fy)|^2) and scaled to the A7CR ISO 100 model (0.404 DN/e, 1.78 DN^2). The reviewer's `green_plane`
then reads the planted mosaic (rawpy replaced by a stand-in serving it), so the measure runs the same code path.
Planted members replace their real selves in their groups ([fb_plants.py](frame-blur/scripts/fb_plants.py),
`results/plants.txt`).

| Plant along y | Length (photosites) | Caught (rule 1 / rule 2) | Median s | Reviewer's measure, median | Lost axis y | Unplanted member flagged |
| --- | --- | --- | --- | --- | --- | --- |
| box | 0.5 | 8 / 8 of 24 | 0.946 | 0.974 | 24 | 0 |
| box | 1 | 24 / 24 | 0.907 | 0.963 | 24 | 0 |
| box | 1.5 | 24 / 24 | 0.870 | 0.955 | 24 | 0 |
| box | 2 | 24 / 24 | 0.830 | 0.943 | 24 | 0 |
| box | 3 | 24 / 24 | 0.757 | 0.929 | 24 | 0 |
| box | 4 | 24 / 24 | 0.690 | 0.918 | 24 | 0 |
| sine (arcsine), peak to peak | 1 / 2 / 3 | 24 / 24 each | 0.890 / 0.794 / 0.704 | 0.959 / 0.934 / 0.919 | 24 each | 0 |

- The first version of the plant added white noise of variance (1 - sum k^2): it added noise where a smear
  along y removes none (fy = 0), which raised the planted member's x detail above its group's. Then 2 or 3 of 24
  groups also flagged an unplanted member, along x. That was the plant, not the detector
  (`results/plants-first-noise.txt`). The shaped noise is the version above.
- **What the plant cannot show.** It is a convolution of the sampled mosaic, not motion of the image before the
  pixel aperture; its paths are straight lines along y, not the two-dimensional paths a stand can trace; its
  noise is the model's, not the sensor's. So it shows the detector reacts to its own kind of smear and at what
  length, not that a real 1 px vibration reads like a 1 px box. The scores of the beetle's flagged frames (median
  0.88 to 0.91) sit where the plant puts 1 to 1.5 px boxes; that is a comparison, not a calibration. ARGUED.

### Judged where the truth is known

Rule 2 (`results/score.txt` has both rules). "Reviewer < 0.90" is the reviewer's member measure (isotropic, full
resolution ring 2). Members the reviewer puts at 0.95 or more and this rule flags are counted in the last
column; on the beetle they are real milder smears along y, not false alarms (below).

| Set | Frames | Flagged | Reviewer < 0.90 caught | Reviewer < 0.80 caught | Flagged with reviewer >= 0.95 | Lost axis |
| --- | --- | --- | --- | --- | --- | --- |
| n1 (calibration) | 128 | 0 | - | - | 0 / 108 | - |
| held (calibration) | 80 | 0 | - | - | 0 / 80 | - |
| n2 | 128 | 48 (0.38) | 17 / 18 | 3 / 3 | 18 / 87 | y 47, 135 1 |
| n3 | 132 | 66 (0.50) | 27 / 27 | 13 / 13 | 22 / 72 | y 63, 135 3 |
| n4 | 132 | 45 (0.34) | 24 / 25 | 5 / 5 | 7 / 67 | y 45 |
| furnace (day 2) | 80 | 2 | - | - | 1 / 79 | x 1, 45 1 |
| dense | 152 | 0 | - | - | 0 / 148 | - |
| product, base / highlight | 208 / 104 | 0 / 0 | - | - | 0 / 180 | - |
| scarab B5 | 128 | 0 | - | - | 0 / 124 | - |
| flats | 12 | 0 | - | - | - | - |
| night 2 control (held) | 100 | 0 | - | - | - | - |
| night 2 control, probes 15-19 (someone moving) | 20 | 1 | - | - | - | y |
| night 2 furnace H1 (held) / R (running) / H2 (after) | 40 / 20 / 60 | 1 / 0 / 5 | - | - | - | mixed |
| night 2 stack 2 | 184 | 3 | 0 / 1 | - | 3 / 174 | y 2, x 1 |

- **Catch rate:** 68 of 70 frames the reviewer called smeared (0.97), all 21 deep ones. Rule 1: 69 / 70.
- **The flags the reviewer does not share are smears.** Against the still stack's frames at the same plane (the
  four stacks share their 32 focus positions), each beetle frame's y-over-x detail is 1.000 for n1 (quartiles
  0.996 to 1.004), 0.88 to 0.92 for flagged frames and 0.96 to 0.98 for unflagged ones (`fb_abs.py`,
  `results/abs.txt`). The reviewer's isotropic ring reads a planted 1 px box at 0.963 and a 4 px box at 0.918;
  this measure reads them at 0.907 and 0.690. MEASURED.
- **False alarms:** 0 on the 604 frames never used for either rule (dense, product both tiers, B5, flats), so
  under 5 per thousand at 95 % (3 / 604). On night 2, after rule 2 was formed there: 1 of 140 held frames (7 per
  thousand). MEASURED.
- **Rule 1's false alarms, and why rule 2 exists.** Rule 1 flagged 5 of 100 night 2 control frames, 6 of 40 H1
  frames, 7 of B5's and 3 of the product's. On night 2 the reference (a still median of H1) shows why: in those
  groups one member reads 4 to 14 % above the reference in every direction alike, so its partners fall under
  0.94 against it with no direction lost (`results/series.txt`, H2 p16 to p28). Rule 2 asks for the loss to be
  along an axis. The rule was changed after seeing night 2; dense, product, B5 and the flats were read only after.
- **Smallest smear caught:** a 1-photosite box, 24 of 24 (half a photosite: 8 of 24). MEASURED on plants.
- **Work per frame:** member 1: its whole green lattice (15.1 M sites) and one 256 x 256 FFT per tile (160) to
  rank the witness tiles; each other member: 16 tiles (1.05 M sites) and 16 FFTs. About 210 FFTs of 256 x 256 a
  group. DERIVED. No timing was taken; the gradient energy of a tile would rank the witness tiles more cheaply.

### What fools it

- **Every member smeared alike.** The test compares members with each other. Day 2's settle series a1, in the
  furnace's last two minutes of running: every frame keeps 0.23 to 0.24 of the still frames' detail along x
  (reference, not detector); grouped in fours, three of seven frames read 0.95 to 0.99 and pass. Night 2's R
  phase (furnace running, rig lane: 0.935 kept): no flag in 20 frames. Day 2's furnace stack: a uniform 4 % loss
  (lane hold-picture), one flag, at the furnace's start. MEASURED.
- **One member sharper than the reference in every direction** (rule 1 only; above).
- **Smears under about a photosite.**
- Not shown: aliasing that differs between the four pixel-shift members on a finely periodic subject; a smear
  along the 45-degree sectors' edges (22.5 degrees) is read at reduced depth by construction.

## 2. What a smeared frame does to the picture

### Through the assembly and the fold (code, ARGUED)

- **The gate does not see it.** `pixel_shift_cmd::judge` checks where each member lies (block-luma registration,
  witness pairs, structure, margins). A smear symmetric about the member's position does not move it, so the
  group passes and is assembled by `strehl_core::pixel_shift::assemble`.
- **The assembly spreads it.** At each site red and blue come from one member each and green is the mean of two
  (pixel-shift.rs, `assemble`). A smeared member supplies one colour at every site, so its blur reaches every
  channel over a quarter to a half of the sites, in a two-photosite pattern.
- **The fold keeps it.** The fold elects, per pixel, the plane whose focus measure is highest under the noise
  gate. A group with a member smeared along y is softer along y than its neighbours only by that member's share,
  so it is still elected where it is the best focus, and the neighbour planes of a vibrating stack are smeared too.
- **The restoration amplifies the imbalance.** Its fit reads the stack's own blur. n3's green cutoff fitted 0.412
  cycles/px against n1's 0.468 (`out/base-*/log.txt`), so it sharpened n3 harder, in every direction: n3's detail
  along x ends 9 to 23 % above n1's while its detail along y ends 30 to 45 % below. MEASURED (logs and the table
  below).

### Arms

No switch was added. Each arm's input is a folder of hard links to the capture's archives, with records copied
and the chosen members or planes left out ([prep_drop.py](frame-blur/scripts/prep_drop.py)); rendered by
[render.py](frame-blur/scripts/render.py), the reviewer's environment (the desktop's default four-shot settings, a
fresh private `STREHL_CACHE_DIR` per render, where the warp map, group journal and cutoff store land:
`align_cmd::sidecar_path` uses `cache_root()`), GPU queue and lock, below-normal priority.

- A member left out makes its group incomplete; the default `STREHL_PIXEL_SHIFT_ASSEMBLY=refused` then rebuilds it
  from the remaining members where they were measured (N11). That is the product's own path for a missing member.
- The engine refuses a stack with no complete four-shot group, so where every group lost a member the group whose
  left-out members were least smeared is kept whole (n3: plane 31; placebo n3: plane 20). Superseded (retaken)
  groups' events are removed from the arm's journal so that the engine cannot fall back to them.
- **Identity:** the prep path with nothing left out renders n3's master byte for byte (`3160f0d9...`). VERIFIED.
- The first n3-m94 and n1-z renders failed at once (exit 1: "no complete four-shot group is recorded"); the
  rule above was then added and both were rendered again. Every arm's hash is in `results/renders.txt`; its drop
  list in `results/arms/`.
- **Base masters** equal the reviewer's n1-A to n4-A (`f1d03264`, `e064fab2`, `3160f0d9`, `aadeafed`) and lane
  hold-picture's H and F (`ef2a9e2b`, `2b26fc4a`). VERIFIED.

| Arm | What is left out |
| --- | --- |
| m94 | members flagged by rule 1, at least two kept per group (the two highest scores) |
| m85 | the same at s < 0.85 (deep smears only) |
| p | planes whose group has two or more flagged members |
| z | placebo for m94: the same number of members per group, chosen at random (seed 7; n1: n3's counts, seed 11) |
| measured | nothing left out; every group assembled by N11 (`STREHL_PIXEL_SHIFT_ASSEMBLY=measured`), to test whether N11's robustness weights alone help |

### The picture measure, with its controls

[fb_picture.py](frame-blur/scripts/fb_picture.py): the green channel of each linear master, the reviewer's grid
of 512 px tiles, power over mean squared (exposure cancels) in B2 (0.15 to 0.25 cycles/px) and B3 (0.25 to 0.35),
in a 45-degree sector around the y axis (detail along y) and around the x axis. Tile classes set once on n1:
subject tiles, the top quarter by B2 (35 textured tiles), the bottom tenth (13 flat tiles).

- **Dy, Dx:** the arm over n1, y and x sectors, textured tiles (amplitude). Fooled upward by sharpening and noise.
- **A:** the arm's y-over-x power over n1's, textured tiles (amplitude). An isotropic filter leaves it alone.
- **N:** flat-tile power over the base master's: the noise change.
- **The blind mask:** the base master plus a (base - Gaussian(1 px)), with a set by bisection so that its flat-tile
  B2 power equals the arm's N.

Controls, on n1 itself (`results/picture-controls.json`), run first:

| Control | Dy B2 | Dx B2 | A B2 | A B3 | A on flat tiles |
| --- | --- | --- | --- | --- | --- |
| [1 2 1]/4 blur along y | 0.715 | 0.983 | 0.729 | 0.454 | 0.704 |
| Mask, a = 1 | 1.490 | 1.500 | 0.993 | 1.000 | 0.996 |

So A falls with a planted y blur and does not move under sharpening, and Dy rises under sharpening alone. On the
arms, A on flat tiles stays 0.93 to 1.02: the rebuilt groups' noise is up to 7 % anisotropic, which bounds how far
A can be trusted. MEASURED.

### Results (`results/picture.txt`)

| Stack | Arm | Dy B2 / B3 | Dx B2 / B3 | A B2 / B3 | N B2 | Share of A's loss recovered B2 / B3 |
| --- | --- | --- | --- | --- | --- | --- |
| n3 (1 s) | base | 0.703 / 0.548 | 1.092 / 1.232 | 0.637 / 0.442 | 1.00 | - |
| | m94 (55 members out) | 0.810 / 0.552 | 1.055 / 0.869 | 0.767 / 0.639 | 2.20 | 0.36 / 0.35 |
| | m85 (24 out) | 0.704 / 0.560 | 0.994 / 0.956 | 0.727 / 0.599 | 1.64 | 0.25 / 0.28 |
| | p (24 planes out) | 0.460 / 0.308 | 0.672 / 0.583 | 0.682 / 0.521 | 1.51 | 0.12 / 0.14 |
| | z placebo (55 out) | 0.766 / 0.568 | 1.082 / 0.982 | 0.715 / 0.570 | 2.05 | 0.21 / 0.23 |
| | measured | 0.696 / 0.545 | 1.082 / 1.217 | 0.639 / 0.443 | 0.98 | 0.01 / 0.00 |
| n2 (3.2 s) | base | 0.635 / 0.401 | 0.996 / 0.970 | 0.633 / 0.413 | 1.00 | - |
| | m94 (46 out) | 0.789 / 0.680 | 1.157 / 1.313 | 0.684 / 0.519 | 1.37 | 0.14 / 0.18 |
| | p (17 planes out) | 0.644 / 0.471 | 1.010 / 1.028 | 0.645 / 0.474 | 0.96 | 0.03 / 0.10 |
| | z placebo (46 out) | 0.578 / 0.372 | 1.004 / 0.939 | 0.575 / 0.389 | 1.51 | -0.16 / -0.04 |
| | measured | 0.602 / 0.360 | 0.972 / 0.917 | 0.617 / 0.394 | 0.98 | -0.04 / -0.03 |
| n4 (3.2 s) | base | 0.647 / 0.405 | 0.956 / 0.901 | 0.680 / 0.445 | 1.00 | - |
| | m94 (41 out) | 0.727 / 0.498 | 1.007 / 0.960 | 0.726 / 0.522 | 1.14 | 0.14 / 0.14 |
| | p (16 planes out) | 0.696 / 0.485 | 1.005 / 1.009 | 0.694 / 0.478 | 1.01 | 0.04 / 0.06 |
| n1 (still) | z (55 out, n3's counts) | 1.100 / 1.036 | 1.108 / 1.064 | 0.989 / 0.962 | 1.62 | - |
| | measured | 0.980 / 0.974 | 0.987 / 0.983 | 0.993 / 0.994 | 0.99 | - |
| furnace (day 2; reference held) | base | 0.950 / 0.901 | 0.960 / 0.924 | 0.987 / 0.977 | 1.00 | - |
| | m94 (2 out) | 0.948 / 0.897 | 0.953 / 0.920 | 0.987 / 0.981 | 1.04 | 0.07 / 0.14 |

- **The loss.** In the finished picture the vibrating stacks keep 0.63 to 0.68 of n1's y-over-x balance in B2 and
  0.41 to 0.45 in B3, while their x detail is 0.96 to 1.09 of n1's in B2. MEASURED. (The reviewer's 0.69 to 0.79
  is an isotropic ring, which mixes the kept x detail with the lost y detail.)
- **What comes back.** m94 recovers 0.14 to 0.36 of A's loss. Its paired placebo recovers -0.16 to +0.23. The
  detector's choice over a random one: +0.05 / +0.07 (n3) and +0.11 / +0.13 (n2) in A. Positive in all four
  pairs, but the placebos' spread (0.39) is larger than the effect. MEASURED; that the choice helps is ARGUED.
- **Against the blind mask.** The mask matched to m94's noise lifts n3's Dy by as much as m94 (Dy recovered:
  mask 1.01 / 0.88 against m94 0.36 / 0.01) without touching A. So in y detail per noise, leaving frames out
  does not beat sharpening; it only restores some of the balance between y and x. MEASURED.
- **Planes left out** cost x detail (n3 Dx 0.67) and recover little. **N11 for every group** recovers nothing,
  so the placebo's gain on n3 is not N11's robustness weights. MEASURED. Why random drops help n3 and hurt n2 is
  not established.
- **Day 2's furnace stack.** Its loss is small and nearly isotropic (Dy 0.950, Dx 0.960 in B2): the furnace's
  first 2.5 minutes cost every member alike. Leaving out its two flagged members changes nothing beyond the null.
  MEASURED.

**Picture** ([frame-blur/crops/n3-y-detail.png](frame-blur/crops/n3-y-detail.png)): five native 384 x 384 crops
of the beetle's scales. A n1 (still), B n3 as rendered today, C n3 with its 55 flagged members left out (m94), D
B plus the blind mask matched to C's noise (a = 0.913), E n3 with 55 random members left out (z). Place by rule
on n1 only, before any arm was looked at: the subject tile with the most B2 detail along y (tile origin y 4096,
x 7168); crop origin in n1 (y 4160, x 7232); the others moved by their integer shift against n1 (n3 and its arms
(-4, +2), z (-3, +3); `results/crop-place.json`). One display transform: linear RGB over n1's 99.9th-percentile
luma in the crop (0.0746), clipped, the sRGB curve. In my viewing, B's scale edges are soft along y and A's are
not; C is a little firmer than B; D is crisper than C and noisier. ARGUED (my viewing).

## 3. Capture side: a design (not built)

**Where.** `strehl follow`'s `check_plane` (crates/strehl-cli/src/follow-cmd.rs, around lines 183 to 259) holds the
four decoded frames of each group while the capture runs and already sets `retake`. The measure runs there, after
`measure_journaled`, on the same `Frame`s: member 1's green lattice ranks the witness tiles, the others are read
only there. Fields added to the plane's line and to the group journal (additive):
`smear: {score: [4], anisotropy: [4], axis: [4], tiles: n, verdict: "sharp" | "smeared" | "no witness"}`.

**What a verdict does.**

- *sharp* and *no witness*: nothing.
- *smeared* with the worst member at or above 0.85: reported only. (Leaving such members out recovers little and
  costs noise, section 2.)
- *smeared* with a member under 0.85: the existing retake of that group, with the reason in words ("member 3
  smeared along y, 0.82 of the group's sharpest"). The retake replaces a group that would spoil the stack; no
  frame is shot only to be thrown away.
- **When the vibration lasts.** A retake smeared again may be retaken once more (a cap of 2 per group). Of the
  attempts, the plane keeps the complete group whose worst member is least smeared (today the stack takes the
  plane's last complete group, `tier_groups`; this changes that choice and is the architect's call). If 3 of the
  last 5 groups are smeared, retakes for smear stop for the rest of the stack: the stand is shaking, not the
  group. The stack goes on.
- **What the owner is told.** Per plane in the flight list: "retaken: a frame smeared along y". At the end: "2
  groups retaken for smear; 1 plane keeps a frame smeared along y". On the stop rule, at once: "The stand is
  shaking: 3 of the last 5 groups had a frame smeared along y. Retakes stopped; the picture will be softer
  along y." The words name the axis, never the house's equipment.

**What it would have cost** (DERIVED from the recorded verdicts, rule 2 with a retake limit of 0.85; the chance
that a retake comes back clean taken as the stack's share of clean groups, as the smears are not clustered in
time, section 4; `results/retake.txt`):

| Stack | Groups | Smeared under 0.85 | Today (2 retakes a stack): RAWs / left smeared | 2 a group: RAWs / left | Stop rule |
| --- | --- | --- | --- | --- | --- |
| n1, held, dense, product, B5 | 32 / 20 / 38 / 52 / 32 | 0 | 0 | 0 | - |
| n2 | 32 | 4 | 8 / 2.2 | 18 / 0.1 | - |
| n3 | 32 | 21 | 8 / 20.3 | 139 / 9.0 | fires at plane 4 |
| n4 | 32 | 5 | 8 / 3.3 | 23 / 0.1 | - |
| furnace (day 2) | 20 | 1 | 4 / 0.1 | 4 / 0.0 | - |

With the retake limit at the flag threshold (0.94) instead, 25 to 32 of 32 groups are smeared in n2 to n4, a
retake comes back clean 0 to 22 % of the time, and the stop rule fires at plane 3 to 5: retakes cannot repair a
stand that shakes all the time.

**Feasibility.** Not shown on the demo host: no host or desktop was started in this lane. The measure's work is
counted above (about 210 FFTs of 256 x 256 a group, on frames already decoded); the cheaper witness choice gives
the same verdicts. UNVERIFIED in the product.

**The absolute check the in-group test lacks** (for a vibration that smears every member). The beetle's four
stacks show that a frame's y-over-x detail against another capture of the same subject and plane is a clean
measure (n1 against itself: 0.996 to 1.004). In a capture, the calibration's survey run covers the same positions;
each group's balance against the survey's frame nearest in focus would flag a group smeared throughout. Not built
or tested here.

## 4. The cause

**What the beetle's smear looks like** (`fb_cause.py`, `results/cause.txt`; member times from each group's
`capture_intent` plus the member's `seconds`):

| Stack | Frames from / to | Flagged (rule 1) | Per 2 min after the settle | After a flagged member / after an unflagged one |
| --- | --- | --- | --- | --- |
| n1 | 04:21:00 to 04:24:46 | 0.00 | 0 / 65, 0 / 63 | - / 0.00 |
| n2 | 04:27:29 to 04:35:51 | 0.38 | 11/29, 13/30, 8/31, 14/30, 2/8 | 0.31 / 0.41 |
| n3 | 04:38:19 to 04:42:15 | 0.50 | 33/64, 32/67 | 0.45 / 0.55 |
| n4 | 04:44:44 to 04:53:24 | 0.35 | 9/29, 10/30, 13/30, 11/30, 3/13 | 0.33 / 0.36 |

- Along y in 155 of 159 flags (rule 2). Any member index (n3, rule 1: members 1 to 4 flagged 19, 12, 14, 21 of
  33). Not clustered:
  a flagged member is not more likely after a flagged one, so each event is shorter than the spacing of the
  members (about 3.7 s at 1 s, 6 s at 3.2 s). The rate does not fall through any stack, nor from 04:27 to 04:53.
  It switched on between 04:24:46 and 04:27:29 and stayed. MEASURED.

**The furnace and the holds** (events, `rig-night3/s/p3-234.log`, the thermostat log): n1's hold released at
04:24:52 and the thermostat read "running" at 04:24:58; n2's hold (Heat 15, read back) applied 04:25:14 to 04:25:22.
The calls between stacks lasted 22 to 30 s (n1 to n2), 17 s (n2 to n3) and 15 s (n3 to n4). Nobody read the
thermostat during a hold. MEASURED.

**What the furnace was recorded doing on this stand** (all MEASURED here unless marked):

- Day 2's settle series (single frames at one position against the still frames before the release;
  `fb_series.py`, `results/series.txt`): while it runs, every frame loses detail, along x and 135 degrees, not y
  (a1's last two minutes: 0.23 to 0.24 kept along x, 0.50 along y; a2: 0.64 to 0.74 along 135 degrees). The frame
  at the release: along x. Within 1.5 to 2 min of the stop, frames read 0.95 or more; then single dips (flagged
  by rule 1 in their pseudo-groups of four: a1 3 of 90 frames, at 2.1, 6.1 and 7.8 min, the last along y at
  0.79; a2 1 of 91).
- Day 2's furnace stack: two smeared members, both in its first group, 5 s after the furnace started (along x and
  45 degrees); otherwise every member alike.
- Night 2: while it ran (R), no flag and no loss in this band. After it stopped (H2, 15 min): rule 2 flags 5 of 60
  frames, against 1 of 40 before (H1) and 0 of 100 in the control. Its stack 2, held then running from about
  plane 26: 1 flag before, 2 after (rule 2).
- Night 2's control, probes 15 to 19 (heater off, furnace idle; "someone moving in the house", rig-night.md): the
  only control flags under rule 1 along y (2), one under rule 2.

**Verdict.** The beetle's smear (along y, a third to a half of all frames, flat for 26 minutes after calls of 15
to 30 s) matches nothing the furnace was recorded doing on this stand (along x and 135 degrees while running,
back within 5 % two minutes after a stop, a few single dips later). The records do not support the furnace as the
cause. ARGUED from MEASURED. They do not exclude it: the furnace's state during the holds was never read; whether
a 15 to 30 s call starts a full cycle (ignition, blower, run-on) is not known; and the beetle sits on another
pedestal at another focus than day 2's subject, so the same shaking could move it another way (UNVERIFIED).
Camera warmth alone does not fit: day 2's held stack (camera on 70 min) and night 2's control (24 to 54 min) are
still. A disturbance in the house that started about 04:25 fits the records as well as the furnace does (night
2's one such window gave y flags). UNVERIFIED.

**Keeping a furnace off between stacks that follow each other** (code, VERIFIED by reading; not built, lane
hold-state's). Today every capture releases its holds at its end (`hold.rs`, `release_where(Ended::CaptureEnd,
...)`), and the next capture applies them again and waits its settle. No setting lets a hold linger: a hold has
`settle_s`, `max_minutes` (its cap), `when`, `on_fail` and `enabled`. Standing holds (`Holds::stand`) exist for a
calibration or a measure; the next capture adopts them and then releases them at its end. A hold that lingers
would need a new field, for example "keep for N minutes after a capture": at a capture's end the hold stays as a
standing hold for N minutes under its cap; a capture started within them adopts it with its settle already
served.

**A settle that ends on measured stillness.** The capture's camera warm-up already ends on a measured rate with a
longest wait (`program.warm_up`, mode `rate`). A hold's settle could end the same way, on the live-view stillness
check (crates/strehl-ui/src/capture-stillness.rs: movement within a second) staying under a limit for a while,
with today's 120 s as the shortest and a longest wait. Whether live view sees this smear at all is UNVERIFIED: the
slide study found live view reads vertical motion about twice what the RAWs show (capture-fixes-2026-11-25), and
the beetle's events are short and intermittent.

## 5. Recommendation

1. **Build first:** the measure in `check_plane`, reporting only: the `smear` fields in the plane's line and the
   group journal, and one line in the report ("12 of 32 groups had a frame smeared along y"). No retake, no frame
   left out, no default changed. It is cheap, it raised no false alarm on 604 unseen frames, and it would have
   told the owner on the night that three of four stacks were shaken.
2. **Read the hold's thermostat state during a capture** (every 20 s while a heating hold stands), so that the
   next disturbed stack can be laid against it.
3. **Then decide** retakes (limit 0.85, 2 a group, the stop rule) and the absolute check, once the rig has shown
   the cause.

**The gain to expect.** Leaving smeared frames out after the fact: a seventh to a third of the y-over-x balance
lost on a shaken stack, at more noise, no more y detail per noise than a blind mask. Retakes of deep smears: on n2
and n4, 4 to 5 groups made clean for 18 to 23 extra RAWs; on n3, not repairable. The real gain is a still stand:
the still stack keeps 1.5 to 2.4 times the y detail (B2 to B3) of a shaken one. DERIVED from the table in
section 2.

**Rig request (for the root to pass on):**
> Shoot the beetle at f/8, 1 s, four stacks back to back twice: once with the heating hold kept on from the first
> stack to the last, once released between stacks as on night 3; read the thermostat every 10 s throughout and
> record live-view stillness during each settle. Keep everything else as night 3.

## Acceptance lines of the brief

| Line | Result |
| --- | --- |
| 1. Detector without a reference; measure stated | pass |
| 1. Judged on the beetle, day 2 held / furnace, the dense stack, the standing stacks (product, scarab) | pass (dense run 2 of 4 only; the butterfly in the owner's library not read) |
| 1. Planted smears of known length; what the plant cannot show | pass |
| 1. Threshold, catch share, false alarms per thousand, smallest smear, work per frame | pass (work counted, not timed) |
| 1. Controls first: nothing in focus, glinty subject, highlight frame; an input that fools it | pass |
| 2. A smeared frame through assembly and fold | pass (by code, ARGUED) |
| 2. Render with flagged frames / groups left out, against the clean stack; furnace against held | pass (no switch needed: filtered input folders) |
| 2. Flat-ROI control first; detail against a blind mask matched in noise | pass |
| 3. Capture-side design with feasibility on the demo host | design pass; demo host not run (allowed by the root's message) |
| 4. Cause against the records; hold lingering; settle on stillness | pass (cause not established) |
| 5. Recommendation and rig request | pass |
| Native crops <= 400 px, one transform, lettered, origins | pass |
| No switch set: masters byte-identical to the base | pass (no engine change; base masters equal the reviewer's) |

## What this could not show

- **The cause.** The records argue against the furnace; they do not name what shook the beetle.
- **That the detector's threshold transfers.** It was set on two still stacks of two subjects; rule 2 was
  formed after night 2's data. Out-of-sample evidence is 604 frames of four further captures.
- **That a real smear of 1 px reads like the plant's.** Lengths are the plant's.
- **Equal smear in every member** is invisible to it; the absolute check is a design only.
- **The placebo spread** (0.39 in A's recovered share) is larger than the detector's advantage over it; two
  placebos only. More placebo draws per stack would settle whether the choice helps.
- **Why random drops helped n3** (0.21) and hurt n2 (-0.16).
- **Anything on the demo host or the product's code path**: the cost is counted, not run.
- **Night 2's furnace loss** (the rig lane's 0.935 kept in R) does not show in this measure's band or tiles;
  focus creep over the series moves the reference (H2 members read up to 1.14 of H1).
- **CPU fold**: not rendered; no engine code changed.

## Labels

| Claim | Label |
| --- | --- |
| Reuse of the reviewer's measure exact; their member table reproduced | VERIFIED |
| Base masters equal the reviewer's and hold-picture's; prep identity equals n3 | VERIFIED |
| Catch 68 / 70 and 21 / 21; no false alarm on 604 unseen frames; 1 px box caught | MEASURED |
| Rule 1's false alarms are isotropic (one member above the rest) | MEASURED |
| Fooled by equal smear in all members (settle a1, night 2 R) | MEASURED |
| Work per frame (FFT and site counts) | DERIVED |
| Shaken stacks keep 0.63 to 0.68 (B2) and 0.41 to 0.45 (B3) of the y-over-x balance | MEASURED |
| Leaving flagged members out recovers 0.14 to 0.36; placebo -0.16 to +0.23; mask beats it on Dy | MEASURED |
| The detector's choice beats random | ARGUED |
| A smeared member passes the gate and reaches every channel; restoration widens the imbalance | ARGUED (code) / MEASURED (cutoffs, Dx) |
| Retake counts | DERIVED |
| Beetle smear along y, unclustered, flat for 26 min | MEASURED |
| Furnace on this stand: x / 135 degrees while running, back within 5 % in 2 min | MEASURED |
| The furnace is not supported as the cause | ARGUED from MEASURED |
| No setting lets a hold linger | VERIFIED (code) |
| Live view would see this smear | UNVERIFIED |
| Crops: B softer along y than A | ARGUED (my viewing) |

## Scratch and processes

Scratch `C:\strehl-scratch\impl\frame-blur\` held the binaries, restored-RAW temporaries, per-frame rows (about
15 MB), hard-link input folders (no space of their own) and masters (at most about 13 GB at once). Every master
was deleted after its measure; the scratch subfolders were deleted at the end, one `Remove-Item -LiteralPath`
each. Every process I started ended; none was stopped that I did not start. No timings were taken.

## Round 2: the cause (from records only)

The root's question: n1 (04:21 to 04:25) has no smeared frame; n2 to n4 (04:27 to 04:53) have a third to a half of
their frames smeared along y (rule 2), at a flat rate. Something began between them and did not stop. Six
candidates, tested against the records; no rig. Scripts `frame-blur/scripts/r2_*.py`; results
`frame-blur/results/r2/`. Further frames measured for this round, by the round 1 detector (half resolution,
`FB_HALF=1`): night 3's first half (N3-2b, N3-4, N3-5: 480 frames), the 2026-11-25 slide stacks
(`D:\StrehlCaptures\stack-1795638138175-14989` and `-1795640925619-14989`, 160 frames, read only) and the first
16 planes of four older library stacks (weevil, old scarab, butterfly, green scarab: 424 frames, read only).

### Verdicts

| Candidate | Verdict | Key figure |
| --- | --- | --- |
| 1. This PC under load | not supported; for the beetle window itself, cannot be told | 4 of 272 frames flagged with the PC at 60 to 100 % CPU (night 2, day 1), 6 of 280 under 60 %, against 32 to 51 % in n2 to n4 |
| 2. The sensor move before the frame | refuted | after a y move (members 2, 4) 78 flags, after an x move (members 1, 3) 81, in n2 to n4; member timing identical in n1 and n3 |
| 3. Time structure | independent short events at a fixed rate; no cycle from 8 s to 4 min | runs as in 2 000 shuffles (p 0.73 to 0.79); detrended periodogram peaks p 0.07 to 0.54; direction 3 to 5 degrees off the sensor's y |
| 4. The camera's state | camera age alone refuted; temperature cannot be told | still frames at camera ages 13 to 70 min on other days (0 of 620); no record carries a temperature |
| 5. The capture sequence | no difference that persists | the same events in kind; n1 alone waited out the warm-up (4 min); retakes in n3, n4 follow from the smear |
| 6. Earlier evidence | y-only smear at this rate appears nowhere else | 0 flags in 1 064 older frames (slide, first half, library); round 1's other sets 0 to 8 %, along no fixed axis |

What is left standing: an intermittent mechanical disturbance that began between 04:24:46 and 04:27:29 and
lasted at least to 04:53:24, shaking the beetle's set-up along a direction 3 to 5 degrees off the sensor's y. The
records do not name it. The furnace (round 1: not supported), a GPU load on this PC, and something in the house
remain possible. ARGUED from MEASURED.

### 1. This PC under load

**Timeline.** `r2_pcload.py` counts, per minute, the files whose modification time falls in each session window,
under every lane's scratch and worktree (`results/r2/pcload.txt`). It is a weak record: later builds rewrite
`target/` and lanes delete their outputs, so only what survives is seen. Added to it: every commit's time on every
branch, gate-windows' timing logs (start plus each run's wall time) and the rig lanes' records.

- **The beetle window (03:55 to 05:00): almost nothing survives.** 25 files of the rig lane, 6 of review-day2 at
  04:44, 2 of hold-state. gate-windows' logs place its renders at 22:38 to 23:41, 01:37 to 01:58 and 05:35 to
  06:17, none in the window, and its surviving files skip from 01:58 to 05:36. Commits show two lanes working:
  hold-state at 04:39:27 (its eighth reading; its record runs the strehl-capture and strehl-ui test suites
  before such a commit) and review-day2 at 04:44:10 and 04:50:10. When those tests ran, and whether they ran
  during n1 too, the records cannot tell. The rig's own desktop rendered n1 at its end, 04:24:52 to 04:25:01 (9 s,
  then failed: the folder had moved), and followed every stack, n1 included (`rig-night3\s\desk\activities.json`).
  The receiver wrote frames in every stack alike.
- **Sessions where the load is recorded.** Night 2's probes and day 1's stacks carry `host_load_pct` (the PC's CPU
  load one second before each run). At 60 to 100 %: 4 of 272 frames flagged; under 60 %: 6 of 280. B5 at 95.1 %: 0
  of 128. Night 2's furnace series ran at 83 to 95 % (other lanes building): H1 1 of 40.
- **Sessions where the load is in the records' words or file times.** Day 2's dense stack, "the PC busy with the
  three software lanes' renders" (rig-day2.md): 0 of 152. Day 2's pair (12:38 to 12:44), during integration
  builds at 12:35 and 12:45: held 0 of 80, furnace 2 of 80 (both at the furnace's start). Night 3's first half:
  N3-4 (23:52 to 23:58) during restore-gear's build burst at 23:53 (1 576 files), 0 of 288; N3-2b and N3-5, 0 of
  96 each with their highlight frames (`results/r2/score-older.txt`).
- **Verdict:** CPU load from builds and renders has not produced this smear on this rig before (about 1 % of
  frames at most, along no fixed axis). GPU load during the beetle window is not recorded. Not supported; cannot
  be told for 04:25 to 04:53. Whether the rig and the PC share a surface is not in the records (the root asks the
  owner). MEASURED (counts) / ARGUED (verdict).

### 2. The member index and the sensor move before it

The members' measured image shifts (the reviewer's `in_group`, phase correlation against member 1) give the
four-shot path: member 2 after a move along y, member 3 after a move along x, member 4 after a move back along
y, member 1 after the move back along x and the focus step (medians, all four stacks alike).

| Stack | Flagged by member 1 / 2 / 3 / 4 (rule 2) | After an x move (1, 3) / after a y move (2, 4) | Member ready times, s after the intent |
| --- | --- | --- | --- |
| n1 (1 s) | 0 / 0 / 0 / 0 of 32 each | 0 / 0 | 2.39, 3.83, 5.32, 6.84 |
| n2 (3.2 s) | 11 / 12 / 13 / 12 of 32 | 24 / 24 | 4.51, 8.17, 11.84, 15.52 |
| n3 (1 s) | 19 / 12 / 14 / 21 of 33 | 33 / 33 | 2.39, 3.83, 5.32, 6.83 |
| n4 (3.2 s) | 15 / 9 / 9 / 12 of 33 | 24 / 21 | 4.52, 8.18, 11.84, 15.53 |

Smear does not follow the y moves. n1 and n3 have the same delays to the hundredth of a second, the same approach
(settle 500 ms from the focus-result event) and the same exposure. A flagged member is not displaced along y more
than an unflagged one (median |deviation| 0.058 to 0.062 lattice px flagged, 0.030 to 0.089 unflagged). Refuted.
MEASURED.

### 3. Time structure, length and direction

`r2_time.py` (`results/r2/time.txt`), on the absolute index A of each frame (its y-over-x detail against n1's frames
at the same plane, as `fb_abs.py`) and on the rule 2 flags, in capture order:

- **Runs.** Flagged runs are as long as independence predicts: mean 1.50 / 1.84 / 1.33 frames in n2 / n3 / n4
  against 1.64 / 2.04 / 1.47; the number of runs is inside 2 000 shuffles' range (fewer in shuffles 73 to 79 % of
  the time); the longest run is 3 or 4. Smears do not cluster.
- **Autocorrelation and period.** A itself drifts slowly with the plane (lag-1 to lag-12 correlation 0.3 to
  0.65; periodogram peaks at 375, 156 and 481 s, about the length of each stack, so they follow the sweep, not the
  clock: the three stacks' peaks do not share a period in seconds). With that removed (A less its running median
  over 21 frames): lag correlations -0.22 to +0.24 and the highest peak between 8 s and 4 min at 42 to 51 s,
  which shuffles exceed in 7 to 54 % of draws. No cycle.
- **Length and direction** (`r2_dir.py`, `results/r2/dir.txt`; the 18 deepest smears of n2 to n4, each against its
  group's sharpest member; fit of a uniform motion's sinc squared and a sine vibration's J0 squared to the ratio of
  two-dimensional power spectra on 16 witness tiles):

| Pairs | Fitted direction (90 = the sensor's y) | Fitted length, uniform motion (sine: peak to peak) |
| --- | --- | --- |
| Controls: three clean n1 member pairs | 3 to 72, scattered | 0.7 to 0.8 px (the floor of two members' different sampling) |
| Planted 4 px along 90 / 93 / 0 degrees on those pairs | 88.8 to 89.7 / 90.1 to 91.5 / 0.0 to 1.6 | 4.9 to 5.0 px |
| Beetle, n2 to n4 (18) | median 92.9, mean 92.7, sd 1.6, range 89.1 to 95.5 | 3.6 to 6.3 px, median 4.3 (sine 3.0 to 5.0) |
| Day 2's furnace: its stack's start; a1 while running (3) | 22.5; 26, 148, 160 | 1.3; 0.7 to 1.6 px |
| Day 2's a1, the dip 7.8 min after the stop | 100 | 0.9 px |
| Night 2's control, someone moving (probe 18) | 102 | 1.6 px |

  The fit pulls a planted direction toward the pixel grid by 0.3 to 2.9 degrees and overstates length by about
  1 px (the control rows). So the beetle's smear runs at least 3 degrees, and probably 3 to 5, off the sensor's y
  axis (the mean's standard error is 0.4 degree), and its deep members moved about 3 to 5 photosites during their
  exposure. Not the sensor's own axis to within a degree: the sensor moves along its pixel grid by construction.
  A direction a few degrees off the camera's axes is what a mechanical mode of the stand or the mount would give,
  if the camera sits slightly turned on it. ARGUED from MEASURED.
- **Verdict:** independent short events (each shorter than the members' spacing, 1.4 to 3.7 s) at a fixed rate,
  with no cycle from 8 s to 4 minutes: something broadband or irregular, not an appliance with a cycle within that
  range. A cycle longer than a stack cannot be told from the records.

### 4. The camera's state

From the host's events (no host record carries a temperature, and the RAW's maker-note temperature fields are
enciphered; they were not read):

- Camera on mains through its plug in all four stacks (`switches.jsonl`); power cut at 04:03:17 and restored for
  the session at about 04:05; on for 606 / 1 210 / 1 862 / 2 244 s at the stacks' creation, so 13 to 20 min
  during n1's frames and 23 to 46 min during n2 to n4. Lamp on 14 to 18 min during n1, 21 to 47 min later.
- **What else was first in n1:** the first stack after the power cut, the lamp's start and the calibration's
  search and survey (04:09 to 04:13); the only stack whose warm-up waited (the law's drift 0.40 px/min at 04:14,
  0.34 at 04:15; it waited until the law read 0.2 at a camera age of 824 s; the others read 0.08, 0.015, 0.006,
  "warm"); the first after a hold had stood ten minutes (04:05 to 04:14).
- Exposure timing (intent to member ready, member spacing): identical in n1 and n3 (section 2). Live view between
  frames is not recorded.
- **Camera age is not enough:** still frames on this camera at later ages: day 2's held stack (camera on 70 min)
  0 of 80, the dense stack (13 to 32 min) 0 of 152, night 2's control (24 to 54 min) 0 of 100, night 3's N3-4 0 of
  288. Refuted as camera age alone; the camera's temperature on the night cannot be told. MEASURED / UNVERIFIED.

### 5. The capture sequence

Events per stack, in kind (`events.jsonl`): created, error correction (on, 2 retakes), camera power, program,
warm-up, hold applied, holds settled, approach, then 32 focus and capture pairs, hold released, holds, finished.
The same in all four. Differences: n1's warm-up "waited" (the others "warm"); n3 and n4 each retook one group for
witness motion (0.56 and 0.61 px at p99), a consequence of the smear. The rig driver's logs (`p3-1b.log`,
`p3-234.log`): the same states and notices per stack ("Warming the camera" only in n1), a thermostat read at each
end. The desktop's activities: a follow ("Checks") for each stack, n1 included; n1's closing render (9 s, failed).
Hold notices: none after the 04:15 dismissal. Lamp and camera plugs: switched only at 04:03 and 04:53. Nothing ran
in n2 to n4 that did not run in n1, apart from the retakes. (The desktop's follow logs sit in the owner's cache
folder and were not read.) MEASURED.

### 6. Earlier evidence

- **The 2026-11-25 slide study** found no one-axis blur over about 0.15 px. What differed: a backlit slide with
  bars and stars, 1.3 s base and 0.4 s highlight exposures, ISO 100, another magnification and focus, an afternoon
  (12:22 to 13:10), a rig before the 2026-11-29 rigid-frame work. PC load and camera hours are not recorded for it.
  This detector on both slide stacks: 0 of 160 flagged.
- **Other captures:** night 3's first half 0 of 480; the library samples (weevil 2026-11-21, old scarab, butterfly
  2026-12-07, green scarab 2026-12-02) 0 of 424 under rule 2 (the weevil has 30 of 64 under rule 1, all isotropic,
  no axis); round 1's other sets 0 to 3 a set. y-only smear at this rate exists only in the beetle's n2 to n4 of
  about 4 400 frames measured. MEASURED.

### The shortest rig protocol

The beetle as on night 3 (same mount, f/8, ISO 100, 1 s), single four-shot groups at one focus position, the
detector's rule 2 on each group, the thermostat read every 10 s, the PC's CPU and GPU load logged each group:

| Block | One thing varied | Groups | Minutes |
| --- | --- | --- | --- |
| A | Baseline: heater held off 20 min before, PC idle, camera on 15 min | 30 | 3 |
| B | PC: a GPU render loop and a CPU build running | 30 | 3 |
| C | Heater released (furnace running), then held: 30 groups running, 30 after | 60 | 6 |
| D | Baseline again at camera age 60 min | 30 | 3 |

About 20 minutes with the waits. A block whose share of groups with a member smeared at about 93 degrees exceeds
20 % while A stays under 3 % names its variable. If A is already smeared, the source is outside the list (the
house): log the clock times and ask the owner what ran.

### Labels (round 2)

| Claim | Label |
| --- | --- |
| PC CPU load did not produce the smear in the sessions where it is recorded | MEASURED |
| What the PC did during 04:25 to 04:53 | cannot be told (records overwritten) |
| Smear does not follow the sensor's y moves; timings equal in n1 and n3 | MEASURED |
| Smears independent, no cycle 8 s to 4 min | MEASURED |
| Direction at least 3 degrees off the sensor's y; deep smears 3 to 5 px | MEASURED (with the fit's control) / ARGUED (lengths) |
| Camera age alone refuted; temperature unknown | MEASURED / UNVERIFIED |
| No persisting difference in the capture sequence | MEASURED |
| y-only smear found nowhere else | MEASURED |
| A mechanical disturbance of unknown source remains | ARGUED |

Round 2 scratch (`C:\strehl-scratch\impl\frame-blur\`: restored-RAW temporaries and per-frame rows) was deleted
at the end. No timings were taken; no capture or library folder was written.

## Round 3: the review's corrections, the onset with an absolute measure, a whole-stack verdict

The independent review ([reviews/frame-blur.md](reviews/frame-blur.md), `impl/review-blur` at 6021fe582, merged
here) changes the subject: the beetle's stacks n2 to n4 are shaken in every frame, not in a fifth of them. This round
measures and designs only. No product code. Scripts `frame-blur/scripts/r3_*.py`; results `frame-blur/results/r3/`;
pictures `frame-blur/crops/r3/`.

### 1. The review's corrections, one line each

| Correction | Answer |
| --- | --- |
| Labels and flags are relative to the group; against n1, 358 of 392 frames of n2 to n4 are softer along y; recall 0.44 | Accepted. This round's direction-free measure agrees: 98 to 100 % of n2 to n4's frames read under n1's own lowest member pair (section 3). |
| False alarms out of sample: 22 of 1 048, up to 12 per thousand; mostly not confirmed by a second measure | Accepted. "No false alarm on 604 unseen frames" held for those four captures only. |
| Equal smear in every member is the beetle's case, not a corner case | Accepted. |
| A retake gains nothing: the better of two whole groups recovers 0.10 / 0.03 of the loss, as a random pick | Accepted. Round 1's retake rules are withdrawn as a recommendation; report only. |
| Round 2's "independent short events at a fixed rate" | Accepted as corrected: a continuous vibration whose strength wanders (time scale below). |
| Round 2's "no y-only smear in 1 064 older frames" | Withdrawn: that used the in-group detector, which cannot see a smear all members share. Replaced by section 3's library result. |
| Records cannot tell the stand from the pinned specimen | Accepted. |
| Round 1's "records do not support the furnace" | Withdrawn by this round's own finding: the calibration survey 5 to 7 min after a furnace run is shaken at the same angle, n1 16 to 20 min after it is still (section 2). Now: cannot be told; the onset fits furnace activity in the preceding minutes. ARGUED. |
| Build first: per-stack verdict with an absolute check | Accepted, with a caveat measured here: the survey as the reference failed on night 3 (it was shaken itself, and its 45-unit step misses most planes; section 3). |

Nothing is contested.

### 2. The onset, the time scale and the load, with an absolute measure

**The measure, W** (`r3_whole.py`): a frame against a reference frame of the same scene at the same focus; on the
16 tiles strongest in the reference (band 0.15 to 0.45 cycles per lattice pixel, one green lattice, no clipped
site), per direction (x, 45, y, 135 degrees) the frame's power over the reference's, median over tiles; W = the
square root of the worst direction's ratio over the best's. 1 when nothing was lost along one direction. It does
not need to know the direction. Which direction was lost and which kept is recorded; a reference that is itself
smeared shows as the frame "losing" the other axis.

**Onset** (`results/r3/exact.txt`, `onset.txt`, `survey-dir.txt`), MEASURED:

- **The calibration survey (04:10:45 to 04:12:07) is shaken.** Against n1 at the same focus (offset 0 to 4 units),
  36 of 37 survey frames read lower along y (W median 0.88, down to 0.43; at exact focus 0.46 to 0.95). The
  two-dimensional fit of round 2 on its main frames (0.6 s, ISO 800, single shots) gives 92 to 104 degrees and 3.0
  to 5.2 px, the beetle stacks' direction and depth; its short bracketed frames fit no smear. Control: single 1 s
  frames of day 2's still series against four-shot members at the same position read 0.966 to 0.996, so a single
  shot against a pixel-shift member does not by itself read as a y loss (`single-vs-four.txt`).
- **n1 (04:21:00 to 04:24:46) is still to its last plane** within its groups (member 2 against member 1, planes 26
  to 31: 0.983 to 0.998). Against a still reference it cannot be checked: the only other frames of the scene at the
  same focus are the shaken survey and n2 to n4.
- **n2 is shaken from its first frame:** 04:27:41, plane 0: W 0.82 to 0.95 against n1, lost along y; plane 1: 0.84
  to 0.91. n3 and n4 likewise from their first group (0.67 to 0.89).
- **The thermostat's reads around them:** running at 04:01:50, 04:03:23 and 04:03:55; held (Heat 15) from 04:05:24;
  idle at 04:14:40 and 04:14:56; then calls of 22 to 30 s, 17 s and 15 s before n2, n3, n4 (round 1). So: shaken
  5 to 7 min after a furnace run of at least 2 min; still 16 to 20 min after it; shaken from 2.5 min after each short
  call to the end of the next stack. Day 2's second settle series also kept a loss of up to 9 % from 13 to 25 min
  after a stop (rig-day2.md), which round 1 underweighted. This fits the furnace's aftermath. It does not prove
  it: the survey also differs in exposure, ISO and kind. ARGUED from MEASURED.

**Time scale of the strength** (`timescale.txt`; A, a frame's y-over-x detail against n1 at the same plane; half the
mean squared difference of A between frames a given lag apart, against half A's variance in the stack):

| Stack | Half variance | Next member (1.5 s / 3.7 s) | 3 members | Next group (7 s / 16 s) | 8 groups (57 s / 127 s) |
| --- | --- | --- | --- | --- | --- |
| n1 (floor) | 0.00002 | 0.00006 | 0.00003 | 0.00005 | 0.00004 |
| n2 (3.2 s) | 0.00181 | 0.00122 | 0.00176 | 0.00195 | 0.00517 |
| n3 (1 s) | 0.00299 | 0.00392 | 0.00459 | 0.00424 | 0.00574 |
| n4 (3.2 s) | 0.00224 | 0.00222 | 0.00339 | 0.00256 | 0.00399 |

Most of the frame-to-frame spread is already there between consecutive members: the strength decorrelates in
under 1.5 s (a fast part, frame to frame). A slower part adds over a minute or two; it cannot be told apart from the
drift of A with the plane (round 2). MEASURED / ARGUED.

**PC load, redone with W** (`whole.txt`, section E), MEASURED:

| Set | PC load (CPU, 1 s before) | W against a reference at the same focus: median (p10) |
| --- | --- | --- |
| Day 1, 3.2 s: B2 / B3 / B4 against B7 (25 %) | 100 / 67 / 45 % | 0.978 (0.967) / 0.984 (0.971) / 0.983 (0.971) |
| Day 1, 1 s: B1 / B5 / B6 against B7 | 100 / 95 / 95 % | 0.964 / 0.968 / 0.973 (a 1 s frame against a 3.2 s one) |
| Night 2 probes against the control's probes 0 to 9 | 60 to 100 % / under 60 % | 0.983 (0.973) / 0.985 (0.974) |

No effect of CPU load on this measure where load is recorded (the largest difference 0.006). The beetle window's
load is not recorded (round 2). On these subjects neither the PC nor the furnace moves W: night 2's furnace phase R
reads 0.983, its N-stack (furnace running) 0.980 against its held twin's 0.986, day 2's furnace stack 0.983 against
the held stack's 0.984. The beetle is the only subject that moves: whatever shook it, the beetle on its pin
responded where the others did not (or the shaking was larger that night). ARGUED.

### 3. A whole-stack verdict that needs no direction

**Which still frames of the same scene a capture has today** (code): the calibration's survey run
(`capture-workspace.rs`: kept as `kept_survey` after a calibration, and deleted at Start, New capture or the next
calibration, so today it is gone by the time a stack runs); guide frames (`guide-frames.rs`: stopped-down single
RAWs before or after a stack, read only behind a default-off switch: a different aperture, so not the same scene's
detail); and any earlier stack of the same plan (a repeat). None is used for a verdict today.

**Controls first** (`whole.txt`, section A), MEASURED:

| Control | W median (p1) |
| --- | --- |
| n1 member 2 against member 1, same plane | 0.988 (0.975) |
| n1 against itself 1 / 2 / 3 / 5 / 10 planes away (9 units a plane) | 0.975 / 0.957 / 0.933 / 0.908 / 0.835 (p1 0.936 / 0.887 / 0.851 / 0.826 / 0.717) |
| Glints: scarab B5, B6 against B7 at the same focus | 0.965, 0.973 (0.938, 0.945) |
| Strong oriented texture: the backlit bar slide against its first stack | 0.971 (0.956) |
| A shaken reference: n1 against the night 3 survey at the same focus | 0.838 (24 frames; lost x every time: the survey lost y) |

- **A focus mismatch reads as smear.** One plane (9 units, a fifteenth of the sharp depth) costs 0.01; three planes
  cost as much as the beetle's shaking. The reference must sit within a few units of the plane: the night 3 survey's
  45-unit step put a frame within 2 units of only every fifth plane.
- **A shaken reference makes a still stack read shaken.** Against the survey, n1 read 0.838 and n2 to n4 0.879 to
  0.916: the verdict would have called all four stacks shaken, and n1 the worst.
- Glints and oriented texture stay inside the still range when the focus matches.

**The verdict on stacks known still and known shaken** (reference at the same focus, offset 0 to 2 units):

| Stack | Reference | W median (p10) | Frames under 0.975 |
| --- | --- | --- | --- |
| n1 members 2 to 4 | n1 member 1 | 0.990 (0.982) | 0.00 |
| day 2 held / furnace | day 2 dense run 2 | 0.984 (0.975) / 0.983 (0.967) | - |
| N-stack-2 members (held half) / N-stack (furnace from plane 1) | N-stack-2 member 1 | 0.986 / 0.980 | - |
| B2, B3, B4 (3.2 s) / B1, B5, B6 (1 s) | B7 | 0.978 to 0.984 / 0.964 to 0.973 | - |
| frontier product | B7 | 0.969 (0.947) | - |
| n2 / n3 / n4 (shaken) | n1 member 1 | 0.909 (0.854) / 0.885 (0.772) / 0.912 (0.864) | 0.99 / 1.00 / 0.98 |

With a still reference at the same focus, a stack median under 0.95 separates the known shaken stacks (0.885 to
0.912) from every known or presumed still one (0.964 to 0.990), with no false alarm on ten still stacks (n1, held,
N-stack-2, B1 to B6, the product). Day 2's furnace stack and night 2's N-stack are not caught (0.983,
0.980): the furnace stack's loss was small and nearly the same in every direction (round 1), which this measure
cannot see by construction. MEASURED.

**The owner's library** (read only; 8 frames of each stack against the nearest-focus frame of an earlier stack of
the same subject chosen from the manifests' focus ranges and dates; `lib-pairs.json`, `whole.txt` section F):

| Stack | Against | W median (p10) | Lost along | Focus offset |
| --- | --- | --- | --- | --- |
| stack-1794689780304-11226 | -1794689213508 (10 min before) | 0.957 (0.920) | x 4, y 2 | 0 |
| stack-1794786793543-11226 | -1794785495615 (22 min before) | **0.930 (0.879)** | y 5 of 8 | 0 |
| stack-1795478933629-8651 | -1795476520452 (40 min before) | 0.964 (0.942) | y 7 of 8 | 6 |
| stack-1795640925619-14989 (slide) | -1795638138175 | 0.971 (0.958) | mixed | 3 |
| stack-1795947971615-23060 | -1795860804269 (a day before) | 0.977 (0.934) | y 5 of 8 | 0 |
| stack-1796555766941-2293 | -1796516720085 (11 h before) | 0.984 (0.979) | mixed | 0 |
| stack-1796648455445-2293 (butterfly) | -1796590004308 (16 h before) | **0.873 (0.745)** | mixed | 2 |
| three further pairs | | no verdict (too few witness tiles without clipping) | | |

Two of eight judged pairs differ beyond the still range: the 2026-11-15 stack (y) and the 2026-12-07 butterfly
(no fixed axis; its reference is from another day with a re-planned range, so a re-mounted or turned subject reads
the same way). Which stack of a pair moved cannot be told. No stack in the library has a still reference of its own
at matching focus. MEASURED (W) / UNVERIFIED (which moved).

### 4. Design on paper: a report-only verdict during capture

- **Where:** `follow`'s `check_plane` (crates/strehl-cli/src/follow-cmd.rs), per plane as it arrives, on the frames
  it has already decoded. Reference: the still frame of the same scene nearest in focus, used only within 2 focus
  units (section 3: further away, focus reads as smear). Sources in order: an earlier stack of the same plan in the
  same session; the calibration survey, kept through the capture instead of deleted at Start, its step a whole
  multiple of the stack's so that positions coincide (on night 3 they did: 45 = 5 x 9). Planes without a reference
  within 2 units get no line.
- **Cost per plane:** member 1 only (the verdict is about the stack, not a member): its 16 witness tiles (chosen
  once on the reference, which is decoded once per session and kept as 16 tiles of 256 x 256) and 16 FFTs of 256 x
  256 on a frame already in memory; the in-group line of round 1 adds 48 more. DERIVED; not timed.
- **The words, per stack, at the end:**
  - "This stack and the calibration's frames disagree along one direction: 0.91 of the detail along y against the
    other directions, at 6 matching planes. Still stacks read 0.96 or more. One of the two was shaken. Re-shoot
    when the house is quiet."
  - When the in-group line also fires: "... and within the stack's own groups, 29 of 32 have a frame worse along
    the same direction."
- **What it must not do yet:** no retake, no frame or plane left out, no change to the render, no refusal to start or
  finish, no claim of which of the two was shaken, no verdict below 4 matching planes or when the reference itself is
  in doubt (two references disagreeing with each other). It needs, before any of that, a rig session that shows a
  retake comes back better on a shaken stand (the review: it did not, 0.10 / 0.03).

### 5. Pictures for the owner

- [crops/r3/raw-frames.png](frame-blur/crops/r3/raw-frames.png): A = n1 plane 16 member 1
  (`frame-000065`), B = n3 plane 16 member 1 (`frame-000069`; in-group score 0.931, W against A 0.871, lost along
  y). The RAW's full-resolution green (red and blue sites filled from their green neighbours), no demosaic, no
  sharpening, 384 x 384 native. Place by rule on A only: of the tiles in focus at that plane, the one with the most
  detail along y; A's origin (y 4160, x 7744), B's (y 4164, x 7742), its integer shift (-4, +2). One transform:
  linear over A's 99.5th percentile (1 042.5 DN), clipped, the sRGB curve.
- [crops/r3/finished.png](frame-blur/crops/r3/finished.png): C = n1's finished picture, D = n3's, the linear masters
  `f1d03264...` and `3160f0d9...` rendered again here under the desktop's default four-shot settings
  (`results/r3/r3-render.log`, capture unchanged). The build is this lane's (`0acad6d476e5`); the installed
  desktop was not run (the owner's install is not touched); its engine is the integration candidate 2 (9796d168d),
  and `git diff --stat 9796d168d 91344ff1d` over the engine crates is empty, so the masters are what the installed
  engine renders with these settings. VERIFIED (diff) / ARGUED (that the desktop passed these settings). Place:
  round 1's rule place, origin (y 4160, x 7232), D at (-4, +2). One transform: linear RGB over C's 99.9th-percentile
  luma (0.0746), clipped, the sRGB curve.

### Labels (round 3)

| Claim | Label |
| --- | --- |
| The night 3 survey is shaken along about 93 to 104 degrees, 3 to 5 px | MEASURED (with the single-shot control) |
| n1 still within its groups to its last plane; n2 shaken from its first frame | MEASURED |
| The onset fits the furnace's aftermath | ARGUED |
| The strength decorrelates within 1.5 s; a slower part not separable from the plane | MEASURED / ARGUED |
| CPU load does not move W | MEASURED |
| A focus mismatch of 3 planes reads like the beetle's shaking; a shaken reference inverts the verdict | MEASURED |
| Stack median W under 0.95 separates 3 shaken from 10 still stacks, at matching focus; the furnace stacks not caught | MEASURED |
| Two of eight library pairs differ; which moved unknown | MEASURED / UNVERIFIED |
| The finished masters equal the installed engine's | VERIFIED (diff) / ARGUED (settings) |

Round 3 scratch (`C:\strehl-scratch\impl\frame-blur\`: restored-RAW temporaries, per-frame rows, two masters) was
deleted at the end. The owner's library was only read. No timings.

## Round 4: the decay, a verdict without a reference, a live-view stillness recorder, two designs

Scripts and paper only. Scripts `frame-blur/scripts/r4_*.py` and `stillness_recorder.py`; results
`frame-blur/results/r4/`.

**A correction first.** Night 3's first-half stacks (N3-2b, N3-4, N3-5, round 2's "0 of 480") had the beetle out of
focus: their witness tiles stand only 6 times over the tile floor (in-focus stacks: 74 to 694). Their verdicts
mean nothing; that figure is withdrawn. The subject was the beetle all night (rig-night3.md: "a different specimen
is on the stage, not the scarab"). Day 2 and night 2 had the scarab.

### 1. The decay curve

Furnace stops from every thermostat log on disk (`rig\caps\night-2026-12-11-thermostat.jsonl`,
`rig-day2\s\thermostat.jsonl`, `rig-night3\s\thermostat.jsonl` and `series.jsonl`, 936 reads; a stop is placed
between the last "running" read and the next idle read or hold). W is round 3's absolute measure against a still
reference at the same focus; where there is none, the in-group share of flagged members (rule 2). The scarab series
are `r4_decay.py` (`results/r4/decay.txt`).

| Subject, capture | Time | Minutes since the furnace last stopped | Measure | Reads |
| --- | --- | --- | --- | --- |
| Beetle, survey (0.6 s single) | 04:10:45-04:12:07 | 5.3 to 8.2 (run of at least 2 min, read 04:01:50 to 04:03:55; held 04:05:24) | W against n1 | 0.88 median (0.43 to 0.97), lost along y |
| Beetle, n1 (1 s) | 04:21:00-04:24:46 | 15.6 to 19.4 | in-group share; W of its members against member 1 | 0.000; 0.990 |
| Beetle, n2 (3.2 s) | 04:27:41-04:35:51 | 2.3 to 10.5 after a call of 22 to 30 s | W against n1 | 0.909 (p10 0.854) |
| Beetle, n3 (1 s) | 04:38:19-04:42:15 | 2.1 to 6.0 after a call of 17 s | W against n1 | 0.885 (p10 0.772) |
| Beetle, n4 (3.2 s) | 04:44:44-04:53:24 | 2.1 to 10.8 after a call of 15 s | W against n1 | 0.912 (p10 0.864) |
| Beetle, N3-2b / N3-4 / N3-5 | 23:49 / 23:52-23:58 / 00:16:43-00:17:31 | at least 28 / at least 31 / 10.4 to 11.2 | none: out of focus | - |
| Scarab, day 2 dense run 2 | 11:46-11:51 | 22 to 33 | in-group share | 0.000 |
| Scarab, day 2 a1 (1 s singles) | 12:03:15-12:38 | running 5 min, then 0 to 30 | W against its own still frames | running 0.926 (down to 0.40); 0-1 min 0.959; from 1 min 0.984 to 0.991 |
| Scarab, day 2 held stack | 12:38:31-12:41:02 | 30 to 33 | W against dense | 0.984 |
| Scarab, day 2 furnace stack | 12:41:14-12:43:44 | running | W against dense | 0.983 |
| Scarab, day 2 a2 | 13:08:13-13:43 | running 5 min, then 0 to 30 | W against its own still frames | running 0.860; 0-1 min 0.982; from 1 min 0.979 to 0.993 |
| Scarab, night 2 control probes | 00:54-01:24 | more than 60 (no run in the log since 23:54) | W against probes 0-9 | 0.986 |
| Scarab, night 2 probes H1 / R / H2 | 01:24-01:54 | more than 90 / running / 0 to 15 | W against the control | 0.982 / 0.985 / 0.980 to 0.984 per bin |
| Scarab, night 2 N-stack | 01:56-02:01 | running | W against N-stack-2 | 0.980 |

- **What settle would have been enough.** Scarab: about a minute (W back within 0.01 of its still frames from the
  first or second minute after the stop in both day 2 series; at 56 500 on night 2 not even the running furnace
  moved W). Today's 120 s settle was enough for it. Beetle: more than 8 minutes after a run of minutes (the survey)
  and not more than 15.6 (n1); after the short calls, more than 10.8 minutes (n4's last frame is shaken). No settle
  under about 16 minutes is shown enough for the beetle. MEASURED (W) / ARGUED (that the stops caused it).
- **Does the scarab decay faster?** Yes on these records, by about a factor of ten: within 1 to 2 minutes against
  more than 8 to 11. The comparison is across subjects, positions, magnifications and furnace runs; whether the
  burner stopped at each hold (Heat 15) within seconds is not recorded. ARGUED from MEASURED. It fits the root's
  guess (a large pinned specimen rocking in moving air for many minutes) and does not prove it.

### 2. A whole-stack verdict without a reference

`r4_share.py` (`results/r4/share.txt`): the in-group detector of round 1 (rule 2, unchanged) on every base
four-shot group at hand, the share of members flagged per stack and the largest share in any eight consecutive
planes. Twelve groups of each library four-shot stack were measured for it (read only;
`results/r4/rows-r4lib-slim.jsonl.gz`).

| Stacks | Kind | Share flagged | Largest 8-plane share |
| --- | --- | --- | --- |
| n2 / n3 / n4 | shaken (beetle) | 0.375 / 0.500 / 0.341 | 0.469 / 0.562 / 0.438 |
| n1 | still (beetle) | 0.000 | 0.000 |
| held, dense, product, B1 to B5, B7 | still (scarab) | 0.000 each | 0.000 |
| B6 | still (scarab, glints) | 0.016 | 0.062 |
| N-stack-2 | held, furnace from plane 26 | 0.016 | 0.062 |
| day 2 furnace stack | furnace running | 0.025 | 0.062 |
| N-stack | furnace running | 0.065 | 0.219 |
| 11 library stacks, 9 to 12 groups each; 4 library stacks, 16 planes each | unknown | 0.000 to 0.028 | 0.000 to 0.031 |
| slides | still | 0.000 | 0.000 |

- **A verdict:** "shaken" when the share is 0.10 or more over at least eight planes. It separates the three shaken
  stacks (0.34 to 0.50) from every still or presumed still stack (at most 0.028), and it survives a shaken survey and
  a focus gap because it needs neither. The review's out-of-sample rate (up to 12 per thousand members) puts a still
  stack's share near 0.012. MEASURED.
- **What it cannot see:** a vibration that is the same in every member. It reads the vibration's change from
  member to member. A 3.2 s exposure averages more of it: n2 and n4 (3.2 s) read 0.34 to 0.38 against n3's 0.50 at
  1 s. A steady vibration reads nothing: night 2's running furnace R gave 0 of 20; day 2's a1 in the furnace's last
  minutes was shaken in every frame alike. So it says "shaken" when it fires and "not shown shaken" when it does not.
  The two library stacks round 3 found differing from their partners read 0.000 here: the reference-free share cannot
  say whether they were shaken steadily, re-framed, or neither.
- **How many planes it needs** (binomial; still 0.012 a member, shaken 0.15 a member, the low end of the review's
  absolute counts): 4 planes: 3 flags, false alarm 0.001, miss 0.56; 8 planes: 3 flags, false alarm 0.007, miss
  0.12; 16 planes: 4 flags, false alarm 0.007, miss 0.009. At the beetle's rate (0.30 or more), 8 planes miss 0.001.
  So 8 planes to speak about a stack shaken like n2 to n4, 16 for a milder one. DERIVED.

### 3. A stillness recorder for live view (for the rig lane)

[frame-blur/scripts/stillness_recorder.py](frame-blur/scripts/stillness_recorder.py). The 2026-11-25 sway study's
estimator lives in the product (`crates/strehl-ui/src/capture-stillness.rs`: the whole frame registered with a gain
and an offset, frames whose quarters disagree left out, movement over spans of 0.2 to 8 s, drift apart, live pixels
to sensor pixels by `sensor_px_per_live_px`); its own scripts are no longer on disk. The recorder follows it in
Python and adds the direction and a spectrum.

**How to run it** (the rig lane; the host's URL and a file holding the pairing key are its own):

```
python stillness_recorder.py live --url http://<host>:<port> --key-file <key file> --seconds 20 \
    --save <folder> --out <result.json>
```

- It refuses while the host is busy or not editable. It sets the camera's largest magnifier at the frame's centre
  (or `--ratio`, `--x`, `--y`), waits until the state reports it, records live frames for the given seconds, and
  puts the magnifier back. `--observe-only` records without touching the magnifier. It never powers, holds, focuses
  or shoots.
- It prints one line, for example "MOVING: 1.00 px rms along 93 deg (90 = sensor y), 0.01 across; x 0.05 / y 1.00
  rms; peak 6.0 Hz; moves ... px over 0.2 ... 8.0 s; drift ... px a minute", and writes the full result (rms and
  peak-to-peak along x and y, direction, rms along and across it, movement over each span, drift, the spectrum along
  the direction up to half the frame rate). `--save` keeps the frames as `still-<seconds>.jpg` with `still.json`, the
  layout the product's ignored test `stillness_on_the_rigs_frames` reads (`STREHL_RIG_STILL`), so the product's own
  estimator can judge the same frames.
- `python stillness_recorder.py frames <folder>` judges saved frames again.
- Suggested use in the rig protocol: 20 s before and after each block, and before each stack.

**Tested without a camera** (`r4_recorder_test.py`, `results/r4/recorder-test.txt`), MEASURED:

| Synthetic live view (a real n1 frame, 9.3x scale, JPEG 85, flicker +-5 %, 15 frames a second, 20 s) | Read |
| --- | --- |
| Still | 0.00 px rms; "still" |
| Vibration along 93 degrees, 9 Hz, wandering amplitude, rms 1.00 RAW px | 1.00 px along 93 degrees; "moving"; peak at 6.0 Hz (9 Hz folded by the 15 Hz frame rate) |
| The same at rms 0.30 px | 0.29 px along 94 degrees; "moving" |
| Drift 1 px a minute with 0.05 px jitter | drift 0.94 px a minute; 0.05 px rms; "still" |
| The live path against a loopback mock of the host's API (state, magnify, preview), the 1.00 px vibration | exit 0; 0.89 px along 93 degrees; it sent magnify 93 and then magnify 10, the magnifier ended where it was |

The first version used phase correlation's parabola alone for the sub-pixel shift and read 0.30 px as 0.22 and 1 px a
minute as 0.46; it now refines by Gauss-Newton (with a gain and an offset), which fixed both.

**What cannot be tested without the camera:**

- whether live view shows the beetle's vibration at all, and at what scale against the RAWs (the slide study: live
  view read vertical motion about twice the frozen RAWs, cause not established);
- the real frame rate, the latency of the host's preview, and what a vibration faster than half the frame rate looks
  like (it folds: the synthetic 9 Hz read as 6 Hz);
- the smoothing inside each live frame's own exposure, which lowers what live view can see of a fast vibration;
- the camera's magnifier near the frame's edges (it clamps the centre) and the real JPEG quality;
- the "still" limits (0.15 px rms, 0.25 px within 1 s), which are this script's guesses from the slide's RAWs.

### 4. Two behaviours, on paper

**(a) A hold not released between stacks that follow each other.**

- *Today* (code): every capture releases its holds at its end (`hold.rs`, `release_where(Ended::CaptureEnd)`); the
  next capture applies them again and waits the hold's `settle_s` (120 s for the owner's Heating). Standing holds
  exist (`Holds::stand`, for a calibration or a measure): a capture adopts one with its settle already served, and
  `release_standing` releases them when the Capture step is left. Each hold has a cap (`max_minutes`, 90 for
  Heating) that releases it whatever happens.
- *Change:* at a capture's end its holds become standing holds instead of being released. They are released by the
  existing ways: leaving the Capture step, the existing Release button (the path by hand), or the hold's own cap. A
  stack started meanwhile adopts them, settle served. No new setting: the cap already bounds how long a hold may
  stand. Generic: it applies to any hold of any kind (command, outlet, ask). The notice while standing: "Heating is
  still held (since 04:18, 25 of 90 min). Release it when you are done."
- *Night 3:* the hold would have stood from 04:18:48 to about 04:54, 36 minutes, under its 90 minute cap; the three
  calls between stacks (22 to 30 s, 17 s, 15 s) would not have happened; n2 to n4 would each have started about 127 s
  sooner (6.4 min in all). If the furnace's aftermath shook the beetle, n2 to n4 would have run 23 to 48 minutes
  after the last run, later than n1 was: probably still. ARGUED. Cost: the house held at Heat 15 for 36 minutes
  (day 2: the room fell 1 to 1.5 C in 25 to 55 min of holding).

**(b) Wait until the scene is measured still, with a cap and a notice, instead of a fixed settle.**

- *Today* (code): the hold's settle is a fixed `settle_s`; the camera's warm-up waits on a law of the camera's
  power-on time until its predicted drift is under 0.2 px a minute, at most 20 minutes (`program.warm_up`, mode
  `rate`, `max_wait_min`), with the notice "Warming the camera · drift under 0.2 px/min · about N min"; the live-view
  stillness check (`capture-stillness.rs`) runs only when the owner asks, in the desktop.
- *Change:* after the fixed settle (now the shortest wait), the capture runs the stillness check on live view, at the
  magnifier, every 20 s, and starts the first exposure when two checks in a row read still. The longest wait is the
  warm-up's existing `max_wait_min`, reused: no new setting. The notice: "Waiting for the picture to keep still:
  0.6 px within a second (limit 0.25), 3 of 20 min." At the cap: "The picture did not keep still within 20 min;
  starting anyway. Expect it softer along y." By hand: a "Start now" button on the notice skips it. The
  calibration waits the same way before its survey. It costs no shutter: live view only.
- *Night 3, if live view sees this vibration* (UNVERIFIED: the first thing the rig must show): the survey would have
  waited from 04:09 until still, somewhere between 04:13 and 04:21 (up to about 8 minutes). n2 to n4, after their
  short calls, were shaken for at least 11 minutes; each would have waited to its cap or until still: 30 to 60
  minutes more in all, or "starting anyway" three times. With (a) in place they would not have had the calls, and the
  wait would likely have passed at once. If live view does not see it, (b) waits for nothing and (a) alone remains.

**What to build first:** (a), with the reference-free verdict per stack in the report (section 2). Then (b) once the
rig shows that live view reads the beetle's shaking.

### Labels (round 4)

| Claim | Label |
| --- | --- |
| Night 3's first-half verdicts mean nothing (out of focus) | MEASURED (witness strength 6) |
| Scarab back to its still range within 1 to 2 min of a stop; beetle shaken 5 to 11 min after, still at 15.6 to 19.4 | MEASURED |
| The scarab decays about ten times faster; the furnace's aftermath shakes the beetle | ARGUED |
| Reference-free share separates 3 shaken (0.34 to 0.50) from all still stacks (at most 0.028) | MEASURED |
| 8 planes enough at the beetle's rate, 16 for a milder one | DERIVED |
| The recorder reads planted motion within 0.01 px and 1 degree; its live path works against a mock | MEASURED |
| Live view shows the beetle's vibration | UNVERIFIED |
| (a) would have spared the three calls and 6.4 min of settles on night 3 | DERIVED / ARGUED (that n2 to n4 would be still) |

Round 4 scratch (`C:\strehl-scratch\impl\frame-blur\`: restored-RAW temporaries, synthetic live view, rows) was
deleted at the end. Only the owner's library was read. No timings.

## Round 5: "moved while shooting", built behind a switch that is off

The review's second pass (`impl/review-blur` at cd8d254b3, merged) is accepted in full. Two corrections to round 4:

- **The furnace times are inferred.** The thermostat was not read during any hold or stack. "Minutes since the
  furnace stopped" in round 4's table means "since the hold set the target to 15"; the "calls" of 15 to 30 s are the
  gaps between a release and the next hold, not burner or blower times. One still window (n1) among five is not a
  decay time; it is also the only window with no call before it, which chance would give 1 time in 5. Withdrawn:
  "no settle under about 16 minutes is shown enough" as a decay figure.
- **The scarab does not come back in 1 to 2 minutes.** Its medians do, but most of its frames stay under the still
  floor for 30 minutes (decay.txt), and rig-day2's own measure put it within 2 % only after 18 to 28 minutes. The
  honest reading: the scarab's loss after a stop is shallow and long, the beetle's deep. Withdrawn: "about ten times
  faster".

### What was built

Commit `466f6049a` (code), on `impl/frame-blur`. No default changed.

| File | What |
| --- | --- |
| `crates/strehl-cli/src/follow-smear.rs` (new) | The switch `STREHL_FOLLOW_SMEAR` (`on`; unset, empty or `off` is off; anything else an error). `measure(&[&Frame])` -> `Option<GroupSmear>`: the lane's rule 2 on the decoded members, read in place from their mosaics (no copy, no file). `stack_words(judged, flagged)` and `stack_line(lines)`: the stack's line. |
| `crates/strehl-cli/src/follow-smear-tests.rs` (new) | Seven tests (below). |
| `crates/strehl-cli/src/follow-cmd.rs` | `check_plane` takes the switch; with it on, for a base four-shot group, after the group check, on the four frames it already decoded: `smear` and `smear_seconds` in the plane's journal line. `run` reads the switch once, says so in its header, and prints the stack's `moved` line at the end (or "nothing to report", which never claims stillness). |
| `crates/strehl-cli/src/lib.rs` | `pub mod follow_smear`. |
| `crates/strehl-ui/src/capture-follow.rs` | `Progress::smear` (each plane's four-shot group as last checked: flagged or not) and `Progress::smear_words()`; the checker's command passes `STREHL_FOLLOW_SMEAR` on when the desktop itself was started with it (the desktop strips every other `STREHL_*` from its checker, as before). One new test. |
| `crates/strehl-ui/src/activity.rs` | The Checks activity's finished summary adds the line after the existing words, separated by " · ", as the retake counts are. |

**Where it runs.** In the capture checker (`strehl follow`), the desktop's child process at below-normal priority on the
PC, in its per-plane check, on the four frames that check has just decoded for the group check. Nothing is added to
the camera host, the receiver, the transfer or any render; no file is read or written beyond the checker's own plane
journal line. Its tiles run on the checker's rayon pool. One-shot planes and highlight groups are not measured.

**The record.** Per plane, in the checker's journal (the desktop's Checks read it): `"smear": {"flagged": bool,
"tiles": n, "members": [{"score", "anisotropy", "axis", "flagged"} x 4]}` or `{"verdict": "no witness"}`, and
`"smear_seconds"`. At the end, in the checker's log, one line, and the same words in the desktop's Checks summary:

> Moved while shooting: 29 of 32 planes have a frame smeared along one direction. Fine detail is likely reduced.

It speaks only when at least 16 four-shot planes were judged and at least half have a flagged member (the review's
threshold: the beetle's shaken stacks 0.79 to 1.00, every other stack at most 0.17). It names no cause, gives no
advice, says nothing about a single frame and never says a stack was still. With fewer than 16 judged planes it says
nothing.

### Tests and checks (MEASURED; logs in `frame-blur/results/r5/`)

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-cli --lib -- follow_smear` | 7 passed, exit 0, "Compiling strehl-cli": a still group flags no member (scores over 0.97); one member smeared 4 lattice px along y is flagged, along y, and no other; every member smeared alike flags nothing (the blind spot, asserted); glints (a clipped spot in every member, another in one member only) leave their tiles out and flag nothing; a flat field gives no verdict; the stack rule (15 planes never, 16 with 7 flagged never, 32 with 27 the exact words; one-shot planes and planes without a verdict not counted); the switch parses |
| `cargo test --locked -p strehl-cli --lib` | 632 passed, 13 failed, 30 ignored, exit 101. The 13 are the base's known failures (research controls under `merge_cmd` that need files not in a worktree; integration.md lists the same 13); none is in the follower |
| `cargo test --locked -p strehl-ui` | 1 824 passed, 58 ignored, exit 0, "Compiling strehl-ui" (with the new test) |
| `cargo test --locked -p strehl-capture` / `--no-default-features` | 242 passed each, exit 0 (not touched) |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 |
| `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | exit 101 on the base's own lints (`image_out.rs`, `merge_cmd.rs`, `measured-assembly.rs`, the experiments' sources); none in `follow-smear.rs` or `follow-cmd.rs` |
| `cargo fmt -- --check`, the touched files | clean (`follow-smear.rs`, its tests, `follow-cmd.rs`, `capture-follow.rs`, `activity.rs`); the crates' other files carry the base's formatting drift, left alone |

**Build cited.** `cargo build --release --locked -p strehl-cli --bin strehl` at `466f6049a`, exit 0, "Compiling
strehl-cli"; `strehl 0.1.0-alpha.6 (466f6049a179)`, SHA-256 `c3977674...`. Base for the off check: the round 1 build
`0acad6d476e5` (`68c44a09...`), whose engine crates equal the integration candidate's.

### Replay through the checker (`r5_replay.py`; `strehl follow <capture>`, switch on, a fresh private cache each)

| Stack | Kind | Judged four-shot planes | With a flagged member | Line |
| --- | --- | --- | --- | --- |
| n2 | beetle, shaken | 32 | 29 (0.91) | **speaks:** "29 of 32" |
| n3 | beetle, shaken | 32 | 32 (1.00) | **speaks:** "32 of 32" |
| n4 | beetle, shaken | 32 | 25 (0.78) | **speaks:** "25 of 32" |
| n1 | beetle, still | 32 | 0 | silent |
| day 2 held / dense run 2 | scarab, still | 20 / 38 | 0 / 0 | silent |
| frontier product | still (with 26 highlight groups, not measured) | 52 | 0 | silent |
| B1 / B5 | scarab, still (B5 glints) | 32 / 32 | 0 / 0 | silent |
| B7 | scarab, still | 15 | 0 | silent (under 16 planes) |
| N-stack-2 | held, furnace from plane 26 | 46 | 1 (0.02) | silent |
| day 2 g stack | unknown | 20 | 3 (0.15) | silent |
| day 2 furnace / N-stack | furnace running | 20 / 46 | 1 (0.05) / 9 (0.20) | silent: a shake alike in every frame is not seen |

Every replay exit 0 and every capture folder's listing unchanged. The counts equal the lane's Python rule on the same
stacks (29, 32, 25 shaken groups, round 1's `retake.txt`); member by member the Rust scores differ from the Python
ones by at most 0.017 (median 0.0004) and give the same flag on 677 of 680 members (`parity.txt`). MEASURED.

- **An input that makes it speak wrongly** (ARGUED, not shown on disk): a subject whose four pixel-shift members differ
  along one axis for a reason other than shaking, in more than half the planes: fine periodic structure along an axis
  (a grating, woven cloth, the slide's bars) that the four sampling positions render differently, or a subject that
  itself moves between members (a live or swaying specimen). The g stack and the N-stack show the beginning of it (3
  of 20, 9 of 46 groups flagged, not confirmed by the review's second measure).
- **An input that makes it miss** (MEASURED): a shake alike in every member, steady through each group: the furnace
  stacks above (1 of 20, 9 of 46), and the synthetic test "every member smeared alike".

### Off is nothing (MEASURED, `results/r5/off-compare.txt`)

n3 replayed with the switch unset, by the base build and by this build:

- the plane journal: 33 lines each, equal line by line once the three timing fields every run writes (`seconds`,
  `align_seconds`, `survey_seconds`) are masked; the same field names on every line; no `smear` field;
- every other file the checker wrote in its cache (36: group journal, edge journal, survey files): name, size and
  SHA-256 identical;
- the checker's output: identical apart from the scratch folder's name in its journal path and the timings;
- the desktop: no `smear` field reaches `Progress`, so `smear_words` is `None` and the summary is unchanged (the new
  UI test asserts it).

The raw journals are not byte-identical, because each run writes its own check times; nothing else differs.

### Cost (rule 51's figure for a later default; the default is not changed)

`timing.py` waited until no quiet flag, no `Wow.exe` and the PC's CPU load under 15 % three times in a row (2.8 to
5.2 % before, 2.6 to 5.6 % after; the owner's idle Strehl windows were the only Strehl processes), then replayed n3
with the switch on and `RAYON_NUM_THREADS=1`, so each plane's `smear_seconds` is one core's time
(`results/r5/timing.json`):

| | Per four-shot plane |
| --- | --- |
| The measure, one core | median **1 707 ms**, p90 2 175 ms (1 293 to 2 950) |
| The whole plane check, one core, measure included | median 4 944 ms (the measure is 35 % of it) |
| The measure on the checker's default pool (the replays above, a loaded PC) | 89 to 173 ms of wall time |

Who pays: the capture checker's process on the PC, below normal priority, in the time between planes (a 1 s plane
arrives about every 7 s). Not the camera host, the receiver, the transfer or a render. It is not cheap: most of it
is the FFT of all 160 tiles of member 1 to rank the witness tiles. Before any default: rank them by a cheap
gradient energy (the four members' 16 witness tiles then need 64 FFTs instead of 208), and use a real-input FFT;
the lane's round 1 found the cheap ranking gives the same verdicts. ARGUED; not built.

### Acceptance (the root's round 5 list)

| Item | Result |
| --- | --- |
| 1. On the follower's per-plane path, on frames it already decodes; off the capture's critical path; no extra file read | pass |
| 1. Per-group flag kept in the capture's record as each plane arrives; the verdict once, at the end | pass (the checker's plane journal; the `moved` line at the end) |
| 1. One-shot planes say nothing; fewer than 16 planes nothing | pass (tests; B7 at 15 planes silent) |
| 2. One line in the desktop's Checks summary and in the record, plain words, no cause, no unsupported advice, no stillness claim | pass |
| 2. No new setting where an existing one does it | pass (an experiment switch only, as every lane's) |
| 3. Off is nothing, shown on a replayed capture | pass, with the timing fields masked (they differ between any two runs) |
| 4. Synthetic tests: still, one member smeared, all alike, glints | pass (7 tests) |
| 4. Replay: the four beetle stacks and at least six still stacks through the follower | pass (n2 to n4 speak; n1 and ten others silent) |
| 4. An input that makes it speak wrongly, one that makes it miss | named (the first ARGUED, the second MEASURED) |
| 5. Cost per plane in CPU ms on a quiet machine, the thread that pays, the load | pass: 1 707 ms median on one core |
| 6. Host tests in both configurations, desktop tests, clippy and fmt on the crates touched | host and desktop pass; clippy and fmt pass on the touched files and on strehl-ui; strehl-cli's own base lints and 13 base test failures remain |

### Labels (round 5)

| Claim | Label |
| --- | --- |
| n2 to n4 speak (29, 32, 25 of 32); n1 and ten other stacks are silent | MEASURED |
| Rust equals the lane's Python rule (counts equal; 677 of 680 member flags) | MEASURED |
| Off leaves the checker's record and cache unchanged apart from timings | MEASURED |
| 1.7 s of one core per plane | MEASURED |
| A cheaper witness ranking would cut it about three times | ARGUED |
| Periodic structure or a moving subject could make it speak wrongly | ARGUED |

Round 5 scratch (`C:\strehl-scratch\impl\frame-blur\`: the two binaries, replay caches, logs) was deleted at the end.
The worktree's `target` folder is left for the root.

## Round 6: the measure's cost cut, same flags; the three members; compatibility

Code `340f87a05` (the cut and the tests) and `3299aa3cb` (a lint in a test); results `frame-blur/results/r6/`.

### 1. Where round 5's time went, and the cut

`where_the_time_goes` (an ignored test, release build, one core, the PC at 30 to 35 % CPU from another lane;
`results/r6/bench.txt`), per 256 x 256 tile:

| Part | Round 5 | Round 6 |
| --- | --- | --- |
| Reading the lattice | 0.051 ms | |
| Mean and window | 0.008 ms | |
| Row transforms (256) | 0.362 ms | |
| Column transforms (256, read 256 samples apart) | **6.308 ms** | |
| Sector sums over every cell | 0.072 ms | |
| Allocation | 0.007 ms | |
| Whole tile | 6.817 ms | **0.382 ms** |
| The clip test (witness candidates only) | 0.029 ms | 0.029 ms |

So 93 % was the column pass: each column transform read and wrote samples 2 KiB apart in a 1 MiB buffer, missing
the cache on every butterfly. Not the tile preparation, not allocation, not threads. MEASURED.

**The cut** (`follow-smear.rs`, `sectors`): the windowed tile is real, so its spectrum is Hermitian and every
sector (an angle modulo 180 degrees and a radius) holds each frequency with its mirror. Two rows go through one
complex transform and are separated; only the 129 columns `0..=T/2` are transformed, each gathered contiguous; only
their cells inside the band are read (the inner columns counted twice); twiddles are tabled once per stage and
contiguous, so the butterflies vectorise; the buffers live per thread and are reused. The selection of witness tiles,
the rule and the thresholds are unchanged. A test holds every tile's four sums to the plain full transform's within
1e-9 relative (`the_fast_spectrum_equals_the_plain_one`). The registration and focus figures of `check_plane` were
not reused: they are 64 px block sums and witness pairs, not the 256 px band power the witness tiles are chosen by,
and reusing them would change the flags.

**Per plane, one core** (the replay of n3, RAYON_NUM_THREADS=1, the PC at 7 to 8 % before the run): the measure
**85 ms median, 88 ms p90**, against 1 707 ms in round 5: under the 200 ms target. On the checker's default workers
it is 11 ms of wall time a plane (round 5: 72 to 173 ms). The work left is 208 tile spectra a group (160 to rank member
1's tiles, 16 for each other member) at 0.38 ms each: ranking on all 160 is what keeps the flags identical; a cheaper
ranking would cut it to about 64 tiles but was not used because the flags must not change. MEASURED.

**The flags did not change** (`results/r6/flags6.txt`): the fourteen stacks replayed again through the checker with
this build give the same verdicts (n2 29 of 32, n3 32 of 32, n4 25 of 32 speak; the eleven others silent), the same
witness tile counts, and the same flag on 1 812 of 1 812 members; every score and anisotropy equal to the four
decimals the journal keeps. Every capture folder unchanged. MEASURED.

### 2. The three members where Rust and the lane's Python rule differ

n3 plane 11 `frame-000046` (Python score 0.9394, Rust 0.9409), n3 plane 14 `frame-000059` (0.9387, 0.9413) and the
day 2 furnace stack's plane 1 `frame-000002` (0.9366, 0.9411). All three sit within 0.0034 of the 0.94 threshold;
the two scores differ by 0.0015 to 0.0045. The cause is the input, not the rule: Python read rawpy's visible area
(9 564 x 6 376 sites from the corner, black 512 per channel), the product reads its decoder's active area (9 504 sites
wide, `sensor_width`), so the 256 px grid falls on other pixels, and the witness ranking (on member 1 alone in Rust,
on the group's median in Python's `s`; Python's `s1`, member 1 alone, gives the same three scores as its `s`, so the
ranking is not it) sees slightly different tiles. Neither is more right: they are the same rule on two windows of the
same frame, and a member 0.002 from the threshold is a coin toss either way. The product's reading is the one that
ships and the one the replays above use. ARGUED from MEASURED.

### 3. The check's time per plane, off and on (n3 replayed, default workers as the desktop runs the checker)

| Run | PC load before / after | Check, median per plane | p90 | The measure in it |
| --- | --- | --- | --- | --- |
| Off | 7 to 14 % / 10 to 12 % | 0.344 s | 0.375 s | - |
| On, round 5's build | 10 to 13 % / 5 to 8 % | 0.349 s | 0.379 s | 72 ms |
| On, this build | 6 to 10 % / 8 to 9 % | 0.285 s | 0.316 s | 11 ms |
| Again, reversed order: on, this build / on, round 5's / off | 7 to 10 % / 5 to 36 % / 13 to 34 % | 0.291 / 0.434 / 0.289 s | 0.320 / 0.468 / 0.317 s | 11 / 96 / - ms |
| On, this build, one core | 7 to 8 % / 28 to 30 % | 1.888 s | 1.919 s | 85 ms |
| On, round 5's build, one core (round 5) | 3 to 6 % | 4.944 s | | 1 707 ms |

- With this build the check with the measure on is within the run-to-run spread of the check with it off (0.285 to
  0.291 against 0.289 to 0.344 s). MEASURED. The first run read the capture from a cold file cache, which is the
  likely reason for its slower "off". An "off, one core" run was made but its load rose to 98 to 100 % from
  another lane's job and its figure (3.9 s) is not used.
- **When the checker falls behind** (it checks one plane at a time; a plane waits when its check takes longer than the
  next plane's arrival): with its workers free, at under about 0.3 to 0.45 s a plane in every case, far below any
  capture (5.7 s a plane at short exposures). The case that matters is a busy PC, where the checker at below-normal
  priority may get one core: then it falls behind at a capture faster than about 4.9 s a plane with round 5's measure
  on (so at 5.7 s it had under a second to spare), and about 1.9 s with this build. DERIVED from the medians above.

### 4. The journal line, both ways

- **An older desktop or checker reading a journal with the new fields.** Both parse each line as JSON and read named
  fields; an unknown field is ignored, and the follower's resume keeps whole lines by group. The test
  `a_journal_with_or_without_the_smear_field_counts_the_same` (strehl-ui) shows the same lines with and without
  `smear` and `smear_seconds` give the same tally, retake list, feed, plane records and attention count.
- **A newer desktop or checker reading a journal without them** (written by an older checker or with the switch
  off): the same desktop test shows no verdict (`smear_words` is `None`); the checker's test
  `a_journal_without_the_field_gives_no_verdict_and_a_mixed_one_counts_only_judged_planes` (strehl-cli) shows an old
  journal gives no line, a journal resumed with the switch on counts only the planes that carry a verdict (here 8 of
  16), and an unknown later field changes nothing.

### Checks (MEASURED)

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-cli --lib -- follow_smear` | 9 passed, 1 ignored (the timing), exit 0, "Compiling strehl-cli" |
| `cargo test --locked -p strehl-ui` | 1 825 passed, 58 ignored, exit 0 |
| `cargo test --locked -p strehl-capture` / `--no-default-features` | 242 passed each, exit 0 |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 |
| `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | exit 101 on the base's 37 lints elsewhere; none in `follow-smear.rs`, its tests or `follow-cmd.rs` (one in the test's plain reference, fixed in `3299aa3cb`) |
| `rustfmt --check` on the touched files | clean |
| Build cited | `cargo build --release --locked -p strehl-cli --bin strehl` at `340f87a05`, exit 0, "Compiling strehl-cli", `strehl 0.1.0-alpha.6 (340f87a05491)` |

### Labels (round 6)

| Claim | Label |
| --- | --- |
| 93 % of round 5's tile time was the strided column pass | MEASURED |
| The measure now 85 ms of one core a plane (round 5: 1 707), 11 ms on the default workers | MEASURED |
| Same flags on all 1 812 members of fourteen stacks; same verdicts | MEASURED |
| The three differing members are the two decoders' windows at the threshold | ARGUED from MEASURED |
| The check with the measure on is within the off run's spread | MEASURED |
| Falls behind on one core below about 1.9 s a plane (round 5: 4.9 s) | DERIVED |

Round 6 scratch (binaries, replay caches, logs) was deleted at the end.

## Round 7: the review's two fixes, and the verdict kept with the capture

The review's third pass (`impl/review-blur` at f6282134c, merged): fit to merge behind its switch after two small
fixes. Code `15d0f39ef` and `13675fc0b` (a lint); results `frame-blur/results/r7/`.

### The three changes

1. **An unknown switch value no longer stops the checker.** The tree's engine switches fail on an unknown value; the
   checker must not, because it also drives error correction. `follow_smear::switch` (and `enabled_or_warn`, which
   the checker now uses) turns an unknown value into "off" and words said once in the checker's log:
   `moved           : STREHL_FOLLOW_SMEAR="1" is neither on nor off: the smear check is off for this capture; every
   other check runs as usual`. Measured: `strehl follow` on B7 with `STREHL_FOLLOW_SMEAR=1` ran all 15 planes, exit
   0, no `smear` field, the line said once (`results/r7/e2e.txt`; round 6's build exited 1 before its first plane).
   Test: `an_unknown_switch_value_is_said_once_and_treated_as_off`.
2. **The final group decides on the desktop.** A plane's latest base line now sets its entry: flagged or not when it
   carries a verdict, removed when it does not ("no witness", one shot, incomplete), so a superseded group's flag is
   never kept. Test: `a_final_group_without_a_verdict_replaces_an_earlier_flag` (16 planes, 8 flagged, speaks; plane
   1's retake without a verdict leaves 15 judged, silent).
3. **The verdict is kept with the capture.** Where: the capture's check record that already exists, the capture
   checker's plane journal in the engine cache (`<cache>/follow/<run>-<hash>.jsonl`, keyed by the capture folder;
   the desktop's checker and its closing render share that cache). No new file. At the end of a session with the
   switch on, the checker writes one line `{"stack_smear": {"judged", "flagged", "min_planes", "words"}}` (`words`
   null when it does not speak); it has no `plane` or `group_id`, so older desktops and checkers pass over it (their
   readers skip lines without `plane`, and resume keys lines by `group_id`). Read back, never recomputed:
   - the desktop's Checks summary shows the recorded words (the latest session's), falling back to the plane lines
     when no session recorded one;
   - `strehl stack` reads the record for its capture folder and prints `moved           : <words>` in its log; the
     desktop's render log parser keeps it as a summary line ("Moved while shooting") and the render's Checks gain a
     row "Moved while shooting · 29 of 32 planes have a frame smeared along one direction. Fine detail is likely
     reduced." (mark: look). That row is in the record kept with the render (`run-record.rs`), which the desktop shows
     when the capture's render is opened later, also after a restart.
   - A capture checked before this change or with the switch off has no record: no line, no row.
   Measured end to end (`r7_e2e.py`, CPU renders, no GPU lock): n2 checked with the switch on, then rendered with the
   same cache: the record holds 29 of 32 and the words, and the render's log carries the line; n1 the same way: the
   record says 32 judged, 0 flagged, words null, and the render says nothing; n2 rendered with a fresh cache (no
   record): nothing. Every capture listing unchanged; every exit 0. Tests:
   `the_verdict_is_recorded_once_and_read_back` (strehl-cli), `the_checkers_recorded_verdict_is_shown` (strehl-ui),
   `the_moved_row_comes_from_the_render_log_and_is_absent_without_it` (strehl-ui).

**Limits.** The record lives in the engine cache, not the capture folder (the checker never writes inside a
capture): a capture copied to another PC, or a cache cleared, loses it, and the row then simply does not appear. A
render run on an isolated copy of a capture (a different path) does not find the record. The line is not in the
in-flight feed or the library card.

### Checks (MEASURED)

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-cli --lib -- follow_smear` | 11 passed, 1 ignored (the timing), exit 0, "Compiling strehl-cli" |
| `cargo test --locked -p strehl-ui` | 1 828 passed, 58 ignored, exit 0 |
| `cargo test --locked -p strehl-capture` / `--no-default-features` | 242 passed each, exit 0 |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 |
| `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | exit 101 on the base's own lints only (37 lines, 8 in the lib, as before); none in the lane's files after `13675fc0b` |
| `rustfmt --check` on the touched files | clean (the snippets added to `merge_cmd.rs`, `pipeline.rs` and `run-record.rs` add no new difference to those files' existing drift) |
| Build cited | `cargo build --release --locked -p strehl-cli --bin strehl` at `13675fc0b`, exit 0, `strehl 0.1.0-alpha.6 (13675fc0b831)` |

Round 7 scratch was deleted at the end.

## Round 8: a stored verdict stands only for the journal it summarised

The review's fourth pass (`impl/review-blur` at 99a9921cf, merged): fit to merge, one defect: the `stack_smear` line
could outlive the journal it summarised (a later session without the switch, a retake, an extended capture). Code
`52ff72525`; results `frame-blur/results/r8/`.

**The rule chosen: the record is validated by every reader; a session never retires it by writing.** The line now
carries what it covered (`"planes": [[plane, group_id], ...]`, each plane's group as the stack uses it). A record
stands only if (a) no line naming a plane follows it in the journal and (b) its planes and groups are exactly the
journal's final base groups at the point it was written. Of several records, the last that stands wins; when none
stands, the desktop falls back to the plane lines and the render prints nothing. One implementation,
`follow_smear::RecordTracker`, serves the checker's reader, the render's (`recorded_words`) and the desktop's
(`Progress::smear_record`). Why this one: a session that ends with the switch off, or is stopped before its end,
writes nothing, and any plane line it added retires the record by (a); a session that adds no line leaves the journal
exactly as summarised, so the record is still true. Writing a retiring line instead would need every way a session
can end (a kill, a crash, a timeout) to write it, which cannot be guaranteed. ARGUED.

**Tests** (strehl-cli; each fails on 34cd5a2c3, whose reader took the last record as written: shown by replaying the
same journals through that rule, `results/r8/old-reader.txt`):

| Test | 34cd5a2c3 reads | Now |
| --- | --- | --- |
| `a_retake_after_the_record_retires_it` | the stale "29 of 32" | none |
| `a_capture_extended_after_the_record_retires_it` | the stale "29 of 32" | none |
| `a_later_session_with_the_switch_off_retires_it_and_one_that_adds_nothing_does_not` | the stale "29 of 32" after a late highlight group | none; and the record stands when the session added nothing |
| `of_two_records_the_last_that_stands_wins_and_one_that_does_not_is_ignored` | "17 of 32" from a record that counted a superseded group | "16 of 32" from the record that covers the final groups |

The desktop's test became `the_checkers_recorded_verdict_is_shown_while_it_stands` (a retake after the record: the
plane lines decide, 31 of 32; a record that does not cover the final groups: ignored); round 7's
`the_verdict_is_recorded_once_and_read_back` was updated to records that carry what they cover.

**Off is nothing** (MEASURED, `results/r8/off8.txt`): day 2's held stack checked with the switch off by round 7's
build and by this one: the plane journal equal line by line with the timing fields masked, no `smear` or
`stack_smear` field, the 22 other cache files identical by SHA-256; rendered by this build on the GPU fold with a
fresh cache: master `ef2a9e2ba774348f...`, the base's byte for byte. Capture unchanged.

**Checks** (MEASURED): lane tests 15 passed, 1 ignored (the timing); desktop 1 828 passed, 58 ignored; host 242
passed with default features; with `--no-default-features` the first run had one failure,
`hold::tests::a_capture_over_a_dismissed_hold_tells_the_owner_at_its_end` ("Timeout waiting for the notice", in a
crate this lane does not touch, with other lanes' builds running), which passed alone three times and in a full
rerun (242 passed): a timing flake, reported here for the hold lane. Clippy: strehl-ui exit 0; strehl-cli's base lints
only, none in the lane's files. rustfmt clean on the touched files. Build cited: `strehl 0.1.0-alpha.6
(52ff725255be)`.

## Round 9: why the report was silent on rig night 4's F-on 1

Question from rig night 4 (`rig-night4.md`, review sixth pass): with the switch on, the replay spoke on F-on 2 (20 of
24) and stayed silent on F-on 1, a block in which every frame is badly smeared (Qa 0.37 to 0.40 against still frames).
Measure only; nothing built. Read only, no RAW decoded: the rig lane's checker replays
(`rig-night/results/night4/replay-*/journal.jsonl`), its per-frame rows
(`reviews/frame-blur/results/night4/lane-rows/`), and this lane's round 5 replays of fourteen earlier stacks. Scripts:
[r9_fon1.py](frame-blur/scripts/r9_fon1.py), [r9_refusals.py](frame-blur/scripts/r9_refusals.py); output in
`frame-blur/results/r9/` (`fon1.txt`, `refusals.txt`). The F-on 1 frames are deleted, so its stored rows are the
failing input; C7 is the control.

### 1. What kept it silent: the 16-plane floor, and nothing else (MEASURED)

| | F-on 1 | F-on 2 | C7 (still) |
| --- | --- | --- | --- |
| Four-shot planes judged | 8 | 24 | 8 |
| Planes with a flagged member | **7 (0.88)** | 20 (0.83) | 0 |
| Members flagged | 16 of 32 | 35 of 96 | 0 of 32 |
| Lowest member score | 0.75 | 0.69 | 0.96 |
| The line | silent: fewer than 16 judged | speaks | silent |

- The in-group measure saw F-on 1 at the same rate as F-on 2 (0.88 against 0.83), far over the "half" rule.
- It was kept silent only by the floor of 16 judged planes: a survey-kind block of 8 groups can never speak.
- It was not kept silent by the members being smeared alike, nor by the 0.94 and 0.96 thresholds. The members
  differ widely. Against n1 (the one reference every block's rows carry), the spread of Qa inside a group has a median
  of 0.17 in F-on 1 against 0.02 in C7. Within one group, plane 1's four members read 0.22 to 0.44 against C7.
- The four-shot check also refused 7 of its 8 groups for motion: five for "witness tiles disagree locally" (0.61 to
  0.94 px at p99, limit 0.51) and two for a whole-photosite slip.

### 2. Can a within-group measure see a shake that hits all four members alike? No

- **By construction it cannot.** Each member is scored against the group's sharpest. When all four lose the same
  detail, every ratio is 1. F-on 1 holds the live case: plane 5's four members read Qa 0.42, 0.40, 0.41, 0.40, and
  rule 2 scored them 0.97, 0.96, 0.96, 0.98, so the plane was not flagged. The synthetic test
  `every_member_smeared_alike_is_not_seen` asserts the same. MEASURED.
- **The furnace on the beetle did not shake alike.** 7 of 8 planes in F-on 1 and 20 of 24 in F-on 2 had a member
  flagged. A shake strong enough to move the image several photosites per exposure also varied from frame to frame.
  MEASURED on these two blocks; not shown for other shakes.
- **The alike case does occur, mildly.** Earlier records hold it: day 2's furnace stack and night 2's N-stack (scarab)
  lost 2 to 4 % alike (W 0.980 to 0.983, round 3), with 1 of 20 and 9 of 46 planes flagged. No change to the gate
  catches those; only a reference outside the group does (section 4).
- Plane 5 was still refused by the four-shot check (local disagreement 0.61 px): the members' positions differed even
  where their smear did not. A shake alike in both smear and position would be missed by every in-group measure,
  including the check's. ARGUED.

### 3. The smallest change that would have caught F-on 1

**Below 16 judged planes, speak at 8 or more judged with at least three quarters flagged; at 16 or more, today's
rule unchanged.** It reads only the flags already measured: **no added cost per plane** (the measure stays at round
6's 85 ms one core, 11 ms on the default workers; 16 ms median per plane on night 4's item-4 replay). DERIVED.

The rule was fixed before the windows below were counted. Applied to every stored journal (MEASURED, `fon1.txt`):

| Stack | Kind | Judged | Flagged | Today | Changed rule |
| --- | --- | --- | --- | --- | --- |
| **F-on 1** (failing input) | furnace running | 8 | 7 | silent | **speaks** |
| **C7** (control) | still | 8 | 0 | silent | silent |
| item 4 | still, GPU load | 40 | 11 | silent | silent (16 or more: unchanged) |
| F-on 2 | furnace running | 24 | 20 | speaks | speaks |
| n1, held, dense2, product, B1, B5 | still | 20 to 52 | 0 | silent | silent |
| B7 | still | 15 | 0 | silent | silent |
| n2, n3, n4 | shaken | 32 | 25 to 32 | speaks | speaks |
| furn, N-stack | furnace, alike (section 2) | 20, 46 | 1, 9 | silent | silent |

- **The still blocks A2, B, D, E** were 24 groups each, so the changed rule is today's rule for them by construction.
  Whether today's rule spoke on them is not known: their frames are deleted, no replay was run, and the rows' in-group
  Qg is not rule 2. As a proxy (a plane flagged when any member's Qg is under 0.978), it agrees with rule 2 on C7
  (0 of 8) but over-flags the shaken blocks (8 of 8 on F-on 1 against 7, 24 of 24 on F-on 2 against 20) and flags 8 to
  14 of 24 on these still blocks. So the proxy cannot stand in for rule 2 there. UNVERIFIED.
- **Short-stack risk.** Taking every 8 consecutive planes of each still stack as if it were a short stack, the most
  flagged is 4 of 8 (item 4), against a line at 6. Every 8-plane window of F-on 2, n2, n3 and n4 has 6 or more
  (fewest 6, 6, 8, 6). So the line sits at the shaken edge with a two-plane gap to the still maximum. MEASURED.
  Lowering the floor to 8 and keeping "half" would not be safe: item 4's worst window (4 of 8) is half.
- **A new high on a still stack.** Item 4 flagged 11 of 40 planes (0.28), spread over the stack (planes 2 to 38). The
  review's threshold assumed still stacks at most 0.17. Planes taken as independent: at 0.28 a still 16-plane stack
  reaches half with probability 0.05 under today's rule; an 8-plane stack reaches 6 with 0.008 under the changed one.
  Item 4 had no absolute measure, so whether it was mildly soft (like A3) is not known. DERIVED / UNVERIFIED.
- **What the change does not touch:** the alike case (section 2) and the milder post-run softness. By the proxy only,
  F-off 1 to 3 (7, 8, 8 of 8) and C1 (8 of 8) would also speak, which fits the review's reading of them as soft
  (0.94 to 0.98 against all of C7). UNVERIFIED for rule 2.
- **A second, optional input:** count a plane as moved when it is flagged or the four-shot check refused it for local
  disagreement. It adds F-on 1's plane 5 (8 of 8) and F-on 2's plane 4 (21 of 24) and costs nothing; on the still
  stacks it adds 2 of 52 (product) and 1 of 32 (B5). It changes no verdict here. Whole-photosite slips are not motion
  evidence: the still product stack has 15 of 52 (`refusals.txt`). MEASURED.

### 4. What an alike shake would need, and its cost

A reference outside the group. Three options, none needed for F-on 1:
- **A per-stack absolute reference:** a group known to be still, at the same focus. Focus mismatch reads as smear
  (round 3: 0.975 one plane away, 0.933 three planes away), so a single reference judges only planes near its focus,
  or deep smears anywhere (F-on 1's 0.37 to 0.40 would clear a line at 0.8; the scarab's 2 to 4 % alike would not).
  Cost: one member's spectra against stored reference spectra, about a quarter of the current measure, so about 20 ms
  one core per plane (DERIVED from round 6's 85 ms for four members), plus four shots per reference. Those shots are
  spent only to measure: a choice for the owner.
- **Neighbouring planes:** compare a plane's balance by direction with its neighbours'. No shots and almost no time,
  but a shake over the whole stack (F-on 1, F-on 2, a furnace call longer than the capture) changes nothing between
  neighbours, and the focus changes the scene's own balance plane to plane. It would not have caught F-on 1. ARGUED.
- **The review's point measure** (bright points' second moments, 7.1 photosites on F-on 2 against 0.95 on C7): it is
  scored against a still image (C7's member-1 median), so it needs the same reference as the first option. Its cost
  was not measured. UNVERIFIED.

### Labels (round 9)

| Claim | Label |
| --- | --- |
| F-on 1: 8 judged, 7 flagged; silent only by the 16-plane floor | MEASURED |
| F-on 1's members differ widely (Qa spread 0.17 against C7's 0.02) | MEASURED |
| An in-group measure cannot see a shake alike in every member; plane 5 is the case | MEASURED |
| Below 16 planes, 3 of 4 over 8 or more: speaks on F-on 1, silent on C7 and every stored still stack | MEASURED (stored flags) |
| It costs nothing per plane | DERIVED |
| A2, B, D, E: today's verdict unknown; the change cannot alter it | UNVERIFIED / DERIVED |
| Item 4 flagged 0.28 of planes while still | MEASURED; its sharpness UNVERIFIED |
| An absolute reference costs about 20 ms per plane plus four shots per reference | DERIVED |

## Round 10: the short-stack rule built; the stored verdict kept with the capture

Built behind `STREHL_FOLLOW_SMEAR` (default off), report only. Code `a0f67506b`; results `frame-blur/results/r10/`.
Build cited: `strehl 0.1.0-alpha.6 (a0f67506bdf7)`, release, "Compiling strehl-cli" in its log.

### 1. The short-stack rule (MEASURED unless marked)

**The rule.** From 16 judged four-shot planes, at least half flagged, as before. From 8 to 15, at least three quarters
(`SHORT_MIN_PLANES = 8`). Under 8, nothing. The CLI's silent line now names all three bands.

**Failing input first.** The new tests were run on the round 9 engine before the change
(`results/r10/old-cli-tests.log`): 4 failed, 15 passed.
- `a_short_stack_speaks_at_three_quarters_from_eight_planes`: F-on 1's stored flags (7 of 8) gave no line.
- `no_stretch_of_a_stored_still_stack_speaks_and_every_shaken_one_does`: failed on F-on 1.
- The two record tests of section 3.

After the change, 20 passed, 1 ignored (the timing).

**Every stretch of every stored stack** ([r10_short.py](frame-blur/scripts/r10_short.py), `short.txt`, `flags.json`).
- 33 still or presumed still stacks: rule 2 as built (the checker replays), or the lane's detector, which gives the
  built flags, for B2 to B4, B6, the library samples and 11 library four-shot stacks of 9 to 12 groups.
- The test runs every prefix and every contiguous stretch of each through the rule. None speaks.
- When the line is given:
  - It is given once, when the checker ends, on the planes it judged. So a prefix is what a capture stopped there
    would be judged on, if its checker ran to its end.
  - A checker the desktop stops ("A newer capture started", "Turned off") writes no record, so says nothing.
  - Every other stretch stands for a shorter capture like it.
- **The margin, honestly.**
  - The busiest 8 consecutive planes of any still stack hold 4 flags (item 4, planes 12 to 19), against a line at 6.
  - The shaken stacks' least busy 8-plane stretches hold 6, 6, 8 and 6 (F-on 2, n2, n3, n4): exactly on the line.
  - So the line has two planes of room below it and none above. A shake slightly milder than night 3's or night 4's
    would stay silent over 8 planes.
- **On real frames, end to end.**
  - A capture made of F-on 2's first 8 groups (hard links in the scratch, no data copied, the source listing
    unchanged; [r10_prefix.py](frame-blur/scripts/r10_prefix.py)), checked by `strehl follow` with the switch on,
    said "Moved while shooting: 6 of 8 planes have a frame smeared along one direction."
  - C7 (8 still groups): the silent line.
  - All of F-on 2: 20 of 24, as before.
  - Captures unchanged (`results/r10/e2e/`).

### 2. Item 4's 11 flagged planes ([r10_item4.py](frame-blur/scripts/r10_item4.py), `item4.txt`)

| | Item 4 | n1 (same beetle, night 3, still) | Still scarab stacks | Shaken (n2 to n4, F-on) |
| --- | --- | --- | --- | --- |
| Planes flagged | 11 of 40 (0.28) | 0 of 32 | 0 to 0.15 | 0.78 to 1.00 |
| Weakest member, median score | 0.959 | 0.982 | 0.94 to 0.98 | 0.84 to 0.91 |
| Planes whose weakest member lost detail along y | 0.80 | 0.41 | 0.28 to 0.60 | 0.50 to 1.00 |
| Flagged members' axis | y, all 12 | - | mixed | mostly y |

- **Not one pixel-shift position.** The flagged member is 1, 2, 3 or 4 by turn.
- **Not the stack's ends or out-of-focus planes.** The flags are spread from plane 2 to 38 through the subject.
- **Not deep.** Scores 0.886 to 0.937. In the furnace blocks the weakest member's median is 0.88 to 0.90, the lowest 0.69.
- **Not the furnace running.** Its natural call began at 04:22:35; plane 40 was shot at 04:22:25. Item 4 was 28 min
  after the last forced run.
- **Not shown to be the load.** Block B ran under the same GPU loop and read still against C7 (1.010).
- **So:** a mild loss along y, the furnace shake's own axis, varying from frame to frame, through the whole capture.
  It is mild movement, like A3's unexplained softness, not a focus or content effect (whose axis would follow the
  scene, as n1's does). ARGUED: there is no absolute measure for item 4 (frames deleted).
- **Is "half" still safe?**
  - Over all stored still stacks, the largest share in any stretch of 16 or more planes is 0.41 (item 4, planes 14 to
    30); whole stacks reach at most 0.275 (item 4), every other at most 0.19 (g).
  - The shaken stacks are at 0.78 or more.
  - So the line at half has a margin of 0.09 over the worst stretch. That worst stretch is itself probably mildly
    moved, not still.
  - Independent planes at item 4's rate (0.28) would reach half in 16 planes with probability 0.05 (round 9). The
    stored stretches stay under it. MEASURED / DERIVED.

### 3. The review's open items, each with a failing test first

| Item | Change | Test (fails before) |
| --- | --- | --- |
| An `incomplete` line stops the checker's own record standing | The record names each plane's group and whether it was complete. Readers choose the plane's group as the stack does: the last complete one, else the last. | `an_incomplete_last_group_does_not_retire_the_checkers_own_record` (failed on the round 9 engine: no line) |
| A plane deleted later goes unseen | A record stands only while the capture, read now (`events.jsonl` and receipts), has the same planes and groups, and every group that was complete still is (`stands_for_capture`). | `a_plane_deleted_or_retaken_after_the_record_retires_it` (failed: still "12 of 16" with a member file deleted). Also covers a retake the checker never saw. |
| Checks recount and speak while the render shows none | The desktop no longer counts plane lines. When its checker ends, it takes the record that stands for the capture by the render's own function (`standing_record`), once, on the reader thread. | `the_checks_summary_never_recounts_the_plane_lines` (failed: "27 of 32" with no record). `a_journal_with_or_without_the_smear_field_counts_the_same` was changed to expect no recount. |
| The line must live with the capture in the library | When its checker ends (switch on), the desktop copies the standing record into `capture-checks.json` beside the catalog, keyed by the capture folder's name (never in a capture or run folder; bounded to 4 096 captures). Each render it starts gets the file (`STREHL_CAPTURE_CHECKS`). The render reads the cache's record first, else this copy, each only while it stands for the capture. The run record (Library, Checks) keeps the render's line as before. | `the_library_copy_stands_for_the_capture_as_it_is` (engine); `the_verdict_is_kept_in_the_library_and_outlasts_the_engine_cache`, `a_silent_record_is_kept_and_says_nothing`, `keeping_replaces_a_captures_entry_and_keeps_the_others`, `with_the_switch_off_nothing_is_read_written_or_passed_on` (desktop). These are new functions, so they cannot compile on the round 9 code. |

The two desktop tests that use round 9's code paths were run on the round 9 desktop with this round's engine
(`results/r10/old-ui-tests.log`): both failed, as above.

**End to end, the render** (`results/r10/e2e/render-*.txt`; the 8-group prefix of section 1; one GPU-lock render each):

| Render's cache | Library file | The line | Master |
| --- | --- | --- | --- |
| a copy of the checker's cache | none | "Moved while shooting: 6 of 8 ..." | `da668244...` |
| fresh (the cache cleared) | the record, as the desktop keeps it | "Moved while shooting: 6 of 8 ..." | `da668244...` |
| fresh | none | none | `da668244...` |

The line is printed once per render pass: twice here, because the render ran a second pass without the restoration,
as it did before this round. Pixels equal in all three. MEASURED.

### 4. Rule 51: what the report costs (MEASURED; `results/r10/t51/`)

- **Host.**
  - Ryzen 9 9950X3D, 32 logical processors, default workers (`RAYON_NUM_THREADS` unset).
  - The owner idle for 3 h 48 min (last input), processor load 0 % before and after, no `Wow.exe`, no quiet flag. The
    owner's desktop was open and idle.
  - Release build `a0f67506bdf7`.
- **Replays.** `strehl follow` on night 3's n1 (typical: still, 32 planes, nothing flagged) and n3 (flags everywhere:
  32 of 32). Off and on alternated, twice each, each into a fresh private cache.

| Stack | Off: check per plane, median | On | Difference | The measure itself, median | Wall, 32 planes |
| --- | --- | --- | --- | --- | --- |
| n1 | 0.264, 0.263 s | 0.273, 0.275 s | +0.010 s (4 %) | 0.0106 s | 9 s both |
| n3 | 0.262, 0.263 s | 0.276, 0.276 s | +0.013 s (5 %) | 0.0107 s | 9 to 10 s |

- **On.**
  - The overhead is the measure's own work: about 11 ms a plane on the checker's thread pool.
  - It runs on the checker, off the render's critical path, and the render does no smear work.
  - It is the same whether every plane is flagged or none.
- **The render, on.** It reads the checker's journal, as before, and now, only when a record exists, the capture's
  `events.jsonl` and receipts once per render pass. Not timed separately; the 8-plane renders above took 4.2 s each.
  ARGUED to be small. A 1 444-plane capture's journal is about 15 MB: the reviewer may want that timed.
- **The desktop, on.** At the checker's end it reads the journal and the capture's records once, on the journal
  reader's thread, not the UI's, and writes one small file. Interaction is not touched.
- **Off is nothing** (DERIVED, code reading, and the three renders above):
  - The checker does no smear work and writes no record; this round changed only a line it prints when on.
  - The desktop's end returns before any read (`settle` checks the switch first).
  - No render gets the library file.
  - The render's journal read is unchanged when no record exists.

### What the blur reviewer should attack

- **The line at three quarters over 8 planes sits exactly on the shaken stacks' least busy stretch** (6 of 8).
  Recall is untested below night 3's and night 4's strength. The still side has 2 planes of room.
- **Item 4's reading (mild real movement along y) is ARGUED.** Its frames are gone and it has no absolute measure.
  If it was still, still stacks reach 0.41 over 17 planes, and "half" has 0.09 of room.
- **The library copy is keyed by the folder's name** (`stack-<ms>-<pid>`), and checked against the capture's own
  planes, group ids and completeness. Two captures with the same name and group ids would share it.
- **The store's path is process-wide**, set when the catalog opens. Two desktops writing at once keep the last writer's
  file (an entry lost: silence, not a wrong line).
- **Round 8's records** (no completeness) are read as complete.
- **A checker stopped by the desktop writes no record**, so a capture cut short that way says nothing however
  shaken.
- **The render's reads of the capture's records** are not timed on a large capture.

### Labels (round 10)

| Claim | Label |
| --- | --- |
| F-on 1's flags speak; no stretch of 33 stored still stacks speaks; 4 of 8 against a line of 6 | MEASURED (tests, stored flags) |
| A real 8-group shaken prefix speaks (6 of 8); C7 silent | MEASURED |
| Item 4: mild, along y, every member, spread through the stack | MEASURED |
| Item 4 is mild real movement, not focus or content | ARGUED |
| "Half" has 0.09 of room over the worst stored still stretch | MEASURED |
| The four review items closed, each test failing before (two by not compiling) | VERIFIED |
| The library copy outlasts a cleared cache and a moved capture; the pixels do not change | MEASURED |
| On costs about 11 ms a plane (4 to 5 % of the check), flagged or not | MEASURED |
| Off is nothing | DERIVED |
| The render's added reads are small | ARGUED |

**Checks** (MEASURED):
- strehl-cli lib: 653 passed, 13 failed (the base's experiment-file tests, the same 13 as before), 31 ignored.
- strehl-ui: 1 831 passed, 58 ignored. The first full run had one failure in `frame_trace` (a timing assertion in a
  module this lane does not touch), which passed alone and in a full rerun.
- Clippy: strehl-ui exit 0; strehl-cli's base lints only, none in the lane's files.
- rustfmt clean on the touched files.

## Round 11: off is nothing; the short band counts flagged members

The review's seventh pass (`impl/review-blur` at 455267852, merged): rounds 9 and 10 fit to merge behind the switch,
two fixes before the next candidate. Code `b53ee667f`; results `frame-blur/results/r11/`. Build cited:
`strehl 0.1.0-alpha.6 (b53ee667fb67)`, release, "Compiling strehl-cli" in its log.

### 1. Off is nothing

**The fault** (the review, MEASURED on n2): with the switch unset, a render whose engine cache held a stored verdict
printed "Moved while shooting: 29 of 32", and every render read the checker's journal for it. A desktop that once ran
with the switch on kept showing the line after it was turned off.

**The rule now.**
- The render reads a stored verdict, and prints its line, only with `STREHL_FOLLOW_SMEAR=on`
  (`recorded_words` checks the switch before any read).
- Unset, off or an unknown value: no read for this feature and no line. That holds whether or not a stored record
  or a `capture-checks.json` exists, and whether or not `STREHL_CAPTURE_**Checks** (MEASURED):
- strehl-cli lib: 654 passed, 13 failed (the base's experiment-file tests, the same 13), 31 ignored. The lane's
  tests: 21 passed, 1 ignored.
- strehl-ui: 1 832 passed, 58 ignored.
- Clippy: strehl-ui exit 0; strehl-cli the base's lints only (37 error lines, none in the lane's files).
- rustfmt clean on the touched files.
- No timings this round: the measure is unchanged, only how its flags are counted.` names one.
- The desktop strips every inherited `STREHL_*` from a render, as before. It now gives a render the switch, and the
  library file when it exists, only when its own switch is on (`capture_checks::render_env`).
- So with the desktop's switch off its renders print no line, the run record has no "Moved while shooting" row,
  and the Checks summary says nothing (its end already returned before any read).
- **Stored records while off.** They stay on disk untouched: the checker's line in its journal, the library copy.
  Nothing reads, rewrites or retires them. When the switch is turned on again, a render shows them if they still
  stand for the capture as it is then (round 10's rule); if the capture changed meanwhile, they do not stand.

**Failing tests first** (`results/r11/old-cli-tests.log`, run on round 10's engine):
- `with_the_switch_off_a_stored_verdict_is_not_read` failed there: "12 of 16" with the switch unset.
- Now it passes and the journal is byte for byte as it was.
- The desktop's `a_render_is_given_the_switch_and_the_library_only_when_on` is new (it cannot compile on round 10).
  `with_the_switch_off_nothing_is_read_written_or_passed_on` now asserts the render is given nothing.

**End to end on n2** (the review's case; `results/r11/e2e/renders-n2.txt`). The setup:
- `strehl follow` with the switch on wrote n2's record ("29 of 32") into a kept cache, and the library copy was made
  as the desktop keeps it.
- A second copy of that cache differs only by the record line left out of the journal
  ([r11_off.py](frame-blur/scripts/r11_off.py)).
- Each render (GPU lock, every inherited `STREHL_*` stripped) starts from a copy of one of those caches.

| Render | Switch | Stored record | `STREHL_CAPTURE_**Checks** (MEASURED):
- strehl-cli lib: 654 passed, 13 failed (the base's experiment-file tests, the same 13), 31 ignored. The lane's
  tests: 21 passed, 1 ignored.
- strehl-ui: 1 832 passed, 58 ignored.
- Clippy: strehl-ui exit 0; strehl-cli the base's lints only (37 error lines, none in the lane's files).
- rustfmt clean on the touched files.
- No timings this round: the measure is unchanged, only how its flags are counted.` | The line | Master |
| --- | --- | --- | --- | --- | --- |
| off-rec | unset | yes | - | none | `78d9043f...` |
| off-norec | unset | no | - | none | `78d9043f...` |
| off-rec-lib (twice) | unset | yes | named | none | `78d9043f...` |
| on-rec | on | yes | - | "29 of 32" | `78d9043f...` |
| on-lib (fresh cache) | on | no cache | named | "29 of 32" | `78d9043f...` |

- **Logs with the switch off.** With numbers and the run's folder masked, and compared as multisets (the order of
  lines written by threads varies), off-rec and off-norec are equal line for line.
- The library runs miss one preview "file reads" line. Two runs of off-norec on identical inputs differ by that
  same line, so it varies from run to run and is not caused by this feature.
- With the switch on, the only added line is "moved". The master is the review's main master `78d9043f...` in every
  run. MEASURED.
- So with the switch off a stored verdict and a library file change nothing in output or log. Logs are never
  byte-identical between two runs (timings, that preview line); this is the strongest equality they allow.

### 2. The short band counts flagged members

**Why.** Over 8 planes the plane count had no room: the shaken stacks' quietest 8-plane stretch held 6 flagged
planes, on the line. The same stretches counted by flagged members separate 9 against 4 (the review's
`windows.txt`; here [r11_members.py](frame-blur/scripts/r11_members.py), `members.txt`, `members.json`, over the same
33 still or presumed still stacks as round 10 and the five shaken ones).

**The line.** From 8 to 15 judged planes: at least one in five of the judged planes' members flagged
(`5 x members >= 4 x planes`), so 7 of 32 over 8 planes and 12 of 60 over 15. From 16: half the planes, unchanged.
The words still count planes ("K of N planes have a frame smeared").

**Chosen from the stored data, with the room on both sides** (MEASURED; worst case over each window length):

| Planes | Line (members) | Still stacks' most (where) | Shaken stacks' fewest (where) | Room below / above |
| --- | --- | --- | --- | --- |
| 8 | 7 of 32 | 4 (item 4, from plane 27) | 9 (n2, from plane 13) | 3 / 2 |
| 9 | 8 of 36 | 5 (item 4) | 10 (n2) | 3 / 2 |
| 10 | 8 of 40 | 5 (item 4) | 12 (n2) | 3 / 4 |
| 11 | 9 of 44 | 5 (item 4) | 12 (n4) | 4 / 3 |
| 12 | 10 of 48 | 6 (item 4) | 14 (n4) | 4 / 4 |
| 13 | 11 of 52 | 6 (item 4) | 15 (n4) | 5 / 4 |
| 14 | 12 of 56 | 6 (item 4) | 17 (n4) | 6 / 5 |
| 15 | 12 of 60 | 7 (item 4) | 17 (n4) | 5 / 5 |

"Room below" is the line less the still most; "above" the shaken fewest less the line. Of the candidate shares
tried (0.15 to 0.25), one in five is the one that leaves room on both sides at every length (3 and 2 members at the
worst, over 8 planes). One in four would leave 4 below and 1 above.

- **Item 4 included.** Its busiest stretch at every length is the still side's worst, and it stays silent.
- **Neither still nor shaken.** Night 2's N-stack, shot with the furnace running, holds 7 of 32 over its planes 8 to
  15. As an 8-plane capture it would speak. Whole, it and the g stack and day 2's furnace stack stay silent. This is
  the review's point: the member line's room is two members at most. (Corrected in round 12: that the window moved is
  unconfirmed, so it may be a still window on the line, not "a true line" as first written here.)
- **It rests on one subject.** Every shaken stack is the beetle (night 3's n2 to n4, night 4's F-on 1 and 2). The
  room is measured, not calibrated across subjects.
- **Failing tests first** (round 10's engine):
  - `the_short_band_counts_flagged_members` failed there: six planes with one flagged member each (6 of 32) spoke.
  - `no_stretch_of_a_stored_still_stack_speaks_and_every_shaken_one_does` failed there on the N-stack's 8 planes:
    7 members over 4 planes was silent under the plane count.
  - F-on 1 (16 of 32 members) speaks under both rules.
  - Both tests now pass. The second also asserts the room: 4 and 9 over 8 planes, and that every 8-plane stretch of
    every shaken stack speaks.

**On real frames** (`results/r11/e2e/`):
- F-on 2's first 8 groups (hard links, as in round 10): 13 of 32 members flagged, so the stack speaks: "6 of 8
  planes ...".
- C7: 0 of 32, silent.
- The record now carries `flagged_members` and the line's constants.

### 3. Not built, recorded

- **The review's third condition for default-on:** a rig night that keeps its frames:
  - still stacks on two subjects, scored absolutely;
  - one stack with mild idle-time softness like A3 or item 4;
  - one furnace-shaken stack.
  The report must stay silent on the first, be explained on the second and speak on the third.
- **The library copy's two failures**, left as they are, both toward silence:
  - Two desktops keeping verdicts at once: the file is read, changed and renamed over whole, so one entry is lost.
  - A corrupt file, or one over 32 MB, is read as empty and rewritten with one entry; the others are lost.
- **Still open from round 9:** a still reference for a shake alike in every member (about 20 ms a plane plus four
  shots per reference).

### Labels (round 11)

| Claim | Label |
| --- | --- |
| With the switch unset a stored verdict is not read and no line is printed; the journal is untouched | MEASURED (test; end to end) |
| Off: render output equal with and without a stored record | MEASURED (masked logs, masters) |
| The desktop gives its renders the switch and the library only when on | VERIFIED (test) |
| Short band on members, one in five: room 3 below and 2 above over 8 planes, more at every longer length | MEASURED (stored flags) |
| The room rests on one subject's shaken stacks | MEASURED (a limit) |
| Concurrent writers and a corrupt file lose entries, toward silence | ARGUED (code read) |

**Checks** (MEASURED):
- strehl-cli lib: 654 passed, 13 failed (the base's experiment-file tests, the same 13), 31 ignored. The lane's
  tests: 21 passed, 1 ignored.
- strehl-ui: 1 832 passed, 58 ignored.
- Clippy: strehl-ui exit 0; strehl-cli the base's lints only (37 error lines, none in the lane's files).
- rustfmt clean on the touched files.
- No timings this round: the measure is unchanged, only how its flags are counted.

## Round 12: the short band states frames; the N-stack window corrected

The review's eighth pass (`impl/review-blur` at 11142b5d8, merged): round 11 fit to merge behind the switch.
Results `frame-blur/results/r11/` (`r12-old-cli-tests.log`, `room-nstack-still.txt`).

### 1. The words state what the rule counts

- **The fault** (the review): the short band counts smeared frames, but the line counted planes. Three planes with
  three smeared frames each (9, over the line) said "3 of 8 planes", while six with one each (6, under it) said
  nothing.
- **Now, in the short band:** "Moved while shooting: 9 of the 32 frames in 8 planes are smeared along one direction.
  Fine detail is likely reduced." From 16 planes the words are unchanged ("K of N planes have a frame smeared ...").
- **The Checks row** shows the render's line after its prefix, as before, so it reads "9 of the 32 frames in 8
  planes ...". A test now covers that line (`the_moved_row_comes_from_the_render_log_and_is_absent_without_it`).
  The row's code is unchanged, so that test passes on the old code too.
- **Stored records are read from their counts by the current rule and wording, never from their stored words**
  (`record_words`, used by the render, the CLI reader, the desktop's Checks summary and its library copy):
  - from 16 judged planes, any record reads as written (rule and words unchanged since round 5);
  - a round 11 record in the short band (it has `flagged_members`) is reworded: "7 of 8 planes" becomes "16 of the
    32 frames in 8 planes";
  - a round 10 record in the short band (planes only, under the three-quarters rule) is retired: it says nothing.
- **Failing tests first**, on round 11's engine (`r12-old-cli-tests.log`):
  - `the_short_band_states_smeared_frames` failed there with "3 of 8 planes".
  - `a_stored_short_record_is_reworded_or_retired` failed there with the stored "7 of 8 planes".
  - Both pass now.

### 2. The N-stack window is unconfirmed (a correction)

- Round 11 called night 2's N-stack window (planes 8 to 15, 7 flagged members) "a true line". It is not shown to be.
- Against N-stack-2, held still at the same planes, it reads a median of 0.972, inside the scarab's own still spread
  (0.917 to 1.065; the review's `nstack-window.txt`). So the window may be still.
- **If it is still, the short band's line sits on a still window.** Over 8 planes the still side's most becomes 7
  members, exactly the line of 7, so that window would speak. Over 10 planes it reaches 8, again the line. The room
  on the still side is gone (`room-nstack-still.txt`, the N-stack and day 2's furnace stack counted as still):

| Planes | One in five (now) | One in four |
| --- | --- | --- |
| 8 | line 7: still 7 speaks; shaken 9 | line 8: still 7 is 1 under; shaken 9 is 1 over |
| 9 | line 8: still 7 is 1 under; shaken 10 | line 9: still 7 is 2 under; shaken 10 is 1 over |
| 10 | line 8: still 8 speaks; shaken 12 | line 10: still 8 is 2 under; shaken 12 is 2 over |
| 11 to 15 | still 1 to 4 under | still 3 to 6 under; shaken 1 to 3 over |

- **The line I would defend:**
  - Behind the switch: one in four of the judged planes' members (8 of 32 over 8 planes). No stored window, the
    N-stack's included, then speaks, and every shaken one still does. But the room is one member on each side at 8
    planes, on one subject.
  - For a default-on report: no short band at all until a rig night gives short stacks scored absolutely. The
    owner's stacks are 16 planes or more; short ones are tests.
- Not changed: the rule stays at one in five until the coordinator answers.

### Labels (round 12)

| Claim | Label |
| --- | --- |
| The short band's line states smeared frames; 16 planes and more unchanged | VERIFIED (tests, failing before) |
| Stored records: from 16 as written, round 11 short reworded, round 10 short retired | VERIFIED (test, failing before) |
| The N-stack window is unconfirmed; if still, it sits on the line of 7 | MEASURED (the review) / DERIVED |
| One in four leaves one member each side at 8 planes with the N-stack counted still | MEASURED (stored flags) |

**Checks** (MEASURED):
- strehl-cli lib: 656 passed, the base's 13 failures, 31 ignored. The lane's tests: 23 passed, 1 ignored.
- strehl-ui: 1 832 passed, 58 ignored.
- Clippy: strehl-ui exit 0; strehl-cli base lints only.
- rustfmt clean on the touched files.

## Round 13: the short band's line at one in four

The coordinator's answer to round 12: change the line to one in four, behind the switch; nothing else.

- **The rule.**
  - From 8 to 15 judged planes the report speaks when at least one in four of the judged planes' members is flagged:
    8 of 32 over 8 planes, 15 of 60 over 15.
  - From 16 planes: half the planes, unchanged. The words are round 12's.
- **Failing test first.** `the_unconfirmed_n_stack_windows_stay_silent` failed on round 12's engine
  (`results/r13/old-cli-tests.log`): night 2's N-stack, planes 8 to 15 (7 members), said "7 of the 32 frames in 8
  planes". It now passes:
  - every 8- to 15-plane window of the N-stack is silent, including planes 8 to 17 (8 of 40);
  - F-on 1 and every 8- to 15-plane window of every shaken stack still speak.
  The round 11 tests were moved to the new line: 8 of 32 speaks and 7 does not; 15 of 60 speaks and 14 does not.
  Every stretch of every stored still stack stays silent.
- **The room** (round 12's table; `results/r11/room-nstack-still.txt`):
  - one member each side at 8 planes: the still side's most is 7 if the N-stack window is still, the line 8, the
    shaken side's fewest 9;
  - over 9 to 15 planes, 1 to 6 below and 1 to 3 above;
  - it rests on one subject: every shaken stack is the beetle.
- **A default-on report would carry no short band** until a rig night gives short stacks scored absolutely.
- **Checks** (MEASURED):
  - strehl-cli lib: 657 passed, the base's 13 failures, 31 ignored. The lane's tests: 24 passed, 1 ignored.
  - strehl-ui: 1 832 passed, 58 ignored.
  - Clippy on strehl-cli: base lints only.
  - rustfmt clean.

## Round 14: night 5, the case for default on, and the settle time

Night 5 (`rig-night5.md` on `impl/rig-day2` at 9474e2be1): two furnace blocks and twelve still stacks on the beetle,
every frame kept. This round reads them and the owner's library. Read only; no render; no timings. Scripts
`frame-blur/scripts/r14_*.py`, results `frame-blur/results/r14/`, crop `frame-blur/crops/r14/`. The checker is the
installed candidate 10 (`C:\strehl-scratch\impl\integration\c10\package\strehl-cli.exe`, `strehl 0.1.0-alpha.6
(desktop-4d02a6766be6b4b2)`), switch on, each replay into a fresh private cache that is deleted after it
(`r5_replay.py`). Every capture's listing was the same after its replay as before. Host: the expose-long lane was
rendering the same captures; no figure below is a timing.

### 1. True cases: the two furnace blocks (MEASURED)

**The report, reproduced:**
- S-on (furnace running): "Moved while shooting: 14 of 16 planes have a frame smeared along one direction."
- S-after (started 5.7 min after the stop): "15 of 16 planes".
- Night 4's F-on 2, replayed again: "20 of 24 planes".
- The in-group detector names the axis: S-on's flagged members 29 along y, 3 along 45 degrees; S-after's 29 along y,
  1 along 135. The lowest member score is 0.26 in S-on and 0.69 in S-after.

**In the frames, absolutely** ([r14_abs.py](frame-blur/scripts/r14_abs.py), `abs-summary.txt`):
- Both blocks are A1's planes 1 to 16, so each plane has a still reference at the same focus: member 1 of A1 and of
  A3, shot 15 to 48 min after the furnace stopped under the standing hold.
- The measure is the blur reviewer's Qa, his code imported unchanged: detail along y against x, relative to the
  reference, median over the four colour planes; under 0.970 is smeared.
- A2 is the still null, not in the reference.

| Block | Frames | Qa median (p10, min) | Under 0.970 | Direction of the loss |
| --- | --- | --- | --- | --- |
| S-on, planes 1 to 8 | 32 | 0.832 (0.624, 0.396) | 32 of 32 | 73 degrees |
| S-on, planes 9 to 16 | 32 | 0.415 (0.259, 0.148) | 32 of 32 | 75 degrees |
| S-after (5.9 to 7.7 min after the stop) | 64 | 0.929 (0.851, 0.796) | 48 of 64 | 63 degrees |
| A2, still null | 64 | 1.017 (0.994, 0.954) | 1 of 64 | - |
| The ordinary Start (15 min settle) | 36 | 0.986 (0.862, 0.598) | 16 of 36: planes 1 and 2 only | 68 degrees |

- S-on's second half (from about 03:33:55, a minute into the forced call) is as deep as night 4's running furnace
  (0.37 to 0.40). Its first half is milder.
- **Length.** The blur reviewer's point measure (rb_n4points' functions, unchanged) has a floor of about 4 photosites
  here (A2: 3.9, p10 3.3, p90 4.3), against 0.95 on night 4's fixed-focus blocks. The reference here is the mean of
  two frames at each plane, not the median of eight at one plane. So it cannot size the smear on these through-focus
  blocks. Over that floor, S-on's second half reads 5.2 photosites (p90 8.6), and the crop's frame 8.7 at 71
  degrees. Night 4's 7.1 photosites along 87 degrees (the review's sixth pass) remains the length on record.
  MEASURED, with that limit.
- **Crop** ([crops/r14/still-A1-vs-furnace-S-on-plane12.png](frame-blur/crops/r14/still-A1-vs-furnace-S-on-plane12.png);
  `crop.json`):
  - plane 12 (focus 62 698), chosen by hand as the middle of S-on's forced half;
  - left, A1 member 1 (`frame-000045`); right, S-on member 1 (`frame-000045`, Qa 0.35);
  - native first-green lattice, 400 x 400, origin (y 2000, x 1800) in A1, (2003, 1798) in S-on (its integer shift);
  - the window chosen on A1 alone (the most detail along y);
  - one transform: linear over A1's 99.9th percentile (1 945 DN), the sRGB curve.
  The setae, sharp on the left, are drawn out into streaks on the right.

### 2. False cases: every still stack reachable (MEASURED; `summary.txt`)

Every stack replayed through candidate 10 with the switch on ([r14_summary.py](frame-blur/scripts/r14_summary.py)
over the replays' journals; earlier stacks from their stored replays):

| Set | Stacks | Lines spoken | Largest share the rule reads (whole stack) |
| --- | --- | --- | --- |
| Night 5, still: A1 to A3, B1 to B3, C1, C2, D1, D3, the product D1, the ordinary Start | 12 | 0 | A3: 10 of 32 planes (0.31); the 8-plane ones by members, at most 4 of 32 (the ordinary Start) |
| Night 4, still: C7 (frames kept); item 4 (stored replay) | 2 | 0 | item 4: 0.28 |
| The owner's four-shot captures in `D:\StrehlCaptures` with 8 or more four-shot planes (23 of the 154 capture folders; 596 GB read) | 23 | 0 | 0.25 (an 8-plane capture, 2 planes); the largest stacks 0.00 to 0.14 |
| Earlier: night 3's n1, day 2's held, dense and furnace stacks, the product, B1, B5, B7, night 2's N-stack and N-stack-2, g | 11 | 0 | 0.20 (night 2's N-stack, shot with the furnace running, not shown shaken) |
| Furnace running or after (night 3's n2 to n4, night 4's F-on 1 and 2, night 5's S-on and S-after) | 7 | 7 | 0.78 to 1.00 of the planes |

- **No owner's capture makes the report speak.**
  - Two of them (`stack-1796817766087-6379`, `-1796854665711-8919`) have no judged plane: their four-shot groups
    gave no witness tiles, so the report cannot speak there.
  - One has a stretch the rule would speak on if it were a capture by itself: `stack-1795947971615-23060` (2026-11-29,
    02:26 to 03:22, 216 planes). Its planes 23 to 73 (02:32 to 02:45) hold 26 of the stack's 30 flagged planes. A
    16-plane run inside them has 12 flagged (0.75). Whole, 30 of 216 (0.14): silent.
  - Its flagged members lose detail mostly along 45 degrees, not the beetle's y. The four-shot check refused groups
    for motion all through that capture (7 of 22 planes before the stretch, 34 of 51 in it, 64 of 143 after), so
    that does not confirm it.
  - There is no still frame at the same focus to score it against. Whether that stretch moved is **not shown**.
    UNVERIFIED.

### 3. The margin, and a failing input each way

**From 16 planes (the rule a default would carry):** half the planes with a smeared frame.

| | Share of planes |
| --- | --- |
| Weakest true case, whole stack | 0.78 (night 3's n4, 25 of 32) |
| Strongest still case, whole stack | 0.31 (night 5's A3, 10 of 32); 0.28 (item 4) |
| The line | 0.50 |
| Strongest stretch of 16 or more inside a still stack | 0.44 (A3), 0.41 (item 4) |
| Strongest stretch of 16 or more inside an owner's capture, unconfirmed | 0.75 (above) |

So whole stacks have 0.19 below the line and 0.28 above it. A stack whose movement starts or ends partway can sit
anywhere in between.

**From 8 to 15 planes:** one in four of the frames. The weakest true case is F-on 1 at 16 of 32. The strongest
still case is the ordinary Start at 4 of 32 (the 8-plane line is 8). Round 13's one frame of room against night
2's N-stack still stands.

**A failing input for the report, each way:**
- **A miss.** A shake that smears all four frames of a group alike. Plane 5 of F-on 1 (four frames at Qa 0.40 to
  0.42, not flagged) and the synthetic test `every_member_smeared_alike_is_not_seen` show it. So does a mild
  softness like A3's or item 4's, which flags a third of the planes or less. Also S-on's first half: Qa 0.83 against
  the still frames, but members smeared alike flag fewer of its planes. The report speaks there only because the
  second half is deep.
- **A false alarm.** A still stack whose four frames differ along one axis in half its planes for a reason other
  than movement. The candidate, never shown: fine periodic structure along one axis (a grating or a scale row)
  that the four pixel-shift positions render differently. No stored capture does it. A slide with a ruled
  grating, 16 planes, would test it.

### 4. The settle time

Smear against the minutes since the furnace stopped (Qa against still frames at the same focus; night 4 from the
review's `timeline.txt`, night 5 from this round):

| Minutes after the stop | Block | Median Qa | Share under 0.970 |
| --- | --- | --- | --- |
| running | night 4 F-on 1, F-on 2; night 5 S-on | 0.40, 0.37; 0.55 (0.83 and 0.42 by half) | all |
| 1.8 | night 4 A (after a 1-min run) | 0.94 (against n1) | 0.81 |
| 2.7 | F-off 1 | 0.970 | 0.53 |
| 5.3 | F-off 2 | 0.940 | 0.69 |
| 5.9 to 7.7 | night 5 S-after (after a 4.7-min run) | 0.93 (0.85 at 6 min, about 0.95 at 7.5) | 0.75 |
| 8.0 | F-off 3 | 0.938 | 0.66 |
| 9.2 | C1 (after a 1-min run) | 0.951 (against n1) | 0.69 |
| 10.6, 11.1, 11.8 | F-off 4, E, C2 | 1.019, 1.025, 1.000 | 0.03, 0.00, 0.09 |
| 13 to 25 | F-off 5 to 7, C3 to C7, D | 0.994 to 1.029 | 0.00 to 0.16 |
| 15 to 48 | night 5's arms under the stand | A2 1.017 | 0.02 |

- **What it says.** Every block within 9.2 minutes of a stop is soft, and every block from 10.6 minutes on reads
  still, on runs of 1 to 6 minutes, over two nights. Nothing was shot between 9.2 and 10.6 minutes, nor on night 5
  between 7.7 and 15. So the data put the end between about 9 and 11 minutes. A 12-minute settle would have
  covered every case seen. Shortening below 15 is not yet shown: one series a run length, one boundary.
  MEASURED / DERIVED.
- **Softness that is not the furnace.**
  - Night 4's A3, 53 minutes after a run: a third of its frames.
  - Item 4: mild, along y.
  - The ordinary Start of night 5, 15 minutes after its hold went on (23.5 after the long run): its planes 1 and 2
    (Qa 0.60 to 0.94), then still from plane 3, and plane 1 retaken for motion. Something in its first 30 seconds,
    perhaps the start itself (the focus approach, the camera's first exposures). UNVERIFIED.
  A shorter settle would not touch those.
- **The probe that would decide** (not run; about 25 minutes of rig time):
  1. One still block first, 8 groups at one plane, 1 s, after 30 minutes held. This is the reference.
  2. Force the furnace for 5 minutes, then stand the hold.
  3. From 7 to 15 minutes after the stop, 8-group blocks at the same plane back to back (about one a minute).
  4. Score each absolutely against the reference, with the report on.
  The answer is the first minute after which every block reads still. The settle would be that plus 2 minutes.
  A second call of 1 minute, the same way, would show whether a shorter run settles sooner: 20 minutes more.
- **The cost the owner pays today** is the settle on every stack. Round 4's (a) (a hold that stands between stacks)
  would pay it once a session (the rig lane's product finding). That removes more waiting than any shortening.

### 5. Rule 51: what is known and what is owed

- **Known.**
  - The checker's measure: 11 ms a plane on one core's worth of work, measured on a quiet host in round 10 (night 3's
    n1 and n3: +10 and +13 ms a plane, 4 to 5 % of the check).
  - Tonight's replays recorded 6 to 26 ms a plane (median) in their journals, but the host was shared with the
    expose-long renders, so those are not timings.
  - The render does no smear work. It reads the checker's journal and, only when a record stands, the capture's
    `events.jsonl` and receipts, once a render pass. That is milliseconds against minutes (DERIVED, the review's
    eighth pass), never timed.
- **Owed** (rule 51; none run here):
  1. The checker, off and on, default workers, quiet host: a typical stack (night 5's A1, 32 planes) and one that
     flags everywhere (S-on), with peak memory (rule 53). Round 10's figures are on an older build and have no
     memory figure.
  2. The render, off and on, both passes, GPU fold and CPU fold, `STREHL_FOLD_TRACE=1`: the same two stacks (the CPU
     fold on a full stack in a quiet window, not tonight).
  3. The desktop: interaction smoothness at a checker's end, off and on (the record is read and kept on the journal
     reader's thread, once).

### 6. Default on?

**Yes for the long band, after the owed timing cells; no short band.**
- From 16 judged planes, on by default.
- The short band (8 to 15) stays behind the switch, as round 13 said.

**The evidence:**
- The report spoke on all 7 furnace-running or just-stopped stacks, at 0.78 to 1.00 of the planes. The frames are
  smeared by the absolute measure: Qa 0.37 to 0.55 while the furnace runs, 0.93 within 8 minutes after.
- It stayed silent on all 48 other stacks, the owner's 23 among them, whole stack.

**The limits:**
- Every true case is the beetle and the furnace.
- Stillness is absolute only on the beetle (night 4's C7, night 5's arms). The owner's captures are silent, not
  scored.
- One owner's stretch is unconfirmed (section 2).
- The report misses a shake alike in every frame and mild softness.
- It speaks only from 16 planes.

**The words the owner would read** (unchanged from round 12; the Checks row and the capture's summary):
> Moved while shooting: 14 of 16 planes have a frame smeared along one direction. Fine detail is likely reduced.

A proposal, not built: add what to do.
> Moved while shooting: 14 of 16 planes have a frame smeared along one direction, so fine detail is likely
> softer. Re-shoot when the stand is still, for example with the heating held and settled.

### Labels (round 14)

| Claim | Label |
| --- | --- |
| The report speaks on S-on (14 of 16), S-after (15 of 16), F-on 2 (20 of 24), reproduced | MEASURED |
| S-on and S-after are smeared against still frames at the same focus (Qa 0.55 and 0.93; A2 1.017) | MEASURED |
| The point measure cannot size the smear on night 5's through-focus blocks (a floor of about 4 photosites) | MEASURED |
| Silent on 12 still stacks of night 5, 2 of night 4, 23 owner's captures and 10 earlier stacks | MEASURED |
| The owner's 02:32 to 02:45 stretch on 2026-11-29 moved | UNVERIFIED |
| Whole-stack margin: 0.31 still, 0.50 line, 0.78 true | MEASURED (one subject's true cases) |
| The furnace's smear ends between about 9 and 11 min after a stop | MEASURED (two nights) / DERIVED |
| The render's added reads are small | DERIVED (not timed) |
| Default on for the long band | ARGUED, pending the owed rule 51 cells |

## Round 15: the report on by default from 16 planes, prepared for install

The review of round 14 (`impl/review-blur` at 957331027, merged): the default-on case for 16 planes or more stands,
and no failing case was found. The settle stays at 15 minutes until the probe runs. The owner's 2026-11-29 stretch
did move. Main 28e5c599d (candidate 10's code) merged first. Code `b4bf4cd92`.

### 1. The switch

`STREHL_FOLLOW_SMEAR` now accepts:

| Value | What happens |
| --- | --- |
| unset, empty or `auto` (**the default**) | `strehl follow` measures every four-shot group; the line is given from 16 judged planes (half with a smeared frame) |
| `on` | the same, and from 8 to 15 planes (one smeared frame in four), as the switch's `on` did before |
| `off` | nothing measured, recorded, read or said: the behaviour before this change |
| anything else | said once ("... is not auto, on or off: the smear check is off for this capture; every other check runs as usual"), then as `off` |

- The desktop strips every inherited `STREHL_*` from a render. Unset would then read as the default, so the
  desktop now tells each render its own mode, `off` included (`capture_checks::render_env`). The checker still
  gets the desktop's value as it was set.
- Declared in `scripts/check-defaults.py` with `STREHL_CAPTURE_CHECKS` (kind `control`, `verified="code"`). The
  script's undeclared count goes from 31 to 29. It still fails on the base's other 29 and on its own partition sum,
  as it did before this change.
- **No pixel changes.** The report only reads and prints. Smoke masters from this build with the switch unset are
  in section 5.

### 2. The second sentence, only where it is true

From the capture's own record of its holds (`events.jsonl`: `hold_applied`, `holds_settled`, and the end's `holds`
summary with the host's `held` verdict):

| What the record shows | The line |
| --- | --- |
| Every hold applied was held and settled for every shot | the line as today, nothing added |
| A hold was applied and failed, was never settled, or was released or marked before the last shot (the host's `held: false`), or the capture stopped before its summary with a hold failed | the line, then "Heating was not held and settled for this capture and is the likely cause: re-shoot with it held and settled." (the hold's own name; several are listed with "were ... are") |
| No hold event at all | the line as today, nothing added |

- **What the record cannot tell apart.** A capture with no hold event may come from a rig that defines no hold,
  from a defined hold that was switched off or does not apply at that exposure (the host journals only the holds
  it applies), or from a survey-kind run (which takes no holds). So the second sentence is left out in all three.
  Night 5's furnace blocks were survey runs: they would read the line alone.
- Tests: `the_hold_sentence_names_a_hold_that_was_not_held_and_settled` covers held and settled, no hold, failed,
  not settled, marked, a stopped capture, and the owner's whole line.
- The sentence is added wherever the line is read: the render (`recorded_words`), the checker's own output, and the
  desktop's end of checking (`settle_in`).

### 3. Where the owner sees it

- **Capture, the checker's activity.** When the capture's checking finishes, its summary in the Checks activity
  ends "... · Moved while shooting: 14 of 16 planes have a frame smeared along one direction. Fine detail is likely
  reduced." (`activity.rs`, from `Progress::smear_words`, set once at the checker's end).
- **Stack, Checks.** A row "Moved while shooting" with the fact after it, marked Look (`run_record::checks_of`,
  from the render's `moved` line).
- **Library.** The same row in each render's stored record: the subject page's render rows, the Library's cards,
  Export's checks.
- **Below 16 judged planes, without `on`:** none of these. The checker's end reads the record under the default and
  gets nothing. The render prints no line, so there is no row. Tests:
  `by_default_only_a_stack_of_sixteen_planes_or_more_speaks` (engine and desktop).

### 4. Tests and checks (MEASURED)

- strehl-cli lane tests 26 passed, 1 ignored. strehl-ui 1 841 passed, 58 ignored.
- New tests:
  - the default from 16 planes, and the short band only with `on` (engine and desktop);
  - off reads nothing, and the render is told `off`;
  - the switch's values;
  - the three hold cases and their variants.
- Clippy: strehl-ui exit 0; strehl-cli the base's 37 error lines only, none in the lane's files.
- rustfmt clean on the touched files.

### 5. No pixel changed; the default end to end (MEASURED)

**Build.** `strehl 0.1.0-alpha.6 (b4bf4cd92…)`, release, with "Compiling strehl-cli" in its log. A copy is kept at
`C:\strehl-scratch\impl\frame-blur\bin\strehl-cli-r15.exe` (the desktop beside it, `strehl-desktop-r15.exe`) for the timing script.

**Smoke masters.** The product stack under the desktop's default four-shot settings, GPU fold, GPU lock, a fresh
private cache, `STREHL_FOLLOW_SMEAR` unset (the new default), 36.8 GB free before:

| Arm | Master | `moved` lines |
| --- | --- | --- |
| default | `dbbd6f27…` | 0 |
| `STREHL_PIXEL_SHIFT_OFFSETS=witness` | `8a3fde3a…` | 0 |

Both equal candidate 10's. The capture was unchanged.

**The default, by `strehl follow` with the switch unset** (fresh private caches; captures unchanged):
- S-on: "Moved while shooting: 14 of 16 planes ...".
- F-on 2: "20 of 24 planes ...".
- C7 (8 still planes): "nothing to report (fewer than 16 judged four-shot planes, or under half of them with a
  smeared frame; ...; STREHL_FOLLOW_SMEAR=on also judges stacks from 8 planes)".

**Off.** F-on 2 with `off`: no `moved` line, and no `smear` field in the journal.

### 6. The timing script (written, not run)

[r15_timing.py](frame-blur/scripts/r15_timing.py), one command:
`python -I r15_timing.py` (`--reps 3` by default; `--only A,B,C,D`). It reports cell by cell in `report.md`, with
every run in `results.jsonl`.

- **Executables.** The copies in `C:\strehl-scratch\impl\frame-blur\bin\` from this build: the engine
  `strehl-cli-r15.exe`, the desktop `strehl-desktop-r15.exe` and its release test binary
  `strehl-ui-tests-r15.exe`. The script builds nothing.
- **Stacks.**
  - Typical: night 5's A1, 32 planes, silent.
  - Trigger: S-on, 16 planes, the furnace running; the report speaks.
  - These are also the CPU fold's stacks. The product stack peaks near 42 GB private on the GPU fold (rule 53's
    record), against this PC's 62 GB and the 35 GB free floor, so it is not rendered on the CPU fold.
- **Arms.** `off` against the default (`auto`, unset), alternated off, auto, auto, off, off, auto. Host load, free
  memory, Wow.exe and the quiet flag are recorded before every run.
- **Cells:**
  - A: the checker, wall time, per-plane check and measure, peak private bytes and working set;
  - B: both render passes, GPU fold (GPU lock) and CPU fold, `STREHL_FOLD_TRACE=1`, peaks, masters compared;
  - C: one render with a stored verdict (the checker's cache, GPU fold): the line under `auto`, none under `off`,
    masters equal;
  - D: the desktop, (1) its added work at a checker's end, timed by the ignored release test
    `the_checkers_end_timed`, and (2) the Stack station's smoothness on cell C's two saved renders (with and without
    the row) through `scripts/check-smoothness.py`.
- **Rule 54.** A cell with fewer repeats than planned is marked INCOMPLETE and never filled from another run.
- **Not yet shown:** that the desktop opens D(2)'s synthesized one-run catalog. If it does not, the cell reports
  "not run" with the error.

### Labels (round 15)

| Claim | Label |
| --- | --- |
| Default from 16 planes; `on` adds 8 to 15; `off` is the old behaviour | VERIFIED (tests) |
| The hold sentence only where the capture's record shows a hold not held and settled | VERIFIED (tests) |
| The record cannot tell "no hold defined" from "a hold switched off" or a survey run | VERIFIED (code: the host journals only holds it applies) |
| No pixel changes | MEASURED (smoke masters, section 5) |
| Timing cells | not run (owed, script ready) |

## Round 16: "not confirmed" for an unconfirmed hold; the timing script before it runs

The review's eleventh pass (`impl/review-blur` at 8712d8d65, merged): round 15 fit to install. Two changes.

### 1. The hold sentence

- **Why.** Night 4's item 1 stacks were taken over standing holds that the host could not confirm settled
  (`hold_marked`, reason `over_unsettled`; summary `held: false`), though they settled before the first frame.
  Round 15 called that "was not held and settled ... is the likely cause".
- **Now:**
  - **Firm** ("... was not held and settled for this capture and is the likely cause: re-shoot with it held and
    settled."): the record shows the hold failed (applied not held, summary outcome not held, or marked `failed`),
    or never settled.
  - **Not confirmed** ("... was not confirmed held and settled for this capture and may be the cause: re-shoot with
    it held and settled."): the hold was held and settled, but the host marked it for another reason
    (`over_unsettled`, a lost desktop), a watchdog released it at a time the host does not know, or the summary
    says `held: false` with no other cause.
  - Nothing, as before, when every hold was held and settled or the record shows no hold.
- **Test.** `the_hold_sentence_names_a_hold_that_was_not_held_and_settled` now holds item 1's sequence (an adopted
  hold, the `over_unsettled` mark, settled, summary `held: false`): it gets "not confirmed ... may be the cause" and
  not "likely". A mark with reason `failed` stays firm. Round 15's code gives item 1 the firm sentence (the
  review's eleventh pass, its table of records). That is the failing input; round 15's binary was not run again here.
- **Checks** (MEASURED): strehl-cli lane tests 26 passed, 1 ignored; strehl-ui 1 841 passed, 59 ignored; clippy:
  strehl-ui exit 0, strehl-cli the base's 37 error lines only (none in the lane's files); rustfmt clean.

### 2. The timing script, per the review

[r15_timing.py](frame-blur/scripts/r15_timing.py), still one command (`python -I r15_timing.py`), not run.
- **Candidate 10 as a third arm.** The packaged `strehl-cli.exe` (scratch copy `bin\strehl-cli-c10.exe`), arm
  `c10`, `--c10-reps` (1) per cell and stack, for rule 53's memory figures and the masters. Candidate 10's desktop
  is also run once in D (2).
- **A cold first run** per cell and stack, reported apart, never counted.
- **The CPU fold** sets `STREHL_RESTORE_DEVICE=off` with `STREHL_GPU_FOLD=off`.
- **One GPU queue ticket for the whole run.** Each GPU-fold render waits for older tickets and the lock; a lock held
  over 2 h is reported, never broken.
- **Load.** CPU load over one second, free memory, Wow.exe and Strehl processes the script did not start are recorded
  before and after every run. A run is **not counted** when Wow.exe runs, the CPU load exceeds `--load-limit` (10 %
  by default) before or after, or another Strehl process runs. It is marked and named in the report.
- **The quiet flag.** If it is absent at the start, the script stops with a message and creates nothing (VERIFIED: run
  once without the flag).
- **Peak memory** is the engine process's own; the render and checker spawn no child; D (1) times a test binary.
- **Executables.** Rebuilt at this round's code and copied to `C:\strehl-scratch\impl\frame-blur\bin\`, hashes in
  `results/r16/bin-sha256.txt`.

## Round 16, 2026-12-14 06:11 to 06:44: the rule 51 timing (MEASURED)

`r15_timing.py` at 5710db1bf, one command. The engine is round 16's `strehl 0.1.0-alpha.6 (e2ed798cfc22)`; the
replaced build is candidate 10's packaged engine and desktop (hashes in `results/r16/bin-sha256.txt`).

**Host.** The root's quiet flag was up from 06:11. The owner's input was idle 7 h (25 143 s at the start, 27 064 at
the end, so no input during the run). CPU load was 1 % at the start; 39.6 GB was available at the start and 35.8 at
the end; no Wow.exe. The owner's receiver (`Strehl.exe`, pid 23184) was running and idle throughout.

**Not counted:** a run is not counted with Wow.exe, CPU over 10 % before or after, a Strehl process started during
the run, or more than 1 s of the receiver's CPU during it.
- A first start (06:11:58) excluded the idle receiver by name, so every run read "not counted". It was stopped by
  this lane after cell A's first stack and changed to watch the receiver's CPU time. Its console is kept as
  `results/r16/timing/aborted-first-start.console.txt`. Nothing from it is used.
- In the run itself, 2 runs were not counted: B, trigger, CPU fold, `off` run 5 (CPU 24 % after), and C, `auto` run
  3 (CPU 10 % before). So those two cells are **incomplete** at 2 of 3 counted (rule 54), and nothing was filled
  in. Every other cell has 3 `off`, 3 `auto` and 1 `c10` counted, plus one cold run reported apart.

**Memory rule.** A1 started its CPU fold at 35 GB or more, so B1 was not needed. The CPU fold set
`STREHL_RESTORE_DEVICE=off`.

Results: `results/r16/timing/report.md` (cell by cell), `analysis.txt` (medians, ranges, differences),
`results.jsonl` (every run).

### The figures

Seconds are medians of the counted runs; "auto - off" is the median of every pairing of counted runs, with its
range. `auto` is the switch unset (the new default), `off` the old behaviour on the same build, `c10` candidate 10.

| Cell | Stack, fold | off | auto | auto - off | auto - c10 | Peak private / working set (auto) | Masters, all arms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A checker, whole | A1, 32 planes | 9.23 s | 9.63 s | +0.40 s (+4.3 %; +0.40 to +0.41) | +0.20 s | 3.8 / 3.6 GB | - |
| A checker, a plane | A1 | 0.276 s | 0.287 s | +0.011 s (+4.0 %) (the measure itself 0.0107 s) | +0.012 s | | |
| A checker, whole | S-on, 16 planes | 4.61 s | 4.61 s | +0.19 s (+4.1 %; -0.01 to +0.40) | 0.00 s | 2.8 / 2.6 GB | - |
| A checker, a plane | S-on | 0.267 s | 0.279 s | +0.013 s (+4.8 %) (measure 0.0106 s) | +0.009 s | | |
| B render | A1, GPU: pass 1 / pass 2 | 6.0 / 13.2 s (corrected after the review: first written 5.9 / 13.0) | 5.9 / 13.0 s | -0.1 / -0.1 s (-1.7 / -0.8 %) | -2.6 / -0.2 s | 30.6 / 15.0 GB | `4a6aeac4` |
| B render | A1, CPU: pass 1 / pass 2 | 11.9 / 47.6 s | 11.9 / 47.4 s | 0.0 / -0.1 s (0.0 / -0.2 %) | -0.1 / -0.1 s | 31.5 / 30.3 GB | `4a6aeac4` |
| B render | S-on, GPU: pass 1 / pass 2 | 7.6 / 11.6 s | 7.5 / 11.4 s | -0.1 / 0.0 s (-1.3 / 0.0 %) | -0.1 / -0.2 s | 30.7 / 15.5 GB | `ea7e9cea` |
| B render | S-on, CPU: pass 1 / pass 2 (off 2 of 3) | 14.1 / 31.2 s | 14.2 / 30.6 s | +0.1 / -0.6 s (+0.7 / -1.9 %) | -0.1 / -1.0 s | 28.6 / 27.8 GB | `ea7e9cea` |
| C render with a stored verdict | S-on, GPU: pass 1 / pass 2 (auto 2 of 3) | 7.3 / 11.6 s | 7.4 / 11.7 s | +0.05 / +0.05 s (+0.7 / +0.4 %) | +0.2 / -0.35 s | 31.0 / 15.8 GB | `ea7e9cea` |

- **The trace.** Each render's `fold trace` stages are in its `render.log`; the fold's own totals are in
  `analysis.txt`. Auto against off: -4 to +2 % per pass, within the runs' spread. Nothing in the trace moves with
  the switch.
- **The cold runs** (not counted) read their stacks from the drive: A1's checker 9.63 s, its GPU render 28.1 s, its
  CPU render 68.2 s, against 9.2, 25.1 and 66.0 s warm.
- **Candidate 10's first GPU pass on A1** read 8.5 s against 5.9: one run, the first c10 run after the r15 runs. The
  second passes agree (13.2 against 13.0).
- **Masters.** In every cell the three arms and the cold run share one master: A1 `4a6aeac4…` (GPU and CPU fold
  alike), S-on `ea7e9cea…`. These are the review's.
- **`moved` lines.** C's `auto` runs print one; its `off` and `c10` runs none. B prints none in any arm (no stored
  verdict).

**D, the desktop.**
1. The checker's end (`settle_in`, five times on each stack's checker cache): off 0.00 ms each time (it returns
   before any read); auto 3.4 to 8.0 ms (A1) and 2.1 to 6.0 ms (S-on). This runs on the journal reader's thread,
   not the UI thread.
2. Smoothness, the Stack station on the trigger stack's two saved renders: round 16's desktop off, auto, auto, off,
   and candidate 10's desktop once.
   - All five runs exited 0, and the synthesized one-run catalogue opened.
   - The auto run's screenshot shows the Checks row "Moved while shooting: 14 of 16 planes have a frame smeared along
     one direction. Fine detail is likely reduced." with the Look mark (`crops/r16/stack-station-moved-row.png`).
   - `check-smoothness.py compare`: r15 off against r15 auto, twice, and c10 against r15 auto, exit 0 each (no
     regression). For example scrub latency p95 17.65 against 17.22 ms, p99 31.89 against 30.18; frame time p99
     1.30 against 1.72 ms, within the gate.

### Rule 51's answer

- **Switched off, it costs nothing.**
  - The checker measures nothing: no `smear` field, and A's off runs match c10's (9.23 against 9.43 s, 0.276 against
    0.276 s a plane).
  - The render makes no read for it (`recorded_words` returns first) and prints nothing.
  - The desktop's end returns in 0.00 ms.
  - Masters are equal to candidate 10's on both folds.
- **Switched on (the default).**
  - The checker: +0.011 to +0.013 s a plane (+4.0 to +4.8 %), the measure's own 10.6 to 10.8 ms, the same on the
    stack that flags everywhere. It runs during capture, between frames, off the render. Its peak memory is up 0.1
    GB (3.8 against 3.7 GB private).
  - The render: no measurable change on either pass or fold, with or without a stored verdict (every difference
    within -2.6 to +0.8 s of the runs' spread, and the medians -1.9 to +0.7 %). Peak memory is within the runs'
    spread (about 31 GB private on the GPU fold, 28 to 32 GB on the CPU fold, in every arm).
  - The desktop: 2 to 8 ms once at the checker's end, off the UI thread; smoothness no regression.

**Kept for the review (rule 55), deleted after it re-read them (review `4f29d757c`); every render log, the cell A
logs, the smoothness results and the console are in `results/r16/timing/`:** `C:\strehl-scratch\impl\frame-blur\timing-r16\` (5.3 GB: every render's log and
fold trace, the cell A logs, D's five smoothness folders with their traces and screenshots, `results.jsonl`) and
the executables in `C:\strehl-scratch\impl\frame-blur\bin\`. The captures were only read, and their listings were
unchanged.

## Round 17, 2026-12-14: night 5's ordinary Start, measured

The question: night 5's ordinary Start waited its own heating hold's full 900 s settle. If it is soft, the owner's
normal path is affected. Captures read only. No render, no timing. Script
[r17_abs.py](frame-blur/scripts/r17_abs.py); results `frame-blur/results/r17/`; round 14's per-frame rows in
`results/r14/abs.json`.

### 1. What the rig record claims

`rig-night5.md` (main), Part 5, quoted:
> "Plane 1 was retaken once ("witness tiles disagree locally by 0.81 px at p99 (limit 0.51): motion, a focus slip or
> a wrong member"). The furnace had run until the hold went on at 03:45:36, and this retake was 15 minutes later."

The measure there is the four-shot check's own: where the four frames lie against each other (witness tiles'
local disagreement), not their detail. The record does not call the capture soft. The softness figures were round
14's (section 4 of that round: "its planes 1 and 2 (Qa 0.60 to 0.94), then still from plane 3"). No review
re-measured them.

### 2. The measure on its frames (MEASURED)

**The report.** Candidate 10's checker, `STREHL_FOLLOW_SMEAR=on` (round 14's replay): 8 judged planes, 3 with a
flagged frame (planes 1, 2 and 4), 4 flagged frames of 32. **Silent**: the short band's line is 8 of 32. Under the
default it is silent too (fewer than 16 planes).

**Against still frames at the same focus and exposure** (round 14's measure, the blur reviewer's Qa, unchanged):
- **The reference.** The ordinary Start's 8 planes are A1's first 8 (62 599..62 662, step 9, 1 s). At each plane
  the reference is the mean spectrum of A1's and A3's member 1, shot 15 and 48 min after the furnace stopped under
  the stand.
- **The null.** A2 against the same reference: median 1.017, p10 0.994, minimum 0.954; 1 of 64 frames under 0.970.

| Planes (time after the hold went on) | Frames | Qa, each member | Under 0.970 |
| --- | --- | --- | --- |
| 1, first group (15.0 min) | 4 | 0.60, 0.78, 0.89, 0.87 | 4 |
| 2 (15.2 min) | 4 | 0.83, 0.90, 0.90, 0.93 | 4 |
| 1, the retake the stack uses (15.4 min) | 4 | 0.85, 0.94, 0.92, 0.96 | 4 |
| 3 (15.5 min) | 4 | 0.98, 0.97, 0.94, 0.95 | 2 |
| 4 to 8 (15.7 to 16.2 min) | 20 | 0.95 to 1.07, median 1.02 | 1 |

- **The direction.** On the soft frames the loss is along 74 to 87 degrees (near the sensor's y), the furnace
  shake's axis.
- **The length** is not measurable here. The point measure's reference is the mean of two frames, A1 and A3, that
  lie 5 to 7 lattice px apart. Each frame's phase correlation locks onto one or the other: shifts cluster at
  (3, -6) and (-2, 1). That also explains round 14's floor of about 4 photosites. The spectral Qa does not depend on
  the shift.
- **Focus offset and drift.** Planes 4 to 8 read 0.95 to 1.07, rising with the plane exactly as A2's do (1.00 to
  1.05), so there is no focus offset against the reference. Image drift between 02:46 and 04:00 is a few lattice
  px, which Qa does not see.
- **So:** the first 25 seconds of the capture are soft (planes 1 and 2 and plane 1's retake; median Qa about 0.88)
  and the rest is still.

**A control for the start itself.** The product D1 (03:28) began the same way: a 128-unit approach, then its first
exposure about 25 ms after the focus move, as here. Scored against the survey D1 at the same planes and exposure
(5 s), with D3 as the null (0.96 to 1.05): its plane 1 reads 1.05 to 1.06, and every plane 0.98 to 1.06. The
product path's start, with no furnace for 57 min, is still. The approach move alone does not soften the first plane.

### 3. The furnace before it (`rig-night/results/night5/thermostat.jsonl`, every 30 s, and the capture's journal)

| Time | Event |
| --- | --- |
| 03:32:35 to about 03:37:15 | the long run: S-on's forced call (Heat 23 from 03:32:53), on until the stand stopped it (first idle read 03:37:23) |
| 03:43:00 to 03:44:59 | S-after, 5.8 to 7.7 min after that stop: soft throughout (median Qa 0.93, 48 of 64 under 0.970) |
| 03:45:1x | the stand released; Heat 21; the burner on (reads 03:45:26 and 03:45:30) |
| 03:45:36.8 | the ordinary Start's hold applied (Heat 15); the burner off by the next read (03:45:59) |
| 04:00:36.8 | `holds_settled`; the approach |
| 04:00:39.9 | the first exposure |

- So the capture began **15.0 min after a short call of 45 s or less** (the hold went on while it ran and stopped it
  within 22 s), and **23.4 min after the long forced run**.
- It is **not** simply a block shot some minutes after a forced run. S-after was 6 to 8 min after the long run and
  soft through all 16 planes. This capture is three times as long after that run, and only its first 25 seconds
  are soft.
- After a short call night 4 read soft at 9.2 min (C1) and still from 11.8 (C2). This capture, at 15 min, is still
  from its third plane.

### 4. The answer

It does not contradict "still from about 11 minutes after the furnace stops": from its third plane (15.5 min) the
capture is still. Its soft first 25 seconds are a start-of-capture effect that the furnace's decay does not explain,
since the furnace clock barely moves in those 25 s. The product D1's start, made the same way, is still. The cause
is not known (UNVERIFIED).

Nor does it show the settle clock starting late. Here the hold went on while the burner ran and stopped it within
22 s, so the 900 s settle counted from the stop. A hold applied while the furnace runs on would give less than 15
minutes of stillness, but this capture does not show that.

### Labels (round 17)

| Claim | Label |
| --- | --- |
| The rig record claims a retake for motion, by the four-shot check's positions, not softness | VERIFIED (quoted) |
| The ordinary Start's planes 1 and 2 (and plane 1's retake) soft, planes 3 to 8 still, against a null of 1.017 (min 0.954) | MEASURED |
| The report is silent on it (8 planes; 4 of 32 frames) | MEASURED |
| The product D1's first plane, after the same approach, is still | MEASURED |
| The furnace stopped 15.0 min before the first shot (a call of 45 s or less) and 23.4 min after the long run | MEASURED (thermostat every 30 s) |
| The soft start's cause | UNVERIFIED |
