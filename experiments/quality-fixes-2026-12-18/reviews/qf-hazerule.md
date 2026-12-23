# Review of qf-hazerule: the rule of relative evidence across planes

**Verdict: fit to merge with the switch off, after three small changes (section 6). Not fit as a default
yet.** The gain is real and large on two of four subjects. The harm that shows at normal light is
out-of-focus glint discs that come out too bright.

Under review: `impl/qf-hazerule` at 6b3e00869, base f3b9660e6. Reviewer's branch:
`impl/qf-review-hazerule`. Scripts, tables and crops: [qf-hazerule/](qf-hazerule/). Figures are MEASURED
unless marked.

## Pass lines, written before any run of this review

Committed in 321219070, before the first build. The five lines are unchanged.

1. **Off is today.** Six renders with the switch unset give the six known masters, bit for bit. One
   other hash fails it.
2. **The device computes what the CPU computes.** Every made stack of `relative-evidence-fuzz.rs` is
   equal bit for bit, and every broken version that changes the arithmetic is caught by that test or by
   the lane's.
3. **The gain is real.** Over the whole picture, on the masters after the restoration, against the
   captured sharp planes: E on the blocks the default fails falls by half or more on the dragonfly and
   the green-gold scarab; AND the blocks the rule fails are fewer than half of those the default fails.
   The second line is there because blocks chosen by one arm's failure favour the other arm. On the
   green scarab the lane claims little, so the line there is "no worse".
4. **The ground.** No new shape on black that stands over 12 px away from lit parts and is brighter than
   0.02 nits. The owner wants a pure black ground, so each one is a harm, also where only a raised crop
   shows it.
5. A measure counts only if its made faults move it.

| Line | Result |
| --- | --- |
| 1 | **Pass.** Six of six |
| 2 | **Pass.** 24 made stacks equal; 14 of 14 broken versions caught, two of them by the reviewer's test only |
| 3 | **As written, fail** on the dragonfly and the green-gold scarab. On blocks where the reference is firm, pass on both; that split was made after the first figures were seen (section 2) |
| 4 | **As written, fail.** Most new shapes are real hairs, spines and veins by the captured planes; the false ones are in section 3 |
| 5 | Held for error, light and ground. The reviewer's count of the dark line failed its made fault and is not used |

## 1. The code, with the switch off

**Bytes.** `lane.py` with the batch of `tables/renders.txt`: GPU fold, a fresh cache each. Reviewer's
program: release build of 6b3e00869, sha256 `e48d65304d41f058`.

| Stack | Switch unset | With the rule | Against the lane's master with the rule |
| --- | --- | --- | --- |
| Close-up of night 11 | `cc01f466981193a7`, both programs | not run | |
| Jewel beetle, pass 1 | `d8cc0d6c4dcadf16` | `63b6f844a6dc0083` | equal |
| Jewel beetle, pass 2 | `66d7ee0917e0b69e` | not run | |
| Green-gold scarab of 15 Nov | `704a43aa6ca53337` | `f701f9b6987ff075` | equal |
| Dragonfly | `754588422a1482eb` | `7604644d4cfde9a6` | equal |
| Green scarab | `af2f8af5f5405132` | `a56a529ffdb90b84` | equal |

The unset masters are the known ones. Three of the lane's masters with the rule came from a build that
also writes the finishes to disk; they are what the committed source gives.

**The device's finish on a real stack.** Beetle pass 1 with the rule and `STREHL_FINISH_CHECK=1` reads
both halves' sums and slots back, finishes on the CPU and compares: bit-identical, at least 27.7 GB of
memory available. It checks the finish, not the folding of the slots.

**Misspelt values.** `relativ`, `Relative` and an empty value stop the program with exit code 1 and name
the value. `relative` with a space after it is taken as `relative`.

**Made stacks.** `crates/strehl-gpu/tests/relative-evidence-fuzz.rs`, written without the lane's test as
a model: 24 stacks, 70 to 400 px, 4 or 12 planes, 3 to 14 frames, 12 with halves of unequal length,
empty frames, lights far over the rest. Planes, half finishes and slots are compared as bits. All equal.
110762 places were under the rule, only 8 of them without any weight, so that case is thinly covered.

**Broken versions of the device path**, the reviewer's own
([tables/mutants.txt](qf-hazerule/tables/mutants.txt)):

| Broken version | The lane's test | The reviewer's |
| --- | --- | --- |
| Scale leaves the tail out | caught | caught |
| **Blend map ignored under the rule** | **missed** | caught |
| Evidence of the other chain buffer | caught | caught |
| Each half shares with itself | caught | caught |
| Only the first half shares | caught | caught |
| Raised without moving the nodes | caught | caught |
| Join keeps its own greatest | caught | caught |
| A plane reads its neighbour's sums | caught | caught |
| The base takes the band's weight | caught | caught |
| The floor is 1 and not the gate | caught | caught |
| **Least evidence not applied to a plane** | **missed** | caught |
| Estimate forgets the slots | caught | caught |
| The join skips the last level | caught | caught |
| Read back replaces instead of joining | caught | missed: it never reads back into a merge that holds sums |

**Kept results (rule 52).** VERIFIED by reading: none found that depends on the rule without its key
naming the switch. The lateral-colour refinement and the highlight plan key on the `STREHL_*` variables;
the two cutoff files are guarded by `trial_setting`; the member plan and the journals do not depend on
merged sums. A render with the rule may read a cutoff that a default render kept.

**Refused modes.** VERIFIED by reading. Loud: region repair, session fusion, depth-guided and calibrated
fusion, the hull per level, averaged coarse bands, other backends. The lateral-colour preview folds
without the rule and logs it. Silent, none reachable from the desktop: a repair with the switch unset on
a master made with the rule; the live view of the accumulator, which shows today's sums;
`strehl-common-input`, which ignores the switch.

**To take out before a merge.** The sweep variable `STREHL_PYRAMID_COARSE_EVIDENCE_SWEEP`, with its
parser, tests and rows in `check-defaults.py` and `byte-freeze.rs`. `RelativeEvidence::coarsest` then
serves tests only.

**Not quite free when off.** The shader's text changes, so each PC compiles its pipelines and runs the
self-test once more after an install.

### Joining with main at f68c23d17

By reading and `git merge-tree`; this join was not compiled. Two code files conflict:
`optical-restore.rs` (two places) and `pixel-shift-report.rs` (one). **The trap:** candidate 24 and this
branch both add a `trial_setting()` guard at the same two lines. Keeping one side drops the other's
guard, and a trial's cutoff is then kept for other renders, which is the defect of rule 52. The joined
guard must name `STREHL_SITE_HITS`, `STREHL_HOT_SITES` and `STREHL_PYRAMID_COARSE_EVIDENCE`, with a test
for each. The report must keep both `name_repairs` and `name_in_record`.

## 2. The gain, measured again

`scripts/whole.py`: whole pictures, the lane's masters after the restoration. The reference is made by
`refscan.py`: per point the captured plane with the most fine contrast, read from the RAW files. E is
the rms error of fine detail (about 1 to 8 picture px) over that detail's own rms, in blocks of 32
picture px. The camera's green is fitted on the default master, so a fault of the rule cannot enter it.
On the beetle only half of the planes have a short exposure, so its bright places are cut off in the
reference (`scripts/scan-jav.py`).

All textured blocks, chosen by neither arm:

| Subject | Blocks | E, median | E better / worse by over 0.1 | Light better / worse by over 5 % |
| --- | --- | --- | --- | --- |
| Dragonfly | 28164 | 0.198 to 0.190 | 2077 / 80 | 3631 / 217 |
| Green-gold scarab | 13358 | 0.207 to 0.202 | 626 / 9 | 1293 / 25 |
| Green scarab | 16937 | 0.175 to 0.165 | 1146 / 219 | 2091 / 537 |
| Jewel beetle | 39584 | 0.251 to 0.249 | 222 / 3 | 1144 / 62 |

Blocks that fail (E over 0.5), chosen by each arm in turn. "Firm": the reference pooled over a small and
over a large window agrees with itself (E under 0.15 between the two). The split was added after the
first figures, because 1537 of the dragonfly's blocks failed with the rule and it was not clear whether
the rule or the reference was at fault (`scripts/why.py`).

| Subject | Default fails: blocks, E | Rule fails | Firm, default fails: blocks, E, light off | Firm, rule fails |
| --- | --- | --- | --- | --- |
| Dragonfly | 2632, 0.720 to 0.539 | 1537 | 871, **0.690 to 0.225**, 22.6 to 6.2 % | 117 |
| Green-gold scarab | 766, 0.696 to 0.553 | 473 | 236, **0.631 to 0.267**, 15.1 to 2.5 % | 23 |
| Green scarab | 1800, 0.687 to 0.614 | 1404 | 892, 0.638 to 0.534, 23.1 to 10.7 % | 604 |
| Jewel beetle | 2843, 0.813 to 0.807 | 2712 | 161, 0.542 to 0.513, 3.3 to 1.7 % | 106 |

- **The gain does not come from the choice of blocks** on the dragonfly and the green-gold scarab: the
  rule fails 117 firm blocks where the default fails 871, and 23 against 236.
- **It is smaller than the lane's table reads**: 0.69 to 0.23 and 0.63 to 0.27 here, 0.516 to 0.123 and
  0.545 to 0.087 there. The lane's blocks have no bright px and were judged before the restoration.
- **On the beetle it is local**: beside the flakes and the rim, not over the whole skin.
- **On the green scarab it is small.** Of the 604 firm blocks that fail with the rule, 84 got worse by
  it. The windows with the most loss are in the yellow scales round 4224,2976 and 4960,3200, where no
  difference is visible at native scale.
- Where the reference is not firm, little can be said: on the dragonfly 536 blocks better, 49 worse.
- Against every captured plane at five places of the dragonfly: with the default the failing blocks look
  most like a plane 3 to 20 planes from the sharp one; with the rule like the sharp plane or its
  neighbour, except in a few.

**What makes the measure fail**, on the dragonfly's default master: as it is, E 0.198; shifted by one
half-size px 0.653; blurred by 1.5 px 0.485; the least light of all planes 0.954; light times 1.1, light
off 10.5 %. The other subjects behave alike. E alone can be fooled by a change of light (times 0.8 gives
0.180), so light is always read beside it.

## 3. The harms

`crops/`: four panels each, from the left default, rule, captured sharp plane, and the number of the
plane it came from. Native 400 x 400 px; the first two share one display transform.

**The two things the root asked about are real.**

- *The dragonfly's tail* (`dfly-tail`, `dfly-tail-planes`): the thin veins and both pale blobs stand in
  the single planes. They are sharpest over 6 to 11 of 76 planes, and their fine detail agrees with the
  planes beside the sharpest at 0.94 to 0.99. The default loses them.
- *The green scarab's streaks* (`gs-glint`): hairs. The captured plane shows the same ones, each from
  one steady plane.

**False light that the rule adds.** `scripts/spots.py`, green in DN at half size, mean of a window of 80
px (60 px for the third):

| Place | Default, rule, captured plane | Seen in the export |
| --- | --- | --- |
| Dragonfly, disc 6772,1247 | 638, **1011**, 736 | yes: a larger pale green disc |
| Dragonfly, disc 7819,1412 | 1154, **1986**, 1448 | yes: a full blue disc |
| Dragonfly, 2451,2035, not in the lane's list | 120, **202**, 148 | yes, faint: a dim green disc on the wing |
| Beetle, yellow patch 2134,1046 | 46, 77, 81; no use here, small lights lead the mean | seen at six times the light; the captured plane has plain grain there |
| Green scarab's ground, 3620,5340 | 11, 15, 33 | only at 400 times the light |

The discs are light from planes far out of focus. The default is 13 and 20 % too dark there, the rule 37
% too bright in both.

**The ground.** `scripts/ground.py` uses no border, disc or blur to say what ground is: any px exactly
black in the default's export and lit in the rule's counts. It found three made faults in every picture
(12 px at 0.02 and at 0.005 nits, and one that touches the subject). `scripts/groundreal.py` holds each
shape against the captured planes.

| Subject | New shapes, over 12 px away and over 0.02 nits | By the figures: detail / smooth light / false | Exactly black, default to rule |
| --- | --- | --- | --- |
| Dragonfly | 348 | 341 / 3 / 4 | 72.15 to 73.40 % |
| Green-gold scarab | 7 | 4 / 1 / 2 | 73.84 to 73.82 % |
| Green scarab | 6 | 0 / 4 / 2 | 68.31 to 68.30 % |
| Jewel beetle | 5 | 0 / 3 / 2 | 22.36 to 22.35 % |

- The sorting by figures is weak on thin dim spines, so crops of the largest shapes on each subject were
  looked at. On the scarabs they are spines and a claw, whole now, and one false shape, the lane's own
  at 3620,5340 (`gs-ground-blob`). On the beetle the ones seen lie on dark skin inside the animal. The
  smallest shapes were not looked at.
- **The brightest new shape on the green scarab is a gain**: at 813,3009 the end of a claw comes back
  whole, where the default shows loose dots (`gs-ground-new`). Spines of the green-gold scarab get their
  tips back (`ggs-ground-2`).
- How one could still be missed: light under the export's first code is not in the file; and a patch
  where the default is dim but not black is not new light on black. The second kind has its own list in
  `tables/ground-*.txt` (223 places on the dragonfly, 11, 11 and 19 on the others); only its largest
  places were seen in crops.

**Px at or under 0** rise by 7 % on the dragonfly and 4 % on the green-gold scarab. They do not show
(`scripts/zeros.py`): 90 % of the green-gold scarab's new ones lie on exact black. Dark dots on lit
places, which would show, fall on all four: dragonfly 2776 to 1749, green-gold 1166 to 1060, green 14778
to 13168, beetle 25780 to 25146.

**The dark line** is gone at the beetle's two flakes. It is not gone from bright things in general. The
lane's own count over all of them: beetle 33.1 to 30.9 %, dragonfly 27.3 to 28.3 %, green scarab 41.4 to
41.5 %, green-gold scarab 35.1 to 36.5 %. The reviewer's count against the captured planes
(`scripts/rimline.py`) did not react to its made fault and decides nothing. By eye, in six crops of
places the lane lists as worst or longest, no new line was seen, and dark outlines inside the
dragonfly's bright plates go.

**Weak texture without haze.** The lane's worst place on the dragonfly (crop 8600,1800) shows no loss by
eye; at ten times the light a few faint flat patches are new there.

## 4. The rule with the glint fix

The scratch branch `impl/qf-review-hazejoin` (not for merging) joins 424552f9e: four places in three
code files, about 30 lines, all field lists. With the rule alone it gives the rule's dragonfly master
exactly. Then `STREHL_HIGHLIGHT_VARIANCE=rank` was added. `scripts/bright.py`, light over the captured
plane, medians:

| Dragonfly, raws in parts of the pin | Default | Rule | Rule and `rank` | `rank` alone |
| --- | --- | --- | --- | --- |
| 0.5 to 1 | 0.828 | 0.938 | 0.967 | 0.910 |
| 1 to 2 | 0.944 | 1.009 | 0.918 | 0.836 |
| 2 to 5 | 1.031 | 1.057 | 0.957 | 0.885 |
| 5 to 10 | 1.056 | 1.073 | 0.998 | 0.958 |
| 10 to 20 | 1.055 | 1.067 | 1.031 | 1.007 |
| Tail plate, 9304,1872 | 0.885 | 1.014 | 0.894 | 0.619 |
| Glints at 2678,2856 | 0.488 | 0.647 | **1.090** | 1.010 |

Whole pictures by `scripts/whole.py` and `why.py`, the rule alone against the rule with `rank`:

| Subject | All textured blocks: E better / worse | Firm blocks that fail with the rule: E there | Firm blocks that fail with both |
| --- | --- | --- | --- |
| Green scarab | 1570 / 20 | 599, **0.625 to 0.173** | **14** |
| Dragonfly | 221 / 59 | 113, 0.624 to 0.303 | 44 |

- **On the green scarab `rank` adds what the rule cannot.** Nearly all the firm blocks that still fail
  with the rule are cured. It shows at native scale: black pits and notches in the yellow scales go
  (`rank-gs-scales`).
- **Small glints on the dragonfly gain too**: 2678,2856 goes from 0.65 to 1.09 of the captured light.
- **It still darkens the dragonfly's bright places**, by 3 to 10 % against the rule alone in the classes
  from 1 to 20 times the pin and by 12 % on the tail plate. `rank` without the rule loses far more there
  (tail plate 0.62).
- **It makes the glint discs worse**: 6772,1247 goes from 1011 to 1247 DN (captured 736) and grows a new
  bridge to the glint above it (`rank-dfly-disc-1`); 7819,1412 goes from 1986 to 2202 (captured 1448).
- The place 4590,3750 on the green scarab is at 1.03 of the captured light with the rule alone, summed
  over a window of 192 px, and stays there. The lane's 0.69 is for its middle 32 px.
- So `rank` is worth another look on top of the rule, together with a cure for the discs. It is not
  ready with it. The ground, the other two subjects and the CPU fold were not tried with it.

## 5. Timings owed under rule 51: a plan only

Arms: main without this branch, the joined build with the switch off, the joined build with the rule.
Three runs a cell, arms alternating, `STREHL_FOLD_TRACE=1`, host load and peak memory (process and
device) recorded, a stopped run marked incomplete.

| Stack | Fold | Render | Why |
| --- | --- | --- | --- |
| Close-up of night 11 | device | first (fresh cache), later (kept cache) | the typical wait |
| Dragonfly | device | first, later | the rule acts over most of the wing |
| Jewel beetle, pass 1 | device | later | a long stack of dark skin |
| Close-up of night 11 | CPU (`STREHL_GPU_FOLD=off`) | first, later | a PC without a usable device |
| Dragonfly | CPU | later | the same, where the rule acts most |
| Close-up of night 11, device memory between the two needs | device | later | it must fall back or refuse in a stated way |

- **A whole CPU-fold render does fit this PC.** The brief says that it does not. Candidate 23's ledger
  has six stacks with the right hashes, 8 to 21 minutes each, with 11.5 to 21.8 GB available at the
  lowest. The rule adds about 0.46 GB a half (DERIVED by the lane). Two such runs were stopped at 10 GB,
  so they need a quiet PC.
- One such render with the rule, equal to the device's master, is the only proof of the slots' folding
  on a real stack.

## 6. What is owed

Before a merge with the switch off:

1. Take the sweep variable out.
2. Join the two `trial_setting` guards into one that names all three switches, with a test for each.
3. Take the reviewer's device test in beside the lane's.

Before a candidate in which the owner can reach the rule: the timings of section 5, and the slots
counted in the CPU fold's memory plan.

Before a default:

1. The self-test must fold and finish with the rule. Today the log says "bit-identical to the CPU fold"
   for a rule it never tried.
2. One whole CPU-fold render with the rule, equal to the device's.
3. The glint discs: a cure, or the owner's word on the crops `dfly-disc-1` and `dfly-disc-2`.
4. A repair on a master made with the other setting must be refused.

## 7. Not done

- No CPU-fold render, no timings, no desktop run. The join with main was not compiled.
- Night 11 and the beetle's pass 2 were not rendered with the rule.
- The dark line is judged by eye and by the lane's own count only.

## 8. Addendum: candidate 25, the rule joined to main

**Verdict: FIT TO MERGE WITH THE SWITCH OFF as it stands.** Read: `impl/qf-c25` at fba84cc44 (code at
c6943fc54) against main 2115915b5 and against 6b3e00869. Reading only: nothing was built or run for this
section. Findings are VERIFIED by reading unless marked; figures from the lane's files are named as the
lane's.

**The join.** The lane's patch before and after the merge was compared line by line. In the code it
differs only at the places resolved by hand and in the tests that go with them. Main has only ledger
commits since, and `git merge-tree` joins the branch to main without a conflict.

- One `trial_setting()` guard names all three switches, and both the store and the pin ask it.
- Each name has its own test. Take a name out and the guard answers "none" for that render, the cutoff
  file is written, and the test stops at `not stored (skipped: `. So each would fail. The lane's
  `mutants-cpu.txt` shows that each did, and the test of all three with it.
- `name_repairs` and `name_in_record` are both called, and a test reads the file that a render writes.

**The three changes asked for.** The sweep variable is gone from code, tests and both registries. The
reviewer's device test is there; only rustfmt's line breaks differ. Nothing was lost in the
bringing-over.

**The four extras.**

| Extra | Right | With the rule off |
| --- | --- | --- |
| Self-test tries the rule | yes: both halves and the two joined, with a verdict file of its own | not called; the old verdict's name is kept |
| Room check and memory plan count the slots | yes: the estimate equals what the fold holds, by a test | one accumulator and 0 bytes, as on main |
| A repair across the setting is refused | yes. It reads the file that the render writes: two functions name that path, and they agree | acts on repairs only: it reads the original's record and log, and stops only if one names the rule |
| Kept keys name the switch | yes; the filter was moved into a function, not changed | the same key text |

No test covers the step from `--reuse-ca-from` to the log that the repair reads; by reading it is right.

**The mend, c6943fc54, is sound.**

- In the fold the feature acts only through one argument, the temporal guide. The plain fold and the
  observed fold always pass `None`. Only `add_frame_with_temporal_guide` passes one, only
  `temporal_cpu::fold` calls it, and only when `STREHL_TEMPORAL_ENERGY` is `on` or `shift`. With `None`
  every changed line falls back to the plain one. The device fold has no code for the feature.
- So a build with the feature and without the request gives the same pixels as a build without it
  (ARGUED from the code). It is also MEASURED: the masters of section 1, six without the rule and four
  with it, came from this review's build, which lacks the feature (it would have refused the rule). The
  lane's packaged program, which has it, gives the same ten.
- `on` and `shift` are refused before any frame is read, and the new assertion stops any other way in. A
  misspelt value is stopped earlier, by main's own check.
- The desktop can ask for temporal smoothing but not for the rule: it clears every `STREHL_*` setting
  first.

**Other refusals that test a compiled feature.** None names `gpu` or `temporal-energy`, so none acts in
a package today. If a later package compiled one of the others in, the rule would stop loudly, but the
device's fold or gather would move to the CPU with only a line in the log. The new test in `strehl-ui`
also guards the device's fold. It does not guard the gather or the frames prepared ahead.

**The self-test's gap.** The ruling is right: owed before any default, no reason to hold this merge. The
new self-test runs only for a render with the rule, so its gap cannot touch a render without it. On this
PC the fuzz test catches both faults, and one whole CPU fold with the rule equals the device's (the
lane's figure). Another PC would have only the self-test, which is why it must be closed before a
default.

**Nothing else holds the merge.** Two things to know:

- Taking this review's branch in after candidate 25 gives one conflict, in `relative-evidence-fuzz.rs`:
  line breaks only. Keep candidate 25's.
- With the switch off the room check still asks for one half-stack where two are held. Main has the same
  shortfall.

Of section 6, the three points before a merge are done. Of the points before a default, the CPU fold and
the refused repair are done; the discs and the self-test's two faults are open. The timings are owed
before an install.

## 9. The timings of candidate 25

**Verdict: FIT TO INSTALL AFTER the four renders of `timing-6.txt`.** Read: `impl/qf-c25` at d24bbb3db,
sections 9 to 9.3, the files beside them and the lane's raw rows. No render was made for this. No code
changed since the reading of section 8 (VERIFIED). Figures are this review's own sums of the lane's rows
(DERIVED) unless marked.

**Is it "not our code" on the device? Yes, for the processor's work.**

- The same program file lost the cost without a change. Dragonfly, later, processor seconds in user
  code: this package 248 to 252 before the driver settled and 234 to 242 after; candidate 24's 233 to
  242 and 237 to 240.
- The samples agree: Strehl's own code takes 668 and 676 thousand million cycles against 669 and 681.
  The driver's compiler takes 51 and 47 against 2, and later 1.3 and 1.2.
- "Not our code" is not "not our change". The candidate's new shader sets the driver off, so an install
  brings it.
- **Settled here may not mean settled after an install.** The runs that settled the driver used the
  package's command line, not the installed programs. Whether the driver keeps its result for each
  program apart was not looked at (UNVERIFIED). The cost would be at most about 1 s a render for some
  renders.

**Are three runs an arm enough for "off costs nothing"?** On the device yes, if it is said as a bound:

| Later render, off less candidate 24 | Mean | Standard error |
| --- | --- | --- |
| Close-up | -1.1 % | 1.4 % |
| Dragonfly | +1.0 % | 0.6 % |
| Jewel beetle, without the one run of 27.3 s | -0.4 % | 0.4 % |
| Mean of the three | **-0.2 %** | **0.5 %** |

So a cost over about 1 % on average is ruled out, but on one stack only one over 2 to 4 %. The record's
"under about 1 % could not be seen" is too hopeful for a single stack. First renders and the rule at
"on" were not timed again after the driver settled. Both arms of "on against off" have the same shader,
so that comparison stands.

**The CPU fold is not shown either way.** One run a cell, in the order off, on, candidate 24.

- For a slow PC: steps with unchanged source were slower as well in both runs of this package, by 3 to 5
  % (reading the companion files, judging them, adding the glint layer), and the close-up shows nothing.
- For the code: the two runs agree within 0.1 %, and the processor seconds rose too (2,431 and 2,428
  against 2,375). A lower clock would do the same, and the clock was not recorded.
- The reading of the change in section 9.2 is right: no new work for each pixel while frames are folded.

**The ledger's rules.**

| Rule | Met |
| --- | --- |
| 51 | device: yes. CPU fold: one run a cell, no first render of the dragonfly, the jewel beetle not at all. Not met for "off costs nothing" |
| 53, peak memory | yes: working set and private bytes, both folds, candidate 24 beside them |
| 54, incomplete cells | yes: all 57 runs ended, none disturbed, nothing pooled between sessions |
| 55 and 58, captures and renders | the three captures are there. The renders were deleted; their hashes and commands are kept, but the record does not say that they were deleted |

The rows of `timing-5.txt` are in the lane's scratch only. The processor seconds that the record quotes
from them cannot be checked from the repository. Commit them.

**Is the open cell a blocker?** It is not a danger. The desktop asks for the device's fold; the CPU fold
runs after a device failure, by the owner's own choice, or on a PC without a usable device. The pixels
are the same, and the most at stake is about half a minute in sixteen. Two things still speak for
waiting: rule 51 names both folds, and with its switches off this candidate shows the owner nothing new,
so an hour's wait costs nothing. If an install is needed sooner for another reason, the root can take it
with this cell written down as open.

**How to read the four renders, fixed before they run.** Run them with `time25b.py`, which records the
clock and the processor seconds. Compare the mean of the two runs of each program:

- within 1 %: closed;
- off slower by more than 1 % in both halves of the order: a real cost; sample one render of each
  program before an install;
- anything else: the PC's drift is larger than the effect; two more pairs.

After the install, sample one later render of the installed command line to see whether the driver
compiles again.
