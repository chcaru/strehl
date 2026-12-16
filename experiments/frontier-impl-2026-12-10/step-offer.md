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
  step 7):

  > MEASURED STEP · SUGGESTED
  > Step 12 from the measured depth, instead of 7: 65 planes instead of 96, Start and End 100 units further
  > out so the subject's ends are seen in focus, about 2 minutes less. A coarser step saves planes and can
  > cost a little fine detail in the brightest areas.
  > [Use step 12]  KEEP MINE

  The line names only what Use would change: the step, the planes, the Start and End move (said only
  when the planner moves them), "highlight groups on every plane" (or every N) when their spacing
  changes, and the minutes by the host's timing. A finer measured step than the owner's ends "A finer step
  takes more planes and keeps more of the finest detail." No number of one experiment is quoted.
- **Use step 12**: Start and End moved out (never in), then the step, then the highlight groups' spacing,
  each sent once the camera is ready, as a calibration's fill is sent. The step is then the owner's own
  (held, rule 2): an ordinary step value, editable in the table as before; a later calibration does not
  replace it and offers again. The block then reads "MEASURED STEP · IN USE / Step 12 from the measured
  depth." and the Depth line reads "In focus from 37,112 to 37,758 · the marks fit it, with room past each
  end for step 12." (fixture `plan+step-offer-used`).
- **Keep mine**: the block goes until the next calibration. Nothing is sent.
- **No calibration, no width measured, or a width the planner cannot use** (too shallow, under 10 %
  saved, ends the owner's own marks hold in): no block; the step field as today. `capture.tools.step_offer.
  why` says why, for agents; the owner sees nothing new.
- Screenshots (offscreen, `scripts/strehl-control.py screenshot`, inspector column cut out):
  [1680](step-offer/shots/suggested-1680-inspector.png), [1440](step-offer/shots/suggested-1440-inspector.png),
  [1060](step-offer/shots/suggested-1060-inspector.png), in use at [1060](step-offer/shots/in-use-1060-inspector.png);
  off, main against the lane at 1680: [main](step-offer/shots/off-plan-1680-base.png),
  [lane](step-offer/shots/off-plan-1680-lane.png). Full PNGs were in scratch and are deleted.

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
| Lane's tests | `cargo test --locked -p strehl-ui --bin strehl-ui -- step_offer measured_step` | exit 0, 10 passed |
| Whole crate | `cargo test --locked -p strehl-ui` | exit 0, 1913 passed, 61 ignored |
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

## For the root

- **The step table's warning disagrees with the offer.** The table marks any step coarser than the
  sharp-depth width / 5 in amber ("coarser than width / 5 loses detail between planes"); on the fixture
  steps 10, 12 and 16 are amber, so "Use step 12" sits beside an amber 12. Both are honest (the review
  measured 1.2 to 2.0 % of B2 lost at step 12), and the line says a coarser step can cost a little fine
  detail. Whether the table's mark should name the measured width when the offer is in use is a change to
  what the owner sees: not made.
- Use also holds the step as the owner's, so the review card's "Accept all" then offers the calibration's
  own step against it; with the offer in use the card's values are the offer's, so it reads "The plan is
  the calibration's" until the owner changes the step by hand. Said here so the reviewer can judge it.

## Binaries for the review

`C:\strehl-scratch\impl\step-offer\bin\strehl-ui.exe` (lane, release, SHA-256 in
`bin\SHA256SUMS.txt`) and `bin\base\strehl-ui.exe` (main be667efa2, release). Scripts:
[step-offer/shots.py](step-offer/shots.py), [step-offer/roundtrip.py](step-offer/roundtrip.py).
