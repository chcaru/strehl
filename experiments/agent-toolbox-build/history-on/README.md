# The history made fit to switch on

Step P2 of the toolbox's plan (history, hold, layers inside the program) lies on main behind
`STREHL_EDIT_HISTORY`, off by default. This round took the list of what was still open, held each item
against the code of main f7150de99, mended what still stood, and prepared the trials that only the root
may run. A second round took what the independent reader found: it stands under "The second round".
**The switch stays off. Nothing is installed. No real photograph was opened, and nothing was timed.**
The first round was read by an independent reader (`reviews/review-history-on.md`). All checks of the
second are author-run until somebody has read them.

Words: MEASURED was run here with the command given. VERIFIED was read in the code. ARGUED was neither.

## The open list, by evidence

"Stood" is on main, before this round. The probes are the reviewer's own of round 5b, run once more on
main's programs and then on the mended code (MEASURED).

| Item | Did it stand? | Now |
| --- | --- | --- |
| S1 (condition 13), marks of a rule under a function | half: code that names its rule only while it runs lost it on a large picture, and at a place that was seen before | mended |
| S2 (condition 13), debts of a picture that a function reads | yes | mended |
| S3, words that help nobody | yes | mended |
| S4 (condition 14), `again=` over a picture of the same photograph | yes: 18029, 23725, 24674 where 25623 is right | mended: 25623 each time |
| S5, no record for code after the curve | yes, with the setting off too | mended |
| Ctrl-C in `again=` leaves a layer off | yes | mended |
| R6, light reached through slots, a class, a module, four deep, `stack()` inside | yes | mended to six deep; the page says what stays unknown |
| R6, nobody is told when the other capture's settings change later | yes | stays, the page says so: see the second round |
| R7, no sentence in *Allow layers* | yes | mended |
| R8, "ask again in a moment" that never comes | yes | mended |
| R9, R10 | no, mended in round 5 | |
| Part f, one Relief number for the subject | not built | built, see below |
| Part f, the field is built again when a layer after the curve is switched | yes | mended |
| One damaged line closes a history for good | yes | it can be shut out |
| A layer refused as the first step leaves a history begun | yes, any first step | mended |
| The undo button lit for nothing | yes | mended |
| `develop` of the bench with a `master.tiff` that is gone | not as written: the bench opens linear masters only, never the toned picture (VERIFIED, `photograph.is_master`) | nothing to mend |
| An open window learns that an older Strehl wrote over a layer only when it opens the photograph again | yes. It shows and exports the layer, and its next save is refused | stays, see the second round |
| Edits kept from a save that failed become a step that changes nothing | yes (VERIFIED) | stays, harmless: see the second round |
| The program ends between the settings file and the line of a layer | ARGUED: the file names a layer that no line has, and nobody was told that it was laid | mended in the second round |
| B3, a render to a new place does not take its history along | yes (VERIFIED: nothing calls `copy_to`) | mended in the second round |
| Conditions 2, 3, 4, 8: acts at the owner's desktop | open | written down below, for the root |
| Conditions 5 and 9: a real photograph of 60 million pixels; smoothness, time, memory | open | prepared below, for the root |
| Condition 7: the ground that each layer lights | done before this round | |

## One Relief number for the subject

**What was wrong.** Relief measures three things on the picture: its pivot, the light that it holds, and
a map of gains. Covers and regions were in what it measured. So one covered crumb moved every pixel a
little, an agent's cover was refused where the person held any place, and the map was built again.

**What it is now.** Relief is measured on the subject without its covers, its regions, its key areas and
its dust. A cover then takes the gain from where it takes its light. One word says that it is so:
`relief_bare` in the settings of the history.

**Where it is kept.** In Relief's own file beside the photograph:
`{"format":1,"relief":0.8,"bare":true}`. The settings file never holds it. The format stays 1. A Strehl
of before keeps the word when it writes the file, and shows Relief the old way.

**An old photograph.** Its file has no such word. It loads and renders as it did. It gets the new way
when somebody sets Relief to another strength in a window or a bench with the history on, and the step
says so: "measured on the subject alone". With the setting off nobody gets it.

**Not covered.** A layer *before* the curve is light of the photograph, so Relief still measures it, and
such a layer reaches everywhere with Relief on. After the curve it does not.

## A damaged line is shut out

A damaged line closes the whole history, and that is right until its person has seen it. Then the person
presses *Shut out the damaged line* in Develop, or asks `strehl-history --person` for the call `shut
out`.

- The whole file as it was is kept beside it: `<photo>.strehl-history.damaged-<print>.jsonl`.
- Each damaged line becomes a `cut` line of its number. Every other line stays byte for byte.
- **The photograph then stands as its settings file has it.** An undo that is lost would bring back what
  the person took off. What the lines that are left do not give becomes one step more. A layer whose
  line is lost is laid again from its kept pixels.
- The window says what each line was, as far as it can be read, and that a hold is to be set again.
- An agent is refused: a hold or a limit may have stood in that line. A line of a newer Strehl is not
  damaged and is not shut out. Nor is line 0: without the settings that it began with, no step says what
  the picture was.

Planted (MEASURED, `history-mend-tests.rs`): every line of a history with every kind of act, each spoilt
in seven ways (cut in half, its first half gone, other text, one letter, zeros, a line end in it, a
wrong word); two lines of one number in both orders; three lines at once, two of them together and one
the last.

## Off against main

With the setting off the desktop reads and writes what main does; the existing tests for that pass
unchanged. The model gives Relief the old way when the setting is off, and a test holds it. "Main" is
main before the first round, f7150de99. **What differs with the setting off, all of it:**

1. A file of code after the curve gets a record beside it, only where the render owes something (S5).
2. The bench keeps a small note beside a place of code that named its rule while it ran (S1).
3. A first step that is refused leaves an empty history file and no begun one.
4. `strehl-history` knows the call `shut out`. Main refuses the word.
5. Where a history is damaged, the bench says as well who can shut the line out.
6. A photograph that had the setting on once keeps what it got: Relief with the word `bare` is shown the
   new way, its report says "measured on the subject alone", and a second copy of the history that lies
   there is read and kept up. None is begun, and no such word is written where none was.

A layer is refused with the setting off, on main too. So what was mended in the marks and the running
again of layers (S2, S4, R6, Ctrl-C) is not met there.

The reader found the fourth difference of the first round: a refusal over a hold told an agent to set
Relief anew, "off and on". With the setting off that is untrue. It is now said only where the setting is
on (`relief_that_is_set_here_lets_a_cover_act_where_it_lies`).

## For the root to run

In Git Bash, from the root of this checkout. `$S` is a scratch folder that exists, `$PHOTO` a finished
picture of about 60 million pixels in its render's folder; nothing else is to be filled in. Take a turn
on the card before each line but the first three. Every line sets the four folders itself, so no program
reads a setting of the owner's.

```
S=G:/strehl-work/tb-history-on/trial; B=G:/strehl-work/tb-history-on/bin/release; PHOTO=...
mkdir -p $S/l $S/r $S/t; (cd $B && sha256sum -c SHA256SUMS.txt)
T=experiments/agent-toolbox-build/history-on/trial.py; P="--exe $B/strehl-ui.exe --history $B/strehl-history.exe"

LOCALAPPDATA=$S/l APPDATA=$S/r TEMP=$S/t TMP=$S/t python -B $T $P --made --out $S/made
LOCALAPPDATA=$S/l APPDATA=$S/r TEMP=$S/t TMP=$S/t python -B $T $P --photo "$PHOTO" --out $S/real --dry
LOCALAPPDATA=$S/l APPDATA=$S/r TEMP=$S/t TMP=$S/t python -B $T $P --photo "$PHOTO" --out $S/real --measure
LOCALAPPDATA=$S/l APPDATA=$S/r TEMP=$S/t TMP=$S/t python -B scripts/check-history-smoothness.py \
    --exe $B/strehl-ui.exe --history-program $B/strehl-history.exe --run $S/real/run \
    --second-run $S/real/without --catalog $S/real/both-projects.json --out $S/smooth
```

The release programs were built from a88cfed63; what came after it is tests, scripts and this page.

| Program | SHA-256 |
| --- | --- |
| `strehl-ui.exe` | `bc9d7e08c0e5b6105fe87ee54b69fefee08e3de4b176547216544c3d7d0122fa` |
| `strehl-history.exe` | `9b66ebf0b1e3ff0000a5e992634beec8fbbaf20742c9a27642a883d33ca3c522` |
| `strehl.exe` | `71df7b4af695fcfb140b860f596de029ba2713bde7eb1e57413cc44caad7acf7` |

What they do, in that order:

1. The trial on a drawn picture: does the script itself work here?
2. `--dry`: it writes nothing and says what is in the way.
3. **The trial on a copy** (condition 5, and the last lines of lane 4). It copies the photograph into
   `--out`, works on the copy only, and shows at the end that the original is as it was. `--measure`
   prints seconds and the desktop's largest memory, on and off: they mean something on a quiet PC only.
   Exit 0: all ok. 1: something is wrong. 2: it could not run.
4. **Smoothness, on and off** (condition 9), on the copies that the trial leaves, on a quiet PC. Both
   arms in turns, five pairs, with 10 lines and with 5,000. Exit 0: no regression. 1: one; repeat it
   once. 2: the PC was restless or the history did not work. It was launched by nobody yet: only its
   copying was tried.

The second copy of the history writes once more for each line. Lines 3 and 4 time that as well (rule
51). **One thing more is owed that no script does:** a real render of a small stack, asked from a
photograph with a hold, in a desktop with the setting on. The tests do that with an engine that only
copies files.

**At the owner's desktop**, in this order, with what each has to show:

1. (Condition 2) Install the build that has this branch. Look that no older Strehl is started on that
   library: a shortcut, a copy in another folder. A Strehl of before asks for a newer one and changes
   nothing.
2. (Condition 3) Set `STREHL_EDIT_HISTORY=on` where the desktop starts and where the bench runs. Develop
   shows the steps under Versions; before a first change no history file lies beside the photograph.
3. (Condition 5) Copy one real photograph's settings files away. Then one slider, Ctrl+Z, close, open.
4. (Condition 4) Only then the person presses *Allow layers*. If a folder nearer to the photograph says
   otherwise, the window now says so.
5. (Condition 8) The way back, before an older Strehl is installed: every layer off; the settings file
   then says number 1; *No longer*; the setting off. Relief that was set meanwhile stays, and an older
   Strehl shows it the old way.
6. The five acts of `p2b/README.md`, under "What the lane of the next candidate tries": the two builds
   in turn, a real merge in its place and to a new place, the keys in a native window, a drag while an
   agent works, and a close in the half second after a slider.

## The second round

From the reader's findings and the seven parts that the root made of them.

**1. The trial's race was the trial's own.** `trial.py` read the sliders in one look at the window and
sent them all back with the number of a later look. A step that came between was then taken back, and
the trial called that WRONG. Now the values and the number are of the same look, and a command that is
refused is made anew from a fresh one. `test-trial.py` plays a step between two looks: on the old trial
it failed, contrast 0 where 1 is right. *Can the program lose a step so?* No (MEASURED,
`a_step_that_comes_in_between_is_not_written_over`): a command written for an older look is refused with
"Workspace changed"; and one that comes before the window has taken in another's step changes only what
it changes, so the other's step stands. That test passed at once: it found no fault.

**2. The fourth difference with the setting off** is corrected, and the list above is complete as far as
I could find.

**3. A history whose end is lost.** No line can tell of the lines after it. So every line is now written
into a second file too, `<photo>.strehl-history.spare.jsonl`, once the first has it.

- The first is cut, emptied, full of zeros or gone: the lines are read from the second at once, so a
  hold holds. Bench and window say which lines were gone and whether a hold or a limit was among them.
  The next step puts them back, and that is said until a person has done something there.
- The first went on otherwise after the loss: the first counts, for its person may have meant it. The
  second is put aside under a name of its own, and that is said.
- A damaged line that the second has whole is put back, not shut out.

Its limits. A history from before this build, or made with the setting off, has no second copy until its
next line with the setting on. If both files are lost while no window is open, nobody can say so. Who
takes a history away on purpose takes both files. It costs one more write a line, and it is not timed.

Faults of mine in this that were found on the way, each with a test now:

- The second file was read after the first one's lock was let go. A line that came between looked like a
  loss (`a_reader_beside_a_writer_never_says_that_lines_are_gone`).
- With the setting off, a person who shut out a damaged line got a second copy. The comparison with main
  found it, no test did (`the_second_copy_follows`, its last part).
- 500 rounds of wounds by chance (`wounds_by_chance_are_shut_out_too`) found two small ones: an empty
  line where a power cut had left a half one, and a piece of a whole line that was called a loss.

**4. Checks that no test saw.** See the table below.

**5. A new render takes the history along**, as the plan has it (`p2a/README.md`: "gets a copy of the
history by `copy_to`, as it gets the settings"). Started at once, from the queue, or as a depth repair:

- Every line comes along, so holds and limits bind there. One line says whose picture it is now.
- The settings are those that the render was asked for with. What was changed while it ran is taken back
  in the new place by one step, which has a switch.
- Layers are off: they were made for the old pixels. They stay in the list with their switch.
- A person who edits while a depth repair runs: main does not carry those edits into the repaired
  picture. That stands, but they are lines of its history now.
- A history that cannot come along, as a damaged one, stops no render. The new place then begins one
  that says so for good: that what was held does not count there, and to say it again.
- The old place is not touched. With the setting off a new render gets no history, as before.

Only the desktop asks a render from a photograph's edits. A merge that the bench or `strehl stack`
writes into a new folder has no settings there either, so no history.

**6. The four that were left standing.**

- *The program ends between the settings file and the layer's line*: mended. The layer is laid by the
  next one that looks, signed by Strehl, and it is said.
- *An open window notices late that an older Strehl wrote over a layer*: may stand. The person's steps
  are lines of the history and are not in the file that was written over. The late save is refused in
  words, and the step is there after it (MEASURED, the last line of
  `n2_an_open_window_saves_over_the_file_of_a_layer`).
- *A failed save can leave an empty step*: may stand. It changes nothing and hides nothing, and its undo
  gives the same picture.
- *No word when the other capture's settings change*: may stand. No person's work is lost: the layer's
  pixels and the other's settings are both there. A picture may be out of date, and the page says so.

**7. For the root's trial**: release builds and one list of commands, under "For the root to run".

**Added: `test-history.py` without the program.** It gave 51 errors. Now its first line says what is
missing and how to name it, what needs the program is skipped, and it ends with 0.

### What was run in the second round

**The trial** on a drawn picture, three times, with the release programs of the last code: all ok. It
now has a step more: the end of the file is lost under an open window. Its spoilt line is cut after 50
letters and no longer after 60, because letter 60 of a line of the "window agent", with a number of two
digits, is the blank in that name, which the program leaves behind the line that it puts back, so that
the file was one byte longer and the trial said WRONG.

**Off against main again**, with the reader's own four probes, on the same release programs beside its
build of main (MEASURED):

- The desktop: 32 commands, six exports and a preview, the same settings and the same bytes. Four of the
  snapshots differ, in clock times, in names that are drawn by lot and in the count of changes only.
- `strehl develop`: 98 of 108 alike. The other ten all have `bare` in Relief's file (point 6).
- `strehl-history`: 22 of 26 questions alike, and every line of the file (points 3 and 4).
- The bench: 133 calls with the same words. The files differ by point 1, by the empty file of point 3,
  and by names that hold a place or a process number.

**Checks against tests.** Each was taken out by itself, and it was looked whether a test fails.

| Part | Held by the code | Seen by a test |
| --- | --- | --- |
| The model (`strehl-edit`) | 76 | 76 |
| The window (`strehl-ui`) | 24 | 24 |
| The bench (`scripts/bench/history.py`) | 15 | 15 |

These are the author's of the first round, the reader's 30, and those of this round. All 16 that no test
had seen are seen now. Ten of all these were seen by no test when this round first took them out. Two of
them brought out faults: both files taken away right after a step of the window went unnoticed, and a
piece of a line that stands whole was called a loss. 88 of the 100 in Rust were taken out before the
last changes and not again after them.

**Suites** on the last code: `strehl-edit --lib` 282 passed (4 ignored), `strehl-ui --bins` 2252 passed
(67 ignored), `strehl-cli --lib develop` 19 passed; `test-history.py` 74 passed and one skipped,
`test-history-file.py` 7 and one, `test-check-history-smoothness.py` 10 and one; `test-bench.py` 27,
`test-bench-gaps.py` 75, `test-bench-p1.py` 69, `test-trial.py` 1; of `test-help.py` the examples of
every call of a history. Clippy with `-D warnings` on `strehl-edit` and `strehl-ui`, tests as well:
clean. The rest of `strehl-cli`'s tests was not run.

`test-history.py` has 75 tests. Without the program 71 are skipped and 4 run; with it 74 run and one is
skipped.

One test of the window from before this work, `a_look_is_answered_while_an_export_waits`, waits five
seconds for an answer and failed at times while the PC was full of builds (1 of 15 runs by itself).
`hole_a_folder_away_for_a_moment_is_taken_as_none` failed once in a whole set, on a file that Windows
held, and passed in the others. Whether main fails as often was not measured.

**Still owed before the switch goes on**

- An independent reader for this round.
- The trial on a real photograph of about 60 million pixels; smoothness, time and memory, with the
  second copy's write in them.
- A real render of a stack from a photograph with a hold.
- The acts at the owner's desktop.
- A trial on a photograph that has a layer already: `trial.py` cannot do that.

## What was run in the first round

All on made pictures, on this branch's own programs, in scratch folders (MEASURED).

**The trial on a small made picture**, 900 by 600, `trial.py ... --made`: all ok, exit 0. Seventy-one
steps by a person and two agents, by the model and through the window; the person's undo from under
seventy; a restart; six exports and two ticked presets, each to the byte what the setting off gives; one
covered crumb with Relief on moved 218 pixels, none of them far from it; a layer on and off; a spoilt
line shut out. `--dry` on that copy: the names, sizes and times of all files were the same before and
after, and no folder was made. The original of a real photograph was not tried: that is the root's.

**Off against main.** Program `strehl develop` of this branch and of main, on one master and one toned
picture with ten covers and ten regions, with Relief at 0.8 and without: eight pairs of files (TIFF,
PNG, AVIF, HDR AVIF with its gain map) are byte for byte the same.

The window of this branch, with the setting off, beside the window built from main's `crates`
(`p2b/review/desk.py ... off`): after each of 20 commands the same settings; the same settings file, PNG
and TIFF byte for byte; the same names in the snapshot; and a foreign history file beside it was not
touched.

**Cures and checks taken out.** Each cure and each check was taken out by itself, and its test failed;
put back, it passes.

| Part | Taken out | Seen by a test |
| --- | --- | --- |
| The bench (`scripts/test-history.py`) | 12 | 12 |
| The model (`strehl-edit`) | 31 | 31 |
| The window (`strehl-ui`) | 11 | 11 |

Fourteen of these were seen by no test at first. Tests were added for them, and one fault came out: what
a function opens by `stack()` inside it was not found that way. A twelfth cure in the window changed
nothing, since every save waits for the step already: it was taken out for good. The mended code has 25
new tests.

**Suites** on the last code: `strehl-edit --lib` 268 passed (4 ignored), `strehl-ui --bins` 2242 passed
(67 ignored), `strehl-cli --lib develop` 19 passed; `test-history.py` 71 and `test-history-file.py` 8
passed, one skipped in each; `test-bench.py` 27, `test-bench-gaps.py` 75, `test-bench-p1.py` 69; of
`test-help.py` the examples of every call of a history, and what needs no program (the whole was
stopped: it takes the card too long); clippy with `-D warnings` on `strehl-edit` and `strehl-ui`: clean.
`strehl-cli` has clippy errors of before this round, none in the lines that it changed. The rest of
`strehl-cli`'s tests was not run.

## What the first round did not reach

- The trial on a real photograph, smoothness, time and memory (conditions 5 and 9): prepared, not run.
- The acts at the owner's desktop (conditions 2, 3, 4 and 8): written down, not done.
- The steps of the settled table that say "stays".
- A trial on a photograph that has a layer already: `trial.py` copies its history for the one arm and
  not for the other, so the exports with the setting off are refused there. Take one without layers.

## Lines written by hand, for no bench call did it

In `trial.py`: starting a desktop on a copy with settings of its own (`Trial.start`, `take`, `env`),
asking it and waiting until it rests (`ctl`, `do`, `rest`), an export by the window and its comparison
(`export`, `presets`, `same_picture`), and spoiling a line (four lines). The bench did the layer:
`layer` and `undo`.

In `test-trial.py`: a window made of nothing, that takes a step between two looks.

Counted from git, round one: 2,940 lines added in code and tests (1,209 of them in tests); round two:
2,101 (1,398 in tests). In both the bench was called for two things, `layer` and `undo`, in the trial.
This lane builds the bench and the program; it worked on no photograph.
