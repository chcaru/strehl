# Lane gate-windows: should the default four-shot gate read its offsets from the windows estimator? (record)

Brief: [briefs/gate-windows.md](briefs/gate-windows.md). Worktree `C:\strehl-scratch\impl\wt\gate-windows`, branch
`impl/gate-windows` from e74f4a401. No default changed. Scripts and results in [gate-windows/](gate-windows/):
`scripts/`, `results/`, the owner's pictures in `crops-iso/` (and the as-shipped set in `crops/`).

## The answer

**Round 5 (at the end).** Under windows-first the restoration now plans from member 1 of every group, inside the
one render; round 3's planning pass is gone. The plan does not move with the gate: the same tiles, frames and verdicts
with the gate's own fates, all assembled and all one shot. The device equals the CPU bit for bit on every frame of
eight stacks. Off is today's on every stack. The decision equals today's on six of eight stacks and flips on B5 and
B6. Today restores them with no margin: 8 tiles, the eighth exactly at 128 of 256 confident cells. Member 1 reads 4 to
6 cells fewer there. Unrestored, they keep windows-first's lower noise (0.28 to 0.50 of today) but lose 7 to 17 % of
today's detail amplitude. Nothing was tuned. The rule 51 timing script is ready and not run.

**Round 3 (at the end), after review.** The gate stays accepted. Its two downstream parts:
- The restoration now takes today's plan: today's tiles and today's decision on all eight stacks. With that, the 1 s
  stacks halve their noise end to end and keep more detail in every ring (+2 % to +12 % where the replicate can read
  it).
- The lateral-colour refinement measures the colour the master is built from. Lateral colour in the master is not yet
  no worse than today on every stack in the review's output-colour measure: red is worse on B5, case g, the product
  stack and the butterfly. The cause of the gap the review found is the single-shot path. Its demosaic hides lateral
  colour (MEASURED). The output matrix also mixes the channels the measure reads. In camera colour windows-first is
  better on the 1 s stacks.

Not default; the record says what would close it. Round 2's summary, superseded where round 3 differs:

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

## Round 3: rework after review

The review (`reviews/gate-windows.md`, commit d317dd7b8) accepted the gate and sent both downstream fixes back. The
root asked four things. Branch head before this round: 7cac02e59.
- Commit 99f110b66 reverts the merge of `impl/restore-bright` (925a1d3ce). Lane restore-bright's replan rule is
  withdrawn, and nothing here rests on it. The revert's message is git's default and lacks the attribution lines;
  I did not rewrite it.
- This lane's own commits are 69d188dfc, 8221a9900, 5e0082cf1, d6e729306 and the round-3 ones listed at the end.
  925a1d3ce and its revert cancel out.

Binaries for this round (each built `cargo build --locked --release -p strehl-cli --bin strehl`, exit 0, "Compiling
strehl-cli" seen):
- `strehl-r3b` `35fae5f70839...`: the variant renders of item 1;
- `strehl-r3c` `01caa4083ab5...`: the tree of commit 32b603ba1 (plus the plan log), used for the end-to-end renders
  and the off checks;
- `strehl-r3d` `a678ae0fb2bb...`: the tree of 766fea792, used again for the product and B7 windows-first renders, the
  scarab's windows-first render and a product off check;
- the probe `gw-assembly-ca-probe`.

Renders went one at a time through the GPU queue with fresh private caches; exit 0 each
(`results/round3/renders.txt`). The machine was shared with other lanes (rule 51 timings still owed).

### 1. Why assembled planes read about 70 ppm more red scale than single shots

**The cause is the single-shot path's demosaic, not the assembly and not the optics (MEASURED).**
`gw-assembly-ca-probe` takes one group's four RAWs, before any profile or fold. It makes three images of member 1's
area:
- the four shots assembled at their windows offsets (red measured at every site);
- member 1 alone through the engine's Malvar demosaic (`demosaic::demosaic_row`, the single-shot path);
- member 1 alone with each colour interpolated from its own sites only (no borrowing).

The review's own estimator (`scripts/lateral-master.py`, a copy of the review's `lateral_master.py`) reads red's
radial scale against green on each, in camera colour, uncorrected:

| B5 group | Assembled | Member 1, Malvar | Member 1, own sites only |
| --- | --- | --- | --- |
| plane 17 | -425 ppm [-481, -352] | **-16 ppm** [-22, -10] | -384 ppm [-504, -284] |
| plane 13 | -440 ppm [-503, -374] | **-15 ppm** [-20, -10] | -498 ppm [-601, -391] |
| plane 24 | -419 ppm [-481, -351] | **-22 ppm** [-29, -14] | -491 ppm [-605, -368] |

Blue reads alike (+151 to +156 assembled, +15 to +21 Malvar). The engine's own `ca_refine::measure` agrees
(assembled -148 to -360 ppm; Malvar -1 ppm on 670 tiles at rms 0.02 px).

Malvar rebuilds red's and blue's detail from green's gradients, so a single shot's red follows green in exactly the
band where lateral colour shows. Assembled and own-site images agree with each other, so that displacement is the
lens's. Masters made of single shots therefore read less lateral colour than the lens leaves. The red sits beside
green, and the demosaic draws green's detail into it. Masters made of assembled planes show the real remainder.
That is the difference the review found (B5 isolated: +2 ppm today, -73 windows-first), and the reason the member-1
preview of round 2 corrected for the wrong kind of plane.

**A second finding, which changes how the masters' numbers read (MEASURED).** The finished master is BT.709 linear,
after the camera matrix. Output red is about 1.49 R - 0.33 G - 0.17 B of camera colour (matrix fitted per stack by
least squares of the master on the same render's preview colour: `scripts/camspace.py`). Consequences:
- The same windows-first preview image reads red **+70 ppm in camera colour and -121 ppm after the matrix**
  (`results/round3/lateral-colour.txt`).
- Under a forced refinement (red scale -100, +5 and +100 ppm over B5's windows-first render, restoration off), the
  master's output-colour red reads -41, -74 and -102 ppm: 0.30 ppm per ppm of camera correction.

So output-colour readings mix the channels. They can be far from zero where the camera channels are aligned. The
lateral colour the refinement can correct is the displacement of the camera's channels. I report both spaces below:
the review's (output colour) and camera colour (the master taken back through the inverse matrix, the same
estimator).

### 1. The fix: the preview measures the colour the master is built from

Under windows-first the refinement's preview now folds the windows-first groups themselves, so its planes are like
the master's. Colour carry is on in that preview only. The preview measures the carried full-resolution colour in the
1-8 px band (`ca_refine::measure_band`) instead of the own-site mosaic. Round 2's member-1 preview is kept only as the
switch `STREHL_CA_PREVIEW_GROUPS=member1`. Variants were judged on renders with restoration off
(`STREHL_CA_PREVIEW_MEASURE`, a knob): `mosaic` (the plain windows-first preview) made B5's master red -80 ppm in
output colour, `rgb` -64, and `band` -74. In camera colour `band` was nearest zero on B5, B6 and g, and equal to the
others elsewhere; it is the default.

End to end, the lateral colour left in the finished master (restored, everything as shipped, A = today,
B = windows-first; red / blue ppm, 95 % interval in `results/round3/lateral-e2e.txt`):

| Stack | Review's measure, output colour: A red / blue | B red / blue | Camera colour: A red / blue | B red / blue |
| --- | --- | --- | --- | --- |
| B5 (1 s) | -32.8 / +44.5 | -52.5 / **+5.1** | -15.2 / +18.0 | **+4.9 / -0.3** |
| B6 (1 s) | -30.5 / +39.8 | **-21.2 / +2.8** | -11.0 / +18.3 | **+4.8 / +1.6** |
| Case g (1 s) | -16.2 / +29.6 | -53.8 / **+4.1** | -11.9 / +11.5 | **-1.3 / -0.7** |
| B7 (3.2 s) | -52.8 / +20.0 | **-41.4** / +19.7 | -1.6 / +8.8 | +7.6 / +9.2 |
| Product (2 s) | -0.8 / +7.8 | -12.0 / **-6.8** | +7.5 / +6.1 | **+5.3 / -4.6** |
| Butterfly | -8.7 / +25.7 | -10.1 / +30.1 | -5.8 / +19.9 | -7.7 / +23.1 |
| Ladder | -126.4 / -45.1 | **-112.7** / -61.5 | -95.1 / -41.7 | **-84.1** / -43.1 |

**Not met as the root set it (MEASURED).** Windows-first is not "no worse than today on every stack" in the review's
output-colour measure. Red is worse on B5 (by 20 ppm), case g (38), the product stack (11) and the butterfly (1.4). Blue
is worse on the ladder (16) and the butterfly (4). It is better, often by much, on B6, B7 (red), the ladder (red), and
blue on B5, B6 and g.

In camera colour windows-first is better on the three 1 s stacks in both channels, by 10 to 20 ppm, and on the ladder in
red. It is better on the product stack in both channels. It is worse by 2 to 3 ppm on the butterfly (both channels) and
on B7 (red, by 6).

The A arm reproduces the review's numbers to the digit (B5 -32.8 / +44.5, product -0.8 / +7.8, butterfly -8.7 /
+25.7, ladder -126.4 / -45.1): the same masters, the same estimator.

What would close it (not done here; the refinement's owner):
- Single-shot planes hide lateral colour in both spaces.
- The output matrix mixes the channels.
- The refinement's own estimator (`ca_refine`) reads the same preview 65 ppm away from the review's estimator in
  camera colour (+5 against +70 on B5's preview).

A refinement judged by the review's measure has to measure the way that measure does, on planes like the master's,
and in the colour the master is judged in, or the review's measure has to move to camera colour. Which is right is a
choice for the root and the reviewer. I recommend camera colour, the space the correction acts in, where windows-first
is better on every 1 s stack (ARGUED).

### 2. The restoration's plan is today's

Under windows-first a render now first runs today's path (the witness gate, today's refinement preview, the fold,
the depth measurement, the near-clip test) up to the restoration's plan, and writes nothing. It then takes that plan:
- which tiles, their reference frames and their near-clip verdicts (`plan_tiles`, `refuse_hot_tiles`);
- whether to restore at all (`Without` when today's would not).

The restoration then measures the system and restores on the windows-first render's own, assembled data. Code:
`optical_restore::begin_planning .. finish_planning` and `TodayPlan` in `merge_cmd/optical-restore.rs`, the pass in
`merge_cmd::run_pyramid`, the gate's witness override `planning_today()`. Test
`a_windows_first_render_restores_on_todays_plan`. The plan is logged under the diagnostic
`STREHL_RESTORE_PLAN_LOG=1`.

The lost tile of round 2 is plane (2944, 384) (sensor (5888, 768)): 64 of 128 confident cells today (share 0.500,
planned eighth), 63 under windows-first. Per stack (MEASURED, `scripts/plans.py`, `results/round3/plans.txt`). A's
plan, the plan B's planning pass logged, and the plan B's own restoration used are the same tile list (positions,
frames, near-clip verdicts) on every stack:

| Stack | Today (A): tiles, near clipping, outcome | Windows-first (B) | Same tile list |
| --- | --- | --- | --- |
| B5 | 8, 0, restored (sigma 0.66) | 8, 0, restored (sigma 0.70) | yes |
| B6 | 8, 0, restored (0.70) | 8, 0, restored (0.70) | yes |
| Case g | 13, 0, restored (0.70) | 13, 0, restored (0.70) | yes |
| B7 | 7, 6, not restored (1 usable tile, 8 needed) | 7, 6, not restored (today's path does not restore it) | yes |
| Product | 40, 7, restored (0.70) | 40, 7, restored (0.70) | yes |
| Butterfly | 200, 147, restored (0.67) | 200, 147, restored (0.67) | yes |
| Ladder | 200, 70, restored (0.59) | 200, 70, restored (0.59) | yes |
| Green scarab | 200, 163, restored (0.70) | 200, 163, restored (0.70) | yes |

The decision is today's on every stack. So are the tiles, their frames and the near-clip verdicts. Each render's
system measurement (cutoff, target) is its own: B5's differs, the other stacks read the same target. One defect was
found and fixed on the way (766fea792). The product's windows-first render took today's seven near-clip tiles, then
refused itself because its own planes did not show one of them near clipping. On today's plan the verdicts are now
today's at restore time too.

The cost is a second fold for every windows-first render (rule 51 timing owed).

### 3. The coarse loss

With today's plan in both arms, the end-to-end replicate (B5 and B6, both restored; lane pair's instrument;
`results/round3/replicate-b5b6.txt`) reads on textured tiles, B over A, rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 /
0.35-0.50:
- noise power 0.569 / 0.522 / 0.394 / 0.554;
- detail amplitude **1.020 [1.009, 1.027] / 1.059 [1.045, 1.063] / 1.124 [1.100, 1.140]** / 1.368;
- detail over noise 1.84 / 2.07 / 2.70 / 2.11.

The controls hold as before: noise plant as predicted, cross power 1.00, blur read 0.856 / 0.467 / 0.180. The smooth
tiles (the flat-ROI control) read 1.008 and 0.978 where any shared detail exists. **The coarse loss is gone: +2.0 %
in the first ring** (MEASURED).

What remains is the system measurement made per arm. B5 today restores to sigma 0.66 px and windows-first to 0.70 on
the same eight tiles (their data differ). B6 and g read 0.70 in both arms. The finest ring's ratio rests on almost no
shared detail in A (C/N 0.15) and is not quoted as a gain.

Single capture, in the audit's units, noise read first on flat tiles, B over A, 0.15-0.30 cycles/px, R / G / B
(`results/round3/masters-*.txt`): B5 0.479 / 0.526 / 0.484, B6 0.457 / 0.492 / 0.465, g 0.427 / 0.497 / 0.416. The
single-capture "detail" reads 0.4 to 0.9 there for the reason given in round 1 (single-shot planes' noise and
demosaic products counted as detail); the replicate above is the detail measure.

### 4. Pictures (end to end, round 3)

The same places as round 2: places 1 and 2 on B5, and place 3 the case-g window fixed from the counts and A's depth
map. A = today, B = windows-first with the round-3 fixes, everything as shipped, both restored; native 400 px, one
display transform per stack. `gate-windows/crops-r3/place-1-b5.png`, `place-2-b5.png`, `place-3-g.png`. Looked at:
B quieter, both restored, the scale texture intact.

### Off is today (VERIFIED)

The round's build at defaults (the plan pass, the preview change and the plan log are all inactive off), fresh caches,
GPU fold and CPU fold, `results/round3/renders.txt`:

| Stack | GPU | CPU |
| --- | --- | --- |
| Product | `8a3fde3a14b047e7...` | `8a3fde3a14b047e7...` |
| Butterfly | `3b5c42fe67c6f4eb...` | `3b5c42fe67c6f4eb...` |
| Green scarab | `7b7dcaf45b40036c...` | `7b7dcaf45b40036c...` |

Also off and identical to round 1: B5 `5b975253...`, B6 `4fda7045...`, g `327e359d...`, B7 `03505c09...`, ladder
`cb15f642...` (each today's arm above, with the plan log on). The windows-first B5 master is the same on the CPU fold
(`5464cba4...`). The commit after these renders (766fea792) changes code reached only on today's plan. The final build
(`strehl-r3d`) at defaults writes the product stack's `8a3fde3a...` too (GPU fold).

### Commits of this round

- 99f110b66: revert of the merge of `impl/restore-bright` (git's message).
- 32b603ba1: the planning pass of today's path for the restoration; the full-colour preview measurement under
  windows-first; the probe `gw-assembly-ca-probe`.
- 9209d3382: the round's switches declared in `scripts/check-defaults.py`
  (`STREHL_CA_PREVIEW_MEASURE`, `STREHL_CA_PREVIEW_GROUPS`, `STREHL_RESTORE_PLAN_LOG`).
- 766fea792: today's near-clip verdicts kept at restore time, and the not-restored wording.
- this record.

Tests: `cargo test --locked -p strehl-cli --lib -- optical_restore pixel_shift ca_refine colour_carry depth_guide`, 72
passed, exit 0, "Compiling strehl-cli" seen (new: `a_windows_first_render_restores_on_todays_plan`). Clippy on the
crate: the same 37 earlier findings, none in a changed file. `rustfmt --check` on the changed module files: clean.
`merge_cmd.rs` was edited by hand and not swept.

## Round 4: the plan without a second render, the added work, the timing script

The review of round 3 (commit 14776554e, merged as 60e813c67) accepted it with one change before default. To borrow
today's restoration plan, every windows-first render runs today's whole path first, about a second render. The root
asked for that plan to be computed once, inside the windows-first render, "from data the gate does not move",
equal to today's on all eight stacks, with the master byte-identical to round 3's.

### 1-2. It cannot be done as asked, and why (MEASURED and DERIVED)

Today's plan reads three things, all made by today's fold:
- each placed frame's band energies of its gathered green, per 8 px cell (`depth_guide::record` or the GPU fold's
  `record_energies`), from which the per-cell focus, the confident cells (peak contrast at least 5) and the tiles
  (at least half their cells confident) follow;
- the near-clip test on the final merged planes at each tile's crop (`refuse_hot_tiles`);
- through the merged planes' red and blue, today's lateral-colour refinement.

All three are made from the planes the gate decides. They are assembled with the witness's or the windows'
residuals, folded from one shot, or rebuilt by N11. Under windows-first the gather of almost every frame differs from
today's: even a group both gates assemble is compensated with other residuals. So the energies and the merged planes
differ. Two cases measured in this lane show the plan moving with them:
- **B5:** one tile's confident cells went from 64 of 128 to 63 (round 2), so windows-first's own plan lost the tile.
- **The product stack:** a tile today refuses near clipping is not near clipping in windows-first's merged planes
  (round 3, the defect fixed in 766fea792).

So "today's plan by construction" needs today's energies and today's merged planes, which only today's gather and
fold make.

What the one windows-first render has that the gate does not move:
- the decoded member 1 of every group;
- the alignment (solved on member-1 planes before the gate);
- the in-focus alignment's tile surveys (`align_infocus`);
- the witness's verdict for every group (windows-first measures the witness first).

Today's fates are therefore known in the windows-first render, but today's planes are not. A plan built from member-1
data is a new plan. It equals today's only by chance, and the threshold cliff stays where it is (a one-cell
difference flipped B5 in round 2). Byte identity with round 3's master would follow only where that new plan happens
to equal today's. I have not built it: the root and the reviewer need to choose among the options below first.

The options, for the root and the owner:
- **(a)** One gate-invariant plan in both arms: the restoration plans from member-1 data (for example a band census
  of member 1's own-site green, or the in-focus alignment's surveys) in today's render too. The plan is then the same
  by construction, at the cost of today's masters changing once (off no longer `8a3fde3a...`) and a review of the
  restoration on the new plan.
- **(b)** Keep round 3's planning pass. The owner accepts about twice the render time under windows-first after the
  timing.
- **(c)** (b), with today's plan stored per capture in the render cache. The desktop's later renders of the same
  capture would then skip the pass; the first render still pays.

I recommend (a). It also removes the cliff the review found for the restoration's go or no-go.

### 3. The work windows-first adds over today's render (DERIVED from the code; nothing timed)

| Piece | Where it runs | Per | On the fold's critical path? |
| --- | --- | --- | --- |
| The windows estimator (`pixel_shift_windows::measure`: ten windows, iterated registration of members 2-4) | the decoder thread that prepares the frame (`StackGroups::prepare_with` -> `remeasure`, on its one-thread pool under decode-ahead) | group, once per process (`offsets::windowed`), not journaled, so again on every render | only if decode-ahead falls behind the fold. Round 1's trace on the product stack: group checks 22.6 s over 64 -> 137.4 s over 109, about 2.2 s of decoder CPU per group, fold 21.1 -> 28.4 s under load |
| The green witness run again at the windows' offsets (`witness_without_ptc`) | same thread | group | as above |
| Members 2-4 decoded where today folded one shot (B5: 10 planes, g: 11) | decoder threads | group that changes fate | as above. N11's rebuild, which today runs on 9 to 18 groups, is no longer run for them |
| The refinement preview with colour carry on, and its full-colour measurement (`capture_rgb`: the interleave and `ca_refine::measure_band` on 9504 x 6336) | the preview's fold carries the extra planes (device or CPU fold); the measurement once, at the preview's end, on the writer thread | the preview's frames; once per render | the carried planes are fold work in the preview pass. The measurement is one serial CPU step per render, not per frame |
| **Today's planning pass** (round 3) | a whole preview and fold of today's path before the render | render | **yes: about a second render.** This is the piece rule 51 refuses |

Nothing in the arm lists, sorts or uploads per site per frame. No serial per-frame CPU stage sits on the thread
that feeds the device: the per-group work is planning on the decoder threads. The pure result (the preview's
measurement) is computed once per run.

### 4. The timing script

`gate-windows/scripts/timing.py <strehl.exe> [--repeats 3]`. It covers:
- the product stack (typical) and case g (the arm everywhere);
- whole renders, so both render passes, plus the planning pass under the arm, with `STREHL_FOLD_TRACE=1`;
- GPU and CPU fold;
- arm off against arm on, same build, one warm-up each, then alternating A B / B A repeats.

Each render records its wall time, exit code, master SHA-256 and fold-trace lines, and host load every second (the
machine's CPU, the render's CPU, the top five other processes) to `C:\strehl-scratch\impl\gate-windows\timing\
timing.jsonl`. The script holds the GPU lock for the run. It stops at once on keyboard or mouse input
(`GetLastInputInfo`) or if `Wow.exe` runs, discarding the render cut short. Masters are deleted after hashing.
Expected duration on a quiet machine: about 65 minutes for three repeats. That is an upper estimate from renders made
under load, about 16 minutes a repeat plus warm-ups. Not run (the machine is loaded; the owner comes home tonight).

## Round 5: the restoration plans from member 1 (windows-first only)

The root's ruling on round 4: option (a), inside the windows-first arm only. Today's path is untouched. Under
windows-first the restoration's plan (go or no-go and the tile list) is computed once, in the one render, from
member-1 data. Required: the decision equal to today's on every stack, the tile lists compared, and the plan unchanged
when the gate's verdicts change. If a decision flips: report the stack, the margin and what the picture does, and do
not tune.

### What was built (commit 75a49f134; off unchanged)

- `merge_cmd/member-plan.rs`. Under windows-first, when the render would restore, each frame's member 1 as decoded is
  demosaiced and gathered as an unassembled frame is (Malvar, then its four sites through the frame's pulls). It is
  never assembled, rebuilt or highlight-fused. Two things are measured on it:
  - the depth guide's band energies of its green luma, cell for cell as the fold's are measured;
  - per tile of the restoration's grid, the largest sample of its four site planes over the tile's crop.
- The depth analysis and the tile choice run on those energies (`depth_guide::finish_member`). A tile is refused near
  clipping when member 1 of either reference frame is over 0.8 of the base exposure's range there
  (`optical_restore::fix_plan`, `member_hot`). Member 1 holds no fused highlight above its own clip, so no fused
  ceiling applies. The restoration itself still measures the fold's own data.
- On the device, `GpuFold::member_plan_submit` and the `tile_max` kernel run one submission per frame before its fold.
  A refused group's frame is rebuilt or folded from its members on the host. Its member 1 is kept by the decoder
  before that (`member_plan::park`) and uploaded into the probe's slot, which the frame's own probe overwrites after.
  On the CPU fold the same gather runs on the preparing thread.
- Round 3's planning pass of today's path is removed (`TodayPlan`, `planning_today`, the `Without` for today's no-go).
- Diagnostics:
  - `STREHL_MEMBER_PLAN_CHECK=1` measures each frame's member-1 plan on the CPU beside the device's and logs how many
    values differ.
  - `STREHL_RESTORE_PLAN_LOG=1` now also logs the planner's confident cells per planned tile and the tiles up to four
    cells short of half.
  - Fold-trace steps for the member-1 plan, the windows estimator and the witness run again at its offsets.

**Why the gate cannot move it.** Member 1 is the same file whatever the gate decides. Its placement is the alignment,
fitted before any group is judged. Under windows-first the lateral-colour refinement is fitted on assembled planes and
moves red and blue. It does not move green (`compose_refined` returns the alignment for green), so the energies stand.
The tile maxima's red and blue sites are pulled through the refined transform; a refinement shift of a few hundredths of
a pixel can move a maximum only at the edge of a tile's crop. The forced-gate runs below include a refinement that
differs by 448 ppm (the one-shot arm) and still give the same plan.

**One defect found by the check and fixed before the numbers below.** The first build left member 1 in the frame slot
for a refused group rebuilt by N11. That frame is a virtual group, so the device read the rebuilt frame. With
`STREHL_MEMBER_PLAN_CHECK=1` on B5, the seven rebuilt frames (0, 13, 15, 17, 20, 21, 31) differed from the CPU in
every cell, and every other frame matched bit for bit. Member 1 now goes to the probe's slot whenever the decoder kept
one. Those first renders (`-C5` in the scratch logs) are superseded and not used below.

Build: `strehl 0.1.0-alpha.6 (d44f5b314a40-dirty)` = the code of 75a49f134 (one `rustfmt` line wrap differs),
`strehl.exe` SHA-256 `a9383abcee054a43...`. Renders: `gate-windows/scripts/render.py`, the desktop's defaults, fresh
caches, the GPU queue, `STREHL_RESTORE_PLAN_LOG=1`. Every render exit 0, except the forced one-shot arm, which asks for
the restoration explicitly and so exits 1 when it cannot restore (below).

### The device equals the CPU (VERIFIED)

With `STREHL_MEMBER_PLAN_CHECK=1` on every windows-first render, the device's member-1 energies and tile maxima equal
the CPU's bit for bit on every frame:

| Stack | g | B7 | B5 | B6 | Product | Butterfly | Ladder | Scarab | B5 forced assembled | B5 forced one shot |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Frames | 20 | 15 | 32 | 32 | 52 | 99 | 135 | 182 | 32 | 32 |
| Frames that differ | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

The CPU fold gives the same masters: B5 `ddec7534...` and the product stack `dbbd6f27...` on both folds.

### 1. Decisions per stack, and the tile lists (MEASURED, `scripts/plans5.py`, `results/round5/plans.txt`)

A = today (off). C = windows-first with the member-1 plan. Round 3's windows-first render took today's plan, so A's
tile list is also round 3's.

| Stack | A: tiles, near clipping, usable, decision | C | Same tile, frames, verdict | Only A / only C | Other frames / other verdict |
| --- | --- | --- | --- | --- | --- |
| Case g | 13, 0, 13, restored (0.70) | 13, 0, 13, restored (0.70) | 13 | 0 / 0 | 0 / 0 |
| B7 | 7, 6, 1, not restored | 7, 5, 2, not restored | 6 | 0 / 0 | 0 / 1 |
| **B5** | 8, 0, **8**, restored (0.66) | 7, 0, **7**, **not restored** | 6 | 1 / 0 | 1 / 0 |
| **B6** | 8, 0, **8**, restored (0.70) | 7, 0, **7**, **not restored** | 4 | 1 / 0 | 3 / 0 |
| Product | 40, 7, 33, restored (0.70) | 40, 5, 35, restored (0.70) | 34 | 0 / 0 | 2 / 4 |
| Butterfly | 200, 147, 53, restored (0.67) | 200, 158, 42, restored (0.68) | 102 | 69 / 69 | 22 / 8 |
| Ladder | 200, 70, 130, restored (0.59) | 200, 84, 116, restored (0.55) | 119 | 4 / 4 | 63 / 17 |
| Green scarab | 200, 163, 37, restored (0.70) | 200, 179, 21, restored (**0.53**) | 93 | 5 / 5 | 93 / 16 |

"Same" counts a tile whose two reference frames are the same pair in either order. On the three 200-tile stacks most
differences are among tiles with 254 to 256 of 256 cells confident, where the cut at 200 picks among near-equals.

**The decision flips on B5 and B6.** As instructed, nothing was tuned. The margin:
- Today's plan on both stacks has exactly 8 usable tiles, the minimum. Its eighth tile sits exactly on the
  half-confident threshold: 128 of 256 cells (the threshold is 128).
  - B5: tile (2944, 384) is at 128 today; member 1 reads 122.
  - B6: tile (3584, 1024) is at 128 today; member 1 reads 124. B6's other near tile, (2944, 384), is at 127 today and
    121 in member 1.
- So today restores B5 and B6 on a margin of zero tiles and zero cells. Member 1 has a little less fine detail than the
  fold's luma (one shot against the assembled or rebuilt groups), and falls 4 to 6 cells short. Both stacks then have
  7 usable tiles against 8 needed and are written unrestored.
- No other stack is near the limit: usable margins are +5 (g) to +108 (ladder). B7 is far below it in both arms.

**The system measurement moves with the tiles.** This was not asked for, but it shows in the pictures: the target
sigma, which the restoration measures from its tiles, moves from 0.70 to 0.53 px on the green scarab (21 usable tiles
against 37) and from 0.59 to 0.55 on the ladder. A smaller target is a stronger restoration. Not measured end to end
here.

### 2. The plan does not move with the gate (VERIFIED, `results/round5/plans-forced-gate.txt`)

B5 under windows-first three ways, with the restoration's plan logged:

| Gate | Fates (assembled / rebuilt / one shot) | Lateral-colour refinement | Plan |
| --- | --- | --- | --- |
| windows-first's own | 25 / 7 / 0 | +5.2 ppm | 7 tiles, 0 near clipping |
| forced assembled (`STREHL_PIXEL_SHIFT=remosaic-ungated`) | 27 / 5 / 0 | +5.2 ppm | the same 7 tiles, frames and verdicts |
| forced one shot (`STREHL_PIXEL_SHIFT=member1`, restoration asked for) | 0 / 0 / 32 | +453.3 ppm | the same 7 tiles, frames and verdicts |

The planner's confident cells are identical in all three (135 to 171 per planned tile). The one-shot arm exits 1 after
logging the plan, because a restoration asked for explicitly is an error when it cannot measure the system.

### 3. End to end on B5, B6 and case g

**Case g:** the windows-first master is byte-identical to round 3's (`433ac528...`). It has the same plan up to frame
order, and the same restoration. Round 3's end-to-end numbers for g stand unchanged:
- noise on flat tiles, 0.15-0.30 cycles/px, R / G / B: 0.427 / 0.497 / 0.416 of today;
- lateral colour in camera colour: red -1.3, blue -0.7 ppm, against today's -11.9 / +11.5.

**B5 and B6 (MEASURED, `results/round5/replicate-b5b6.txt`).** Under windows-first both are now unrestored, against
today's restored masters. The measure is the replicate, lane pair's instrument, the same as round 3's.

The controls come first:
- White noise planted on B6 reads as predicted: smooth tiles 1.117 / 1.272 / 1.501 / 2.045 against 1.119 / 1.269 /
  1.502 / 2.045. The cross power stays at 1.00 to 1.03.
- The [1 2 1] blur on both reads 0.856 / 0.467 / 0.180 against the squared transfer 0.783 / 0.424 / 0.135.
- The flat-ROI control (smooth tiles, 219) reads detail 1.008 and 0.979 where there is any shared detail.
- The tile classes are the same as round 3's (219 smooth, 66 lit texture, 656 subject; C/N in today's arm identical
  to round 3's).

Then windows-first over today, textured tiles (66), rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px,
median [95 %]:

| | Noise power | Detail amplitude | Detail over noise |
| --- | --- | --- | --- |
| **Round 5 (member-1 plan: unrestored)** | 0.502, 0.390, 0.276, 0.389 | **0.925 [0.918, 0.941], 0.835 [0.812, 0.887], 0.827 [0.764, 0.872]**, 0.746 | 1.84, 1.96, 2.52, 1.79 |
| Round 3 (today's plan: restored) | 0.569, 0.522, 0.394, 0.554 | 1.020 [1.009, 1.027], 1.059 [1.045, 1.063], 1.124 [1.100, 1.140], 1.368 | 1.84, 2.07, 2.70, 2.11 |

Without the restoration the 1 s stacks keep windows-first's lower noise (noise power 0.28 to 0.50 of today). They
lose 7 to 17 % of today's detail amplitude in the first three rings, which today's restoration adds. Detail over
noise is about today's times 1.8 to 2.5, a little below round 3's.

Lateral colour left in the master (`results/round5/lateral-*.txt`; the review's estimator, red / blue ppm). Camera
colour uses round 3's camera matrix per stack (`scripts/camfixed.py`), and today's masters reproduce round 3's numbers
to 0.1 ppm:

| Stack | Camera colour: today | Round 5 | Round 3 | Output colour: today | Round 5 | Round 3 |
| --- | --- | --- | --- | --- | --- | --- |
| B5 | -15.1 / +18.0 | **-2.2 / -2.1** | +4.9 / -0.3 | -32.8 / +44.5 | -72.4 / +3.5 | -52.5 / +5.1 |
| B6 | -11.0 / +18.3 | **-2.9 / +0.0** | +4.8 / +1.6 | -30.5 / +39.8 | -44.8 / +3.9 | -21.2 / +2.8 |

In camera colour windows-first stays better than today on both, and nearer zero than round 3. In the output colour red
is worse than today on both (round 3: B5 worse, B6 better), for the reasons round 3 gave.

**The picture (B5, same places as rounds 2 and 3):** `gate-windows/crops-r5/place-1-b5.png`, `place-2-b5.png`,
`overview-b5.png`. A = today restored, B = windows-first unrestored; native 400 px, one display transform. Looked at:
B is quieter and visibly softer in the scale texture. Each dot is less crisp, with no new artefact. This is the
restoration missing, not the gate.

### 4. The work windows-first adds over today's render, the planning pass gone

DERIVED from the code; walls are orientation only. Under load, today against windows-first with this round's device
work: g 45 / 30 s, B7 17 / 22, B5 28 / 23, B6 26 / 23, product 43 / 44, butterfly 87 / 92, ladder 69 / 73, scarab
68 / 73 s. CPU fold, product stack: 89 to 92 s today against 110 to 121 s windows-first (the CPU's member-1 gather).

| Piece | Where | Per | On the critical path? |
| --- | --- | --- | --- |
| Windows estimator (`pixel_shift_windows::measure`) | decoder thread, in the group check | group, every render (process cache only, not journaled) | only if decoding falls behind the fold |
| Witness again at the windows' offsets | decoder thread | group | as above |
| Members 2-4 decoded where today folds one shot | decoder threads | group that changes fate | as above; N11's rebuild then does not run for it |
| Preview with colour carry, and `capture_rgb` | preview fold; one CPU step at the preview's end | preview frames; once per render | the measurement is once per render, not per frame |
| Member 1 kept for a refused group (a 120 MB copy) | decoder thread | refused group (B5: 7 of 32; g: 0) | as above |
| Member-1 plan on the device: Malvar of member 1, four site gathers, green luma, tile maxima, two blurs and cell energies | device, its own submission before the frame's fold; the fold thread only records it | frame | device work proportional to a frame, beside a fold that gathers and decomposes 12 planes; no host stage |
| Member 1 uploaded into the probe's slot | PCIe, from the fold thread's queue | refused group | a 122 MB upload per refused frame |
| Read-back and record (2 x 235,224 cells and 888 tiles, 1.9 MB) | the pool | frame | no |
| A second energy store on the host | memory | 1.9 MB a frame (scarab: 342 MB) | no |
| CPU fold only: member 1 copied and gathered as a one-shot frame, then energies and maxima | the preparing threads | frame | about one extra one-shot gather per frame on the CPU fold |
| The fold's own depth analysis | not run under the arm (member 1's instead) | render | saves the same amount |
| Round 3's planning pass | **removed** | | |

Nothing is listed, sorted or uploaded per site per frame. The fold's thread has no new per-frame CPU stage; it records
one more submission and, for a refused group, queues one upload.

**Is the witness rerun still needed?** As built, yes. It supplies the gate's local-tile test and tile ratio at the
positions the fold assembles at; the pair test already reads the windows. On these eight stacks 490 of the 514 groups
the windows place keep the witness's integer offsets (g 19 of 20, B5 25 of 31, B6 24 of 32, product 45 of 52, the
ladder and scarab all). There the rerun differs from the first witness only in the members' gains. Skipping it there,
and judging the local test at the witness's gains, would save most reruns. That changes the gate, so it needs a
reviewer's yes; not done.

**Can the estimator share the fold's decode?** It already does. The group check decodes members 2-4 once
(`prepare_with`'s early decode), and the fold's assembly, the N11 rebuild or the demoted fold take those same
buffers; member 1 is the fold's own decode. No file is read for it. What it does not share is the next render: it is
cached per process, not in the group journal, so every render of a capture measures again. Journaling it beside the
witness (same key) would make the desktop's second render free of it; not built.

### 5. The timing script

`python experiments/frontier-impl-2026-12-10/gate-windows/scripts/timing.py <strehl.exe>`; `--repeats 3` is the
default. Updated for this arm:
- no planning pass;
- the fold trace now carries the member-1 plan's steps and splits the group checks into the windows estimator and the
  witness rerun;
- each pass's whole fold trace is recorded.

It runs the product stack and case g, GPU and CPU fold, off against windows-first, with one warm-up each and
alternating repeats. It holds the GPU lock and stops on any keyboard or mouse input or a running `Wow.exe`. About 40
minutes on a quiet machine (an upper estimate from this round's renders under load).

Quiet means:
- nobody at the keyboard or mouse for the whole run;
- `Wow.exe` not running;
- no other lane rendering or building (a build outside the GPU lock loads the host, and the load samples would show
  it);
- the machine on mains power.

Not run.

### Off is today (VERIFIED)

Today's arm with this round's code (A runs, `STREHL_RESTORE_PLAN_LOG=1`, GPU fold) writes round 3's masters on all
eight stacks:
- g `327e359d...`, B7 `03505c09...`, B5 `5b975253...`, B6 `4fda7045...`;
- product `8a3fde3a...` (also CPU fold), butterfly `3b5c42fe...`, ladder `cb15f642...`, scarab `7b7dcaf4...`.

Those A runs used the first build. The final build at defaults writes the same: product `8a3fde3a...` on the GPU
and CPU fold, butterfly `3b5c42fe...` (GPU).

### Tests and lint

- `cargo test --locked -p strehl-cli --lib -- optical_restore member_plan depth_guide fold_trace pixel_shift ca_refine
  colour_carry`: 74 passed, 7 ignored, exit 0, "Compiling strehl-cli" seen. New tests:
  `a_member_plan_refuses_on_member_1s_maxima` and `a_tile_maximum_reads_its_crop_and_nothing_else`. Removed with the
  planning pass: `a_windows_first_render_restores_on_todays_plan`.
- `cargo clippy --locked -p strehl-gpu --all-targets --no-deps -- -D warnings`: exit 0.
- `cargo clippy` on `strehl-cli`: the same earlier findings, none in a changed file.
- `rustfmt --check` on every changed module file: clean. `merge_cmd.rs` edited by hand, not swept.
- `scripts/check-defaults.py`: the new switch is declared; the script still fails on its earlier findings.
- The device's tests (`strehl-gpu` integration tests) were not run: they need the GPU, and every check of the new
  kernel ran end to end under `STREHL_MEMBER_PLAN_CHECK` instead.

### 6. The owner's choice on B5 and B6: three-way pictures

Same places as before (B5 places 1 and 2; B6 at place 1's origin). Native 320 px panels, one display transform per
picture (A's green 99.5th percentile to white, sRGB curve), letters only:
- `gate-windows/crops-r5/place-1-b5-abc.png`, `place-2-b5-abc.png`, `place-1-b6-abc.png`.

The panels:
- **A**: today's default render, restored.
- **B**: round 5, windows-first with the member-1 plan, one render; the restoration refuses these stacks.
- **C**: round 3, windows-first with today's plan borrowed by the planning pass, restored.

Masters (VERIFIED equal to the earlier renders): A `5b975253...` / `4fda7045...`; B `ddec7534...` / `bb75ee66...`;
C `5464cba4...` / `6d714b46...` (built from d44f5b314). `scripts/crops3.py`.

B5 and B6, against today: the replicate's textured tiles, rings 0.05-0.15 / 0.15-0.25 / 0.25-0.35 cycles/px. Render
time is **orientation only**: one GPU render each, back to back on this machine (B5 / B6), not a rule 51 timing.

| Arm | Detail amplitude | Noise power | Render time against today |
| --- | --- | --- | --- |
| A, today | 1 | 1 | 1 (25 s / 25 s) |
| B, round 5 | 0.93 / 0.84 / 0.83 | 0.50 / 0.39 / 0.28 | about 0.9 (24 s / 22 s) |
| C, round 3 | 1.02 / 1.06 / 1.12 | 0.57 / 0.52 / 0.39 | about 1.6 (39 s / 42 s) |

C's renders here took 1.6 times today's. That is less than two renders because the planning pass writes nothing and
the second pass reads a warm file cache.

**Who keeps the restoration under round 5.** Every stack that is not on the 8-tile edge keeps it:
- the product stack, the butterfly, the ladder, the green scarab and case g, with 5 to 108 usable tiles to spare;
- B7 is restored in neither arm.

Only the two 1 s rig captures whose plan today sits exactly at 8 tiles (B5 and B6) lose it.

**Would option (c), today's plan cached per capture, make C's extra cost one-time?** Yes, per capture and settings
(ARGUED): the planning pass would run on the first windows-first render of a capture, and later renders of that capture
would read the stored plan. It would have to run again whenever anything that today's plan reads changes: the gate's
journal, the alignment, the refinement or the restoration's settings.

### 7. The review's one fix: member 1's upload (VERIFIED)

The review of round 5 (1e8219640, merged) found a rule 51 defect. For a refused frame, `member_plan_submit` built the
upload with `to_vec` and a resize: about 120 MB copied serially on the thread that feeds the device.

Member 1 now goes up the way `stage` uploads a frame. It is written into its own persistently mapped upload buffer,
in parallel chunks on the pool (`upload_frames`), the tail zero-padded, then one device copy into the probe's slot. The
buffer is made on first use (one frame, 122 MB of host-visible memory) and dropped when the frame size changes. The
fold's thread waits only for that buffer's previous copy, as it does for the frame slots.

Proof, the fixed build against round 5 (`results/round5/upload-fix.txt`):
- B5 (7 refused frames take this path), case g and the product stack, GPU and CPU fold: masters `ddec7534...`,
  `433ac528...` and `dbbd6f27...` on both folds, and the logged plans equal to round 5's.
- The device's member-1 plan equals the CPU's on every frame (104).
- Off: product `8a3fde3a...` GPU and CPU, B5 `5b975253...`.
- `cargo clippy -p strehl-gpu --all-targets -D warnings` exit 0; `rustfmt --check` clean.

No switch changed, so `timing.py` is unchanged.

### Commits of this round

- 75a49f134: the member-1 plan, the device kernel, the check, the removal of the planning pass.
- this record, `scripts/plans5.py`, `scripts/camfixed.py`, `scripts/crops3.py`, `timing.py`, `results/round5/`,
  `crops-r5/`.

## Round 5, rule 51: where windows-first's seconds went, and the cuts

The root timed round 5 on an idle PC (`timing-root-2026-12-11.log`; build `3ef3d7d317b0`). The figures are means of
three alternating repeats with each arm's cache warm, as a second render of a capture finds it:

| Stack, fold | Off (A) | Windows-first (B) | Added |
| --- | --- | --- | --- |
| Product, GPU | 19.4 s | 25.5 s | +31 % |
| Product, CPU | 66.8 s | 86.6 s | +30 % |
| Case g, GPU | 14.5 s | 16.3 s | +12 % |
| Case g, CPU | 32.4 s | 40.8 s | +26 % |

My earlier "about 0.9 of today" came from single cold-cache renders under load. It was wrong for a warm cache, and the
warm cache is where the arm cost most.

### Where the seconds went (MEASURED, the root's fold traces; `scripts/trace-diff.py`, `results/round5/timing-root-trace.txt`)

All seconds below are B minus A: the preview pass, then the render pass.

**Product stack, GPU fold (+6.1 s wall).**
- In A every group's measurement comes from the group journal, so A spends 0 s on group checks. B measured every group
  again on every render. The windows' measurement was cached per process only, never journaled. That cost 80.6 s of
  decoder-thread CPU in the render pass (45 groups) and 7.0 s in the preview pass (7 groups):
  - the windows estimator: 52.8 s + 3.2 s;
  - the witness run again at the windows' offsets: 27.8 s + 3.9 s.
- The 16 decoder threads are the bottleneck of a GPU fold: in A the fold already waits 3.7 s for decodes. B's extra
  CPU on those threads became +3.3 s of waiting in the render pass and +0.6 s in the preview. The fold passes
  lengthened by 4.6 s and 1.1 s.
- The member-1 plan costs little on this fold: 0.28 s of submissions on the fold thread, 0.11 s of records on the
  pool, 0.77 s of member-1 copies on the decoders, and some device work inside the fold's own waits (about 0.9 s,
  fold submit and probe collect).

**Product stack, CPU fold (+19.8 s).** The CPU fold is bound by its preparing threads:
- the member-1 plan's CPU gather: 20.7 s of CPU, a full one-shot gather a frame;
- group checks: 13.8 s in the render pass and 3.5 s in the preview.

The fold passes lengthened by 14.2 s and 3.3 s.

**Case g, GPU fold (+1.8 s).** Group checks of 19.9 s and 3.9 s, mostly absorbed by idle decoders (A's decoders idle
12.0 s); the folds lengthened by 0.4 s and 0.9 s.

**Case g, CPU fold (+8.4 s).** Member-1 gather 7.5 s, group checks 5.3 s and 1.6 s; the folds lengthened by 5.2 s and
2.2 s.

### What is irreducible, and the cuts (one commit each; bytes kept)

| Piece | Irreducible? | Cut |
| --- | --- | --- |
| The windows estimator | On a capture's first render, yes: it is the arm's measurement | **Cut 2 (3e6f19e17):** journaled per group beside the witness's measurement (exact bits; key: the files, the noise model, the estimator's settings and the residual mode). A later render reads it and measures nothing |
| The witness run again at the windows' offsets | Needed: the gate's local-tile test reads it at the positions the fold assembles at; its pair shifts are replaced by the windows' | **Cut 1 (38676d043):** on the device when the group checks run there (`group_check::witness_at`, the same kernels, bit for bit; self-test and a new test), from about 0.6 s to about 0.1 s a group. **Cut 2** journals it with the estimator |
| The member-1 plan (device submissions; on the CPU fold a full gather a frame) | On a capture's first render, yes | **Cut 3 (640ada4b9):** the plan kept per capture in the render cache under the SHA-256 of everything it is a function of (each frame's member-1 archive hash, placement and lateral-colour transforms including this render's refinement, the domain, the resampler and the code version). Kept: tiles, frames, tile maxima and depth map, about 2.5 MB. A later render installs it and measures nothing |
| Members 2-4 decoded where today folds one shot | Yes: the assembly needs them (and N11's rebuild, which needs them too, is no longer run for those groups) | none |
| The preview with colour carry and the full-colour refinement measurement | Yes, while the refinement measures the colour the master is built from (round 3's review) | none |

Nothing is computed both in a planning step and in the fold any more; the planning pass went in round 5. Per member,
nothing is repeated that a group could do once: the estimator registers each member once over its windows.

**Journalled?** Before the cuts, today's witness measurements were journalled per group, but windows-first's were
not, so every render paid for them. Now the windows' measurement is journalled and the member-1 plan is kept, so a
later render of the same capture costs nothing extra for either.

### Bytes (VERIFIED, `results/round5/cuts-renders.txt`)

Windows-first masters equal round 5's on all eight stacks: cold cache, warm cache and CPU fold on the warm cache;
CPU fold on a cold cache on B5, g and the product stack. Every warm render read the kept plan and the journal (0
groups measured).

| Stack | Round 5 master | Cold (GPU) | Warm (GPU) | Warm (CPU) |
| --- | --- | --- | --- | --- |
| Case g | `433ac528...` | = | = | = (cold CPU =) |
| B7 | `65991461...` | = | = | = |
| B5 | `ddec7534...` | = | = | = (cold CPU =) |
| B6 | `bb75ee66...` | = | = | = |
| Product | `dbbd6f27...` | = | = | = (cold CPU =) |
| Butterfly | `128a5203...` | = | = | = |
| Ladder | `19c3ea3d...` | = | = | = |
| Green scarab | `964ea7c6...` | = | = | = |

Off: product `8a3fde3a...` (GPU and CPU), B5 `5b975253...`, scarab `7b7dcaf4...`.

Tests:
- `cargo test -p strehl-gpu --test group-check --test self-test -- --ignored`: 6 passed, under the GPU lock (new:
  `the_device_witness_at_given_offsets_is_the_cpus`).
- `cargo test -p strehl-cli --lib -- member_plan optical_restore depth_guide pixel_shift`: 70 passed, 7 ignored, exit
  0 (new: `a_journaled_windows_record_reads_back_bit_for_bit`, `a_kept_plan_reads_back_as_written`).
- Clippy on `strehl-gpu` clean. `rustfmt --check` clean on every changed module file; `merge_cmd.rs` edited by hand.

### What remains, and the expected overhead (DERIVED from the traces; a re-timing is owed)

- **A later render (warm cache, what the root's timing measured):** the group checks, the witness rerun and the
  member-1 plan are gone. What remains is the preview's colour carry and its one full-colour measurement, and
  members 2-4 decoded for groups that change fate. Expected within a few per cent of off on both folds; every warm
  render above measured no group and no member 1; B5's pair took 20 s cold and 13 s warm (orientation only).
- **A capture's first render (cold cache):** the windows estimator (52.8 s of decoder CPU on the product stack,
  1.2 s a group) and the member-1 measurement (the device's, or on the CPU fold a gather a frame). The witness rerun
  is on the device. On the GPU fold expect about a third of the old +6.1 s left, from the estimator. On the CPU fold
  most of the old +19.8 s remains: the gather and the estimator are the arm's first-render work.

A re-timing is worth running now. `timing.py` has a `--cold` mode for the first render, because the warm run alone
would hide what remains. Commands:
- `python experiments/frontier-impl-2026-12-10/gate-windows/scripts/timing.py <strehl.exe>`: warm caches, about 40
  minutes;
- `python experiments/frontier-impl-2026-12-10/gate-windows/scripts/timing.py <strehl.exe> --cold --out
  C:/strehl-scratch/impl/gate-windows/timing-cold`: fresh caches, about 40 minutes.

### After the three cuts: the root's re-timing, the rest of the account, cut 4

The root re-timed at `6de2f3202e15` (`timing-root-2026-12-12-after-cuts.log`), means of three:

| Stack, fold | Off (A) | Windows-first (B) | Added | Before the cuts |
| --- | --- | --- | --- | --- |
| Product, GPU | 19.4 s | 22.3 s | +15 % | +31 % |
| Product, CPU | 66.8 s | 73.9 s | +11 % | +30 % |
| Case g, GPU | 14.4 s | 13.9 s | -3 % | +12 % |
| Case g, CPU | 32.7 s | 36.3 s | +11 % | +26 % |

**What it measured: warm caches, every timed B render.** `timing.py` without `--cold` runs one warm-up render per arm
into that arm's cache and times the repeats on it. Every timed B log reads the journal and the kept plan, for example
product GPU B 0: "21 measurements reused, 0 measured", "109 reused, 0 measured", "the member-1 plan of this capture is
kept". So these are later-render figures; a cold run is still owed. The script now prints WARM or COLD at its start,
in every line and in every record, with what each render read from its cache (`cache_evidence`).

**The remaining seconds (MEASURED, the traces of this run; B minus A, preview pass then render pass):**
- **Product, GPU (+2.9 s).**
  - The preview pass costs no fold time. It still carries colour and makes the full-colour measurement once, on the
    writer thread (about 0.9 s outside the folds).
  - The render pass's fold took +2.0 s:
    - the fold submits waited +1.0 s on the device;
    - the fold waited +0.65 s more for decodes;
    - members 2-4 decoded +4.2 s of CPU, and the highlight companions +3.2 s.
  - Those are the groups the arm assembles (product: 36 against 30 today) and their companions: the work the
    feature exists to do.
- **Product, CPU (+7.1 s).**
  - The preview's fold took +2.8 s: twelve carried planes against four.
  - About 2 s went outside the folds (the preview's full-colour measurement, the restoration +0.26 s).
  - The render pass's fold took +2.35 s, from the same extra member decodes (+6.4 s CPU).
- **Case g, CPU (+3.6 s).** The preview's fold took +1.9 s, about 0.8 s went outside the folds, and the render pass's
  fold took +1.0 s.

So about two thirds of what remains is the windows-first preview: colour carry and its full-colour measurement
(round 3's decision, needed so the refinement measures the master's planes). The rest is the extra groups assembled.

**Irreducible or not:**
- The extra assembly (member decodes, companions, device fold) is the arm's purpose: irreducible.
- The preview is irreducible on a first render. On a later render its result, the refinement, is a pure function of
  what the render sees.

**Cut 4 (d0f51ddcb): the refinement kept per capture; a later render runs no preview.** Under windows-first the
refinement the preview decides is kept in the render cache, every float as its bits (`ca-refinements/<key>.json`). The
key is the SHA-256 of:
- the running binary;
- its arguments, without output paths;
- every `STREHL_*` variable, without paths or log switches;
- every RAW archive's SHA-256;
- every frame's placement.

A later render installs it and runs no preview, as `--reuse-ca-from` does. With no preview to predict the reference
crops, the kept member-1 plan names them exactly (`predict_plan`), so they are captured during the fold, not gathered
again. Today's path is untouched.

Build at the committed head: `strehl 0.1.0-alpha.6 (d6ed575e2764)`, no `-dirty`, built after the commit.

**Bytes (VERIFIED, `results/round5/cut4-renders.txt`).** On all eight stacks the windows-first masters equal round
5's: GPU fold cold, GPU fold warm, and CPU fold on that cache. On B5, g and the product stack the CPU fold also matches
cold and then warm on its own cache.
- Every GPU warm render and every CPU warm render on its own cache logged "KEPT ... no preview pass" and the kept plan.
- The GPU warm renders gathered no reference frame again.
- The refinement's key includes `STREHL_GPU_FOLD`, so a GPU-made refinement is not read by a CPU render, and the
  reverse: a miss, never a wrong hit.

Off is today's: product `8a3fde3a...` on GPU and CPU, B5 `5b975253...`, scarab `7b7dcaf4...`.

**Expected (DERIVED from this run's traces, not timed):**
- **Warm** (a later render): B runs no preview, while A still does. The extra assembly stays (product about +2 s GPU
  and +2.4 s CPU in the render pass; g about +1 s CPU). Expect product GPU and both folds of g at or below off, and
  product CPU within about 2 s of off.
- **Cold** (a capture's first render) includes everything:
  - the windows estimator (53 s of decoder CPU on the product stack);
  - the member-1 measurement;
  - the preview with carry;
  - the extra assembly.

  From the first timing's traces, less the witness rerun now on the device: product roughly +4 s GPU and +15 to 20 s
  CPU.

Both re-timings are worth running after the rig lane, on the binary built at this head:
- `python experiments/frontier-impl-2026-12-10/gate-windows/scripts/timing.py C:\strehl-scratch\impl\wt\gate-windows\target\release\strehl.exe`
  (warm, about 35 minutes);
- `python experiments/frontier-impl-2026-12-10/gate-windows/scripts/timing.py C:\strehl-scratch\impl\wt\gate-windows\target\release\strehl.exe --cold --out C:/strehl-scratch/impl/gate-windows/timing-cold`
  (cold, about 40 minutes).

### The rule 51 timing after cut 4 (the root, 05:35-06:17, idle PC, `strehl 0.1.0-alpha.6 (4e3a77f19a49)`)

Logs: `timing-root-2026-12-12-cut4-warm.log` and `...-cut4-cold.log`; per-step traces by `scripts/trace-diff.py`
(`results/round5/cut4-traces.txt`). Means of three, A = off, B = windows-first:

| Stack, fold | Warm: A | Warm: B | Cold: A | Cold: B |
| --- | --- | --- | --- | --- |
| Product, GPU | 19.9 s | **16.5 s** | 39.8 s | 41.5 s (+4 %) |
| Product, CPU | 68.0 s | **64.7 s** | 89.6 s | 106.0 s (+18 %) |
| Case g, GPU | 14.5 s | **10.5 s** | 26.2 s | **22.2 s** (-15 %) |
| Case g, CPU | 33.4 s | **29.2 s** | 45.3 s | 50.3 s (+11 %) |

During the warm run another lane's host tests ran in the first minutes. One repeat of product GPU A took 21.0 s
against 19.3 s; the other arms agree within 2 %.

**Why B beats A on a later render (MEASURED, the traces).**
- B runs no preview pass: the refinement is kept (cut 4). A runs its preview on every render; the preview's fold alone
  is 2.0 s (product GPU), 4.5 s (product CPU), 1.7 s (g GPU) and 2.5 s (g CPU), before its decodes and its measurement.
- B's render pass costs a little more on the product stack: its fold +2.0 s GPU and +2.6 s CPU, from the extra groups
  it assembles (members 2-4 decoded: +9.2 s of decoder CPU).
- On g, B's render pass is cheaper: members 2-4 cost 10 s less decoder CPU, because today's gate refuses 9 of g's
  groups and N11 rebuilds them, while windows-first assembles all 20 and rebuilds none.

**Why B beats A on g's first render.** That is the same rebuild saving: 28 s less decoder CPU on members 2-4 and 7.8 s
less highlight planning (refused highlight groups rebuilt today). It outweighs the windows estimator (14.5 + 3.1 s)
and the witness rerun (2.8 + 0.3 s). The fold waited 3.2 s less for decodes. The preview still runs on a first render.

**Could off have the same later-render saving without changing its bytes?** Yes, as a separate item, not built.
Today's refinement is also a pure function of the binary, its arguments, its settings, the files and the alignment.
Kept under the same key, a later render of off would skip its preview and install the identical refinement, as
`--reuse-ca-from` already does. Off has no member-1 plan to name the reference crops, so it would gather them again
after the fold (about 1 to 3 s) unless today's restoration plan were kept as well, which the same key covers.

**What a first render still pays (MEASURED, cold traces; B minus A), and why each is irreducible.**

| Piece | Thread | Product GPU | Product CPU | g GPU | g CPU | Why it stays |
| --- | --- | --- | --- | --- | --- | --- |
| Windows estimator | decoder threads | 50.7 + 5.0 s CPU | 14.3 + 2.4 s | 14.5 + 3.1 s | 3.6 + 1.1 s | It is the arm's measurement. It has no device version and is journalled after the first render. On the GPU fold most of it is offset by the N11 rebuilds it avoids (product: members 2-4 decode, less checks, 106 s in A against 57 s in B) |
| Witness at the windows' offsets | device (GPU fold), decoder (CPU fold) | 7.1 + 0.6 s (device, waited on by decoders) | 2.5 + 0.5 s | 2.8 + 0.3 s | 0.9 + 0.4 s | The gate's local-tile test at the positions the fold assembles at |
| Member-1 plan | device and pool (GPU fold); preparing threads (CPU fold) | 0.8 s decoder (refused groups' copies), 0.2 s fold thread, 0.3 s pool | **22.6 s** (a one-shot gather a frame) | 0.03 s | **8.3 s** | Gate-invariance needs member 1 gathered as the fold gathers. On the CPU fold that is one more gather a frame; the device does it on the GPU fold. No cheaper estimate keeps the plan's bits |
| Preview with colour carry, and its full-colour measurement | the preview's fold; one step at its end | fold -0.2 s | fold +2.8 s | fold -0.7 s | fold +1.6 s | The refinement measures the colour the master is built from (round 3's review); kept after the first render |
| More groups assembled (member decodes, companions, device fold) | decoders, device | offset by fewer rebuilds | +14.4 s decode | -28 s (fewer rebuilds) | -9 s | The arm's purpose |

So the first render's cost is the arm's own measurement. On the GPU fold it is +4 % on the product stack and -15 % on
g. On the CPU fold it is +11 % to +18 %, mostly the member-1 gather and the estimator.

One move would take the estimator off the first render too, not built. `strehl follow` (the desktop's capture-time
stacking) already measures and journals each group's witness during capture. Under windows-first it could also measure
and journal the windows, so that the first render reads them.

### The four caches: keys, where they live, what invalidates them (VERIFIED by tests, b3c5ba764)

A stale cache that changed a picture would be this lane's worst failure. Each cache is keyed on everything it is a
function of, including the running binary's SHA-256 (`pixel_shift_cmd::build_identity`, b3c5ba764). A new build, even
of the same code, measures afresh. Every miss costs only time.

| Cache | Key | Where | Invalidated by | Test |
| --- | --- | --- | --- | --- |
| Windows' measurement per group | the group journal's key (the four members' archive SHA-256, the noise model's identity) plus its identity: the estimator's settings, the residual mode, the build; the versions `GROUP_CHECK_VERSION` 4 and `WINDOWS_JOURNAL_VERSION` 2 | `<cache>/groups/<capture>-<hash>.windows.jsonl`, one line a group | a retaken or changed member file; another ISO or noise model; another residual mode or estimator setting; a new build; a version bump; a cleared cache | `a_windows_record_is_read_only_under_its_own_key_and_identity`: a retaken member, another noise model, residual mode, settings and build each miss; the record survives a new process |
| Member-1 plan | SHA-256 of the store's version 1, the build, the domain, resampler, tile, margin, cell, blurs, this render's refinement, `STREHL_FRAME_PARITY`, and per frame its member-1 archive's SHA-256, its placement (after `STREHL_REFINE_FRAMES`) and its lateral-colour profile | `<cache>/member-plans/<key>.bin` (tiles, maxima, depth map, about 2.5 MB) | a retaken RAW; another alignment; another refinement or profile; another crop, resampler or parity; a new build; a version bump; a cleared cache. Not kept under `STREHL_SELF_FLAT` or in the preview | `the_member_plan_key_moves_with_each_input`: a retaken member, a moved placement, another refinement, another build and a frame fewer each give another key |
| Refinement | SHA-256 of the store's version 1, the build, the arguments (output paths left out), every `STREHL_*` variable but six that only name paths or logging, every RAW archive's SHA-256, every frame's placement | `<cache>/ca-refinements/<key>.json` | a new build; any changed argument or setting (including `STREHL_GPU_FOLD`, so a GPU-made refinement is not read by a CPU render); a retaken RAW; another alignment; a cleared cache | `the_refinement_key_moves_with_each_input_and_not_with_paths`: a retaken RAW, a changed setting, an added argument, a moved placement, no alignment and another build each give another key; another output path, cache location or non-`STREHL_` variable does not |
| Per process: `offsets::windowed` | the measurement key (files and noise model) | memory | the process's end | (process lifetime only) |

With the build-keyed caches (`strehl 0.1.0-alpha.6 (b3c5ba764a34)`), B5 rendered cold and then warm on one cache
gives round 5's `ddec7534...` both times, and the warm render read all three caches (no preview, the kept plan, 64
journal records reused, 0 measured).

Not this lane's caches: today's witness journal and N11's fields (versioned, not build-keyed: by their own design),
and the warp-map sidecars.

### What flipping windows-first to the default would involve (not done)

1. **The engine:** `OffsetsMode::from_env` takes an unset `STREHL_PIXEL_SHIFT_OFFSETS` as `WindowsFirst`, with
   `witness` the explicit way back (`pixel-shift-offsets.rs`). Its doc and `the_switch_parses_and_defaults_to_witness`
   change.
2. **`scripts/check-defaults.py`:** declare `STREHL_PIXEL_SHIFT_OFFSETS`, which is undeclared today, with its new
   default and evidence. `STREHL_CA_PREVIEW_MEASURE`'s default becomes `band`. The other round 5 switches stay as
   diagnostics.
3. **Pictures change on every four-shot stack.** Re-baseline the masters this lane and others cite as today's:

   | Stack | Today | Windows-first |
   | --- | --- | --- |
   | Product | `8a3fde3a` | `dbbd6f27` |
   | Butterfly | `3b5c42fe` | `128a5203` |
   | Green scarab | `7b7dcaf4` | `964ea7c6` |
   | Ladder | `cb15f642` | `19c3ea3d` |
   | B5 | `5b975253` | `ddec7534` |
   | B6 | `4fda7045` | `bb75ee66` |
   | Case g | `327e359d` | `433ac528` |
   | B7 | `03505c09` | `65991461` |

   Re-baseline also any acceptance or freeze another lane holds on four-shot masters. The byte-freeze registry
   (`crates/strehl-cli/tests/byte-freezes.tsv`) has no four-shot row; run `tests/byte-freeze.rs` to confirm it is
   unaffected.
4. **The owner's choice on B5 and B6** (the restoration's 8-tile edge, item 6): with the default they are written
   unrestored.
5. **Tests to run:**
   - `strehl-cli` and `strehl-ui` in full (the Checks summary's counts change: fewer refused or rebuilt);
   - the GPU tests (`group-check`, `self-test`, `fold`);
   - `byte-freeze` and `check-defaults.py`;
   - one rule 51 timing, warm and cold, on the build that flips it.
6. **The desktop:**
   - Its render environment sets no `STREHL_PIXEL_SHIFT_OFFSETS`, so it takes the default with nothing else changed.
   - The first render after the install measures afresh (the caches are build-keyed).
   - The follower journals witnesses only, so the first render of a new capture pays the estimator. Teaching the
     follower to journal the windows is the follow-up.
7. **Records:** the milestone ledger's row, the README of the frontier round, the engineering ledger's rule 51 note
   with the timings above, and `docs/ARCHITECTURE.md`'s description of the gate.

### Answers to the fourth review (01ce1c27d, merged)

Builds: stock = `strehl 0.1.0-alpha.6 (96d61f36876a)` (the head with b3c5ba764's build keys and 96d61f368's temporary
names). Results: `results/round5/pass4-answers.txt`.

**1. The review's stale picture is closed (MEASURED).** Case g (day 2). `varP` is stock with the plan's confidence
threshold raised from 5 to 9, the review's variant. `varW` is stock with every windows position moved by +0.001
photosite in x: an estimator change with no version bump.

| Render | Cache | Master |
| --- | --- | --- |
| stock | fresh (writes all three caches) | `433ac528` |
| varP | **stock's cache** | **`0fcceea8`** |
| varP | fresh | `0fcceea8` (the review's cold variant) |
| stock again | its own cache | `433ac528` |
| stock | fresh | `433ac528` |
| varW | **stock's cache** | **`1e7b3558`**; the journal's windows records missed: "12 reused, 4 measured and kept", then "28 reused, 16 measured and kept" (the witness records were reused, the windows records measured again) |
| varW | fresh | `1e7b3558` |

Each variant on stock's cache gives its own cold master, not stock's. The review's run at 4e3a77f19 gave `433ac528`
there, before the build was in the keys.

A trap on the way, recorded because it touched the main checkout. My first variant script (PowerShell) edited files
by a relative path through .NET, which resolves against the process's directory: the main checkout, not the
worktree. Two consequences:
- The first `varW` build was stock code. Its two renders are not used, and both gave `433ac528`: a variant that
  did not vary.
- The two stray edits in the main checkout were undone at once with `git checkout -- <two files>`, so the main
  checkout is as it was.

The variants were then made by absolute path in the worktree.

**What "the binary" is.** The build identity is the SHA-256 of `std::env::current_exe()`, read once per process at the
first cache access. Every way the engine runs is a process of its own:
- as `strehl.exe`;
- from the desktop: `strehl-ui/src/engine.rs` starts either the configured `strehl.exe` or the desktop's own
  executable with `--engine-worker`, which calls `strehl_cli::run_from` in that child process.

The desktop's in-process calls into `strehl_cli` (survey, stillness traces, the session spec, `four_shot_planes`)
never touch these caches. So the hashed file is the one whose code is running. In the bundled case that is the
desktop executable, so any change to it, the engine included, misses: conservative. Two limits:
- A test binary that renders keys on itself, which is right.
- One case is ARGUED, not tested. If the executable file were replaced on disk while a process ran and before its
  first cache access, the process would hash the new file. Windows refuses to overwrite a running executable, and
  the desktop installs by replacing files when no render runs.

**2. Two writers of one store (96d61f368).** Each write of the kept plan and the kept refinement goes through its own
temporary file, `<store>.<process id>-<count>.tmp`, beside the store, renamed over it, and removed if the write fails.
Test `each_store_write_has_its_own_temporary_file`. The journal's appended lines stay as the review found them: a
fused line is skipped and measured again, never misread.

**3. Device loss (MEASURED; `STREHL_GPU_LOSE_AT`, `STREHL_GPU_LOST` at its default `retry`).** The hook destroys the
process's shared device, the one the group checks and the witness at the windows' offsets run on. Cold caches.
Masters, and every group's verdict, reason, witness summary and member positions, against the CPU path
(`STREHL_GROUP_CHECK_DEVICE=off`):

| Stack | Loss | What it hit | Master | Verdicts and witnesses |
| --- | --- | --- | --- | --- |
| g | before the first fold (`=0`) | before any check; the pass ran again on a fresh device | `433ac528` | equal |
| g | a fold's frame 8 (also `=3`) | 0.9 s into the pass, before a witness finished; the pass ran again | `433ac528` | equal |
| g | the main fold's frame 14 | **during the witnesses**: "group check : the witness at the windows' offsets, and every later check, on the CPU (GPU device lost ...)"; the pass then ran again | `433ac528` | equal |
| B5 | `=0` | as g | `ddec7534` | equal |
| B5 | the first fold's frame 3 (the preview) | the pass ran again | `ddec7534` | equal |
| B5 | the main fold's frame 12 | **during the group checks**: "group check : on the CPU (group check wait: WrongSubmissionIndex ...)", 23 measured on the device and the rest on the CPU | `ddec7534` | equal |

The hook does reach the witness: a loss during it falls back to the CPU for every later check, and the picture and
every verdict equal the CPU path's.

**4. Off measures, on every render, what it could keep (a separate item; not built).** Off runs its lateral-colour
preview pass and its in-fold depth measurement again on every render of a capture. From the warm timing above
(MEASURED, the root's traces), off's preview fold alone costs:
- 2.0 s on the product stack's GPU fold;
- 4.5 s on its CPU fold;
- 1.7 s on g's GPU fold;
- 2.5 s on g's CPU fold.

Its decodes and its measurement come on top. Windows-first's whole warm saving against off (3.4, 3.3, 4.0 and 4.2 s)
bounds what off could save, and on g part of it is the rebuilds windows-first avoids. Off's refinement depends only on
the same inputs as windows-first's: the binary, its arguments and settings, the RAWs and the alignment. Kept under the
same key, a later render of off would install the identical refinement and skip the preview, bytes unchanged.
Today's restoration plan (its depth measurement and near-clip test) is a function of off's own fold and could be kept
under the same key with the refinement folded in. Not this lane's work.

**Bytes after these fixes (VERIFIED, `results/round5/pass4-sweep.txt`).** Build `96d61f36876a`, the code of every
later commit. All eight stacks give round 5's windows-first masters in four runs each: GPU fold cold and warm, and CPU
fold cold and warm. Off gives today's: product `8a3fde3a...` on GPU and CPU, B5 `5b975253...`, scarab `7b7dcaf4...`.

One render failed: the scarab's off render stopped decoding `frame-000813.ARW.straw` ("Archive chunk at 11789974 is
damaged"). The file is unchanged since 2026-12-02, and the same file decoded in the scarab's five other renders of this
sweep, the rerun included. The rerun gave the right master. UNVERIFIED: a transient read under load on D:, which is 98 % full; it is not
this lane's code, which never writes the capture.

## Fifth review (41591919c, merged): the build identity at start, candidate 3, the flip

The review's verdict was: fit for a default after one line, plus the owner's yes. The one line: when the exe was
replaced while a render ran (the running file renamed away, another build copied in), the picture was stale. The build
identity was hashed at the first cache access, not at the start.

### 1. The identity at start (25ad59334, then 445220b45)

- **25ad59334** made `run_from` call `build_identity()` first, under windows-first. Both the CLI and the desktop's
  `--engine-worker` enter `run_from`: `strehl-ui/src/engine.rs` `run_worker()` calls `strehl_cli::run_from`.
  - Its test (`tests/build-identity-at-start.rs`, its own process) failed without the call (exit 101) and passed with
    it. VERIFIED.
- **445220b45** took the review's other suggestion, which closes the window entirely. `run_from` opens the running
  binary first and keeps the handle; `build_identity()` hashes through that handle when a cache first needs it.
  - A file renamed away and replaced is still the handle's file, so no window is left.
  - No hash at start. Once windows-first is the default, 25ad59334 would have hashed 32 to 63 MB in every engine
    process, including the desktop's develop and export calls. Now only a render that keys a cache pays.
  - Tests:
    - the engine opens its binary at start (fails without the call: exit 101, VERIFIED);
    - `a_handle_opened_before_a_swap_hashes_the_file_it_opened`: rename and replace a file; the handle reads the first
      content and a path read the new.
  - **The reviewer's case end to end** (VERIFIED, `scripts/swap.py`, `results/round5/pass5-swap.txt`):
    - Setup: build `39273e8e5105` (`b746ceda...`) rendered case g under windows-first into a fresh cache. 1.5 s in,
      the running file was renamed away and the merge build `ead6b5f953e6` (`4af47567...`) was copied to its path.
    - The cache's windows records carry `b746ceda...`, the code that ran, not the build copied in. Before the fix they
      carried the copied build's hash.
    - The copied build, rendered next on that cache, did not take the first's caches. It ran the preview again
      ("PREVIEW pass", no "KEPT") and measured the windows again. It reused only the witness records, which are not
      build-keyed.
    - Both masters are `433ac528`.
    - The two builds make the same picture, so this run shows the keys, not a picture change.
    - The lint commit after it (2d96e68da) changes no code that runs.

**Lint (2d96e68da).** Clippy found one problem in 25ad59334: `run_from`'s `# Safety` doc had come apart from the
function, because `build_identity_pinned` was inserted between them. The commit fixes that, and the lane's other own
clippy and rustfmt findings (type names, `as_chunks`, hand-formatted hunks). What `clippy -D warnings` and
`fmt --check` still report on `strehl-cli` belongs to other work; I checked it with `git blame` line by line.
`strehl-gpu` is clean.

### 2. Candidate 3 merged (ead6b5f95: `impl/integration` at 91344ff1d)

**No textual conflicts.** `optical-restore.rs` auto-merged: restore-gear's probe, blend and stored-when-short paths
sit beside this lane's member-1 plan, plan prediction and hot-tile refusal. I settled three questions by reading the
code; none needed an edit:

- **The kept refinement and the cutoff store.** The kept CA refinement does not depend on the stored cutoffs. The
  restoration never runs in the lateral-colour preview (`activate_if_requested` returns `None` there), so the
  refinement key need not carry `optical-cutoffs.json`.
- **The kept plan and the cutoff.** The kept member-1 plan is the tile plan only. The cutoff is chosen after it, from
  the usable tiles, and the store is read live on every render.
- **The short rule's count.** Under windows-first, the usable count that the short rule reads comes after member 1's
  hot refusal. The eight-tile rule read the same count.

**Masters (VERIFIED, `results/round5/pass5-merge-sweep.txt`, build `ead6b5f953e6`).** The sweep ran 54 renders through
`render.py`. I added two arm words for it: `CACHE=` (a kept cache: cold, then warm) and `STORE_IN=` (a seeded store).

| Stack | Off (the default), GPU and CPU | Windows-first, empty store: GPU and CPU, cold and warm | Windows-first, seeded store: the same four |
| --- | --- | --- | --- |
| Product | `8a3fde3a` = candidate | `dbbd6f27` = round 5 | |
| Butterfly | `3b5c42fe` = candidate | `128a5203` = round 5 | |
| Green scarab | `7b7dcaf4` = candidate | `964ea7c6` = round 5 | |
| Ladder | | `19c3ea3d` = round 5 | |
| Case g | | `433ac528` = round 5 | |
| B7 | seeded `a13e6baf` = candidate | `65991461` = round 5 | **`58876af3`** |
| B5 | seeded `5b975253` (GPU) | `ddec7534` = round 5 | **`0be77f7a`** |
| B6 | seeded `4fda7045` (GPU) | `bb75ee66` = round 5 | **`08dde7c0`** |

The seeded store is `restore-gear/results/round5/store-product-screened.json`, the product stack's screened fit. Each
cell holds one hash across all of its renders.

**B5 and B6 under the combination.**
- Windows-first leaves each with 7 usable in-focus tiles: member 1's plan has 7, none near clipping. Off measures 8.
- With an empty store, no stored fit can stand in. They are written unrestored, as in round 5 (`ddec7534`,
  `bb75ee66`), and the report says why.
- With the seeded store, both are restored on the product's stored fit (G 0.464 cycles/px, focus 56270 against their
  56360), with a blend transfer of 1: `0be77f7a` and `08dde7c0`, cold equal to warm on both folds.
- Off measures its own 8 tiles, so the store changes nothing off.
- So the 8-tile edge no longer leaves them unrestored once the lens set-up has a stored fit. They are restored the way
  the owner chose for short stacks.

B7: with the seeded store, windows-first has 2 usable tiles (5 hot) and off has 1 (6 hot). Both take the same stored
fit.

### 3. The flip (this commit; nobody merges it until the owner says yes)

**What changes.**
- **The engine default.** `STREHL_PIXEL_SHIFT_OFFSETS` unset or empty means `windows-first`, and `witness` is the off
  value: the gate of before (`pixel-shift-offsets.rs` `OffsetsMode::parse`/`from_env`; `#[default]` moves to
  `WindowsFirst`). `windows` is unchanged.
- **Four-shot renders only: `pixel_shift_cmd::windows_first_in_force()`.** It reports the mode on a render that
  assembles four-shot groups (`STREHL_PIXEL_SHIFT=remosaic`). The three things windows-first adds outside the gate now
  ask it:
  - the member-1 plan;
  - the kept refinement;
  - the preview's `band` measurement.

  Before the flip they asked the mode alone. The difference was harmless while windows-first was an arm. As the
  default, a single-shot render would have kept a lateral-colour refinement between renders, and with an explicit
  `STREHL_CARRY_RGB=on` its preview would have measured `band`. The gate itself reads the mode only inside four-shot
  assembly.
- **`scripts/check-defaults.py`.** `STREHL_PIXEL_SHIFT_OFFSETS` is declared as `quality` with default `windows-first`.
  It was undeclared before. `STREHL_CA_PREVIEW_MEASURE`'s stated default follows.
- **`docs/ARCHITECTURE.md`.** The paragraph "Each four-shot group is measured from its own windows first".
- **Tests.** `the_switch_parses_and_defaults_to_windows_first` replaces `..._defaults_to_witness`. It checks unset,
  empty and `windows-first` against `witness`, and `OffsetsMode::default()`. New, in its own process:
  `tests/windows-first-default.rs`, the default and its four-shot scope. It covers ten combinations of
  `STREHL_PIXEL_SHIFT` and the switch; only `remosaic`/`remosaic-ungated` with the switch unset, empty or
  `windows-first` is in force. No other test read the old default: before the commit, the lib tests at this tree
  gave 633 passed, the same 13 private-corpus failures and 30 ignored, as at the parent.
- **Known flake, not this lane's.** `strehl-gpu`'s ignored `group-check-faults` tests share the global idle-release
  setting. Run in parallel, one test's 60 s setting can override another's 300 ms: at the parent, 1 or 2 of the 3
  failed in parallel, and all 3 passed with `--test-threads=1`.

**The re-baselined masters.** These are the defaults after the flip: step 2's windows-first masters, MEASURED on the
parent's code with the value set (GPU and CPU fold, cold and warm cache, `results/round5/pass5-merge-sweep.txt`).
| Stack | Before the flip (now `witness`) | The default after it |
| --- | --- | --- |
| Product | `8a3fde3a` | `dbbd6f27` |
| Butterfly | `3b5c42fe` | `128a5203` |
| Green scarab | `7b7dcaf4` | `964ea7c6` |
| Ladder | `cb15f642` | `19c3ea3d` |
| Case g | `327e359d` | `433ac528` |
| B7, empty store / seeded | `03505c09` / `a13e6baf` | `65991461` / `58876af3` |
| B5, empty store / seeded | `5b975253` / `5b975253` | `ddec7534` / `0be77f7a` |
| B6, empty store / seeded | `4fda7045` / `4fda7045` | `bb75ee66` / `08dde7c0` |

**Byte freezes.** The registry (`crates/strehl-cli/tests/byte-freezes.tsv`) has no four-shot row, so nothing there is
re-baselined. `tests/byte-freeze.rs` still runs in the test counts below. Its corpora are single-shot, which the flip
does not touch.

**Not yet checked when this was committed (UNVERIFIED here; to report from this commit's own build).** I expect:
- the switch unset to give the right-hand column;
- `witness` to give the left-hand column (step 2's off masters: product, butterfly, scarab and seeded B7 on both
  folds; seeded B5 and B6 on the GPU).

The commit has to come before the build so that the build's stamp is this commit. So these results go to the root
with the hand-back.

**Still open, as before.**
- The owner's yes.
- The follower journaling the windows: a capture's first render still pays the windows estimator.
- On the CPU fold the first render is 11 to 18 % slower (the root's timing). The review put this question to the
  owner.

### 4. For the owner: B5 and B6 as shipped, against round 3 (after the flip)

The review found that, with a seeded store, the shipped combination lifts more detail than round 3 at slightly more
noise. These are the pictures it asked for.
- `gate-windows/crops-r6/place-1-b5-abc.png` and `place-1-b6-abc.png`.
- Place 1: origin x 7456, y 2544, 320 px native.
- One display transform per picture: A's green 99.5th percentile to white (0.1274), then the sRGB curve
  (`scripts/crops3.py`).

The three panels:
- **A**: today's installed render (`witness`, seeded store), `5b975253` / `4fda7045`.
- **B**: round 3's restored render, built again from d44f5b314: `5464cba4` / `6d714b46`, equal to the recorded ones.
- **C**: the shipped combination (unset, seeded store), `0be77f7a` / `08dde7c0`.

Renders are in `results/round5/pass6-renders.txt` (`scripts/pics6.sh`).

**Noise and detail over A** (MEASURED, `scripts/place-figures.py`, `results/round5/pass6-place-figures.txt`). The
instrument is the replicate across B5 and B6, so each arm gives one line for the place. Rings are 0.05-0.15 /
0.15-0.25 / 0.25-0.35 / 0.35-0.50 cycles/px.
- **Flat ROI first** (219 smooth tiles): B and C both read noise 0.45 / 0.45 / 0.45 / 0.66 and detail 1.01 / 1.04-1.05,
  with no shared detail above 0.25. The flat tiles show no detail gain.
- **B, round 3, at the place** (4 overlapping tiles): noise 0.58 / 0.35 / 0.24 / 0.32, detail 1.03 / 1.07 / 1.14 /
  1.40. Over a blind unsharp mask of the unrestored windows-first render matched in ring-3 noise: 1.01 / 0.93 / 0.96 /
  1.32.
- **C, shipped, at the place:** noise 0.67 / 0.43 / 0.34 / 0.47, detail 1.14 / 1.23 / 1.37 / 1.88. Over the matched
  mask: 1.06 / 0.92 / 0.96 / 1.45.

What the figures show:
- C lifts detail more than B at this place, at more noise; both stay below today's.
- At matched noise, C's middle-ring lift is what a blind unsharp mask of the same render gives (0.92-0.96). Only the
  finest ring is above it.
- The instrument counts a restoration halo as detail, and four overlapping tiles are a small sample.
