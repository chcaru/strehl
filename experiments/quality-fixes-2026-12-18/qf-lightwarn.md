# Lane qf-lightwarn (2026-12-20 and 21): a warning when the light changed during a capture

> **Status, 2026-12-22: closed, ready for the next candidate.** Reviewed twice, FIT WITH CHANGES both
> times ([reviews/qf-lightwarn.md](reviews/qf-lightwarn.md)); the changes are made (sections 13 and 14),
> and the last round has not been reviewed. The code is on branch `impl/qf-lightwarn`, not on main. Not
> tried on the rig. In this folder are 11 of the 19 screenshots: of the `pw-*.png` that section 12 cites
> by pattern, the six named in section 13. The other eight are on the lane's branch.
> **Later findings, 2026-12-22:** the review corrects two counts of section 4: the early captures are six,
> of 11-18 to 11-29, and "each is a real change" holds for 27 of the 30.

Branch `impl/qf-lightwarn` from main of 2026-12-20 (343247a60), worktree
`C:\strehl-scratch\impl\wt\qf-lightwarn`. Code commits 01db3e577 (the measure, the checker, the words),
107bb4bf9 (the Checks' "Light steady" row reads the checker) and 0121d32eb (that row never calls a light
steady that was not compared, and carries no green mark). A warning only: no pixel, fold, gather, assembly
or merge code changes. Scripts and tables beside this record in [qf-lightwarn/](qf-lightwarn/).

Labels: MEASURED (run and read here), VERIFIED (read in code or output), DERIVED (follows from measured
facts), ARGUED, UNVERIFIED.

Build: `cargo build --locked --release --jobs 6 -p strehl-cli -p strehl-ui --bins --example
lightwarn-read`, `CARGO_INCREMENTAL=0`, NASM on the path (Compiling strehl-cli and strehl-ui seen).
The final build, from 0121d32eb: `strehl.exe` sha256 73e5451a7193..., `strehl-ui.exe` 58405588aa54...,
`lightwarn-read.exe` 2e5e24429ea4... (copies in `C:\strehl-scratch\impl\qf-lightwarn\builds\lw`). Every
run in sections 3, 5, 6 and 8 and the tests of section 7 are on this source. The scan of section 4 ran on an earlier
reader (cf06a4cb...); the final reader gives the same numbers and words on the five published captures,
night 11, the ladder and rig session 1 (every field equal, `tables/final-compare.txt`). Candidate 22 for comparison:
`C:\strehl-scratch\impl\integration\c22b\package` (`strehl-cli.exe` e7049bc23f28..., `Strehl.exe`
79af90e00f27...).

The PC lost power at about 19:14 on 2026-12-20, with one render of six done and the rest waiting. The
committed files were read back whole (no empty or zero-filled file, every PNG ends in its end chunk, every
table parses). All locked runs were then repeated on the final build on 2026-12-21; no result here spans
the cut.

**Section 13 (the round after the independent review) changes the words and three rules. Where it differs from
sections 1 to 11, section 13 holds. Section 14 (the last round) changes four of its statements.**

## 1. What the owner sees

When the light changed, one sentence. When it did not, no warning anywhere: the live line stays as it
was, and the Checks row that already existed gives the reading as a plain fact.

- **During the capture**, the Checks line of the capture view starts with the light and is marked for a
  look: "The light dropped 10 % between planes 23 and 24; changed 21 % between the shots of plane 30 ·
  61 planes checked · ...". Screenshot:
  [png/capture-light-in-flight.png](qf-lightwarn/png/capture-light-in-flight.png).
- **When the capture has ended**, the feed is headed by the sentence: "The light changed during this
  capture: by up to 10 % between planes 23 and 24 (blue 13 %), by 10 % over planes 60 to 76, by up to
  21 % between the shots of plane 30, and by 13 % over the stack. Check the light." Screenshot:
  [png/capture-light-ended.png](qf-lightwarn/png/capture-light-ended.png). This is the worst case: a
  step, a drift and a member change all fire, one sentence, the step's colour named.
- **In the render's Checks**, the existing row "Light steady" (until now always "Not measured (four-shot
  gains only)") says what the checker recorded. Changed, marked for a look: "No: changed by up to 10 %
  between planes 51 and 52, by 8 % over planes 40 to 48, by up to 20 % between the shots of plane 56,
  and by 13 % over the stack. Check the light." Screenshot:
  [png/stack-checks-light.png](qf-lightwarn/png/stack-checks-light.png). Otherwise the row is a plain
  fact with no mark: "Steady: steps up to 1.0 % between neighbouring planes, 1.8 % over the stack, shots
  of a plane within 0.4 %". Screenshot:
  [png/stack-checks-steady.png](qf-lightwarn/png/stack-checks-steady.png). A journal that covers only
  some planes says so ("Only 8 of 20 planes compared: ..."), one without the field says "Not compared
  between planes; shots of a plane within 0.4 %", and no journal keeps "Not measured".
- **While the light is steady** the live line adds nothing (no tick, no "steady"): the Checks line reads
  as before. Screenshot: [png/capture-steady.png](qf-lightwarn/png/capture-steady.png).

The capture-view screenshots are from fixtures (`--capture-fixture flight`, `flight+light`,
`flight+light-done`, added by this lane: a fabricated journal carrying the field as the checker writes
it). The two Checks screenshots are real renders of scratch copies (section 5).

## 2. The measure

`crates/strehl-core/src/light-steps.rs`, `crates/strehl-cli/src/light-check.rs`. VERIFIED in code.

- **Signature of a frame.** Member 1 of each plane's group, as the capture checker already decodes it
  (`strehl follow`, below-normal priority, during the capture). On a grid of 128 x 128 photosite blocks
  inside the decoded active area less a 64-photosite margin: each CFA site's sum over black, and whether
  any photosite of the block reaches 95 % of the range (near clip). Statistics over the active area
  only, never padding (tested).
- **Step between two frames.** The median, over blocks and sites that qualify in both frames (no near-clip
  photosite; a mean of at least 300 DN over black), of the log ratio of the block sums; per colour the
  same median over that colour's blocks. At least 8 pairs. Defocus spreads light but keeps a large
  block's sum nearly unchanged; a change of the light moves every block together, and the median follows
  it (section 4 tests this against the frames' mean light).
- **Links.** Each plane is compared with the planes 1, 2, 4, 8 and 16 below it, at the same shutter and
  ISO only (a ladder's rungs are never compared with each other). The checker holds the last 32 planes'
  signatures (about 61 KB each: 4 f32 sums and a flag per block, about 3,600 blocks) and, after a gap,
  decodes the missing neighbour once.
- **Journal.** Each base group's journal line gains `"light": {"v": 1, "links": [[plane, group, joint,
  [4 colours], pairs], ...]}` and `light_seconds`. Optional and versioned; section 6 runs the round trip.
- **Reading** (`Reading::of`), from the final complete group of each plane (a retake replaces its first
  try; a link to a replaced group is not used):
  - the largest step between neighbouring planes;
  - the largest change over at most 16 planes (multiples of 4), from the chain of links of one plane
    and from links of four, the smaller of the two and only when they agree in sign: the closure check
    by chains of different link lengths the review asked for, not a comparison over a long baseline;
  - the range over the stack, from the chain of links of one plane (gaps bridged by longer links; planes
    no link reaches start a new segment);
  - the largest change between the shots of one plane: the four-shot gate's own gains against member 1
    (`gains` in the same journal line), which the checker already measures.
- **Thresholds.** A step of 4 %, a window of 6 %, a member 6 % from member 1. A colour is named when its
  step differs from the joint step by 2 points or more. Fixed numbers; no setting (the brief).

The words (`words`, `live_words`) list each clause that fires: the step; the window only when it does
not hold the warning step (the drift, read over windows holding no step of 4 % or more); the member
change; the range when it is 0.5 % or more. VERIFIED by the tests in section 7.

## 3. Thresholds from data

### 3a. The five published captures do not warn (MEASURED)

Two readings that agree. The reader: `lightwarn-read.exe <capture> <out.jsonl> 3` (three decode threads),
engine decode, the stack's groups (`plane_groups`, complete only), member 1. The checker itself:
`s2-follow.py - <work> <captures>`, which runs this lane's `strehl follow` on each capture with its journal in
scratch; the last figure, inside a group, is the checker's gate (`tables/key-captures-checker.txt`).

| Capture | Largest step (planes) | Window 16 | Range | Inside a group | Warns |
| --- | --- | --- | --- | --- | --- |
| green-gold scarab | 2.14 % (62-63) | 4.11 % | 4.35 % | 1.4 % | no |
| green scarab | 2.14 % (88-89) | 3.71 % | 4.92 % | 2.5 % | no |
| glitter weevil | 0.81 % (122-123) | 1.42 % | 4.27 % | 0.9 % | no |
| dragonfly | 2.02 % (69-70) | 4.69 % | 8.73 % | 0.9 % | no |
| butterfly | 0.96 % (17-18) | 1.30 % | 2.09 % | 0.8 % | no |

Margins: step 4 % against 2.14 % (1.86 points); window 6 % against 4.69 % (1.31 points, the dragonfly);
inside 6 % against 2.5 % (3.5 points). The renders' own gate records give nearly the same inside figures (up
to 2.36 %, `gate-gains.py`, `tables/gate-gains-negatives.txt`).

The steps agree with the review's dead-band table (2.14 % at 63 and 89, 0.81 % at 123, 0.96 %), except
the dragonfly: 2.02 % here against the review's 1.24 %. Plane 70 was retaken (group `ptp-16778-161`,
taken after plane 71); the stack uses the retake, and so does this reading, 35 s after plane 69. The
review used the first try (DERIVED from the capture's events: groups 158 and 161 at plane 70).

### 3b. The positives warn (MEASURED)

The words are the checker's own, each between "The light changed during this capture:" and "Check the light."

| Capture | Step (planes) | Window | Range | Inside (plane) | Words |
| --- | --- | --- | --- | --- | --- |
| night 11 | 9.48 % (26-27) | 30.46 % | 30.95 % | 10 % (26) | "by up to 9 % between planes 26 and 27, by up to 10 % between the shots of plane 26, and by 31 % over the stack" |
| 12-06 ladder (like rungs) | 11.32 % (6-7) | 12.13 % | 14.71 % | 11 % (6) | "by up to 11 % between planes 6 and 7, by 7 % over planes 53 to 65, by up to 11 % between the shots of plane 6, and by 15 % over the stack" |
| rig session 1 (8 planes) | 12.92 % (1-2) | 18.63 % | 18.67 % | 12 % (1) | "by up to 13 % between planes 1 and 2, by up to 12 % between the shots of plane 1, and by 19 % over the stack" |
| rig session 2 (20 one-plane captures) | none (one plane) | none | none | up to 21.07 % | 4 of the 16 with gains warn, for example "by up to 21 % between the shots of plane 1" |

Each rig session 2 capture is one four-shot group: no neighbouring plane exists, and only the clause
inside a group can speak. This lane's checker (`s2-follow.py`, `strehl follow` on each capture, scratch
cache, under the lock; table `tables/s2-one-plane.txt`): 16 captures have gate gains, 4 warn (members
9.63, 21.07, 20.86 and 6.38 % from member 1), 12 stay under the line (0.26 to 5.44 %); 4 have no gains (their
groups did not reach the gain term) and say nothing. Inputs unchanged for all 20. A step between
captures is not this warning's to see.

### 3c. Planted steps, the failing inputs (MEASURED)

Route: `plant-small.py`, after the study's `plant-capture.py`: 20 planes (40 to 59) of the green-gold
scarab copied to scratch (never linked), member 1 (or every member) restored with the study's
`strehl-raw-archive`, its light over black scaled (black 512 and clip 16383 kept), packed again, the
records rewritten for the new bytes, and the planted file checked to decode to the planted buffer. Read
with the final reader (`tables/plants/`). The unplanted copy's own largest step is 0.99 %.

| Planted | Read: step / window / range | Warns | Words |
| --- | --- | --- | --- |
| nothing (steady) | 0.99 % / 1.48 % / 1.77 % | no | none |
| step 3.5 % at plane 50 | 3.73 % / 5.02 % / 5.18 % | no | none |
| step 5 % at plane 50 | 5.22 % / 6.67 % / 6.84 % | yes | "by up to 5 % between planes 49 and 50, and by 7 % over the stack" |
| step 10 % at plane 50, every member | 10.21 % / 12.60 % / 12.77 % | yes | "by up to 10 % between planes 49 and 50, and by 13 % over the stack" |
| drift 0.25 % a plane | 0.74 % / 4.37 % / 4.70 % | no | none |
| drift 0.6 % a plane | 0.93 % / 10.35 % / 11.24 % | yes | "by 10 % over planes 40 to 56, and by 11 % over the stack" |
| drift 0.9 % a plane over 40-48, step 10 % at 52, member 2 of plane 56 at 0.8 | 9.82 % / 12.75 % / 12.78 % | yes | "by up to 10 % between planes 51 and 52, by 8 % over planes 40 to 48, and by 13 % over the stack" |
| a flash: each plane's light 1 + 3 % x N(0, 1) | 7.05 % / 6.80 % / 11.98 % | yes | "by up to 7 % between planes 57 and 58, by 7 % over planes 40 to 44, and by 12 % over the stack" |

The planted gains are read back to within the copy's own unplanted steps (5 % reads 5.22 %, a 0.6 % drift
over 16 planes, 10.04 %, reads 10.35 %). The reader has no gate gains, so the member change of the worst
case is read only by the checker (section 5).

## 4. False alarms: every capture within reach (MEASURED)

`scan.py` ran the reader over every folder holding `events.jsonl` and RAWs under `D:\StrehlCaptures`,
`C:\strehl-scratch\impl\rig\caps`, `C:\strehl-scratch\frontier\caps` and the two rig sessions, read only
(each capture's listing compared before and after: unchanged for all; outputs in
`C:\strehl-scratch\impl\qf-lightwarn\scan`). Three decode threads, one capture at a time, paused while the
graphics card was in other use. Tables: `tables/scan-table.txt`, `tables/explain.txt`, `tables/agree.txt`.

- 297 captures; 99 with two or more neighbouring planes read (53 on D:, 44 rig, 1 frontier, 1 rig
  session); 198 without a reading (one plane, single test shots, surveys).
- Distribution over the 99 (percent): step median 1.50, 90th 9.62, 99th 22.19, largest 29.83; window
  (n 75) median 2.55, 90th 12.58, 99th 30.46, largest 39.26; range median 2.77, 90th 27.94, 99th 44.68,
  largest 52.55.
- **30 captures warn; each is a real change of the light.** `explain.py` sets the warning's step (and
  window) against the change of each frame's mean light over black (green sites, every block, near-clip
  blocks too). Defocus moves light about but keeps a frame's total, so the mean follows the light and
  not the focus. For 29 captures the mean agrees with the median within a third and in sign, for the
  step and for the window. Every one also shows the colour signature of a lamp changing: the four
  colours move together, blue the most in all 30 (for example 7.50 % joint, red 6.77, greens 7.54 and 7.53, blue
  8.43), and the links of two planes, where the capture has them, confirm the step.
- **The 30th** (`stack-1795947971615-23060`, 216 planes, about 250 near-clip blocks a frame): step
  6.52 % against a mean of 3.87 %. All 27 steps over 2 % on that capture move the mean in the same
  direction, with a slope of 0.71: the clipped blocks, which cannot rise, dilute the mean (the median
  leaves them out). The colours (6.0, 6.5, 6.5, 7.2 %) and the links of two (6.56 %) agree. A real
  flicker, read smaller by the mean. DERIVED.
- Where they are: the rig's night 11 (the lamp that later failed), the rig's day 12 aperture and pass
  captures (each at one aperture; the light moved inside them), rig session 1, the 12-06 ladder, and
  five early owner captures of 11-14 to 11-28 (the lamp of that time stepping by 4 to 14 % within a
  minute).
- **Shiny subjects.** On the five published captures, three shiny, the median and the mean agree link
  by link within 0.23 to 1.65 points (table `agree.txt`: glitter weevil 0.23, butterfly 0.38, green-gold
  scarab 0.61, dragonfly 0.78, green scarab 1.65, with 4 % of the green scarab's links over 1 point).
  Highlights coming into focus move single blocks; near-clip blocks are left out of the median; a large
  block keeps most of its light under defocus. The largest disagreement on any capture (3.73 points) is
  the clipped one above, and there the median is the reading that holds.
- **Near misses that do not warn.** Step: 3.10 % (a 90-plane rig capture of day 12). Window: 5.83 % on
  `stack-1795476520452-8651` (153 planes, 11-22), a real drift (the mean reads 5.54 %), with 11.3 % over
  the stack. The range is said in the sentence but does not trigger it; a range line above the dragonfly's
  8.73 % would have caught this one. Left as found (section 9).

## 5. The checker, end to end (MEASURED)

`r56.py cli`, `shots.py`, `s2-follow.py`, this lane's `strehl.exe`, `STREHL_CACHE_DIR` and `LOCALAPPDATA`
in scratch, under the lock, on the final build.

- **The checker** (`r56.py cli`, phase 1): this lane's `strehl follow` on `plants/step-0.90-all` (20
  planes, a 10 % step planted at plane 50 in every member) wrote 31 journal lines, 20 with the field
  (the base groups; highlight groups carry none), exit 0, and ended with "The light changed during this
  capture: by up to 10 % between planes 49 and 50, and by 13 % over the stack. Check the light."
- **The worst case, end to end** (`shots.py`, this lane's desktop and engine, scratch
  `LOCALAPPDATA`, settings and library, a dead-end capture controller): the checker on `plants/worst`
  ended with "The light changed during this capture: by up to 10 % between planes 51 and 52, by 8 % over
  planes 40 to 48, by up to 20 % between the shots of plane 56, and by 13 % over the stack. Check the
  light." A headless desktop imported the copy and stacked it (`start_stack`); the
  snapshot's `diagnostics.checks` held the row of section 1 with the mark `look`; its Stack station is
  `png/stack-checks-light.png` (1680 x 1400). The member clause
  reads 20 % where a gain of 0.80 was planted in member 2 of plane 56. Inputs unchanged (listing
  compared). Record: `tables/shots.json`.
- **The steady copy, end to end** (the same script on `plants/steady`): the checker ended with "steady over 20
  planes, largest step 1.0 % (planes 57 and 58), 1.5 % over 16 planes, 1.8 % over the stack, 0.4 % inside a
  group"; the row held the words of section 1 with the mark `fact`. Record:
  `tables/shots-steady.json`.
- A first try of the Checks shot gave "Not measured": the script passed a relative `LOCALAPPDATA`, and the
  desktop starts the engine in the run's folder, so the engine read an empty cache. Fixed in the script
  (absolute paths); the code was right.

## 6. Rule 56: the journal's new field, both ways (MEASURED)

`r56.py`, this lane's final build (lw) against candidate 22's byte-equal copy (c22), one
scratch cache and `LOCALAPPDATA` per arm, on `plants/step-0.90-all`. A cut journal keeps the lines of
planes below 52 (19 planes) and lets the other build check the rest. Record: `tables/r56/`.

The checker, journals with and without the field:

| Arm | Build | Exit | Lines (with the field) before | After | Light line |
| --- | --- | --- | --- | --- | --- |
| fresh | lw | 0 | 0 | 31 (20) | the warning |
| fresh | c22 | 0 | 0 | 31 (0) | none (c22 has none) |
| c22 resumes lw's journal | c22 | 0 | 31 (20) | 32 (20) | none; "30 planes already checked" |
| c22 resumes lw's cut journal | c22 | 0 | 20 (13) | 32 (13) | none; resumed at 19 planes |
| lw resumes c22's journal | lw | 0 | 31 (0) | 32 (0) | "no neighbouring planes compared, 0.4 % inside a group" |
| lw resumes c22's cut journal | lw | 0 | 20 (0) | 32 (7) | steady over the 8 planes it read (the step lies in c22's half) |
| lw resumes the half-and-half journal | lw | 0 | 32 (13) | 33 (13) | the warning, from lw's half |

The render (GPU fold, the run's own map, the round's environment), each reading a journal of that kind:

| Arm | Exit | Master sha256 | Light line |
| --- | --- | --- | --- |
| c22 on lw's journal | 0 | a43e10a596d4f373... | none |
| c22 on the half-and-half journal | 0 | a43e10a596d4f373... | none |
| lw on c22's journal | 0 | a43e10a596d4f373... | "Not compared between planes; shots of a plane within 0.4 %" |
| lw on lw's journal | 0 | a43e10a596d4f373... | the warning |
| lw on the half-and-half journal | 0 | a43e10a596d4f373... | the warning (11 % over the stack) |

All five masters are bit-equal: the field changes no pixel, and candidate 22 reads a journal with the
field without error. The copy's listing was unchanged after every arm. MEASURED.

The desktop (`r56.py desk`: headless through `scripts/strehl-control.py`, the copy presented as a capture in
progress, scratch settings, registry, library and `LOCALAPPDATA`), each starting its own checker on a journal
the other build had written up to plane 52:

| Desktop | Journal before (with the field) | After | Checker | Shutdown |
| --- | --- | --- | --- | --- |
| c22 on lw's cut journal | 20 (13) | 31 (13) | resumed at 19 planes, all 20 checked | accepted |
| lw on c22's cut journal | 20 (0) | 31 (7) | resumed at 19 planes, all 20 checked | accepted |

An earlier form of this lane's row (107bb4bf9) called the capture behind c22's journal "Steady" with a green
mark although its light steps by 10 %: the round trip and the stock-take after the power cut found it. The
words above are the fix, with a test (`a_journal_without_links_never_reads_as_steady`).

## 7. Tests (MEASURED)

- `cargo test --locked -p strehl-core light_steps -- --test-threads 6`: 14 passed, run again on 2026-12-21
  (Compiling strehl-core seen). Planted gains read back within 2e-4; steady reads 0; a 3.5 % step is silent and 4.1 % warns; a
  drift the links of four do not confirm does not warn; dark and clipped blocks give no reading; the
  worst-case sentence and live line.
- strehl-cli `light_check` tests (`strehl_cli-8960bfd6eab8b6d3.exe`, from `cargo test --locked --no-run -p
  strehl-cli --lib` on the final source, Compiling strehl-cli seen, run under the lock): 10 passed:
  links of 1 to 16 planes, a retake replaces its first try, an incomplete line does not displace a
  complete one, no link across exposures, one fetch of a missing neighbour, the capture as it is now
  decides, gate gains inside, the steady and the partly read line, a journal without links never reads as
  steady, another version or tier is not read.
- strehl-ui, the whole unit suite (`strehl_ui-de211ef17a26a2fe.exe` rebuilt on the final source,
  Compiling strehl-ui seen, under the lock, 6 threads): 2045 passed, 0 failed, 65 ignored. New: the
  light leads the Checks line only when it changed (fixture, exact strings, steady unchanged); the end
  sentence of the worst case; the "Light steady" row changed (look), quiet (a fact, no mark) and not
  measured; the engine contract (`light` is a line the engine prints).
- Clippy (`--no-deps`, toolchain 1.98): no finding in this lane's files. strehl-core and strehl-cli have
  earlier findings on main under this toolchain (29 in strehl-core, others in strehl-cli and its
  examples), so `-D warnings` over `--all-targets` fails before and after; recorded, not fixed here.
- rustfmt: this lane's new files are formatted; the crates' roots and several older files are not
  formatted on main, unchanged here.

## 8. The fold, the render and the cost

- **No fold, gather, assembly or merge code is touched** (VERIFIED, `git diff 343247a60 HEAD -- crates`,
  kept as `tables/engine-diff.txt`): `merge_cmd.rs` gains 13 lines after the render's "moved" line: read
  the checker's journal for this run (and the capture's own record, to know which group each plane uses)
  and print one `light` line. No other render file changes. The signature is a separate pass in the
  checker, not the four-shot gate's gain measurement (that code is unchanged), so the assembly's numbers
  cannot move. The CPU-fold masters are left to the integrator.
- **The six GPU masters are bit-equal to the references** (MEASURED, `run-lw.py masters.batch`, the final
  build, the round's flags, pinned maps, `STREHL_DECODE_THREADS=4`, inputs unchanged; `tables/masters.txt`):
  green-gold scarab 704a43aa6ca5..., dragonfly 754588422a14..., glitter weevil 20206763fa66..., green scarab
  af2f8af5f540..., night 11 cc01f4669811..., ladder 6816d8d2b1a5.... The butterfly is not among the six.
- **Cost in the checker** (MEASURED beside other work, so a reading and not a timing; a timing with the
  machine idle is OWED): the pass over member 1 took a median 1.7 ms a plane (90th 2.0, most 144) over
  the 998 planes of the eight captures of section 3 (`light_seconds` in the journal, all worker
  threads), where the checker spends about 340 ms on a plane (20 planes of the planted copy). In the
  reader, on three threads, over the scan's 5,774 planes: median 12.8 ms (90th 17.9, most 55.0), the
  links 0.3 ms (90th 1.3). There is no extra decode except one neighbour after a gap, and never an extra
  exposure. Memory: 32 signatures of about 61 KB, about 2 MB (DERIVED from the layout).
- **Cost in the render**: one read of the journal and of the capture's record, after the fold. The
  desktop reads the same journal it already reads.

## 9. Known limits

- **A light uneven by design warns every time.** A flash with a few per cent of scatter (planted: 3 % a
  plane reads a 7 % step) will warn on every capture. Recorded; no setting (the brief).
- **A real drift under 6 % over 16 planes is silent**, even when the range over the stack is larger (one
  capture of 11-22: 5.8 % over 12 planes, 11.3 % over the stack). The range is said, never the trigger.
- **Steps between captures are not seen** (rig session 2): a capture of one plane can only warn from inside
  its group.
- A capture checked before this build, or whose checker journal was cleared, has no `light` field: no
  warning between planes; the row says so. A step in the part another build checked is not seen (section 6).
  The render reads; it never measures.
- Near-clip blocks are left out: a change confined to clipped highlights is not read. A dark ground
  gives no blocks (under 300 DN); a capture with fewer than 8 qualifying blocks and sites reads nothing.
- The range is a chain of links of one plane: the review measured such chains within about 1 % of chains
  of longer links over whole stacks.
- **UNVERIFIED:** a live capture on the rig (the live line is shown from a fixture and from the checker on
  recorded captures); a flash (planted only); a second camera; the six CPU-fold masters (the integrator's); the
  cost with the machine idle (owed).

## 10. For a later correction (not built)

The light study's review set four conditions for any correction of the light between planes: per-colour
gains through `wb_gains`; the noise model's shot term scaled by k and its read term by k²; a causal gauge
for live stacking; and a band on abrupt steps with a ramp, not a dead band that changes every gain when
crossed. This lane corrects nothing.

## 11. Files

- Code: `crates/strehl-core/src/light-steps.rs` (+ tests), `crates/strehl-cli/src/light-check.rs` (+
  tests), `follow-cmd.rs`, `merge_cmd.rs`, the desktop's `capture-follow.rs`, `capture-flight.rs`,
  `capture-fixture.rs`, `capture-station.rs`, `pipeline.rs`, `run-record.rs`.
- Scripts: `read-light.rs` (the reader example `lightwarn-read`), `scan.py`, `scan-table.py`,
  `explain.py`, `agree.py`, `levels.py`, `gate-gains.py`, `plant-small.py`, `plants.sh`, `r56.py`,
  `shots.py`, `s2-follow.py`, `run-lw.py` (a copy of the integrator's runner), `lw-locked.py`,
  `masters.batch`.
- Scratch: `C:\strehl-scratch\impl\qf-lightwarn`, 0.2 GB after the planted copies were deleted. Targets in the
  worktree: `target` 1.8 GB; the test target (16 GB) was deleted.

## 12. The host's messages on the desktop (qf-powerwords, 2026-12-21)

New commits on 222f5b67b: 1f649a1dc, d5ddb873d and b4c8bdbb3. The host's side is `qf-plugretry` (read at
4138736b1). Desktop only: `git diff --stat 222f5b67b b4c8bdbb3` lists files of `crates/strehl-ui` and
`docs/desktop-control.md`, so no pixel, fold, checker or host code (VERIFIED). Nothing is saved, so rule 56 does
not arise. No new setting.

### What was wrong (VERIFIED by reading)

- **The view said all was well while it was not.** While the host waits for the PC it takes no exposure. The
  capture view said "On track" and glance mode "Nothing needs you". The host's words were read and dropped.
- **`power.error` was shown nowhere on the desktop**: "The camera may still be on: its plug did not answer the
  switch-off; trying again every 15 s".

| Host field | Stands until | Phone page | Desktop before | Desktop now |
| --- | --- | --- | --- | --- |
| `power.error` | the plug answers, or a command drops it | small text under the warm-up form | nowhere | "Power" row, glance, rig popover, top bar |
| `storage.message` in the states `waiting_for_pc`, `buffer_full`, `transfer_failed`, `journal_unsent` | the PC answers, or the next transfer note | the timer line (not `journal_unsent`) | nowhere | "PC receiver" row, glance, rig popover |
| `failure.message` | Reconnect or a new run | a box at the top | plan's Rig step, strip, popover, glance in mid-sentence; no words in the capture view | also a "Camera" row in the capture view; a sentence of its own in glance |
| `power.camera_off_in_s` (new) | the camera goes off | the clock time | not read | "The camera goes off at HH:MM." after the words |
| `failure.reason` (new) | with the failure | a tag | not read | the top bar's words, which stay the same while `message` changes |
| `storage.held_raws` (new) | the PC has the RAWs | in `message` | not read | in `message`, not shown twice |
| `power.light.error`, `power.camera.error` | the next answered read | the power line | light: popover; camera: "Not connected" | unchanged |
| `message` | the next message | the run line | before the first plane, on a fault, in the camera tools | unchanged |
| `retakes.off`, holds' alerts, `storage_error`, `plan_error`, schedule | the host's own | shown | shown | unchanged |
| `preview.error` | the next frame | the preview line | no words | unchanged |

### What it does now

- **One reader** (`capture-standing.rs`) gives the messages that stand. The capture view, the plan, glance and the
  rig's lamp all use it. While one stands, neither "On track" nor "Nothing needs you" is said anywhere: the
  headline says "Waiting for the PC" or "Needs a look". The words are the host's, unchanged.
- **The capture view.** The rows stand above the health column and do not scroll away (at most 40 % of its
  height). The light warning stays in the Checks row, so the two never share a line. While the PC is waited for,
  the Transfer row warns and glance says "Files waiting". With nothing standing no line is added.
- **After the capture.** The ended view keeps the row. A faulted run lands on the plan, not in the ended view,
  so the plan has the rows too; its failure stays in the Rig step.
- **On every other page** the rig's lamp turns to "look", and its popover has the words. A plug message and a
  failure also use the top bar's notice, a mechanism that was there and is unchanged. It is told once: a new reason
  in brackets or another count does not raise it again after it was read. A wait for the PC does not use it.
- **Not in the stack's Checks.** Those are a lasting record of one picture. A message about a plug now would stay
  there after the host had cleared it.
- **The popover** showed a refused command instead of the failure. It now shows both.
- **Glance** does not put `failure.reason` in "... at plane N". It says "Stopped at plane N.", then the host's whole
  message: the reason alone would leave out that the camera is still on, and it can be several sentences.
- `capture.plan_view.standing` gives the rows to the control interface (`docs/desktop-control.md`).

### Checks

Release `strehl-ui.exe` f8443cd6352c... from the source of b4c8bdbb3. Evidence: `tables/pw-steps.txt` and
`png/pw-*.png`.

- **The real desktop against a stand-in host** (MEASURED, `pw-shots.py`, through `scripts/strehl-control.py`; the
  stand-in is on 127.0.0.1, every setting, catalog and cache in scratch): 13 of 13 steps. The camera's plug, the
  light's, both, a wait for the PC, an ended capture, a fault with every new field; each cleared again. Then a
  host that sends none of the new fields. No state was refused.
- **Screenshots** (13, looked at): light warning and plug message together, ended, waiting, plan, fault,
  glance, and three over the wire.
- **Tests**: 2054 passed, 0 failed, 65 ignored (2045 before; 9 new). Two earlier full runs, on 1f649a1dc, had one
  failure each, a different one each time, in tests this work does not touch and that depend on time
  (`frame_trace` "a run injects due events", `photo_viewport` "a pan shows prefetched tiles"). Each passed in the
  other run and in the last one.
- **The tests fail without the change** (MEASURED, four mutants; the control passes): the waiting headline taken
  away (1 fails), the rows (3), glance's sentence (1), the lamp's reading (2).
- `cargo clippy --locked --jobs 6 -p strehl-ui --bins --tests --no-deps`: exit 0, no warning (Checking strehl-ui
  seen). `rustfmt --check` on the files touched: exit 0.

### Open

- Smoothness of the capture view, owed here: measured in section 13.
- **The phone page** is the host's own (`crates/strehl-capture/web`), and `qf-plugretry` changes the same lines.
  Left to that lane, with a suggestion: `power.error` in a box at the top, `journal_unsent` among the waiting
  states.
- The desktop talks to the host only after Capture was opened or connected in that session. Before that it shows
  no message.
- A host that stops answering is said in the headline too since 75efce02c (section 13).
- UNVERIFIED: the real host's messages on the rig.

## 13. After the independent review (2026-12-21)

The review of 222f5b67b ([reviews/qf-lightwarn.md](reviews/qf-lightwarn.md)): fit with changes. Commits here:
75efce02c (a host that does not answer), 7d133eab0 and a3ef83387 (the light). **Where this section differs
from sections 1 to 11, this one holds**: "Steady" and "over the stack" are gone from every line.

Release build of a3ef83387: `strehl.exe` f8eeb8f1565c..., `strehl-ui.exe` 1ee0de89cb7b....

### A host that does not answer (75efce02c)

- During a capture the headline says "Host not answering", and a row "Camera host" says "No answer since
  18:27. The capture may still be running there: check the network, then the Pi." Glance mode says the
  same. It goes when the host answers.
- **The limit is 10 seconds.** The desktop gives a request 3 s and asks again within 1 s, so after 10 s at
  least two requests in a row had no answer. One late reply says nothing. Glance mode used to turn amber
  at the first one.
- After the end nothing is said: a host may be switched off then.
- The test failed before the change ("the view says "On track""). Real desktop against the stand-in host:
  a reply 5 s late is quiet, 16 s of silence is said, the next answer clears it (MEASURED).

### The review's faults

| Fault | Now |
| --- | --- |
| F1 "Steady" said too easily | "No sudden change: 190 planes compared in 2 separate parts, steps up to 0.4 % between neighbours, up to 5.7 % within 16 planes". The word "steady" is in no line. The Checks row is called "Light" |
| F2 "over the stack" | dropped everywhere, with its code |
| F3 colour alone | red or blue stepping 3 % or more against green between neighbours warns: "changed colour between planes 95 and 96 (red down 15 %)" |
| F4 the live line froze | "The light changed 12 times, last between planes 120 and 121 (fell 7 %)." |
| F5 falls said as rises | every change is a share of the light before it, and so are the lines |
| F6 the window and the lens | a window over which the lens moved 300 units or more is not read. The position was already in the journal (`target`) |
| F9 what to do | in the capture: "If it goes on, pause until the light settles." After it: "If the picture shows it, let the light settle and capture again." Where the light came back within 16 planes: "Let the light settle, then take planes 42 to 44 again." A change between the shots of a plane: "which the stack corrects" |
| F11 easy to miss | a row "Light" of its own, with its own mark, beside the host's messages (the same rows); the headline and glance mode say "Light changed", and glance has the sentence |

- **Planes to take again are named only where that mends the capture.** After one lasting step, taking the
  two planes beside it again would only move the step. So the sentence does not name them there.
- Thresholds are as before: step 4 %, window 6 % over 16 planes, inside a plane 6 %; new: colour 3 %.
- A flicker of 3.9 % on every second plane now warns: each rise back is 4.1 % of the light before it.

### The failing inputs, before and after

`tables/round2-cases.txt` has all fifteen made-up captures and seven whole journals, both ways (MEASURED,
`recount.rs`). In short:

| Input | 222f5b67b | a3ef83387 |
| --- | --- | --- |
| 0.35 % a plane, 190 planes | "Steady: ... 93.6 % over the stack" | "No sudden change: ... up to 5.7 % within 16 planes" |
| every second plane 3.9 % dim | "Steady" | warns, 94 changes |
| shutter changed half way | "Steady" | "compared in 2 separate parts" |
| planes 90 to 109 missing, 30 % down after | "Only 170 of 190 planes compared: ..." | the same, "in 2 separate parts" |
| `stack-1795476520452-8651` | "Steady: ... 11.3 % over the stack" | "No sudden change: ... steps up to 2.6 % ..., up to 5.8 % within 16 planes" |
| red at 0.85 from plane 44 on, real files | "steady over 8 planes" | warns, colour, in the checker, the render and the Checks |
| the 12-06 ladder, live | stops changing at plane 65 | goes on to "13 times, last between planes 121 and 122" |
| a 10 % fall over three planes | "fell 11 %" | "fell 10 %" |
| 10 % over three planes, 4 planes in all | "Steady: ... 11.1 % over the stack" | "No sudden change: ... steps up to 3.5 %" (silent still: F7) |

**The 99 readable captures again** (MEASURED, `tables/round2-survey.txt`, from the review's kept lines; no
capture opened): 27 warn, 30 before. No capture is new. The three that went are the three the review found
pushed over the line by the lens:

| Capture | Read before | Why it is silent now |
| --- | --- | --- |
| day 12, r1 at f/8 | "6 %" | a fall of 5.7 % (F5) |
| `stack-1797651230928-115392` | "6 %" | a fall of 5.8 % (F5); its window also crossed 678 units (F6) |
| `stack-1797643419242-115392` | "7 %" | 6.7 % over 356 units of lens (F6) |

The largest colour step on a capture that does not warn is 0.97 % (`stack-1797651230928-115392`, one of
the three above); the review's 0.77 % is of the long stacks. The largest of all is 2.73 %, on
`stack-1797587238568-115392`, which warned already.

### The journal and rule 56

**The version stays 1.** The rules and words apply when the journal is read; what is written is unchanged
(VERIFIED: the writer, `Tracker::push`, has no change). MEASURED (`round2.py`, `tables/round2.txt`):

- Night 11, whole: the `light` field of all 64 lines equals the one 222f5b67b wrote.
- Candidates 22 and 23 resume this journal, whole and cut half way, and this checker resumes theirs: every
  run exits 0 with 18 lines. Over an old journal the line is "Not compared between planes".

**F10, when to raise `VERSION`** (now said in the code too): whenever a link's numbers would come out
different for the same RAW, or their layout changes: the block grid, the margin, the clip or darkness
tests, the median, the sign. Not for a threshold or a word.

### Checks

- No fold code touched. The six reference masters, rendered by a3ef83387 on the GPU fold: all six equal
  the ones of section 8 (`run-lw.py masters.batch`; 704a43aa, 75458842, 20206763, af2f8af5, cc01f466,
  6816d8d2; inputs unchanged).
- Each fault has a test from the review's input. On the code of 222f5b67b with the same tests, all six
  fail; now 16 of 16 `light_check` tests pass, and 14 of 14 `light_steps`.
- Desktop: 2056 passed, 0 failed, 65 ignored (2045 at 222f5b67b), exit 0. strehl-cli: 721 passed and the
  13 known failures in `merge_cmd` that need private files (`integration.md`), exit 101 as before.
- `cargo clippy --locked --jobs 6 --no-deps` for `strehl-ui --bins --tests` and for `strehl-cli`,
  `strehl-core --lib --bins`: exit 0, no warning in a file of this lane. `rustfmt --check` on its files:
  exit 0; `merge_cmd.rs` was not rustfmt-clean before and is not reformatted.
- Real desktop against the stand-in host: 16 of 16 steps (`tables/round2-steps.txt`). Pictures looked at:
  `png/pw-flight-light.png`, `pw-flight-light-done.png`, `pw-glance-light.png`, `pw-flight-silent.png`,
  `pw-glance-silent.png`, `pw-checks-red.png` (a real render of the red copy), and those of section 12
  taken again.

### Smoothness of the capture view (MEASURED)

`pw-timing.py`, no keyboard or mouse input during it, under the lock; **other builds held the processor at
62 to 100 %**. CPU paint and tessellation in ms a frame, 222f5b67b against a3ef83387, three runs each in turn
(`tables/round2-timing.txt`):

| View | before: best of each run | after: best of each run | median before / after |
| --- | --- | --- | --- |
| `capture_flight_feed` | 0.32, 0.33, 0.31 | 0.38, 0.28, 0.31 | 0.41 / 0.35 |
| `capture_flight+long_feed` | 0.33, 0.32, 0.37 | 0.34, 0.27, 0.28 | 0.43 / 0.38 |
| `capture_flight+retakes_feed` | 0.37, 0.31, 0.32 | 0.28, 0.33, 0.31 | 0.40 / 0.34 |
| `capture_plan` | 0.49, 0.48, 0.55 | 0.54, 0.46, 0.50 | 0.64 / 0.54 |
| `capture_flight` | 0.36, 0.31, 0.34 | 0.33, 0.34, 0.31 | 0.45 / 0.41 |
| `capture_flight+long` | 0.32, 0.33, 0.32 | 0.26, 0.33, 0.39 | 0.39 / 0.37 |

No slowing shows above the scatter between runs of the same build. These views have no message standing, so
this is the cost of asking, not of drawing a row.

### Open

- The live count can go back by one: on `stack-1795433406862-8651` a change over planes 45 to 57 was
  counted, then dropped at the next reading. The line says what is true of the capture so far.
- **F7**: a fall over three planes in a capture of 2 to 4 planes is silent; the window needs multiples of
  four.
- **F8**: one of two lamps falling is silent on three of four subjects; the median follows the larger
  part.
- A slow change of colour is not compared, only a step between neighbours.
- 300 units are units of the owner's lens. A rig whose record names no position is read as before.
- **Smoothness is measured on a loaded PC and with no message showing** (above). A quiet repeat, and the
  cost while a row stands, are not measured.
- UNVERIFIED: a live capture on the rig.

## 14. The last round (2026-12-21)

The closing review of 09f8c8986 (section 14 of [reviews/qf-lightwarn.md](reviews/qf-lightwarn.md)) found four places
where the page says something false or nothing. **Where this section differs from section 13, this one holds.**

| Fault | Its input | Before | Now |
| --- | --- | --- | --- |
| D1, a gap of 4 to 15 planes | 190 planes, 90 to 96 missing, 30 % down after them | "no sudden change" | "The light fell 30 % over planes 89 to 97." |
| D2, planes to take again | planes 40 and 50 dim, 41 to 49 good | "take planes 40 to 50 again" | no plane to take again is named: where the change was, and "If the picture shows it, let the light settle and capture again." |
| D3, a slow fall, the lens fast | 12 % over 16 planes at 40 units a plane | "No sudden change" | "The light fell 12 % over planes 20 to 36." |
| D3 | 30 % over 16 planes at 100 units a plane | "No sudden change" | "The light fell 30 % over planes 80 to 96." |
| D4, a silent host after the end or a fault | the last answer 64 s old, a message standing | the message as if current; "The camera goes off at" moved on with the clock | "Last heard at HH:MM." after the host's words, in every phase; the time counts from the last answer, and once it is past: "The camera was due to go off at HH:MM." |

MEASURED: `tables/round3-cases.txt` (the review's `cases2.rs`, built here) and the tests.

- **D1**: the change between the two planes at a gap's edges is read through the link that bridges it, against the
  window's line of 6 %. Under the line its size is in the quiet line.
- **D3**: the window's line is 6 % and 1.2 % more for each **whole** 300 units the lens moved. Whole steps, because a
  smooth rise would silence a true warning: `stack-1797650557995-115392` fell 6.3 % over 194 units, where the first
  review found 0.1 % for the lens, and a smooth line there is 6.8 % (DERIVED). Under 300 units nothing changes.
- **D4**: silent means 10 s, as in section 13. The plan page dropped a fault's message when the host went silent; it
  now keeps it, with the time. The top bar's rig and glance mode say the same. The public state has a new field,
  `answer_age_s`.

**The 99 readable captures** (MEASURED, `tables/round3-survey.txt`): 27 warn, the same 27 as before. The three that
section 13 silenced stay silent; two of them now show the size (6.7 % and 5.8 % within 16 planes).

**The journal's version stays 1.** D1 and D3 change only how the journal is read (VERIFIED: `Tracker::push` has no
change). MEASURED on night 11 whole: the `light` field of
all 64 lines equals the one 222f5b67b wrote, the capture unchanged (`tables/round3-night11.txt`, `strehl.exe`
016b92a78c15...). So the round trip with candidates 22 and 23 of section 13 stands.

Checks:

- Each fault has a test from its input. On the code of 09f8c8986 the four fail (three in `light_check`, one in the
  desktop's `standing`, each stopping at its first false statement); now `light_check` 17 of 17, exit 0.
- Desktop, whole: 2057 passed, 0 failed, 65 ignored, exit 0. `light_steps` 14 of 14.
- Clippy as in section 13: exit 0 twice, no warning in a file of this round. `rustfmt --check` on its files: exit 0.
- No fold, gather, assembly or merge code is touched (VERIFIED, `git diff --name-only 09f8c8986 -- crates`), so the
  masters were not rendered again.
- UNVERIFIED: a real desktop beside a host that goes silent after a fault; the test draws the pages from fixtures.

Open, no change made (the closing review's list, then what was noticed here):

- "No sudden change" speaks of brightness only and does not say so; "Brightness steps up to" would be exact.
- One dim plane is told by its larger edge, not as "plane 40 was 5 % darker".
- A dim first or last plane is told as a lasting step.
- `WINDOW_LENS` is in the owner's lens units; the frame's change of scale would be the general quantity.
- The host's waiting sentence alternates between two wordings, so the rows below it move (the host's to mend).
- The host's sentences carry a request address and an error text; the cause belongs in its log (the host's).
- When one of two plug messages clears, the other is raised again as a new notice.
- The host says "use Reconnect camera"; the desktop's button is "Recover camera".
- In a small window glance mode has room for six lines; a real fault can be longer.
- After a run ends, for up to about 30 s while the host still tries a silent plug, the page says "Finished".
- Noticed: with the lens at 100 units a plane a fall of 12 % over 16 planes is under the line (12 %, 5 steps of 300
  units); the quiet line gives its size.
- Noticed: of several changes over a window or a gap, only the largest is told and counted.
- Noticed: "ENDS" in the capture view is worked out from the time now, so it moves on while the host is silent; the
  headline says "Host not answering" then.
- F7 and F8 of section 13, and the smoothness on a quiet PC with a row showing, stay open.
