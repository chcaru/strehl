# Lane step-offer: the measured step, offered in Capture (option, off by default)

Ledger row `frontier-impl-step-offer-2026-12-16`. Worktree `C:\strehl-scratch\impl\wt\step-offer`, branch
`impl/step-offer`, from main be667efa2. Owner's decision: "Offer the measured step as an option in Capture,
off by default (calibration proposes the step; the owner accepts or keeps their own)", after rig night 7
and its review ([reviews/step-pair.md](reviews/step-pair.md), [step-pair.md](step-pair.md) "After the
review"). Desktop only: no camera host, phone page or engine change, so no Pi payload.

## What the owner sees

- **The option**, the last row of the Depth step, under "4-shot pixel shift" and Settle, as the square
  toggle the other options use: **"Offer the measured step after a calibration"**, with the quiet note
  **"never applied by itself"**. Off by default.
- **With it on, after a calibration that measured the width**, once the calibration's own values are on
  the camera host, a ruled block under the step table (fixture `plan+step-offer`, the fixture's plan at
  step 7, marks 37,100 to 37,764):

  > MEASURED STEP · OFFERED
  > Step 12 still covers the measured depth: 65 planes instead of 96, Start 47 and End 53 units further
  > out so the subject's ends are seen in focus, about 2 minutes less. It is coarser than the steps that
  > keep all the detail (up to 9 here) and can cost a little fine detail, most in the brightest areas.
  > [Use step 12]  KEEP MINE

  The line lists everything Use would set: the planes, each mark's own move (or "Start and End stay where
  they are"; a mark the lens's travel stops short says how far of what it needs, and then no end is said
  to be seen in focus), "highlight groups on every plane; the exposure is then kept as yours" (or every
  N) when their spacing changes, and the minutes by the host's timing, groups counted. The "up to N" is the table's own rule, `guide::detail_edge`
  (sharp depth / 5), one function behind the table's amber rows, the line under the table, the step guide
  panel and the offer; the cost sentence is printed only when the offered step is above N, exactly when
  the table marks its row amber. Without a sharp depth: "It is coarser than the plan's step and can cost
  a little fine detail, most in the brightest areas." No number of one experiment is quoted.
- **When the measured step is not coarser than the plan's step** (test
  `a_measured_step_not_coarser_than_the_plans_is_not_offered_as_one`): finer, no block (the owner's
  coarser step stands). The same step: no block if nothing would change; if the ends or the groups must
  change, the block lists them with no cost sentence ("Step 12 still covers the measured depth: 36 planes
  instead of 31, Start 30 and End 30 units further out ...").
- **Use step 12** is the owner setting those values by hand, nothing more: Start and End moved out (never
  in, never past the lens's travel ends), the step, the groups' spacing, each sent once the camera is
  ready and each held as a hand edit holds it, so a later calibration does not move it. The block then
  reads "MEASURED STEP · IN USE / Step 12 from the measured depth."; the step table's current row is 12,
  amber by its rule; the Depth line reads "... · the marks fit it, with room past each end for step 12.";
  the review card stays true ("Range: the plan holds 37,053 – 37,817, the calibration gives 37,087 –
  37,783 / Step: the plan holds 12, the calibration gives 6", fixture `plan+step-offer-used`). Accept all
  does what it says: it takes the calibration's values, which ends the Use, puts back the groups'
  spacing Use set (the card names it while it stands) and the exposure hold Use took, and the block is
  offered again. "In use" only after Use while the plan still is the offer; a plan equal to the offer by hand
  shows no block.
- **Marks set by hand** are offered too, never narrowed: marks already wider than the ends the step needs,
  the step only, "Start and End stay where they are" (fixture `plan+step-offer-marked`); narrower, each
  mark's move, and Use moves and holds them.
- **Keep mine**: the block goes until the next calibration. Nothing is sent.
- **No block** with no calibration, no width measured, a width the planner cannot use (too shallow, under
  10 % saved), a stale calibration (outline changed, aperture without a known offset, light settling), or
  nothing to change. `capture.tools.step_offer.why` says why, for agents; the owner sees nothing new.
- Screenshots after the review (offscreen, `scripts/strehl-control.py screenshot`, inspector column, 1680):
  [offered](step-offer/shots/after-review-offered-1680-inspector.png),
  [in use](step-offer/shots/after-review-in-use-1680-inspector.png),
  [hand marks](step-offer/shots/after-review-hand-marks-1680-inspector.png). Before the review (words since
  changed): [1680](step-offer/shots/suggested-1680-inspector.png),
  [1440](step-offer/shots/suggested-1440-inspector.png), [1060](step-offer/shots/suggested-1060-inspector.png),
  [in use 1680](step-offer/shots/in-use-1680-inspector.png), [in use 1060](step-offer/shots/in-use-1060-inspector.png).
  Off, main against the lane at 1680: [main](step-offer/shots/off-plan-1680-base.png),
  [lane](step-offer/shots/off-plan-1680-lane.png).

## What was built

| Piece | File |
| --- | --- |
| Setting (own file), offer, line, what Use sends | `crates/strehl-ui/src/capture-step-offer.rs` (new) |
| Workspace: load, offer at the pass's end, the view, survey's `--coherent-width` | `capture-workspace.rs` |
| Depth step: the option row, the ruled block, the Depth line in use | `capture-plan.rs` |
| Intents (`SetStepOffer`, `UseStepOffer`, `KeepStepOffer`, `SetHighlightEvery`), fixtures | `capture-station.rs`, `capture-fixture.rs` |
| Control interface | `capture-control.rs`, `agent-interface.rs`, `app-agent.rs`, `scripts/strehl-control.py` |
| `plan_step` made `pub(crate)` (no change of behaviour) | `capture-measure.rs` |
| Docs | `docs/desktop-control.md` |

- **Saved state** (rule 56): its own file beside `capture.json`, `capture-step-offer.json`, `{"offer":
  true}`; unknown fields kept by a save; a missing file is off; an unreadable file is off and named in the
  workspace error. Written only when the option is changed. Not in `capture-plan.json`: that file is
  hand-set (no desktop writes it today), and a new value of `plan.step` would make the installed build's
  loader turn every planner switch off.
- **How the step is found**: exactly C2's planner (`step_plan::choose` and `decide`: 0.6 of the finest
  width, the five-frame bound, the ends, 20 widths, the 10 % rule) run on the calibration's fill with the
  step not held. No new rule. With C2's own switch on (`plan.step` = `coherent-width`) the planner already
  sets the step and nothing is offered. The survey measures the width when either is on (about 25 more
  decodes on this PC; no more frames on the camera).
- **Nothing of the owner's rig**: no lens, camera or subject in the rule or the words. The fixtures quote
  a 23.1-unit width (the weevil's), only as test data.
- **Control interface** (additive): `set_step_offer {enabled}`; `step_offer {answer: use|keep}`, refused
  with "No measured step is offered now" when there is no suggestion and "The camera is not ready for a
  change" for `use` while the camera is busy; snapshot keys `capture.tools.step_offer` (`on`, `offer`
  with `step`, `bounds`, `answer`; `why`) and `capture.plan_view.step_offer` (`state`, `line`, `use`,
  `keep`, `step`, `bounds`, `ends`, `planes`, `planes_now`, or null); helper `step-offer
  state|on|off|use|keep`; fixtures `plan+step-offer`, `plan+step-offer-used`.

## Phone page and camera host

- The phone page (`crates/strehl-capture/web/app.js`) shows the host's plan step in its status line
  ("start → end · step N") and in its settings form, and knows nothing of calibration. After Use the host's
  plan holds the new step and ends, so the phone shows them as it shows any step set from the desktop.
  Unchanged; consistent. ARGUED (code read).
- `crates/strehl-capture` is not touched (`git diff be667efa2 --stat` lists no file there). VERIFIED.

## Evidence

Builds: `cargo ... --locked`, `CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`, line-tables debug, NASM on PATH;
each run showed `Compiling strehl-ui`. Host: the rig session ran beside it (short stacks); no timings.

| Check | Command | Result |
| --- | --- | --- |
| Lane's tests | `cargo test --locked -p strehl-ui --bin strehl-ui -- step_offer measured_step review_card` | exit 0, 33 passed, 1 ignored (with the reviewer's) |
| Whole crate | `cargo test --locked -p strehl-ui` | exit 0, 1935 passed, 62 ignored |
| Clippy | `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0 |
| Format | `cargo fmt -p strehl-ui -- --check` | exit 0 |
| Same tests on main | main's `crates/strehl-ui/src` plus the test module only | exit 101: 2 passed, 2 failed |
| Off digest, main against lane | `off_digest` printed by both builds, `cmp` | identical, 2 lines |
| Off screenshots, main against lane | `step-offer/shots.py --base ... --lane ...` | see below |
| Round trip with the installed build | `step-offer/roundtrip.py` | passed |

- **Tests fail without the change** (VERIFIED): `capture-step-offer-tests.rs` reads only what main had
  (workspace, the host's simulator, snapshot JSON, the settings folder), so it compiles there. On main's
  sources (`git checkout be667efa2 -- crates/strehl-ui/src` plus the test module's line, then restored):
  the two off tests pass; `on_a_finished_calibration_offers_the_measured_step_and_applies_nothing` fails
  (no line) and `on_without_a_usable_width_nothing_is_offered` fails (no `why`).
  [results/tests-on-base.txt](step-offer/results/tests-on-base.txt).
- **Off is identical, plans and words** (VERIFIED): `off_digest` ends a calibration against the camera
  host's simulator, lets its fill reach the host, and prints the queued fill, the words it set and kept,
  the column's values and held flags, the readout, the strip's summary, the host's plan after the fill,
  the planner's switches as read and the settings folder's files; for no settings file and for C2's switch
  on. Main and the lane print byte-identical lines ([od-base](step-offer/results/od-base.txt),
  [od-lane](step-offer/results/od-lane.txt)): the same commands reach the host, and no file is written.
  Also on both: `off_nothing_is_offered_and_no_file_is_written` (no line, no option file).
- **Off is identical, pixels** (MEASURED, [shots-off.jsonl](step-offer/results/shots-off.jsonl)): main's and
  the lane's release builds, fixtures `plan`, `plan+calibrated`, `plan+readout`, at 1680x1050, 1440x940
  and 1060x900, scratch settings with no option file. In 8 of 9 pairs every pixel is the same except 20 to
  65 in the inspector's scroll bar (its thumb is a little shorter: the body is one row taller). In
  `plan` at 1680x1050 the Depth step's end is on screen: rows above the option's row and everything outside
  rows 813 to 894 are identical; inside them the lane's rows are main's moved down 35 rows, with at most 2 of
  255 in any channel (text at another sub-pixel phase: the row is not a whole number of pixels tall). The
  check can fail: the same comparison flags the moved rows and the thumb. Control: with the option off,
  the lane's `plan+step-offer` (a width the planner can use) and `plan+calibrated` are identical.
- **On** (VERIFIED by test, MEASURED on screen): with the option on and the weevil's width in the fixture
  survey, the calibration's own fill is unchanged (its queue equals the off run's), the host keeps the
  calibration's step, and the line reads as above. Through the interface against the simulator
  (`the_measured_step_is_offered_used_and_kept_through_the_interface`): `use` puts Start 37,053, End
  37,817 and step 12 on the host, nothing refused; the line then reads in use; a later calibration sends
  no step (its words keep "Step") and offers step 12 again; `keep` sends no settings command; both answers
  are refused where nothing is offered; the option off hides the line and saves `{"offer": false}`.
  Unit tests: the file's load, save and unknown fields; the words (no "%", no camera or subject words);
  what Use sends; the aperture's focus offset moving the ends; no marks.
- **Rule 56 round trip with the installed build** (VERIFIED, [rt1.json](step-offer/results/rt1.json)): a
  scratch copy of `C:\strehl-scratch\impl\integration\c16\package\Strehl.exe` (SHA-256 86dd48a3...,
  the package's own) and the lane's build, one scratch settings folder (controller a closed local port,
  scratch receiver config, catalog and LOCALAPPDATA), headless, driven by `strehl-control.py`. The lane
  turned the option on (file `{"offer": true}`); a later field was added by hand; the installed build
  opened Capture with that folder, read its planner's switches as before (`stillness_probe` true from the
  folder's `capture-plan.json`), had no `step_offer` key, and left both files byte for byte; the lane read
  the option back on and, turning it off, kept the later field. Weak part: "no capture notice" was read
  from the snapshot's notices, which this check did not first show can carry such a notice.
- **Isolation**: every desktop ran from a scratch exe with scratch `--capture-settings`, catalog and
  LOCALAPPDATA under `C:\strehl-scratch\impl\step-offer\`; no camera host was started (fixtures, the
  in-process simulator, or a closed port). Nothing reached the Pi, the camera, port 8789 or the owner's
  install. No process of mine was left (checked by path).

## Acceptance (the brief's items)

1. Option next to the step, off by default; off identical in plans, files and pixels, shown by
   comparisons: **pass** (pixels: identical except the option's own row, what it moves, and the scroll
   thumb; see above).
2. Proposal line with what changes and the Start/End move, Use and Keep, nothing unasked, accepted step
   editable and held, later calibration offers again and never overwrites: **pass**.
3. No calibration, no width, or an unusable one: no proposal: **pass** (tests; nothing specific to the
   owner's lens or camera).
4. Words plain, general cost, no experiment's numbers, the square ruled style of the column: **pass**
   (owner's taste judged by the lane, ARGUED).
5. Phone page: unchanged and consistent: **pass** (ARGUED, above).

## Not done, and owed

- **Smoothness (rule 51)**, left to the integration step: no timings today. Owed, on an idle PC, base
  against lane, ABBA, both from the same machine:
  `python scripts/check-smoothness.py run --exe <Strehl.exe> --capture-fixture flight --out <fresh dir>`
  and `python scripts/check-smoothness.py compare <base>\result.json <lane>\result.json`. The change adds
  one row and, with the option on, one block to the plan column; it does no per-frame work beyond building
  the line (the planner runs once at the pass's end; the view compares the plan with the stored offer).
- Not run on the rig: no calibration with the option on has been taken on the camera. The first owner use
  is the first real one.
- The window desktop (native, GPU window) was not opened; screenshots are the offscreen path.

## The root's rulings (after f3208cddf), applied in one follow-up commit

The first hand-back asked two questions: the table's amber mark beside "Use step 12", and the review
card reading "The plan is the calibration's" while the offer is in use. Rulings and what was done:

1. **The amber mark stays; the panel tells one story.** The block now reads the offer as the trade it is,
   against the table's rule printed under it: "Step 12 still covers the measured depth: ... It is coarser
   than the steps that keep all the detail (up to 9 here) and can cost a little fine detail in the
   brightest areas." The 9 is `guide::detail_edge`, the one function behind the table's amber rows and
   its line (the two copies of `(width / KNEE).floor()` in `step_rows` and `step_line` now call it; same
   values: the off digest and off screenshots are unchanged). The trade sentence only above that step. A
   measured step not coarser than the plan's: see "What the owner sees". Tests:
   `the_line_says_the_step_the_planes_the_ends_the_groups_and_the_cost` (edge 9, 12 and none),
   `a_measured_step_not_coarser_than_the_plans_is_not_offered_as_one`, and the simulator test with the
   calibration's 45-unit sharp depth.
2. (Reversed after the review: see "After the review", D6.) **While in use the calibration's values
   carry the offer's step and ends**, so Accept all cannot undo a
   Use, and the card says so: "The plan is the calibration's, with the measured step in use" ("The
   calibration gives, with the measured step in use" when something else differs). Tests:
   `the_review_card_says_when_the_measured_step_is_in_use`,
   `in_use_the_values_are_the_offers_and_the_table_shows_the_step` (`differing` is empty in use).
3. **After Use the table shows the step in use plainly**: 12 is the table's current row, amber by its rule
   (same test; screenshot [in-use-1680](step-offer/shots/in-use-1680-inspector.png)).

Re-checked after the follow-up (VERIFIED): the lane's 13 tests, the whole crate (1916 passed), clippy and
format, all exit 0; the off digest again byte-identical to main's; the nine off screenshot pairs as
before ([shots-off.jsonl](step-offer/results/shots-off.jsonl)). The rule 56 round trip was not rerun: the
follow-up does not touch the option's file or its loader.

## After the review

Review: [reviews/step-offer.md](reviews/step-offer.md) on `impl/review-step-offer` (a432086d7; its tests
and scripts 215adaba2, cherry-picked here as 9f55e5031). Verdict: fit after the named changes. The root
then set the model: **Use is the owner setting values by hand, nothing more**, reversing its earlier
ruling 2 (the card carrying the offer's values), which the review showed made the card untrue. The
reviewer's five D tests now run un-ignored in `capture-step-offer-review-tests.rs`; one mechanical change
to them: D2's `Offer` literal gains the two new fields (`today`, `every: None`) and `view` its `edge`
argument (`Some(9)`, as the reviewer ran it on e7e17e7ea). No reviewer assertion was changed.

| Defect | Closed by | Tests |
| --- | --- | --- |
| D1 Use's ends moved back by a later calibration | Use sets `held.bounds` (and `marked_at`) when it moves them, as "Mark start here" does | review `d1_...`; `use_is_held_through_a_later_calibration_groups_included` |
| D2 groups' spacing lost, then said in use | `Offer` keeps the calibration's step and the planner's spacing; `change` spaces from them, denser only; Use sets `held.exposure` when it changes the spacing, as a hand-set group does; the line lists it and the minutes count it | review `d2_...`; `the_groups_are_spaced_from_the_calibrations_step`; end to end against the simulator: host every 2 → Use → every 1, step 12, 37,053–37,817 → a later calibration → the same, its words keep "Start and End", "Step", "the exposure" |
| D3 "in use" without Use | `InUse` only when the answer is Used and nothing would change; no block when nothing would change unasked | review `d3_...`; `in_use_only_after_use_kept_and_moved_by_the_aperture` |
| D4 the calibration's own step shown in use | the same rule (the offer stays in `tools`, no block) | review `d4_...` |
| D5 offer from a stale calibration | no line (and `step_offer` refused) while the pass is stale; the staleness test is now one method, `pass_stale`, used by the column too | review `d5_...` |
| D6 the card said the plan was the calibration's | the value override and the card's clause are removed; the card lists the plan's 12 against the calibration's 6; Accept all takes the calibration's values and the block is offered again | `in_use_the_card_stays_true_and_the_table_shows_the_step`; `accept_all_takes_the_calibrations_values_and_the_line_is_offered_again` |
| D7 total said as if per end | each mark's own move ("Start 47 and End 53 units further out"; one side alone; Start the higher mark handled) | `the_line_says_the_step_the_planes_each_end_the_groups_and_the_cost` |
| D8 heading and cost wording | "MEASURED STEP · OFFERED"; "... can cost a little fine detail, most in the brightest areas." | the same test |
| D9 hand marks suppressed the offer | the planner's owner flags are cleared for the offer only (Use is the owner's consent): never narrowed; wider marks: the step only, "Start and End stay where they are"; narrower: each mark's move, Use moves and holds them | `with_marks_set_by_hand_the_offer_moves_them_out_or_keeps_them` (both cases, against the simulator) |
| Clamp | moved ends kept inside the host's `lens_travel`; marks past it never moved in | `a_moved_end_stays_inside_the_lens_travel` |
| Fourth N | the step guide panel's "steps up to N keep it" calls `guide::detail_edge` | (same value; off screenshots unchanged) |
| Review gap (mutation B) | a test of the survey's command line with the option off, off-file, on and C2 | `off_the_survey_is_asked_what_main_asks` |

- **After a later calibration** with the plan as Use left it, the new offer is not answered and nothing
  would change, so no block (never "in use" unasked). The values stay held. ARGUED, tested in
  `use_is_held_...` (line null).
- **Checks after the fixes** (VERIFIED): `cargo test --locked -p strehl-ui --bin strehl-ui -- step_offer
  measured_step` exit 0, 25 passed (the lane's and the reviewer's); whole crate exit 0, 1928 passed, 61
  ignored; clippy `-D warnings` exit 0; `fmt --check` exit 0; each with "Compiling strehl-ui".
- **Off is still identical** (VERIFIED): `off_digest` byte-identical to main's
  ([od-lane](step-offer/results/od-lane.txt)); the nine off screenshot pairs exactly as before
  ([shots-off.jsonl](step-offer/results/shots-off.jsonl)).
- **Rule 56**: the state file and its loader did not change; the round trip was not rerun (the reviewer
  ran it with newer and damaged files at f3208cddf, passed). `capture.tools.step_offer.offer` gains
  `today` and `every` (additive).
- **Where I would add a word**: none of the rulings is disputed. One consequence to know: Use now holds the
  exposure when it changes the groups' spacing, so a later calibration also keeps the shutter, as a
  hand-set group already does; the card shows any shutter it would have given.

### Round 2 of the review (on 601fd798d)

Review "Round 2" in [reviews/step-offer.md](reviews/step-offer.md) (record 11731a4a5; its tests 4f5174ae0,
cherry-picked here, both now un-ignored and passing). Verdict there: fit after R1 and R3. Closed in one
commit:

| Item | Closed by | Tests |
| --- | --- | --- |
| R1 Accept all after Use left the groups every plane and the exposure held | Use records what ending it must put back (`Restore`: the spacing before Use, and whether Use took the exposure hold); Accept all, after the calibration's values, puts the spacing back, releases the hold only if Use took it, and ends the Use (the block is offered again); while the Use's spacing stands the review card names it ("Highlight groups: the plan holds every plane, the calibration gives every 2 planes") | review `r1_accept_all_after_use_leaves_nothing_half_held`; `accept_all_takes_the_calibrations_values_and_the_line_is_offered_again` (spacing 2, nothing held); `ending_a_use_leaves_an_exposure_hold_the_owner_set_before_it`; `the_review_card_names_a_uses_groups_spacing_while_it_stands` |
| R3 a clamped end still said to see the subject in focus | each end the lens's travel stops short says how far of what it needs ("Start 13 of the 30 units further out it needs, as the lens's travel ends there"; "Start cannot move the 17 units out it needs, ..."), and no end is then said to be seen in focus; still offered | review `r3_a_clamped_end_is_not_said_to_see_the_subject_in_focus`; `a_moved_end_stays_inside_the_lens_travel` (both short, one short, a mark at the end) |
| (a) the hold said before Use | "highlight groups on every plane; the exposure is then kept as yours" | `the_line_says_the_step_the_planes_each_end_the_groups_and_the_cost` |
| (e) the call site forced to `true` passed every off test | the survey's arguments are built by one method, `calibration_args`, which the call site uses; the off test checks its output (no `--coherent-width`, main's arguments) with no file, `{"offer": false}`, the option on and C2 on | `off_the_survey_is_asked_what_main_asks` |

- **Off stays main's** (R1's constraint): `plan::differing` is not changed; the card's spacing line comes
  only from the block's own state (`Shown.spacing`, `None` with the option off or no Use in force). The
  off digest is byte-identical to main's and the off screenshots compare as before (below).
- **Found, not fixed** (main has the same hole for a spacing set by hand): with groups set every plane by
  hand (`SetHighlight(Some((1, 1/5 s)))`, the exposure held as the station holds it) and the
  calibration's own shutter, the card reads "The plan is the calibration's" (`differing` compares the
  shutter and ISO only) and Accept all leaves the groups every plane and the exposure held. Failing input:
  `found_not_fixed_accept_all_ignores_a_hand_set_groups_spacing` (kept `#[ignore]`), run with `--ignored`:
  exit 101 ([results/found-not-fixed.txt](step-offer/results/found-not-fixed.txt)), "Accept all left the groups, left: 1, right: 2". VERIFIED. Fixing it changes the card with
  the option off, so it is the root's to schedule.
- **Checks** are in the evidence table above and the hand-back.

## Binaries for the review

`C:\strehl-scratch\impl\step-offer\bin\strehl-ui.exe` (lane, release, built from the head commit's
sources; SHA-256 in `bin\SHA256SUMS.txt`, commit in `bin\COMMIT.txt`) and `bin\base\strehl-ui.exe` (main
be667efa2, release). Scripts:
[step-offer/shots.py](step-offer/shots.py), [step-offer/roundtrip.py](step-offer/roundtrip.py).
