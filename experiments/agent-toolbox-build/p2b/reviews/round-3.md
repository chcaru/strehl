# Review of step P2, part b: the third round, and part c

Lane `tb-review-p2b`. Read: what changed from `d13dbf098` to the author's head `0798b2371`. Labels:
MEASURED, VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED. The reviewer changed none of the
author's code. All pictures and masters are made ones. Nothing was timed and nothing real was
rendered. The installed Strehl was not started.

## Verdict

1. **Part 1, the nine mends: fit to merge.** Each of M1 to M9 is closed by the probe that found it.
   One way past M4 is left (N4), and it was there before this round.
2. **Part c, a layer from an array: fit to merge behind its setting once N1 is mended, which is one
   line.** With the setting off, a command of the control interface still writes settings number 2
   into a photograph. That is what the setting is there to prevent. In all else this build with the
   setting off gave the same settings, files, exports and snapshot names as the build before part b,
   byte for byte.
3. **The setting may not be on yet for one of the owner's photographs.** The least set that must be
   true before:
   - the installed desktop has the stop for settings number 2;
   - `layer` itself puts number 2 into the photograph's settings, or it refuses until something does
     (N2). The stop alone does not help: it goes by that number, and the call leaves number 1;
   - the installed desktop runs with the setting on, or opens nothing that has a layer. This build
     with the setting off exports such a photograph without its layer too, and says nothing (N2);
   - the sentence about the ground is put right (N3). It tells an agent to do the thing that lights
     the ground most.
4. **What parts d and e must not repeat** is at the end.

## What is wrong, in order of weight

The probes are in this folder: `round-3-window-probes.rs` (in the window), `round-3-files.py` (the
small program alone), `round-3-desk.py` (running desktops), `round-3-cold.py` (the page of `layer`,
followed word for word). What they printed is in `results-3.txt`.

### N1. With the setting off, `set_develop` writes settings number 2 (MEASURED, b1)

An agent hands the control interface settings of number 2 with a layer in them, here one marked
`captured` whose pixels do not exist. The setting is off. The desktop takes them and saves them. In a
running desktop it answered "done", and the file had number 2 (`round-3-desk.py`, part 4). The build
from before part b refused the same command and kept number 1. After that this build shows the
photograph without edits and refuses every slider and export, until a person chooses "Put aside" or
the setting is on. A build without the stop would write over it.

`set_develop` puts the photograph's own layers back only if the settings that it was handed have none.
Key areas and Relief, in the same place, are always taken from the photograph. With the setting on,
the history refuses such a step.

**The mend:** `recipe.layers.clone_from(...)` always, as for key areas. Failing today: `b1`, and
`round-3-desk.py`, part 4.

### N2. A layer that no window has seen is lost without a word (MEASURED)

`layer` writes the history and not the settings. The number in the settings stays 1 until a window
with the setting on has saved. Three desktops then opened the photograph:

| Desktop | The settings say | What it did |
| --- | --- | --- |
| one without the stop, as the installed one, after a window had saved | number 2 | exported without the layer and without a word. The next slider wrote number 1 over it |
| the same, and no window had seen the layer | number 1 | exported without the layer and without a word |
| **this build**, with the setting off, and no window had seen it | number 1 | the same |

The history kept the layer in each case, and this build showed it again afterwards. So no work is
lost. A picture that is not the photograph goes out, though, and no mark goes with it.

The call asks nothing about the installed desktop. Nothing in the bench or in the program could
answer.

**The least guard:** the call writes number 2 into the settings under the lock that it holds anyway,
in the same step. Then each build with the stop refuses by itself, whatever its setting. Until the
installed desktop has the stop, `layer` refuses unless it is told so, for example by
`STREHL_LAYERS=installed` where the desktop is started. The probe that fails today:
`round-3-files.py`, section 6, and `round-3-desk.py`, part 2.

### N3. A layer before the curve lights the black ground, and the bench says that it cannot (MEASURED)

The README, the page of `layer` and the warning say it: before the curve, the ground key takes the
light off again. It does so for faint light only. The key reads the light with the layers in it. Light
above its threshold is "subject" to it, so the ground there is let through.

| Light laid on a black square of the ground | Before the curve, in the file | After the curve, in the file | What the call said |
| --- | --- | --- | --- |
| 0.002 | 0 of 255 | 0.5 | after: "it lights 576 pixels" |
| 0.02 | **86** | 5 | after: the same. Before: nothing |
| 0.3 | **255** | 77 | after: the same. Before: nothing |

The window's own render says the same (`g1`: 0, 44 and 147 of 255, also for a spot of 4 pixels). The
warning's advice, "lay it before='curve', where the ground key takes the light off again", makes a
black place seventeen times lighter in the second row.

Two smaller faults of the warning: it does not look at `strength`, so at 0.01 it still speaks of 77 of
255; and for a photograph without `renders` it ends without a word, where the page promises a measure.
The form "was not measured" is right.

**The mend:** measure a layer before the curve too, in the file or with the key's own rule, and take
the advice out. Put the three sentences right. Failing today: `g1`, and `round-3-cold.py`, section 2.

### N4. The marks of a photograph's first master are lost when a merge is taken back (MEASURED, a4, a4b)

The first master was marked by its own render. It was kept with its record
(`the-first.tiff.made.toml`). Then the stack was merged again, and that merge was taken back. The
window developed `the-first-linear.tiff`. It looked for a record beside that file, and there is none
under that name. The history has no word either, since the first master was never a step. An agent's
export was accepted.

A debt ("still to be checked") of a second master goes the same way: a merge step keeps marks, not
debts.

This is M4 once more. It is no worse than before this round.

**The mend:** the step of a merge also keeps the marks and debts of the picture that it replaces, from
the record that lies there at that moment. Failing today: `a4`, `a4b`.

### N5. A line that a hand wrote can call a layer "captured" (MEASURED)

The README says that a forged line lays nothing. A line with a wrong check lays nothing, and is named.
But the check is a plain sum that anybody can work out. With it right, a hand-written line laid a
layer with the mark `captured`, and one with "taken with the camera as it is". Nothing was said, and
those words would go into the exported file. The checked call refuses both words.

No sum can stop a program that writes the file. The words can be stopped.

**The mend:** the reader asks of each mark what the call asks, and does not lay such a layer. Failing
today: `round-3-files.py`, section 3.

### N6. Layers in a settings file vanish when their mark is not known (MEASURED)

Settings number 2 without a history, whose layer is marked with an unknown word: the first look is
refused in words, but the history has been begun by then. The second look finds a history without that
layer. It is gone, and `noticed` is empty. With pixels that are missing it is said rightly.

**The mend:** what is left out for its mark is named as what is left out for its pixels is. Failing
today: `round-3-files.py`, section 4.

### N7. A kept version with a layer (MEASURED, b2, b3)

- With the setting **off**, restoring a kept version that has a layer writes settings number 2. A real
  library has such a version only after the setting was on, so this one alone would not hold up the
  merge.
- With the setting **on**, the window says "Version restored" and shows the version without its layer.
  Nobody is told.

**The mend:** the restore asks the door first, and says what it leaves out. Failing today: `b2`, `b3`.

### N8. Nobody is told that an HDR file has a layer less (MEASURED, c4)

A layer after the curve is not in an HDR file, and it cannot be. The list of steps says so beside the
layer ("left out in HDR"). At the export nothing says it: not the answer, not the window, not the
picture's record. The program knows it (`layers_left_out` in the export's own report), and nothing in
the desktop or the bench reads that (VERIFIED). **The mend:** the answer, the window and `.made.toml`
name it, and the marks in the file are those of the layers that are in it.

### N9. Only the linear master is another one (MEASURED, a3)

A program wrote `master.tiff` anew and left the photograph itself. The window develops the new light
under the old steps, and nothing is said. The history knows the size and the sum of the old one, since
the third round. A render writes both files, so this needs a hand or a stopped render.

**The mend:** what the window develops is compared as well as what the history was written for.

### N10. A refused archive leaves a folder (MEASURED, c3)

The Archive preset writes the layers' folder first. When the picture's name is taken then, the export
fails and `<name>.strehl-history` stays. **The mend:** the picture first.

### Small

- After `layer(S, ...)`, `develop(S)` reads the settings file. Until an open desktop has saved, it
  gives the picture *without* the layer, with no note beside it and no word (MEASURED,
  `round-3-cold.py`, section 1). An agent who follows the page would think that its layer does
  nothing.
- The example of the page does not run: `S` and `mask` are not made, and on `stack('made')` the call
  is refused, "no photograph lies beside this history". The page does not say that a photograph needs
  a settings file beside it. `undo`, which the page names under "Gives", has to be imported too.
- "Work on S.light and hand the result back" is wrong for `after='curve'`: `S.light` is linear.
- "A Strehl of before this refuses the photograph's settings by their number and changes nothing" is
  true only for a build with the stop, and only after a window has saved (N2).
- Of two exports that wait at once, the first hears why it was not made. The second hears only that
  Strehl did not answer in time (MEASURED, a8).
- The control interface's `preview` of the finished picture hands out a PNG with a layer in it and no
  mark, in the file or in the answer (VERIFIED). `scripts/deliver.py`, `crops.py` and `crop_set.py`
  make JPEGs and carry no mark of any kind (VERIFIED).
- Relief's field is built again when a layer *after* the curve is switched, though it cannot change
  it.

## A. The nine findings of the second round

The probes were run as they were written, on `d13dbf098` (9 of 14 failed, the same nine as before) and
on the head, where all 14 pass. Two of them needed the folder without a `master.tiff` for which they
were written. The author's helper of the tests lays one there now, so the probes bring the older
helper along. In a running desktop (`desk.py masters`) the export after a merge was taken back is the
one from before it: the largest difference is 0 of 65,535. It was 2,583.

| | Closed | The new attack of this round, which the author's test does not have |
| --- | --- | --- |
| M1 | yes | the words `merge`, `Merge`, `merge `, `MERGE` by `record` and by `try`: the master stays as it was. `merge` is refused, the others are plain notes |
| M2 | yes | the same, after a merge was taken back |
| M3 | yes | the old photograph kept without its linear master: it stays, says why, and refuses the export. Only the linear master replaced: not seen (N9) |
| M4 | by its probe | a debt, and the first master: both lost (N4) |
| M5 | yes | the program ends while the file is held for 45 s, with an agent's work in between: both edits are there when it is opened again |
| M6 | yes | away and back while a command waits, and the command sent again: it is told no, and no edit is made twice or lost |
| M7 | yes | the same attack |
| M8 | yes | two exports of two agents wait at once, and a third asks for a look: the look took 62 ms. The first export then heard its reason, the second only "did not answer before the deadline" |
| M9 | yes (VERIFIED) | `fold(keep_picture=True)` keeps both files under names that the undo looks for |

## B. Laying a layer by any way but its own call

| Way | Laid | What is said |
| --- | --- | --- |
| `record` or a step with a layer more, one less, or other marks | no | refused in words |
| `try` with the kind `layer`, `record` with `Layer` | no | a line that lays nothing. No word |
| a line by hand, its check or its form wrong | no | named |
| a line by hand, its check right | **yes, with any words** | **nothing** (N5) |
| the settings by hand, no history yet | yes, as a step signed "begun with" | an unknown mark: **lost in silence** (N6) |
| the settings by hand, beside a history | no, the history's own stands | nothing. Its changed mark is ignored |
| `set_develop` of the control interface, setting on | no | refused (VERIFIED) |
| the same, setting off | **into the settings** | **nothing** (N1) |
| the layer's file changed under an open window | drawn no more | "its pixels are not as they were kept" |
| the history of another photograph | no | refused by the picture's sum |
| a kept version | N7 | N7 |

The file is hashed at each read. A copy that the window holds is used again while the file's length
and time are the same (VERIFIED).

## C. The marks on every way out

The author had no test for two of these ways. They are here: `c1` for the control interface's
`export`, `c2` for the Archive preset.

| Way out | In the file | Beside it |
| --- | --- | --- |
| `export` of the control interface: PNG, JPEG, TIFF, AVIF (MEASURED, c1) | yes | yes |
| ticked presets of the desktop, small and linear files (MEASURED, c6) | yes | yes |
| a long description, up to 2,020 bytes (MEASURED, c5) | yes | yes |
| a description of 2,047 bytes, where the limit is 2,048 (MEASURED, c5) | no export: refused, and the reason names the marks | |
| Archive (MEASURED, c2) | the picture has no layer | the settings name it with its marks, the pixels lie in a folder. Opened again it is drawn. Without its pixels the export is refused |
| HDR (MEASURED, c4) | yes, also of a layer that is left out | yes |
| `strehl develop`, `develop(S)`, `offer` (the author's tests, run here) | yes | yes, or on the page |
| `preview` of the control interface, the older scripts (VERIFIED) | **no** | **no** |

There is no export to a web site, and the clipboard takes only text (VERIFIED).

**Claim 8c is half right.** The README says that the mark of a left-out layer is not in an HDR file.
It is in it: the program writes the marks of all layers, and the author's own test asks for that. The
picture then says `drawn` about something that it does not show.

## D. The installed desktop and number 2

With the setting on, nothing stops an agent's `layer` on a photograph that a build without the stop
opens next. N2 names the least guard. With the setting off two ways are open: `set_develop` (N1) and a
kept version (N7). The desktop without the stop was a build of another lane, made before the stop; it
was run with scratch folders. The author's own older program was not found.

## E. Same bytes with the setting off

`desk.py off`, this build against the one from before part b: the same settings after each of 20
commands; the same files, exports and names in the snapshot, byte for byte. **Holds** (MEASURED). None
of those commands hands over settings of number 2: that is N1.

## F. How the layer reaches a frame (VERIFIED, not timed)

The loading thread and the history's thread read and hash the file. The small copy for the overview
and the drawing are made in the render's thread. Nothing is read, decoded or hashed in the frame,
neither at opening nor at a switch or an undo. The author's 6 MP test has its control and holds.

A rule 51 measure must cover more than the README's list: the frame in which the last copy of a big
layer is freed (switching off; 0.48 GB at 60 MP); switching on again, which reads and hashes the whole
file anew; the overview's first averaging; Relief with an after-curve layer; opening; undo; and each
of them at 24 and at 60 MP, with a full mask and a small one.

## H. The test that tries again

The race is the test's alone. Tests in one program share a small cache, and another test can push the
field out. In the desktop a field that was pushed out is built again: it costs time and changes no
pixel (VERIFIED). The tests that now say `rule` need a kind that `record` takes. They ask about order,
holds and reach, and still do (VERIFIED).

## I. The pages

The first screen has 45 lines, which is the limit, and names `layer`. The sentences that are not right
are in N2, N3 and "Small". What the page says about marks, refusals, taking back and cost holds.

## The claims

| | |
| --- | --- |
| 2. its own checked call; a forged line lays nothing | the first half holds. The second holds with these words: "a line with a wrong check lays nothing" (N5) |
| 3. a step like any other | holds, but for kept versions (N7) |
| 4. the marks leave with the picture | holds for each file that the program exports. Not for `preview` |
| 5. gone, changed, another size | holds |
| 6. setting off, the same bytes | holds for all that a desktop did before. The new way in is N1 |
| 7. no frame waits | holds by reading and by the author's test |
| 8. four things against switching on | (a) holds, and is wider than told (N2). (b) and (d) hold. (c) does not: the mark is in the file |
| 9. the black key | **does not hold** for a layer before the curve (N3) |
| 10. the suites | hold, see below |
| 11. older tests changed | holds |

## J. The suites on the head, run here

| What | Result |
| --- | --- |
| the desktop, all tests (`--bins`, six threads) | 2,204 passed, 0 failed, 67 ignored |
| the model, `-p strehl-edit` | 416 passed, 0 failed, 5 ignored |
| clippy for both, `--all-targets --no-deps -- -D warnings` | ended 0 |
| `test-history.py`, `test-history-file.py` | 36 and 8 passed, none skipped, with the programs of formats 1 and 2 |
| `test-bench-p1.py`, `test-bench.py` | 48 and 22 passed |
| the three smoothness suites | ended 0 |
| `test-help.py`, in parts | all 56 passed |

The build took 8.3 GB at its peak. `git merge-tree` of the head with `main` is clean.

## What parts d and e must not repeat

- **A step that no saved settings name.** Whatever draws must put its number into the settings when it
  is written, not when a window comes by.
- **A sentence about the ground that was not measured.** A function, a second pass and a mix can all
  light it. Measure the finished file, with the strength, before and after the curve.
- **A word that is asked for in the call and not at the reading.** The same check belongs in both.
- **Something left out without a word**: in HDR, in a kept version, in `develop(S)` before a save.
- **A door in one place.** `set_develop`, a kept version and a file by hand are ways in as well.
- A function of an agent's must not run in the window or by opening a photograph. What it gave is what
  is kept, with its marks and with the light that it was given, so that a changed step under it can be
  told.
- A mix as one layer must carry the marks of both halves. A mark of a master that went in is a mark of
  the mix.

## Not checked

- Any timing, any real photograph, any optimised build, the graphics card's path of a real merge.
- `exercise.py` was read and not run.
- The installed build itself.

## Limits not kept

- The builders' lock was also held while the tests of the model ran (1.5 minutes), since `cargo test`
  builds and runs them in one.
- One part of `test-help.py` was given 40 minutes under the card's lock by mistake. It was stopped
  after 15, and its rest was run in further holds.
- The reviewer's scratch on G: is still there: its removal was refused by a safety check.
