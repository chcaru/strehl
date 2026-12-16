# Review: night 6 analysis (the furnace settle and the bathroom fan)

Reviewed: `night6-analysis.md` and `night6-analysis/` at b98c95c48 (`impl/night6-analysis`). Review
worktree `C:\strehl-scratch\impl\wt\review-night6` (`impl/review-night6`). Scripts, results and one
picture in [night6-analysis/](night6-analysis/) beside this file. No rig, install, render, build or
timing. Captures read only.

## What the owner should be told

- **Settle: keep 15 minutes.** The 13-minute figure holds for the beetle on the read clocks, but it is
  not "every case on record". The scarab's records show a loss lasting to 12.3 minutes on one stop, and
  not gone by 14 minutes on another. The lane cited a scarab claim that round 5 had withdrawn. Night 6's
  boundary also coincides with the lamp's first minutes: the lamp was first lit 7 minutes after the
  stop. The soft window ends abruptly, like a machine stopping, and its end time varied. A long
  cold-morning run has never been tested. Shortening saves 2 minutes a Start. Keeping the hold standing
  between stacks saves the whole 15 on every stack after the first, and the product can already do that.
- **The fan: no sign that it matters.** This review read three nights at each area's own best focus. On
  that read the fan-off night is not stiller than the two fan-on nights: within 0.5 % on detail along y
  against x, and within 1.5 % on overall detail. A steady fan smear as large as the furnace's after-stop
  smear would have shown. A smaller one cannot be ruled out. Leaving the fan off during captures costs
  nothing. A test night is only worth it if the owner wants the fan on.

## Verdicts

| Claim | Verdict |
| --- | --- |
| 1. 13 min covers every case on record, 1.8 to 2.9 min spare | **Overturned as worded.** It holds for the beetle only. Scarab: back only at 11.3 to 12.3 min (day 2 series 1), not back by 14 min (night 2), not back by 30 (day 2 series 2, warm-up confound) |
| Soft to 10.1 min, still from 10.3 to 11.2, nights 4 and 6 agree | **Stands, corrected.** Night 6's step is confounded with the lamp (lit 7.05 min after the stop). Night 4 alone carries the furnace-only boundary: soft at 8.5 and 9.7, still from 10.3 and 11.5 |
| Latest smear 10.06; night 3 puts one at 10.8 | **Corrected.** Night 3 is censored: n4 was soft to its last frame, so the end there is "10.8 or later" on an inferred clock, not a latest smear |
| A 9 or 10 min settle puts 10 or 1 to 3 planes in the window | Stands as arithmetic, for the beetle, if the end is fixed. It is not shown to be fixed |
| Nothing improves after about 11 min | **Stands for smear.** A slow change from 11 to 18 min exists, in another direction: scene drift, not stillness |
| Night 5's soft Start is not the decay tail | **Stands, with a better reason.** Against its own retake 17 s later, the loss is in member 1 (Q 0.959) and member 2 (0.983), gone by member 3: a ring-down over seconds |
| About 5 % of y detail, mostly invisible | Stands for single frames. It understates the frames: they also lose 2 to 5 % of detail isotropically. The picture cost is still not measured |
| 2. The fan: the data cannot tell | **Corrected.** A measure that compares nights exists. It bounds the fan below the furnace aftermath's size, though it cannot show the fan has no effect at all |
| Power arithmetic 0.69 and 0.33 | Arithmetic right (0.686, 0.330). The figure misleads: with one degree of freedom no new night could ever be told apart, and a share cannot fall by 0.69 from 0.03 |
| Same-night test, 1 in 70 | Arithmetic right. The design needs the lamp warm and a longer wait after each switch; it can be about 35 min |

## 1. Inputs and the estimator

- **Frames** (1 214, read only): night 6's P1 to P5, arm A, arm B; night 4's C7 and F-on 2; night 5's
  A1, S-on and ordinary Start; night 3's n1; and the scarab's two settle series of day 2 (`caps\day2`,
  tags `D2-a1-settle` 115 frames, `D2-a2-settle` 121, one 1 s single RAW every 20 s at 59 824). Plus two
  planted copies of arm A.
- **Decoder:** candidate 10's `strehl-raw-archive.exe` (`aab57bf8…`, the lane's), rawpy,
  `raw_image_visible` copied inside the context, the ARW deleted at once. Command: `python
  scripts/rv_measure.py <codec> <scratch>\m <tag>=<folder> …` (exit 0).
- **My own estimator** ([rv_measure.py](night6-analysis/scripts/rv_measure.py),
  [rv_common.py](night6-analysis/scripts/rv_common.py)). It shares no code with the lane or the blur
  reviewer, and re-chooses each part:
  - green lattices only;
  - Gaussian-derivative gradients at sigma 1.0 and 0.6 lattice px, not windowed FFT strips;
  - a broad angular weighting (cos squared), not narrow strips;
  - the noise read per 16 px block from a checker filter, not the injected model;
  - super-tiles of 128 px; Q = sqrt((Y / Y_ref) / (X / X_ref));
  - a level (X + Y over the reference's) that sees isotropic loss;
  - a direction from the energy at every angle.
- **Its failing input failed first.** My first tile choice (energy over mean squared) read the scarab's
  running furnace as still: it picked dark, noise-led tiles on the black ground. I changed the choice to
  detail over noise, on lit tiles (`results/scarab.txt` is the second version). MEASURED.

| Control (sigma 0.6) | Result | Label |
| --- | --- | --- |
| Failing: F-on 2 against C7 | Q 0.741, level 0.273, every frame under any line | MEASURED |
| Failing: S-on against A1, same planes | Q 0.785, direction 94 | MEASURED |
| Null: C7, P3, P4, P5, each group against its other seven | median 1.000, min 0.995 to 0.997 | MEASURED |
| Null, tile by tile: P3 against P4 + P5 (493 tiles) | Q p5 to p95 0.984 to 1.020 | MEASURED |
| Plant along y, kernel [a, 1 - 2a, a], read cross-night | a 0.01: 0.9975; a 0.02: 0.9951 | MEASURED |

My Q is compressed against the lane's Qa: the broad angular weighting dilutes a loss along one axis.
Frame by frame, log Q against log Qa has slope 0.24 (r 0.78) on the lane's tile choice. Its lines are
therefore not the lane's 0.970. DERIVED.

## 2. The settle (A, B)

### 2.1 Night 6, re-measured

Result files: `results/where.txt` (all 493 tiles with detail at least 3 times noise),
`results/settle-norm.txt` and `results/settle-snr.txt` (two choices of 24 tiles), and
`results/level.txt`.

| Block (min after the stop; lamp on) | Q, all tiles: median | Level, all tiles | Tiles under the null's 1st percentile (Q, level) |
| --- | --- | --- | --- |
| P1 (7.3 to 8.2; 0.3 to 1.2) | 0.988 | 0.970 | 0.20, 0.53 |
| P2 (9.1 to 10.1; 2.1 to 3.0) | 0.990 | 0.976 | 0.08, 0.33 |
| P3 against P4 + P5 (null) | 1.000 | 0.996 | 0.01, 0.01 |

- **The soft blocks are real under an independent estimator.** The loss is spread over the whole beetle
  ([pictures/where-P2.png](night6-analysis/pictures/where-P2.png), orientation only). Its direction is
  96 to 112 degrees, against the running furnace's 102 to 105. MEASURED.
- **Its size depends on the tiles.** On the 24 tiles with the most detail over noise, P1 and P2 read Q
  1.000 and 0.999 (no loss along y) but level 0.950 and 0.965. On the 24 tiles ranked like the lane's,
  they read Q 0.990 and 0.983. The share-of-frames figures (0.91, 0.72) are specific to one estimator
  and one tile set. The step itself is not. MEASURED.
- **The frames also lose isotropic detail**, 2 to 5 % beyond what the y loss explains
  (`results/level.txt`). The lane's Qa is a ratio of y to x, so it is blind to this by design. The cause
  is not identified. A two-axis shake, a focus change or the lamp would each do it. MEASURED / ARGUED.

### 2.2 The lamp, a confound the lane missed

- The host's log (`rig-night/results/night6/d3log.txt` on `impl/rig-day2`) reads `light=False` until
  02:48:25, "Studio light on · warming for 9 s". So P1 ran with the 165 W lamp on 0.3 to 1.2 min, P2 2.1
  to 3.0 min and P3 (still) 4.1 to 5.0 min. MEASURED.
- So night 6 alone cannot say whether the step at 10.1 to 11.1 minutes is the end of the furnace's
  window or the lamp's fourth minute. In P1 and P2, the level rises from the first group to the last
  (0.942 to 0.958, 0.963 to 0.982). That fits either cause. MEASURED.
- Night 5's rig record says "the lamp had been on since 02:27". Its own host log shows the lamp first
  lit at 02:46:28, for A1. So A1 (a fan-on comparison arm) was also shot in the lamp's first 4 minutes.
  MEASURED.
- Night 4's F-off series had the lamp on for over an hour. It is the clean furnace-only case. It is soft
  through 8.5 min (F-off 3) and still from 10.3 (F-off 4), after a 4.6 minute forced run. The C series
  after a 1 minute natural call (lamp on 14 min) is soft at 9.7 and still at 11.5. Those are the lane's
  stored rows, which this review cannot re-measure: the frames are deleted. MEASURED (stored).

### 2.3 Is it a decay or a machine stopping?

- **The window is a plateau with an abrupt end.**
  - Night 4: F-off 1 (2.5 to 3.3 min) reads 0.980; F-off 2 and 3 (5 to 8.5) read 0.949 and 0.948,
    *softer*, with a bootstrap share above 0 of 0.04 (the blur review's `decay-bootstrap.txt`).
  - Night 6: P1 and P2 read the same (all tiles 0.988 and 0.990), with no trend inside P2 towards
    recovery. Then 1.00 within the next 1 to 1.5 min, on both nights.
  - A structure ringing down after the burner stops would fade smoothly and fastest at the start. This
    looks like a steady forcing that stops: a blower run-on, or the like. ARGUED from MEASURED.
- **The direction cannot name the source.** Night 5's Start, its furnace well settled (section 2.5),
  rang in the same 103 to 107 degrees. That is the stand's own mode, whatever excites it. MEASURED /
  ARGUED.
- **The end time varied.** Night 4 (beetle, 4.6 min run): ended by 10.3. Scarab, day 2 series 1 (about 4
  to 5 min run, read clock first idle 12:08:42): a flat plateau (Q about 0.970, level 0.965, direction
  63 to 70 degrees, smooth frame to frame) from 1 to 11.3 min. It rose over 11.3 to 12.3 min and was
  back from 12.3 (`results/scarab.txt`). Runs of similar length ended at least a minute apart, on two
  subjects. MEASURED.
- **What else did not change:** run length (15 s to 5.3 min on the beetle), time of night, indoor 20 to
  21 C. No outdoor temperature is logged. If the run-on is temperature-controlled (a fan limit switch),
  a long run on a cold morning ends later. That is untested. ARGUED.
- **So the right rule is "after the machine stops", not a fixed time.** The thermostat reports only the
  call, not the blower. Nothing in the product can see the run-on end today.

### 2.4 Every stop with a read clock

| Stop | Subject, measure | Soft until | Still from | Label |
| --- | --- | --- | --- | --- |
| Night 4, forced 4.6 min | beetle, Qa (stored) | 8.5 | 10.3 | MEASURED |
| Night 4, natural 1 min | beetle, Qa (stored) | 9.7 | 11.5 | MEASURED |
| Night 6, forced 5.3 min | beetle, both estimators | 10.06 | 11.1 | MEASURED; lamp-confounded |
| Night 5, forced 4.7 min | beetle, Qa (stored) | 7.6 (end not seen) | - | MEASURED |
| Night 3, short calls (inferred clock) | beetle, W | 10.8 or later (censored) | - | MEASURED, clock inferred |
| Day 2 series 1, about 4 to 5 min | scarab, this review | 11.3 | 12.3 | MEASURED; cause (motion or drift) not shown |
| Day 2 series 2, about 5 min | scarab, this review | not ended at 30 | - | MEASURED; camera on 18 min (warm-up drift) |
| Night 2, 4.8 min | scarab, tool and plain | flat to 10, 0.97 to 0.99 at 11 to 14 | "not back by 14" (its rule) | MEASURED (rig-night.md) |

- The lane cites "the scarab settled within 1 to 2 minutes (round 4)". Round 5 of `frame-blur.md`
  withdrew that claim: "the scarab's loss after a stop is shallow and long". Rig-day2 put the scarab
  within 2 % only after 18 to 28 minutes, on a measure that sees warm-up drift. VERIFIED (the
  documents).
- The scarab's losses are shallow (2 to 4 %), against the beetle's deep ones. Whether they are motion is
  not shown. They are smooth frame to frame, which fits either a steady vibration or a drift.

### 2.5 The reference and the line (B)

- **Reference choice.** Against late blocks, P5 alone, arm A near 62 739 or no reference at all (raw y
  over x), P1 and P2 are softer than P3 to P5 under both tile choices (`results/settle-norm.txt`). P1
  used as the reference makes every block read higher than P1. The reference does not hide the step.
- **A slow change after 11 minutes exists.** P3 to P5 and arm A drift monotonically (amplitude 0.001 at
  11 min to 0.02 to 0.03 at 16 to 18 min). The drift runs in 31 to 54 degrees, not the smear's 100 to
  110 (`results/trend-norm.txt`, `results/trend-snr.txt`). Its sign on Q depends on the tiles. This is
  scene drift at a fixed focus (focus or thermal, with the lamp lit at 02:48), not a still floor being
  approached. The lane's "nothing improves after 11 minutes" stands for stillness. MEASURED / ARGUED.
- **The 0.970 line on 8-group blocks** sits below the lane's own null minimum (0.974 to 0.984). It
  flagged no still frame of 128. It is a fair line for the lane's estimator. It is not transferable.

### 2.6 Night 5's ordinary Start (`results/start.txt`)

Plane 1's first group against its own retake, 17 s later at the same focus (lamp on 74 min; all 556
usable tiles):
- member 1: Q 0.959, level 0.914, direction 103;
- member 2: Q 0.983, level 0.963;
- members 3 and 4: 0.996 and 0.993;
- null (retake members against the other three): 0.990 to 1.007.

The loss rings down within about 4 s. That is unlike the furnace's 10-minute plateau, so the lane's
verdict stands. Its "first 25 s soft" partly reflects its reference (A1, 74 minutes earlier, focus
drifted: level 0.6 to 0.9 on bright tiles). The product's retake caught the transient. The cause (the
approach move, the first actuation after 15 idle minutes) is UNVERIFIED.

## 3. The picture cost (C)

- Viewed the lane's crops at native scale and a 2x nearest copy of a 180 px sub-window (same transform):
  - A (15.2 min) and B (13.2 min) cannot be told apart;
  - C (P2 median) is at most a shade softer;
  - D (P2's worst) shows setae edges and small bright specks drawn out along y.
  - I agree with the lane's reading. ARGUED (my viewing).
- **"About 5 % of detail along y, mostly invisible"** is fair for one frame in the window. It leaves out
  the 2 to 5 % isotropic loss of section 2.1. No finished picture was made. A shortened settle's frames
  feed only the first planes, and the fold elects among members. ARGUED.
- **13 against 15, in plain words.** On the beetle as tested, nothing differs: P4 (13.1 to 14.0 min)
  reads like P5 on every measure here. The risk lies in the cases not tested. On a subject that recovers
  later (the scarab, 12.3 min), or after a run that leaves the blower on longer, a 13-minute settle
  would put the first plane or two in the window: frames a few per cent softer, mostly along one axis.
  The worst frame of such a group would be visible at native scale; the picture would probably not show
  it. Against the latest end on record (12.3 min), 13 minutes leaves 0.7 min of margin and 15 leaves
  2.7. UNVERIFIED in a finished picture.

## 4. The fan (D)

Command: `python scripts/rv_fan.py` (`results/fan.txt`, exit 0). This is the A plan on three nights.
Each 128 px super-tile is read at its own best focus, which removes the focal-plane shift. The nights
are registered by block shift (r 0.955 to 0.982).

| Read (second against first) | y over x at best focus [90 %] | Level [90 %] |
| --- | --- | --- |
| Null: each night, members 1 + 3 against 2 + 4 | 1.0003 to 1.0005 | 1.0001 to 1.0011 |
| Plant on arm A, a 0.02, against arm A | 0.9951 | 0.9924 |
| S-on (furnace running) against A1 | 0.961 | 0.808 |
| A1 (fan on) to n1 (fan on) | 1.0024 [0.992, 1.011] | 1.015 [1.008, 1.020] |
| A1 (fan on) to arm A (fan off) | 0.9984 [0.991, 1.003] | 1.014 [1.007, 1.018] |
| n1 (fan on) to arm A (fan off) | 0.9959 [0.985, 1.003] | 1.004 [0.994, 1.009] |
| n1 to arm A planted a 0.02 | 0.9911 [0.981, 0.998] | 0.993 [0.986, 1.000] |

- **What it shows.** Arm A is not stiller along y than either fan-on night. A steady fan smear along y
  the size of the a 0.02 plant would make arm A read about 1.005 against the fan-on nights. That plant
  is about Qa 0.965, near the furnace aftermath's size. Arm A reads 0.996 to 0.998, with upper bounds
  1.003. The two fan-on nights differ from each other by as much as arm A differs from either.
- **The level:** A1 is the low one (1.4 % under both n1 and arm A). n1 (fan on) and arm A (fan off)
  agree within 1 %. A1 is also the arm shot in the lamp's first 4 minutes (section 2.2). MEASURED.
- **What it cannot see.** A fan smear smaller than about a 0.01 to 0.02 along one axis cannot be ruled
  out. Neither can an isotropic loss under about 1.5 %, or a smear along x (that would make arm A read
  under 1, as it does, slightly). Night-level conditions (lamp, focus, temperature) are not held equal.
  Three nights. MEASURED / ARGUED.
- **The power arithmetic** (a new night must differ by 0.69 or 0.33) is right: t at 1 degree of freedom
  is 12.71, times s, times sqrt(1.5). It only restates that two nights give no usable spread. It is not
  a bound on the fan. The lane's in-group measures (flags, M, Qa spread against a same-night reference)
  are blind by construction to a smear alike in every frame. That is the case a steady fan would make.

## 5. The same-night test (E)

- **Sound in shape:** ABBA order balances a linear drift. All four fan-on blocks reading softer than all
  four fan-off ones has a chance of 1 in C(8,4) = 70 under no effect. A within-night pooled reference
  *does* see a steady smear, because both states are present. DERIVED.
- **Needed changes:**
  - The lamp must be on at least 10 minutes before the first block (section 2.2).
  - The heating hold must stand, with no furnace run in the 15 min before the first block.
  - Wait 3 min, not 2, after each switch and the owner's return. Night 2's control lost up to 24 % of
    its detail for 4 minutes with no furnace, put down to someone moving in the house.
  - Read absolute Q and the level against the night's pooled reference, on all usable tiles. The effect
    to look for is 0.01 in Qa or less (section 4), so the lane's assumed 0.02 is not a safe guide.
- **As short as it can be:** eight blocks is the least that reaches 1 in 70; six give 1 in 20. With
  4-minute periods (3 min wait, 1 min block) it takes about 35 minutes.
- **What the owner would do:** stay up for about 40 minutes; switch the fan at the times on a printed
  list; walk back and stay still; note the times.
- **"Keep it off"** would be: all four fan-on blocks softer than all four fan-off blocks, with a median
  gap larger than 0.01 in Qa and larger than the spread inside each state. Anything less means the fan
  does not matter at what the rig resolves.
- **The cheaper answer:** leave the fan off on capture nights and skip the test.

## 6. The two larger savings (F)

- **A hold that stands between stacks.**
  - The records support it. On night 5 the stand held from 02:31 to 03:32 through ten arms; every report
    was silent. The product's D1 adopted the stand with "settling 0 s" (rig-night5.md).
  - Still to show: three or more product stacks in one session under one standing hold, read absolutely
    against each other; and the room's cooling against the 90-minute cap, which is the owner's comfort.
  - A release lets the furnace catch up, and the next stack needs a full settle.
- **No settle when the furnace has not run for 13 minutes.** Not supported yet:
  - The hold program reads the thermostat only at apply and check. It needs a continuous record of the
    last run, or the thermostat's runtime history.
  - Skipping the settle also removes the time that warms the lamp. The lamp's first minutes coincide
    with softer frames twice (night 6 P1 and P2; night 5's A1 1.4 % low), and that cause is unresolved.
  - Natural-call frequency on cold nights is unknown, so the saving is unknown.
  - Still to show: blocks shot within a minute of lamp-on, with no furnace run for 30 minutes, against
    blocks 15 minutes later.

## 7. What remains unshown

- Whether the lamp's first minutes soften frames (night 6's boundary depends on it).
- The machine behind the plateau, and whether a long or cold run ends it later.
- Whether the scarab's post-stop losses are motion or drift.
- The picture cost of a 13-minute settle, in a finished stack.
- A fan effect smaller than the bounds in section 4.
- The cause of night 5's start transient.
- Night 4 cannot be re-measured with a second estimator (frames deleted). Its boundary rests on stored
  rows.

## Labels and commands

| Claim | Label | Command (from `reviews/night6-analysis/scripts`) |
| --- | --- | --- |
| P1, P2 soft under an independent estimator, whole beetle | MEASURED | `python rv_where.py` |
| Tile choice changes the size (Q 0.999 to 0.983) | MEASURED | `RV_TILES=snr` / `norm python rv_settle.py` |
| Isotropic loss of 2 to 5 % in P1, P2 | MEASURED | `python rv_level.py` |
| Lamp first lit 02:48:25 (night 6), 02:46:28 (night 5) | MEASURED | host logs on `impl/rig-day2` |
| Plateau with abrupt end | ARGUED from MEASURED | stored rows; `rv_where.py`; `rv_settle.py` |
| Scarab back only at 11.3 to 12.3 min (series 1) | MEASURED | `python rv_scarab.py` |
| Lane cited a withdrawn scarab claim | VERIFIED | `frame-blur.md`, round 5 |
| Slow drift after 11 min, not in the smear direction | MEASURED | `RV_TILES=snr` / `norm python rv_trend.py` |
| Start transient rings down in seconds | MEASURED | `python rv_start.py` |
| Fan bounded below the furnace aftermath's size | MEASURED / ARGUED | `python rv_fan.py` |
| Keep 15 min | ARGUED | - |

Scratch `C:\strehl-scratch\impl\review-night6\` held block maps (about 3.7 GB) and restored-RAW
temporaries. Deleted at the end. Every process I started ended. No timings were taken.
