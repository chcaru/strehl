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
