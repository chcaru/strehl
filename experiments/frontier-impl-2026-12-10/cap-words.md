# Lane cap-words: the words for the kept hold's 90-minute cap (2026-12-17)

Worktree `C:\strehl-scratch\impl\wt\cap-words`, branch `impl/cap-words`, from main 1f6300902. Ledger row
`frontier-impl-cap-words-2026-12-17` (allocated by the root; not edited here). Code: e2029c591 and
4a0156a04. Scratch: `C:\strehl-scratch\impl\cap-words\`. No rig, no host, no receiver, no install.

The finding is [rig-day10.md](rig-day10.md), Part 2, step 7. The cap acted as designed (released at the
90-minute mark, `ended: cap`, B5 marked from plane 54, the next Start held afresh). Two sub-lines failed:
no cap line before the fifth stack (B5) although its plan ran 5.3 min past the cap, and at the cap the
desktop said only "Heating released".

## 1. What was promised, and what is built

[session-hold.md](session-hold.md) section 6, step 7: "Before the stack that crosses it, the plan says
'Heating will be released after plane N of M: it has been held X of its 30 minutes'. At the cap: row
`released`, `ended: cap`; journal `hold_marked` with `reason: cap` from that plane". Section 2, point 2,
adds the desktop's remedy for a kept hold: "release it now and Start holds it afresh after its settle, or
split the stack". The day 10 brief adds, at the cap, "the desktop's and host's words for it". No words
were given for the cap's moment; those below are proposed.

| Where | Main (1f6300902) | This lane |
| --- | --- | --- |
| Plan view, kept hold, plan past the cap | the host's line, when the host's own estimate finds one; none for B5 | "Heating will be released at about 13:55, during plane 52 of 70: it has been held 74 of its 90 minutes; release it now and Start holds it afresh after its settle, or split the stack" |
| Plan view, fresh hold, settle plus plan past the cap | the host's line, if any: "Heating will be released after plane N of M: raise its cap or split the stack" | "Heating will be released at about 17:54, during plane 247 of 300: its 90 minutes count from when it goes on, its 900 s settle included; raise its cap or split the stack" |
| Plan view, plan ends inside the cap | no line | no line |
| The hold's line at the cap (flight and after) | "Heating released" | "Heating released by its 90-minute cap at 13:55: the stack is not held from plane 54" (no plane yet, or a cap between stacks: "Heating released by its 90-minute cap at 13:55") |
| The stack report's event line | "Heating released at its time limit: the stack is not held from plane 54" | unchanged (it already says why) |
| The stack report's summary | "Heating marked from plane 54 (cap)" | "Heating marked from plane 54 (released at its time limit)" |
| The phone page's row | "Heating released" | **unchanged**: the words are in the host's `crates/strehl-capture/web/app.js` (line 96, `holdWord`), served by the Pi; not touched (see section 5) |

Changes from the promised wording, and why: "after plane N" became "at about HH:MM, during plane N" (the
root asked for when and which plane; "during" names the plane the journal will mark, 54 on day 10, where
the host's "after plane N" named the last plane held). A stand (calibration) is worded as a kept hold:
its cap is fixed too, so raising it does not help.

## 2. How the line is timed (the estimate)

`capture-hold-cap.rs`:

- `stack_times()` lays out, plane by plane, the same parts as the plan view's "min" figure
  (`capture-plan.rs` `stack_seconds_at`: each plane, each highlight group on the planes that take one,
  the first move) and its "Ends about" (`seconds_to_end`: the camera's warm-up wait and the sentinel
  visits, spread evenly over the planes here), plus the light's managed warm-up. Its sum equals the plan
  view's figure (test `day_10s_fifth_stack_is_timed_as_the_plan_view_times_it`: 21.3 min for B5).
- `cap_fall()`: a kept or standing hold has a fixed cap (its row's `until_unix_ms`); the first plane
  starts after the warm-ups, any settle still left, and the first move. A fresh hold goes on after the
  warm-ups; its cap is `max_minutes` from then and its settle (the host's plan `settle_s`) is inside it.
  The plane under way at the cap is named; a plan whose last plane ends at or before the cap gives no
  line; a cap before the first plane says "before the first of N planes".
- The holds counted are the host's plan `names` (enabled, `when` met), not `ask`. With no estimate (no
  shutter, no bounds) the host's own line is kept.

**The estimate against day 10 (DERIVED from the B5 record, MEASURED in a unit test).** At 13:39:54 the
cap was 948.6 s ahead. The desktop's estimate puts it **during plane 52**; on the rig, plane **54** was
being taken (`hold_marked` `from_plane: 54`). The estimate is 2 planes early (about 37 s): it gives B5
18.3 s a plane on average (21.3 min for 70), the rig took 17.8 s (planes 1 to 53 in 942 s from 13:40:00),
and the Start itself came 2 s after the reading. The time of release in the line is the row's own cap
(13:55:42), not an estimate. Early is the safe direction: the owner is warned a little before the fact.

**Why main gave no line (ARGUED, not measured).** The host computes its line (`hold.rs` `Holds::plan`)
from its own per-plane `cycle`; for B5 its `caps` were empty at 13:39:54 (`B5.log`, `view-before-start`).
For no line, the host's cycle must have fit all 70 planes into the 948.6 s left, under 13.5 s a plane,
against the 18.3 s the desktop's own figure uses. The host is not changed here.

## 3. At the cap: the plane

The plane comes from the run's journal on this PC (`events.jsonl`, `hold_marked` with reason `cap`):
`capture-client.rs` `read_cap_marks()`, in the client's thread with the receiver's other reads (every
2 s), only while the host shows a row ended `cap`; it reads the capture being written and the three
newest completed and stopped runs, each again only when its length changed. `cap_plane()` takes a mark
of the same hold within 5 minutes of the row's cap. Until the journal line has arrived the line says
the cap and its time without a plane. Test `the_runs_journal_gives_day_10s_mark_from_plane_54` reads
B5's own line (sequence 495 of `caps\day10\stack-1797543597643-115392\events.jsonl`) from a run folder
and finds plane 54 (MEASURED).

## 4. Evidence

**Failing input on main (MEASURED on the rig, day 10, candidate 18 = main's code for these paths).**
`rig-night/results/day10/B5.log`, `view-before-start` (13:39:54): `"caps": []`, `"ends": "14:01"`;
rig-day10.md: the desktop's hold lines went from "Heating held until 13:55" to "Heating released".

**Offscreen renders** (`scripts/strehl-control.py --exe <build> screenshot --route capture
--capture-fixture <f> --size 1440x1600`, scratch `LOCALAPPDATA` and catalog, the GPU lock held; exit 0
each). New fixtures: `plan+cap-kept` (B5 as at 13:39:54: 70 planes 58000 to 59173 at step 17, 2.5 s
four-shot, the ladder every second plane at 1/8 s and 1/80 s, managed power off; Heating kept, held 74
min, its cap 948.6 s ahead; the host's `caps` empty as on day 10), `plan+cap-inside` (the cap 40 min
ahead), `plan+cap-fresh` (a fresh Heating, settle 900 s, cap 90 min; B5's exposure over 300 planes, 1.5
h), `flight+capped` (Heating released by its cap 30 s ago, the journal's mark at plane 54). Renders in
`C:\strehl-scratch\impl\cap-words\shots\` (`on-*`, `off-*`; `pair-*` are the holds rows at native pixels,
off left, on right). VERIFIED by inspection:

| Fixture | `STREHL_CAP_WORDS=off` (main's words) | On |
| --- | --- | --- |
| `plan+cap-kept` | no cap line | the kept line of section 1, "during plane 52 of 70", in the warning colour under "Heating held for the capture" |
| `plan+cap-inside` | no cap line | no cap line |
| `plan+cap-fresh` | no cap line | the fresh line of section 1, "during plane 247 of 300" |
| `flight+capped` | "Heating released" | "Heating released by its 90-minute cap at 16:23: the stack is not held from plane 54", wrapped on two lines in the in-flight column |

**Off equals main, pixel for pixel (MEASURED).** The existing fixtures `plan+holds`, `plan+holds-kept`,
`flight+holds`, `plan+holds-c8b`, `plan` and `flight+done`, rendered by candidate 18's package
(`integration\c18\package2\Strehl.exe`, desktop-4cb376ae6fe46497) and by this branch with
`STREHL_CAP_WORDS=off`: **6 of 6 identical** (`cmp.py`, RGB difference, no differing pixel). With the
words on, `plan+holds-kept` differs (the fixture's fabricated host line "after plane 212 of 300" is
replaced by the desktop's own estimate, which finds its 96-plane plan inside the cap: no line) and
`plan+holds` and `plan+holds-c8b` differ only in a 5 px scroll bar (the same, in the rig panel below
the fold); `flight+holds`, `plan` and `flight+done` are identical. (A first comparison read every pair
identical: PIL's `getbbox` on RGBA looks at alpha only; fixed to RGB before these numbers.)

**Unit tests** (`capture-hold-cap-tests.rs`, 12; `run-events-tests.rs`, one changed): a plan ending
exactly at the cap gives no line, 1 ms more gives the last plane, a plane's end exactly at the cap names
the next; a hold already past its cap, and a cap inside a standing hold's settle, fall before the first
plane; a fresh hold counts its warm-up before and its settle inside; B5 timed as the plan view times
it, plane 52; the kept and fresh lines; no line with no hold configured, with the hold switched off, or
not taken by the plan; no estimate keeps the host's line; the words at the cap with and without a plane,
and a mark far from the cap ignored; the journal parse; day 10's journal line from a run folder, read
again when it grows, and nothing read with no capped row; only `off` turns the words off; the report's
summary on and off.

| Check, at 4a0156a04 (Windows, debug, `CARGO_BUILD_JOBS=4`, line-tables debug info, NASM on `PATH`) | Result |
| --- | --- |
| `cargo test --locked -p strehl-ui` | **1976 passed**, 63 ignored, exit 0 ("Compiling strehl-ui") |
| the same with `STREHL_CAP_WORDS=off` | **1976 passed**, 63 ignored, exit 0 |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 ("Checking strehl-ui") |
| `cargo fmt -p strehl-ui -- --check` | exit 0 |

Two other runs each failed one timed test outside this lane's code and passed on the rerun:
`frame_trace::tests::a_run_injects_due_events_at_their_targets_and_writes_once` (on; 3 of 3 alone, exit
0) and `app::agent::export_tests::agent_export_defaults_beside_photo_and_folder_change_invalidates_revision`
(off, against the binary that still held a throwaway debug test, see below; the clean off run passed).
Two suite runs (one on, one off) used a binary that still held a throwaway debug test: its file had
been restored with an older mtime, so Cargo did not rebuild. The mtime was refreshed and both runs
repeated ("Compiling strehl-ui" seen); the numbers above are from the clean runs.

`scripts/check-defaults.py`: `STREHL_CAP_WORDS` is declared (on by default as a bug fix; `off` main's
words). The script exits 1 on this branch for 14 undeclared names in the engine crates (none this
lane's) and its own partition count; not compared with main.

## 5. Not done, and what needs a decision

- **The phone page.** Its row word for a released hold ("Heating released", `holdWord` in
  `crates/strehl-capture/web/app.js`) has no reason. The page is served by the host: changing it is a
  Pi payload, the root's decision. Not touched.
- **Not shown on a live host.** Fixtures and unit tests only; no desktop ran against a host at a real
  cap. The journal line reaches the PC with the receiver's transfer; how soon after the cap was not
  measured (until it arrives the line names no plane).
- **The fresh estimate** has not met a rig case. The plan view's "Ends about" (main's) does not count a
  fresh hold's settle; the cap line does, so the line can name a time before the shown end by up to
  the settle. Left as it is (not this lane's line).
- **A host whose estimate and the desktop's disagree:** the desktop's wins while on (it is the time the
  owner sees). On B5 it was 2 planes early; a case where it is late, hiding a real cap, was not found
  or sought.

## 6. Files touched (for the lane `impl/no-drop` beside this one)

`crates/strehl-ui/src/capture-hold-cap.rs` (new), `capture-hold-cap-tests.rs` (new), `capture-holds.rs`
(the module, `View::plan_names`, `View::plan_cap_words`, `held_words`, their three call sites),
`capture-client.rs` (`Snapshot::cap_marks`, `CapMark`, `cap_marks_of`, `cap_mark_folders`,
`read_cap_marks`, a `HashMap` import, and three lines in `run`'s receiver block after `in_progress`),
`capture-fixture.rs` and `capture-station.rs` (`load_fixture`: the four fixtures), `run-events.rs` and
`run-events-tests.rs`, `scripts/check-defaults.py`. Nothing on the hold request path or in
`Connection::send` or its callers. No saved state, no setting, no host file.

## 7. After the review

Review: [cap-words-review.md](cap-words-review.md) on `impl/review-cap-words` (88cde41f0), "fit after
changes", merged into this branch first (2f65d719a) with its tests. Code: fc94203e2. Sections 1 to 6
above describe the first build; the words below replace those of section 1.

### 7.1 What changed

| Finding | Change (`capture-hold-cap.rs` unless named) |
| --- | --- |
| R1: a kept hold told "release it now" when a fresh hold would be capped too | `plan_cap_lines` also times the hold as a fresh one (the entry's full settle, its limit as set now). Release-now is offered only when that fresh hold lasts the plan; otherwise "split the stack, or raise" its limit |
| R2: "raise its cap" names nothing | the limit is named where it is set: a hold made in the desktop (`defined: ui`), `raise its "At most, min" (now 100) in the rig settings` (the form's own label); a hold defined in the camera host's holds file, `raise this hold's limit (max_minutes, now 90, in the holds file on the camera host)`, plainer first and the exact name second (the root's words, 2026-12-17; the desktop cannot change a file hold) |
| R3: the plane stated as a fact | "about plane N of M". A kept or standing hold's time is its fixed cap, "at 13:55"; a fresh hold's, "at about 17:54" |
| R4: the journal parsed whole every 2 s | `capture-client.rs` `read_cap_marks`: each journal read from where the last read ended, whole lines only (a partial last line waits); one that shrank is read from its start; only lines naming `hold_marked` are parsed (`cap_marks_of`); and `cap_marks_complete` stops all reading once every capped row has its mark |
| R5: "its 1 minute count" | "its 1 minute counts", "its 90 minutes count" |
| Root: "the stack is not held from plane 54" | "Heating released by its 90-minute cap at 13:55: planes from 54 on were shot with the heating free"; the minutes are the hold's own (its hold-on to its cap), the entry's only when the row lacks them |

The words now (the fixtures of section 4 rendered again, `scratch\cap-words\shots\pair-*`, off left,
on right):

- Kept hold, plan past the cap, a fresh hold would last it: "Heating will be released at 17:34, about
  plane 52 of 70: it has been held 74 of its 90 minutes; release it now and Start holds it afresh after
  its settle, or split the stack".
- Kept hold, a fresh hold capped too (day 10's B5 over 300 planes): "Heating will be released at 13:55,
  about plane 52 of 300: it has been held 74 of its 90 minutes, and held afresh it would reach its limit
  too; split the stack, or raise this hold's limit (max_minutes, now 90, in the holds file on the camera
  host)".
- Fresh hold: "Heating will be released at about 18:49, about plane 247 of 300: its 90 minutes count
  from when it goes on, its 900 s settle included; split the stack, or raise this hold's limit
  (max_minutes, now 90, in the holds file on the camera host)".
- At the cap: "Heating released by its 90-minute cap at 17:18: planes from 54 on were shot with the
  heating free".

### 7.2 R3: why the demo host is so far off, and whether the estimate can do better cheaply

The estimate is the A7CR timing model (`strehl_capture::timing::initial_plane`: each exposure plus about
0.55 s, plus 1.0 s a plane; the highlight groups by `highlight_group`), the one the plan view's minutes
use. The demo host's simulated camera has no such costs and takes a plane far faster: the review's run
marked plane 250 where the line said 34, and this lane's run plane 270 (MEASURED, below). On the rig the
model was 3.7 % slow (plane 52 for 54). The host's own line uses the same model without the highlight
groups (`session.rs` `cycle_estimate` = `initial_plane` only), which is why it gave none for B5: 70
planes at its 13.2 s fit the 948.6 s left (VERIFIED by reading; the shortfall ARGUED, not measured).

Better cheaply? Before Start there is no measured pace for this plan: the camera, exposure, ladder and
link of the stack about to start are what the model prices, and a past stack's pace transfers only when
all of these match. Once in flight the flight view already measures this stack's own pace ("6.2 s a
plane"), and a line "Heating will be released at 13:55, about plane 54 at this stack's pace" during the
capture would cost a few lines. **An idea, not built:** the root's decision (2026-12-17) is that step 7
promised the line before Start and the words at the cap, and the owner asked that support work on the
hold stay within what was promised. The plan view keeps "about", and the record says why. The review's R6
(retakes and a slower link are outside the estimate, so a stack timed inside the cap can still cross
it) stands as a note.

### 7.3 R4: the client thread, on against off (MEASURED, indicative)

- `cap-words/live-cap.py` (the review's script, its plane check widened to the new words), debug
  binaries of this code (`scratch\cap-words\bins2`), the demo host with Heating capped at 1 minute, a
  1500-plane stack, the 2.7 MB journal from the owner's library copied to scratch and grown every 0.5 s:
  **on: 114 state reads in 40 s, median gap 348 ms, longest 387 ms; off: 117 reads, median 344 ms,
  longest 377 ms** (the review at 866e42c13: on 463 and 924 ms, off 360 and 387 ms). Result in
  `cap-words/live-cap-result.json`. In that window the live run's mark had been found, so no journal
  was read (the stop of R4).
- The read itself, the review's ignored test (`REVIEW_JOURNALS` = three journals copied to scratch, 5.4
  MB in all; `cargo test --locked -p strehl-ui -- --ignored review_time_read_cap_marks --nocapture`,
  exit 0): first read of all three **68 ms**; a re-read after the 2.7 MB journal grew, worst of 10
  **4.0 ms** (the review: 486 ms for 13.7 MB, and 96 ms). In `cap-words/read-cap-marks-timing.txt`.
- At the cap in that run: the row `ended: cap` 61.0 s after Start; the words named the cap 0.26 s after
  the row was first read, and the plane ("planes from 270 on were shot with the heating free", the
  journal's 270) 2.1 s after. The line before Start: "Heating will be released at about 17:12, about
  plane 34 of 1500: its 1 minute counts from when it goes on; split the stack, or raise max_minutes (now
  1) in its holds file on the camera host" (the wording before the root's last change).
- Debug builds; a quiet machine (no other build or test running). Indicative only, not a performance
  claim.

### 7.4 Checks (fc94203e2's code)

| Check | Result |
| --- | --- |
| The review's two failing tests (R1, R5) | pass (they failed at 866e42c13, exit 101, per the review) |
| `cargo test --locked -p strehl-ui -- holds::cap` | 17 passed, 1 ignored (the timing), exit 0 |
| `cargo test --locked -p strehl-ui` | **1981 passed**, 64 ignored, exit 0 ("Compiling strehl-ui") |
| the same with `STREHL_CAP_WORDS=off` | **1981 passed**, 64 ignored, exit 0 |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 ("Checking strehl-ui"); a first run failed on `before_start_line` unused outside the tests, now `#[cfg(test)]` |
| `cargo fmt -p strehl-ui -- --check` | exit 0 |
| Off against candidate 18's package, six existing fixtures | 6 of 6 identical, rendered back to back (a render a minute apart differed only in the flight view's clock) |

New tests: `a_kept_hold_capped_afresh_too_is_offered_only_what_helps` (R1, R2: file and form limits,
and release-now back when the limit is long enough), `a_one_minute_cap_counts_and_ninety_count` (R5,
"about plane"), `the_journal_is_read_by_its_new_whole_lines_and_no_more_once_marked` (R4: a partial
line waits, the offset, nothing read when nothing new, a shorter file read again, complete only with
every capped row's mark).

### 7.5 Files touched after the review

`crates/strehl-ui/src/capture-hold-cap.rs`, `capture-hold-cap-tests.rs`, `capture-client.rs`
(`cap_marks_of`, `cap_marks_complete` (new), `read_cap_marks`, and the receiver block's cap-marks lines,
now six), `scripts/check-defaults.py` (the evidence text), `experiments/frontier-impl-2026-12-10/
cap-words/` (`live-cap.py`, its result, the timing). Nothing in `Connection::send` or its callers.

### 7.6 The root's last wording change (2026-12-17)

A file hold's limit is said plainer first, the exact name second: "split the stack, or raise this
hold's limit (max_minutes, now 90, in the holds file on the camera host)". The desktop-made hold's words
are unchanged. Rerun: `cargo test --locked -p strehl-ui -- holds::cap`, 17 passed, 1 ignored, exit 0
("Compiling strehl-ui"); the four fixtures rendered again (`plan+cap-fresh` shows the new words). The
in-flight pace line of 7.2 stays an idea, not built.

### 7.7 The second look's notes (S1 to S3)

Review: "Second look" in [cap-words-review.md](cap-words-review.md) (50c232a58), fit to integrate at
adc63c821 with three notes, merged here first (11b69cffe) with its tests.

- **S1.** A held hold keeps the cap it went on with, so a longer limit helps it only once it is
  released and held afresh. Its line now ends "..., then release it now so Start holds it afresh". A
  fresh hold takes the limit as set when it goes on: for it the longer limit alone is enough, and its
  line is unchanged. The reviewer's assertion that such a line contains no "release it now" is replaced
  by two that state S1: not the release-now remedy alone, and ending with the release after the longer
  limit.
- **S2.** Every other hold line gives the name as written ("Heating held until 13:55", "Heating
  released", "Heating: releasing"; none lower-cases it). The words at the cap first followed that rule
  ("planes from 54 on were shot without Heating held"); the root then chose words with no name in the
  second half, which read the same for any hold: "planes from 54 on were shot after the release".
- **S3.** `read_cap_marks` keeps, with each journal's offset, up to 256 bytes at its start and as many
  just before the offset (`journal_fingerprint`, two small reads a cycle). A journal whose bytes there
  changed (replaced by other content) is read again from its start; one replaced by a longer copy of
  itself (the receiver's) or grown is not. A fingerprint that cannot be read is tried again next cycle,
  with nothing re-read. The reviewer's assertion passes.

The final words (VERIFIED by the tests and renders; times and planes as in day 10's B5):

| Line | A hold defined in the camera host's holds file | A hold made in the desktop |
| --- | --- | --- |
| Kept hold, release offered | "Heating will be released at 13:55, about plane 52 of 70: it has been held 74 of its 90 minutes; release it now and Start holds it afresh after its settle, or split the stack" | the same |
| Kept hold, a fresh one capped too | "Heating will be released at 13:55, about plane 52 of 300: it has been held 74 of its 90 minutes, and held afresh it would reach its limit too; split the stack, or raise this hold's limit (max_minutes, now 90, in the holds file on the camera host), then release it now so Start holds it afresh" | "... and held afresh it would reach its limit too; split the stack, or raise its "At most, min" (now 100) in the rig settings, then release it now so Start holds it afresh" |
| Fresh hold | "Heating will be released at about 18:56, about plane 247 of 300: its 90 minutes count from when it goes on, its 900 s settle included; split the stack, or raise this hold's limit (max_minutes, now 90, in the holds file on the camera host)" | "...; split the stack, or raise its "At most, min" (now 100) in the rig settings" |
| At the cap | "Heating released by its 90-minute cap at 13:55: planes from 54 on were shot after the release" | the same |

Checks at this code (Windows, debug, `CARGO_BUILD_JOBS=4`, line-tables debug info, NASM on `PATH`):

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-ui -- holds::cap` | 22 passed, 1 ignored, exit 0 ("Compiling strehl-ui"), the reviewer's five second-look tests among them |
| `cargo test --locked -p strehl-ui` | **1986 passed**, 64 ignored, exit 0; no failing test |
| the same with `STREHL_CAP_WORDS=off` | **1986 passed**, 64 ignored, exit 0 |
| `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 ("Compiling strehl-ui") |
| `cargo fmt -p strehl-ui -- --check` | exit 0 |
| Off against candidate 18's package, the six existing fixtures, rendered back to back | 6 of 6 identical |
| The four new fixtures, on and off | rendered, exit 0 each (`scratch\cap-words\shots`) |
