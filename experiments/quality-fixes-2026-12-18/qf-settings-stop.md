# Lane qf-settings-stop: a settings file that cannot be read stops the desktop

Status: built, not merged. Branch `impl/qf-settings-stop`, base main `7602e7eb3`. Rule 56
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

Each save also reads the file first. One that was read at the opening and cannot be read at the save (a newer
Strehl wrote it meanwhile) is kept, the save is refused with the reason, and the changes stay in the window and in
the recovery folder. The settings shown are then the person's own, so exports go on.

**Read again** opens the photograph again from its files. **Put aside** renames the file in its folder to
`<name>.strehl-edits.put-aside-<date>-<time>.json`, and the photograph's dots, Relief, plate and key areas files
with it, by a move that never replaces a file (`-2` when the name is taken). While the settings file cannot be moved,
nothing is.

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

All in `app-unread-settings-tests.rs` and `app-unread-settings-ways-tests.rs`, except where named. VERIFIED: the 11 tests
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

Added work (ARGUED from the code): none for a tile; for a frame, one look at an empty field in Develop and Export; for a save, one read
of the settings file on the save's worker. Nothing was timed.

## Other checks

Clippy with `-D warnings` and `cargo fmt --check` pass for `strehl-ui`. The 613 tests of the filters `app::`,
`edit_workspace`, `develop_station`, `export_station`, `workspace_history`, `activity`, `export_` and `agent` passed three
times of three with four threads.

With all threads on a busy PC some of these tests fail now and then, on the base too: 9 of 36 runs of the base's test
program and 8 of 36 of this branch's failed (MEASURED, in turns of 12). Most are the queue's tests, which wait
at most five seconds. `agent_exports_use_the_real_writer_and_preserve_existing_files` failed once on this branch and
never on the base; alone it passed 40 of 40. That these are races of the tests under load is ARGUED, not shown.

## Not built

- No command for an agent to read again or put aside: putting a file aside is the person's action. An agent sees the
  words in the snapshot's `settings_unread`.
- The command line (`strehl develop`) was not touched.
- The sliders are not greyed out: a drag springs back, and the reason stands in the notice.

## Owed

An independent review; the desktop's whole test set; the smoothness measurement; a round trip with the installed build
before a package.
