# Outline lane: a capture carried another framing's subject outline (fix2-outline-2026-12-09)

Fix round 2 of 2026-12-09, item 1, first bug ([README.md](README.md)): the tone of M1
(`D:\StrehlCaptures\stack-1796815577662-6379`, matte black PLA and a razor) and E1
(`stack-1796817766087-6379`) read the butterfly's subject outline, and the desktop showed the PLA
stack as "Library / butterfly / stack-1796815577662-6379".

## Root cause

**The outline (VERIFIED, code and manifests).** The Pi capture host keeps the subject outline in
its plan (`crates/strehl-capture/src/session.rs`, `Command::Subject` sets `c.plan.subject`) and
clears it only on `new_plan` (`Command::NewPlan`). Marks (`Command::Mark`) and `Start` left it in
place, and `Start` wrote the whole plan into the run's manifest (`worker.rs` `capture_program` ->
`Journal::create`). The rig lane's `night.py m1` / `e1` set new marks and started with no
`new_plan` (rig.md "Found": "subject outline the butterfly's (reference focus 22642)"), so both
manifests carry `plan.subject` with reference focus 22642, while their planes run 62505..62895 and
62630..62855. Nothing on the PC asked whether the outline could belong to the capture: the tone
(`tone-subject.rs` `activate_subject`), the in-focus alignment's cap mask (`align-infocus.rs`
`subject_mask`) and its survey journal identity, the plane checker / focus-step / pixel-shift
subject (`subject-use.rs` `from_manifest`), the calibration survey (`survey-cmd.rs`), and on the
desktop Develop's subject region (`app-develop.rs` `subject_polygon`), "new stack of this subject"
(`app-station-library.rs` `last_outline`) and "Shoot again" (`capture-reuse.rs`) all read
`plan.subject` as is.

The same happened once before (MEASURED, [outline/survey.txt](outline/survey.txt), read-only
survey of every manifest under `D:\StrehlCaptures`): `stack-1795860804269-14989` (planes
56870..59880) carries the manual outline drawn at 32564 for `stack-1795713444768-14989`.

| Outlines in the corpus (25 captures) | reference focus outside the capture's planes |
| --- | --- |
| 22 drawn for their own framing (plan, test and survey runs) | 0 to 698 units (698: a test shot) |
| 3 left from an earlier framing (M1, E1, stack-1795860804269) | 24 306 to 39 988 units |

**The library filing (DERIVED, code reading; the moment itself not observed).** The owner opened
the desktop at about 08:56 (`source-previews` written then); the catalog `projects.json` was not
written (mtime 2026-12-07) and holds no node for M1, and its persisted `"selected"` is node 82,
`stack-1796648455445-2293`, in subject 79 "butterfly". A folder opened by an import path with no
explicit parent (`app.rs` `import` -> scan done -> `ensure_project_stack`, `app-workspace.rs`)
is filed under `capture_parent.or(catalog.selected_container())`: the selected stack's subject,
the butterfly. The breadcrumb (`studio-shell-bars.rs` `build_crumbs`) then reads
"Library / butterfly / stack-1796815577662-6379". It does not read the outline: the host's subject
has no name. Why the catalog save did not land (an error banner would have said "Saving
projects: ...") is UNVERIFIED.

## Fix

- **At the source, the Pi host (`strehl-capture`).** `Subject::fits_positions` refuses an outline
  whose reference focus lies more than `SUBJECT_FOCUS_MARGIN` = 2000 units outside a run's planes.
  `Start` clears such an outline from the plan (and its subject box, if the box is still the
  outline's), and every run (`capture_program`, all kinds) leaves it out of its manifest and
  records `subject_left_out` (reference focus and reason) in `events.jsonl`. An outline without a
  reference focus cannot be judged and is kept. `model::manifest_subject` is the PC readers'
  manifest check.
- **Consumers (manifests already written, M1/E1 and stack-1795860804269).**
  `strehl_core::subject::{outline_fits_focus, outline_fits_capture, OUTLINE_FOCUS_MARGIN}` (the
  same 2000; a UI test asserts both constants agree) against the manifest's `focus_positions`
  (else the plan's start and end; both 0 are unset marks and judge nothing). The engine: tone (white from the frame, said on stderr),
  in-focus alignment mask and its journal identity (the rings used: "null" for a refused outline,
  so a journal surveyed with the stale mask is not reused), `subject_use::from_manifest`
  (focus-step, follow, pixel-shift), survey (a note). The desktop: `subject_polygon`,
  `last_outline`, Shoot again. A given outline (`STREHL_SUBJECT`, `--subject`) is used as given.
- **Library filing.** `ensure_project_stack`: a rig capture folder (manifest.json and
  events.jsonl) opened with nothing naming its parent goes where an unnamed finished capture goes
  (`capture_destination`: the subject already holding that folder, else a new subject named for
  the folder beside the selection), not into the selected stack's subject (the owner's rule of
  2026-11-22: never the most recent subject). Photos that are not a rig capture still go beside the
  selection. The PLA stack opened as the owner did would now land in a new subject
  "stack-1796815577662-6379".

Margin (ARGUED): an outline is drawn on the live view of the framing being planned, at a lens
position that shows the subject, so within or beside its stack; 2000 units is about 3x the largest
legitimate offset seen and 12x below the smallest stale one; at the measured rate of about -13 ppm a
unit it is a 2.6 % magnification change. It cannot catch an outline left from a different specimen
at the same focus (same pedestal height): only `new_plan` (the desktop's new capture) does that.

## Evidence

Renders: [outline/render.py](outline/render.py) (the e1m1 lane's render with this lane's paths: the
desktop's settings, a fresh private `STREHL_CACHE_DIR` per render, render.lock per render),
[outline/after.ps1](outline/after.ps1); base = release CLI of origin/main 967da548c (built in the
worktree before the CLI edits; strehl-core may carry the unused new function, ARGUED neutral),
fix = branch `fix2/outline`. Hashes, tone and alignment lines: [outline/results.txt](outline/results.txt).

| Stack | master.tiff sha256 base / fix | result.tiff sha256 base / fix |
| --- | --- | --- |
| butterfly `stack-1796648455445-2293` (99 planes, own outline) | `3b5c42fe67c6...` / same | `1104c37ce72d...` / same |
| green scarab `stack-1796268703331-23913` (182 planes, own manual outline) | `7b7dcaf45b40...` / same | `76888ff3eb24...` / same |
| M1 `stack-1796815577662-6379` (stale outline) | `3aa46098b613...` / `38acf4f425a5...` | `ea6054f4408e...` / `6b7e51694d86...` |

- **VERIFIED: correct captures byte-identical** (full hashes in results.txt; the base hashes equal
  the fix round's own records: butterfly `3b5c42fe67c6` and scarab `7b7dcaf45b40` in
  `../fixes-2026-12-09/edges.md`, M1 `3aa46098...` in `../fixes-2026-12-09/e1m1.md`).
- **MEASURED, M1 before -> after:**
  - tone: before "subject 89.3 % of the frame ... from the capture's manifest; 2.719 % set aside
    as highlights; diffuse top 0.24359 -> 0.85; white 0.28248 -> 0.28647 (-0.02 stops); subject
    median luminance 0.00794, placed 0.026 -> 0.026; shoulder from 0.8". After: "the manifest's
    outline is not this capture's (drawn at focus 22642, 39863 units outside this capture's planes
    (62505 to 62895; at most 2000))"; white from the frame, 0.28250 (linear), contrast 0.55, no
    subject shoulder. White moves by 1.4 % (0.02 stops), as the e1m1 lane expected (the outline
    covered 89 % of the frame).
  - in-focus alignment cap: before "the outlined subject's median 137 DN", cap 1096 DN; after "the
    lit samples' median 136 DN", cap 1092 DN; solve 31/31 placed, census 0.07 px both.
  - ground key: not applied in both (no background in frame; correct for this staging).
- M1's master moves too (pre-tone): the in-focus alignment's cap now comes from the lit samples,
  not the stale outline, so placement differs slightly; same 31/31 placed.
- **After rebasing on origin/main 9a59f6b49 (the highlights lane's code landed in between),
  again VERIFIED** ([outline/final.ps1](outline/final.ps1), [outline/compare.py](outline/compare.py),
  [outline/results-rebased.txt](outline/results-rebased.txt)): base2 = origin/main 9a59f6b49,
  fix2 = 43a009579 (the branch). master.tiff identical on the butterfly (`3b5c42fe67c6...`) and the
  scarab (`7b7dcaf45b40...`); result.tiff differs only in 11 bytes at offset 3382, the TIFF
  Software tag "strehl 0.1.0-alpha.6 (<commit>)" (with it blanked: butterfly `273289dd0095...`,
  scarab `e94a1a9fa837...`, identical). Before the rebase both builds were the same dirty commit,
  so even the tag matched. M1 base2 / fix2: master `3aa46098...` / `38acf4f4...` (fix2 equals the
  pre-rebase fix: deterministic), tone lines as above.
- E1 not rendered (16 GB; the same outline and the same code path; its manifest check is in the
  core and host tests' numbers).

Tests (exit codes captured before filtering): see "Checks" below. Planted tests that fail before
the fix: the host's check neutralised (`OUTLINE_PLANT_BEFORE`, a temporary edit, restored) made
`model::tests::an_outline_from_another_framing_does_not_fit` and
`session::tests::an_outline_from_another_framing_is_left_out_of_the_capture` fail (exit 101; the
session test at "the stale outline reached the manifest"); with the fix all pass.

## Checks

Before the rebase ([outline/checks.ps1](outline/checks.ps1), [outline/byte-freeze.ps1](outline/byte-freeze.ps1);
"Compiling" seen for each changed crate; exit codes captured before filtering):

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-core` | exit 0 (864 + integration, all pass) |
| `cargo test --locked -p strehl-capture` | exit 0 (127 lib tests pass, the three new among them) |
| `cargo test --locked -p strehl-cli --lib --bins --tests --no-fail-fast` | exit 101: lib 506 passed, **13 failed, the known private-corpus / environment set** (`gatefloor` native green-probe and parallel-writeback controls, `m194f` / `m194g` bridges; the same 13 other lanes recorded, e.g. `../fixes-2026-12-09/` records); both new CLI tests pass; `tests/byte-freeze.rs` (debug) 5 passed. Examples are not built: `native-cfa-develop` fails to compile on main already (`image_out::Tone` has no `body` there) |
| `cargo test --locked -p strehl-ui --no-fail-fast` | first run exit 101: 1702 passed, 1 failed, `a_subjects_last_outline_is_read_from_its_capture` (its manifest has the default plan's unset marks 0..0 and no positions, which the first version read as planes at 0). Fixed: unset marks (both 0) say nothing; core and host tests cover it. Rerun after the rebase below |
| clippy `-D warnings`, `--no-deps` | strehl-capture exit 0, strehl-ui exit 0; strehl-core and strehl-cli exit 101 on pre-existing findings in files this change does not touch (none in `subject-region.rs`, `subject.rs`, `subject-use.rs`, `tone-subject.rs`, `align-infocus*.rs`, `survey-cmd.rs`) |
| rustfmt | this change's hunks formatted; `cargo fmt --check` fails on main already in other files (`image_out.rs`, `merge.rs`, ...) |
| `cargo test --release --locked -p strehl-cli --test byte-freeze` under render.lock | exit 0, 5 passed |

After the rebase on origin/main 9a59f6b49 ([outline/final.ps1](outline/final.ps1); the CLI test
step without `--tests`, so the only byte-freeze run is the release one under render.lock):

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-core` | exit 0 |
| `cargo test --locked -p strehl-capture` | exit 0 |
| `cargo test --locked -p strehl-cli --lib --bins --no-fail-fast` | exit 101: 511 passed, the same 13 known failures (by name), the new tests pass |
| `cargo test --locked -p strehl-ui --no-fail-fast` | exit 0, 1703 passed |
| clippy `-D warnings` | strehl-capture 0, strehl-ui 0; strehl-core / strehl-cli 101, no finding in a changed file |
| `cargo fmt --check` | strehl-capture 0, strehl-ui 0; strehl-core / strehl-cli 1 on other files only, after the follow-up commit 6d6afcf7a (rustfmt of one test line) |
| `cargo test --release --locked -p strehl-cli --test byte-freeze` under render.lock | exit 0, 5 passed |

Code on main: **43a009579** (the fix and its tests) and **6d6afcf7a** (rustfmt of the tone test),
fast-forwarded from 9a59f6b49.

Planted tests, all passing with the fix; the two host tests were run with the check neutralised and
failed (VERIFIED, above); the others assert the stale outline is refused where the old code read it
as is (ARGUED that they fail before, not run): core
`subject::region::tests::an_outline_from_another_framing_is_refused`; host
`model::tests::an_outline_from_another_framing_does_not_fit`,
`model::tests::a_manifest_subject_is_read_only_for_its_own_planes`,
`session::tests::an_outline_from_another_framing_is_left_out_of_the_capture`; engine
`subject_use::tests::an_outline_from_another_framing_is_not_the_captures_subject`,
`image_out::tone_subject::tests::the_tone_refuses_an_outline_from_another_framing`; desktop
`app::develop::tests::an_outline_from_another_framing_is_no_region`,
`app::station_capture::tests::an_opened_capture_is_not_filed_under_the_selected_subject`.

## Deploy

- **Pi host: needs a deploy** of `strehl-capture` from main (the host check is in the Pi binary).
  Built and tested locally only; nothing deployed, rig and receiver untouched.
- **Desktop: needs an install** (the Develop region, library filing, new stack / Shoot again).
- Until both: the engine side alone already refuses the stale outline at render time.

## Open

- Why the owner's 08:56 catalog save did not land (no M1 node in `projects.json`) is UNVERIFIED.
- An outline from a different specimen at the same focus passes the margin; only `new_plan`
  clears it. The rig scripts (`night.py`) do not send `new_plan`, and `night.py restore` re-sends
  the plan's subject as found (so the butterfly's outline is in the host's plan again now); with
  the host fix it is cleared at the first `Start` whose planes lie far from it, and left out of
  any run's manifest before that.
- Protocol note: the CLI test run with `--tests` includes `tests/byte-freeze.rs` in debug, which
  renders the five small freeze stacks; that run did not hold render.lock (the release byte-freeze
  did).
