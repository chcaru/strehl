# Review of lane step-offer: the measured step, offered in Capture

Independent review of [step-offer.md](../step-offer.md) at f3208cddf (code f52084a6c, look a9eecff4e).
Worktree `C:\strehl-scratch\impl\wt\review-step-offer`, branch `impl/review-step-offer`. No product code
changed: the reviewer's tests are in `crates/strehl-ui/src/capture-step-offer-review-tests.rs` (five
`#[ignore]` tests that assert what the brief asks for and fail at f3208cddf, two probes), scripts and
results in [step-offer/](step-offer/).

## Verdict

**Fit after the named changes.** Off is identical for every input I could build, the step offered is
C2's own rule, nothing is applied unasked, and rule 56 holds with files the lane did not try. But "Use is
the owner typing the values" does not hold after the next calibration (D1, D2), "in use" is inferred
from equality rather than from Use (D3, D4), a stale calibration still offers (D5), and three pieces of
wording say more or less than is true (D6 to D8). Each has a small change, named below. D9 is a question
for the root, not a defect. The follow-up e7e17e7ea keeps off identical (pixels, values, words) and makes
N one number in every place, but fixes none of D1 to D5; it softens D6 and leaves D7 and part of D8
(section "The follow-up commit e7e17e7ea"). The verdict holds for e7e17e7ea.

## Defects, in order of weight

Every D test is in the review test file; `cargo test --locked -p strehl-ui --bin strehl-ui --
step_offer_review --include-ignored` exits 101 with all five failing for the reason in its message
(VERIFIED, [results/test-review-4.txt](step-offer/results/test-review-4.txt)). The lane's own binary and
mine agree on the line's words in the fixtures (MEASURED, screenshots below).

**D1. Use does not hold the Start and End it moves; the next calibration moves them back in.**
Input: option on, calibration offering step 12, Use (host: 37,053 to 37,817, step 12), then a later
calibration of the same subject. Result: the host holds step 12 (held) with Start 37,087 and End 37,783,
the calibration's own bounds, which the planner says are too close for the subject's ends to be seen in
focus at step 12. The line re-offers ("Start and End 68 units further out ... about 1 minute more"), so it
is not silent on screen, but the next Start sends step 12 on the narrow ends unless the owner presses Use
again. `UseStepOffer` sets only `held.step`; marking by hand (`MarkStart`) and X57's `UseBounds` ("as if
set by hand") set `held.bounds`. VERIFIED (`d1_a_later_calibration_keeps_the_ends_use_set`).
Smallest change: in `PlanIntent::UseStepOffer`, set `self.held.bounds = true` when `change.bounds` is
`Some`, as `UseBounds` does.

**D2. The groups' spacing Use sets is lost at the next calibration, and the line then says "in use".**
Use sends groups every plane (every 2 at step 7 spaced to step 12), but does not hold the exposure. A
later calibration's fill sends its advice with groups every 2 planes again (`fill_with` with only the
step held: VERIFIED). The host then has step 12 with groups 24 units apart in focus, the spacing C2's
rule exists to prevent, and `view` compares the groups with the host's step (12), not the
calibration's, so it reads "MEASURED STEP · IN USE / Step 12 from the measured depth." VERIFIED at the
fill and the view (`d2_after_a_later_calibration_the_groups_are_not_said_in_use`); not end to end: the
host simulator did not take the advice's groups in my run (its plan's `highlight` stayed null), so the
two halves are joined by reading `apply_plan`, ARGUED. Smallest change: keep the calibration's step and
groups' spacing in `Offer` and work `every` out against them in `change`; or hold the exposure on Use.
Whichever, the in-use test must include the groups.

**D3. "In use" without Use.** Input: option on, offer of step 12 not answered; the owner sets step 12
and marks 37,053 and 37,817 by hand (here from the host, as the phone page would). Result: the block
reads "MEASURED STEP · IN USE", the offer's `answer` is null, and the column's step marker becomes the
offer's, so the review card and Accept all no longer offer the calibration's step. VERIFIED
(`d3_in_use_only_after_use`). Smallest change: `State::InUse` only when `offer.answer == Some(Used)`, and
the column's values overridden only then (see D6 for whether at all).

**D4. A measured step equal to the calibration's own is shown as a block "in use", unasked.** When
`choose` returns the calibration's step, `decide` returns `Planned` at once (no ends or 10 % check), so
`measured_step` offers it, and the view finds nothing to change. Input: width 11.67 units (step 6, the
fixture's own). Result: "MEASURED STEP · IN USE / Step 6 from the measured depth." straight after the
calibration. The same happens with tiny held marks (span 3 units: C2's seven-frame floor sets the
calibration's step). VERIFIED (`d4_a_measured_step_equal_to_the_calibrations_offers_nothing`;
`review_probe_held_marks` first run). Smallest change: in `measured_step`, return `Err("the measured
step is the calibration's")` when `choice.step == choice.today`.

**D5. A stale calibration still offers.** Input: offer suggested, then the subject outline changes (the
review card says "The outline changed after the survey: calibrate again"). Result: "Use step 12" is
still offered from the old survey. The same `v.stale` covers an aperture without a known offset and a
lamp still settling. VERIFIED (`d5_no_offer_from_a_stale_calibration`). Smallest change: no view (and
`answer_step_offer` refuses) while `pass_view`'s `stale` is `Some`.

**D6. In use, the screen says the plan is the calibration's.** With the offer in use the column's values
are replaced by the offer's, so the review card reads "THE PLAN IS THE CALIBRATION'S · 37,053 - 37,817 ·
step 12" with a green mark, and Start, End and the step carry "from the calibration". The calibration
gave 37,100 to 37,764 and step 6 in this fixture. MEASURED
([in-use-1680](step-offer/shots/in-use-1680-inspector.png), lane binary c94d8531...). Smallest change:
do not override `v.values`; let the card list the step as differing, with a clause that the step is the
measured one the owner chose. The lane's coming commit promises a clause on the card: judged below.

**D7. "Start and End 68 units further out" is the total.** Each end moves 34 (37,087 to 37,053 and
37,783 to 37,817; the lane's own test asserts both). In the `plan+step-offer` fixture it reads "100
units" for 47 and 53. An owner reads each end 68 (100) out. DERIVED from the lane's test values.
Smallest change: "Start N lower and End M higher" or "Start and End each about N units further out".

**D8. The cost sentence confines the loss to the brightest areas.** "A coarser step saves planes and can
cost a little fine detail in the brightest areas." The reviewed test (reviews/step-pair.md, verdict) lost
1.2 to 2.0 % of B2 and about 4.3 % of B3 over the whole picture, more in bright tiles, one subject. Say
"can cost a little of the finest detail, most in the brightest areas". The heading "SUGGESTED" reads as
a recommendation; "OFFERED" (or the heading alone) does not. Below the block the existing line "Steps up
to 9 keep the detail (width / 5); finer adds only time" contradicts it (the lane raised this). ARGUED.

## Question for the root (not a defect)

**D9. Held marks suppress the offer.** When the owner set Start and End with "Mark start here" and "Mark
end here" (or X57's reuse), `held.bounds` is true, C2's planner never moves the owner's marks, and
nothing is offered, even with the marks exactly where the calibration would put them: `why` = "Step 6
kept: step 12 needs Start at 37053 or lower and End at 37817 or higher". VERIFIED
(`review_probe_held_marks`). C2's rule was made for an automatic planner; Use already moves ends with
the owner's consent and says so. Marks from the rail's keys, a rail drag, the phone page or "Use the
subject's" are not held, so the owner sees the offer only with some ways of marking. Which the owner
uses is UNVERIFIED.

## What I could not break

- **Off is identical** (VERIFIED). With the option off and the settings folder holding a file main never
  reads (`{"offer":false,"later":1}`, `{not json`, `{"offer":"yes"}`), the fill, the line (null), the
  host's plan and the file's bytes are as without it (`review_probe`). The one difference: a damaged or
  wrongly typed file puts a "failure" notice naming the file on the Capture screen (round trip below),
  as the lane designed; main shows none. Nothing writes the file at load or on a calibration. The lane's
  `off_digest` compares the fill, words and host plan in the simulator but never runs the survey, so it
  cannot see the survey's command line, the only engine-facing change: mutation B below
  (`measures_width` always true, 25 more decodes a calibration with the option off) fails no lane test.
  By reading, `measures_width()` with the option off is exactly `coherent_step()`, main's argument.
  ARGUED; worth one test of `tools::measure_args` with the option off.
- **Use against the same values by hand** (VERIFIED, `review_probe`): the host's plan after Use and after
  `UseSubjectBounds` plus `SetStep(12)` is byte-identical JSON. No new command, field or journal entry
  reaches the host; the offer and its answer live only in the desktop's memory. The difference is the
  desktop's held flags (D1, D2).
- **Nothing applied unasked** (ARGUED, code read): `UseStepOffer` is pushed only by the block's button
  and `step_offer {answer:"use"}`, both gated on a shown, suggested view; Accept all applies the
  calibration's values through `TakeCalibrated`, never the offer; no schedule, re-stack or second path
  pushes it. The calibration's own fill is unchanged with the option on (lane test, re-run: pass).
- **The planner's rule**: 23.1 units gives 0.6 W = 13, five-frame bound floor(0.56 W) = 12, so 12 is C2's
  number (DERIVED). No lens, camera or subject constant in the rule or the words. A finer measured step
  than the calibration's never passes the 10 % rule, so "A finer step ..." appears only against an owner's
  coarser held step (ARGUED).
- **Rule 56** (VERIFIED, [results/roundtrip-review.jsonl](step-offer/results/roundtrip-review.jsonl),
  `python -I roundtrip-review.py --lane <copy of lane strehl-ui.exe c94d8531...> --installed <copy of c16
  Strehl.exe 86dd48a3...>`, exit 0): a NEWER build's file `{"offer":true,"offer_rule":"v2","later":
  {"x":1}}` is left byte for byte by the installed build, read on by the lane with no notice, and both
  unknown fields survive the lane's save; a damaged file and `{"offer":"yes","later":1}` are left by the
  installed build, read off by the lane with a notice naming the file. Minor: turning the option on then
  writes `{"offer":true}`, dropping `later` from the wrongly typed file (its load fell back to defaults).
  This also shows the notice channel carries such a notice, the lane's own weak point.

## The lane's tests

Mutations by [mutate.py](step-offer/mutate.py), applied together, one build, then restored
([results/test-mutated.txt](step-offer/results/test-mutated.txt), exit 101, VERIFIED):

| Mutation | Fails |
| --- | --- |
| A: Use does not set `held.step` | `the_measured_step_is_offered_used_and_kept_through_the_interface` (line 699) |
| B: `measures_width()` always true | nothing (gap, above) |
| C: "every plane" worded otherwise | `the_line_says_the_step_the_planes_the_ends_the_groups_and_the_cost` |

By reading (ARGUED): `off_nothing_is_offered...` fails if a missing file loads as on or the view loses
its `on` filter; `on_a_finished_calibration...` fails if the offer touches the fill or the words change
(the lane showed it failing on main); `on_without_a_usable_width...` fails if `why` is not set;
`a_missing_file_is_off...` fails if `other` loses its `flatten`; `in_use_kept_and_moved...` fails if Keep
stops hiding the line or the aperture shift is dropped; `without_marks...` fails if unset marks are
treated as set. `off_digest` asserts nothing: it is an input to a manual comparison.

Whole crate with the review tests: `cargo test --locked -p strehl-ui` exit 0, 1915 passed, 66 ignored
(61 + my five); `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` exit 0;
`cargo fmt -p strehl-ui -- --check` exit 0 after rustfmt of my file (the lane's files had no diff).
"Compiling strehl-ui" on each build ([results/](step-offer/results/)). Builds: `--locked`, jobs 4, no
incremental, line-tables debug, NASM on PATH, target in scratch.

## The look

Offscreen only, `scripts/strehl-control.py screenshot`, lane binary c94d8531..., fixtures
`plan+step-offer` and `plan+step-offer-used`, option on, scratch settings and LOCALAPPDATA
([shots-review.py](step-offer/shots-review.py)). At 1680, 1440 and 1060 wide the inspector column is the
same width, the block wraps inside it, nothing is clipped, and the buttons fit
([suggested-1060](step-offer/shots/suggested-1060-inspector.png),
[in-use-1680](step-offer/shots/in-use-1680-inspector.png); the 1440 crops were looked at and not kept). At
900 tall the
block is below the fold; it adds about 120 px and pushes Exposure further down the scroll, as any row
does; Start stack stays pinned. The block's lower rule meets the focus strip's top, so the two read as
one (nit). Focus order follows layout (Use, then Keep mine, then the option): ARGUED from the code; the
offscreen path cannot tab.

## Stale states (brief item 4)

| After Use, then | Next Start sends | Words |
| --- | --- | --- |
| a calibration, other width | step 12 (held), the calibration's ends | new offer, suggested (true) |
| the same width again | step 12, the calibration's narrower ends | re-offered (D1); groups lost (D2) |
| subject outline or aperture stale | the plan as it is | still offers Use (D5) |
| camera reconnect (marks cleared) | refused until marked | offer names Start and End (ARGUED) |
| step edited by hand | the owner's step | offered again, suggested (lane test) |
| option off while in use | step 12, held | no block; card says the calibration's (D6) |
| desktop restarted | step 12 as the host holds it | no block until the next calibration (ARGUED) |
| plan set from the phone page | what the phone set | "in use" if it equals the offer (D3) |

## The follow-up commit e7e17e7ea

One commit on f3208cddf: the block's words, the review card's heading in use, no block for a finer
measured step, no cost sentence at or below the table's edge, and `guide::detail_edge` shared by the
table's added row, the line under it and the block. Reviewed by diff and by running it (sources of
e7e17e7ea plus my test file, then restored; binaries: the lane's refreshed `strehl-ui.exe` ff51b9e3...
and `base\` b8947b03..., copied to scratch).

- **Off stays identical** (MEASURED, [results/off-pixels-e7e17e7ea.jsonl](step-offer/results/off-pixels-e7e17e7ea.jsonl),
  the lane's `shots.py --base --lane`, fixtures `plan`, `plan+calibrated`, `plan+readout`, at 1680, 1440
  and 1060 by 1800, no option file). Every pair is identical outside the inspector body; inside, the
  lane's rows are main's moved down 35 rows (the option's row), at most 2 of 255 in any channel, except
  two pairs whose larger differences are clock text ("Calibrated 15:59" against "15:58", "Ends about
  16:20" against "16:19"; the renders crossed a minute), checked by side-by-side crops. ("plan+step-offer"
  pairs are meaningless: main has no such fixture.) By reading: `step_rows` pushes the same expression
  as before; `step_line` formats a `u16` instead of an `f64` with `{:.0}`, the same text for every JSON
  width (JSON has no NaN; widths are under 65,535 x 5); `review_heading` gives the two old strings when
  `measured_in_use` is false, and that is false with the option off (no view). ARGUED.
- **N is one number** (DERIVED, Python with IEEE doubles, as Rust computes): for 5 million widths (every
  0.001 from 0.001 to 3,000, 2 million random widths from 5 to 400, and the neighbouring doubles of every
  multiple of 5 to 25,000) the table's amber rule (`width / step < 5`) never marks step N =
  `detail_edge(width)` (for widths of at least 5) and always marks N + 1. So the row the table adds, the
  line "Steps up to N", the amber rows and the block's "up to N here" agree. All three read the same
  `calibration_result()["width"]`. A fourth place, the step guide panel's "steps up to {:.0} keep it"
  (`capture-guide.rs` line 1255), keeps its own `(w / KNEE).floor().max(1.0)`: the same value, not
  shared (nit).
- **Tests**: whole crate exit 0, 1918 passed, 66 ignored; clippy `-D warnings` exit 0 ("Checking
  strehl-ui"). My five D tests still fail on e7e17e7ea, each for its own reason
  ([results/test-review-e7e17e7ea.txt](step-offer/results/test-review-e7e17e7ea.txt); D2's call given the new
  `edge` argument, `Some(9)`). VERIFIED. So D1 to D5 stand.
- **Words, now** ([e7e-suggested-1060](step-offer/shots/e7e-suggested-1060-inspector.png),
  [e7e-in-use-1060](step-offer/shots/e7e-in-use-1060-inspector.png)): "Step 12 still covers the measured
  depth: 65 planes instead of 96, Start and End 100 units further out ..., about 2 minutes less. It is
  coarser than the steps that keep all the detail (up to 9 here) and can cost a little fine detail in
  the brightest areas." The contradiction with "Steps up to 9" is resolved: the block names the same N.
  D7 stands ("100 units" is the total). D8 stands in part: the loss is still confined to "the brightest
  areas", and "SUGGESTED" is unchanged. New: the plan's own step is no longer named in the line ("65
  planes instead of 96" without "instead of 7"); the table's highlighted row shows it, so this is a nit.
  The cost sentence is now silent at or below N: the reviewed loss was measured at a step above the
  table's edge on one subject, so silence below it is neither shown nor refuted (UNVERIFIED).
- **D6, now**: the heading reads "The plan is the calibration's, with the measured step in use"; Start,
  End and the step still carry "from the calibration" (the calibration gave 37,100 to 37,764 and step 6
  in the fixture). The root's ruling that the values carry the offer's (so Accept all cannot undo a Use)
  is the root's; the two "from the calibration" markers are still untrue in use. Smallest change: in use,
  those markers say "measured step" (or nothing). Because "in use" is still inferred from equality
  (D3, D4), the new heading and the "Accept all takes nothing back" rule now also apply to a step 12 the
  owner set by hand: D3 weighs more after this commit.
- **Finer measured step: no block; same step, ends only: a block without the cost** (lane tests, re-run:
  pass). I could not break either.

## Round 2: the lane's fixes at 601fd798d

The root ruled that Use is the owner setting values by hand and nothing more. The lane's fixes are one
commit, 601fd798d, on e7e17e7ea plus my tests (cherry-picked as 9f55e5031). I merged 601fd798d into
this branch (7e2845b1f), added round-2 tests in
`crates/strehl-ui/src/capture-step-offer-review2-tests.rs` (4f5174ae0) and ran everything against the
lane's head. Binaries for pixels: the lane's `strehl-ui.exe` 8f537fe0... (601fd798d) and `base\`
b8947b03... (main), copied to scratch.

**Verdict: fit after two named changes (R1, R3), both small.** D1 to D9 are closed. Off is still
identical.

### D1 to D9

`cargo test --locked -p strehl-ui --bin strehl-ui -- step_offer measured_step --include-ignored`: my
five D tests now pass un-ignored, beside the lane's new ones
([results/round2-tests-601fd798d.txt](step-offer/results/round2-tests-601fd798d.txt)). VERIFIED. The
lane changed one thing in my tests, and only mechanically: D2's `Offer` gains `today` and `every: None`,
and `view` gains `edge`. D2 still checks what it was written for, because with `every: None` the
spacing comes from `today`.

| Defect | Round 2 | How shown |
| --- | --- | --- |
| D1 ends moved back | closed | `d1_...` passes; Use sets `held.bounds` when it moves them |
| D2 groups lost | closed for a later calibration; see R1 for Accept all | `d2_...`; the lane's end-to-end test passes |
| D3 in use without Use | closed | `d3_...`: no block when nothing would change unasked |
| D4 the calibration's own step in use | closed | `d4_...` |
| D5 stale | closed | `d5_...`; one `pass_stale` for the card and the block |
| D6 card untrue | closed | [r2-in-use-1060](step-offer/shots/r2-in-use-1060-inspector.png): the card lists "the plan holds 12, the calibration gives 6" and both ranges, with Accept all |
| D7 total for each end | closed | "Start 34 and End 34 units further out"; one end alone is named alone (R2 below) |
| D8 wording | closed | "MEASURED STEP · OFFERED"; "a little fine detail, most in the brightest areas" |
| D9 hand marks | closed | `review_probe_held_marks` now offers step 12 with each end's move |

### New behaviour, attacked

- **R1 (defect). Accept all after Use leaves the groups and the exposure hold.** Input: the lane's
  `pass_with` (groups every 2, same base shutter), then Use (step 12, groups every 1, `held.exposure`
  set), then Accept all. The step and the ends go back to 6 and 37,087 to 37,783, and the block reads
  "offered". The groups stay every plane at step 6, though, and `held.exposure` stays true. A later
  calibration therefore keeps the whole exposure. The cause is in `plan::differing`, which compares only
  the shutter and the ISO, not the groups' spacing. So "exposure" is not among the fields Accept all
  takes, and the card never names the groups at all. VERIFIED
  (`r1_accept_all_after_use_leaves_nothing_half_held`, fails). Smallest change: count a different groups'
  spacing (or a held exposure the calibration would change) as an "exposure" difference in
  `differing`, so the card names it and Accept all takes it.
- **(a) The exposure hold.** It matches the ruling, because a hand-set group already holds the exposure.
  But it is wider than the spacing: it keeps the shutter, the ISO, the ladder, Body first and C1's rule
  from every later calibration. The block never says so before Use (R5 probe: the line names "highlight
  groups on every plane", but not "exposure" or "shutter"). After a later calibration with another base
  shutter, the card does list "exposure" as differing (`differs = [bounds, step, exposure]`, host
  shutter kept). So the owner is told, but only afterwards, on the card. A narrower hold would need a
  new held field, or a fill that re-spaces groups against a held step; neither exists. ARGUED.
  Suggested words, at the owner's choice: "highlight groups on every plane (the exposure is then kept
  as yours)".
- **(b) Hand marks** (R2 probe, VERIFIED, nothing narrowed, orientation kept). Marks 37,000 / 37,783
  (wider at Start, narrower at End): "End 34 units further out", and Use gives 37,000 / 37,817.
  Reversed marks 37,783 / 37,087: "Start 34 and End 34"; Use keeps Start as the higher mark (37,817 /
  37,053). Reversed with only the lower one too narrow, 37,900 / 37,087: "End 34" (End is the lower
  mark here), and Use gives 37,900 / 37,053. Equal marks 37,400 / 37,400: the planner falls back to the
  calibration's step, so nothing is offered and there is no block.
- **R3 (defect, minor). A clamped end is still said to put the subject's ends in focus.** Input: lens
  near end 37,070, with the planner needing Start at 37,053. `change` clamps correctly (Start 37,070).
  The line still reads "Start 17 and End 34 units further out so the subject's ends are seen in focus",
  which the clamp has just made untrue on that side. VERIFIED
  (`r3_a_clamped_end_is_not_said_to_see_the_subject_in_focus`, fails). Smallest change: when a clamp
  stops an end short of `ends`, name it ("Start 17 units out, to the lens's near end") and drop the
  in-focus clause, or offer nothing.
- **(c) Accept all** is covered by R1. The lane's own Accept-all test checks only the step and the
  ends, not the groups or the held flags.
- **(d) Keep mine, then the option off and on** (R4, VERIFIED, passes): no line. `tools` keeps
  `answer: kept`. The next calibration offers again.
- **(e) Off-identity.** Pixels (MEASURED,
  [results/off-pixels-601fd798d.jsonl](step-offer/results/off-pixels-601fd798d.jsonl), lane `shots.py`):
  fixtures `plan`, `plan+calibrated` and `plan+readout` at 1680, 1440 and 1060 by 1800 are identical
  outside the inspector body. Inside it, the lane's rows are main's moved down 35 rows, with at most 3
  of 255 in any channel.
  By reading (ARGUED): `pass_stale` is the old expression moved into a method; the step guide's "steps up
  to N" formats the same number; the card's heading is main's again.
  The new `off_the_survey_is_asked_what_main_asks` is a real guard of `measures_width()` (my mutation B
  fails it), but not of the call site. With the call site forced to `true`
  (`tools::measure_args(survey, &run, true)`), all off tests pass, exit 0
  ([results/round2-mutation-b2.txt](step-offer/results/round2-mutation-b2.txt)). VERIFIED. That is a gap,
  not a defect: the call site reads `self.measures_width()` today.
- **Rule 56**: `Setting`, its loader and its file are unchanged, so the round trip was not rerun.
  `tools.step_offer.offer` gains `today` and `every`, an additive change.
- **Whole crate** on the merged head: `cargo test --locked -p strehl-ui` exit 0, 1931 passed, 63 ignored
  (my R1 and R3 among them). Clippy `-D warnings` and fmt `--check` exit 0, with "Compiling strehl-ui"
  ([results/round2-suite.txt](step-offer/results/round2-suite.txt)).
- **A slip of mine, recorded.** One test command ran from the main checkout's directory after I had
  deleted my environment script. Cargo created `target\` there and stopped at the first native build
  (NASM not on PATH). The folder was created at 16:46:45, about 20 seconds before I found it, so it was
  mine. I deleted it with one `Remove-Item -LiteralPath`. The main checkout's `git status` was
  unchanged (`?? day.log` only). The environment script now checks that it is in the worktree. My
  merge commit (7e2845b1f) was made without `-- <paths>`, because git refuses a partial commit during a
  merge. Only the merge resolution was staged.

## Round 3: the lane's fixes at 3258e92a7

The lane's head 3258e92a7 is one commit on 601fd798d plus my round-2 tests (cherry-picked as 31e693aa8;
the lane only removed the two `ignore` attributes). I merged it here (769c754a9), added two R1 attacks in
`capture-step-offer-review3-tests.rs` (88722e0ef) and ran everything on that head. Binaries for pixels:
the lane's `strehl-ui.exe` 661094d5... (3258e92a7) and `base\` b8947b03... (main), copied to scratch.

**Verdict: fit to integrate.** R1, R3 and (a) are closed; (e) is partly closed (a gap in the tests, not
a defect). Off is still identical.

| Item | Round 3 | How shown |
| --- | --- | --- |
| R1 Accept all half-held | closed | `r1_...` passes: step 6, 37,087 to 37,783, groups every 2, nothing held |
| R3 clamped end said in focus | closed | `r3_...` passes: "Start 17 of the 34 units further out it needs, as the lens's travel ends there, End 34 units further out", with no in-focus clause |
| (a) hold not told | closed | R5 probe: the line before Use says "highlight groups on every plane; the exposure is then kept as yours" |
| (e) call site | partly | below |

VERIFIED: `cargo test --locked -p strehl-ui --bin strehl-ui -- step_offer measured_step
--include-ignored` passes every test except one. That one is the lane's ignored test for main's own
hole ("found, not fixed"): a hand-set groups' spacing is never named by Accept all, and that test
fails, as it should.

**R1 attacked again** (VERIFIED, my round-3 tests):
- **Hold set by hand before Use** (`r6_...`, passes): the owner sets the exposure from the picker, and
  `held.exposure` is true. Use spaces the groups every plane. Accept all puts them back to every 2 and
  keeps the owner's hold. `Restore.took_exposure` is false here, as intended.
- **Use, then a hand edit of the spacing, then Accept all** (`r7_...`). I first wrote this expecting the
  hand edit (every 3) to survive. It does not: Accept all sets every 2 and releases the hold. I judge
  this consistent, not a defect. Before Accept all, the card names the difference (`step_offer_shown`
  gives `spacing = (3, 2)`: "Highlight groups: every 3 planes" against "every 2 planes"). Accept all
  then takes what the card names and releases that field's hold, as `TakeCalibrated` does for the
  others. The test now pins this behaviour.
  It differs from main only because main never names a hand-set spacing at all (the lane's "found, not
  fixed"). Without a Use first, the same hand edit is left alone by Accept all.
- **Two Uses in a row**, where the second changes the spacing again: ARGUED only. `Restore` would be
  overwritten with the first Use's spacing and `took_exposure = false`, so Accept all would restore the
  first Use's spacing and keep the hold. This is reachable only if the first Use left groups sparser
  than every plane, and the fill's advice uses every 2 (Body first aside), so I could not build it in
  the simulator. Low weight.

**(e) The survey's call site, forced again** (VERIFIED, one build per mutation, sources restored):
- M1, `calibration_args` passing `true` instead of `self.measures_width()`: fails
  `off_the_survey_is_asked_what_main_asks`. The function the call site uses is guarded.
- M2, the call site rewritten as `tools::measure_args(survey, &run, true)`, bypassing
  `calibration_args`: all off tests pass, exit 0, although it also drops the lamp's rung arguments.
- So the guard holds for the function, not for a rewrite of the call site. That is acceptable: the call
  site is now one line naming `calibration_args`.

**Off once more** (MEASURED,
[results/off-pixels-3258e92a7.jsonl](step-offer/results/off-pixels-3258e92a7.jsonl), lane `shots.py`):
fixtures `plan`, `plan+calibrated` and `plan+readout` at 1680, 1440 and 1060 by 1800 are identical
outside the inspector body. Inside it, the lane's rows are main's moved down 35 rows, with at most 3 of
255 in any channel. By reading (ARGUED): with the option off, `step_offer_restore` is never set
(only Use sets it), `Shown.spacing` is filtered on `on`, and `TakeAllCalibrated`'s additions are
no-ops. `plan::differing` is untouched.

**Whole crate** on the merged head: [results/round3-suite.txt](step-offer/results/round3-suite.txt).

## Not checked

- End to end with highlight groups in the simulator (D2's join is ARGUED; the lane's round-2 test now
  does it end to end and passes).
- Ends past the lens's travel: `step_plan::ends` clamps only to 0..65535; near an end the mark times out
  ("The bound was not reached; it was not marked") and the step is still sent. Shared with C2, ARGUED.
  (Round 2: the offer now clamps to the host's `lens_travel`; see R3 for its words.)
- The native window, smoothness and any rig run (owed by the lane's own record).

## Files

- `crates/strehl-ui/src/capture-step-offer-review-tests.rs` and (round 2)
  `capture-step-offer-review2-tests.rs`, their `mod` lines in `capture-workspace.rs`.
- [step-offer/roundtrip-review.py](step-offer/roundtrip-review.py), [step-offer/shots-review.py](step-offer/shots-review.py),
  [step-offer/mutate.py](step-offer/mutate.py), [step-offer/results/](step-offer/results/),
  [step-offer/shots/](step-offer/shots/).
