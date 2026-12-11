# Lane gate-windows: should the default four-shot gate read its offsets from the windows estimator? (record)

Brief: [briefs/gate-windows.md](briefs/gate-windows.md). Worktree `C:\strehl-scratch\impl\wt\gate-windows`, branch
`impl/gate-windows` from e74f4a401. No default changed. Scripts and results in [gate-windows/](gate-windows/):
`scripts/`, `results/`, the owner's pictures in `crops-iso/` (and the as-shipped set in `crops/`).

## The answer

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
