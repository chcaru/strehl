# Review of lane spot-tool (clear a dust dot on the black ground by hand)

Reviewer: independent, did not write the code. Worktree `C:\strehl-scratch\impl\wt\review-spot`, branch
`impl/review-spot`, reviewed head `9958fb582` (code `823432a7d`, base `ebebedd52`). Brief
`briefs/spot-tool.md`, record `spot-tool.md`. Every file cited below is in `reviews/spot-tool/` unless a
path says otherwise.

## Verdict

**ACCEPT. Fit to install on the owner's PC: yes.** No failing case was found in the lane's code. Two
things the owner should know before it goes in: a rollback to the installed build loses every edit of a
photograph the moment it is edited there (below, "Saved state"), and the tool will clear any lit piece
under 48 px that is not joined to the subject, which includes a detached bristle tip.

Findings, in order of weight:

1. **Rollback (MEASURED, not a defect of this lane).** The installed build (`desktop-fcd97557e3ccd700`,
   the same as the packaged candidate 7) refuses a recipe that holds `ground_spots`, as it refuses any
   field newer than it. It opens the photograph with the master's baked recipe and the line "The saved
   edit recipe could not be read. Original pixels are intact." Opening alone leaves the file untouched. One
   edit there (an exposure change) saves over it: the heals, scale bar, ground key, dots, look (contrast
   +20, highlights -30, vibrance +50, saturation +10) and spatial settings are gone. `rollback.txt`,
   `review-old-build-panel.png`.
2. **A detached piece of the subject under the limit is cleared (MEASURED, by design).** A bristle whose
   middle falls below the key leaves its tip as its own lit island; a click on the tip clears it (166 px,
   30 x 7). With the photograph fitted, the click reaches about 50 master pixels, so a click on bare ground
   30 px past the tip clears it too. The strip says "ground only, not the subject · up to 48 px", which an
   owner may read as a promise the tool cannot keep. Undo and a second click bring it back. `syn.log`
   bay 10.
3. **Test gap (MEASURED).** Removing the stage's final "write 0 over the dot" leaves all six ground-spot
   tests passing. The write is load-bearing: without it 18 of 34 dot pixels stay lit beside a synthetic
   bristle, and 3 and 5 pixels on two of the lane's real spots. The lane's tests place every dot where no
   other kept disc reaches it. A test with a dot inside a bristle's kept disc would close it. Not fixed
   here. `mut-no-black.txt`, `syn.log` versus the no-fill run in the table below.
4. **Minor.** A dot's faint rim can stay visible by up to 5 codes (8-bit, exposure +4 EV) where a
   bristle's kept ground covers it (`review-synthetic-bay02.png`, the small notch). The edits file grows
   about 3.7 KB per dot as saved (6 dots: 138 950 to 161 502 bytes); the 2 MiB recipe limit would refuse
   a click only after a few hundred dots, and it refuses cleanly. The strip keeps "cleared N px" after an
   undo.

## What was run

Builds with `CARGO_TARGET_DIR=C:\strehl-scratch\impl\wt\spot-tool\target`, `CARGO_BUILD_JOBS=8`,
`CARGO_INCREMENTAL=0`, line-tables-only debug, `--locked`, never `-q`. Other lanes were building beside
this review; host CPU load is given beside each timing.

| Command | Result |
| --- | --- |
| `cargo test --locked -p strehl-edit` | exit 0; "Compiling strehl-edit"; lib 115 passed, 2 ignored; every integration test passed (export-freeze 2) |
| `cargo test --locked -p strehl-ui` | exit 0; "Compiling strehl-ui"; 1831 passed, 58 ignored |
| `cargo clippy --locked -p strehl-edit -p strehl-ui --all-targets --no-deps -- -D warnings` | exit 0; "Checking strehl-edit", "Compiling strehl-ui" |
| `cargo fmt -p strehl-edit -p strehl-ui -- --check` | exit 0 |
| `cargo build --locked --release -p strehl-ui --bin strehl-ui` | exit 0; `strehl-ui.exe` sha256 `96bff421d42d5e91` |
| `cargo build --locked --release -p strehl-edit --example spot-export` (this branch) | exit 0; sha256 `21e254f290965994` |
| the same in `git archive ebebedd52` plus the example file (base) | exit 0; "Compiling strehl-edit ... basesrc"; sha256 `f81495c1329ced54` |
| base desktop: `C:\strehl-scratch\impl\integration\c7\package\Strehl.exe`, copied | sha256 `0ca9c8cfa6ce96c4` (matches its `desktop-package.json`) |

## 1. No dots, no change (MEASURED)

`same2.py` runs both builds of `spot-export` on owner masters the lane did not use, read in place, with
recipes the lane did not try: the photograph's own edits; heals with a scale bar and the dark key; the
same heals with the measured ground key; a saved ground key with a 6.5 degree crop and two heals. Every
format: JPEG, PNG, 16-bit TIFF, SDR AVIF, HDR AVIF, a TIFF reduced to 2400 px, and the recipe written.

`python -I same2.py spot-export-base.exe spot-export.exe recipes same2`: exit 0, **28 of 28 files equal by
SHA-256** (`same2.log`, `same2.json`). The JSON the recipe serializer writes is byte-equal to the owner's
sidecar for the heals case (`ed0d1cf795a0d741` both). Control: the same export with dots differs
(section 4: 1470 changed pixels). The code reads the same way: with no enabled dot, `PreparedSpots::new`
returns `None` and neither masking branch runs; the split of `ground_key` into `ground_blurred` keeps
the same halo and tap order.

## 2. Saved state both ways (MEASURED)

- An old file without the field: every case above opened and exported unchanged; the desktop opened the
  owner's heals photograph (dark key) and saved it back byte-identical (`ed0d1cf7...` before and after).
- A file with dots in the installed build: see finding 1. The old build neither fails nor drops only the
  field: it shows the baked recipe, and its first save replaces the whole file. A saved version holding
  dots is a separate file; the old build's version reader uses the same strict recipe type, so it cannot
  restore that version (ARGUED from `photo-history.rs`, not run).
- **What the owner would lose after a rollback:** on any photograph with cleared dots, opening it shows
  none of its edits; touching any control in the old build erases all of them for good (crop, heals,
  ground key, dots, look, regions, scale bar). Leaving it unedited keeps everything for the newer build.

## 3. Can a click take part of the subject? (MEASURED)

`probe.rs synthetic`: a 9504 px wide scene, so blur, disc and 48 px limit are the real ones. Ground at the
lane's measured pedestal and threshold with noise; a soft-edged subject; bristles (sigma 1 and 2.5 px)
with a dust dot 8 to 20 px off the axis; a bristle with a dim middle; a rim glint. Exit 0, `syn.log`.

| Attack | Result |
| --- | --- |
| Dot 8 to 12 px from a bristle (lit areas joined through the fringe) | refused, "part of the subject" (5 of 10 bays) |
| Dot 12 to 20 px from a bristle | cleared; outside the dot no pixel dimmer than the picture without the dot by 2 codes or more; bristle pixels within 2 px of the axis unchanged |
| Click on the bristle tip joined to the subject, rim glint, subject rim at reach 1 and 50, ground 12 px off the rim at reach 50 | refused or "nothing lit here", every bay |
| Bristle tip cut off by a dim middle (30 px island) | **cleared** at reach 1, 8 and from 30 px away at reach 50 (finding 2) |

On real photographs, `probe.rs real` develops windows round each dot three ways: no dots; with dots; and
the master with the dot's lit pixels set to the pedestal (the photograph without the dot). Lane master
`30520` with its 17 dots (`realA.log`) and master `76572` with 7 dots cleared in the desktop
(`realH.log`): every lit pixel black; **no pixel outside the dot was more than 2 codes dimmer than the
photograph without the dot, and no visible pixel (code 8 or more) dimmed by 3 or more.** In the desktop,
60 clicks on the brightest visible islands of master `76572`: 7 cleared, 52 refused as the subject, 1
restored (`clicks-h.json`). One of the 7 was a faint 448 px area (code 2) beside a hair; cleared, it
looks as the master without it would (`review-faint-area-x8.png`, brightened 8 times).

Direction the measure can be fooled: the reference "without the dot" keeps the dot's faint rim, so it
cannot see damage smaller than that rim; a subject piece that is itself under the limit is invisible to
it (finding 2).

## 4. Geometry: crop, straighten, reduced, SDR and HDR (VERIFIED)

`geo.py` exports master `30520` with a 6.5 degree crop, without and with the 17 dots, every format, and
maps each changed pixel back through the crop's corners into master pixels. Exit 0 (`geo.log`,
`geo.json`): 1470 changed pixels in the full TIFF and 194 in the 2400 px TIFF, **all inside a dot's mask
bounds** (largest distance 0 px). At each dot's mapped centre, before and after: full TIFF 32 to 2 down to
0; reduced 18 to 1 down to 0; JPEG and SDR AVIF down to 0; HDR AVIF 52 to 17 down to 0 or 1.

The ruled squares are drawn only by `ground_gesture` through the canvas painter; no export or saved
version path touches the canvas (ARGUED from the code; the export above has no square).

## 5. Undo, redo, versions, modes (VERIFIED in the desktop, scratch instance)

`desk.py` with the lane's build on a scratch copy of run `76572`: 6 dots after the clicks; undo brought
back the 7th (the one a nearby click restored); redo removed it; a version saved with the dots (its file
holds `ground_spots`); Restore all gave 0; its undo gave 6 again; the saved file held 6 dots and the 2
heals. The mode switch is not an edit (the lane's UI test checks the revision). Before develops the
default recipe (`development_job`), so it shows the dots as captured, like every other edit; the squares
stay drawn over it while the tool is out (ARGUED from the code, not screenshot).

## 6. Ground key off or not measured (VERIFIED)

On the owner's photograph with the dark key, two clicks replied "needs the measured ground key" and the
file stayed byte-identical. The strip says "needs the measured ground key (Backdrop)" in the warning
colour (`review-key-off-strip.png`). Dots kept while the key is off are inert; the Layers row adds
"needs the ground key".

## 7. Smoothness (MEASURED)

`frames.py` through `smooth.py` (the unchanged `check-smoothness.py` plus a scratch `--capture-settings`),
offscreen 1680 x 1050, Develop, the lane's zoom (32 events) then pan (240 events) script, run `76572`,
under the GPU lock. Arms in order, reversed, then B0, M0, B0, M0. B0 is the packaged installed build;
M is the lane's build; t is the tool out; 0, 8, 50 dots (7 real, the rest copies on bare ground).
Host CPU load at start and end of each run 0 to 32 % (other lanes). Frame time, begin to GPU done, ms:

| Arm (runs) | zoom p50 | zoom p95 | pan p50 | pan p95 | worst frame |
| --- | --- | --- | --- | --- | --- |
| B0 (4) | 0.70 to 0.74 | 1.13 to 2.26 | 0.62 to 0.72 | 0.89 to 1.10 | 4.44 |
| M0 (4) | 0.71 to 0.83 | 1.33 to 3.01 | 0.70 to 0.83 | 0.86 to 1.34 | 4.16 |
| M0t (2) | 0.64, 0.80 | 1.01, 1.25 | 0.69, 0.77 | 1.00, 1.20 | 1.75 |
| M8t (2) | 0.83, 0.91 | 1.21, 1.23 | 0.72, 0.81 | 1.04, 1.17 | 1.60 |
| M50t (2) | 0.74, 0.76 | 1.05, 1.11 | 0.68, 0.69 | 0.95, 1.03 | 1.37 |

No frame over 16.7 ms. **The gate that tripped is noise:** `check-smoothness.py compare` fails **8 of 12
base-against-base pairs and 7 of 12 M0-against-M0 pairs**, always on the zoom phase (frame time p95/p99
or latency p95/p99 of 32 events); base against M0 fails 8 of 16, base against any spot arm 2 of 8 (both
against one base run). The pan phase passes in every pair. Dots and squares cost nothing measurable
(`frames.log`, `compare.txt`). The click's own cost on the UI thread was not timed (UNVERIFIED; the
argument is a window of about 120 to 230 px).

## 8. Look and words (VERIFIED by screenshot, owner to judge)

Offscreen screenshots with the helper (`shot.py`, scratch catalog and capture settings, GPU lock):
`review-tool-100pct.png` (the strip and a cleared dot at 100 %). The mode is the same square segmented
control as After/Before/Split; the dot is a thin square with no rounding; the strip reads "ground only,
not the subject · up to 48 px · 6 cleared · RESTORE ALL". Plain and short. At fitted view the squares mark
each dot clearly. Nothing rounded or generic.

## 9. Tests, controls, docs (VERIFIED)

`mutate.sh` breaks one property at a time, runs the ground-spot tests, restores the file:

| Mutation | Tests |
| --- | --- |
| dot's light left in the key | 3 of 6 fail (`mut-key-keeps-dot.txt`) |
| no size limit | the subject test fails (`mut-no-limit.txt`) |
| dot not written black | **all pass** (finding 3, `mut-no-black.txt`) |

`docs/desktop-control.md` documents `clear_ground_spot`, `restore_ground_spots`, `launch --open-run`,
`screenshot --clear-to-ground` and `--photo-scale`; `crates/strehl-ui/README.md` describes the tool.
Checked by reading and by using every one of them here.

## Labels for the lane's headline claims

| Claim | Label |
| --- | --- |
| No dots: byte-identical exports, every format | VERIFIED (28 more files, new masters, heals and crop) |
| Preview equals export; reduced exports clear the same place | VERIFIED |
| A click never takes the subject | VERIFIED for joined parts; detached parts under 48 px are taken (finding 2) |
| Old build "does not show them; the edits are not lost" | MEASURED as stated only while nothing is edited (finding 1) |
| Frame times unchanged with 0, 8, 50 dots | MEASURED; the tripped gate is noise (A/A fails 8 of 12) |
| HDR AVIF residue 0 to 11 is the codec's | UNVERIFIED; at dot centres the residue is 0 or 1 here |

## For the owner to decide

- Rollback: accept that editing a photograph with dots in an older build erases its edits, or keep dots
  in a file of their own so an older build reads the rest (a file-format choice).
- The words "ground only, not the subject": keep, or say what the tool really checks ("lit areas up to
  48 px; a cut-off bristle tip counts as dust").
- The size limit (48 px) and the click reach at fitted view (about 50 master px).
- A click near a cleared dot restores it (now), or only a click on it.

## Not done

- No native window or real pointer (offscreen and headless, by the contract).
- The lane's own three masters were not re-run (`same.json` stands as theirs).
- The old build restoring a saved version with dots was not run.

Scratch `C:\strehl-scratch\impl\review-spot\` deleted; every instance started here was shut down and its
process seen gone; no process of the lane was running.

## Round 2: the dots in their own file (head 69ef712de, code ed7d4f96f)

Merged into `impl/review-spot` (`ea39031d6`). Evidence in `reviews/spot-tool/round2/`.

**Verdict: fit to install, yes.** The rollback blocker is gone. One weakness remains for later builds
(finding R1).

Checks, same settings as before: `cargo test --locked -p strehl-edit` exit 0 (lib 116 passed);
`cargo test --locked -p strehl-ui` exit 0 (1832 passed, 58 ignored); clippy `-D warnings` on both exit 0;
`cargo fmt --check` exit 0; "Compiling strehl-edit" and "Compiling strehl-ui" seen. Release desktop
sha256 `badd50d162f7cc73`, `spot-export` `97c14414724c38d9`, base `spot-export` `eb9bdd38cacfa11b`
(from `git archive ebebedd52`), candidate 7 `0ca9c8cfa6ce96c4`.

| Check | Result |
| --- | --- |
| No dots, every format, the four round-1 cases (`same2.py`) | 28 of 28 files identical (MEASURED, `same2-r2.log`) |
| Crop, straighten, reduced, SDR and HDR (`geo.py`) | unchanged from round 1: every changed pixel inside a dot's mask; dots 0 or 1 after (MEASURED, `geo-r2.log`) |
| The new test against removal of the final write of 0 | fails without it, 6 others pass (VERIFIED, `mut-no-black.txt`) |
| New build: 6 dots, a version saved | edits file holds no `ground_spots`; `result.strehl-ground-spots.json` (format 1, 6 dots); the version has `<id>.ground-spots` beside it (`t1-steps.txt`) |
| Candidate 7 opens, edits exposure, saves | opened with the ground key, heals, scale bar and look; the edits file changed only in `global.exposure`; the dots file byte-identical (`rollback.txt`, `t2-steps.txt`) |
| New build reopens | 6 dots on the same master pixels (file content equal), exposure 0.3 kept |
| Restore all, undo, redo, undo, each saved | dots file removed, back (6), removed, back (6); identical to before (`t3-steps.txt`) |

Attacks:

- **R1. A dots file this build cannot read is deleted by the next edit (MEASURED).** A truncated file and a
  file in `format: 2` with an extra field: the photograph opens with every other edit and 0 dots (the
  loader adds the warning "The cleared dust dots could not be read"); one exposure change then removes
  the file (`save_ground_spots` with an empty list deletes it). Today only format 1 exists, so nothing is
  lost now. But a later build that writes format 2 recreates the rollback trap for the dots alone: roll
  back, edit once, the dots are gone. Suggested before any format change: never remove a dots file that
  failed to load (`t4a-steps.txt`, `t4b-steps.txt`).
- **R2. A version beside an unreadable dots file cannot be restored or previewed** (ARGUED:
  `read_preview_recipe` returns the load error, and `read_version` calls it). The photograph still opens.
- **R3. Orphan dots return (MEASURED).** With the edits file deleted by hand and the dots file left,
  the photograph opens with the baked recipe, the seeded key and all 6 dots active (`t4c-steps.txt`).
  Deleting the edits file no longer resets a photograph. An Archive export whose name matches a
  leftover dots file either picks up those dots (no dots of its own) or fails after writing its recipe
  (`create_new`), ARGUED from `run_batch`; unlikely in practice.
- **Two versions or recoveries sharing a file:** no. Version files take the version's unique id and are
  created with `create_new`; a recovery file follows its record and is removed with it (ARGUED).
- **Crash between the two writes:** the dots file is written first, atomically, then the edits file. A
  crash between leaves new dots with old edits: nothing lost (ARGUED).
- **Gap (3), a queued re-stack across a restart:** the new run opens without dots and nothing says so.
  The original photograph keeps its dots file. Not lost, not carried, silent (ARGUED from
  `activity-queue.rs`, which stores the recipe).

Scratch deleted; every instance started here was shut down and its process seen gone.

## Round 3: an unread dots file is kept (head b85dd01e8)

Merged into `impl/review-spot` (`28f152bee`). Evidence in `reviews/spot-tool/round3/`.

**Verdict: fit to install, yes.** Finding R1 is fixed.

Code read: `save_ground_spots` keeps a file it cannot read (removing nothing, writing no dots over it).
Opening sets `spots_unread`, and while that holds, a click and Restore all change nothing and say why.
A readable file goes through the old path. Checks: `cargo test --locked -p strehl-ui` exit 101 once
(`photo_viewport::tests::a_pan_shows_prefetched_tiles_at_once_and_develops_only_new_ones`, 5 against 4;
this lane never touches that file; 5 runs alone and a full rerun pass: 1834 passed, 58 ignored, exit 0).
Both new tests pass. clippy `-D warnings` exit 0, fmt exit 0. Desktop sha256 `8fdc1a3a61bc07d3`.

Desktop run on a scratch copy of run `76572` (MEASURED, sha256 prefixes):

| Step | Dots file | Edits |
| --- | --- | --- |
| u1: 6 dots cleared | readable `0620ef6ebc314ef3` | `4e74fc4b5b536a6e` |
| made `format: 2` with an extra field | `4f3bf35e6ec0f853` | |
| u2: open (0 dots, heals and key shown); click and Restore all reply "...is kept as it was: clearing is off"; exposure +0.4, undo, redo, save, close | `4f3bf35e6ec0f853` unchanged | `a807efda882d6a6d` (exposure 0.4 saved) |
| u3: reopen | unchanged | unchanged, exposure 0.4 |
| made damaged (truncated) | `3674b4b4d43668fe` | |
| u7: open, click, Restore all, exposure 0.2, undo, redo, save, close | unchanged | `e679c44ffb8d5dc5` (exposure 0.2 saved) |
| u5: reopen | unchanged | unchanged |
| readable file put back | `0620ef6ebc314ef3` | |
| u6: reopen | used: 6 dots | kept, exposure 0.4 |

(u4 repeated u2 on the damaged file, but its exposure equalled the saved one, so it changed nothing.
u7 is the valid run.)

ARGUED, minor: `spots_unread` is read only on opening. If the file became readable while the photograph
stayed open, the next save would see a readable file and an empty list and remove it. That needs another
build to rewrite the file during the session. The queued re-stack across a restart remains open
(round 2, gap 3).

Scratch deleted; every instance started here was shut down and its process seen gone.

## Round 4: the three open defects (code a65afe25f, record c254ac1cf)

The branch fast-forwarded to `c254ac1cf`, which sits on main `58123f626`. Evidence in
`reviews/spot-tool/round4/`.

**Verdict: fit to merge, default on as now: yes.** No run deleted or silently overwrote a dots file.

Checks: `cargo test --locked -p strehl-ui` exit 0 (1843 passed, 58 ignored); clippy `-D warnings` on
strehl-ui and strehl-edit exit 0; fmt exit 0; release build exit 0 (NASM had to be put on `PATH` for the
fresh target). Desktop sha256 `cddbcf15e582f381`, candidate 7 `0ca9c8cfa6ce96c4`, candidate 10
`04b27bf65330294e`. The code commit touches only `strehl-ui`, so the export library is unchanged; I
did not rerun the no-dot exports (ARGUED; the lane measured 7 of 7).

Desktop runs on a scratch copy of run `76572`, scratch state, catalog and capture settings (MEASURED):

| Run | What | Result |
| --- | --- | --- |
| v1 | 6 dots cleared | dots `0620ef6ebc314ef3`, edits `4e74fc4b5b536a6e` |
| v2 | after opening, another program replaces the dots file (5 dots); a 7th dot, an exposure edit, Restore all | the replaced file kept byte-identical (`8b30270f9a808711`); each save refused with "The dust dots were not saved: their file on disk is not the one this photograph opened with, and it is kept as it is"; after Restore all the edits saved (exposure 0.3). The error line stays shown after the save succeeds (cosmetic) |
| v2b | the same, left unresolved, then shut down | shutdown accepted with "Edits retained in application recovery ..."; recovery holds the record and its `.ground-spots`; files on disk untouched |
| v3 | edits file deleted, dots file left | opens with the baked recipe and no dots; click and Restore all say "...kept and not applied, so clearing is off"; an exposure edit saves a new edits file; dots file untouched |
| v4 | reopen | the 6 dots are applied again (the lane's stated limit) |
| c7, c10 | candidates 7 and 10, the photograph with 6 dots: open, exposure edit, save | each changed only `global.exposure`; dots file byte-identical; the new build reopened 6 dots |
| o7, o10, v0 | a truncated `activities.ground-spots` in scratch `LOCALAPPDATA`; candidates 7 and 10, and the new build, start and stop | all three start and stop; the file stays byte-identical (no queue save happened) |

Answers to the root's questions:

1. **Queued re-stacks.** Every queue path builds its request with `recipe: None`
   (`app-activities.rs` `queue_stack`), so the new `activities.ground-spots` code never stores
   anything today (ARGUED). The owner can meet the missing edits. `queue_while_running` turns
   Start, pressed while another stack renders, into a queued stack, and that re-render opens without
   the photograph's crop, heals, look and dots. Start pressed when idle carries them (`app.rs`, the
   request's `recipe` when the open photograph is this stack's result). Nothing is lost (the
   original keeps its files), but the outcome depends on whether another stack was running. This is
   older than this lane: a queue defect, not a dots defect. Minor: a queue save with no dotted
   items removes `activities.ground-spots` without reading it (`let _ = remove_file`), the R1
   pattern again. Only a later build could have written such a file (ARGUED).
2. **Orphan dots.** They are safe on the photograph they were made for. They can land on a different
   picture only if the image at that path is replaced by another one with the same name. Examples: an
   external TIFF overwritten, or an Archive export that reuses a name whose old dots file was left
   behind. `available_path` checks the image path, not the dots path. Nothing compares a dot's
   `frame` with the image's size, and a different size maps the dots by proportion (ARGUED). Heals
   follow the same path-only contract. A cheap guard would hold dots whose `frame` differs from the
   image.
3. **Saves.** VERIFIED above: a file changed by another program is never removed or overwritten; the
   refusal is loud and the other edits are retained in recovery until it is resolved.

Scratch and the recreated `target` deleted; every instance started here was shut down and its process
seen gone.

## Round 5: a queued Start carries the photograph's edits (code e6ea31e6f, record a26ed4473)

Merged into `impl/review-spot` (`de3639ff4`). Evidence in `reviews/spot-tool/round5/`.

**Verdict: not fit to merge as an on-by-default bug fix, as it stands.** The failing case is a Start
pressed while another stack renders, with the stack's photograph open. Its run now sends the
photograph's edits to the engine as `--region-recipe`. On a pixel-shift stack the engine then turns
colour carry off ("region repair is on"), and optical restoration with it. Today's queued Start
renders with both. The edits come back, and the picture loses the colour carry and restoration the
owner gets now.

The cause is older than this lane. `jobs.rs` `render_command` passes `--region-recipe` whenever the
request has a recipe, although its comment says a development-only recipe is saved "without sending
an inert repair argument". `colour-carry.rs` and `optical-restore.rs` treat any `--region-recipe` as
region repair. So an idle Start from Develop has always rendered this way. This round extends it to
the queued Start.

The fix belongs in `jobs.rs`: send `--region-recipe` only when an enabled region has a
`source_range`. With that fix, this round is fine as far as I could test it. The fix also mends
every Develop re-stack, so it may overlap lane restore-short.

What I ran:

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-ui` | exit 0, 1848 passed, 60 ignored; clippy `-D warnings` and fmt exit 0; release build exit 0 (desktop `d982a3b8d56b0c0e`) |
| Real renders (`restack.py`): a headless desktop with scratch state, catalog, output and capture settings; the kept four-shot capture `stack-1796900092655-8919` (dense-f8, chunk 1; 31 planes), read only (listing hash unchanged); two Starts under the GPU lock | No photograph open: no `region-recipe.json`; engine "colour carry: ON (default for pixel-shift stacks)", optical restoration on by default (not applied here: 1 usable tile of 8). Photograph open with one look edit: `region-recipe.json` written; "colour carry: off for this render ... region repair is on"; "optical restore: off ... colour carry is off". `result.tiff` `25ac6317b6ae5b64` against `6bd1377e70c4b94a` (MEASURED, `restack.json`) |
| The queued request has the same shape | The lane's test shows the queued run's request carries the editor's recipe. `jobs.rs` test `editing_master_and_recipe_are_explicit_arguments_in_the_reserved_run` shows any recipe adds `--region-recipe` (VERIFIED). A queued Start could not be pressed through the helper: `start_stack` is refused while a render runs |
| My neighbour tests (`review-r5-tests.rs`, appended to `app-activities-tests.rs` only to run, then restored) | 4 passed. Another photograph open when the run begins: the queued run takes its own photograph's saved edits, never the open one's. Edits file deleted while waiting: the frozen copy is used and the dots file is untouched. Unreadable dots file: edits without dots, file untouched. Two queued Starts of one photograph: each takes the edits as they stand (the second from the file the first launch saved) |
| Rule 56, the queue (`queue-old-review.py`, the lane's driver pointed at my helper; library from the lane's ignored test) | Candidates 7 and 10 each listed both queued Starts, moved one and saved. `activities.ground-spots` byte-identical. This build then read both in the new order, the first still with its photograph, crop, heal, look and dot (MEASURED, `queue-c7.log`, `queue-c10.log`) |

Other points:

- **A queued Start of a photograph with no edits.** With the photograph open, the request carries
  the editor's recipe, so the run gets `--region-recipe` and differs from today's queued Start (the
  failing case above). With no photograph open, both carry nothing, as today (the lane's test).
- **The activity file now holds a full development recipe.** It is a strict file that older builds
  read. Today every field in it is one candidates 7 and 10 know. A later recipe field would make an
  older build unable to read the activity file. Its next save would then replace the queue and the
  history. Rule 56 suggests keeping the recipe in the extras file, beside the photograph's path
  (ARGUED).
- **The size guard and a re-stack that changes the size.** A re-stack of the same capture keeps the
  master's size, so in normal use the guard does not fire (ARGUED). If a size ever changes, the new
  photograph holds the copied dots, which is safe. But clearing stays off there, with no way in the
  app to drop the held dots short of deleting their file. That is a dead end for the owner. A
  "discard these dots" action would remove it.
- **Unsaved edits when the editor closes.** Every close saves first. A failed save keeps the edits
  in recovery, and the queued run then reads the older saved edits: nothing lost (ARGUED from
  `flush`).

Scratch and `target` deleted; every instance started here was shut down and its process seen gone.

## Round 6: the engine gets the recipe only for a repair (code af4171ded, record 2dfa74b60)

Merged into `impl/review-spot`. Evidence in `reviews/spot-tool/round6/` and the scripts beside it
(`restack.py`, `queued.py`, `review-hook.py`, `review-r6-tests.rs`).

**Verdict: fit to merge, on by default: yes.**

- **Restoration and colour carry come back.** A Start from Develop with the photograph edited now
  renders the same picture as a first stack: colour carry on, restoration applied.
- **The off value works.** `STREHL_REGION_RECIPE=always` gives back the old picture exactly.
- **The queued Start with edits cannot happen.** In the product no photograph can be open while a
  stack renders, so the queued Start never carries edits. That correction applies to my own round
  4 and 5 findings, below.
- **Minor defects remain** (below). None of them costs the owner a picture or an edit file.

Checks:
- `cargo test --locked -p strehl-ui`: exit 0, 1852 passed, 60 ignored, on a quiet machine.
  - One earlier run, made while renders and builds ran beside it, failed the timing test
    `frame_trace::tests::a_run_injects_due_events_at_their_targets_and_writes_once`. That test is
    not this lane's, and it passed 3 times alone.
- clippy `-D warnings`: exit 0 ("Checking strehl-ui").
- `cargo fmt --check`: exit 0 on the clean tree. An earlier fmt run failed only on my temporary review
  tests, which were appended at the time.
- Builds (release; a fresh build needs NASM on `PATH`): desktop sha256 `b140976488b973e4`; the
  hooked variant `a37e6896126ee581`. Candidate 10 is `04b27bf65330294e`.

1. **"The recipe never decided anything else" (VERIFIED by reading every `region_recipe` use in
   `strehl-cli`).** The engine reads the recipe only in `region-repair.rs`, for enabled
   source-range regions. `applied_recipe` is `None` without one. Its presence alone also does these
   things, none of which changes a picture:
   - switches off colour carry, and so restoration (`colour-carry.rs` 183, `optical-restore.rs`
     1258);
   - refuses direct CFA and temporal energy (`merge_cmd.rs` 3151, `temporal-cpu.rs` 40), and the
     desktop already holds back the recipe in temporal mode;
   - adds the recipe to the sensor master's protected paths and provenance (`sensor-master.rs` 105,
     192), and the sensor master is off by default;
   - feeds the env-gated research check in `lens-research.rs` 770.

   Crop, heals, look, ground key and dots are applied at development, never at stacking. So with a
   development-only recipe, nothing that changes a picture is lost.
2. **The hang, and the queued Start (MEASURED in a real desktop; the rest ARGUED from code).**
   `start_stack` refuses while a render runs, so I built a review-only hook. With
   `STREHL_REVIEW_QUEUE_START` set, `start_stack` during a render calls the app's own `start_render`,
   which is the Start shortcut's path. It is not committed, and the source was restored. Findings in
   a live headless desktop (`queued-start-live.txt`):
   - **During a render nothing is open.** The workspace holds no photograph (`photo` null, the
     development reset), and `select_run` is refused ("Wait for the active operation").
   - **The code agrees.** `launch_render` resets the editor and sets `result` to `None`. Every path
     that opens a photograph (`reopen_run`, `open_history_photograph`, drops) refuses while a stack
     runs. So `start_edits()` is always `None` during a render. A queued Start in the product never
     carries a photograph's edits, in round 5 or round 6.
   - **The lane's 40-minute hang was a wait for something impossible.** Its test waited for a
     photograph to load during a render. It was not a deadlock on the GPU lock or the queue.
   - **A same-settings Start is refused.** A Start pressed during a render of the same stack with the
     same settings queued nothing: "This stack is already rendering with these settings". The agent
     cannot change settings during a render, so I could not drive a queued run end to end. UNVERIFIED:
     a queued Start's run after a restart.
   - **The edits-carrying queue code of rounds 5 and 6 is unreachable in the product.** It is
     harmless.
   - **Correction to my rounds 4 and 5.** In round 4 I reported that the owner can meet a queued
     Start that drops the edits an idle Start keeps. In the product no photograph is open during a
     render, so an idle Start pressed there would carry nothing too. That finding was wrong.
     Round 5's "not fit" also rested on a queued path that cannot be reached. Its cause, the
     `--region-recipe` sending, was real for every idle Start from Develop, and this round fixes it.
3. **The picture after a re-stack (MEASURED).** Product capture `stack-1796903300319-8919`, read in
   place, where restoration applies. Listing hash `8e1f0480fb1f8939` before and after. Headless
   desktops with scratch state, cache, catalog and capture settings, under the GPU lock. Pixels are
   compared decoded, because each build writes its own identity into the TIFF `Software` tag, so
   file hashes differ between builds (`product-renders.json`):

   | Build, session | Run | `--region-recipe` | Colour carry, restoration | Pixels |
   | --- | --- | --- | --- | --- |
   | this head | first stack | no | ON; restoration ON, applied (target sigma 0.70 px) | `c844000a39a4903a` |
   | this head | Start from Develop, crop, heal, look | no | ON; applied | `c844000a39a4903a` |
   | this head, `always` | first stack | no | ON; applied | `c844000a39a4903a` |
   | this head, `always` | Start from Develop, edited | yes | off: "region repair is on"; restoration off | `cc59b53748235bb7` |
   | candidate 10 | first stack | no | ON; applied | `c844000a39a4903a` |
   | candidate 10 | Start from Develop, edited | yes | off; off | `cc59b53748235bb7` |

   - The new photograph keeps its crop, heal and look (written beside it). No dot could be cleared on
     these captures (every click was "part of the subject" or "nothing lit"); dots travel by the same
     write as in rounds 4 and 5.
   - The kept chunk capture gave the same results in a third session (`queued-start-live.txt`).
   - A first stack, and a Start with no photograph open, render the same pixels as candidate 10.
4. **Exports without dots (DERIVED).** `strehl-edit`, `strehl-core`, `strehl-cli` and every engine
   crate, and `Cargo.lock`, are identical to candidate 10's source (its `strehl-source.zip`;
   `diff -rq --strip-trailing-cr`, 0 files). Only seven `strehl-ui` files differ. The export library
   is the same code, so earlier rounds' byte-identity results stand.
5. **Rule 56 (MEASURED).** A library written by this head's demonstration test held two queued
   Starts and one history entry, with the extras recipe given an unknown field.
   - Candidates 7 and 10 each listed both queued Starts, reordered them and saved. The queue and
     history were kept; the extras file was byte-identical.
   - This build then read them: both items, the first with its photograph and its unreadable recipe
     left out.
   - **Defect:** this build's next save **deleted the extras file** (875 bytes to none). The loaded
     item has no readable recipe, so `save_extras` has nothing to write, and the file's basis is
     `Read`. The same happened with a planted unknown-field file. So a later build's queued recipe,
     dots and photograph path are lost at this build's first queue save. That is the round 2 R1
     pattern again. It is low in weight: the photograph's own edits and dots are untouched, and per
     point 2 nothing in the product writes such recipes today.
   - Missing, empty (0 bytes) and truncated extras files: the queue loads with no extras, and the
     unreadable files are left byte-identical after a save.
   - An extras entry naming **another photograph** with a matching id and request hash is taken: the
     run would read that photograph's edits. It is matched by id and hash only. Only tampering or an
     id an older build reused for the same stack with the same settings could produce it (ARGUED).
   - The photograph round trip with candidates 7 and 10 was measured in rounds 4 and 5. This round
     changed nothing on that path (the edits and dots writers are unchanged).
6. **A real source-range repair still sends the recipe (VERIFIED by the lane's test
   `the_engine_gets_the_recipe_only_for_a_source_range_repair`, not rendered).** So the repair
   still renders without colour carry and restoration. The owner is told only indirectly: the Stack
   tab's Checks "Restoration" row shows the engine's reason, which is "colour carry is off", not
   "region repair is on" (`region-provenance.rs`, `pipeline.rs`; ARGUED). Nothing in Develop warns
   before a repair.
7. **Discard these dots (MEASURED and VERIFIED).**
   - **The notice shows.** Screenshot through the helper (`held-dots-notice.png`): a scratch
     photograph with 2 planted dots of another size shows "2 held dust dots are not applied here ·
     DISCARD THESE DOTS" under the warning. The buttons cannot be pressed through the helper (no
     agent operation), so the function was driven in tests (`review-r6-tests.rs`, 3 passed).
   - **Collisions:** every dated name the next seconds could take already existed; none was
     replaced, and the dots went to a new name.
   - **A read-only file** was moved with its bytes intact.
   - **A file another program rewrote after opening:** the new bytes were moved aside, nothing
     deleted.
   - **A file removed meanwhile:** an error, and the folder unchanged.
   - Unreadable dots are not offered.
   - Not caught: two renames racing within one second (`rename` replaces on Windows). That needs two
     programs, so it is ARGUED to be negligible.
8. **The off value (MEASURED).** `STREHL_REGION_RECIPE=always` sends `--region-recipe` again, and
   the edited Start's pixels equal candidate 10's edited Start (`cc59b53748235bb7`). It is declared
   in `check-defaults.py`.

The two changed tests:
- `temporal_energy_keeps_photo_edits_without_entering_the_inert_repair_consumer` still checks
  temporal mode and now also covers the source-range case.
- `editing_master_and_recipe_are_explicit_arguments_in_the_reserved_run` now uses a source-range
  recipe. It still checks both explicit paths and that `validate_settings` refuses a recipe without a
  retained master. One case is no longer tested anywhere: a development-only recipe without a
  retained master, which `validate_settings` still refuses.

Process note: I started the three product-stack render sessions without first checking the 35 GB
free-memory rule. Free memory read 37 GB just after them; I checked it before every later render.
Nothing failed.

Scratch and `target` deleted; every instance started here was shut down and its process seen gone;
the GPU lock released.

## Spot-flake: the restart test (branch impl/spot-flake 40bfef7dd, on main 3627c269e)

The review branch fast-forwarded to `40bfef7dd`. Evidence: `reviews/spot-tool/flake/arms.txt` and
`reviews/spot-tool/flake-arms.sh`.

**In short.** I found no sequence in which the installed build writes wrong edits or dots to disk, or
renders a photograph with another photograph's edits or with stale edits, on this path. The one
write that went wrong needs a second writer of the edits file inside one process, which only the test
made. The test change is fit to merge.

**A. The mechanism, and whether the product can reach it.**
- **The order in a frame is as the lane says (VERIFIED in `activities_frame`).** The gate's
  `heavy_busy` is `self.job.is_some() || activities.heavy_busy()`, and `activities` is the previous
  frame's report. `drive_queue` runs before this frame's report is built. A run the queue launches in
  frame K is therefore in frame K's report, so when it ends in a later frame the queue still waits one
  frame.
- **A same-frame start therefore needs a frame with no previous report while a job is running and
  the queue is free.** In the product that is only an app's first frame. No job exists at launch, and
  a restored queue comes back paused (ARGUED). The test made such a frame by keeping its pre-restart
  app and running its first frame late.
- **The launch's write cannot carry wrong edits (ARGUED from the code).** `launch_render` calls
  `reset_document`, and `flush` writes only when the editor has a loaded photograph that is not marked
  saved. The cases the root asked about:
  - **Photograph still loading:** `loaded` is `None`, so nothing is written.
  - **Editor reset to defaults:** `flush` runs before the reset, and afterwards `loaded` is `None`.
  - **Freshly opened photograph:** it is marked saved on load (`saved_revision` set), so nothing is
    written until the owner edits.
  - **Edits recovered after a crash:** they are written, as intended.
  - **Editor holding another photograph:** `edits_of` takes the editor's recipe only when its path is
    the queued photograph; otherwise it reads the saved file.
  - **Dots** are written only under the round 4 basis check.

  So the write holds either nothing or the owner's own unsaved edits.
- **Round 6 still closes the rest.** In the product no photograph is open while a stack renders, so a
  queued item never names a photograph (MEASURED in round 6, and again by the lane on candidate 13:
  `photo` null after every restart). The only way in is the lane's depth-repair window (section 4 of
  its record). That reads the owner's current edits, as the lane argues; it is not shown.
- **A second desktop editing the same photograph is a different matter, and an older one.** Edits
  are last-writer-wins: an instance holding unsaved edits overwrites the other's saved edits on any
  save. Dots are protected by the round 4 basis check. This lane neither changes nor causes that.

**B. Does the changed test still test its name (MEASURED, `flake-arms.sh`, 10 runs per arm, test file
only, restored after).**

| Arm | Result |
| --- | --- |
| As committed | 10 pass |
| A 300 ms sleep before the test's first poll (the render's end lands in the old session's first frame), hold kept | 10 pass |
| The same sleep, the lane's hold line removed | 10 fail, at the new assertion "the ended session started nothing" (left 0, right 1) |

- **The test still checks what its name says.** The restarted hub's run renders the photograph's
  saved edits and dots, and the edits and dots files stay byte-identical.
- **The hold removes only the old session's start,** which a real restart cannot have.
- **The new assertion fails when the hold is removed** and the first-frame timing is forced.
- **No test covers a render's end and the queue's next start in the same frame.** That frame cannot
  occur in the product (A), so no product test is needed. If one is wanted, the useful invariant is
  "launching a queued run writes a photograph's edits only from an editor holding unsaved edits". Its
  fixture should mark the editor saved, as a real load does; the test fixture `open_edited_photo`
  leaves it unsaved.

**C. The lane's "attach" probe is a fair stand-in for the read path, not for how the item is made.**
- It writes the queued item's photograph through the product's own `activity_queue::load` and `save`,
  in the format rounds 5 and 6 define.
- The run then goes through the real binary's `launch_queued`, `edits_of` and `read_saved_edits`.
- The frozen 0.0 against the saved 0.75 tells the two sources apart.
- Not shown, and in the product only through the depth-repair window: a queued item that names a
  photograph being created.

**The lane's claims:**
- Claim 1 (fault in the test only): stands. The mechanism is VERIFIED in code; "unreachable in the
  product" is ARGUED, with the round 6 and candidate 13 measurements behind it.
- Claim 2 (the installed build loses no edits on this path): stands as worded, MEASURED by the lane.
  Note that "does not ignore" holds only for a queued item that names a photograph, which the product
  makes only in the depth-repair window. An ordinary queued re-render carries no edits by design.
- Claim 3 (the fix is test only): stands. MEASURED here: the controls above.

Unshown: the depth-repair window; a queued run created from it; any real product frame where a render's
end and the next queued start fall together.

Scratch and `target` deleted; nothing of mine running; no desktop, render or GPU lock used.
