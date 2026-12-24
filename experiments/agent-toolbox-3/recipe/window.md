# The desktop's window and a marked master

The desktop was built from this branch (`cargo build --locked --jobs 6 -p strehl-ui`, debug) and started
with its own scratch `LOCALAPPDATA`, `APPDATA`, `USERPROFILE`, cache, catalog and output folder. The installed
program was not started, and no capture or master of the owner's was used. The masters are one made-up picture
of 900 by 600 pixels, the same bytes in three folders.

```text
desktop --headless --agent-session-out S --catalog C --preview master.tiff --edit --output-dir O
strehl-control.py --exe desktop --session-file S snapshot
strehl-control.py --exe desktop --session-file S call --request -
    {"expected_revision":N,"command":{"operation":"export","file_name":"one","format":"png",
     "color_space":"srgb","hdr":false}}
strehl-control.py --exe desktop --session-file S export-ticked
strehl-control.py --exe desktop --session-file S shutdown
strehl-control.py --exe open.cmd screenshot --catalog C --route develop --edit --png P
strehl-control.py --exe open.cmd screenshot --catalog C --route export --export --png P
```

`open.cmd` is one line: the desktop with `--preview master.tiff` and whatever follows. The script's
`screenshot` cannot name a photograph.

| Master | `export`, one PNG | `export-ticked`, Web and HDR |
| --- | --- | --- |
| 1. `master.tiff.made.toml` with one debt and two marks | exit 1, refused, nothing written | exit 1, refused, nothing written |
| 2. No record beside it | exit 0, `one.png` | exit 0, "Wrote 2 files" |
| 3. A record with `marks = []` and `owed = []` | exit 0, `one.png` | exit 0, "Wrote 2 files" |

**1.** Both refusals say: "This photograph is marked NOT CLEARED, NOT TIMED: master.tiff.made.toml says what is
still to be checked, and an export from here would lose that. Use the command line: strehl develop master.tiff
--out PICTURE". The program then shuts down in order, exit 0.

**2.** MEASURED against a desktop built from `1c9b8fc91`, the main commit this branch began at, on the same
folder: `one.png` is the same file, `f95a1c2952a4`. The JPEG and the AVIF have the same length and differ in
6 and 2 bytes, the seconds and minutes of the time written into them.

**3.** No mark reaches the files. None of the words of the record is in the three files' bytes, and no
`.made.toml` is written beside them. There was none to lose; but that the master was made by recipe is not
told either. The desktop writes no record at all yet.

**The fault this run found.** At `ca8fe7128` the one-file route answered "queued", exit 0, saved a version
"Export · one.png" and refused only then, where the asker does not look. The refusal stayed as a failed
operation of the photograph's history, and `shutdown` was refused for it. `start_tracked_export` now asks
before it queues anything. `a_master_with_marks_is_exported_by_neither_way` holds it (MEASURED: it fails without
the change), and the table above is from the program with the change. By the source, closing a window goes
through the same check as `shutdown`; that was not tried.

**What the window shows.** The Export station gives the refusal at the top of its panel, with Dismiss. The
control script cannot press the station's button, and a request that is refused goes back to the asker and not
to the window. So that one picture was made by a test in a scratch copy of the source, not kept, which sends
the station what its button sends. The other six pictures are the script's.

**Not shown.** No real window was opened; every picture was painted without one. "Export again" shares the
batch's stop but was not tried. An independent view bundle is copied by its own command, which has no stop.
