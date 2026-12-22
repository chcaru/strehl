# Skin texture lost beside bright things: which levels and planes make the hole

> **Status, 2026-12-22: author-run, not reviewed.** The cause is shown. The own-evidence limit
> (`STREHL_PYRAMID_COARSE_LIMIT`) was tried and is not fit. A rule of relative evidence across planes passes
> most conditions, in a replay only. The code of this lane is not on main; the limit is on the branch
> `impl/qf-haze` at `62b42b9a1`, the replay's code is in this record's folder.

Lane `impl/qf-haze`, 2026-12-22, row `quality-fixes-qf-haze-2026-12-22`. Stage 1: cause and arms on small
crops. Stage 2: one switch for the CPU fold, off by default, judged on the same crops against conditions
written before the runs. The default picture does not change. An independent review is owed.

**`STREHL_PYRAMID_COARSE_LIMIT` is tried and not fit.** It judges a plane by its own finer evidence, which
punishes smooth surfaces in focus. That is a fault of the form, not of `c`. The switch stays on this branch
as an experiment and is not taken to the device fold.

**The form to take forward is relative evidence across planes** ("Stage 3" below). In the replay it returns
0.92 and 0.99 of the lost texture, keeps the ground, and is at most 1.03 of today's error on the synthetic
scenes. It is a replay on three crops of one subject. It does not pass every condition as written.

## Result

- **The cause is shown on the crops.** Beside bright flakes and rims the fine levels of the pyramid choose
  the right plane. The coarse levels (mostly 3 and 4) choose planes far out of focus, up to 75 planes away.
  The sharp plane's fine detail then sits on a coarse light that is not its own, and the sum falls under
  every frame. The clamp to the frames' range catches it and leaves a flat patch.
- **No arm passes every check.** The best ones bring back most of the lost texture and keep the ground
  black, but do worse than today on a synthetic subject that has no fine detail.
- In the crops the rim is clearly better. At the flakes the dark area nearest the flake stays flat.

- **Stage 2: no setting of the switch passes the conditions.** It is not proposed as a default. The table and
  the best trade are in "Stage 2" below.

## Input and method

Jewel beetle, pass 1, 107 planes, the default settings, map of the finish lane. A build with a read-only
dump wrote every folded frame of three crops, in level-0 px (one is 2 x 2 picture px):
r0 1280 x 1376 at 1024,1792 (flakes); r1 1280 x 1152 at 512,0 (rim); r2 1280 x 1152 at 3456,1792 (ground).

- VERIFIED: both dump renders gave the default master, sha256 `d8cc0d6c4dcadf16...`.
- VERIFIED: the program's own CPU fold (`BandMerge`) on crop r0 equals the device's finish within 0.047 DN
  from 192 level-0 px inside the crop's border. The device's own ensemble maps are used, since their
  thresholds come from the middle of the whole picture.
- `scripts/fold.py` and `leads.py` repeat the fold in torch, green only. They were compared with the device
  by distance to the border (`check.py`); a level taken one plane off was seen by that check.
- Texture is the defect hunt's block measure: the picture's fine detail projected on that of the plane that
  is sharp there. 1 is all of it. "Lost blocks" are the 77 (r0) and 23 (r1) that the hunt's measure calls
  lost in the default master.

## Where the sum falls (MEASURED, `tables/probe-r0-k7*.txt`)

Green, DN, mean of a block of 32 x 32 picture px. The sharp plane is 75 or 76.

| Block | Mean plane at levels 5, 4, 3 | At levels 2, 1, 0 | Sum | Sharp plane | Least plane |
| --- | --- | --- | --- | --- | --- |
| haze 3200,4800 | 65, 6, 2 | 76, 76, 76 | -50.5 | 14.2 | 13.3 |
| haze 3328,4800 | 58, 3, 1 | 75, 75, 75 | -46.5 | 18.4 | 17.5 |
| haze 3264,4768 | 76, 76, 76 | 76, 76, 76 | -12.9 | 20.1 | 17.1 |
| clean 3488,4448 | 76, 76, 75 | 75, 75, 75 | 21.6 | 21.5 | 19.9 |
| clean 3616,4192 | 76, 76, 76 | 76, 76, 76 | 21.2 | 21.4 | 16.6 |
| clean 3840,4256 | 75, 74, 72 | 75, 75, 74 | 31.4 | 17.3 | 17.3 |

The third haze block has the right plane on average and still falls: at levels 5 and 4 the taken band is
lower than the sharp plane's by 10 and 21 DN. That case is not explained further.

Planes needed (`tables/judge-r0-planes.json`): with planes 0 to 49 left out the lost blocks keep 0.82 of
their texture, against 0.27. With 87 to 106 left out they keep 0.27.

Choice or clamp (`tables/arms-r0.json`, torch, lost blocks of r0; 0.26 to 0.27 today):

| Forced to the sharp plane | Clamped | Not clamped |
| --- | --- | --- |
| nothing | 0.26 | 0.99, and 68 % of the area at or under zero |
| fine levels | 0.29 | 1.11 |
| coarse levels and base | 0.72 | 0.98 |
| base alone | 0.26 | 1.00 |
| every level | 1.10 | 1.10 |

## Arms (MEASURED, program's CPU fold on the crops)

The limit: a level's own energy counts for no more than `c` times the mean of the same plane's finer
evidence there. "Root" keeps the square root of what is over the limit in place of cutting it.
Truth: 180 cells each of `image-quality-2026-11-02/synth-stack.py`, on skin and on the same skin blurred
until it has no fine detail ("soft"); the figure is the worst cell's error power over today's.

| Arm | Lost blocks r0 / r1 | Ground green median, 99.9 % | Worst truth cell, skin / soft |
| --- | --- | --- | --- |
| default | 0.27 / 0.23 | 1.14, 6.03 DN | 1 / 1 |
| per-level clamp (no site lift) | 0.88 / 0.79 | 3.05, 9.09 | 1.01 / 1.00 |
| ratio 4 | 0.39 / 0.25 (r1 in torch) | 1.25, 6.50 | 1.01 / 1.27 |
| limit c 1 | 1.05 / 1.05 | 1.63, 25.53 | 15.9 / 94 |
| limit c 1, root | 0.83 / 0.65 | 1.25, 6.13 | 1.36 / 1.94 |
| limit c 0.3, root | 0.95 / 0.85 | 1.25, 6.35 | 2.17 / 5.25 |
| limit c 1, root, ratio 4 | 1.01 / 1.04 | 1.48, 9.70 | 3.78 / 6.44 |
| limit c 1, root, per-level clamp | 1.01 / 1.05 | 3.05, 8.92 | not run |

- The site lift plays no part: the default without it has the same figures, the fair reference for the
  per-level clamp.
- The per-level clamp and the hard limit leave small yellow and green patches by the rim that no captured
  plane shows. At one of them the finest level chooses planes 39 to 41; the sharp plane is about 65.
- The hard limit puts a grey halo on the ground beside the animal. It is refused.
- Bright things are not dimmer: 1.18 (r0) and 1.19 (r1) of the default at `c` 0.3 with the root. In the torch
  replay the default holds 0.82 of the rim's captured light and the hard limit 1.01.
- Light 3 to 12 level-0 px outside bright things: 1.003 (r0) and 1.019 (r1) of the default at `c` 0.3.
- Pixels of the animal at or under zero at `c` 0.3: 670 against 648 (r0), 2314 against 2385 (r1).
- Added noise let through in held dark skin at `c` 0.3 (`tables/noise.txt`): 1.01 fine, 1.03 mid. In the
  lost blocks it is 1.44, since the clamp no longer flattens them.
- A window of 5 planes about the hunt's sharp plane gives 1.03 on r0. It is modelled: the map comes from
  outside. The per-place window of `qf-depthwin2.md` was not run.
- Other limits tried, also a floor under the limit and other roots, are in `tables/`. None was better on
  the crops and the truth together.
- A small scene with bright flakes on dark skin shows the haze too (`tables/truth-haze.txt`): 12 to 40 px
  from a flake the default keeps 0.28 of the texture, `c` 0.3 with the root 0.36, the hard limit 0.66.

## What makes each measure fail, and how it is fooled

`mustfail.py`, `tables/judge-r0-mustfail.json`, made from the arm `c` 1 with the root:

- Texture kept: a blur of 1.5 px takes the north flakes from 0.99 to 0.52. Doubled contrast gives 1.65, so a
  figure over 1 is no gain by itself.
- Black: holes in 0.5 % of the pixels take 665 to 21,835. It cannot see a hole that the clamp has filled.
- Bright and ring: a planted 5 % loss and 5 % ring read as 0.95 and 1.05. True light and glow look the same.
- Ground: the hard limit fails it.
- Truth: the hard limit fails it.

## Not shown

- No whole picture, no other subject and no GPU fold of any arm. No timings.
- `c` and the root were chosen on the same crops they are judged on.
- About 35 % of the lost blocks of r1 stay under 0.3 in nearly every arm. One was probed: its sum does not
  fall under the frames, so it is another fault.
- The limit's code is tested but not reviewed.

## Stage 2: the switch and its conditions

`STREHL_PYRAMID_COARSE_LIMIT=off`, or a number `c` above 0: the limit with the root, as above. Default off.
The CPU fold has it. With it on, the device fold refuses the merge and session fusion stops.

- VERIFIED: off gives the earlier CPU fold's crops byte for byte (r0, r1, r2).
- VERIFIED: with the switch unset, a build with it gives the beetle's default master on the device fold,
  sha256 `d8cc0d6c4dcadf16...`. The build carried the source of 62b42b9a1.
- The registry tests of `byte-freeze` pass. Its frozen renders were not run to the end.
- VERIFIED: `1.O`, `0`, `on` and an empty value each stop the program with exit 1 and a message.
- `cargo test --locked -p strehl-core`: 903 and 218 passed, none failed. Clippy with `-D warnings` and the
  format check both fail on this branch. None of their lines in the changed core files is new.
- The first commit of the switch (5b26dc5ea) also turned the site lift off. 62b42b9a1 repairs that. Every
  figure below is from after the repair.

### Sweep (MEASURED, `scripts/conditions.py`, `tables/conditions.txt`, `truth-sweep.txt`, `truth-smooth.txt`)

| Condition | Asked | off | c 0.1 | c 0.3 | c 1 | c 3 | c 10 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P1 texture kept, flakes / rim | 0.8 | 0.27 / 0.23 | 1.01 / 1.03 | 0.95 / 0.85 | 0.83 / **0.65** | **0.64 / 0.54** | **0.38 / 0.34** |
| P2 ground median, over off | 0.95 to 1.05 | 1 | **1.095** | **1.095** | **1.095** | 1.005 | **0.876** |
| P2 ground 99.9 %, over off | 0.95 to 1.05 | 1 | **1.088** | **1.054** | 1.017 | 1.037 | 0.950 |
| P2 light 3 to 12 px outside the animal | to 1.01 | 1 | 0.954 | 0.949 | 0.946 | 0.945 | 0.943 |
| P3 worst cell, skin / soft | to 1.1 | 1 / 1 | **4.00 / 12.2** | **2.17 / 5.25** | **1.36 / 1.94** | **1.19 / 1.21** | **1.15 / 1.15** |
| P4 bright light, r0 / r1 | 1 or more | 1 / 1 | 1.20 / 1.20 | 1.18 / 1.19 | 1.17 / 1.19 | 1.16 / 1.18 | 1.15 / 1.17 |
| P4 px at or under 0, r0 | to 9638 | 9638 | 2156 | 3288 | 4097 | 5268 | 7224 |
| P4 the same, r1 | to 15153 | 15153 | 10895 | **16252** | **20639** | **23379** | **25398** |
| P4 the same, r2 | to 6221 | 6221 | **7871** | **8258** | **8583** | **8759** | **8901** |
| P5 held dark blocks under the noise | 0.95 | 1 | **0.74** | **0.75** | **0.77** | **0.79** | **0.83** |
| P5 smooth blocks under the noise | 0.95 | 1 | **0.51** | **0.62** | **0.82** | **0.81** | **0.83** |
| P5 made smooth surface, change over noise | under 1 | 0 | not run | **1.89** | 0.91 | 0.34 | 0.09 |

Bold fails. `c` 30 has a worst truth cell of 1.09 / 1.10, inside P3, and was not run on the crops.

- **P1 against P3 is the conflict (P6).** Texture asks for `c` 0.3 or less; truth asks for about 30. No value
  serves both, so there is no range that passes.
- **Best trade: `c` 3 (ARGUED).** It brings the lost texture to 0.64 and 0.54, keeps the ground's
  median, and moves the made smooth surface by a third of the noise. At `c` 1 that surface's error in the 9 to 65 px band is
  5.9 DN against 2.3 today; at `c` 3 it is 3.0. So `c` 1 is a risk on a smooth beetle.
- The pair at the flakes shows less than P1's number. With `c` 1 or 3 most of the dark skin above the flakes
  is still flat. The rim is clearly better.

### What the failures of P4 and P5 are

- Held dark blocks (`tables/held-light.txt`): in those whose light moves by over 5 %, the default is 9 % off
  the sharp plane's light and the arms 1.2 to 1.6 %. 0.89 to 0.98 of them move towards the sharp plane. So P5
  fails there mostly by repair. The condition as written still fails.
- "Clean" block 3840,4256 moves 12.8 times the noise at `c` 1: 31.4 DN today, 17.5 with the arm, 17.3 in the
  sharp plane. It was not clean.
- In r2, 13 of the 15 "smooth" blocks move by over the noise. They lie along the animal's lower outline,
  and the crop shows that part of them is ground. The default has a brown glow there which the arms remove.
  At eight of the nine blocks read, the arms fall under the darkest captured plane, by 1.4 to 2.0 DN
  (`tables/smooth-r2.txt`). No hollow is seen in the crop at a light raise of 10. It is an undershoot all
  the same.
- In the captured sharp planes of r1, 23929 px are at or under zero, more than in the default (15153).
- Real smooth skin in r1 (56 blocks, most near 2528,352): the median change is 0.15 of the noise at `c` 3, 0.38 at
  `c` 1 and 0.59 at `c` 0.3. It is dark (about 6 DN). No bright smooth wing case was found in the crops.

### The dim flakes and the lost skin are two faults (`tables/outline.txt`, `groups-off.txt`)

The glint lane found that samples taken from the short highlight frames carry about ten times the variance,
which marks the sharp plane down (`qf-flakeline.md`). `HAZE_VAR=base` in the replay gives those samples the
long frame's variance. The other test leaves the highlight groups out; its dump gave the finish lane's
master without groups (sha256 `7f7ebc09...`, VERIFIED).

| Arm | Light inside the flakes over the 0.6 s raws | Lost skin kept, r0 / r1 | Green at 3085,4922 |
| --- | --- | --- | --- |
| groups on, default | 0.771 | 0.27 / 0.23 | 0.0017 |
| groups on, variance of the long frame | 0.996 | 0.26 / 0.23 | 0.0017 |
| groups on, `c` 1 | 0.961 | 0.83 / 0.65 | 0.0021 |
| groups on, `c` 3 | 0.952 | 0.64 / 0.54 | 0.0021 |
| groups on, `c` 1 and that variance | 1.009 | 0.83 / 0.65 | 0.0021 |
| groups off, default | 0.998 | 0.26 / 0.22 | 0.0017 |
| groups off, `c` 1 | 1.011 | 0.81 / 0.62 | 0.0021 |
| captured sharp plane | 1.010 | 1 | 0.0021 |

- The skin is lost just as much with no highlight group, so the raised variance is not its cause.
- The variance alone explains the dim flakes. The limit repairs most of that dimming as well, since it also
  takes the far planes out of the coarse levels. It is the only one of the two that touches the skin.
- The dark line round the flakes cannot be judged here. These crops are from before the restoration, and
  there every arm and the raws show it on under 1 % of the outline.

### Not shown in stage 2

- No whole picture with the switch on, no GPU fold, no other subject, no timing.
- The conditions are read on the crops that `c` was swept on.
- Whether a rule can tell a smooth surface from a hole under texture. This one cannot.

## Stage 3: two other forms, in the replay only

Nothing here is in the program. `scripts/replay-seam.py` adds both arms to a source that is then thrown away.
The oracle for arm iii takes its reference from all 107 planes.

- **Arm iii, relative evidence.** At a level, a plane's weight is multiplied by `min(1, r / r0)^(k t)`. `r` is
  its fine evidence over the greatest of all planes at that place. `t` goes from 0 to 1 as that greatest goes
  from 0.7 to 1.4 times the noise floor. One factor per plane and place, shared by the twelve colour planes.
- **Arm iv, clamp with a noise gate.** The running sum is pulled to the frames' range only where it leaves
  it by over `k` sigma, by one decision for all colour planes: one common shift, or one common part of each
  plane's own distance.

### Three changes to the arms as they were asked for

- **Fine evidence is level 0 alone.** With levels 0 to 2 the arm did nothing (0.27 to 0.28 on r0). At the lost
  blocks a plane over 30 away then holds 0.71 (r0) and 0.60 (r1) of the greatest evidence, since a flake's
  blur reaches level 2. At level 0 it holds 0.07 and 0.02 (`tables/relprobe*.txt`, medians).
- **The ramp starts lower.** At level 0 the greatest evidence at r0's lost blocks is 2.5 times the floor in
  the middle. A ramp from 2 to 6 leaves r0 at 0.37.
- **`k` is 16, not 1 or 2.** The fold's own exponent is 8 at levels 0 to 3, so far planes lead by many powers.
- The per-level clamp already had a gate of 2 sigma. A gate of 3 changes little, so the ground's rise is not
  a matter of clamped noise. See "The ground" below.

### The conditions (MEASURED, `tables/conditions-relative*.txt`, `truth-relative*.txt`)

iii: levels 2 to 6 and the base, `r0` 0.5, `k` 16. iv: common part, `k` 3.

| Condition | Asked | off | iii | iv |
| --- | --- | --- | --- | --- |
| P1 texture kept, flakes / rim | 0.8 | 0.27 / 0.23 | 0.92 / 0.99 | 0.87 / **0.78** |
| P2 ground median, over off | 0.95 to 1.05 | 1 | 0.997 | **2.64** |
| P2 ground 99.9 %, over off | 0.95 to 1.05 | 1 | 0.997 | **1.50** |
| P2 light 3 to 12 px outside the animal | to 1.01 | 1 | 0.957 | 1.010 |
| P3 worst cell, skin / soft | to 1.1 | 1 / 1 | 1.03 / 1.01 | 1.01 / 1.00 |
| P4 bright light over off, r0 / r1 | 1 or more | 1 / 1 | 1.19 / 1.18 | 1.00 / 1.00 |
| P4 ring 1 to 3 px, r0, over captured | within 0.027 of 1 | 1.017 | **1.029** | 1.017 |
| P4 px at or under 0, r0 / r1 / r2 | to off's | 9638 / 15153 / 6221 | 4927 / **15594** / **6866** | 1307 / 2026 / 2693 |
| P5 made smooth surface, change over noise | under 1 | 0 | 0.00 | 0.00 |
| P5 held dark blocks under the noise | 0.95 | 1 | **0.913** | 0.952 |
| P5 smooth blocks under the noise | 0.95 | 1 | **0.88** | **0.81** |

Bold fails.

- **iii, what fails.** P4: 3 % more black pixels in r1, 10 % in r2, and the ring by 0.002. P5: 8.7 % of the held
  dark blocks move by over the noise, where 5 % is allowed. 0.92 of those move towards the sharp plane. In
  blocks whose light moves by over 5 %, the default is 10 % off the sharp plane and the arm 1.5 to 1.6 %.
  The failing "smooth" blocks are those of r2's outline, as in stage 2. Eight of the nine read there again
  fall under the darkest captured plane, by up to 2 DN.
- **iii, the pictures.** The rim is close to the captured plane. At the flakes more skin returns than with the
  limit, but parts between the flakes and the top of the crop are still flat.
- **iii, colour.** False parts of deep blue are 65 against 62 (r0) and 14 against 38 (r1); magenta 74 against
  111 and 18 against 45 (`tables/colour.txt`, this lane's own rule). Six new blue parts in r0, the largest 31 px
  at 3425,5336. r1 has none. The deep-blue rims of the depth window do not come in numbers.
- **iii, noise.** 1.00 in held dark skin, fine and mid. In the lost blocks 1.57 (r0) and 1.13 (r1).
- **iii, light.** Captured light kept in bright things: 0.95 (r0) and 0.99 (r1), against 0.80 and 0.84 today.
- **iii does nothing where no plane shows fine detail.** That is why P3 passes. It also means that the haze on a
  smooth dark surface beside a glint stays: light is 0.807 of the truth in the glossy scene, as today (0.808).
  On the small flake scene the texture 12 to 40 px out goes from 0.28 to 0.32 only.
- **iv** fails on the ground, which rises to 2.6 times today's. It does not return the rim's light: 0.836, as today. It leaves
  yellow and green patches by the rim. As one common shift it turns the skin magenta, in one part of
  78,000 px (`crops/rim-iv-shift.png`). Gates of 20 and 60 sigma still give 2.0 and 1.4 times the ground, at
  0.53 / 0.59 and 0.35 / 0.40 of the texture. On the glossy scene it halves the error, 12.6 to 6.7 DN.

### Range of arm iii (P6)

| Setting | P1 r0 / r1 | Worst cell, skin / soft |
| --- | --- | --- |
| `r0` 0.5, `k` 16 | 0.92 / 0.99 | 1.03 / 1.01 |
| `r0` 0.7, `k` 16 | 0.94 / 0.99 | 1.03 / 1.03 |
| `r0` 0.5, `k` 32 | 0.96 / 0.98 | 1.04 / 1.01 |
| `r0` 0.5, `k` 16, ramp 1 to 2 | 0.83 / 0.98 | 1.01 / 1.01 |
| `r0` 0.25, `k` 16 | **0.76** / 0.98 | 1.01 / 1.02 |
| `r0` 0.5, `k` 8, ramp 1 to 2 | **0.64 / 0.75** | 1.01 / 1.01 |
| `r0` 0.5, `k` 16, ramp 2 to 6 | **0.37** / 0.94 | not run |

P1, P2 and P3 pass together for `r0` 0.5 to 0.7 and `k` 16 to 32. The ramp is the third number, and the most
sensitive one. Levels 3 to 6 without 2 and the base give less: 0.48 / 0.57 at `k` 8 and ramp 1 to 2.

### The ground (MEASURED, `tables/groundlight.txt`)

The bare ground of every captured plane is 3.5 DN or more. The default gives 1.3 DN, and 67 % of its ground
pixels lie on the least value that any plane has there. So today's black ground comes partly from the same
undershoot as the haze. Any arm that repairs the undershoot everywhere lifts the ground: arm iv gives 2.8 DN.
Arm iii leaves the ground alone because no plane shows fine detail there.

### What each arm needs in the real fold

- **iii.** The reference must exist before the fold. The program's preview folds 14 of the 107 planes at full
  resolution, not all planes at a lower one. MEASURED with every 8th plane: 0.30 / 0.98, not good enough. The
  flakes' sharp plane falls between two samples. Every 4th gives 0.87 / 0.98, with 1.03 / 1.01 in the truth cells.
  Every 2nd gives 0.89 / 0.99.
  A reference from level 1, as half-size planes would give, reaches 0.53 / 0.53.
- **iii without a reference.** Weights are relative, so a factor `max(e, 0.7 floor)^k` of the plane's own level-0
  evidence `e` needs no greatest and no second pass (DERIVED). It loses the flat top at `r0`. MEASURED: `k` 16 gives
  0.75 / 1.00 and 1.09 / 1.07; `k` 20 gives 0.86 / 1.00 and 1.12 / 1.07; `k` 24 gives 0.90 / 1.00 and 1.17 / 1.07.
  P1 and P3 miss each other narrowly. The factor leaves f32's range, so it needs logarithms.
- **iv.** The least and greatest value of each colour plane at each level from 1 up: about 0.5 GB for the
  full picture (DERIVED), one more comparison per coefficient and frame, and a finish that holds all twelve
  planes at once. Not timed.

### Not shown in stage 3

- No whole picture, no device fold, no other subject and no timing. The numbers were chosen on the crops
  that judge them.
- No truth run for the reference from every 2nd plane.

## Files

- `scripts/replay-seam.py` (both arms), `haze-replay.rs`, `synth-merge-main.rs` (the synthetic harness with the
  arms' settings). Undo the seam with `git checkout -- crates`.
- The switch: `crates/strehl-core/src/pyramid.rs`, with the refusal in `session-fusion.rs`.
- `crops/`, with `captions.txt`. `tables/`, `scripts/` (each script says how it is run).
- `diagnostic.patch` is stage 1's, for this branch's base: the dump and the first form of the limit. The
  replay needs the seam. Neither is in this branch's program. `arms.py` and `levels.py`
  hold about 8 GB; run them under the render lock.
