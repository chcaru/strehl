# Night 6 analysis (2026-12-15): the furnace settle and the bathroom fan

An analysis lane. No rig, no install, no render, no product code. Captures read only. Worktree
`C:\strehl-scratch\impl\wt\night6-analysis` (`impl/night6-analysis`, from main 0482bbfcc). Scripts,
results and pictures in [night6-analysis/](night6-analysis/). The rig lane's record is `rig-night6.md`
on `impl/rig-day2` (6c42d6e41); its first look is treated as claims to test.

## The answers

1. **Settle: 13 minutes would cover every case on record, with about 3 minutes to spare.** The beetle's
   frames are soft up to 10.1 minutes after a furnace stop and as still as they ever get from 10.3 to
   11.2 minutes on, on two nights that measured the boundary (night 4, fan on; night 6, fan off). The
   latest smear anywhere is night 6's at 10.06 minutes (one frame at Qa 0.76). Night 3's inferred clock
   puts one at 10.8. 13 minutes is 2.9 minutes past the latest smear on a measured clock, 2.2 past night
   3's, and 1.8 past the first wholly still block tonight. It saves 2 minutes a capture. A larger saving
   lies elsewhere: a hold that stands between stacks, and no settle when the furnace has not run.
   DERIVED from MEASURED.
2. **The fan: the data cannot tell.** Tonight's 32-plane arm sits between the two fan-on nights' arms of
   the same plan on five of six measures. Night 3's arm (fan on) reads as still as tonight's or stiller
   on four of them. On the sixth, the four-shot residual, tonight reads the least still of the four.
   Tonight's fixed-focus blocks are stiller than night 4's on every measure, but night 4 is one night,
   and the framing and focal plane moved between those nights. One night against two or three cannot
   show an effect smaller than the nights' own differences. A same-night alternation would settle it
   (section 3.4).

## 1. Inputs, build and the checker's identity

- **Captures** (read only; listing unchanged after every replay, `results/replay/replays.txt`):
  - night 6: P1 to P5 `caps\night6\stack-17973{31704885,31825682,31945229,32064637,32186112}-52011`, arm
    A `-1797332251494-52011`, arm B `-1797332491436-52011`;
  - night 5: A1 `-1797245186087`, S-on `-1797247975739`, the ordinary Start `-1797248726810`;
  - night 4: C7 `-1797160264562-33580`, F-on 2 `-1797164725806-33580`;
  - night 3: n1 `-1797077710177-12054`.
- **Stored rows** for frames since deleted: night 4's every block (the review's `lane-rows` folder under
  `reviews/frame-blur/results/night4/`, verified equal to its measure on C7 and F-on 2), night
  5's S-after and A2 (`frame-blur/results/r14/abs.json`), night 5's A2, A3, B1 to B3 checker journals
  (the rig lane's candidate 10 replays).
- **Checker:** the packaged candidate 14, `strehl-cli.exe` `7842bc6b…`, `strehl 0.1.0-alpha.6
  (desktop-d8ec74bdbf584e08)`. Replays by [n6_replay.py](night6-analysis/scripts/n6_replay.py) (the
  lane's `r5_replay.py` plus `STREHL_WARPMAP` into the replay's own scratch), `STREHL_FOLLOW_SMEAR=on`,
  a fresh private cache each, deleted after.
- **Did the checker's measure change from candidate 10 to 14?** The source diff of `follow-smear.rs`
  touches only the switch, the words, the hold sentence and the stored record, not the per-group
  measure. Replayed: candidate 14 gives the same member scores, anisotropies, axes, flags, verdicts and
  witness shifts as candidate 10's journals for night 5's A1 and S-on (largest difference 0.000000), and
  as the rig lane's journals for all seven night 6 captures and night 4's C7 and F-on 2
  (`results/checker-same.txt`). So night 5's recorded A2, A3, B1 to B3 numbers are the same measure.
  VERIFIED.
- **Frame measure:** [n6_measure.py](night6-analysis/scripts/n6_measure.py) imports the blur reviewer's
  `rb_measure.my_measure` and the lane's `fb_measure` unchanged (only the temporary folder differs) and
  keeps a native 1024 px crop of the first green lattice per frame. Archives restored by candidate 10's
  `strehl-raw-archive.exe` (`aab57bf8…`, also candidate 9's), read with rawpy, `raw_image_visible`
  copied inside the context. 832 frames.
- **Reproduction first** (`results/settle.txt`, section 1): C7 against all of C7 median 1.0023, p10
  0.9857, min 0.9764; F-on 2 against C7 0.3686, 0.2673, 0.1406; ratio all-of-C7 over C7's first group
  1.0102. Each equals the sixth review pass to the third decimal. S-on against A1 0.566, as the tenth
  pass. VERIFIED.

### Same beetle, moved framing ([n6_scene.py](night6-analysis/scripts/n6_scene.py), `results/scene.txt`)

- Arm A's 32 focus positions and exposure equal A1's; tonight's probe sits at 62 739 like night 4's
  blocks.
- The beetle and its framing are the same by eye
  ([pictures/overview-4.png](night6-analysis/pictures/overview-4.png): C7, P5, A1 and arm A at plane 16;
  orientation only). VERIFIED.
- **But the image moved between nights.** Arm A against A1: (-14.4, +5.7) lattice px, the same at every
  plane. P5 against C7 at 62 739: (-41.9, +14.3). C7 against night 3's n1: (+17.9, +1.0). MEASURED.
- **And the focal plane moved.** Arm A against A1 at the same plane reads Qa 1.048, rising with the
  plane (0.98 at plane 1, 1.05 to 1.10 later), against A1's own leave-one-member-out 1.000. Tonight's P
  blocks read 1.17 to 1.24 against C7. MEASURED. So **absolute Qa does not carry across nights**; every
  Qa below is against a still reference of the same night and focus.

## 2. Question 1: the settle

### 2.1 Measures, nulls and failing inputs (`results/settle.txt`)

Primary measure: the blur reviewer's absolute Qa (detail along y against x, relative to a still
reference at the same focus, median over the four colour planes). Under 0.970 is soft.

| Control | Result | Label |
| --- | --- | --- |
| Null: each still block against its own other seven groups | C7 1.003 (min 0.974); P3, P4, P5 1.000 to 1.001 (min 0.982 to 0.984); no frame under 0.970 | MEASURED |
| Failing input: F-on 2 (furnace running) against C7 | 0.369, every frame soft | MEASURED |
| Failing input: S-on against A1 | 0.566, every frame soft | MEASURED |
| Fooled: a block against itself | P1 reads 1.006 against its own groups (p10 0.966): a shake alike in a whole block is invisible to a self-reference | MEASURED |

Tonight's reference for P1 to P5 is the other late blocks (P3 to P5, leaving the scored block out). Two
cross-checks: arm A's two planes either side of 62 739 (62 734 and 62 743, 18 min after the stop), and
night 4's C7.

| Block | Minutes after the stop | Qa vs late blocks: median, p10, min, share < 0.970 | vs arm A: median, share | Checker flags | Lane rule 2 | Reviewer's M |
| --- | --- | --- | --- | --- | --- | --- |
| P1 | 7.4 to 8.2 | 0.940, 0.903, 0.776, 0.91 | 0.936, 0.91 | 11 of 32 | 0.344 | 0.250 |
| P2 | 9.2 to 10.1 | 0.947, 0.906, 0.758, 0.72 | 0.943, 0.75 | 13 of 32 | 0.406 | 0.281 |
| P3 | 11.2 to 12.0 | 1.000, 0.992, 0.983, 0.00 | 0.995, 0.00 | 0 | 0 | 0 |
| P4 | 13.2 to 14.0 | 0.999, 0.989, 0.982, 0.00 | 0.995, 0.00 | 0 | 0 | 0 |
| P5 | 15.2 to 16.1 | 1.004, 0.994, 0.985, 0.00 | 0.998, 0.00 | 0 | 0 | 0 |

- The direction of the soft frames' loss is 92 to 94 degrees (near the sensor's y), as on earlier
  nights.
- Against C7 every block reads 1.17 to 1.24 (the moved focal plane), but P1 and P2 sit 0.95 of P3 to P5
  there too, so the step does not depend on the reference.
- P3 to P5 read the same against arm A (0.995 to 0.998): no further gain from 11 to 18 minutes beyond
  0.003.
- Times are the group's arrival (the buffered event), up to about 8 s after its first exposure. The
  clock is the first idle thermostat read (02:41:22); the stand went on 14 s earlier. MEASURED.

### 2.2 Every block with a known time since a stop

Figure: [pictures/decay.png](night6-analysis/pictures/decay.png), drawn by
[n6_plot.py](night6-analysis/scripts/n6_plot.py).

Each night against its own still reference. Night 4's stored rows are rescaled to all of C7 (x 1.0102)
or, for A and C1 to C6, to n1 / 0.917, as the review's timeline did. Night 5's are round 14's against A1
and A3 member 1.

| Minutes after the stop | Night, block (run before it) | Median | p10 | min | Share < 0.970 |
| --- | --- | --- | --- | --- | --- |
| 2.5 to 3.3 | 4, F-off 1 (4.8 min forced) | 0.980 | 0.928 | 0.900 | 0.47 |
| 5.1 to 5.9 | 4, F-off 2 | 0.949 | 0.861 | 0.807 | 0.69 |
| 5.8 to 7.6 | 5, S-after (4.7 min) | 0.929 | 0.851 | 0.796 | 0.75 |
| 7.4 to 8.2 | 6, P1 (5.3 min forced) | 0.940 | 0.903 | 0.776 | 0.91 |
| 7.7 to 8.5 | 4, F-off 3 | 0.948 | 0.867 | 0.810 | 0.66 |
| 8.9 to 9.7 | 4, C1 (1 min natural; lamp confound) | 0.951 | 0.869 | 0.787 | 0.69 |
| 9.2 to 10.1 | 6, P2 | 0.947 | 0.906 | 0.758 | 0.72 |
| 10.3 to 11.2 | 4, F-off 4 | 1.029 | 1.003 | 0.969 | 0.03 |
| 10.9 to 13.7 | 4, E (after F-on 2) | 1.036 | 1.017 | 0.997 | 0.00 |
| 11.2 to 12.0 | 6, P3 | 1.000 | 0.992 | 0.983 | 0.00 |
| 11.5 to 12.3 | 4, C2 | 1.000 | 0.978 | 0.953 | 0.09 |
| 12.9 to 16.4 | 4, F-off 5, 6; 6, P4, P5; 4, C3 | 0.994 to 1.029 | 0.969 to 1.014 | 0.941 to 1.013 | 0.00 to 0.12 |
| 14.8 to 15.8 | 5, the ordinary Start (a call of 45 s or less) | 0.986 | 0.862 | 0.598 | 0.44 (first 25 s) |
| 16.7 to 47.3 | 4, C4 to C6, F-off 7, D, A2, B, BL1; 5, A2 | 0.994 to 1.039 | 0.970 to 1.028 | 0.925 to 1.020 | 0.00 to 0.16 |
| 53.0 to 55.8 | 4, A3 (cause unknown) | 0.992 | 0.922 | 0.816 | 0.33 |

The still band in the figure (5th to 95th percentile of group medians of blocks from 10.5 min on, A3 and
the ordinary Start left out) is 0.989 to 1.041. MEASURED.

**Per group** (median Qa of four frames; `results/settle.txt`, last lines):
- Tonight P2: 0.941, 0.977, 0.933, 0.928, 0.934, 0.970, 0.946, 0.980 at 9.2 to 10.1 min, and its last
  group carries the night's deepest frame (member 3, 0.758, at 10.06 min).
- The first group of every block that began 10.3 min or more after a stop reads still: F-off 4 1.037, E
  1.047, P3 1.003, C2 0.998, F-off 5 1.016, P4 1.003, C3 1.001, P5 1.002, F-off 6 1.033.

### 2.3 What it says

- **The boundary.** Soft through 10.1 min on night 6, through 8.5 on night 4's forced run and 9.7 after
  its 1-minute run; still from 10.3 (night 4) and 11.2 (night 6). Night 3's short calls left frames soft
  to about 10.8 min (round 4, a clock inferred, not read). So the end lies between about 10 and 11
  minutes, for runs of 1 to 5.3 minutes, on two measured nights. MEASURED.
- **"As still as they ever get":** P3 (11.2 min) reads like P5 (15.2) and arm A (18): 0.995 to 0.998
  against arm A, and inside its own null. Nothing improves after about 11 minutes. MEASURED.
- **Recommendation: 13 minutes** (780 s). Margins: 2.9 min past the latest smear on a read clock
  (10.06), 2.2 past night 3's inferred 10.8, 1.8 past tonight's first wholly still block. DERIVED.
- **What it rests on:** one subject on one pedestal at f/8 and 1 s; furnace runs of 1 to 5.3 minutes,
  all at night; two nights with the boundary measured, three with soft blocks. A longer run (a cold
  morning's) is untested, and so is any other specimen (the scarab settled within 1 to 2 minutes, round
  4; corrected after review: round 5 of `frame-blur.md` withdrew that claim, and the review measured the
  scarab back only at 11.3 to 12.3 minutes after one stop and not by 14 after another). UNVERIFIED beyond
  these.
- **The clock.** The product's settle counts from the hold going on; the minutes here count from the
  first idle read, 14 s later tonight and at most 30 s later on the other nights. Whatever the blower
  does after the burner is inside the measured minutes. ARGUED.

### 2.4 What a too-short settle costs

- **In the frames** (MEASURED): 7 to 10 minutes after a stop, Qa median 0.94 to 0.95 (about 5 % of the
  detail along y against x), a tenth of the frames under 0.90, and the deepest 0.76 to 0.78. The checker
  flags 34 to 41 % of the members there; the absolute measure finds 72 to 91 % of the frames soft. The
  in-group checker sees under half of them.
- **At native scale**
  ([pictures/crop-P5-P4-P2-worst.png](night6-analysis/pictures/crop-P5-P4-P2-worst.png); a 2x
  nearest-neighbour copy for viewing;
  [crop-P5-P4-P2-worst.json](night6-analysis/pictures/crop-P5-P4-P2-worst.json);
  [n6_crop.py](night6-analysis/scripts/n6_crop.py)):
  - first green lattice, 400 x 400 each, window chosen on A alone (most detail along y, no clipped
    site);
  - A: P5, group 1, member 1, 15.2 min, Qa 1.002, origin (y 2100, x 1100);
  - B: P4, group 1, member 1, 13.2 min, Qa 1.003, origin (2100, 1101): **the first frame of a capture
    started at 13 minutes**;
  - C: P2, member 1 nearest P2's median, `frame-000025`, 9.9 min, Qa 0.947, origin (2099, 1101);
  - D: P2's deepest, `frame-000031` (member 3, a photosite away), 10.1 min, Qa 0.758, origin (2099,
    1101);
  - one transform: linear over A's 99.9th percentile in the window (1 919 DN above black), clipped, sRGB
    curve.
  - In my viewing A and B cannot be told apart, C is a shade softer, and D's setae edges are smeared
    along y. ARGUED (my viewing). It matches the review's eye test: 0.93 to 0.95 is measurable, not
    visible in one frame.
- **In a capture.** At the A plan's cadence (32 planes in 3.7 min), a settle of 9 minutes would put the
  first 10 or so planes in the soft window, and 10 minutes the first 1 to 3; at 11 or more none was
  seen. DERIVED.
- **In the picture:** not rendered here. The nearest measured case, night 3's shaken stacks (Qa about
  0.89 to 0.91), kept 0.63 to 0.68 of the y-over-x balance in the finished picture because the
  restoration sharpens x harder than the lost y (frame-blur section 2). Planes at 0.94 to 0.95 would
  lose less, in the same direction, and only where they are elected. ARGUED.

### 2.5 Night 5's soft start (round 17 on `impl/frame-blur`, unreviewed)

- Reproduced in kind: its per-group Qa runs 0.83, 0.90, 0.93 over its first 25 s, then 0.96 to 1.06; the
  checker flags 2, 1, 2 and 1 members on planes 1, 2, 1 (the retake) and 4 (candidate 14, same as
  candidate 10). MEASURED.
- **It is not the furnace's decay tail.** Every block that began 10.3 minutes or more after a stop has a
  still first group (nine blocks over two nights, section 2.2), and tonight's P5 began 15.2 minutes
  after a stop with its first group at 1.002. None of the survey arms has flags clustered at its start
  (A1 to A3, arm A, n1: flagged planes scattered). MEASURED.
- So a longer settle is not shown to cure it and a shorter one is not shown to worsen it. What differs
  in that start: a product Start (not a survey run), a hold applied while a call ran and stopped it
  within 22 s, a 15-minute idle camera before the first exposure. One case. Its cause stays UNVERIFIED.
- To test it: one product Start 13 minutes after a stopped short call, with the checker on, read
  absolutely against a survey block at the same planes.

### 2.6 Larger savings than the settle's length (ARGUED, not built)

- A hold that stands between stacks (round 4's design (a)) pays the settle once a session.
- The hold program reads the thermostat. If the furnace has not run in the last 13 minutes when the hold
  goes on, no settle is needed at all; the settle could count from the last running read, not from the
  hold.

## 3. Question 2: the bathroom fan

### 3.1 Measures and what fools them

| Measure | Fails on | Can be fooled by |
| --- | --- | --- |
| Checker flags and member score (in-group) | F-on 2 0.365 flagged, S-on 0.500 | a shake alike in all four members (reads still); scene structure along one axis |
| Reviewer's M share (in-group) | F-on 2 0.500, S-on 0.453 | the same |
| Qa spread (median less p10) against a same-night reference | P1, P2 0.037, 0.041 against P3 to P5's 0.008 to 0.010 | scene content and focal plane (sets each frame's noise); a reference from a shaken block |
| Four-shot witness shift (the gate's residual) | F-on 2 0.165, S-on 0.195 against stills 0.155 to 0.317: **does not fail** | through-focus against fixed-focus (different by kind); exposure length |
| Jitter and drift between exposures ([n6_drift.py](night6-analysis/scripts/n6_drift.py)) | F-on 2 jitter y 0.106 against C7 0.104: **does not fail** | blind to the vibration (a 1 s exposure averages it); speaks only to slow drift |

- The drift measure's first two versions were wrong, and both were caught by its failing input:
  unfiltered correlation locked onto out-of-focus blobs, and phase normalisation gave inconsistent
  shifts on smeared frames. The kept version (band-pass) reads planted shifts to 0.01 px and F-on 2's
  offset against C7 consistently. It still cannot see the furnace: the vibration smears frames without
  moving their centres more than a still block's do (about 0.1 px after the slope). MEASURED. That it is
  fast and centred is ARGUED.
- So of the five, three can detect shaking (checker, M, Qa spread), and the witness residual and drift
  cannot.

### 3.2 Like with like (`results/fan.txt`, [n6_fan.py](night6-analysis/scripts/n6_fan.py))

**The A plan** (32 planes 62 599..62 878, step 9, 1 s, 15 to 49 min after a stop; night 3's n1 is the
same plan):

| Arm | Night, fan | Minutes after the stop | Checker flagged | Score p10 | M share | Qa spread (leave one member out) | Witness rms | Step sd y |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| n1 | 3, on | 15.6 | 0.000 | 0.980 | 0.008 | 0.011 | 0.193 | 0.119 |
| A1 | 5, on | 15.2 | 0.062 | 0.946 | 0.125 | 0.025 | 0.183 | 0.099 |
| A2 | 5, on | 40.7 | 0.031 | 0.963 | - | - | 0.203 | - |
| A3 | 5, on | 48.6 | 0.094 | 0.941 | - | - | 0.198 | - |
| **arm A** | **6, off** | 16.1 | 0.008 | 0.973 | 0.016 | 0.012 | **0.207** | 0.102 |

- On the four shaking measures, tonight sits **between** night 3 (fan on) and night 5 (fan on), next to
  night 3. On the witness residual tonight is the **least still** of the four arms. MEASURED.
- Night-level spread: nights 3 and 5 differ by 0.062 in flagged share and 0.030 in score p10. Tonight
  differs from their mean by -0.023 and +0.007. With two fan-on nights, one new night would have to
  differ by 0.69 (flagged) or 0.33 (p10) to be told apart at 95 % (t-interval for one new night).
  DERIVED.

**The B plan** (15 planes, 3.2 s): only night 5 has fan-on arms. Flagged 0 in all four; score p10 0.968
to 0.975 on night 5, 0.985 tonight; witness 0.222 to 0.317, 0.269 tonight. One fan-on night: no
night-to-night spread to compare with. MEASURED.

**Fixed-focus 1 s blocks at 62 739, 10.5 min or more after a stop:** night 4 (16 blocks, fan on) against
night 6 (P3 to P5):

| Measure | Night 4 blocks | Night 6 blocks |
| --- | --- | --- |
| M share | 0.000 to 0.240, median 0.120 (C7 0.000) | 0.000, 0.000, 0.000 |
| Qa spread | 0.011 to 0.070, median 0.021 (C7 0.019) | 0.008, 0.010, 0.010 |
| Checker flagged, p10 (C7 only kept) | 0.000, 0.971 | 0.000, 0.976 to 0.980 |
| Witness rms (C7 only) | 0.255 | 0.155 to 0.172 |

- Night 6's blocks are stiller than night 4's on every measure (blocks, nights ignored: Mann-Whitney p
  0.002 on Qa spread, 0.020 on M). MEASURED.
- **That is a difference between two nights, not shown to be the fan.** Night 4 is the only fan-on night
  with such blocks. Between night 4 and night 6 the image moved 44 lattice px and the focal plane at
  focus 62 739 changed (Qa 1.23), so the witness tiles and their noise differ. Night 4 also ran three
  furnace periods, a GPU render loop and its lamp's first hour. Night 3's arm, fan on, reads as still as
  tonight's. ARGUED from MEASURED.

### 3.3 The rig lane's first-look claims

| Claim | Verdict |
| --- | --- |
| 11 and 13 of 32 frames smeared at 7 and 9 min, none from 11 | **Stands** (replayed identically). The absolute measure finds more: 29 and 23 of 32 soft |
| Arm A flagged 0.008 against 0.03 to 0.09 on night 5's A arms; p10 0.973 against 0.94 to 0.96 | **Numbers stand; the inference does not.** Night 3's n1, fan on, reads 0.000 and 0.980 |
| The four-shot residual not lower tonight (0.207 against 0.18 to 0.20) | **Stands.** With n1 (0.193), arm A is the highest of four A-plan arms; but the residual does not separate a running furnace either |
| B within night 5's range | Stands on flags and witness; tonight's p10 (0.985) is above night 5's three, with one fan-on night only |

### 3.4 What would settle it

A same-night alternation, with the owner awake to switch the fan and log the times:
- The heating held from 20 minutes before; the beetle at one focus position; f/8, 1 s.
- Eight periods of 6 minutes, fan on and off in turn (on, off, off, on, on, off, off, on: balanced
  against drift). In each, 2 minutes after the switch, one fixed-focus block of 8 four-shot groups (1
  min). About 50 minutes.
- Read each block against the night's pooled still reference (absolute Qa and the detail level itself,
  which also sees a vibration that smears every frame alike), plus M share, Qa spread and the checker.
- Tonight's blocks give the null: Qa spread 0.008 to 0.010 between blocks of one night. If the fan
  brings night 4's typical spread (0.02), all four fan-on blocks would read above all four fan-off
  blocks: a chance of 1 in 70 under no effect. DERIVED.
- A 15-minute on and off pair would show only a large effect: one block against one, with time drift
  between.

## 4. What remains unshown

- The settle for other specimens, mounts, magnifications or longer furnace runs; only the beetle decays
  slowly.
- Why night 5's ordinary Start was soft in its first 25 s.
- Whether the furnace's shaking reaches the beetle through the floor, the stand or the air; whether the
  blower runs on after the thermostat reads idle.
- A finished picture at a 9 to 10 minute settle (no render was made); the picture cost above is argued.
- Any fan effect. Also unmeasured: a steady vibration alike in all frames, present all night; no
  cross-night absolute measure is possible while the framing and focal plane move between nights.
- Night 4's points-measure claim of 4 lattice px frame-to-frame shift in F-on 2: the band-pass
  registration here reads its frames within about 0.3 px of each other (offset about (-1, +1.2) px
  against C7). Not resolved here.

## Labels

| Claim | Label |
| --- | --- |
| Candidate 10 and 14 give identical smear and witness figures | VERIFIED |
| The reviewer's measure reproduced on C7, F-on 2 and S-on | VERIFIED |
| Same beetle; image moved 15 to 44 lattice px and the focal plane moved between nights | VERIFIED (eye) / MEASURED |
| Soft to 10.1 min, still from 10.3 to 11.2 min, nothing gained after 11 min | MEASURED |
| 13 min settle with 1.8 to 2.9 min of margin | DERIVED |
| Planes soft at a 9 or 10 minute settle | DERIVED |
| The picture cost of a too-short settle | ARGUED |
| Crops: B indistinguishable from A, D smeared along y | ARGUED (my viewing) |
| Night 5's soft start is not the decay tail | MEASURED (still first groups from 10.3 min) / its cause UNVERIFIED |
| The fan's effect | cannot be told: tonight inside the fan-on nights' spread on the A plan |
| Night 6's fixed blocks stiller than night 4's | MEASURED; that the fan caused it, not supported |
| Witness residual and drift cannot detect the furnace's shaking | MEASURED |

## Scratch and processes

Scratch `C:\strehl-scratch\impl\night6-analysis\` held spectra and crops (2.3 GB), replay caches
(deleted after each replay), restored-RAW temporaries and copies of the rig records. Deleted at the end,
one folder at a time. Every process I started ended. No timings were taken. The night 6 captures stay
for the review.
