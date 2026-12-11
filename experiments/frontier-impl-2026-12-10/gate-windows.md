# Lane gate-windows: should the default four-shot gate read its offsets from the windows estimator? (record)

Brief: [briefs/gate-windows.md](briefs/gate-windows.md). Worktree `C:\strehl-scratch\impl\wt\gate-windows`, branch
`impl/gate-windows` from e74f4a401. No default changed. Scripts and results in [gate-windows/](gate-windows/):
`scripts/`, `results/`, the owner's pictures in `crops-iso/` (and the as-shipped set in `crops/`).

## The answer

**Round 2 (at the end) fixed both downstream effects behind the arm.** With them, on 1 s stacks windows-first halves
the noise power end to end, with detail over noise doubled. The refinement's fit is better than today's on every stack.
B5 is restored again under lane restore-bright's replan rule. The looser planted case changes the picture by under a
third of a sample's noise. What is left before a default is the rule 51 timing and review. Round 1's answer, as it
stood:

**Not default yet. Make it default together with two fixes downstream of the gate, then the owed rule 51 timing.**

The gate change itself is right and it pays where groups fail today:
- Counts: on six stacks (353 groups) assembled groups rise from 238 to 288 and one-shot planes fall from 23 to 1.
  On the rig's case g, today's 0 assembled / 9 rebuilt / 11 one shot becomes 20 assembled. On B5 (1 s),
  4 / 18 / 10 becomes 25 / 7 / 0.
- Each group that changes fate leaves the same residual after assembly as the groups both gates accept: median
  0.010, worst 0.031 photosite (51 groups), against both-accepted maxima of 0.015 to 0.063.
- Planted control: today's verdict on 20 of 24 groups. One looser case: a low-detail ninth of the frame moved by a
  whole photosite.
- Picture, on two captures of one plan (B5 and B6, restoration and lateral-colour refinement off, lane pair's
  noise-free cross measure): noise power x0.48 to 0.54 on textured tiles, and detail amplitude x1.02, 1.04, 1.09 and
  1.14 from coarse to fine rings (95 % bounds all above 1). On the 2 s and 3.2 s stacks the gain is small (noise
  power x0.95 to 0.985). On the butterfly and the ladder it is nil.

As shipped it also changes two things after the gate, which this lane did not fix and which must not ship unexamined:
1. **The lateral-colour refinement's preview fit** degrades when its planes become assembled four-shot planes. On B5
   it falls from 623 of 655 tiles (rms 0.339 px) to 119 of 119 (rms 1.779 px). On case g it falls from 655 of 672
   (rms 0.310) to 114 (rms 1.388), and red moves 0.48 px. Between the two shipped masters red moves against green by
   0.90 px rms on B5 and 0.57 on g. Which red is right is not measured here.
2. **The optical restoration's tile minimum.** On B5 the windows arm finds 7 usable in-focus tiles and needs 8, so the
   whole master goes unrestored. The phone pictures of the shipped arms then show the restoration, not the gate.

What would make it default: the refinement measured robustly on four-shot previews (or from member 1), and the
restoration's tile rule checked on B5. Then the rule 51 timing: the windows cost about 2.2 s of decoder-thread CPU per
group.

What would change the recommendation:
- A reviewer may judge the planted low-detail move worth catching. It is the one case where today's gate is stricter.
  Then add a check of the windows against the whole-frame fit's residuals: the witness reads that move through the
  fit, not through its pair shift.
- A replicate on another stack might show a detail loss. This lane has a two-capture measure on B5/B6 only.

## What was built (off; `STREHL_PIXEL_SHIFT_OFFSETS=windows-first`)

Today `windows` re-measures only groups the witness failed to place. The question needs the gate to read the windows
for every group, so the lane added an arm (commit 69d188dfc):

- `OffsetsMode::WindowsFirst` (`pixel-shift-offsets.rs`): every group is measured from its own windows
  (`OffsetsMode::remeasures`). With every member placed (the plan's acceptance: five windows or more, spread under
  0.05, sigma under 0.008), the group's measurement becomes the windows' (integer offsets the rounded positions,
  residuals the remainders, gains the windows' flux ratios), as `windows` already did for failures.
- Its pair test reads the windows: `pairs_from_windows` sets each witness pair shift to the windows' residual
  difference, so what compensation leaves of a pair is the windows' own error (sigma 0.001 to 0.007 here). Applied
  when the measurement is read (`StackGroups::as_judged`), so the process's window cache keeps one replacement.
- Everything else stands: the witness's local-tile test (run again at the windows' offsets), parities, margins,
  levels. A group the windows cannot place keeps the witness's measurement.
- The record gains `windows.witness_pair_shift_at_windows_offsets` (the raw witness the arm sets aside), which item 2
  reads.
- Not changed: the exact assembly, N11, the journal (windows are never journaled), the default.

## Inputs, build and renders

Build: `cargo build --locked --release -p strehl-cli --bin strehl` (`CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, NASM
on `PATH`), exit 0, "Compiling strehl-cli" seen; `strehl 0.1.0-alpha.6 (e74f4a401665-dirty)` = the non-test code of
69d188dfc; `strehl.exe` SHA-256 `f4ca71e6b13afe48...`. Renders: `gate-windows/scripts/render.py` (lane pair's script:
the desktop's environment for a four-shot capture at its defaults, a fresh private cache per render, deleted after),
one at a time through the GPU queue (tickets `...-gw.txt`), exit 0 every one, no retry needed. Arms: `wit` = default
(witness); `win` = `STREHL_PIXEL_SHIFT_OFFSETS=windows-first`; `-gpu` as shipped; `-cpu` the same with
`STREHL_GPU_FOLD=off`; `-iso` as shipped but `STREHL_OPTICAL_RESTORE=off STREHL_REFINE_CA=off` (see item 3 for why).

| Stack | Capture (read only; under `C:\strehl-scratch\` unless on D:) | Groups | Witness master SHA-256 | windows-first |
| --- | --- | --- | --- | --- |
| Product 2 s | `frontier\caps\stack-1796903300319-8919` | 52 | `8a3fde3a14b047e7...` = CPU; isolated `3336a582294cb7fd...` | `31efec6170562ffc...` = CPU; isolated `e26e8958db114143...` |
| B5 (pair, 1 s) | `impl\rig\caps\stack-1796952361956-8919` | 32 | `5b975253aa482167...` = CPU; isolated `b4e169ba8f93f248...` | `bb72763cefaa3c84...` = CPU; isolated `85f4199c1661f91c...` |
| B6 (pair, 1 s, isolated only) | `impl\rig\caps\stack-1796952647213-8919` | 32 | isolated `c90b8a933e9f0c44...` | isolated `cbdf515d08ba7148...` |
| B7 (pair, 3.2 s) | `impl\rig\caps\stack-1796952883206-8919` | 15 | `03505c09ab5710b7...` = CPU; isolated `d3bb536c291076dd...` | `5961bb62e629da41...` = CPU; isolated `ab09d935ee7f1412...` |
| Butterfly | `D:\StrehlCaptures\stack-1796648455445-2293` | 99 | `3b5c42fe67c6f4eb...` = CPU; isolated `83845fad5f7cceaa...` | `2ee241e41adff4c2...` = CPU; isolated `1a7591542d7ed9d8...` |
| Ladder scarab | `D:\StrehlCaptures\stack-1796555766941-2293` | 135 | `cb15f642fd2a9a1b...` = CPU; isolated `809322a08d60a3d4...` | `7c8e3d8c51e59a0c...` = CPU; isolated `3f2b5a8c4b9344ce...` |
| Rig case g (2026-12-11) | `impl\rig\caps\day2\stack-1797014497191-1156` | 20 | `327e359df2cf4df1...` = CPU; isolated `b56a0559298c468a...` | `f7daed8783bed93a...` = CPU; isolated `07153f24c42f8c9b...` |

Also rendered (isolated): B5 and the product stack with every group rebuilt from measured positions
(`STREHL_PIXEL_SHIFT_ASSEMBLY=measured`, item 3), and the product stack twice with `STREHL_FOLD_TRACE=1` (item 6).
Every master's SHA-256 and exit code: `gate-windows/results/masters-sha256.txt` (44 renders, every exit 0).

Every CPU-fold master is byte-identical to its GPU-fold master (VERIFIED). The witness arm on the product stack is
`8a3fde3a...`, the shipped master: the arm switched off changes nothing. B5's witness master is the pair lane's
`5b975253...`.

## 1. Counts (MEASURED, `scripts/counts.py` on the renders' per-group records)

| Stack | Witness: assembled / rebuilt / one shot | windows-first | Groups that change fate | Windows placed |
| --- | --- | --- | --- | --- |
| Product (2 s) | 30 / 22 / 0 | 36 / 16 / 0 | 6: rebuilt -> assembled | 52 of 52 |
| B5 (pair, 1 s) | 4 / 18 / 10 | 25 / 7 / 0 | 22: 12 rebuilt -> assembled, 9 one shot -> assembled, 1 one shot -> rebuilt | 31 of 32 |
| B7 (pair, 3.2 s) | 10 / 5 / 0 | 12 / 3 / 0 | 2: rebuilt -> assembled | 15 of 15 |
| Butterfly | 64 / 35 / 0 | 63 / 36 / 0 | 1: assembled -> rebuilt (local test 0.517 against 0.51) | 75 of 99 |
| Ladder scarab | 130 / 3 / 2 | 132 / 2 / 1 | 2: rebuilt -> assembled, one shot -> assembled | 124 of 135 |
| Rig case g (today) | 0 / 9 / 11 | 20 / 0 / 0 | 20: 9 rebuilt -> assembled, 11 one shot -> assembled | 20 of 20 |
| All 353 groups | 238 / 92 / 23 | 288 / 64 / 1 | 53 | |

Why the witness refused the groups that change (`results/counts-*.json` lists each):
- "offsets unmeasurable": 16 on B5, 19 on g, 1 on the product stack, 1 on the ladder. The witness found too little
  structure; the windows place every one, sigma 0.002 to 0.007.
- "offsets ... do not cover the four CFA parities": 3 on the product stack, 4 on B5, 1 on B7, 1 on g. The
  whole-frame fit rounded a member near half a photosite onto its neighbour's site; the gate words most of these as a
  slip. The windows round it to its own site.
- "witness pairs misregistered": 2 on the product stack, 1 on B5, 1 on B7, 1 on the ladder (0.387). This is the
  witness's own scale.
- Local motion: 1 on B5 (one shot, then rebuilt: at the windows' positions a member lands on another's site, so N11
  rebuilds it).
- The butterfly's one change goes the other way: a group the witness assembled is refused by the local-tile test run
  at the windows' offsets, 0.517 against a limit of 0.51.

Under windows-first the gate still refuses, per stack (product, B5, B7, butterfly, ladder, g), groups with a member on
another member's site (13, 5, 3, 3, 1, 0) and local motion (3, 2, 0, 33, 2, 0; the witness: 2, 1, 0, 31, 2, 0).

The witness's scale on real groups (`k`, its pair shift over the windows' difference on groups both assemble):
1.351 ± 0.005 (product), 1.370 ± 0.017 (B5), 1.342 ± 0.010 (B7), 1.058 ± 0.009 (butterfly), 1.042 ± 0.008 (ladder).
Content-dependent, as lane p4a found on planted groups (1.04 to 1.43).

## 2. Is the new verdict right?

### The planted control first (MEASURED)

`gate_windows_planted_controls` (`pixel-shift-offsets.rs`, review2 module, ignored; `GW_FRAMES=<product frame 105>;
<B5 frame 61> cargo test --locked --release -p strehl-cli --lib -- gate_windows_planted_controls --include-ignored
--nocapture`, exit 0, `results/plant.txt`). Groups made from a real RAW at real members' places, member 3 then
displaced by d across: the whole member; the middle ninth of the frame (as a subject that moved while its ground did
not); a ninth centred on the windows' best window; that window alone (2.7 % of the area). Both frames, both verdicts:

| Member 3 moved | d = 0.3 | d = 0.5 | d = 1.0 |
| --- | --- | --- | --- |
| Whole member | both pass, compensated (windows read 1.339 for 1.340) | witness passes (residual 0.52, compensated); windows refuse: a member on another's site, N11 rebuilds | both refuse (a member on another's site) |
| Middle ninth | both pass | both pass | **witness refuses** (pairs misregistered 0.207, 0.232); **windows-first passes** |
| Subject ninth (on the best window) | windows do not place it (spread 0.20 to 0.71), so the witness's verdict stands: identical | identical (product frame refused 0.284, B5 frame passes) | identical (refused) |
| Best window alone (2.7 %) | both pass | both refuse (local 0.54) | both refuse (local 1.06, 1.08) |

So windows-first reaches today's verdict on 20 of 24 planted groups (12 per frame), and the disagreements are the
same on both frames. It is stricter on the whole member at half a photosite: N11 rebuilds it instead of assembling
it with a 0.52 residual. It is looser on a low-detail ninth of the frame moved by a whole photosite.
Neither gate's local-tile test sees that move (local 0.176 to 0.187 at every d, the same as unmoved): the ninth has
no structure the witness tiles can read. The witness refuses
it only because its whole-frame fit, which supplies the residuals, is pulled 0.20 photosite by the moved area while
its pair shift is not. The windows take the median over ten detailed windows, none of them in the ninth, and the arm
no longer compares against the whole-frame fit. The witness's pair shift at the windows' offsets, divided by 1.35,
differs from the windows' residual difference by 0.016 to 0.017 there, the same as on the unmoved group. A backstop
on that difference would not catch it either (a test-only reading, `backstop`, in `results/plant.txt`). At d = 0.5
both gates pass that group.

## 3. What the picture gains

Two instruments. The first was misleading on this question, and that is recorded here.

**Single capture, witness master (A) against windows-first master (B)** (`scripts/masters-gw.py`, the audit's units:
256 px tiles, rings 0.06-0.15, 0.15-0.30, 0.30-0.50 cycles/px, noise on flat tiles read first, "detail" = ring power
less a + b * level fitted on the flat tiles; tiles split by whether the depth map's in-focus group changed fate).
MEASURED, `results/masters-*-{gpu,iso}.txt`. Noise, B over A, flat tiles, the 0.15-0.30 ring, R / G / B:

| Stack | As shipped | Isolated (restoration and refinement off) |
| --- | --- | --- |
| Product | 0.964 / 0.971 / 0.962 | 0.971 / 0.967 / 0.966 |
| B5 | 0.478 / 0.525 / 0.487 | 0.596 / 0.492 / 0.518 |
| B7 | 0.981 / 0.983 / 0.972 | 0.985 / 0.978 / 0.977 |
| Butterfly | 1.000 | 1.000 |
| Ladder | 1.000 / 0.999 / 1.002 | 0.998 / 0.999 / 0.998 |
| Case g | 0.426 / 0.498 / 0.416 | 0.506 / 0.471 / 0.446 |

On the product stack, B7, the butterfly and the ladder, "detail" B over A is 0.96 to 1.04 everywhere (changed tiles:
15, 1, 1 and 0; too few to say more). On B5 and g it read **0.3 to 0.7**, both shipped and isolated. That is not a
loss of detail. The flat-tile noise fit holds the noise of out-of-focus tiles, where every plane is folded. An
in-focus tile carries the noise of the few planes sharp there, and in A those are one-shot and rebuilt planes, with
their demosaicing products. All of that is counted as "detail" in A. Two checks:
- B5 rendered with every group rebuilt from measured positions (`STREHL_PIXEL_SHIFT_ASSEMBLY=measured`) reads the
  same 0.31 to 0.66 between the estimators. The default assembly against the measured one, both under windows-first,
  reads 0.96 to 1.02, so the first-order residual compensation is not the cause.
- The replicate below.

**Two captures of one plan** (`scripts/replicate.py`, lane pair's instrument imported: B5 and B6, both 1 s at step 9,
each rendered under both estimators, isolated; per tile the cross power of the two captures, which holds what both
carry, and half the power of their difference, which holds noise). Controls first, both MEASURED: white noise added
to one capture raises N as predicted (smooth tiles 1.107 / 1.263 / 1.508 / 2.008 against 1.110 / 1.260 / 1.500 /
2.006) and leaves C (0.94 to 1.02); a [1 2 1] blur reads 0.862 / 0.469 / 0.183 / 0.033 against its squared transfer
0.783 / 0.424 / 0.135 / 0.013 (it reads a little high, as in lane pair). Then windows-first over witness, median
[95 %], rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50, `results/replicate-b5b6-iso.txt`:

| Tiles | Noise power | Detail amplitude sqrt(C_B / C_A) | Detail over noise |
| --- | --- | --- | --- |
| Lit texture (66) | 0.535, 0.523, 0.484, 0.535 | **1.019 [1.015, 1.026], 1.042 [1.034, 1.052], 1.085 [1.068, 1.110], 1.138 [1.103, 1.181]** | 1.98, 2.01, 2.33, 1.85 |
| Smooth (219) | 0.445, 0.457, 0.479, 0.679 | 1.006, 0.959, - , - (no shared detail there) | 2.32, 1.81, 1.18, 0.52 |
| All subject (656) | 0.452, 0.455, 0.482, 0.677 | 1.003, 0.990, 0.804, 0.585 | 2.20, 2.02, 1.50, 0.69 |

On textured tiles windows-first halves the noise power (x0.48 to 0.54) and adds 2 to 14 % of detail amplitude, more in
the finer rings (MEASURED). On all subject tiles the two finer rings hold almost no shared detail (C/N 0.005 to 0.03 in
A), so their amplitude ratios there are not read. How this can be fooled: C counts anything deterministic that both
captures share as detail, a fixed demosaic leak for one. With the sway between captures that is unlikely to raise B
rather than A, and A is the arm with the one-shot planes. N also holds anything that differs between the captures, such
as focus or drift, equally in both arms.

**Colour.** Single-capture chroma detail (0.15 to 0.50 cycles/px, red and blue less green): product 0.99 / 0.99, B7
0.99 / 0.99, butterfly and ladder 1.00; on B5 0.67 / 0.67 and on g 0.63 / 0.66 (isolated). Like the detail measure it
counts one-shot colour aliasing in A, so the drop on B5 and g is fringe and false colour removed or real colour lost,
and this measure cannot tell which. On the changed tiles of the isolated renders, red against green moves 0.03 px rms
between the masters on the product stack, 0.10 px on B5 and 0.20 px on g. The assembly itself does not displace red.
As shipped it moves 0.90 px (B5) and 0.57 px (g): that is the refinement (item 4).

## 4. What it risks

**The worst group the windows accept and the witness refuses** (by the residual it leaves after assembly, item 2):
B5 plane 24 (frame 23), rebuilt today ("offsets unmeasurable"), assembled under windows-first. Residual 0.031
photosite (the stack's both-accepted groups: 0.014 to 0.015; the butterfly's: up to 0.063), a pair difference of
0.56, sigma 0.007, spread 0.012, local 0.42 against 0.51. Its picture is place 4. The next are B5 plane 17 (0.030;
one shot today) and B5 planes 13 and 27 (0.024).

Each risk with its numbers, and the direction each measure can be fooled:
1. **The lateral-colour refinement** (as shipped). It is measured on a preview of every Nth plane, and when those planes
   become four-shot its fit degrades: B5 623 -> 119 tiles, rms 0.339 -> 1.779 px; g 655 -> 114, 0.310 -> 1.388 px. Red
   moves 0.20 to 0.48 px in the fit (product, B5, g) and 0.57 to 0.90 px rms between the masters. On stacks already
   mostly four-shot (product, B7) the fit is poor under both gates (157 to 232 tiles, rms 1.2 to 1.5 px). Lane p4a saw
   the same and did not run it down. A pre-existing weakness the gate exposes. ARGUED that it is a weakness: fewer tiles
   at four times the scatter; which red is right is not measured.
2. **The restoration's tile minimum** (as shipped). B5 goes unrestored under windows-first: 7 usable tiles against
   8 needed. B7 is unrestored under both, for clipping. A threshold effect, not a gate effect, but
   the owner would see it.
3. **A low-detail region that moved by a whole photosite** passes (planted, item 2). The witness catches it only at
   1 photosite, only through its whole-frame fit, and only when the moved area pulls that fit by 0.2. At 0.5 neither
   gate catches it.
4. **Local motion at the windows' offsets** reads a little differently: one butterfly group the witness assembled is
   refused at 0.517 against 0.51 (rebuilt by N11), and three groups change refusal reason to local motion. The
   local-tile test still reads the witness's scale. It errs toward refusing.
5. **Groups near half a photosite.** The windows and the whole-frame fit round them differently, so groups move both
   ways between "a member on another's site" (N11 rebuilds) and assembled with a residual up to 0.5. Under
   windows-first 19 product groups and 11 B5 groups are assembled with a residual of 0.3 photosite or more; today 13
   and 1. Measured on B5, the default assembly with first-order compensation against an N11 rebuild of every group
   (both windows-first) reads 0.96 to 1.02 in detail. On the product stack the same comparison reads 0.93 to 1.04
   in the 0.15 to 0.30 ring, red and blue lower and green higher (`results/masters-*-meas-iso-vs-*.json`). Small; not
   zero.

Measures and how they can be fooled: the counts depend on the per-group record (verdicts as the render took them).
The residual after assembly divides the witness by a stack-fitted k; a group unlike the stack's others reads off in
proportion to its pair difference, and case g, which has no group both assemble, borrowed B5's 1.37. Single-capture
detail counts one-shot noise and demosaic products as detail (shown above). Cross power counts shared deterministic
artefacts. Chroma detail cannot tell fringe from colour.

## 5. Pictures for the owner

Places fixed from the counts and the depth map before any pixel was looked at (`scripts/crops-gw.py places`,
`results/places.json`). A 400 px window scores the in-focus contrast of the groups that change fate, weighted twice
for one shot <-> assembled. The best three over all stacks: two on B5 (the stack the switch changes most) and one on
the butterfly (its one change, a group the windows-first gate refuses). Place 4 is the risk group's own best window.
Each PNG is A (witness, today) left and B (windows-first) right, native 400 px crops of the linear masters, one
display transform for both (the stack's A green 99.5th percentile to white, sRGB curve), letters in the corners, no
other text.

**The owner's set is the isolated renders** (restoration and lateral-colour refinement off in both). In the shipped
renders B5's windows-first master is unrestored (item 4), so its crops show the restoration, not the gate. That set
is kept for the reviewer in `gate-windows/crops/`, with the same places and transform.

- `gate-windows/crops-iso/place-1-b5.png`, `place-2-b5.png`, `place-3-bfly.png`; risk: `place-4-b5-risk.png`;
  overviews `overview-b5.png`, `overview-bfly.png`.

Looked at, same display: on B5 the B side is visibly less grainy, with the scale texture intact. The butterfly crop
is identical to the eye.

## 6. Cost (orientation only; a rule 51 timing is owed)

Product stack, `STREHL_FOLD_TRACE=1`, GPU fold, one render each, on a busy machine (another lane on the rig, the
owner's desktop running; `results/cost-trace.txt`). Fold pass: group checks 22.57 s over 64 (witness) against
137.36 s over 109 (windows-first). That is about 2.2 s of decoder-thread CPU more per group (52 groups), all on the
decoder threads where the group check already runs, nothing on the fold's thread. Fold 21.1 -> 28.4 s. Preview pass:
4.78 s -> 12.94 s of checks, fold 4.23 -> 4.59 s. Render walls (orientation only; the second render of a capture
also reads a warm file cache): product 51 / 47 s, B5 26 / 20 s, B7 21 / 16 s, butterfly 153 / 95 s, ladder 82 / 68 s.
The rule 51 timing (both folds, a typical stack and one the feature reaches everywhere, host quiet) is owed. If the
cost is to come down: measure only the groups whose witness verdict could change (refused, or passed with a pair
difference over about 0.1), not every group.

## The Checks summary on the rig's case g (MEASURED; fixed, commit 8221a9900)

The group line ("0 assembled, 9 rebuilt, 11 folded as one shot; refused: 19 offsets unmeasurable, 1 ... parities") and
the Checks summary ("20 stacked from one shot") count different things, and the words were wrong, not the counts.
This lane's render of the capture reproduces the group line exactly (`g-wit-gpu`). The Checks line is the capture
checker's tally (`strehl-ui` `capture-follow.rs`, `Tally::single_shot` = planes the check refused and did not take
again): 20 is right as a count of refusals. But the live checker (`strehl-cli` `follow-cmd.rs`) marks a refused group
`rebuilt` only when `assembly_rebuilds` holds, which is a slip and nothing else. The render's N11
(`StackGroups::assemble_n11`, default `refused` mode) tries every refused group, the unmeasurable ones included, and
rebuilds those its own member fits can place (9 here). The check does not run those fits, so it cannot know which
will be rebuilt. The fix is words only: the in-flight checks line (`capture-flight.rs`) and the checker's activity
summary (`activity.rs`) now share `Tally::refused_words`: "20 refused, rebuilt where the shots can be placed, else one
shot". Test `refused_planes_are_not_called_one_shot` (two unmeasurable lines, one slip marked rebuilt, one pass) and
the updated `the_health_column_reads_transfer_checks_disk_and_rig`; `cargo test --locked -p strehl-ui --bin strehl-ui`
with those filters, exit 0, "Compiling strehl-ui" seen. No count and no pixel changes.

## Tests, lint, format

- `cargo test --locked -p strehl-cli --lib -- pixel_shift`: 42 passed, 7 ignored, exit 0, "Compiling strehl-cli" seen.
- `cargo test --locked --release -p strehl-cli --lib -- gate_windows_planted_controls windows_first_measures
  --include-ignored --nocapture` with `GW_FRAMES`: 2 passed, exit 0 (`results/plant.txt`).
- `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings`: exit 101 on 37 earlier findings in other
  files (`image_out.rs`, `merge_cmd.rs`, experiments' sources), none in the changed files ("could not compile
  `strehl-cli` (lib) due to 8 previous errors", every one elsewhere). `rustfmt --edition 2024 --check` on the changed
  files: exit 0.
- strehl-ui (the Checks words): see that section.

## What would change the recommendation

- If the lateral-colour refinement is made robust on four-shot previews and the restoration's tile rule holds on B5:
  default (after the rule 51 timing).
- If a second replicate (product stack, or g against a repeat) shows a detail loss on textured tiles: not default.
- If the owner, on the phone set, prefers A's grain: the decision is taste, not measurement. Today's A carries the
  one-shot planes' noise and demosaic texture.
- If the low-detail moved-region case matters: add the whole-frame-fit consistency check before default.

## Round 2: the two downstream effects fixed, the looser verdict, end to end

The root accepted "not default yet" and asked for four things. They are below, in its order. Everything is still behind
`STREHL_PIXEL_SHIFT_OFFSETS=windows-first` (off). Branch head before this round: 5a2d715e5. Merged lane restore-bright
(`impl/restore-bright`, code 30b8a935d, record a1774976f) as 925a1d3ce, without conflict. Build for this round: `cargo
build --locked --release -p strehl-cli --bin strehl` from the tree of commit 5e0082cf1, exit 0, "Compiling strehl-cli"
seen. `strehl.exe` SHA-256 `f7ad3ababda211f3...` made the renders below. Commit d6e729306 afterwards only puts back
formatting a rustfmt sweep had changed in `merge_cmd.rs`; it changes no code. The probe `gw-ca-probe.exe` is
`59d361d6ac2d5583...`. The diagnostic renders of items 1 and 2 used the build before the fix (`5ea3b113cfc2c5d6...`).
Every render went through the GPU queue with a fresh private cache, exit 0, no retry
(`gate-windows/results/round2/renders.txt`).

New in the code (all off unless named):
- `strehl_core::ca_refine::measure_mosaic_report` (a diagnostic: the measurement's gate threshold and every tile's
  green gradient and red and blue shift; changes nothing `measure_mosaic` computes; test
  `the_report_lists_the_tiles_the_fit_measures`).
- `STREHL_CA_PREVIEW_DUMP=<path>` (diagnostic, declared in `scripts/check-defaults.py`): the refinement preview's
  mosaic written as f32, its size beside it.
- `StackGroups::for_ca_preview` (the fix of item 1): under windows-first with `STREHL_CA_COMPONENTS` off, the
  refinement's preview pass folds every group as its member 1.
- The example `gw-ca-probe` (`gate-windows/ca-probe.rs`): `report` and `plant` on a dumped mosaic.
- The planted control test prints, per planted group, what the move does to member 3's samples and lane p4b's guard's
  verdict (item 3).

### Off is still today (VERIFIED)

The round's build at defaults, GPU fold and CPU fold, fresh caches:

| Stack | GPU | CPU |
| --- | --- | --- |
| Product, `stack-1796903300319-8919` | `8a3fde3a14b047e7...` | `8a3fde3a14b047e7...` |
| Butterfly, `stack-1796648455445-2293` | `3b5c42fe67c6f4eb...` | `3b5c42fe67c6f4eb...` |
| Green scarab, `stack-1796268703331-23913` | `7b7dcaf45b40036c...` | `7b7dcaf45b40036c...` |

The dump hook leaves pixels alone too: B5 and g with `STREHL_CA_PREVIEW_DUMP` set write the same masters as without it
(`5b975253...`, `327e359d...`, and under windows-first `bb72763c...`, `f7daed87...`).

### 1. The lateral-colour refinement's collapse: cause and fix

**What happened (MEASURED, `gw-ca-probe report` on the dumped previews, `results/round2/ca-*.json`).** The gate passed
as many tiles in both previews: B5 718 of 888 (witness) and 720 of 888 (windows-first). After the gate, the per-tile
red shift falls inside 3 px on 655 of the witness's tiles but on only 119 of the windows-first's. On the 113 tiles
both kept, the two previews' per-tile shifts differ by 1.80 px rms. The tiles were not starved. Their red-against-green
reading scattered, and the trimmed fit then kept all 119 at rms 1.78 px.

**Why (the mechanism ARGUED; its signature MEASURED).** The preview measures red against green on the fused mosaic's own
sites, on this subject's fine, aliased scale texture. In today's preview most planes are one shot or rebuilt (B5: 7 of 8
preview planes; g: 4 of 4), so red and green at a tile come from one exposure's lattice. When the windows assemble the
group, red at a site comes from one member and green is the mean of two others, each with its own sway residual and its
own aliasing. On fine texture their gradient patterns no longer line up tile by tile. Signature: the windows-first
preview's red plane carries 0.62 of the witness preview's high-frequency spread at one place (green 1.04 to 1.05), and
the same collapse on case g (672 -> 114 tiles, rms 0.31 -> 1.39). Today's product stack shows the same collapse already
(its preview is mostly assembled: 166 tiles, rms 1.20), so this is not new to the windows. The windows make every stack
look like the product stack.

**Was today's fit right?** On B5 and g, today's fit was "right" in the sense the plant below checks: it reads a planted
red displacement at the same gain as the fix and without cross-talk. On the product stack it is not: 166 tiles, rms 1.20
px, cross-talk 0.17 px and 19 ppm on the plant, and a scale of +113 ppm where the four captures measured from member
1 read +450 to +453 ppm. Today's product correction therefore rests on the assembled-preview failure this lane
exposed.

**The independent reference: a planted red displacement recovered** (`gw-ca-probe plant`: red's own sites resampled,
Lanczos-3 on the red plane, by a known translation or scale; green and blue untouched; the recovered part is the fit
on the planted mosaic less the fit on a zero plant through the same resampler). Controls: on a synthetic mosaic (one
band-limited scene in all channels) a 0.5 px plant is recovered as 0.498 px (MEASURED), and a zero plant reads
exactly the base. On the real previews (MEASURED; plants 0.5 px across, 0.5 px down, 300 ppm):

| Preview | Tiles kept / measured, rms | Across 0.5 -> | Down -0.5 -> | 300 ppm -> |
| --- | --- | --- | --- | --- |
| B5, today (witness) | 623 / 655, 0.339 | 0.249 (cross 0.007) | -0.252 (0.000) | 184 ppm (0.013, -0.024 px) |
| B5, windows-first before the fix | 119 / 119, 1.779 | 0.239 (cross 0.075) | -0.304 (0.078) | 140 ppm (0.182 px) |
| **B5, windows-first with the fix** | **692 / 706, 0.238** | **0.256 (0.002)** | **-0.266 (0.000)** | **205 ppm (0.011 px)** |
| g, today | 655 / 672, 0.310 | 0.252 (0.003) | -0.259 (0.003) | 195 ppm (0.010 px) |
| g, windows-first before | 114 / 114, 1.388 | 0.282 (0.166) | -0.248 (0.082) | 251 ppm (0.169 px) |
| **g, windows-first with the fix** | **689 / 704, 0.249** | **0.256 (0.000)** | **-0.266 (0.004)** | **209 ppm (0.015 px)** |
| Product, today | 166 / 166, 1.197 | 0.371 (0.031) | -0.385 (0.009) | 220 ppm (0.168 px) |
| **Product, windows-first with the fix** | **614 / 645, 0.230** | **0.264 (0.002)** | **-0.277 (0.001)** | **214 ppm (0.018 px)** |

With the fix, the tile count and the rms are better than today's on every stack (B6 too: today 581 of 603 at 0.443,
with the fix 691 of 704 at 0.243). The planted displacement is recovered at today's gain with no cross-talk, and the
fitted red agrees across the four captures (B5, B6, g and the product stack: translation within 0.02 px, scale +450
to +453 ppm). Red against green between today's master and the fixed windows-first master now moves 0.108 px rms on
B5's changed tiles and 0.091 px on g's, where before the fix it moved 0.90 and 0.57. On the product stack it moves
0.356 px, because the fix replaces today's failed fit there.

**A pre-existing limit, not this lane's** (MEASURED, flagged for the refinement's owner): on real previews the
measurement reads about half of a planted red displacement (gain 0.50 to 0.55 on one-shot previews, 0.74 to 0.77 on
the product's assembled one), and 1.00 on the synthetic mosaic. A Gaussian blur of B5's preview (sigma 1.5 plane px)
still reads 0.57. So the refinement corrects only part of the red displacement it is shown. Not run down here. It is
the same with and without the windows.

**The fix** (commit in this round): `StackGroups::for_ca_preview`. Under windows-first with `STREHL_CA_COMPONENTS` off,
the refinement's preview folds every group as its member 1 (`GroupMode::Member1`, the witness offsets, no
assembly). The lateral colour is the lens's. The correction it measures is applied to every frame of the full render
alike, assembled or not. With `STREHL_CA_COMPONENTS` on the preview keeps its groups, because that mode needs measured
green at every site to split red and blue into their own bands. A side effect: the preview decodes one file per
group instead of four. Not timed (rule 51 owed).

### 2. The restoration lost on B5: which tile, and does the replan rule cover it

**Which tile (MEASURED, `STREHL_RESTORE_PLAN_REPORT`, `results/round2/restore-plan-b5-*.json`).** Today's plan has 8
tiles and windows-first's has 7. The one lost is the 128 plane-px tile at plane (2944, 384) (sensor (5888, 768)), in
focus between frames 12 and 13. A tile is planned when at least half its depth cells carry a confident focus peak.
Under the witness 64 of 128 cells did (share 0.500, planned last, rank 7); under windows-first 63 did (0.492), so it
was not planned. Frames 12 and 13 are among the groups the windows assemble (both rebuilt today). The depth map's peak
confidence moved one cell at the threshold. No tile was refused for clipping in either arm.

**The replan rule covers it, as written** (MEASURED). With `STREHL_RESTORE_REPLAN=on` the restoration finds "7 of 7
planned tiles clear of clipping (fewer than 8); 26 of 26 spare tiles ... added clear of clipping, 33 clear in all" and
restores (target sigma 0.70 px). The rule fires because fewer than 8 planned tiles are clear, which is this case. No
threshold was lowered, and no extension is needed.

One difference follows, and it shows in item 4. Today's B5 restoration measured the system on 8 tiles: green cutoff
0.572 cycles/px, fit rms 0.0036, target sigma 0.66 px. The replanned one measured it on 33: cutoff 0.488, fit rms
0.0008, target sigma 0.70. Today's B5 reading is the high end of the 0.480 to 0.572 range lane restore-bright
measured across the pair's first plans. B6 today, and every windows-first render, read sigma 0.70.

### 3. The looser verdict: what the accepted group does, and the guard

The planted group a windows-first gate accepts and the witness refuses: member 3's middle ninth (a low-detail area)
moved by a whole photosite. MEASURED (`gate_windows_planted_controls`, `results/round2/plant-guard.txt`): the move
changes member 3's samples in that ninth by 6.5 DN rms at 1391 DN on the product frame and 4.4 DN at 659 DN on the B5
frame. That is **0.27 to 0.28 of one sample's noise sigma**, on the quarter of the sites member 3 supplies. For
comparison, the same move on the subject ninth is 1.17 to 1.33 sigma, and on the best window alone 3.4 to 4.2 sigma.
Accepted, the group puts these samples where the unmoved ones belong, so the error in the picture is under a third of
the noise of those sites before folding (DERIVED from the sample change). It is too small to see (ARGUED), which is why
no structure-based test sees it.

**Lane p4b's guard** (the exact assembly's leave-one-out residual by 128-photosite tile, run on each planted group at
the windows' positions; MEASURED). For the middle ninth at 1 photosite it **passes**: 3750 tiles judged, 37 to 40
measurable, 0 disagreeing, largest cluster 0. It judged, so "could not judge" does not apply. The guard does catch
every planted move that carries detail: the subject ninth at 1 photosite (clusters of 11 and 18), the subject ninth at
0.5 on the product frame (cluster 9), and the best window at 0.5 and 1 (clusters 4 to 6). The witness and the local
test catch the same groups. **So sending this group to today's path would buy nothing visible.** Moving every group
whose guard "could not judge" to today's path would not reach it either: the guard judged it. Recommendation: do not
add the rule for this case. If a reviewer wants the windows to see whole-frame inconsistency anyway, the check to add
is the windows against the whole-frame fit's residuals (item 2 of round 1), not the guard.

### 4. End to end, as shipped plus the fixes

Arms: **A** = today (every switch at its default). **B** = `STREHL_PIXEL_SHIFT_OFFSETS=windows-first
STREHL_RESTORE_REPLAN=on`, with this round's preview fix (on by itself under windows-first). Everything else as
shipped: restoration on, refinement on, the desktop's environment. GPU fold. The B5 windows-first master is the same on
the CPU fold (`dd0411d1...` both).

| Stack | A master | B master | Fates A -> B | Refinement A -> B | Restoration A -> B |
| --- | --- | --- | --- | --- | --- |
| B5 | `5b975253...` | `dd0411d1...` | 4/18/10 -> 25/7/0 | 623 tiles 0.339 px -> 692, 0.238 | 8 tiles, sigma 0.66 -> 33, 0.70 |
| B6 | `4fda7045...` | `e71466b0...` | (pair's replicate) | 581, 0.443 -> 691, 0.243 | sigma 0.70 -> 0.70 |
| Case g | `327e359d...` | `9da51bff...` | 0/9/11 -> 20/0/0 | 655, 0.310 -> 689, 0.249 | on -> on (0.70) |
| Product | `8a3fde3a...` | `d8b21fc8...` | 30/22/0 -> 36/16/0 | 166, 1.197 -> 614, 0.230 | on -> on (0.70) |

**The numbers.** Two captures of one plan (B5 and B6, the pair lane's instrument, `scripts/replicate.py`,
`results/round2/replicate-b5b6.txt`). Controls first: white noise added to one capture reads as predicted (smooth
tiles 1.116 / 1.270 / 1.501 / 2.047 against 1.119 / 1.268 / 1.501 / 2.049) and leaves the cross power (1.00 to
1.03). The flat-ROI control is the smooth tiles: they carry almost no shared detail (C/N 0.25 and 0.018 in the first
two rings, A), and the detail measure reads 1.005 and 0.960 there. Then B over A, median [95 %], rings
0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px:

| Tiles | Noise power | Detail amplitude | Detail over noise |
| --- | --- | --- | --- |
| Smooth (219, control) | 0.448, 0.446, 0.451, 0.664 | 1.005, 0.960, -, - | 2.30, 1.77, 1.09, 0.55 |
| Lit texture (66) | **0.503, 0.497, 0.415, 0.475** | **0.976 [0.971, 0.986], 0.983 [0.976, 1.001], 1.021 [1.007, 1.055], 1.084 [1.018, 1.124]** | **1.97, 2.06, 2.10, 1.83** |
| All subject (656) | 0.454, 0.443, 0.455, 0.662 | 0.999, 0.976, 0.785, 0.577 (no shared detail in the last two) | 2.20, 2.02, 1.48, 0.70 |

End to end on 1 s stacks, windows-first halves the noise power on textured tiles. Detail over noise doubles in every
ring. Fine detail is 2 to 8 % higher. Coarse detail is 1.7 to 2.4 % lower (the first ring's interval excludes 1).
Isolated (round 1, restoration off in both) every ring was higher, by 2 to 14 %. The difference is the restoration's
own measurement: today B5 restores to a 0.66 px target and the replan to 0.70 (item 2), a smaller boost at coarse
scales. ARGUED, from the two targets and the isolated result; not separated by a render.

Single capture, in the audit's units (`scripts/masters-gw.py`, `results/round2/masters-*.txt`). Noise is read first,
on flat tiles, B over A in the 0.15-0.30 ring (R / G / B): **B5 0.491 / 0.522 / 0.489**, **g 0.426 / 0.495 /
0.418**, product 0.985 / 0.963 / 0.968. Single-capture "detail" reads 0.39 to 0.72 on B5 and g for the reason
round 1 gave: in-focus one-shot planes in A carry noise and demosaic products that the flat-tile fit does not hold.
The replicate above is the detail measure, and g has no repeat. On the product stack detail is 0.98 to 1.07
everywhere, and chroma detail 0.99 to 1.01 on unchanged tiles.

**Pictures** (same places as round 1's places 1 and 2, and on case g the best 400 px window by the same score from
the counts and A's depth map, fixed before looking; A left, B right, native pixels, one display transform per stack:
A's green 99.5th percentile to white, sRGB curve):
- `gate-windows/crops-e2e/place-1-b5.png`, `place-2-b5.png`, `place-3-g.png`; overviews `overview-b5.png`,
  `overview-g.png`.

Looked at: both sides restored now. B is visibly cleaner in the scale texture, with no visible loss of edge.

### Tests and lint (this round)

- `cargo test --locked -p strehl-core --lib -- ca_refine`: 9 passed, exit 0, "Compiling strehl-core" seen (new:
  `the_report_lists_the_tiles_the_fit_measures`).
- `cargo test --locked -p strehl-cli --lib -- pixel_shift optical_restore ca_refine`: 65 passed, 7 ignored, exit 0,
  "Compiling strehl-cli" seen.
- `cargo test --locked --release -p strehl-cli --lib -- gate_windows_planted_controls --include-ignored --nocapture`
  with `GW_FRAMES`: 1 passed, exit 0 (`results/round2/plant-guard.txt`).
- `cargo clippy --locked -p strehl-core --all-targets --no-deps -- -D warnings` and the same for `strehl-cli`: exit
  101 each, on earlier findings in other files only. Nothing in `ca-refine.rs`, `pixel-shift-*.rs` or the probe.
  `rustfmt --edition 2024 --check` on the changed files other than `merge_cmd.rs`: exit 0. `merge_cmd.rs` is left as
  it was outside the two edits. `cargo check --locked -p strehl-cli` after the restore: exit 0.
- `python scripts/check-defaults.py`: `STREHL_CA_PREVIEW_DUMP` declared. The script still fails on 27 undeclared
  switches and one quality switch off, all from before this lane.
