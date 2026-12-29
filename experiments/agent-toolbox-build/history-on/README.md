# The history made fit to switch on

Step P2 of the toolbox's plan (history, hold, layers inside the program) lies on main behind
`STREHL_EDIT_HISTORY`, off by default. This round took the list of what was still open, held each item
against the code of main f7150de99, mended what still stood, and prepared the trials that only the root
may run. A second round took what the independent reader found: it stands under "The second round".
**The switch stays off. Nothing is installed. No real photograph was opened, and nothing was timed.**
The first two rounds were read by an independent reader (`reviews/review-history-on.md`). A third, small
one took what that reader found in the second: it stands under "The third round". It was read as well,
and a fourth, small one took the three faults of that reading: "The fourth round". It was read too, and
a fifth took the two small things that were left and what the root's trial on a photograph found: "The
fifth round". It was read and merged, and a sixth took what that reading left: "The sixth round". The
checks of the sixth are author-run until somebody has read them.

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
  damaged and is not shut out. Nor is line 0, unless it can be put back (the fourth round): without the
  settings that it began with, no step says what the picture was.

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

7. What a person gets back who shuts a damaged line out, and its words (the third to the fifth round).
   Whole lines before a torn one at the end close the history there too, and hands take turns. (A layer
   is refused with the setting off, so F12 is not met there.)

A layer is refused with the setting off, on main too. So what was mended in the marks and the running
again of layers (S2, S4, R6, Ctrl-C) is not met there.

The reader found the fourth difference of the first round: a refusal over a hold told an agent to set
Relief anew, "off and on". With the setting off that is untrue. It is now said only where the setting is
on (`relief_that_is_set_here_lets_a_cover_act_where_it_lies`).

## For the root to run

**What it needs.** Three programs of one build: the desktop `strehl-ui.exe` and `strehl-history.exe`,
both for the trial and for `check-history-smoothness.py`; `strehl.exe` for neither. They are built with
NASM on the PATH, by turns in the builders' queue:

```
cargo build --release --locked -p strehl-edit -p strehl-ui --bin strehl-history --bin strehl-ui
```

The desktop here is a file in scratch that the scripts start with settings of their own. It is never the
installed one. These were built so from 37b4ceb8e; what came after it is tests, the words of the page of
`layer`, and this page.

| Program | SHA-256 |
| --- | --- |
| `strehl-ui.exe` | `eec247d5fdc1f7447559fd5d71900112da98507d5d9a93779782e0958a51312a` |
| `strehl-history.exe` | `1b0b1f2823d207ee8cb00d5973bf65330f536f1c5c8d748a131a91df92730ad1` |

**The photograph.** A finished picture of more than 55 million pixels in the folder of its render, with
its linear `master.tiff` beside it, without a layer, with Relief not at 1, and not open in the owner's
window. It is only read. `S` is a scratch folder outside every library and every capture. Lines 4 and 6
want twice the files of the photograph and 6 GB each, line 5 three times and 12 GB; `$S/layer` and
`$S/timed` can go as soon as they are judged, and line 7 needs `$S/real`. **Line 7 wants 150 GB of room;
delete the smoothness folder afterwards:** `$S/smooth`, which is
`G:/strehl-work/tb-history-on/trial/smooth`. It copies the photograph and its master at every launch and
deletes none: about 140 GB at 57 million pixels, by the reader's count. Fill in `S` and `PHOTO`, nothing
else.

In Git Bash, from the root of this checkout. First the shell, once:

```
S=G:/strehl-work/tb-history-on/trial; B=G:/strehl-work/tb-history-on/bin/release; PHOTO=...
T=experiments/agent-toolbox-build/history-on/trial.py; P="--exe $B/strehl-ui.exe --history $B/strehl-history.exe"
mkdir -p $S/l $S/r $S/t
```

Then these, in this order. Each sets the four folders itself, so no program reads a setting of the
owner's. **Go on only if the one before has passed.**

```
# 1
(cd $B && sha256sum -c SHA256SUMS.txt)
# 2, card
LOCALAPPDATA=$S/l APPDATA=$S/r TEMP=$S/t TMP=$S/t python -B $T $P --made --out $S/made
# 3
LOCALAPPDATA=$S/l APPDATA=$S/r TEMP=$S/t TMP=$S/t python -B $T $P --photo "$PHOTO" --out $S/real --dry
# 4, card
LOCALAPPDATA=$S/l APPDATA=$S/r TEMP=$S/t TMP=$S/t python -B $T $P --photo "$PHOTO" --out $S/real
# 5, card
LOCALAPPDATA=$S/l APPDATA=$S/r TEMP=$S/t TMP=$S/t python -B $T $P --photo "$PHOTO" --out $S/layer --layer
# 6, card, quiet PC only
LOCALAPPDATA=$S/l APPDATA=$S/r TEMP=$S/t TMP=$S/t python -B $T $P --photo "$PHOTO" --out $S/timed --measure
# 7, card, quiet PC only; 150 GB of room; delete the smoothness folder afterwards: rm -r $S/smooth
LOCALAPPDATA=$S/l APPDATA=$S/r TEMP=$S/t TMP=$S/t python -B scripts/check-history-smoothness.py \
    --exe $B/strehl-ui.exe --history-program $B/strehl-history.exe --run $S/real/run \
    --second-run $S/real/without --catalog $S/real/both-projects.json --out $S/smooth
```

| Line | It has passed when |
| --- | --- |
| 1 | every program says `OK` |
| 2 | it ends with 0 and its last line is `all ok`: the script itself works on this PC |
| 3 | it ends with 0 and says `in the way: nothing`. Look that it says more than 55 million pixels, that a linear master lies beside it, and that it carries no layer |
| 4 | 0 and `all ok`. Look that six exports are named, each "the same as with the setting off", none "in length only"; and that the photograph that was named is as it was. Open `real/run/trial-*.png` once beside the owner's own export |
| 5 | 0 and `all ok`. Look that each export says "the layer is in it, and nowhere else", and that with the setting off each is refused. Open `layer-png` once: a blue square, right and below the middle |
| 6 | 0 and `all ok`; then compare its seconds and its largest memory, on against off. No limit is written for them: the root judges, and what is left over the setting off is the owner's to accept (rule 51) |
| 7 | it ends with 0. With 1, once more: a regression counts when it comes twice. With 2 the PC was restless or a launch failed: there is no verdict |

Another end of lines 2, 4, 5 and 6: something is wrong, or it could not go on, and the last line says
which. Line 3 ends with 2 where something is in the way, and names it.

**Not while the PC is busy:** lines 6 and 7, for nothing that they print counts beside a build, a
render, a capture or a game. Lines 1 to 5 compare pictures and lines, and may run beside other work, by
turns on the card and with room in memory for a desktop with this photograph. On a full PC a line may
say that the window did not follow in two minutes: then that one is run again.

If a run has to be stopped by force: end its desktop by the number in `session-*.json` of its `--out`,
and no other. Each run wants an `--out` that is not there yet. Afterwards `$S` can go as a whole.

Line 7 was launched by nobody yet: only its copying was tried. The second copy of the history writes
once more for each line; lines 6 and 7 time that as well (rule 51). **One thing more is owed that no
script does:** a real render of a small stack, asked from a photograph with a hold, in a desktop with
the setting on. The tests do that with an engine that only copies files.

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
- A damaged line that the second has whole is put back, not shut out. So is every other line that is
  gone in the same place (the fourth round).

Its limits. A history from before this build, or made with the setting off, has no second copy until its
next line with the setting on. If both files are lost while no window is open, it is said only where
something else of the history lies there still: see the third round. Who takes a history away on purpose
takes both files. It costs one more write a line, and it is not timed.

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
  that says so for good: that what was held does not count there, and to say it again. Where only the
  pixels of a layer do not come, the history comes and says which (the fourth round).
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

- An independent reader for the fifth round.
- The trial on a real photograph of about 60 million pixels; smoothness, time and memory, with the
  second copy's write in them.
- A real render of a stack from a photograph with a hold.
- The acts at the owner's desktop.

## The third round

**1. A lost hold was called a piece.** Two lines, both whole, had one number, and the second was a hold.
The person shut it out and was told "a piece of line 9, which stands whole, was taken out". The cause:
the words for a piece asked whether *any* whole line begins with this text, and the line begins with
itself. Now a piece is only what is shorter than the line that counts, and begins as that line does. The
test failed first (`a_second_line_that_is_shut_out_is_called_what_it_was`: a hold, a limit, a version,
an undo; at the end and in the middle; first and second of the two).

What a person is told, for each line that is shut out (as of the fourth round):

| What stood there | What is said |
| --- | --- |
| A damaged line that the second copy has whole | line 9 was damaged and is back as it was, from the second copy |
| A line that is whole, and only a line end beside it is gone | line 9 is back as it was: only a line end beside it was gone |
| A damaged hold or limit | line 9 was damaged and is shut out; it was: hold. It holds nothing now: set it again |
| Another damaged line | line 9 was damaged and is shut out; it was: step |
| A damaged line that says nothing of itself | line 9 was damaged and is shut out; what it was cannot be read. If it was a hold or a limit of yours, set it again |
| A second whole line of one number, a hold or a limit | a second line 9 was shut out; it was: hold. It holds nothing now: set it again |
| Another second whole line | a second line 9 was shut out; it was: step |
| The beginning of a line that stands whole beside it | a piece of line 9, which stands whole, was taken out |
| A line of which nothing is left, beside a damaged one | line 9 is gone as well, and nothing says what it was. If it was a hold or a limit of yours, set it again |
| Text without a number | a piece was damaged and is shut out, then as for a line. Nothing, where it is a piece of a line that came back in that place, or stood there in its stead |
| Lines that only the second copy has, elsewhere in the file | what the second copy had besides is kept in (its file) (line 9, a hold or a limit of the person's among them). It does not count |

The first of two whole lines goes, and not the second, where the next line was written after the second.
The same line twice, letter for letter, is no damage and closes nothing. One doubt stays, on the safe
side: where a line stands whole and a torn copy of it that does not begin as it does lies beside it, a
hold is called lost that still holds.

**2. The eight checks without a test.** Seven have one now. The eighth was no check: a word in the new
render's own step that said what that step had seen, which is what it sees without the word (VERIFIED).
It is taken out.

| What was taken out | The test that sees it now |
| --- | --- |
| The check against the line before, and the one against the line after, each alone | `a_damaged_line_comes_back_from_the_second_copy` |
| A second copy that ends in half a line; one without its last line end | `a_second_copy_that_was_cut_itself_gives_what_it_has` |
| Zeros left behind what comes back | `an_end_that_is_gone_is_said_and_comes_back` |
| The reading again when the first file is begun in between | `a_history_that_was_begun_in_between_has_lost_nothing` |
| The word in `render.log` | `a_render_whose_history_did_not_come_along_says_so_in_its_log` |

These seven passed at once: the code was right, and nobody had held it.

**3. Both files lost with no window open** is said now, where it can be known. Beside a history lie the
pixels of its layers and merges, and copies that were put aside; and an emptied second file shows by
itself that it had lines. Where one of these is there and no history is, the next opening says: "The
history of this photograph is gone: its two files are away or empty, though … lies there. The picture
and its settings stand. Its steps and versions are not here any more, and nothing that you held is held:
hold it again". A new history begins with that line and says it for good; bench and `strehl-history` say
it too. It costs a look into one folder, and only where a photograph has no history.

It cannot cry wolf in these, each with a test (`a_photograph_that_lost_nothing_is_never_told…`): a
photograph that never had a history; a copy of a picture and its settings alone; a first step that was
refused after its file was kept, whose history was taken back; the setting off. **What stays silent:**
where both files are taken away, a photograph without a layer, a merge or a mended damage has nothing
left that shows it; and two files that were cut at the same line read as whole. To say those too, a
third file or a word in the settings file would be needed. The third could go with the other two, and
the settings file is read by a Strehl of before: neither was built.

**4. The trial carries a layer.** `trial.py --made` lays a square of light before the curve first, and
it goes through the seventy steps, the undo, the restart and every export, HDR as well. Each export has
the square and nothing else that differs. With the setting off a layer is refused, on main too: the
trial shows that each export is refused in words and that the settings file stays as it was. The
comparison with the setting off is made while the layer is switched off; then it is switched on again
and the picture is the one from before. It stays through Relief, a second layer, the spoilt line and the
lost end. A photograph that has layers already carries those; `--layer` lays one on any other.

**5. For the root**: one list of commands, above, with what to look at after each.

### What was run in the third round

**The trial** on a drawn picture with a layer, three times with the release programs above: all ok. Once
more on a drawn picture that had a history with a layer before the trial began: all ok. The first run of
the new script called one thing WRONG that was its own: beside a file with a layer lies a `.made.toml`,
and it had counted that as a picture.

**Off against main of today** (7da62a744, the reader's programs of the merged tree), my own commands
(MEASURED): the desktop, 32 commands, their exports and every file beside the photograph the same;
`strehl develop` 108 of 108 alike; `strehl-history` 26 of 26 questions alike and every line of the file;
the bench, 133 calls with the same words. The snapshots differ in clock times, in names drawn by lot,
and in the sums of the two preset files: main against itself differs in the same. Against main before
this work the six points above are still all that was found: `strehl develop` 98 of 108, the ten with
`bare`; `strehl-history` 22 of 26, the call `shut out` and the empty file.

**Checks against tests**, each taken out by itself:

| Part | Held by the code | Seen by a test |
| --- | --- | --- |
| The model (`strehl-edit`) | 102 | 102 |
| The window (`strehl-ui`) | 29 | 29 |
| The bench (`scripts/bench/history.py`) | 16 | 16 |

In them: the reader's eighteen less the one that was no check, and 14 of this round's own words. All 131
in Rust were taken out in this round; after the last small change those of the lost history and of the
words once more. Of the bench only the new one was.

**Suites** on the last code: `strehl-edit`, the whole crate, 460 passed (5 ignored); `strehl-cli`, the
whole crate, 905 passed (45 ignored) and one failed, the example in the words of `Command::Stack`, which
fails on main too; `strehl-ui --bins` 2,254 passed (67 ignored). `test-history.py` has 76 tests: with
the programs 75 passed and one was skipped, without them 4 run and 72 are skipped, exit 0. One run of it
failed before that, in a test of the ground: the PC had less than 10 GB free and `strehl develop` was
stopped for it. `test-history-file.py` 7 and one skipped, `test-check-history-smoothness.py` 10 and one,
`test-bench.py` 27, `test-bench-gaps.py` 75, `test-bench-p1.py` 69, `test-trial.py` 1. Clippy with `-D
warnings` on `strehl-edit` and `strehl-ui`, tests as well: clean.

## The fourth round

The reader found three faults more in the third. Each has a test that failed first, and three neighbours
or more of each were tried.

**1. A lost line end loses no line (F8).** The line end between a step and a hold was gone. One damaged
text got one number, so the hold came back from nowhere and was not named, though the second copy was
whole. Now a damaged text is taken apart: each line in it begins with its number and ends in its check.

- A line that stands there whole is put back as it is, with or without a second copy.
- The second copy gives **every** line that is missing between the two that read well, as long as its
  lines follow on the one before or lead to the one after.
- What comes back from neither is named. A line of which nothing is left is named by its number, with
  the word that it may have been a hold or a limit. The table under "The third round" has the words.

Every place in a history of every kind of act was tried, two lines on one and three, with a second copy
and without: the file is byte for byte what it was (`a_line_end_that_is_lost_loses_no_line`,
`a_line_that_is_lost_beside_a_damaged_one_is_named`).

| Neighbour | What was found |
| --- | --- |
| The line end after line 0 | the history was closed for good, for "line 0 cannot be shut out", though the second copy was whole. Mended: line 0 comes back as any other, and only where it cannot is it refused |
| A line of a newer Strehl behind a lost line end | it was shut out as damaged. Mended: it is refused in words, as it is elsewhere |
| A line that had been shut out once, damaged again or on one line with another | never put back, for it keeps an older check. Mended |
| A hold's line cut out whole, and another line damaged | "what the second copy had besides is kept in" its file, and no word of the hold. Mended: the lines are named, and that a hold was among them |
| Two whole lines of one number on one line | the one stays that the next line was written after; the other is named |
| A piece without a number, far from a line that came back (the reader's small one) | passed over. Mended: only what is a piece of a line that came back in the same place, or stood in its stead, is passed over |

**2. The word of a loss stays (F9).** Both files gone was said; then an agent's first step was refused,
its beginning was taken back, and with it the word. A beginning that opens with that word is not taken
back any more (`a_refused_first_step_does_not_wipe_out_that_the_history_is_gone`).

*What "told" is.* Nothing takes the word away. No program can know that a person has read a line, so
none decides it. Before a history begins, every opening and every question says it; the note in the
window can be dismissed, and comes back at the next opening. The history that begins then has it in its
first line, and window, bench and `strehl-history` say it from that line for as long as it is there,
also after a person's own step.

| Neighbour | What was found |
| --- | --- |
| A beginning that is broken off before its first line is written, by a full disk or a crash | the same empty file, and silence. Mended: the second file is laid down, empty, before the first, and an emptied second file says that there was more (`a_beginning_that_is_broken_off…`) |
| A new render's word that its history did not come along, taken back by a step refused at that moment | the same way to lose it. Mended |
| A person's refused step, a refused layer, hold or undo | the same call takes them back: mended with it (VERIFIED) |
| A history that is begun after the loss with the setting **off** | has no such word, and with the setting on again nobody is told. Stays: off is main |

**3. A new render says which layers came (F10).** One layer's pixels were copied and the other's were
not. The whole history was then dropped, and what lay there already made the new place say that it had
lost one. Now a layer whose pixels do not come stops nothing: the history comes, what is held is held,
and it says, for example: "Not all that it keeps came along: the layer “a light” (step 1) came along;
the layer “one more” (step 2) did not come along: …", with the reason
(`a_new_render_says_which_layers_came_along`). It says so until the person answers that this history
belongs to this picture (the reader's find: "for good" stood here).

| Neighbour | What was found |
| --- | --- |
| No file finds a place there | the history was dropped with its holds. Mended: it comes, and each layer is named |
| The history itself cannot come, and the settings asked for name a layer | the word that it did not come was **written over** by the one of the layer that was left out: a lost hold, unsaid. Mended: it says so, and "None of its layers came along", by name; what a broken copy left is removed (`a_new_render_without_the_history_does_not_say_that_it_lost_one`) |
| The pixels were gone in the old place already | nobody said so in the new one. Mended |

A disk that fills in the middle of a copy was not made: files in the way stand for it (ARGUED). Windows
removes a copy that it cannot finish.

**4. For the root:** the room of line 7 stands before it, above.

### What was run in the fourth round

**Off against main** (9028bbdac, whose engine source d3472f220 has too), by my own commands, main's
programs beside this head's (MEASURED). The desktop: 32 commands, exports and every file beside the
photograph the same; its snapshots differ in clock times and in names drawn by lot, and in the sums of
the two preset files, as main does against itself. `strehl develop` 108 of 108 alike. `strehl-history`
26 of 26 questions alike, and 22 of 22 lines. The bench: 133 calls with the same words. One kept window
of a real stack: nine arrays the same on the card, nine on the processor.

*That comparison found a fault of this round:* in a history that an editor had saved with Windows line
ends, two damaged lines together left an empty line. It is mended
(`two_damaged_lines_together_leave_no_empty_line`). What does differ with the setting off, where a
person shuts a damaged line out, is meant: the words and the lines that come back are the new ones there
too.

**The reader's two probes** on this head (MEASURED). Lost line ends: each hold holds afterwards, with
the second copy and without. The word of a loss: 18 cases, none wrong; before, the refused agent's was.

**The trial** on a drawn picture with a layer, once with the release programs above: all ok.

**Checks against tests.** The model has 128 now, each taken out by itself: 128 seen. The first time
eleven were seen by no test, all but one of them this round's; tests were added, no code was changed for
them. The window's 29 and the bench's 16 were not repeated: neither was touched.

**Suites**: `strehl-edit`, the whole crate, 471 passed (5 ignored; two lines of its tests were changed
after that, and the 140 of the history pass on the last); `strehl-cli`, the whole crate, 905 passed (45
ignored) and one failed, the example in the words of `Command::Stack`, as on main; `strehl-ui --bins`
2,254 passed (67 ignored); clippy with `-D warnings` on `strehl-edit` and `strehl-ui`, tests as well:
clean. Under five runs at once `two_hands_at_once_lose_nothing` failed once beside the one that was
meant to. `test-history.py` without the programs: 4 run, 72 skipped, exit 0. `test-history-file.py` 7
and one skipped, `test-check-history-smoothness.py` 10 and one, `test-trial.py` 1, `test-bench.py` 27,
`test-bench-guards.py` 64. Then every set that wants a program, by `with-a-program.py` with this head's:

| Set | Ran | Failed | Skipped |
| --- | --- | --- | --- |
| `test-help.py`, the whole | 81 | 0 | 0 |
| `test-bench-m1.py` | 43 | 0 | 0 |
| `test-bench-p1.py` | 69 | 0 | 0 |
| `test-bench-arms.py` | 78 | 0 | 0 |
| `test-bench-compose.py` | 67 | 0 | 0 |
| `test-bench-finish.py` | 15 | 0 | 1 |
| `test-bench-gaps.py` | 75 | 0 | 0 |
| `test-bench-judge.py` | 61 | 0 | 0 |
| `test-bench-replay.py` | 18 | 0 | 0 |
| `test-bench-rule.py` | 9 | 0 | 0 |
| `test-history.py` | 76 | 0 | 1 |

**11 of 11 sets well.** The first run gave 10 of 11: in `test-bench-p1.py` the test
`test_a_child_is_told_that_its_parent_holds` failed. It wants a second Python started within nine
seconds, and this lane's own builds ran beside it. The whole was run again without them.

## The fifth round

The reader of the fourth left two small things, and the root's trial on a photograph found a third, the
most important. Each has a test that failed first.

**1. A layer lit the ground beside itself (F12).** Line 5 of the commands failed on a photograph of 60
million pixels: a blue square laid before the curve, and a ring of 17 pixels round it, where the ground
was black, with 1 or 2 of 255 in it.

*The cause.* The ground key makes the ground black. It measures the light round each pixel: a blur that
reaches 9 pixels and the brightest within 8, so 17 on a picture of 9504 (both grow with the long edge).
The bright square is "subject" to it, so the key opened for the ground beside it, and **the ground's own
faint light** came out. The layer's light does not spread. The ring was 17 pixels wide wherever it was
measured, about 130 of 65,535 in the 16-bit file, 651 at the most (MEASURED on the root's two files).

*Why no made picture showed it.* The trial's had no key, and its square lay inside the body. *Why not
the layer of step 6:* it lies after the curve, where the key has done its work.

*What is right.* The ground has to be black. Three ways were weighed:

| Way | Cost |
| --- | --- |
| Lay every layer after the key | a layer before the curve is light of the photograph: cleaned ground and mended light would lie over the key, and what is laid on the ground faintly would show. Every such layer would look different |
| **The key is measured without the layers wherever none of them lies** | the key runs twice in a box round the layers, so a layer over the whole picture doubles that stage. Without a layer nothing of it runs |
| Keep it, and say it on the page | the ground is not black |

The second is built (`Neighbourhood::leave_what_is_beside_the_layers`): outside a layer's own pixels the
stage gives what it gives without the layer, bit for bit, for each of the three keys, in the window, in
the exports and in the outline of a plate (`a_layer_does_not_open_the_black_key_beside_itself`). It
works the other way too: a dark layer on the rim of the subject no longer closes the key for the subject
beside it. *Not covered:* on its own pixels a layer lights the ground as before, also where its mask is
faint. And Relief, where it is on, measures the whole subject with such a layer in it, so the picture
changes elsewhere.

The trial's picture has a key now and its square lies over the edge of the body; main's programs fail
there (406 pixels, 2 from the square, 68 of 65,535 at the most). The trial says how far and how much.

**2. Hands take turns.** Whoever found the file taken asked again every 5 ms and gave up after 20
seconds. No order was kept, so a hand that wrote without a pause had the file again before the other
asked. Now the system keeps those who wait in a row and gives the file on as it is let go. Whoever asked
first has it first (`hands_that_write_at_once_take_turns`: five hands ask one after the other and write
in that order. Its first form counted: 19 lines went before one hand on the old code).

- **Readers starved a writer altogether.** They shared the file, so with eight that never stop there was
  always one in it, and a person's step was refused after 20 seconds (MEASURED on the old code,
  `readers_who_never_stop_keep_no_writer_out`, `a_reader_does_not_go_before_a_writer_who_waits`).
  Readers wait their turn now as well, and share the file once they have it, so whoever only looks into
  it is not kept out (`who_reads_keeps_nobody_out_who_only_looks`; a test of the window found that my
  first way did).
- **The refusal stays, for one that is stuck**, with its words: 20 seconds in which the file does not
  change. One that is only slow, or a long row, is waited for
  (`who_waits_is_refused_by_a_stuck_hand_and_not_by_a_slow_one`).
- Whoever gave up is in nobody's way: its place in the row is let go as soon as it comes up.
- An older Strehl beside this one asks as it did, and comes late as it did.
- *What is not promised:* the row is kept by Windows. Elsewhere those who wait are woken together, and
  the order is not sure (ARGUED; nothing was run there).

**3. Whole lines before a torn one (F11).** Lines on one line of the file, the last one cut short at the
very end: all of it passed for what a power cut had left, and went without a word. A power cut leaves
the beginning of one line, no more. So a text that holds a whole line, or the beginnings of two, is
damage now: the history is closed until its person has seen it, whole lines come back, and what does not
is named (`a_whole_line_before_a_piece_at_the_end_is_not_passed_over`: six such texts, each with no
second copy, the same one, and a whole one).

| Neighbour | What was found |
| --- | --- |
| Somebody wrote on after such a text | the hold was lost in the middle of the file, unsaid, for the next line bore the number of the first that was passed over. Mended: each is named, the hold as a hold |
| The whole history on one line | taken for no history at all, so that a new one could begin over it. Mended: it comes back, line 0 too |
| The same in the **second** copy, where the first has lost its end or is away | only what stood before the lost line end came back, the rest unsaid. Mended: all of it comes (`glued_lines_in_the_second_copy_are_not_passed_over`) |
| A damaged line, and an end that only the second copy has | the history was read with its end; shutting the line out put that end aside, "it does not count". Mended: the end is put back first, and that is said (`an_end_that_is_gone_is_back_before_a_line_is_shut_out`) |
| Zeros behind the torn piece | as without them. Mended with it |

### What was run in the fifth round

**The trial on a photograph.** Lines 4 and 5 on the copy that the root had made (60 million pixels),
with this head's release programs and every setting in scratch: both passed (MEASURED). Line 4: six
exports the same as with the setting off, to the byte. Line 5: the layer is in each of the six, and
**the ring is 0 pixels wide: no pixel beside the layer changed**; with the programs before, 28,017
pixels of the 16-bit file did. The export without the layer is the root's own to the pixel. On the drawn
picture: all ok.

**The lock under load.** 24 programs that write 64 MB and flush, and 36 of the tests at once:

| Program of tests | Test | Passed | Refused |
| --- | --- | --- | --- |
| before this round | `two_hands_at_once_lose_nothing` | 159 of 180 | 21 |
| this round's | the same | 200 of 200 | 0 |
| this round's, 400 ms between the hands | `hands_that_write_at_once_take_turns` | 140 of 200, the test's fault, see below | 0 |
| this round's, each hand seen to wait | the same | **200 of 200**, then 3,000 of 3,000 | 0 |
| the old lock, asking again every 5 ms | the same | **0 of 72**: 70 by the order, 2 because nobody stood in the row | 0 |
| this round's | `readers_who_never_stop_keep_no_writer_out` | 60 of 60 | 0 |
| this round's | `who_waits_is_refused_by_a_stuck_hand_and_not_by_a_slow_one` | 60 of 60 | 0 |
| this round's | `a_reader_does_not_go_before_a_writer_who_waits` | 60 of 60 | 0 |
| this round's | `a_reader_has_the_file_until_it_has_read_both` | 60 of 60 | 0 |

A hand that has the file and writes nothing, against the release program: refused after 20 seconds with
the words above, the file unchanged, and the next step was written.

**Off against main** (d512a77d9, whose engine source is f09ec43b3's), by my own commands: the desktop,
32 commands, exports and every file beside the photograph the same; its snapshots differ in clock times,
in names drawn by lot and in the sums of the two preset files as main does against itself, and in some
runs by one in the window's own counter of changes, where main's runs differ among themselves too.
`strehl develop` 108 of 108 alike. `strehl-history` 26 of 26 questions alike, and 22 of 22 lines but for
their times. The bench: 133 calls with the same words, 16 pictures with the same bytes. One kept window
of a real stack: nine arrays the same on the card, nine on the processor (MEASURED).

**Checks against tests.** The model has 146 now, each taken out by itself: 146 seen. The first time four
were seen by no test: for three (glued lines in the second copy where the first file went on, the box
round a layer as wide as the key reaches, a layer on the small copy) there are tests now
(`glued_lines_that_the_first_file_lost_are_named`,
`a_layer_that_ends_with_its_tile_does_not_open_the_key_either`); the fourth, that line 0 counts in the
second copy, now stands in two places and was taken out of both. A fifth, that a reader has the file
until it has read both copies, was seen only by chance once the hands took turns;
`a_reader_has_the_file_until_it_has_read_both` sees it. One removal, a stuck hand that nobody gives up
on, makes its test wait for ever: that is how it is seen. The window's 29 and the bench's 16 were not
repeated: neither was touched.

**Suites**: `strehl-edit`, the whole crate, 481 passed (5 ignored). Two tests came after that run, and
with them the 161 of the history, layers, Relief and exports passed, and with the last form of the
order's test the whole crate again, 483 (5 ignored); `strehl-cli`, the whole crate, 905 passed (45
ignored) and one failed, the example in the words of `Command::Stack`, as on main; `strehl-ui --bins`
2,254 passed (67 ignored); clippy with `-D warnings` on `strehl-edit` and `strehl-ui`, tests as well:
clean. The first whole run failed one test of the window: my first lock for readers kept out whoever
only looks into the file. It is mended, and has a test. Three tests of this round were at first too
tight for a busy PC and failed now and then: those of the hands, of the readers who never stop and of
who waits. No code was changed for them. The last one failed once more after that, beside two builds,
and its words were not kept; then it passed 60 of 60 beside the disk writers.

**What order the lock promises.** Whoever asks for the file first has it first, writers and readers in
one row; a reader shares the file only once its turn has come, so it never goes before a writer who
already waits. To ask is to reach Windows's row, not to begin a step: a step opens the file first.

**The order was right and the test was wrong** (MEASURED, by me). Beside the 24 disk writers the test
failed in 60 of 200 runs. It began whole steps 400 ms apart and took that for the order in which they
asked. With the time of each stage written down it passed 200 of 200 from a program already in memory,
and failed in 44 of 200 from programs that were not: opening the file took up to 3.1 seconds, so hands
asked in another order than they had begun. In no run was a hand served before one that had asked more
than 0.5 ms earlier, and nearer than that the times do not tell.

A second form opened the files beforehand and kept the 400 ms. It failed too, 13 of 200, all at one
moment. That did not come again in 3,000 runs of the same program, nor in 6,600 with the times written
down, each of which was served in the order asked. Its cause was not seen. A test that trusts a pause
can be upset by any stall longer than the pause, so the pause is gone: the next hand begins when Windows
says that the one before has a request it has not answered. Then nothing is assumed about time but for
the last moment before the row (see the sixth round), and the lock kept the order in 200 of 200 runs
from programs not yet in memory, 200 of 200 from one that was, and 3,000 of 3,000 more. On another
system than Windows the pause stays, for nobody tells there. The product has two statements more for
this, in builds for tests only.

`test-history.py` without the programs: 4 run, 72 skipped, exit 0. `test-history-file.py` 7 and one
skipped, `test-check-history-smoothness.py` 10 and one, `test-trial.py` 1, `test-bench.py` 27,
`test-bench-guards.py` 64. Then every set that wants a program, by `with-a-program.py` with this head's:

| Set | Ran | Failed | Skipped |
| --- | --- | --- | --- |
| `test-help.py` | 81 | 0 | 0 |
| `test-bench-m1.py` | 43 | 0 | 0 |
| `test-bench-p1.py` | 69 | 0 | 0 |
| `test-bench-arms.py` | 78 | 0 | 0 |
| `test-bench-compose.py` | 67 | 0 | 0 |
| `test-bench-finish.py` | 15 | 0 | 1 |
| `test-bench-gaps.py` | 75 | 0 | 0 |
| `test-bench-judge.py` | 61 | 0 | 0 |
| `test-bench-replay.py` | 18 | 0 | 0 |
| `test-bench-rule.py` | 9 | 0 | 0 |
| `test-history.py` | 76 | 0 | 1 |

**11 of 11 sets well.** The first run gave 10 of 11: `test-help.py` found a line of 153 columns that
this round had put into the page of `layer`. It is mended, and the whole was run again.

## The sixth round

What the reader of the fifth left: two faults, and two things for tests. The lock is as it was.

**1. The page of `layer` promised too much (F13).** It said "nothing outside it changes" and "nothing
beside itself". With Relief on and a layer before the curve that is untrue, and rightly so, for such a
layer is light of the photograph. The page says now what happens beside a layer, in each of the cases,
with the reader's numbers. Relief is the only setting that does it (VERIFIED: covers and Glints read the
photograph's own samples, and a local treatment is a field that was kept). A file that is made smaller,
sharpened or packed as JPEG or AVIF mixes neighbours besides, with a layer or without. The page speaks
of the picture and does not say that.

`test_the_page_says_what_a_layer_changes_beside_itself` holds the page to the pictures: 60 x 60 px over
the subject's edge, before and after the curve, with Relief at 0.8 and without. It failed, as it must,
with the page of before, with "nothing outside it changes" put back, and with a layer after the curve
that lay two pixels wider than it said (496 pixels beside it).

**2. Two files without a whole line (F14).** A piece of line 0, zeros or blank lines in both files, and
kept pixels beside them: it was read as "no history", and an agent went in without a word. It is told
now as where the files are empty, and what is begun then says it for good. The same where one file has
such a piece and the other is empty or away (`files_without_a_whole_line_are_a_history_that_is_gone`: 16
cases).

One case cannot be told from a loss. The first step of all lays a layer, whose pixels are kept before
line 0, and the power goes in the middle of that line. The second copy is not there then. So where it is
away the words are "is gone, or was cut off as it began". A beginning that was broken off with nothing
beside it stays silent, as before.

**3. The test of the order explains itself.** Windows says that somebody waits up to a millisecond
before he stands in the row (the reader: 6 of 1.2 million rounds overtaken, each by under 0.6 ms). So
the test may fail about once in some hundred thousand runs. When it fails it prints both orders and the
time of each event. Under a millisecond between two who asked: it was that. More: the row does not keep
its order. Shown with the old lock in the place of this one:

```
assertion `left == right` failed: written on the left, asked on the right
    0.614 ms: hand 0 begins
    2.236 ms: number 1 asks
60004.183 ms: hand 0 is seen to wait: false
...
60009.784 ms: hand 3 has written
60013.013 ms: hand 4 has written
60018.978 ms: hand 2 has written
60025.620 ms: hand 1 has written
60030.809 ms: hand 0 has written
  left: ["hand 3", "hand 4", "hand 2", "hand 1", "hand 0"]
 right: ["hand 0", "hand 1", "hand 2", "hand 3", "hand 4"]
```

The 13 of 200 of the fifth round stay without a cause. The reader looked for them too.

**4. The last pixel that a key reads.** The box round a layer, one pixel narrower, was seen by no test:
the ground key rounds its reach up. The light key reads as far as it says, so the test uses that one
(`a_layer_is_left_out_of_the_last_pixel_that_a_key_reads`). It also shows that the last pixel is changed
where nothing is mended, and the next one is not. My first form did not see the removal either: the box
is drawn round whole tiles of 256 pixels, and that layer ended inside one.

### What was run in the sixth round

On top of main 64f1a7424, all author-run (MEASURED). **Taken out**, each by itself: the box one pixel
narrower, the word of two files without a whole line, the row of the lock. 3 of 3 seen, and all pass
with nothing taken out.

**Suites**: `strehl-edit`, the whole crate, 485 passed (5 ignored); clippy with `-D warnings` on it,
tests as well: clean. `strehl-cli` and `strehl-ui` were not run again: no file of theirs changed.

**Without the programs**: `test-history.py` 77 run, 73 of them skipped, exit 0; `test-bench.py` 27,
`test-bench-guards.py` 64, `test-check-history-smoothness.py` 11 (one skipped), `test-trial.py` 1: all
well. `test-history-file.py` cannot run without one; with this head's, 8 run, one skipped, well.

**With this head's programs**, by `with-a-program.py`:

| Set | Ran | Failed | Skipped |
| --- | --- | --- | --- |
| `test-help.py` | 97 | 0 | 0 |
| `test-bench-m1.py` | 43 | 0 | 0 |
| `test-bench-p1.py` | 69 | 0 | 0 |
| `test-bench-arms.py` | 78 | 0 | 0 |
| `test-bench-compose.py` | 67 | 0 | 0 |
| `test-bench-finish.py` | 15 | 0 | 1 |
| `test-bench-gaps.py` | 75 | 0 | 0 |
| `test-bench-judge.py` | 61 | 0 | 0 |
| `test-bench-replay.py` | 18 | 0 | 0 |
| `test-bench-rule.py` | 9 | 0 | 0 |
| `test-bench-withstack.py` | 100 | 0 | 0 |
| `test-history.py` | 77 | 0 | 1 |

**12 of 12 sets well.** No trial on a photograph and no timing in this round.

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
- A trial on a photograph that has a layer already: done in the third round, on a drawn picture.

## Lines written by hand, for no bench call did it

In `trial.py`: starting a desktop on a copy with settings of its own (`Trial.start`, `take`, `env`),
asking it and waiting until it rests (`ctl`, `do`, `rest`), an export by the window and its comparison
(`export`, `presets`, `same_picture`), and spoiling a line (four lines). The bench did the layer:
`layer` and `undo`.

In `test-trial.py`: a window made of nothing, that takes a step between two looks.

Counted from git, round one: 2,940 lines added in code and tests (1,209 of them in tests); round two:
2,101 (1,398 in tests); round three: 546 (313 in tests); round four: 843 (467 in tests); round five: 866
(595 in tests); round six: 243 (214 in tests). In all six the bench was called for two things, `layer`
and `undo`, in the trial. This lane builds the bench and the program; it worked on no photograph.
