# qf-specks: bright specks on single sensor sites, in one frame only

> **Status, 2026-12-22: done; [reviewed](reviews/qf-specks.md) on the jewel beetle's capture, verdict FIT**
> for the next candidate, off by default. The switch is `STREHL_SITE_HITS=reject`; its code is on branch
> `impl/qf-specks`, not on main. Owed before it is on by default: timings (rule 51) and the CPU fold.

**The specks are particle strikes on the sensor, and in the two published pictures nobody will see them
without zooming in: 3 on the weevil's black ground and 12 on the green scarab's, one or two pixels
each.** A switch, off by default, takes all 15 to exactly black. No glint was taken on any of eight
captures, as judged by signs the switch does not read.

- **What they are.** Charge left by single particles, about one a minute per cm2 of sensor, in tracks of
  up to six sites. The count grows with shutter time, not with frames or heat (section 2).
- **What a person can see.** At full size a coloured dot of one or two pixels, 30 nits at most; at Web
  size 6 nits at most. The single-shot survey, not published, has one of 125 nits that shows by itself
  (section 3).
- **Why the engine keeps them.** Each scene point is seen once in red, once in blue and twice in green,
  and nothing compares the shots. A green strike enters at half height and wins its place as contrast
  (section 4).
- **The rejection.** `STREHL_SITE_HITS=reject`, from a parked lane. As parked it also took glints, 19 of
  84 sites on night 11. Two conditions were added; off is byte-identical (section 5, section 6).
- **The price.** Strikes on lit surfaces stay in, because there they look like glints (table in section
  5).
- **Not shown.** No independent review, no timing (rule 51), no CPU-fold render. The dust round the
  animals, more dots than strikes on the weevil, is untouched (section 3).

Lane `qf-specks` of the quality fixes of 2026-12-18, ledger row `quality-fixes-qf-specks-2026-12-21`.
Worktree `C:\strehl-scratch\impl\wt\qf-specks`, branch `impl/qf-specks` from main `5c2d1c9d2`, not
merged. Scripts, tables and crops are in [qf-specks/](qf-specks/). Not independently reviewed.

Every number is MEASURED with the script named beside it unless it says otherwise. Captures were read
only. Engine: `strehl-cli.exe` of candidate 23 for exports, this lane's builds for renders (hashes in
section 6). Levels are DN over black at ISO 100 (0.404 DN an electron, read noise 1.33 DN). 203 nits is
display white.

## What came from the parked lane

Lane `frontier-impl-p2-hits-2026-12-13` had already built a rejection, `STREHL_SITE_HITS=reject`
([p2-hits.md](../frontier-impl-2026-12-10/p2-hits.md)). Its code was brought over by path as one patch
(`git diff e460c0ab6 8f380a59e -- crates`, applied without a hand edit, commit `72681cd08`):
`site-hits.rs` in `strehl-core` and `strehl-cli`, its tests, and the hooks in `merge_cmd.rs`,
`fold-trace.rs`, `pixel-shift-cmd.rs` and the two `lib.rs`. Its ground-islands switch was left out. The
branch was not merged. That lane's numbers were used as leads only; the detector here is separate and
reads the raw files itself.

## 1. The detector

`scripts/sp.py`. A lone site stands more than 8 sigma of the injected noise model over the largest of
its eight nearest same-colour sites. It is a speck when, in each of the other three shots of its group,
no same-colour site within 2 sites of the same scene point reaches a quarter of it, and nothing near is
clipped.

**The optics bound** (`optics.py`, Airy over a 3.76 um site, DERIVED). A point of light cannot be in one
shot only: the other three shots see at least 0.52 / 1.00 / 0.32 of its peak in red / green / blue at a
working f-number of 11.8, and 0.76 / 1.00 / 0.61 at 18.5. Within one frame the bound is weak: a pure
blue point at 13.1 gives its nearest same-colour site only 0.013. So a single frame cannot tell a hit
from a small blue glint by shape. The brief had assumed it could.

**Inputs that must and must not be flagged** (`controls.py`, night 11 plane 30,
`tables/controls-night11.txt`):

| Input | Result |
| --- | --- |
| Noise alone at the model's level, 240 M sites | 0 flagged (268 at 3 sigma, so the test can fail) |
| Plants on dark ground, 100 DN and more | all found; at 30 DN 60 to 86 % |
| Plants over 300 DN surroundings | 0 to 2 % at 100 DN, 22 to 54 % at 300, 66 to 98 % at 1000 |
| 4000 points of light in all four shots, f-number 18.5 | 0 flagged |
| The same at 11.8 | green 0, red 0, **blue 23, white 11**: a limit of the quarter share |
| 500 sites bright in all four shots | 0 flagged |
| 1366 lone sites beside a clipped sample | left alone; 1 would have passed the witness |

**Decoding.** The mean of four lit frames agrees with the engine's `lamp-check` to 12 digits, and single
sites agree with the values the engine logs (site (3771, 5011) of night 11: 5969 here, 6481 less 512
there).

## 2. What they are

**Particle strikes.** The dark frames of night 11 (200 frames, lamp off, 571 s at ISO 100 and 40 s at
ISO 320; `darks.py`, `darkstat.py`, `tables/darks.txt`) hold two populations:

- Under 60 DN: over a million excursions, 91 to 97 % at sites that swing in other frames too. Noisy
  sites, in the injected model's tail.
- Over 60 DN: rare, and nearly always at sites quiet in every other frame.

| Hypothesis | What the rare ones do | Verdict |
| --- | --- | --- |
| Read noise, or anything per frame | None in 48 frames of 1/8 s and less; a rate per second fits better than a rate per frame by 48 in log likelihood | refused |
| Sites that blink | 60 to 100 DN: 9 % recur; at 1000 DN and more 0 of 5. In between 14 to 31 % recur, partly one site that stayed lit (section 5) | not the main cause |
| Heat | 0.152 a second after 16 minutes of running, 0.146 after 1 h 45 min | refused |
| Particles | 0.149 a second over 60 DN [0.119, 0.184]; over half cover two sites or more, tracks up to 6 sites; colours 21 / 42 / 22, as the filter's 1 : 2 : 1; median charge 361 electrons | **fits** |

The rate is 1.16 a minute per cm2 [0.94, 1.42]. Sea-level muons give about 1 on a level sensor and half
that on an upright one (literature figures from memory, UNVERIFIED), so the size is right but the kind
of particle is not shown.

**In lit frames**, on dark ground only, where a glint cannot stand (`scan.py`, `count.py`, `survey.py`):

| Capture | Shutter | Over 60 DN, a second of shutter and whole sensor | Over 129 DN, a shot and whole sensor |
| --- | --- | --- | --- |
| Dark frames | 1 to 8 s | 0.149 [0.119, 0.184] | |
| Night 11, four-shot | 8 s | 0.10 [0.08, 0.13] | 0.30 |
| Green scarab, four-shot | 2.5 s | 0.11 [0.09, 0.13] | 0.10 |
| Night 11 survey, single | 1.3 s | 0.16 [0.09, 0.27] | 0.10 |
| Glitter weevil, four-shot | 0.25 s | 0.17 [0.10, 0.25] | 0.02 |

One rate a second within a factor of 1.7 over a range of 32 in shutter. The two longest read low; the
four-shot detector misses tracks whose sites are each other's neighbours, which may be why (ARGUED). An
earlier message of this lane gave 0.13 for night 11's 8 s shots: that counted the whole frame, glints
too.

Night 11's 1/8 s shots hold 5 such sites over 60 DN on dark ground in 128 shots, where the rate asks for
about 1. Open.

The survey's 632 DN speck (frame 107, site (2749, 217)) is found again. On a lit animal the
quarter-share test counts glints as well: section 4.

## 3. What reaches a finished picture

`dots.py` takes every separate spot over 0.02 nits, at most 40 px across, on the ground of the finished
full-size HDR file, and asks what every plane saw there: a one-shot speck, or light in three planes
running (dust, which belongs to the subject). The same question 200 px beside each spot is the control.
The first form of the dust test called every control place dust and was thrown away.

| Picture | Hits | Dust | Neither | Brightest hit, full / Web, nits | Control: hits, dust |
| --- | --- | --- | --- | --- | --- |
| Glitter weevil, published | 3 | 28 | 1 | 30 / 6 | 0, 10 of 32 |
| Green scarab, published | 12 | 8 | 3 | 12 / 1.8 | 0, 3 of 23 |
| Night 11 close-up, four-shot | 5 | 0 | 2 | 2.6 / 0.3 | 0, 0 of 8 |
| Night 11 survey, single shot, unpublished | 9 | 17 | 37 | 125 / 18 | 0, 5 of 63 |

Night 11's five leave out one satellite spot beside a hit. One of the weevil's three was classed by hand
(`trace.py`): a diagonal track of five sites, 213 to 564 DN, in shot 2 of plane 134. The detector misses
such tracks when their sites are each other's neighbours.

**Can a person see them?** At Web size in the published pictures, no, except enlarged: the brightest is
6 nits on one or two pixels. At full size each is a coloured dot of one or two pixels, found at 100 % if
looked for (`crops/weevil-ground-full.png`, `crops/scarab-ground-full.png`). In the survey the brightest
shows at full size without being looked for (`crops/survey-ground-full.png`).

**The ground key** removes most of them: of the scarab's 81 mapped sites of 129 DN and more on the
ground, 21 leave over 0.1 nits, and of the weevil's 12, 6 (`reach.py`; sites, so a hit on two sites
counts twice).

**On the animal** a hit passes for a glint. Near most of the strongest places tens to thousands of
points are as bright within 300 px. Which of them are hits cannot be read from the picture.

**Dust, for a decision elsewhere** (`dust.py`; nothing was built):

| | Dots | Full size, nits: median, brightest, over 1, over 5 | Web, the same | px over a tenth of the peak | To the animal, px |
| --- | --- | --- | --- | --- | --- |
| Weevil | 28 | 0.59, 5.0, 11, 0 | 0.41, 3.8, 5, 0 | median 37, 1 to 261 | median 18, 27 of 28 under 50 |
| Scarab | 8 | 0.02, 5.4, 1, 1 | 0.11, 2.0, 1, 0 | median 2, 1 to 461 | median 33, 8 of 8 under 50 |

The dots called dust hug the animal, so the ground key could not take them by level or distance without
also taking the animal's edge, hair tips and all (ARGUED from the distances; not tried). Some may be
hair tips. The counts are upper figures, as the control shows. The hits lie anywhere: median 1050 px
away on the weevil, 371 px on the scarab.

## 4. Why the engine keeps them

**Four-shot stack** (VERIFIED by reading, confirmed with plants):

1. Red and blue at a site come from the one shot that saw them; green is the mean of the two that did
   (`crates/strehl-cli/src/align_cmd.rs:4632`; the same rule in `strehl-core/src/pixel-shift.rs:1328`,
   `assemble`). Nothing compares the shots site by site, so a green hit enters at half its height and a
   red or blue one whole.
2. The fold chooses frames on green alone, and all colours share the weights
   (`strehl-core/src/pyramid.rs`, `add_frame`; on the device `strehl-gpu/src/fold.wgsl:345`).
3. So a green hit makes contrast on empty ground, wins its place, and stays near a half. A lone red or
   blue hit makes no green contrast, is not chosen, and is thinned over all planes to about 1 %.

**A track undoes the red and blue case**: if one of its sites is green, that site wins the place for the
red or blue beside it. Plants (`speckplant.py`, `plantcmp.py`; 32 planes of 8 s, restoration off, dark
ground, the share of the planted DN left in the master; the master is white balanced, so colours do not
compare with each other):

| Plant, switch off | Red | Green | Blue |
| --- | --- | --- | --- |
| The review's, one site, 630 DN | 0.01 | 0.41 | 0.02 |
| This lane's, short track, other shot and levels, 633 DN | 0.45 | 0.36 | 0.56 |

**Single-shot stack.** The demosaic spreads any colour's spike into green
(`strehl-core/src/demosaic.rs:162`, `F_G`: half of it at the site), so every colour wins its place
outright (VERIFIED by reading; the review's single-shot plant is its measurement). The switch is not run
there: `merge_cmd.rs:10129` says so in the log.

## 5. The rejection

**As parked it is not safe.** It takes the green remainder away, but also real glints. The 1.3 s shots
of the same planes are a witness it never reads (`truth.py`; a glint must stand there at 1.3 / 8 of its
light):

| Night 11, 32 planes, over 129 DN (this lane's copy of the test) | Hits | Glints | Undecided |
| --- | --- | --- | --- |
| As parked: 84 sites | 56 | **19** | 9 |
| Own-colour background and other shots each under a tenth | 27 | 0 | 0 |

On the weevil the parked rule would take 150 sites where the dark ground's rate asks for 18 [9, 31]
(`heldout.py`).

**What was changed**, in `strehl-core/src/site-hits.rs`, behind the same switch, still off:

- First look: the other shots see under a tenth of the excess, not a quarter (`witness_alone`).
- First look: the light round the site is under a tenth of the excess (`dim`), both in its own colour
  and as the median of the other 24 sites of its 5 x 5 over all colours.
- Second look, beside a confirmed hit: as it was.
- Every site changed is named in the log.

**How the numbers came about.** A half for the background was first chosen on night 11 and the weevil.
The engine was then run with it on five captures, and `judge.py` called two of its sites glints:

- Scarab, plane 52, blue: 158, 244 and 331 DN at one scene place in three planes running. The wing case
  there is lit green at 400 to 600 DN and dark only in blue (`tables/site-scarab.txt`). So all colours
  count now.
- Dragonfly, plane 64: the four shots differ up to fourfold round the place, so something moved
  (`tables/site-dragonfly.txt`). The surroundings stood at 0.24 of the excess. So the limit is a tenth.

The scarab and the dragonfly therefore shaped the rule and are no longer independent tests. The verdicts
from before are in `tables/before-final/`.

It gives up hits on lit surfaces, where they pass for glints: 29 of night 11's 56 in the table above.
All 13 on dark ground stay, and so do all 15 hits on the ground of the two published pictures
(`beforeafter.py`, below).

**The engine's own test, judged by signs it never reads** (`judge.py`, from the engine's log): the same
scene place in the planes before and after, and the shorter shots where there are any. Controls: points
of light that the other shots do see, and each taken site read 60 sites aside.

| Capture | Part in choosing the rule | Sites taken, first look (second) | Hits | Glints | Open | Control: glints called hits |
| --- | --- | --- | --- | --- | --- | --- |
| Night 11 | shaped it | 50 (18) | 50 | 0 | 0 | 3 of 224 |
| Weevil | shaped it | 15 (8) | 15 | 0 | 0 | 0 of 219 |
| Scarab | shaped it | 83 (49) | 83 | 0 | 0 | 0 of 300 |
| Dragonfly | shaped it | 21 (12) | 21 | 0 | 0 | 0 of 201 |
| Green-gold scarab | none; seen once with the first form (21 hits, 0 glints) | 19 (11) | 19 | 0 | 0 | 0 of 325 |
| Ladder of 2026-12-06 (`stack-1796555766941-2293`) | none | 7 (4) | 7 | 0 | 0 | 0 of 296 |
| `stack-1796590004308-2293` | none | 0 (0) | 0 | 0 | 0 | 0 of 291 |
| `stack-1796648455445-2293` | none | 3 (2) | 3 | 0 | 0 | 0 of 290 |

**Held out: 29 sites, 29 hits, no glint.** With none in 29 the true share of glints among sites taken
may still be up to 10 % (95 %, DERIVED). The last two stacks are lit nearly everywhere: 19.6 and 25.1
million candidates, none and three taken, where the shutter time asks for about 7 and 15 (`expect.py`).
They test glints hard and catching hardly at all. The second look's sites stand beside a confirmed hit
and were not judged one by one.

Two signs where the plane has a shorter group: 28 of night 11's 50, and 7, 3 and 2 of the held-out 19, 7
and 3. Elsewhere one: a point of light is only defocused by one focus step, so the next plane still
shows it (Airy and defocus, `tables/optics.txt`), and a strike it does not.

**Worst cases, planted** (`glintstress.py`, 72,000 points of light on dark ground, this lane's copy of
the test): none taken at any aperture while the shots move by up to 0.3 px and lose up to a fifth of
their light. With 0.6 px and up to half their light, wide open, 0 to 7 of 4000 are taken; at f/8 none.
The weevil's shots move by 0.09 px.

**At a clipped glint** the test stands aside: any clipped sample (95 % of the range) in the site's own 5
x 5 or in any witness window ends it. Night 11's engine log leaves 151,214 candidates for that reason.
Just under clipping there is no guard of its own: such a glint is safe only if its surroundings or the
other shots show it. A site that is itself clipped, alone on dark ground, is repaired.

**What it changes in the masters** (`pair.py`):

| Capture | Places changed by over 5 DN (on dark ground) | 500 brightest glints, largest change |
| --- | --- | --- |
| Weevil | 14 (14) | 2 parts in 10 million |
| Scarab | 102 (77) | 2 parts in 10 million |
| Night 11 | 616 (47) | 5 parts in 10 thousand |
| Dragonfly | 83 (65) | 3 parts in 10 million |
| Green-gold scarab | 12 (12) | 4 parts in 10 million |

Night 11 changes at 616 places for 68 sites because the colour registration is measured on the repaired
frames: red and blue move by up to 0.00003 px everywhere, while the alignment maps are byte-identical
(the two render logs, compared). It shows at the edges of its 50,000 to 800,000 DN glints. So the switch
is not strictly local. The weevil, the scarab and the dragonfly are held against their kept masters, the
other two against off renders with b4.

**What it changes in the finished pictures** (`beforeafter.py`, exports of the owner's saved edits, both
sizes):

| Picture | Hits on the ground, brightest nits off -> on, full; Web | Dust | 200 brightest glints |
| --- | --- | --- | --- |
| Weevil | 3 hits: 30 -> 0; 5.9 -> 0 | all 28 unchanged | at most 2 codes of 1023 |
| Scarab | 12 hits: 12 -> 0; 1.7 -> 0 | all 8 within 0.01 nits | at most 2 codes of 1023 |

Lit places away from a repaired site move by up to 8 codes between the exports although the masters
agree there within 0.004 DN (`lit.py`): that is the lossy encoder. No black pixel became lit: the
brightest is under 0.001 nits (`tables/black-share.txt`). On the animal a hit goes too
(`crops/scarab-animal-off-on-full.png`).

**The price: what the final rule leaves in**

| Left in | Why | How many, how bright | In the finished picture |
| --- | --- | --- | --- |
| Hits on lit surfaces | they pass for glints | first look, against the first form of the rule: night 11 26 of 76, scarab 20 of 103, weevil 0 of 15, dragonfly 34 of 55, green-gold scarab 2 of 21; the strongest +2623 DN (scarab, plane 88) | scarab: none of the 20 stands out as a dot (`left.py`, `tables/left-scarab.txt`); the strongest is at the centre of `crops/scarab-left-in-full.png`, in a plane the fold did not choose there |
| Anything under 129 DN | the floor, 320 electrons | 60 to 129 DN: about 1.7 times as many as over it (section 2) | a green one leaves up to half its height; the review's 100 DN plant stays |
| Sites lit in several shots | the other shots see light there | one in night 11, section 7 | 2.6 nits on the ground, at (8030, 3734) of the close-up |
| Hits beside a clipped sample | the clipping guard | not counted; 50,007 to 1,584,346 candidates a stack end there, nearly all glints | not measured |
| Every hit in a single-shot stack | the switch is not run there | 0.10 a frame over 129 DN at 1.3 s | up to 125 nits in the survey |

**Plants with the final rule** (the review's plant, 32 planes, green on dark ground, DN left in the
master; `tables/plantcmp-review.txt`, `tables/plantcmp-review-final.txt`):

| Planted | Off, median | On, median | On, 90 % | On, most |
| --- | --- | --- | --- | --- |
| 100 DN, under the floor | 28.8 | 28.8 | 50.0 | 59.5 |
| 300 DN | 121 | 0.0 | 135 | 167 |
| 630 DN | 258 | 0.0 | 0.1 | 0.2 |
| 2000 DN | 950 | 0.0 | 0.1 | 0.3 |

About one in ten at 300 DN stays: its ground, called dark up to 60 DN here, is over a tenth of it. Red
and blue on dark ground go from 4 to 40 DN to 0.1 DN or less at the median.

## 6. Builds, identity and tests

| Build | sha256 | What |
| --- | --- | --- |
| candidate 23 | `54092a1e` | exports of section 3 |
| `strehl-b1.exe` | `03b92cb0` | the parked code as it was |
| `strehl-b3.exe` | `caf52a76` | the first form of the change |
| `strehl-b4.exe` | `3dfe5437` | the final rule |

All with `--locked`, release. Resolved flags: `run.py`, `base_env` (the desktop's own, GPU fold), plus
the switch.

**Off is byte-identical** (sha256 of the master):

| Capture | Master | With |
| --- | --- | --- |
| Night 11, 64 planes | `cc01f466981193a7` | b3 and b4 |
| Weevil | `20206763fa66fb21` | b3 |
| Scarab | `af2f8af5f5405132` | b3 |
| Green-gold scarab | `704a43aa6ca53337` | b4 only: no older master of the same code to hold it against |
| 32 planes; the same with plants | `1b3ac0f78d69eed0`; `09674fd6b3bdd9e9` | b1, equal to candidate 23 |

The weevil and the scarab were not rendered again off with b4, which differs from b3 only inside the
test the switch calls (VERIFIED by reading the diff). The dragonfly was not rendered off at all.

**On**: night 11 `1143ce81ee43486a`, weevil `eadeed906dab06d8`, scarab `270392d4ff4f6ee0`, dragonfly
`4a791edf52bf9921`, green-gold scarab `15a4ac0420ef0d4b` (rendered twice, the same), ladder
`bdcae589f1e6be82`, the last two `7bd39895946e8033` and `47f729184a8c864e`.

**A trap met here.** The kept master of the green-gold scarab is candidate 20's. Against it the on
render moves glints by up to 63 %, and so does the off render: the builds since then did that, not the
switch. Off against on is in the table of section 5.

**Tests.** `cargo test --locked -p strehl-core --lib site_hits`: 16 passed. Three are new, and each
fails when its own condition is taken back (`tables/mutations.txt`): a site on a lit background, a blue
site on a green surface, a lone site the other shots see faintly. `cargo test --locked -p strehl-cli
--lib -- site_hits pixel_shift`: 53 passed, 13 ignored. `rustfmt --check` on the three files: clean.
Clippy names none of them (its 44 and 33 errors in the two crates are elsewhere).
`scripts/check-defaults.py`: 0 undeclared of 370, exit 1 for one quality switch that is off by default;
the base was not run.

## 7. Open points and what each step would need

- **A third kind.** Site (7969, 3722) of night 11 reads 388, 453 and 516 DN over its neighbours in shots
  2, 3 and 4 of plane 2 (8 s each) and nothing in shot 1 or in any other plane (`trace.py`, `bursts.py`,
  `tables/trace-night11.txt`). It leaves a 2.6 nit dot, as bright as the picture's brightest hit. A
  dark-frame site, (2547, 6206), does the same for 24 shots out of 152. The test rightly sees them as
  light in several shots and leaves them. They need a test by sensor site across planes. One such site
  in 512 lit shots.
- **The CPU fold:** not rendered, owed at integration. The repair happens at decode, before either fold
  (VERIFIED by reading, `merge_cmd.rs:6086`).
- **Independent review:** the two constants, `judge.py`'s two signs, and glints just under clipping.
  Owed.
- **Rule 51 timings:** owed. The work is on the decoder threads (`merge_cmd.rs:6086`, inside the group
  step), nothing on the device or the fold's thread. The parked lane's hint, on a busy machine: 168 to
  225 ms a plane. The new conditions run only on candidates that no other shot sees, after the scan. A
  second cost is certain: with the switch on, later partial reads decode whole frames
  (`merge_cmd.rs:6169`).
- **Highlight groups** are not tested. Their shots are 6 to 75 times shorter, so they catch that much
  less; but a companion replaces blown light, where the clipping guard stands aside anyway. It would
  need the guard thought anew.
- **Planes folded as one shot** have no witnesses and are named in the log.

**The single-shot path, priced and not built.** Witness: the two planes before and the two after, placed
by the stack's own map, at the same colour within 2 sites. The bound within a frame cannot help (section
1). On the survey's 141 frames, with the first form of the two conditions (`survey.py`,
`tables/survey-price.txt`):

| Survey, over 129 DN | Taken |
| --- | --- |
| Expected from the dark ground | 15 [6, 30] |
| Quarter share, no background condition | 98 |
| Tenth share, background under half the excess | 10 sites, 8 events, the 632 DN one among them |
| The same, witness looked for 40 sites away (must fail) | 106 |
| Both under a tenth, as the final rule (own colour only) | 9 sites |
| The same, witness looked for 40 sites away | 9: here the dark surroundings do all the work, so the survey does not test the witness |

- Risk: a real point of light sharp in one plane only. At close-up steps a plane's neighbour still sees
  most of it, but with wide steps or at the ends of a stack it may not. The first and last planes have
  one-sided witnesses.
- Cost: a scan a frame, about a quarter of a group's (DERIVED: some 50 ms on a decoder thread); up to
  four neighbours held decoded, about 120 MB each, or read twice; and the alignment must exist before
  the frame is repaired, which it does in a finished stack but not while stacking during capture.
- Size: a few days with its review (ARGUED).
