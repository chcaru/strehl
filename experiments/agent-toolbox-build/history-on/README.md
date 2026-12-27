# The history made fit to switch on: first round

Step P2 of the toolbox's plan (history, hold, layers inside the program) lies on main behind
`STREHL_EDIT_HISTORY`, off by default. This round took the list of what was still open, held each item
against the code of main f7150de99, mended what still stood, and prepared the trials that only the root
may run. **The switch stays off. Nothing is installed. No real photograph was opened, and nothing was
timed.** All checks are author-run until an independent reader has read them.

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
| R6, nobody is told when the other capture's settings change later | yes | stays, the page says so |
| R7, no sentence in *Allow layers* | yes | mended |
| R8, "ask again in a moment" that never comes | yes | mended |
| R9, R10 | no, mended in round 5 | |
| Part f, one Relief number for the subject | not built | built, see below |
| Part f, the field is built again when a layer after the curve is switched | yes | mended |
| One damaged line closes a history for good | yes | it can be shut out |
| A layer refused as the first step leaves a history begun | yes, any first step | mended |
| The undo button lit for nothing | yes | mended |
| `develop` of the bench with a `master.tiff` that is gone | not as written: the bench opens linear masters only, never the toned picture (VERIFIED, `photograph.is_master`) | nothing to mend |
| An open window learns that an older Strehl wrote over a layer only when it opens the photograph again | yes. It shows and exports the layer, and its next save is refused | stays |
| Edits kept from a save that failed become a step that changes nothing | yes (VERIFIED) | stays, harmless |
| The program ends between the settings file and the line of a layer | ARGUED: the file names a layer that no line has, and nobody was told that it was laid | stays |
| B3, a render to a new place does not take its history along | yes (VERIFIED: nothing calls `copy_to`) | stays |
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
unchanged. The model gives Relief the old way when the setting is off, and a test holds it. **Three
things differ with the setting off too, and are meant:** the record beside a file of code after the
curve, only where the render owes something (S5); a small note beside a kept place of code that named
its rule while it ran (S1); and a refused first step leaves an empty history file and no begun one.

## For the root to run

`$EXE` is a `strehl-ui.exe`, `$HIST` a `strehl-history.exe`, both built from this branch. `$OUT` is a
folder that does not exist yet. `$PHOTO` is a finished picture of about 60 million pixels in its
render's folder.

**The trial on a copy** (condition 5, and the last lines of lane 4). It copies the photograph into
`$OUT`, works on the copy only, and shows at the end that the original is as it was. Take a turn on the
card first.

```
python experiments/agent-toolbox-build/history-on/trial.py --exe $EXE --history $HIST --photo $PHOTO --out $OUT --dry
python experiments/agent-toolbox-build/history-on/trial.py --exe $EXE --history $HIST --photo $PHOTO --out $OUT --measure
```

`--dry` writes nothing and says what is in the way. `--measure` prints seconds and the desktop's largest
memory, with the setting on and off: they mean something on a quiet PC only. Exit 0: all ok. 1:
something is wrong. 2: it could not run. `--made` in the place of `--photo` draws a small picture.

**Smoothness, on and off** (condition 9), on the copies that the trial leaves, on a quiet PC.
`LOCALAPPDATA` has to be a scratch folder: the script refuses otherwise.

```
python scripts/check-history-smoothness.py --exe $EXE --history-program $HIST --run $OUT/run \
    --second-run $OUT/without --catalog $OUT/both-projects.json --out $OUT/smooth
```

It plays both arms in turns, five pairs, with 10 lines and with 5,000. Exit 0: no regression. 1: one;
repeat it once. 2: the PC was restless or the history did not work. Only its copying step was tried
here, on the made copies; it launched nothing.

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

## What was run here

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

## What this round did not reach

- No independent reader has read it. Every "mended" above waits for that.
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

Counted from git: 2,940 lines added in code and tests (1,209 of them in tests) against two calls of the
bench. This lane builds the bench and the program; it worked on no photograph.
