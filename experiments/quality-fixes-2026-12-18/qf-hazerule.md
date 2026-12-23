# Relative evidence across planes, built into the fold

> **Status, 2026-12-22: built behind a switch that is off by default, and run on the whole jewel beetle.** The
> skin's grain comes back beside flakes and rim, and the program's output has the replay's figures. The ground
> stays black. One new blemish is visible, a yellow patch; most of it is an older fault that the rule uncovers.
> Unset, three renders have their old bytes. One capture, the one the rule was tuned on. Nothing is timed.
> Author-run, not reviewed.

Lane `impl/qf-hazerule`, from main `f3b9660e6`, row `quality-fixes-qf-hazerule-2026-12-22`.

## The defect

On the jewel beetle, dark skin beside bright flakes and rims loses its texture and turns into flat
patches. `qf-haze.md` shows the cause. There the fine levels of the pyramid choose the right plane, but the
coarse levels choose planes far out of focus, up to 75 planes away. The sharp
plane's fine detail then sits on a coarse light that is not its own.

## The rule

At a coarse level a plane loses weight where another plane at the same place shows fine detail that it
lacks. For a plane, e is its evidence at the finest level in units of the noise, brought to the coarse grid.
M is the greatest e of all planes there. The weight is multiplied by min(1, (e / M) / 0.5) to the power
16. The rule comes in only where M rises from 0.7 to 1.4 times the noise floor.

In a replay on three crops it returned 0.92 and 0.99 of the lost texture (MEASURED by the lane `qf-haze`).
An independent review found it fit to be built behind a switch that is off by default. In 406 blocks that the
lane had not judged, the error against the captured sharp plane fell from 0.20 to 0.10 and the light from
14.5 % off to 4.7 % (MEASURED by the review, stage A). The review asks for judgement by error and light, not
by texture kept: evidence from wrong planes brings that number back too.

## The difficulty and the decision

A fold sees one plane after the other. M is known only after the last. Three ways were costed in
[`qf-hazerule/design-note.md`](qf-hazerule/design-note.md) (all figures there DERIVED unless marked):

| | Way | Decision |
| --- | --- | --- |
| A | a reference pass over every 2nd plane before the fold, its map kept on disk | the fallback: up to a third more time on a render that has no kept map |
| B | M from work the program does already | out: no pass before the fold sees every plane, placed |
| C | keep the coarse sums apart by evidence and weigh them at the end | **taken**, as "sliding slots" |

Sliding slots: each place at the coarse levels keeps the greatest evidence so far, six sums at fixed nodes of
evidence (two an octave) and one sum for everything far below. A plane's weight is shared between the two
nodes round its evidence. The rule acts at the finish, when M is known. DERIVED: about 0.9 GB more on the
device (+10 %), about 0.2 s a render, no extra file read.

Also decided: one M for both half-stacks and the full stack; the rule stays off in the lateral-colour
preview; region repair, session fusion and the hull per level are refused at first with the switch on. The
levels (2 to 4, or 2 to the base) were left to the replay below.

## Stage 0b: is the approximation good enough?

C keeps M exact but applies the power only at the nodes. This test holds that form against the exact rule in
the review's replay, before any Rust. The three crops are the jewel beetle's: r0 flakes, r1 rim, r2 ground.
`expected-before-stage-0b.txt` was committed first (`e54e89039`). All figures are MEASURED unless marked.

**Result: the form is not killed. 2 nodes an octave suffice, and levels 2 to the base are taken.**

| Line (limit, for 2 nodes to the base) | Exact, to base | 2 nodes, to base | Exact, 2 to 4 | 2 nodes, 2 to 4 |
| --- | --- | --- | --- | --- |
| 1. E on the 406 unjudged blocks (0.11) | 0.105 | **0.103** | 0.119 | 0.117 (limit 0.129) |
| 1. Light off there (0.052) | 0.047 | **0.046** | 0.060 | 0.061 (limit 0.065) |
| 2. Held blocks further off (2 %) | 0.46 % | **0.44 %** | 0.35 % | 0.36 % |
| 2. Black px, r0 / r1 / r2 (2 % over exact) | 4889 / 15343 / 6748 | **4684 / 15335 / 6754** | 5412 / 14604 / 6264 | 5196 / 14619 / 6262 |
| 2. Ground, median and 99.9 %, against exact (2 %) | | **0.02 %, 0.01 %** | | under 0.01 % |
| 2. Light within 12 px outside the outline (1.02) | | **1.000** | | 1.000 |
| 3. Held blocks over half the noise from exact (5 %) | | **0.17 %** | | 0.17 % |
| 3. Lines along M, widest of nine (0.5 %) | | **0.03 %** | | 0.03 % |
| 4. Placebos, 10 and 20 planes off | | **fail** | fail | fail |

The default: E 0.203, light off 0.145, black 9559 / 15116 / 6213. Four nodes an octave hold every line too
(E 0.103 and 0.117) and give nothing more that these measures see.

- **The replay gives the review's figures again**: 406 and 5217 blocks, all black counts to the pixel, light
  0.0474. E is 0.1051. The line said 0.10 within 0.005, so by the letter it is missed by 0.0001. The review had
  printed a rounded number; its own unrounded one, worked out again from its files, is 0.1050.
- **Levels.** To the base and 2 to 4 differ by 0.013 in E and 0.015 in light off, both over the limits for
  "equal". To the base is better in both. Its price: 1.4 % more black px than the default in r1 and 8.7 % more
  in r2, where levels 2 to 4 have 3.3 % fewer and 0.8 % more. A whole picture has to show whether that is seen.
- **The base weighed once** as a fold can do it (`reduce(w6)` times g) equals the review's two forms: E 0.105 and
  light 0.047 in all three.
- **Placebos.** 87 to 96 % of the held blocks end further off, and E of the blocks under 0.6 is 0.36 to 0.48
  against 0.36 and 0.37 in the default.
- **By eye**, four of the six windows where 2 nodes to the base differ most from the exact rule: marks beside bright things, no line that follows a
  contour of M in the skin (`crops/`, with captions).

### The control that did not fail

Two nodes WITHOUT the split between them were meant to be worse. They crossed no line (E 0.104; 0.23 % of held
blocks over half the noise). By the rule written beforehand that reads "**not told apart**": these measures
cannot show that the split is needed. Three controls were then added, written down before they ran
(`expected-before-after.txt`, `1cc5c4602`), but after main was seen:

| Control, levels 2 to the base | E | Light off | Lines |
| --- | --- | --- | --- |
| one node an octave, no split | 0.104 | 0.046 | holds all |
| tail counted as r = 0.25 | 0.127 | 0.071 | crosses 1 and 2 |
| tail counted as r = 0.4, broken on purpose | 0.168 | 0.129 | crosses 1, 2 and 3 |

So the lines can be crossed, and what matters is how far down the tail is put, not how fine the nodes are. The
tail at r = 1/16 must stay. A coarser form might save memory; that is ARGUED, and this is one capture. The line
for lines along M was crossed by made pictures only, by no arm on the crops.

### The lower ramp (0.35 to 0.7), for information

2 nodes to the base: E 0.103, light off 0.043. Each arm is held against the exact rule at the same ramp. Black
px in r0 cross their line: 3771 against at most 3696, and at levels 2 to 4 by 3 px, 4308 against 4305. That is
still under the count at the ramp taken here (4684 and 5196). A yardstick: the exact rule at levels 2 to 4 with
r0 0.4 instead of 0.5 crosses the same line, 5643 against 5520.

### Files

- `qf-hazerule/scripts/slots.py`: the node form as the fold would compute it, planes in order, single
  precision, two half-stacks that are joined. `run0b.py` runs the arms and prints the lines; `diff.py` makes
  the difference pictures; `selfcheck.py` tries both on made arrays (`selfcheck.txt`).
- `rule.py`, `prep.py`, `locked.py` and `guard.py` are copies from the review of `qf-haze` (`408b8cc7f`). The
  first lines of `rule.py` say what was changed.
- `qf-hazerule/tables/`: what the runs printed and their figures. `lines.txt` has every arm and every line.
- On made arrays the node form acts like the exact rule with r0 between 0.40 and 0.53, or 0.46 and 0.52 with
  four nodes an octave. The order of the planes and the split into halves change the result by at most
  0.0004 DN on bands of 400 DN. Under the ramp the result is today's, to the bit.

## Stage 1, first piece: the slots in Rust

`crates/strehl-core/src/evidence-slots.rs`, a module of pure functions, called by the second piece.
Settled: 2 nodes an octave with the split, the tail at r = 1/16. The node count is one constant.

- `add` puts a plane into a place, `rise` moves nodes that leave the window into the tail, `join` adds a half-stack,
  `Rule::gains` gives what each slot is multiplied by at the end, `weigh` makes the sums. Where the ramp is 0,
  `gains` gives nothing and the caller uses today's sums.
- **Golden vectors.** `evidence-slots-golden.txt` holds 40 made places of 10 planes, written by
  `qf-hazerule/scripts/golden.py` from `slots.py`. Greatest evidence, slots, plain sums, joined halves, ramp, and the
  weighed sums under the reference's gains are the same bits. The gains themselves are up to 13 last places
  apart. The reference takes the power in f64, the module in f32, as a device will; the bound tested is
  1 + 4 |ln g| last places. `slots.py` was split into smaller functions for this; its self-check prints the same.
- **Order and halves**: 400 made places of 40 planes, five ways to deal them, at most 0.0002 DN from one f64 sum
  that knows the greatest evidence beforehand. The bound tested is 0.0105 DN, for bands up to 1000 DN.
- **Under the ramp** the result is today's, to the bit.
- **The rule acts** as the exact one with r0 0.4030 to 0.5325; planes far below keep at most 2^-48.
- Seven broken versions each fail at least one test (`qf-hazerule/tables/slots-mutations.txt`): window off by
  one, tail at 1/4, shares swapped, a slot not cleared, the other half not raised, four nodes, no test of the ramp.
- One addition to the reference: ln g is not let under -60, as for the fold's own weight. It is only reached over
  k 28 at r0 0.5.

`weigh` divides a place's sums by their greatest weight to stay in range. So only the quotient means anything:
two half-stacks must be joined as slots and then weighed, never added after weighing.

MEASURED with `cargo test --locked --jobs 6 -p strehl-core --lib evidence_slots -- --nocapture`, debug and release.

## Stage 1, second piece: the CPU fold

`crates/strehl-core/src/pyramid-relative-evidence.rs` holds what the fold keeps. `BandMerge::with_relative_evidence`
turns the rule on before the first plane, from level 2 to the base or to a chosen level. Only tests call it.

- **Each plane.** At level 1 the finest level's evidence is brought down on a chain of its own. After today's sums,
  which stay, the same weights and bands go into the slots, the base with today's base weight.
- **The finish.** Each place's sums are weighed under the rule. Where the ramp is 0 it takes today's sums. The gate
  of the ensemble and the clamp follow as before.
- **Halves.** `absorb` joins the slots. `share_relative_evidence` gives two halves one greatest evidence, for when
  each is finished by itself. Call it before either finish.
- **Memory.** `relative_evidence_floats` gives the size: 1 + 7 x (1 + planes) floats a place. It is not in
  `accumulator_floats`, because a test holds that equal to the estimate that plans the chunks.
- **Refusals.** `relative_evidence_refusal` names the settings the rule does not run with. A merge with the rule
  refuses an outside executor, so the device cannot fold it by mistake and drop the rule. A depth guide stops it.

What the tests show (MEASURED, debug build):

| Test | Result |
| --- | --- |
| A made stack of 12 planes against the replay (`qf-hazerule/scripts/golden-stack.py`) | at most 0.0005 DN apart (bound 0.01); the rule itself moves these levels by up to 8.5 to 30.9 DN |
| The picture against the collapse of those bands | same bits |
| Two halves absorbed against the whole | at most 0.00001 DN apart |
| Two halves that share | both have the whole's greatest evidence, same bits |
| Coarse contrast without fine evidence | today's picture, same bits |
| Texture left beside a bright thing | today 0.48, with the rule 0.91, evidence from planes 6 away 0.47 |

- **The made fault.** The limits were set before the first run: today under 0.8, the rule over 0.9, the wrong depth at
  most 0.05 above today. The first run failed them: today 0.23, the rule 0.41, the wrong depth 0.53, so there
  the placebo did better than the rule. The fine texture of that scene lay under the noise the fold was told of,
  which leaves the rule little evidence (ARGUED). The scene was then given stronger texture and a brighter ground, with
  the limits unchanged, and passed. So this shows that the wiring acts, on one scene made for it. It does not show how
  much a real picture gains, and texture near its noise stays an open question for the renders.
- **Rule off.** Five made stacks (3, 4 and 12 planes, lift on, gate on and off, halves and the joined whole) through the
  source before and after this change: pictures and sums the same 25 MB, bit for bit. No render was made.
- Nine broken versions each fail at least one test (`qf-hazerule/tables/fold-mutations.txt`). One of them passed at
  first, so the test without fine evidence was made stricter.
- `cargo test --locked --jobs 6 -p strehl-core --lib`: 915 passed, 0 failed, 13 ignored. Before the
  change 908 and 13; the seven more are the new tests. In a release build the evidence tests give the same figures.

## Stage 1, third piece: the switch

`STREHL_PYRAMID_COARSE_EVIDENCE=relative` asks for the rule. Unset or `off` is today's fold. Any other
value stops the program with a reason. The stack command puts the rule into its merge configuration, so
every chunk and half-stack has it. Both halves are finished under one greatest evidence.

- **The lateral-colour preview folds without the rule**, and the log says so.
- **Refused for now**, each with its reason in words: source-region repair, session fusion, depth-guided
  fusion, coarse bands that are averaged, a hull per level, and whatever the outside fold refuses. The
  render of the jewel beetle at the desktop's settings meets none of them.
- **The record** of a render names the rule only when it is on. No restoration cutoff of such a render
  is kept for another one.
- **The desktop cannot turn it on.** It strips every `STREHL_` name it does not set itself.
- The preview's store keys hold every `STREHL_` name, so the first render with the switch runs the
  preview once more.
- **For the experiment only, and gone since candidate 25:** a second variable took other numbers for the
  rule. The renders below at levels 2 to 4 and at other numbers were made with it, by the build of
  `6b3e00869`; no later program reads it.

## Stage 1, fourth piece: the device fold

The design note let the host compute what each slot is multiplied by. This was not needed: the shader
has the fold's own logarithm and power, which give the CPU's bits. So everything runs on the device, and
only a host merge that keeps sums reads the slots back.

- Three kernels in `fold.wgsl`: `rel_add` (one plane into the slots), `rel_join` (the other half),
  `rel_resolve` (the finish). `crates/strehl-gpu/src/relative-evidence.rs` holds the layout and the
  calls.
- Each accumulator has a buffer of its own, at binding 12. With the rule off it is a stand-in of 16
  bytes and no new kernel runs. The memory estimate and the binding limit count the slots.
- **GPU against CPU** (`cargo test -p strehl-gpu --test fold relative_evidence -- --ignored`), MEASURED:
  12 planes with and without the site lift and 4 planes, levels 2 to the base, 2 only, and 2 to 3. Two
  halves, two chunks. Every slot, every greatest evidence, both halves' pictures and the full stack are
  the same bits. The input has places under, on and past the ramp, and sums that moved into the tail.
- **Broken on purpose**, MEASURED (`qf-hazerule/tables/device-mutations.txt`): eleven broken versions of
  the device path each fail that test. One passed at first, a join that leaves out what the other half
  moves into its tail. The test always shared the greatest evidence before it joined, so nothing was
  left to move. A case that joins without sharing was added.
- **Unset, the renders have their old bytes**, MEASURED on the device fold at the desktop's settings
  (`qf-hazerule/scripts/lane.py`): jewel beetle pass 1 `d8cc0d6c4dcadf16`, pass 2 `66d7ee0917e0b69e`,
  green-gold scarab of 15 November `704a43aa6ca53337`. `byte-freeze` holds its five frozen renders.
- **Other checks**, MEASURED: `strehl-core` 917 passed, 0 failed, 13 ignored; all `strehl-gpu` tests,
  the ignored ones too; the switch's four tests in `strehl-cli`; clippy names no place in the new files;
  `--features multi-stack` compiles; `scripts/check-defaults.py` differs from main by the switch's two
  rows. The whole `strehl-cli` suite was not run.
- **Not covered:** the program's self-test, which decides whether a device may fold, does not try the
  rule. This is owed before any default. So is a whole render on the CPU fold with the rule: a four-shot
  stack does not fit this PC's memory that way.

## Stage 2: the jewel beetle with the rule on

Pass 1 of the jewel beetle, 107 planes, the desktop's settings, device fold,
`STREHL_PYRAMID_COARSE_EVIDENCE=relative` (`scripts/lane.py`, `scripts/stage2.py`). All figures are MEASURED
unless marked. This is the capture on which the rule was tuned.

**The skin's grain comes back beside the flakes and the rim. The built rule does what the replay said, to
three figures. One new blemish is visible, a yellow patch. The ground stays black.**

### The device against the replay

Judged by error and light against the captured sharp plane, on the review's three crops. "Device" is the
program's own finished planes (`scripts/finish-dump.patch`, a build that writes them out; its masters have
the same hashes).

| | Default, device | Rule, device | Rule, replay | Rule at levels 2 to 4, device |
| --- | --- | --- | --- | --- |
| E, 103 lost blocks | 0.682 | **0.181** | 0.181 | 0.206 |
| Light off, the same | 0.274 | **0.063** | 0.063 | 0.077 |
| E, 406 unjudged blocks | 0.203 | **0.103** | 0.103 | 0.117 |
| Light off, the same | 0.145 | **0.046** | 0.046 | 0.061 |
| Held dark blocks further off | | **0.48 %** | 0.50 % | 0.36 % |
| Px with a colour at or under 0, r0 / r1 / r2 | 9639 / 15355 / 6241 | 4739 / 15338 / 6756 | 4684 / 15335 / 6754 | 5261 / 14849 / 6297 |
| Ground of r2, median and 99.9 %, DN | 1.142, 6.02 | 1.147, 6.05 | 1.145, 6.05 | 1.142, 6.02 |

The device is 0.07 to 0.14 DN from the replay in the median, 5.9 to 8.1 DN at 99 %. The default is as far
from its own replay (0.06 to 0.15 and 5.9 to 8.2), so this is the replay's margin and not the rule's. The
replay leaves out the site lift and starts at the crop's edge; that these are the reason is ARGUED.

### The whole picture

| Finished master, rule over default | Levels 2 to the base | Levels 2 to 4 |
| --- | --- | --- |
| Ground: median, 99.9 % | 1.001, 0.998 | 1.000, 0.999 |
| Light to 12 px outside the outline at ten times the ground | 1.006 | 1.008 |
| Light outside the bright outline: to 12, 30, 60 px | 0.997, 0.995, 0.993 | 0.997, 1.000, 1.001 |
| Px of the animal with a colour at or under 0 (default 960868) | 940759 | 937812 |
| Px of the animal black in all three (default 442) | 422 | 421 |
| Light of bright places | 1.026 | 1.023 |
| Deep blue parts (default 7346), magenta parts (7393) | 7378, 7292 | 7376, 7298 |

- **By eye** (`crops/stage-2/`, native pixels, default left, rule right, one transform): grain and small
  lights return beside flakes and rim. The coloured outline round the flakes goes. The brown glow outside
  the lower edge gets narrower. A grey and a violet haze go elsewhere. Four other places without the fault
  look unchanged.
- **New blue and magenta parts**: 97 and 91 that the default does not have within 2 px. The largest three
  blue ones and one magenta one lie in skin of that colour by eye. There is no captured plane to hold them
  against outside the crops.
- **Where it changes most** (`tables/stage-2-lifted.txt`): of 209924 blocks of 16 px, 95 get brighter and
  169 darker by over a half. One of the clusters lies at the yellow patch. A dark violet spot at 302,4415 was
  not checked against a captured plane.
- **Where the haze stays**: flat dark patches round 3000,4500, where the finest level is under the floor.
- **Texture near its noise**: the made fault had failed with such texture. In the crops looked at, no place
  of this kind got worse but the patch below. That is no proof: the eye finds only what it is shown.

### The yellow patch at 2134,1046

It is in the finished picture: 83 DN of green against 30 in the default. The captured planes from 58 to 66
show 30 to 34. The replay was taken apart level by level there (`scripts/patch-cause.py`,
`tables/stage-2-patch.txt`; the replay has 74 against 26).

- **Most of it is a fault of today's fold that the rule uncovers.** Level 1, which the rule leaves alone,
  adds 29 DN there. The sharp plane alone would add -2.5. The default has the same 29 DN, but its levels 2
  to 4 are 167 DN too low, so its sum falls under the least captured value and the clamp holds it at 26 DN.
  With those levels put right the 29 DN show.
- **About 10 DN are the rule's own.** At two places to the right, plane 62 is the sharpest with 1.8 and 2.0
  floors. Plane 0 is bright and far out of focus and has 0.6 and 0.5 floors. The rule cuts its weight by
  0.0015 and 0.00002, which is not enough: before the cut its weight was still further above the sharp
  planes'. That plane 0's evidence there is noise is ARGUED.
- No other setting tried removes it: `r0` 0.35 to 0.8 gives 91 to 66 DN, a ramp from 2 to 4 floors 48 DN,
  and that ramp had failed the review. These were tried after the cause was seen.
- The rule at level 1 too is not a cure: the review tried it and the patch still reads 61 DN.

### Cost, not a timing

One render each, with other lanes at work: the fold's trace reads 34.3 s with the rule and 34.4 s without,
and handing the planes to the device 0.22 s against 0.17 s. Both half-stacks take 9619 MB on the device
against 8734 MB (+10 %). The card had 28.0 GB free, so about 18 GB stay free. The preview folded without the
rule, and its measured lateral colour is the same in every digit the log prints (red t +0.103, -0.298 px,
scale -165.0 ppm).

The render's log calls the fold "bit-identical to the CPU fold" with the rule on as well. That line comes
from the self-test, which does not try the rule. The tests above show it on made stacks only.

### The dark line and the ground of the beetle

- **The dark line round the two flakes goes: 20.8 % of the outline to 1.1 %**; the raws read 0.9 % (MEASURED on
  the restored masters with the glint lane's `line.py`). Levels 2 to 4 give 1.3 %.
- **The ground stays black.** In the finished export 99.783 % of the bare ground is exactly black without the rule
  and 99.787 % with it, and no new shape shows at 100 times the light (`scripts/ground-export.py`).

## Stage 2: three more subjects

Device fold, levels 2 to the base, ramp 0.7 to 1.4, each beside its unset render, then the restoration and an HDR
export with the subject's own edits. The unset masters have the hashes they had to have.

| Subject | Unset master | Master with the rule |
| --- | --- | --- |
| dragonfly's wings, 151 planes | `754588422a1482eb` | `7604644d4cfde9a6` |
| green-gold scarab | `704a43aa6ca53337` | `f701f9b6987ff075` |
| green scarab | `af2f8af5f5405132` | `a56a529ffdb90b84` |

**The device does what the review's replay did.** Over the review's seven rectangles 99 % of the px lie within 0.32 DN,
and the worst is 3.8 DN on 939 (dragonfly, picture 7804,1030). Its default differs from the replay by as much. The
figures are for the replay with the same slots (`tables/stage-2-device-replay.txt`).

### Gains

| MEASURED | dragonfly | green-gold | green |
| --- | --- | --- | --- |
| At-risk skin, error E | 0.516 to 0.123 | 0.545 to 0.087 | 0.540 to 0.418 |
| At-risk skin, light off | 20.0 to 7.5 % | 16.6 to 1.7 % | 22.3 to 14.4 % |
| Skin the default holds, error E | 0.071 to 0.065 | 0.077 to 0.065 | 0.092 to 0.084 |
| Light back / lost, picture px | 37052 / 796 | 17804 / 324 | 35320 / 2128 |
| False light gone / new, picture px | 6656 / 3220 | 36 / 0 | 116 / 104 |

The first three rows are read before the restoration, against captured sharp planes; the last two after it, against the
glint review's reference scans.

| Light over the raws after the restoration, sum | default | rule |
| --- | --- | --- |
| dragonfly, tail plate 9304,1872 | 0.908 | 0.998 |
| green-gold, band 4544,2464 | 0.764 | 0.945 |
| green, 3888,5136 | 0.602 | 0.796 |
| green, 4590,3750 | 0.596 | 0.794 |
| green, 2740,4512 | 0.583 | 0.944 |

The green scarab's column is weak in absolute terms: the fit of its colours to camera green is 9 % low in the median
and spreads from 0.81 to 1.14. The two arms can be compared with each other.

By eye, at native scale:

- Green-gold skin at 4960,4608: a flat green strip along both edges has its grain again. The clearest gain of all.
- Dragonfly: the wing's speckle and its thin cross veins come back; red veins turn white; a coloured blur at 5415,1602
  goes; the square steps at the edges of glints go.
- Green scarab: the holes in the glint at 2712,4502 fill, and hairs on the edge show whole.

### Harms

- **The two discs on the dragonfly show after the restoration.** At 6772,1247 the light goes from 1597 to 3489 DN, at
  7819,1412 from 2163 to 3968. Both are in the default, smaller and fainter. In the picture each is one more pale blob
  among many. They are 2392 of the 3220 px of new false light.
- **One new faint patch lies on the green scarab's ground**, below the edge at 3620,5340: about 0.03 nits where the
  default is black. The ground key does not take it away. It shows only in a raised crop. Whether a
  captured plane has it was not checked.
- **Else the ground is as black as before.** Exactly black: dragonfly 99.991 to 99.993 %, green-gold 99.302 to 99.292 %,
  green 99.279 to 99.261 %. Other new light looked at there is the tips of hairs and veins.
- **The dark line on these three is not judged.** The count over every bright thing gives 27.3 and 28.3 %, 35.1 and
  36.5 %, 41.4 and 41.5 %, and 33 and 31 % on the whole beetle. On grain it counts the grain. By eye no line
  appears at the two places where the count rises most, 4612,2475 (green-gold) and 2712,4502 (green).
- **Px with a colour at or under 0** go from 495651 to 528715 on the dragonfly and from 5277414 to 5472342 on the
  green-gold scarab. On the green scarab they fall, 7069302 to 6963855. Where they lie was not looked at.
- **Weak texture:** of the texture the default holds, only 6 blocks on all three lie between 1.4 and 2 floors, too few for
  a figure. The place with the most loss under 0.35 floors on the green-gold scarab (4600,4200, 13
  blocks, E +0.093) shows no loss by eye at ten times the light; the dragonfly's (8600,1800) shows more
  grain with the rule. The review's rise at known truth still stands.

Device memory: the fold needs 5566 MB against 5121 MB. Tables: `tables/stage-2-after.txt`, `stage-2-ground.txt`,
`stage-2-outline-beetle.txt`. Scripts: `after.py`, `against-review.py`, `ground-export.py`. Crops: `crops/stage-2/dfly`,
`ggs`, `gs`, with the same captions file.

## Not done

Not cleared for default: the review found no setting that passes all its lines. Owed before one:

- an independent review of this stage, and the subjects kept unseen,
- the rule and the glint fix in one render,
- the discs: a glint out of focus wins the finest levels, which this rule takes as truth,
- timings by rule 51,
- the yellow patch: level 1's own fault, and the far plane that keeps its weight,
- the self-test of a device, and a whole render on the CPU fold with the rule,
- region repair, session fusion, depth-guided fusion and a hull per level, which are refused with the rule on,
- the sweep variable taken out (done in candidate 25, [`qf-c25.md`](qf-c25.md)).
