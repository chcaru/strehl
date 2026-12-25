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
