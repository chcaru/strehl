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
  (else the plan's start and end). The engine: tone (white from the frame, said on stderr),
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
- E1 not rendered (16 GB; the same outline and the same code path; its manifest check is in the
  core and host tests' numbers).

Tests (exit codes captured before filtering): see "Checks" below. Planted tests that fail before
the fix: the host's check neutralised (`OUTLINE_PLANT_BEFORE`, a temporary edit, restored) made
`model::tests::an_outline_from_another_framing_does_not_fit` and
`session::tests::an_outline_from_another_framing_is_left_out_of_the_capture` fail (exit 101; the
session test at "the stale outline reached the manifest"); with the fix all pass.

## Checks

(filled in below as they run)

## Deploy

- **Pi host: needs a deploy** of `strehl-capture` from main (the host check is in the Pi binary).
  Built and tested locally only; nothing deployed, rig and receiver untouched.
- **Desktop: needs an install** (the Develop region, library filing, new stack / Shoot again).
- Until both: the engine side alone already refuses the stale outline at render time.

## Open

- Why the owner's 08:56 catalog save did not land (no M1 node in `projects.json`) is UNVERIFIED.
- An outline from a different specimen at the same focus passes the margin; only `new_plan`
  clears it. The rig scripts (`night.py`) do not send `new_plan` and restore the plan as found;
  with the host fix, a stale outline is cleared at the first `Start` whose planes lie far from it.
