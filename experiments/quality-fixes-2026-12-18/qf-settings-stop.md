# Lane qf-settings-stop: a settings file that cannot be read stops the desktop

Status: built, reviewed twice (fit after changes, then fit after one line), all made; not merged. Branch `impl/qf-settings-stop`, base main
`7602e7eb3`; main `e8e888811` is merged in. Rule 56
([ledger](../../docs/agents/engineering-ledger.md#rule-56)).

## The fault, shown on the base

A photograph's settings file (`<name>.strehl-edits.json`) that was there and could not be read was taken as
none. MEASURED on the base's code with the four tests of `app-unread-settings-tests.rs`, committed alone first
(`54c973cd1`): after opening, one file is exported by hand and one by the ticked presets, a version is saved,
the exposure slider is moved, and the photograph is closed.

| Case | Test | On the base |
| --- | --- | --- |
| A newer Strehl wrote it (number 2) | `settings_of_a_newer_strehl_are_not_written_over_and_nothing_is_exported` | FAILED: 2 files exported, 3 versions saved, the file written over |
| Damaged (half the file) | `damaged_settings_are_not_written_over_and_nothing_is_exported` | FAILED, the same four faults |
| Over the 2 MiB limit | `settings_over_the_size_limit_are_not_written_over_and_nothing_is_exported` | FAILED, the same four faults |
| Held by another program at the opening, let go before the slider | `settings_another_program_held_for_a_moment_are_not_written_over_and_nothing_is_exported` | FAILED, the same four faults |
| Control: a file that reads | `settings_that_read_are_exported_and_saved_as_before` | passes |

One part does not fail on the base: a file still held without sharing when the save runs is not written over
there either, because the rename is refused by Windows (ARGUED from the code, not run on the base).

## The stop

`edit-unread-settings.rs` reads the file and answers absent, read, or unread with the reason. Only a file that is
not there is "none". While the opening's answer is "unread":

- the photograph is shown with first settings, to look at only;
- every change is refused with the reason (`EditorState::replace`, the live sliders, and `begin_edit`, which puts
  back what a control changed directly), so there is nothing to save;
- exports, versions, restoring a version and a new stack with this photograph's settings are refused;
- nothing goes over the file, also when it can be read again later, until the photograph is opened again.

Each save also compares the file first with what this session read or wrote. One that cannot be read at the save, or
that is another file by then, is kept, the save is refused with the reason, and the changes stay in the window and in
the recovery folder (see "After the review"). The settings shown are then the person's own, so exports go on.

**Read again** opens the photograph again from its files. **Put aside** renames the file in its folder to
`<name>.strehl-edits.put-aside-<date>-<time>.json`, and the photograph's dots, Relief, plate and key areas files
with it, by a move that never replaces a file (`-2` when the name is taken). While the settings file cannot be moved,
nothing is.

A build older than the stop still writes over a newer file, so a roll-back brings the fault back.

## After the review

An independent review found four changes to make before the merge. Its tests are
`app-unread-settings-review-tests.rs`, committed alone first byte for byte, with mine for its findings
(`app-unread-settings-changed-tests.rs`). MEASURED: every test named here FAILED on the build before the change and
passes after it. (The race test's tries were spread better over a save after its first run; its pass lines are the same.
`a_photograph_that_is_away_is_not_without_settings`, for the queue's route, was written after the change.)

| Change | Before | Now | Tests |
| --- | --- | --- | --- |
| 1. "Not there" is believed only while the photograph itself is there, looked at after each of two reads | The folder away for a moment while the photograph opened: first settings without a word, an export, the file written over | It counts as not read, with the reason "the photograph's folder could not be reached when it was looked for". A queued stack asks the same way | `hole_a_folder_away_for_a_moment_is_taken_as_none` |
| 2. The settings file has a basis, as its side files have: absent, or the SHA-256 of what was read or last written | A readable file from another program or another window was written over | Nothing is written, the notice says that the file changed on disk, with **Read again** and **Put aside** | `hole_a_readable_file_this_window_never_read_is_written_over`, `hole_a_newer_file_written_between_the_check_and_the_rename_is_lost`, `a_file_changed_under_strehl_is_kept_and_read_again_shows_it`, `a_changed_file_is_kept_when_the_photograph_is_left_and_opened_again`, `a_file_changed_after_a_lock_is_kept_when_the_photograph_is_opened_again`, `a_file_that_lands_during_a_save_is_seldom_lost` |
| 3. "Save look..." is refused in `save_current_look` | A preset was made from first settings | Refused with the reason, no name is asked for | `hole_a_look_is_saved_from_first_settings`, `a_look_is_refused_with_the_reason` |
| 4. A line that is no longer true goes | "Saving previous photo edits: not saved ..." stayed after all was saved | It goes with the last save that was owed; so does the line of a close that could not save | `a_line_that_is_no_longer_true_goes` |

What change 2 does with the person's changes: **Read again** shows the file as it is now, and one Undo brings the
refused changes back (they then go over a file that was read). **Put aside** renames the other program's file and saves
the changes in a new one. Leaving the photograph and opening it again keeps both the changes and the refusal. A file with
the same bytes stops nothing, and neither does one that was taken away: writing then loses nothing
(`the_same_bytes_and_a_file_taken_away_stop_nothing`, which passed before too).

### The window that is left

A save compares three times: before anything is written, before the side files are, and last right before the rename. The
new settings are written and synced beside the file before the last two, so between the last compare and the rename there
is no slow step. What is left is the time from the last read of the file to the end of the rename call. A file that
lands in it is lost. MEASURED with the test that renames a newer file in while a save runs, over a file that this window wrote
itself: 16 and 8 of 600 forced tries lost it, and 469 and 475 were refused; the rest landed after the save. The test before
the change refused none. (The review's own race test goes from 509 lost to 0, but it puts a file back by hand before each
save, so now all 600 are refused by the first compare. It does not measure the window.)

ARGUED, not tried: a compare and a rename are two calls, and I know of no Windows call that renames only if the file there is still
a given one. To close it needs a lock that both programs honour, which an older or a foreign program does not. It
could be made harmless instead by a replace that keeps the replaced file (`ReplaceFileW` with a backup name),
which is then looked at and put back when it is not the one expected. That is not built.

After such a loss nobody is told. The other window is refused at its next edit with its changes kept; if it closes without
one, it says nothing.

The second look found this window fit to ship as a stated limit; its runs lost 12, 12 and 18 of 600 forced tries.

If a file lands between the second compare and the last, and that very save also changes a side file (the dots, Relief,
the plate, the areas), the side file is already written when the save is refused.

### The small ones

- Put aside's notice names every file it renamed and its new name (`the_notice_names_every_file_that_was_put_aside`).
- An empty file says "it is empty", and one of zeros "it holds nothing but zeros"
  (`an_empty_file_is_said_in_plain_words`).
- A side file that another program holds at Put aside stays, and is not used. Before new settings are written it goes aside
  as well; while it cannot, nothing is saved and the line names it. So the old Relief never comes back with new
  settings, also when Strehl was closed in between (`a_side_file_that_stayed_is_never_used_with_the_new_settings`). How
  it is known: no settings file is there, the side file was not read with settings, and a
  `<name>.strehl-edits.put-aside-*` lies in the folder. A side file whose settings file was simply removed, with nothing
  put aside, stays where it is, as before.

Three places of the review's tests were changed, each marked "by the lane": the look test no longer needs a name field
(it is refused before one is drawn), the stayed Relief file is looked for under its new name, and the queue's side files
test is ignored, being owed. My own queue test got a photograph on disk, because "none" now needs one.

## After the second look

Its tests are `app-unread-settings-review-tests-2.rs`, byte for byte (`save_current_look` is visible to them). MEASURED, each FAILED
before and passes now:

- **"Saving retained edits: not saved ..."**, the line of Retry saving, stayed after all was saved: `again_the_line_of_retry_saving_goes`.
- One more beginning was unknown: **"Edits could not be saved: ..."**, of a close that could save neither beside the photograph nor for
  recovery: `the_line_of_a_close_that_could_not_save_goes`. With "Saving edits", "Saving previous photo edits" and "Edits retained in
  application recovery" these are all the lines about a photograph's edits in that place (VERIFIED by a search of the crate). "Presets could
  not be saved" and "Photograph history could not be saved", also of a close, stand in the same place. They are about other files, a save
  of the settings does not make them untrue, and nothing takes them away; that is as on the base, and owed.
- **Side files had no last compare.** Another window's Relief landing during a save was lost in 541 and 537 of 600 forced tries;
  the base has this too (DERIVED). Now each side file is written beside its place first and compared again right before it is replaced or
  removed (`SideSave::apply`). In my test, 540 of 600 were lost before and 7 and 5 now: `a_side_file_that_lands_during_a_save_is_seldom_lost`. The
  same window as the settings file's is left. When a second side file is refused, a first one of that save is already written.

Known, and left:

- Closing after Read again without Undo loses the refused changes.
- An orphan Relief file "kept on disk as it is" may later go aside without a word.
- When a side file cannot be moved, the words name the file and "another process", but not which one or what to do.
- With the folder flapping, "none" still came twice in about 89,000 reads; what is left is at most one export from first settings.

## The desktops of this lane

Written before the first one was started. How the desktop chooses its folders (VERIFIED in the source): the
catalogue and with it the caches, logs and activities from `--catalog`, else `%LOCALAPPDATA%\Strehl`; the capture
settings, which name the camera host and with it the plugs, from `--capture-settings`, else
`%LOCALAPPDATA%\Strehl\capture.json`; the library folder from `--output-dir`, else Windows' own Pictures folder, which no
variable moves, so `--output-dir` is always given; the engine's cache from `STREHL_CACHE_DIR`.

Every start is this line, `<room>` a scratch folder of the lane and `<tag>` a fresh folder in it:

```text
strehl-ui.exe --headless --agent-session-out <room>\<tag>\session.json --catalog <room>\<tag>\projects.json --capture-settings <room>\<tag>\capture.json --preview <room>\<photo folder>\master.tiff --edit --output-dir <room>\<tag>\out
```

`capture.json` is made by the script and holds `{}`: no host, no key. `LOCALAPPDATA`, `APPDATA`, `USERPROFILE`,
`HOME`, `TEMP`, `TMP` and `STREHL_CACHE_DIR` are `<room>\home`; every other `STREHL_` and `RAYON_` variable is removed. A
picture is the same program through `scripts/strehl-control.py screenshot` with `--catalog`, `--capture-settings` and
`--output-dir` in the same way. The photograph is made by the script (900 x 600, no capture). Each desktop is asked to
close, and ended by its own process id if it does not.

Script: [`desktop.py`](qf-settings-stop/desktop.py). MEASURED: 18 headless desktops were started in three rounds
(the words changed twice), each closed when asked with exit 0, and no program of the lane was left running.

## What a person sees

MEASURED on the last build, one made photograph for each case. An agent's `export` and `set_adjustments` were refused
with the same reason, nothing was exported, and the settings file kept every byte in all four.

| Case | The reason in Develop's notice | Picture |
| --- | --- | --- |
| Newer | "a newer Strehl wrote it (settings number 2; this one reads number 1)" | [whole window](qf-settings-stop/newer.png), [Export page](qf-settings-stop/newer-export.png) |
| Damaged | "it is damaged (EOF while parsing a value at line 8 column 4)" | [panel](qf-settings-stop/damaged.png) |
| Over the limit | "it is larger than the 2 MiB that Strehl reads" | [panel](qf-settings-stop/over-limit.png) |
| Locked | "another program has it open" | [panel](qf-settings-stop/locked.png) |

The whole notice: "This photograph's settings file could not be read: *reason*. The photograph is shown with first
settings, to look at only. Nothing is changed, saved or exported, and *file* stays as it is. Put aside renames that
file in its folder and starts from first settings; nothing is deleted." Under it: **Read again**, **Put aside**. The
Export page says at its head: "This photograph's settings file could not be read, so nothing is exported or stacked
with it. Develop says why and what to do." A file that is whole and holds a field this build does not know, with a
known number, says "it holds something this Strehl does not know". When only a save finds the file unreadable: "Your
changes are not saved: the settings file on disk cannot be read now: *reason*. ..." with **Save again** and **Put aside**.

## Routes, and how each was tested

The first round. All in `app-unread-settings-tests.rs` and `app-unread-settings-ways-tests.rs`, except where named. VERIFIED: the 11 tests
of the two files pass; the pass lines of the first five are as committed before the fix. (One check inside the slider
helper, that the slider had moved, was taken out before their first run: the stop may refuse the move.)

| Route | Test |
| --- | --- |
| One file, ticked presets, Save version, a slider and its autosave, closing | the four tests of the fault |
| The same routes' reasons; the view bundle; a look; an agent's adjustments and Relief; a new stack; the Export page | `every_route_refuses_with_the_reason` |
| The notice and both links drawn, in each case | `develop_says_why_and_offers_both_ways_on` |
| Read again and Put aside pressed while locked, then Read again once free: read, exported and saved as before | `a_locked_file_is_read_again_when_asked_and_all_is_as_before` |
| Put aside pressed: every byte kept, a taken name not replaced, Relief's file moved with it, then edited and exported | `put_aside_keeps_every_byte_and_starts_from_first_settings` |
| A newer file written after the opening: kept at the save, at Save again and at the close; the changes are not put on by themselves at the next opening, and Put aside saves them in a new file | `a_file_that_a_newer_strehl_wrote_meanwhile_is_not_written_over` |
| Locked at a save, saved when asked again | `a_file_locked_at_a_save_is_saved_when_asked_again` |
| A queued stack: queueing refused with the reason; one queued before goes with the settings frozen then and says so, or does not start | `a_queued_start_never_takes_unreadable_settings_as_none` (`app-activities-tests.rs`) |

Not tested on its own: restoring a version, and the settings a finished depth repair carries (VERIFIED by reading
only). The view bundle's refusal was tested without a bundle open; it comes before the bundle is looked for.

## Settings that read: the same bytes

MEASURED: a desktop from the base (`base.exe`, SHA-256 `965fafbbbcb9`) and one from this branch (`a4a2f1f48816`), both
debug builds, opened the same made photograph with settings that read, took exposure 1.25 and exported. PNG, JPEG,
TIFF and AVIF are the same bytes, and so is the saved settings file.

Added work (ARGUED from the code): none for a tile; for a frame, one look at an empty field in Develop and Export; for a save, three
reads and hashes of the settings file. A routine save runs on its worker; the save at a close and when a photograph is left
runs on the window's thread, and so do its reads. Nothing was timed.

MEASURED again on the merged tree after the review's changes, with the same base desktop and a new one from this branch
(`379bbf6f9634`): PNG, JPEG, TIFF, AVIF and the saved settings file are the same bytes. Two more headless desktops, both closed when asked with exit 0.
And once more after the second look and the merge of main `e8e888811`, which adds modules to `strehl-edit` (`lib.rs`), a crate the desktop is
built from (`a78045dae83e`): the same bytes again, two more desktops, both closed when asked with exit 0.

## Other checks

Clippy with `-D warnings` and `cargo fmt --check` pass for `strehl-ui`. The 613 tests of the filters `app::`,
`edit_workspace`, `develop_station`, `export_station`, `workspace_history`, `activity`, `export_` and `agent` passed three
times of three with four threads.

With all threads on a busy PC some of these tests fail now and then, on the base too: 9 of 36 runs of the base's test
program and 8 of 36 of this branch's failed (MEASURED, in turns of 12). Most are the queue's tests, which wait
at most five seconds. `agent_exports_use_the_real_writer_and_preserve_existing_files` failed once on this branch and
never on the base; alone it passed 40 of 40. That these are races of the tests under load is ARGUED, not shown.

After the review, on the merged tree (main `ada7a88b2`): the same filters are 635 tests now and passed three times of three with
four threads, the 33 tests of this lane and the review five times of five more; clippy with `-D warnings` and
`cargo fmt --check` pass. After the second look, on main `e8e888811`: 650 tests passed three times of three, the 48 tests of this lane
and both review files three times of three more; clippy and the format check pass.

## Not built

- No command for an agent to read again or put aside: putting a file aside is the person's action. An agent sees the
  words in the snapshot's `settings_unread`.
- The command line (`strehl develop`) was not touched.
- The sliders are not greyed out: a drag springs back, and the reason stands in the notice.

## Owed

Before a package, in the review's order: a round trip with a copy of the installed build; the four cases on a release build; the
desktop's whole test set; the smoothness measurement. Then:

- A queued stack leaves an unreadable side file (dots, Relief, plate, areas) out without a word; the base does too. The review's
  test for it is in the tree, ignored.
- The words: what to do when a side file cannot be moved, and that an orphan side file went aside.
- "Presets could not be saved" and "Photograph history could not be saved" stay in Develop after they are saved.
- "It is stacked with the settings of when it was queued" is not shown in Develop: the filter there hides every notice with the
  refusal's words, also when no such photograph is open any more.
- The view bundle is refused needlessly: it copies no settings.
- `ReplaceFileW` with a backup, for the window above, if it is wanted.
