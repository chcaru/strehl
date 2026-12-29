# Review of `impl/tb-history-on` (11ded62ee): the history made fit to switch on, first round

I did not write what is read here. Base: main f7150de99. Both programs were built by me from source,
release, `--locked`; every desktop had settings of its own in scratch, no capture host and no network.
All pictures were made ones. Nothing was timed. `R` is `G:\strehl-work\tb-review-history-on`.

Words: MEASURED was run here. VERIFIED was read in the code. DERIVED follows from the two. ARGUED is
none of these.

## Verdict

**MAY MERGE, with the switch off.** No fault bars it. Four small things are named below for the next
round (F1 to F4). The branch merges into main b7c4bd5f7 without a conflict (MEASURED,
`git merge-tree`; the sets were not run on the merged tree).

**Before the trial on a copy of a real photograph:** mend F1 in `trial.py` (one line). Then do by hand
what stands under point 7. Without F1 the trial can say WRONG where nothing is wrong, and on a large
picture more easily than on a small one.

## Findings

**F1. The trial's own race (MEASURED).** In `seventy()` the step through the window reads all sliders
from one snapshot, and `do` takes the revision from a later one. If an agent's step arrives in
between, the trial writes an old value over it and then reports it as WRONG. The first of two runs of
the author's script on a made picture did so: step 67 set contrast to -2.0, and the window's step put
2.5 back. That made twelve lines WRONG; I ended that run at the exports. The second run was all ok.
With `t.rest()` before the snapshot, one run was all ok, exit 0. The history told the truth in every
run: it shows whose step did it.

**F2. A fourth difference with the switch off, not on the author's list (MEASURED).** Where a person
holds a place and Relief is on, an agent's refusal has a new sentence: set Relief anew, "to another
strength or off and on", and covers "act only where they lie". With the switch off that is untrue.
Relief set anew is the old one there, and the same refusal comes again. It is reached only through
`strehl-history` or the bench, over a history with a hold. Cure: say it only where `relief_as_before`
is false.

**F3. A history that lost its end, or all of it, says nothing (MEASURED).** A file cut after line 4,
cut inside line 5, of zero length, or all zeros is read as whole. The hold in the lost part is gone,
`noticed` is empty, and an agent goes over the place that was held. It was so on main (VERIFIED: the
reading of a torn end is older than this branch). No line can tell of lines after it, so it is a limit
and not a slip. But a refused first step now leaves an empty file on purpose, so "empty" cannot be a
warning any more. The page should say it.

**F4. Cures that no test holds (MEASURED by removal).** See point 2. In use I found each of those that
I tried to be right. A later change could lose them unseen.

## 1. Off is main

**Nothing that a user of an installed Strehl could meet differs.** The three stated differences, and F2,
are in the bench and in `strehl-history`. None is in the desktop or in `strehl develop`.

| Compared, main's program and the branch's, switch off | Result |
| --- | --- |
| Desktop: 32 commands and moments, whole snapshot each time | alike but for times, ids, one job |
| Desktop: six exports of an old photograph with regions, key areas, Relief and covers | same bytes |
| Desktop: ticked presets, two files | the clock time in the metadata, no other byte |
| Desktop: a foreign history file beside the photograph | untouched by both |
| `strehl develop`: 72 pairs of files, five kinds of settings, linear and toned | 62 alike |
| The other ten | all with `"bare": true` in Relief's file |
| `strehl develop`: 36 pairs of refusals | the same words |
| Bench: 132 calls and the files that they left | alike but for S5 |
| `strehl-history`: 26 questions | 20 alike; the six are below |

(MEASURED, `off1.py`, `cli.py`, `benchoff.py`, `offwords.py`.) Control: `bare` taken out or put in
changes the picture, so the comparison can fail.

The word `bare` is only ever written with the switch on. So the ten differ only for a photograph that
had the switch on once. That is meant.

The six questions: a refused first step leaves an empty file and no begun one (stated); F2; what
follows from these two in the report and the folder; and `shut out`, which main does not know.

The three stated ones, looked at one by one:

- **S5.** A file from code after the curve gets a record beside it where the render owes something.
  MEASURED: four files more in that case (three exports, one of an offer), none in the case that owes
  nothing. An agent of today can meet it. It is a true record that was missing.
- **S1.** A small note beside a kept place, in the bench's own store. MEASURED: none in my calls, for
  none of my code names a rule. VERIFIED in `develop.py`.
- **The empty file.** MEASURED: 514 bytes on main, 0 here.

One sentence more, also with the switch off: where a history is damaged, the bench now says who can
shut the line out (VERIFIED, `_way_out`). It is true there: the call works with the switch off
(MEASURED).

## 2. The open list, by evidence

**It stood on main.** The author's seven new tests of the bench, run with main's bench and main's
programs: all seven fail, 14 failures (MEASURED). They are S1, S2, S4, S5, Ctrl-C, R6 and Relief. The
agent's cover far from a hold is refused by main and goes in here (MEASURED, `offwords.py`). Main has
no way out of a damaged line (MEASURED).

**It is cured, and the cure is what does it.** All removals went into a copy of the source, and one
build served for all (`mine_env.py`, `rmut_run.py`, `mutpy.py`).

| Removals | Taken out | Seen by a test |
| --- | --- | --- |
| The author's, in the model | 31 | 31 |
| The author's, in the window | 11 | 11 |
| My own, in the bench | 16 | 13 |
| My own, in the model | 10 | 1 |
| My own, in the window | 4 | 0 |

Not seen by any test, after the whole set of each part:

- The window: Relief's word in an edit that is kept after a crash, in a saved version, and when only
  the word differs in the file; and that the button shows only where it can help. A saved version does
  bring the word and the same picture back (MEASURED, `version.py`). The other three were only read.
- The bench: `Kept.master`, classes that are passed over, and a master that is gone.
- The model (110 tests on the history, Relief and the export): that shutting out looks a second time;
  that damage is counted once; that a layer that is there is not laid twice; that a newer line is known
  by its text; the line end before added lines; that the word goes with Relief at 0; and that Relief
  leaves out the dust, the key areas and the finer controls of a region. A history without a last line
  end is mended rightly all the same (MEASURED, `noend.py`), and so is the dust: the old way a cleared
  dot moved 85,531 pixels far from it, the new way none (MEASURED, `far2.py`). The rest was only read.

One test failed once in one of these runs, `a_pan_shows_prefetched_tiles_at_once...`. It has nothing to
do with what was taken out, and it passed in the four other runs. The PC was busy.

## 3. Damaged lines

30 ways to spoil what is kept, most of them not on the author's list (MEASURED, `damage.py`, `tail.py`,
`noend.py`, `layers.py`).

| Spoilt | What came of it |
| --- | --- |
| A line cut in half; one writer's line inside another's | closes; shut out; the picture stands |
| Two whole lines of one number | closes; the second is shut out; the picture stands |
| A line of a newer form, alone or by a damaged one | closes, not shut out: "open it with that Strehl" |
| A newer line that is damaged too | shut out as damaged |
| Every line but the first | shut out; the picture stands; all holds are gone, and it says so |
| Line 0; an editor's line ends and mark | closes, not shut out, file untouched, and says why |
| The shutting out itself cut off, at three places | can be shut out again; the picture stands |
| A line missing from the middle | open; "line 5 is gone"; a hold in it holds no more |
| A layer's line spoilt | the layer is laid again; the export is the same bytes |
| A layer's pixels gone | the export is refused and says which layer |
| Both gone | the layer is off, and it says so |
| No settings file | what the lines give stands, and it says so |
| A damaged settings file | refused, both files untouched |
| Zero length, zeros, or the end gone | **no word** (F3) |

In every case that was shut out the whole old file lay beside it, byte for byte. A spoilt hold holds
nothing any more, and the words say "set it again".

**Several at once.** Agents added steps while the person shut out a line: 22 steps went in, each is in
the file, the numbers are whole, one kept copy (MEASURED). 25 turns of three right and three wrong first
steps at once: no right step was lost (MEASURED, `race.py`). So taking back a beginning does not hurt a
neighbour.

**The words.** I looked at the window: the warning stands at the top of the panel, says which line and
that edits are saved all the same, and the button lies under it
(`R/probes/kept/damaged-window.png`). While a line is damaged, an agent's slider through the window goes
in, for nobody can read the hold. After the shutting out it is one step, "nobody knows by whom", and not
the person's (MEASURED, `who.py`). That is honest.

## 4. Relief on the subject, and rule 56

MEASURED (`relief.py`, `far.py`, `version.py`), on a photograph made by main's desktop.

- **Old into new.** Loads. The same PNG, byte for byte, from main, from the branch with the switch off
  and with it on. No file changes by opening.
- **New into main.** Loads. Main shows Relief the old way, and a slider set there leaves the word in
  Relief's file. Back in the branch it is the new way again.
- **The one trap.** If main sets Relief anew on such a photograph, it keeps the word without knowing it.
  The person chose a strength while seeing the old way, and the branch shows the new way. Small, and
  only for a photograph that goes back and forth.
- **Main with its own history on** refuses to export such a photograph, for "a newer Strehl wrote line
  1". It matters only where that switch is on.
- **What it is for.** One cover, 16 bits: the old way moves 101,707 pixels far from it, by at most 82
  of 65,535. The new way moves none far from it. A region: 102,092 and none.

## 5. The full sets

| Set | Result (MEASURED) |
| --- | --- |
| `test-help.py`, whole, in four parts, 64 tests | two sub-tests fail |
| `strehl-cli`, whole | 896 pass, 44 left out; the one old doc test fails. Main: the same |
| `strehl-ui --bins` | 2,242 pass, 67 left out |
| `strehl-edit --lib` | 268 pass, 4 left out |
| `test-history.py` | 71, one skipped |
| `test-history-file.py` | 8, one skipped |
| `test-check-history-smoothness.py` | 11, one skipped |
| clippy, three crates, all targets | 153 warnings, all in `strehl-cli`; main has the same |

The two in `test-help.py` are not the lane's. The example of `price` fails on main in the same words
(MEASURED). The page of `remake` lacks "it never asks"; the lane does not touch that page (VERIFIED).
The two sets of `strehl-edit` and `strehl-ui` were run on the source with the gates for the removals in
it, none of them switched.

## 6. What is left standing

None of the five bars the trial on a copy. For switching on:

- **A render to a new place has no history and no layers.** Nothing is lost: the old place keeps both.
  But holds and limits do not bind in the new place, and nobody is told (VERIFIED, `jobs.rs`). **This
  bars switching on** until the window says so or takes the history along.
- **The program ends between the settings file and a layer's line.** The layer is gone from window and
  export without a word; its pixels stay (MEASURED by leaving the line out). It is no loss of the
  person's own work. One sentence would do before it is a default.
- **An older Strehl writes over a layer, noticed late.** Its next save is refused (the author's word;
  not tried here). No bar, if no older Strehl works on that library (condition 2).
- **A failed save leaves an empty step.** No bar.
- **No word when the other capture's settings change.** A picture may be out of date. No bar; the page
  says so.

## 7. The trial and the smoothness script

By reading (VERIFIED), and the trial on a made picture (MEASURED; see F1).

- **Outputs and settings:** all under `--out`: settings, temporary files, cache, library, catalogue. The
  ticked presets go beside the copy (MEASURED).
- **No receiver, no capture host:** the capture settings are an empty file, and an empty host is never
  asked. The receiver starts only by a command that neither script sends.
- **The owner's settings:** `trial.py` drops every `STREHL_*` and sets its own folders for each program
  that it starts. The one exception: step 6 calls the bench in its own process, and that starts
  `strehl-history` with the root's surroundings. The smoothness script refuses the real
  `LOCALAPPDATA`, but does not look at `TEMP` and `TMP`.
- **A weak check:** the trial reads its PNG files with Pillow, which gives 8 bits of the 16. The far
  pixels of the old Relief differ by at most a third of an 8-bit step here, so most would pass unseen.
  The byte-for-byte checks of the exports are not touched by this. Better: compare a TIFF.

**By hand, for the root:**

1. Set `LOCALAPPDATA`, `APPDATA`, `TEMP` and `TMP` to scratch before either script starts.
2. Choose `--out` yourself, outside any library and capture folder: the script refuses only the
   owner's settings folder.
3. Take a photograph without a layer, and one whose Relief is not already 1.
4. Take the turn on the card. No games and no build while it runs, or the seconds mean nothing.
5. Look that there is room for twice the files and 6 GB more. Run `--dry` first.
6. If the trial is stopped by force, its desktop stays open: end that one by its number. It happened
   here.

## Not verified

Smoothness, time and memory; a real photograph; a real merge in its place and to a new one; keys in a
native window; the acts at the owner's desktop; the sets on the merged tree.

## Two numbers

1. Lines of code written by hand: 808, of which 69 are the author's own removals with new paths.
   Different bench calls used: 11, in 132 calls of one run.
2. From the start to the first result that a reviewer can repeat with one command (`python -B
   R/probes/damage.py head`): about 16 minutes, by the times of the folders. The author's programs
   served for that first run; my own build gave the same afterwards.

## What is kept

`R/bin` (both sets of programs), `R/probes`, `R/logs`. `source R/env.sh` first; whatever draws goes
through `R/card.sh`. The build folder, the gated copy of the source (`mine_env.py` makes it again in an
archive of the branch) and the made photographs are deleted.

# Round two (886bb1c07, merged with main deb630f1e)

The merged tree is my commit `4f32d0844d97a8385e636fcbbf12ec73081bc6e7`: no conflict, no file by hand,
the same tree as `git merge-tree` gives. **All that follows was built from it and run on it**; main's
programs were built by me from deb630f1e. Only made pictures, no setting of the owner's, no timing.
The words MEASURED, VERIFIED, DERIVED and ARGUED mean what they mean above.

## Verdict

**MAY MERGE, with the switch off, after one mend in a test (F7).** F1 to F4 and the new render are
mended. No user of an installed Strehl meets a difference. Three new things:

**F7. One test is red on the merged tree and green on main (MEASURED).** It is
`third_a3_two_line_ends_and_other_line_ends` in `crates/strehl-edit/tests/breaking-orders-3.rs`. The
author ran `strehl-edit --lib` only, so he did not see it. **The program is right and the test is out of
date:** in its loop an agent's refused try adds a line to both files, then the test puts the shorter
history back and wants no word. The second copy rightly says that lines are missing. The mend is one
line, first in the first loop, and with it all nine tests of the file pass (MEASURED):

```
let _ = std::fs::remove_file(strehl_edit::history::history_spare_path(&room.edits()));
```

**F5. The shutting out calls a lost line "a piece" (MEASURED, `second.py`).** Two whole lines have one
number and the second is a person's hold. Round one's program said "a second line 9 was shut out. It
holds nothing now: set it again". This one says "a piece of line 9, which stands whole, was taken out".
So a hold is lost under a word that says nothing is lost. The text is compared with every line of the
file, itself among them (`without_damage` in `history-mend.rs`). Cure: not where `here.second`. The old
file is kept whole beside it. It takes a writer that ignores the lock, or a hand. Mend it before the
switch goes on.

**F6. The trial still says WRONG at times where nothing is wrong (MEASURED).** One of my two runs did:
"every line is as it was". `trial.py` cuts the middle line after 60 letters. If that line is the
window's agent's, letter 60 is a blank. The program puts the line back and leaves that blank behind it.
The line reads as before; the file is one byte longer. `putback.py` spoilt 32 lines in turn: the same
two times, and 30 times byte for byte. Cure in the trial: cut after 50. In the program: take the blank
with it, or leave it. It is harmless.

## The nine

**1. Off is main: yes.** MEASURED on the merged tree against main deb630f1e, which has round one in it:

| Compared, switch off | Result |
| --- | --- |
| Desktop: 32 commands, whole snapshot each time, a foreign history beside it | times, ids, one job |
| Desktop: six exports and a preview | same bytes |
| `strehl develop`: 108 pairs | 108 alike |
| `strehl-history`: 26 questions | 23 alike; the other three carry the corrected sentence of F2 |
| Bench: 132 calls and what they left | same words, same files but for names drawn from the folder |

The six on the author's list, against main before the history's lane: 1 to 5 are met by an agent or by
whoever runs `strehl-history`, never by a user of the window. 6 needs a photograph that had the switch
on once. **I found no seventh.** F5 belongs to point 4 of the list.

**2. Stale commands: true (MEASURED, `race2.py`).** Two agents counted one slider up through the window,
each with all sliders of its own look. Two agents and a person counted up three others through
`strehl-history`. 60 of 60 accepted steps were there at the end, in the window, the history and the
file. 20 stale commands were refused. Control: with one writer that lies about its look (old values, new
number) steps were lost, so the probe can fail. So the race of round one was the trial's.

**3. Both files lost with no window open (MEASURED, `second.py`).** Lost are the steps, versions, holds
and limits. The picture and its settings stand. The next agent goes over the held place, and nothing is
said. The same if both are emptied or cut at one line. ARGUED: no single fault does that, for the two
are written one after the other, and the first is on the disk before the second. It takes somebody who
removes both, or who copies a photograph without them. **It does not bar switching on.** Cheap and
better: where kept pixels lie beside a photograph without a history, say so.
One file alone gone, emptied, cut or full of zeros: all lines come back, the hold holds, and it is said.

**4. Removals (MEASURED, `mine_env2.py`, `rmut_run2.py`).** Twenty of the 88, drawn by lot: **20 of 20
seen**. Eighteen new ones of my own, most in the new code: **10 seen, 8 not**. Not seen:

- the check against the line before, and after, of a line that is put back (both together are held);
- a second copy that ends in half a line, or has no last line end;
- zeros left behind what comes back; the reading again when a first file is begun in between;
- which steps the taking back in a new place says it has seen; the word in `render.log`.

I tried five of these in use and they are right (`edges.py`). The last three were only read.

**5. A render to a new place, by my hand (MEASURED, `newplace.py`).** Not the tests' copying engine: the
real one stacked ten made frames of 1200 x 800, started in the desktop, once at once and once from the
queue. A person's step, an agent's, a hold; a person's step more while it ran.

- The new place has every line. An agent is refused over the picture and in the held place, and goes in
  elsewhere. The step made while it ran is taken back there by one step, and stands in the old place.
- With a layer: it is off, its pixels came along, and the settings file names none.
- **Where the holds cannot follow** (the hold's line spoilt in both files): the render comes all the
  same, and the window and `strehl-history` say from the first look that what was held does not count
  there. The old place did not change by a byte.

**6. The three that may stand: I agree with each.** *Noticed late:* no step of the person's is lost
(VERIFIED in the test's last line; the test passed). It needs an older Strehl on the same library. *The
empty step:* it changes nothing. *The other capture's settings:* no work is lost, but a picture may be
out of date. The page says so; a word in the report would be better. The fourth, the crash before the
layer's line, is mended: the layer is laid again, it is said, and the export is the same bytes
(MEASURED, `crash.py`).

**7. The two older tests, and the one I saw in round one (MEASURED, `flaky.py`, `flaky2.py`).** Both
trees in turns on a busy PC. By themselves twenty times, then six at once:

| Test | Merged | Main |
| --- | --- | --- |
| `a_look_is_answered_while_an_export_waits` | 20 of 20, then 19 of 21 | 20 of 20, then 18 of 21 |
| `hole_a_folder_away_for_a_moment_is_taken_as_none` | 20 of 20, 21 of 21 | 20 of 20, 21 of 21 |
| `a_pan_shows_prefetched_tiles_at_once…` | 19 of 20, 20 of 21, 75 of 75 | 20, 21, then 72 of 75 |

The first and the third fail on main too: they are main's, and ask for speed. The second never failed
here; it is older than this work, and this work does not touch what it tests (VERIFIED).

**8. The sets on the merged tree (MEASURED).**

| Set | Result |
| --- | --- |
| `strehl-cli`, whole | 905 pass, 45 left out; the old doc test fails, as on main |
| `strehl-edit`, whole | 454 pass, 5 left out, **1 fails: F7**; main: 441 pass, 0 fails |
| `strehl-ui`, whole | 2,253 pass, 67 left out |
| `test-history.py` with my program | 74 pass, 1 skipped |
| `test-history.py` without | 4 pass, 71 skipped, exit 0, and it says why first |
| `test-shelf.py` | 66 pass |
| `test-history-file.py`, `test-check-history-smoothness.py`, `test-trial.py` | 8, 11 and 1, all right |
| `test-bench.py`, `test-bench-gaps.py`, `test-bench-p1.py` | 27, 75 and 69 pass |
| `test-help.py`, 64 tests | five sub-tests fail; **the same five fail on main** |

The five: `price`, `lies_on`, `attend`, `remake`, `pieces`. Five of `strehl-cli` failed at first, for my
unpacked source lacked their data; with it they pass.

**9. The trial on a copy of a real photograph: yes, let it run, after F6.** Its race is gone: values and
number are of one look (VERIFIED). The root has to:

1. Change 60 to 50 in the line `text[middle] = text[middle][:60]`. Or, if "every line is as it was" is
   the only WRONG, read it as F6 and nothing else.
2. Build the programs from the merged main, and name them and their hashes. The author's are from
   a88cfed63: the same code of the history, but not main's newer engine.
3. Fill in `S` and `PHOTO` only. `S` outside every library and capture folder. Each line sets the four
   folders itself; look that all four stand in it.
4. Choose a photograph over 55 million pixels, with its linear master, without a layer, with Relief not
   at 1, and not open in the owner's window. Room: twice its files and 6 GB.
5. Run the drawn picture first, then `--dry`. Go on only if both end with 0.
6. Take the turn on the card for each. For seconds and memory: no build, no other load, no game.
7. If it is stopped by force, end its desktop by the number in `session-*.json`, and nothing else.

One weak check is left: for the ticked presets "the same length" would count as the same picture, where
Python cannot read AVIF. On this PC it can (MEASURED).

## What bars switching on now

No fault in the design. Still to come: F5 (one condition in the code); the trial on a real
photograph; smoothness, time and memory on a quiet PC, with the second file's write in
them; one trial on a photograph that has a layer; the acts at the owner's desktop. The author's "real
render with a hold" is done here on a small made stack.

## Not verified

A real photograph; a depth repair by my own hand (the tests hold it, and two of my removals show that);
native keys; time, memory and smoothness.

## Two numbers, round two

1. Lines written by hand: 282, counted by file. Bench calls used: 1 (`layer`), beside the 132 of the
   comparison run.
2. From the start to the first result that one command repeats
   (`bash R/card.sh python -B R/probes/newplace.py`):
   27 minutes, most of it the build and a made stack that the engine would align.

Kept: `R/bin2` (both sets of programs), `R/probes`, `R/logs2`. Deleted: the four build folders, the
three unpacked trees of source and the made photographs.

# Round three (c36fa4aae on main 7da62a744)

`git diff --stat 7da62a744 98fa137cc -- crates third-party` is empty (VERIFIED): the head's engine source
is what main will have. Programs built by me from the clean head: `strehl` says `c36fa4aae099`;
`strehl.exe` 24e75ba9b40e, `strehl-history.exe` 1291f72f7985, `strehl-ui.exe` 29ee18d58722. Main's
programs are my build of round two: its engine source differs from 7da62a744 by one line of a test. Only
drawn pictures, and one kept window for the fold. No number of time here means anything: the PC was busy.

## Verdict

**MAY MERGE, with the switch off.** Off is main. F5 and F6 are mended, and the round makes nothing worse.
Three things have to be mended before the switch goes on: **F8, F9 and F10**, each small. The root's line 7
needs a word about room first.

## New findings

**F8. One lost line end loses a hold, and the word "hold" is never said (MEASURED, `shut3.py`).** The line
end between a step (line 4) and the person's hold (line 5) is gone: one letter of the file. **The second
copy is whole.** The person shuts out the damage and is told: "line 4 was damaged and is back as it was,
from the second copy; what the second copy had besides is kept in ….spare.….jsonl". The hold does not hold
any more: an agent goes in. The next opening says "line 5 is gone", and not what it was. With both files
so: "line 4 was damaged and is shut out; it was: step". The same with a hold before a step, and with three
lines on one. Main does the same: this is older than the round, and my second round did not find it.
Cause: one damaged piece gets one number (`without_damage`), though more than one number is missing there.
Cure: put back from the second copy every line whose number lies in the gap, not the first one only. And
where a number stays missing, name it, and say "hold or limit" as `told` does already. The least that
helps: `copy_what_is_mended` gets those words from `Spare::Apart(Some(gone))` and drops them.

**F9. The word that both files are gone can be wiped out by the next agent (MEASURED, `wolf3.py`).** Both
files gone, kept pixels there: it is said. Then an agent goes on from the line that it saw last, as every
agent does. The door begins a history with the word in it, refuses the step ("this is not the history that
you saw"), and takes the beginning back. What stays is an empty first file and no second, and
`history_is_gone` reads just that as "a first step that was refused". From then on nobody is told, not
even the person. Cure: where the first line says GONE, `take_back_a_beginning` leaves it standing.
It does not happen where the settings name a layer, for then there is a second line.

**F10. It cries wolf at one place: a new render whose layers came along only in part (MEASURED, my test
`r3_a_new_render_whose_layers_came_only_in_part` in `r3-probe.rs`).** The pixels of the first layer are
copied, those of the second are not (a full disk). The new place then begins a history of its own and
says: "The history of this photograph is gone ... nothing that you held is held ... Also, the history of
the picture that this render was asked from did not come along". A brand new photograph lost nothing: the
folder holds what the failed copy left. It says so for good. The true half is said too, so nobody is
misled about a hold. Cure: where `history_for_a_new_render` removes the two halves, let it remove the kept
files as well; or let `begin_as` not ask where it was given a `why`.

**Small.** The README says that a piece without a number is passed over "where a line beside it came back".
The code passes it over wherever in the file a line came back. A foreign hold without a readable number is
then lost without a word. It needs a writer that is not Strehl; the damaged file is kept whole.

## The seven

**1. A shut-out line, by my own probe (MEASURED, `shut3.py`, 70 cases: a hold, a limit and
a step of a foreign writer, then Strehl's own lines).** A second whole line, at the end, in the middle, first or second of
two, three of one number, far from its place: each is named, and a hold says "set it again". On main the
same cases say "a piece". So F5 is mended. "A piece of line 5, which stands whole" is now said only where
line 5 does stand. A hold is still lost without its name in F8 and in the small one above.

**2. The seven tests that passed at once (MEASURED, `mine_env3.py`, `rmut_run3.py`).** Each check taken out
by itself, in one build of the head:

| Taken out | The test that fails |
| --- | --- |
| The check against the line before | `a_damaged_line_comes_back_from_the_second_copy` |
| The check against the line after | the same |
| A second copy that ends in half a line | `a_second_copy_that_was_cut_itself_gives_what_it_has` |
| One without its last line end | the same |
| The cutting off of zeros | `an_end_that_is_gone_is_said_and_comes_back` |
| The reading again when a first file is begun in between | `a_history_that_was_begun_in_between_has_lost_nothing` |
| The word in `render.log` | `a_render_whose_history_did_not_come_along_says_so_in_its_log` |

**Seven of seven seen.** Without a removal all 96 tests of the model pass.

The eighth is taken out of `History::rendered_to` in `history-render.rs`: `shown: Some(copy.steps_on(0))`
in the step that puts back the settings asked for. Rightly: without it the step reads
`standing(0, last, [])`, and `steps_on(0)` is `standing(0, u64::MAX, [])`, the same list where nobody else
writes (DERIVED). I took out this round's own words too (what a piece is, the word "second", each condition of `history_is_gone`, the door, the beginning, the
window, the setting off): **17 of 17 seen.** The author's 102, 29 and 16 I did not repeat.

**3. Can it cry wolf? (MEASURED, `wolf3.py`)** Thirteen cases with nothing lost, all silent: one
file away or emptied; the folder copied; all files renamed; a name that begins as another's; picture and
settings alone; a layer refused before anything was kept; made with the setting off; after a shutting out; both files held by a
backup; and forty beginnings, half refused, under 421 looks by four readers.
The fourteenth cries: F10.
Where it was lost it is said, before and after a new step, and not with the setting off. But see F9.

**4. The layer (MEASURED).** The made trial three times on my build: exit 0, `all ok`, 69 lines ok each. By
a sum of my own (`lit3.py`) the square differs by 88 to 169 of 255 inside, in all six exports, and by
nothing outside in TIFF and PNG (at most 3 of 255 in AVIF and JPEG). The trial's check calls three wrong
inputs WRONG: the same picture twice, a box 200 px off, sixteen pixels elsewhere. It went through the
seventy, the undo, the restart, the refusal with the setting off, and back.

**5. Off is main (MEASURED, my build against my build).**

| Compared, switch off | Result |
| --- | --- |
| Desktop: 32 commands and their snapshots | clock times and ids of exports only |
| Desktop: exports and a preview | same bytes |
| `strehl develop`, 108 pairs | 108 alike |
| `strehl-history`, 26 questions | 26 alike, every line of the file too |
| Bench, 133 calls | the same words; 41 files written: 37 the same, four with a time, a place or a drawn name |
| One kept window (`tb3-window`, `scarab`, `--filled-by 6aaa06c6b26f`) | nine arrays the same on the card, nine on the processor |

**6. The root's seven commands.** I ran 1, 3, 4, 5 and 7 as written on drawn pictures (3 at 57 million
pixels, the others at 1.5; 7 with `--pairs 1 --same 1 --lines 10`), and 2 three times. **All are safe to
start.**

- Lines 2 to 7 set `LOCALAPPDATA`, `APPDATA`, `TEMP` and `TMP` to scratch in the command itself (VERIFIED,
  and MEASURED on every process of the desktop). Line 1 only reads. Every output lies in `$S`. The
  photograph is read, never written, and lines 4 to 6 show it.
- **What the desktop reaches (MEASURED, `watch3.py`, four looks a second at 188 processes of the
  desktop's program in lines 2 and 7):**
  no network connection, no listening port, no child program, no file outside scratch but the graphics
  drivers' own caches. VERIFIED: its capture settings are `{}` in scratch, so there is no host's address
  and nothing is asked; a receiver starts only by a command that no script sends; holds (lamp, plug,
  heating) are read from the folder of those settings, and none is there. It asks Windows for the name of
  the Pictures folder and does not open it.
- Busy PC: 1 to 5. Quiet only: 6 and 7.

**Change in the README before line 7:** its room is not named. It copies the photograph and its master for
every launch and deletes none: 102 launches, 34 of them with two photographs, so 136 copies. At 57 million
pixels that is 1.03 GB each, **about 140 GB** (DERIVED), more with a `confidence.tiff`. Write "line 7 wants 150 GB;
delete `$S/smooth` when it is judged", or let `one_launch` delete `fixture` and `second` once it has read
the numbers. Line 7 was launched here for the first time: all 15 launches worked and gave a verdict, so the
script is sound. Its verdict here counts for nothing.

| Line | Passed when the root sees |
| --- | --- |
| 1 | three times `OK` |
| 2 | exit 0, last line `all ok` |
| 3 | exit 0, `in the way: nothing`, over 55 million pixels, a linear master, no layer, no folder made |
| 4 | exit 0, `all ok`, six exports "the same as with the setting off", "the photograph that was named is as it was" |
| 5 | exit 0, `all ok`, six times "the layer is in it, and nowhere else", six refusals, a blue square in `layer-png` |
| 6 | exit 0, `all ok`; then the root judges seconds and memory |
| 7 | exit 0; on 1 once more; on 2 no verdict |

**7. The sets on the head (MEASURED).**

| Set | Result |
| --- | --- |
| `strehl-edit`, whole | 460 pass, 5 left out, 0 fail |
| `strehl-ui`, whole | 2,255 pass, 67 left out, 0 fail |
| `strehl-cli`, whole | 905 pass, 45 left out, 1 fails: the old doc test of `Command::Stack`, as on main. Four `m194f_independent` tests failed at first, for my unpacked source lacked their data; with it they pass |
| `test-history.py` with my program | 76 run, 75 pass, 1 skipped (no older program named) |
| `test-history.py` without | 76 run, 4 pass, 72 skipped, exit 0, and it says why first |

## What bars switching on now

F8, F9 and F10. Then what was owed before: lines 2 to 7 on a real photograph and a quiet PC, and the acts at
the owner's desktop.

## Two numbers, round three

1. Lines written by hand: 298, counted by file. Bench calls used: 1 (`layer`), beside the 133 of the
   comparison run.
2. From the start to the first result that one command repeats (`python -B R/probes/shut3.py head`):
   about 6 minutes, with the author's programs, for the PC had no room for a build. On my own build 22
   minutes later, most of it waiting for room and building.

Kept: `R/bin3/head`, `R/probes`, `R/logs2`. Deleted: the build folders, the unpacked trees, the drawn pictures.

# Round four (f09ec43b3 on main 9028bbdac)

Read on 2026-12-28, at night. Nothing under `crates` or `third-party` differs between 9028bbdac and
d49309ab2 (VERIFIED). Programs: my own, from the clean worktree, `strehl 0.1.0-alpha.6 (f09ec43b343f)`.
`R` is `G:/strehl-work/tb-review-history-on`.

## Verdict

**MAY MERGE, the switch off.** F8, F9 and F10 are closed. The test that failed once is a test that waits
too long, not two writers that lose a step.

## 1. `two_hands_at_once_lose_nothing`

**What fails (MEASURED).** Always the same line of the test, line 1135, where one hand's `step` is
unwrapped, and always with these words: "another program has held this photograph's history for 20
seconds. Nothing was written; try again". The assertions on the lines and the settings never failed.

| Load | Program | Runs | Failed |
| --- | --- | --- | --- |
| four counting processes, one that writes and flushes, 5 at once | head | 200 | 0 |
| the same, 30 at once | head | 200 | 0 |
| five times every test of the history at once, as the author had it | head | 40 | 0 (another test of time failed once: `the_report_grows_as_the_file_does`) |
| 24 processes that write and flush, 30 at once | head | 90 | 3 |
| the same | main | 90 | 0 |
| the same, 36 at once | main | 180 | 65 |

**The cause.** `locked` (`history.rs`, line 563) asks for the file's lock every 5 ms and gives up after 20
seconds. It keeps no order. The test's two hands add a hundred steps each without a pause, so the one that
has just let go has the lock again before the other asks. I wrote down each wait in a copy of the source:
in a run of 6 seconds one hand waited 2.1 seconds at one go, 259 asks; on a slower disk 16 seconds, 1,800
asks. One hand waits until the other is through. Each step flushes its line to the disk (`sync_data`), so
where many flush at once a hundred steps take more than 20 seconds, and the wait ends in the refusal.

**Can anybody lose something?** No step, hold or layer that was accepted. The refusal comes before a byte
is written, and it says so. Four programs that added 100 steps each at once under the same load
(`hands4.py 4 100`): 400 accepted, 400 there, no number given twice, both files alike, none refused, the
longest wait 3.7 seconds. Separate programs leave the lock alone while they start, so the 20 seconds
want somebody who adds without a pause for as long, which neither the window nor the bench does. If it does
happen in the window, the person's change goes back and the note says the words (ARGUED, from
`edit-history.rs`, `refused` and `hear`): lost work, told, not silent.

**Since when.** 906d1b129 of 2026-12-24, where both the wait and the test came in. The same on main.

**For the author, small.** Either the test does not call a refusal of the 20 seconds a failure and tries
again as the words say, or `locked` gives a waiting hand its turn. This does not bar switching on.

*A trap I fell into:* main's test program was at first the head's. The two trees shared a build folder, and
the unpacked files of main are older, so Cargo compiled nothing. Seen by the same sum; built again apart.

## 2. F8, F9, F10 by my own probes

**F8 closed.** `shut4.py`, 57 cases: every line end lost by itself with the second copy whole, none, and
the same; six other signs in its place; all line ends lost; glued to a line of another history; and more.
The hold holds, or it is named. 400 wounds by chance (one to three each; second copy whole, none, the same,
or wounded for itself): the hold holds in 374, is named in the other 26, silent in none. Main is silent in
seven of the 57, the head in three. Those three are one case, and old:

- **F11, small.** The person's newest line is glued behind or before another, **and** the text is cut short at
  the very end of the file, **and** the second copy is the same or away. All of that text then counts as one
  line that a power cut left, and goes without a word, the whole line in it too (`history-read.rs`,
  `cut_short`). Strehl writes no such file itself: it begins with a line end where one is missing. Two
  faults in both files. To mend: take such a text apart with `parts_of` before it is called torn.

**F9 closed.** `wolf4.py`, 13 more states after a loss: a refused undo, hold and layer, a call nobody knows,
twelve agents at once, a person's own refused step, both files emptied, a beginning broken off with no
pixels left: the loss is said each time, and stays said after an agent and the person went on. A photograph
that never had a history stays silent. `wolf3.py` of round three: 0 to see. One is silent, as the README
says: a history begun after the loss with the switch off.

**F10 closed.** `r4-probe.rs`: the layer's pixels with wrong bytes, cut short, a layer taken off before, a
render of a render. The history comes, the hold holds, each layer is named, and wrong pixels are not copied.
*Small:* once the person says "this history belongs to this picture", the word of the missing layer is gone,
for it is read from the last such line only (`history-layer.rs`, line 558). The README says "for good".

**The faults mended among the neighbours**: line 0 behind a lost end; a newer line behind one; a line shut
out once; a hold cut out whole while another is damaged; two whole lines of one number; the piece without a
number; the beginning broken off; the render's word taken back; the word written over by the one of a layer
left out. Each was reached by a case above or by a removal below, and each mend is right.

## 3. Off is main, but for one act

| What | Result, switch off |
| --- | --- |
| The desktop, 32 commands, twice | the development, seven exports, the preview alike; of 26 kinds of file beside and in the state 23 alike, the three others differ in clock times and ids; pixels alike |
| `strehl develop` | 108 of 108 pairs |
| `strehl-history` | 26 of 26 questions, 11 of 11 lines |
| The bench | 133 calls with the same words |
| Refusals over a hold | the same words |
| A kept window of the scarab, against `strehl-main-c36fa4aae.exe` | 9 of 9 arrays on the card, 9 of 9 on the processor |
| 15 damaged histories (`offshut4.py`): report, settings, an agent's step, all files | alike in all 15 |
| The same 15, a **person** shuts the damage out | alike in 10; in 5 not |

The five: the line end before the hold lost (with and without a second copy), line 0 spoilt or its line end
lost, two damaged lines together (one empty line stands elsewhere). In the first two main **drops the
person's hold** and says only "line 5 is gone"; in the next two main refuses though the text is there. So
the difference is not behind the switch, and it should not be: it is main's own fault (F8), it wants
the person's own word `shut out`, and the window does not read a history with the switch off. What a
new render does is behind the switch (`history_of` is set only where it is on).

*A fault of my own instrument:* `off1.py` compared no files beside the photograph, in the earlier rounds
neither, for it passes over every folder called `tmp` and lies in one. `files4.py` compares what the runs left.
In both runs one side said "This folder contains no .ARW" and the other did not, first main, then the head:
the empty folder of the made picture is looked through beside the opening.

## 4. Removals

20 checks of the round, each taken out by itself, against the tests of the history without mine: **20 seen, none unseen** (MEASURED).

| Taken out | First test that says so |
| --- | --- |
| a text is not taken apart where a line begins | `a_damaged_text_is_taken_apart_at_each_line_in_it` |
| nor where one ends | `a_damaged_text_is_taken_apart_at_each_line_in_it` |
| the second copy need not follow on the line before | `a_damaged_line_comes_back_from_the_second_copy` |
| nor lead to the next at its last | `a_damaged_line_comes_back_from_the_second_copy` |
| nor lead there from behind | `a_damaged_line_comes_back_from_the_second_copy` |
| nor fit at the first | `a_damaged_line_comes_back_from_the_second_copy` |
| of two of one number the first stays | `a_damaged_text_is_taken_apart_at_each_line_in_it` |
| a second whole line passes as a piece | `a_second_line_that_is_shut_out_is_called_what_it_was` |
| a number of which nothing is left is not named | `a_damaged_text_is_taken_apart_at_each_line_in_it` |
| a hold passes as a piece of a step | `a_damaged_text_is_taken_apart_at_each_line_in_it` |
| no piece is known as one | `a_damaged_line_comes_back_from_the_second_copy` |
| a newer line is shut out | `a_newer_line_behind_a_lost_line_end_is_not_shut_out` |
| line 0 never comes back | `a_line_end_that_is_lost_loses_no_line` |
| the word of the loss is taken back | `a_refused_first_step_does_not_wipe_out_that_the_history_is_gone` |
| the render's word is taken back | `a_refused_first_step_does_not_wipe_out_that_the_history_is_gone` |
| no second file before the first | `a_beginning_that_is_broken_off_does_not_wipe_out_that_the_history_is_gone` |
| a layer that did not come is not said | `a_new_render_says_which_layers_came_along` |
| a broken copy stays | `a_new_render_without_the_history_does_not_say_that_it_lost_one` |
| the settings keep the layers | `a_new_render_without_the_history_does_not_say_that_it_lost_one` |
| the layer is said once only | `a_new_render_says_which_layers_came_along` |

## 5. The sets

| Set | Result |
| --- | --- |
| `strehl-edit`, whole | 471 pass, 5 left out, 0 fail |
| `strehl-ui`, whole | 2,254 pass and one doc test, 67 left out, 0 fail |
| `strehl-cli`, whole | 905 pass, 45 left out, 1 fails: the old doc test of `Command::Stack`, as on main |
| `test-history.py` with my program | 76 run, 75 pass, 1 skipped |
| `test-history.py` without | 76 run, 4 pass, 72 skipped, exit 0 |

`with-a-program.py` with my two programs, 25 GB of room at its start:

```
well   test-help.py: 81 ran, 0 failed, 0 skipped, 15.2 min, 3.4 GB, card +1.0 GB with all others on it
well   test-bench-m1.py: 43 ran, 0 failed, 0 skipped, 1.9 min, 3.4 GB, card +0.5 GB with all others on it
well   test-bench-p1.py: 69 ran, 0 failed, 0 skipped, 2.8 min, 0.8 GB, card +0.5 GB with all others on it
well   test-bench-arms.py: 78 ran, 0 failed, 0 skipped, 1.3 min, 2.0 GB, card +0.7 GB with all others on it
well   test-bench-compose.py: 67 ran, 0 failed, 0 skipped, 1.4 min, 0.8 GB, card +0.5 GB with all others on it
well   test-bench-finish.py: 15 ran, 0 failed, 1 skipped, 0.5 min, 2.1 GB, card +0.7 GB with all others on it
well   test-bench-gaps.py: 75 ran, 0 failed, 0 skipped, 0.6 min, 1.7 GB, card +1.0 GB with all others on it
well   test-bench-judge.py: 61 ran, 0 failed, 0 skipped, 5.3 min, 2.3 GB, card +0.3 GB with all others on it
well   test-bench-replay.py: 18 ran, 0 failed, 0 skipped, 2.1 min, 2.5 GB, card +0.5 GB with all others on it
well   test-bench-rule.py: 9 ran, 0 failed, 0 skipped, 1.1 min, 2.5 GB, card +0.7 GB with all others on it
well   test-history.py: 76 ran, 0 failed, 1 skipped, 1.4 min, 0.5 GB, card +0.2 GB with all others on it
11 of 11 sets well, 34 min.
exit 0
```

## 6. The programs

`R/bin/main-f09ec43b3/`, from the clean worktree, no `-dirty`:

| File | Bytes | sha256 |
| --- | --- | --- |
| `strehl-main-f09ec43b3.exe` | 38,120,448 | de6b1b86df55 |
| `strehl-history-main-f09ec43b3.exe` | 3,369,472 | b09dcafd845a |
| `strehl-ui-main-f09ec43b3.exe` | 75,192,832 | 14d25078c174 |

`strehl 0.1.0-alpha.6 (f09ec43b343f)`. For the seven commands as they are written:
`B=G:/strehl-work/tb-review-history-on/bin4/head`. Lines 1, 3, 4 and 5 were run so on a drawn picture: exit
0, "all ok". Line 7's words name the 150 GB and the folder to delete.

## What bars switching on now

Nothing of F1 to F10. What was owed before: lines 2 to 7 on a real photograph and a quiet PC, and the acts at
the owner's desktop. F11, the word of a missing layer after `belongs`, and the 20 seconds are small, and
bar nothing.

## Two numbers, round four

1. Lines written by hand: 321, counted by file. Bench calls used: 1 (`layer`), beside the 133 of the
   comparison run.
2. From the start to the first result that one command repeats (`python -B R/probes/twice4.py <test program>
   200 5`): 8 minutes. To the failure itself: 30.

Kept: `R/bin/main-f09ec43b3`, `R/bin4/head`, `R/bin3/head`, `R/probes`, `R/logs2`. Deleted: the build folders, the
unpacked trees, the drawn pictures, `R/bin2`.

# Round five (b2729493e, then 460cbf1a9, each merged with main)

**MAY MERGE, the switch still off.** Head read: 460cbf1a9. Before the switch may go on: F13 (one sentence),
lines 6 and 7 of the trial on a quiet PC, and the owner's own acts at the desktop. Nothing is owed for the
lock. F12 and F11 are closed. Nobody starves another at the file any more, scripts in other languages included.

Read, built and run on 2026-12-28. The quiet flag stood for much of the day, and every start waited for it.
"Before" below is f09ec43b3, which is main's program now. `R` is `G:/strehl-work/tb-review-history-on`.

| Tree | My commit | Tree id | `crates` |
| --- | --- | --- | --- |
| b2729493e with main 962d5b2bd | e18baa45a | `952576ff810c479799b8b37e34719f5f60bcce72` | `534c8f718ef976d941615513917542985daa218b` |
| **460cbf1a9 with main 7faa9d9e2** | a188c6613 | `44f977a1c8915352ad96f05a9db67620b2e1265e` | **`56600d9808b01c82fc9e2dc208c632865149e249`** |

Both merges are clean. `third-party` is `799b7b6d08d752226c0a95e80ad2c1e94d25426b` in both. Points 1 to 6 were
run with programs of the first tree. Those of the second are the same programs, byte for byte, but for names
and times (point 8c), so the results stand for both.

## New findings

- **F13, small, the words.** The page of `layer` says "nothing outside it changes" (`inside=`) and "nothing
  beside itself" (the black ground). With Relief on, a layer *before* the curve changes the whole animal a
  little. The README of this folder says so. The page that a user reads does not. One sentence mends it.
- **F14, small, the sixth of F11's family.** Both files hold only a piece of line 0, or zeros, or blank
  lines, while the folder of kept pixels still lies there. Then nothing is said, and an agent goes in. An
  *empty* file in the same place is called gone, rightly. `history_is_gone` passes a file of any length as
  "not gone". It wants both files damaged alike, or the second away. On main it is the same.

## 1. F12

**The cause is shown (MEASURED).** `r5-layers.rs`: fourteen layers on a made picture 4752 px wide, the same
text run in both trees.

| Layer | Beside it before: px, farthest, most of 255 | Now |
| --- | --- | --- |
| bright, on the ground | 2,912, 7 px, 20 | 0 |
| the same, the dark key | 816, 2 px, 20 | 0 |
| over the edge of the animal | 1,407, 7 px, 20 | 0 |
| two that touch, bright and black | 2,212, 7 px, 20 | 0 |
| two that touch, bright and as faint as the ground | 2,212, 7 px, 20 | 0 |
| two that lie on one another | 1,512, 7 px, 20 | 0 |
| pure black, over the edge | 3, 4 px, 13 | 0 |
| soft edges | 2,541, 7 px, 20 | 0 |
| one pixel wide | 1,512, 7 px, 20 | 0 |
| over half of the picture, far larger than the reach | 20,951, 7 px, 20 | 0 |
| bright, Glints at 0.4 | 2,912, 7 px, 20 | 0 |
| bright, on the animal, Glints at 0.4 | 0 | 0 |
| a mask, and a strength, of 0.004 | 0 | 0 |

"0" is no pixel in the picture and none in linear light. The probe's "farthest" for the soft one is
measured from a box that is too small in height (it prints 34); the 7 is DERIVED from the others.

By `strehl develop` on another made picture, 3168 x 1056 (`layer5.py`), a layer of 100 x 100 px on the ground
and one of 160 x 120 px over the edge:

| File | Beside it before | Now |
| --- | --- | --- |
| PNG | 2,068 and 1,740 px, up to 7 of 255, 5 px away | 0 and 0 |
| TIFF, 16 bits | the same px, up to 2,032 of 65,535 | 0 and 0 |
| JPEG | black ground up to 9 of 255 | 15 px on black ground, up to 3 of 255, within 5 px: the blocks of the format |
| AVIF, AVIF in HDR, AVIF with a gain map | black ground up to 8, 30 and 8 of 255 | 2 to 40 px on black ground, by 1 of 255 |

The three AVIF kinds differ elsewhere by up to 3 of 255, before and now, far from the layer: that is how the
format packs (ARGUED: the PNG and TIFF of the same picture do not differ there at all).

**Is it the right rule?** Yes. A layer before the curve is light of the photograph and has to pass the key on
its own pixels. Beside it the key now gives what it gives without the layer, bit for bit. Taking the cure
out makes `a_layer_does_not_open_the_black_key_beside_itself` fail, so the author's test sees it.

**Does it only move the fault?** A small part of it, into the layer's own faint edge (`faint5.py`: a square of
400 px on black ground, its mask climbing over 150 px). Where the mask is under 0.007 the picture is 15.8 of
255, and just outside it is 0. That is the same as with no key at all. Most of it is the layer's own light,
the rest is the ground's, which was the 6 to 7 of 255 of the ring before. So a soft layer on black ground
ends in a faint rim. The page says that such a layer lights the ground where it lies, and to keep the ground
out of `inside=`. Before the round it was the same there, and the ring lay round it as well.

**The reach.** Beside a layer: none now, in this stage. Before: 17 px at a long edge of 9504 (DERIVED, 9 and
8), 9 px at 4752, of which 7 were seen. The page says "nothing beside itself". That is true but for Relief.

**Without a layer nothing changed (MEASURED),** the switch ON, before against now: `strehl develop`, 108 of 108
pairs, 72 of them files, PNG, TIFF, JPEG and the three kinds of AVIF, with a black ground and with Relief;
and the desktop, 32 commands, every export and the preview. With the switch off see 5.

## 2. Relief with a layer

MEASURED, `relief5.py` and `layer5.py`, Relief at 0.8, the 16-bit TIFF. The picture has 3.35 million pixels.

| Layer before the curve | Changed beside it | Most | Half of them under | By 1 of 255 or more |
| --- | --- | --- | --- | --- |
| on the ground, 100 x 100 px | 1,265,109 px, up to 2,121 px away | 89 of 65,535 (0.3 of 255) | 12 | none |
| over the edge, 160 x 120 px | 1,262,711 px, up to 1,851 px away | 2,697 of 65,535 (10.5 of 255) | 31 | 7,126 px, within 101 px |

- It is the animal that changes, all of it, and mostly gets darker. **Black ground: no pixel.**
- For scale: Relief itself moves those places by about 1,075 of 65,535.
- **It is right.** I put the same light into the photograph's own file, with no layer and no key: the picture
  is the same as with the layer, everywhere, but for 1,258 px that differ by 1 of 65,535. So Relief takes the
  layer for light of the photograph, and that is what "before the curve" means.
- A layer **after** the curve changes no pixel beside itself with Relief on (MEASURED).
- **What the product says:** the code (`relief.rs`, `layers.rs`) and the README say it. A hold refuses an
  agent's layer before the curve while Relief is on, as something that reaches everywhere. The page of
  `layer` says the opposite in two places: F13.

## 3. The lock

MEASURED with programs (`lock5.py`) and with the lock alone (`r5-lock.rs`).

| Asked | Seen |
| --- | --- |
| eight programs ask 250 ms apart while somebody has the file, ten times | written in the order in which they asked, 10 of 10 |
| six who write and read, in one program, 150 ms apart, 40 times | in order, 40 of 40 |
| every second one of eight killed in the row | the four others write, both files alike, nobody waits for the dead |
| the one that has the file is killed | the next has written within 0.1 seconds |
| twenty who gave up | the next has the file after 2 ms |
| 200 steps by eight at once, a third of them killed at any moment | 134 and 137 accepted in two runs, each there once, no number twice, both files alike, none refused |
| the desktop and the tool, 60 steps each at once | 120 accepted, 120 there, numbers in a row, the settings are those of both |
| under 24 programs that write 64 MB and flush: `two_hands`, 200 runs, 36 at once | 200 pass (round four: 3 of 90 failed) |
| the same load, six programs, 60 steps each at once | 360 accepted, 360 there, none refused, the longest wait 3.3 seconds |
| the same load, all of the rows above once more | the same answers |

- **Starving has ended.** The order is the system's own row.
- **A dead hand holds up nobody.** The system takes it out of the row.
- **One that stands still does (new, and small).** A program that is *suspended* while it waits is given the file
  when its turn comes, and keeps it. All behind it are refused after 20 seconds, with nothing written, until
  it wakes or ends. Then it writes, and the rest go on, both files alike. Before, only one that stood still
  *with* the file did this. It takes a debugger or a frozen program, so I do not count it as a fault.
- **An edge, small.** The 20 seconds end when the file has not changed. Readers do not change it. A row of
  readers that takes over 20 seconds would be told that somebody is stuck (seen with the time made short:
  0.8 seconds against twelve slow readers). Reading takes milliseconds, so it wants thousands at once.
- The order itself, and the author's test of it, are point 8. Another language at the same lock is point 7.

## 4. F11 and its neighbours

Of the 49 cases in `shut5.py` main is silent in 41, the head in 12. The 12:

- Nine are the piece of line 0. Three of these have nothing else beside them: a beginning broken off, rightly
  silent. Six have kept pixels beside them: F14.
- Two are a hold whose own last sign is missing at the very end of the file. A power cut leaves this, before
  the hold was ever answered. By design, and right.
- One is two files that I made to contradict each other. No event of nature makes them.

`shut4.py` of round four: 57 cases, 0 to see (before: 3). 400 wounds by chance: the hold holds in 374, is
named in the other 26, silent in none. `wolf4.py`: one silent, the one of round four that the README states.

**Removals,** 11 of the round's checks, each taken out by itself: 10 seen, one not.

| Taken out | First test that says so |
| --- | --- |
| the key without the layers | `a_layer_does_not_open_the_black_key_beside_itself` |
| only beside them, not on them | the same |
| the outline of a plate likewise | the same |
| what lies past a layer's tile | `a_layer_that_ends_with_its_tile_does_not_open_the_key_either` |
| a torn end is one line only | `a_whole_line_before_a_piece_at_the_end_is_not_passed_over` |
| glued lines in the second copy | `glued_lines_in_the_second_copy_are_not_passed_over` |
| the lost end comes back before a line is shut out | `an_end_that_is_gone_is_back_before_a_line_is_shut_out` |
| one that is only slow is waited for | `who_waits_is_refused_by_a_stuck_hand_and_not_by_a_slow_one` |
| readers take their turn | `readers_who_never_stop_keep_no_writer_out` and two more |
| a reader lets others look | `who_reads_keeps_nobody_out_who_only_looks` |
| the box round the layers one pixel narrower | **not seen**: the reach is rounded up, so its last pixel seldom matters |

## 5. Rule 56, and off is main

**Rule 56 (MEASURED, `rt5.py`),** on made photographs, with three older sets of programs kept from this work
(11ded62ee, c36fa4aae, f09ec43b3). Not with the installed one. Each older desktop's files open in the new one
as they were, and opening writes nothing. What the new one saves, the older one reads, and goes on. With the
switch on, one history written by both in turns is whole in both, and each keeps the other's hold.

**The switch off, before against now (MEASURED):**

| What | Result |
| --- | --- |
| the desktop, 32 commands | development, seven exports, preview alike; the rest differs in clock times |
| `strehl develop` | 108 of 108 pairs |
| `strehl-history` | 26 of 26 questions; the lines alike in all but the clock, eight times |
| the bench | 786 lines of answers and hashes, alike but for the clock |
| 15 damaged histories | alike in all 15 |
| a kept window of the scarab | every array alike, on the card and on the processor |

**The cost with it off:** nothing that I can find. Without a layer the second stage is not built (DERIVED from
`Neighbourhood::new`). I took no times.

## 6. The sets, all by my own run

| Set | Result |
| --- | --- |
| `strehl-edit`, whole, from each of the two trees | 483 pass, 5 left out, 0 fail |
| `strehl-ui`, whole | 2,254 pass and one doc test, 67 left out, 0 fail |
| `strehl-cli`, whole | 905 pass, 45 left out, 1 fails: the old doc test of `Command::Stack`, as on main |
| `test-history.py` with my programs | 76 run, 75 pass, 1 skipped |
| `test-history.py` without | 76 run, 4 pass, 72 skipped, exit 0 |
| `test-history-file.py` with my program | 8 run, 1 skipped, OK |
| `test-check-history-smoothness.py`, `test-trial.py`, `test-bench.py`, `test-bench-guards.py`, `test-bench-stripes.py` | 11 (1 skipped), 1, 27, 64, 22, all OK |
| `trial.py --made`, my programs | all ok, exit 0 |
| `trial.py --made`, main's programs, the control | 1 WRONG, the layer in the TIFF: 406 px beside it, exit 1 |

`with-a-program.py` with my programs. Room was 28 GB shortly before, and every Python under the memory guard:

```
well   test-help.py: 81 ran, 0 failed, 0 skipped, 10.1 min, 2.7 GB, card +1.8 GB with all others on it
well   test-bench-m1.py: 43 ran, 0 failed, 0 skipped, 2.0 min, 3.6 GB, card +0.2 GB with all others on it
well   test-bench-p1.py: 69 ran, 0 failed, 0 skipped, 3.0 min, 0.8 GB, card +0.3 GB with all others on it
well   test-bench-arms.py: 78 ran, 0 failed, 0 skipped, 1.4 min, 2.1 GB, card +0.3 GB with all others on it
well   test-bench-compose.py: 67 ran, 0 failed, 0 skipped, 1.4 min, 0.8 GB, card +0.3 GB with all others on it
well   test-bench-finish.py: 15 ran, 0 failed, 1 skipped, 0.6 min, 2.2 GB, card +0.2 GB with all others on it
well   test-bench-gaps.py: 75 ran, 0 failed, 0 skipped, 0.7 min, 1.8 GB, card +0.5 GB with all others on it
well   test-bench-judge.py: 61 ran, 0 failed, 0 skipped, 5.3 min, 2.1 GB, card +1.5 GB with all others on it
well   test-bench-replay.py: 18 ran, 0 failed, 0 skipped, 2.6 min, 2.6 GB, card +0.2 GB with all others on it
well   test-bench-rule.py: 9 ran, 0 failed, 0 skipped, 1.3 min, 2.4 GB, card +0.5 GB with all others on it
well   test-history.py: 76 ran, 0 failed, 1 skipped, 1.7 min, 0.6 GB, card +0.2 GB with all others on it
11 of 11 sets well, 30 min.
exit 0
```

From the author I take only that clippy is clean; I did not run it.

## 7. A person starved by a script (`test_both_at_once`)

The finder's reading is right (VERIFIED). The old lock asks every 5 ms. The test's Python writers wait in
Windows' own row, so they always come first, and with two or more of them the file is never free when the old
lock looks.

**It is a fault of the product, not only of the test, and this round removes it (MEASURED, `fair5.py`).** Scripts
in plain Python add steps in a loop for a minute. A person makes steps meanwhile.

| | By the tool, as the person | At the desktop |
| --- | --- | --- |
| four scripts, before | 1 accepted, after 17.8 s; 2 refused after 20 s | **no step written while they ran**; one waited, the others were turned away |
| four scripts, now | 119 accepted, none refused, the longest 0.7 s | 83 of 83 written, the longest 1.4 s |
| one script, before | 121 accepted, the longest 0.9 s | 97 of 97, the longest 1.3 s |
| one script, now | 190 accepted, the longest 0.5 s | 108 of 108, the longest 1.0 s |

Nothing was lost in any of them: all accepted steps are there, numbers in a row. The seconds are only there to
show who starves; they are no measure of speed.

**The one test,** `test_both_at_once`:

| | Alone, 60 runs | Beside 24 disk writers, 60 runs, 3 at once | The same, 96 runs, 12 at once | The same, 144 runs, 36 at once |
| --- | --- | --- | --- | --- |
| now | 0 failed | 0 failed, the longest run 47.7 s | 0 failed, the longest 60.1 s | **0 failed**, the longest 80.6 s |
| before | 0 failed | 0 failed, the longest run 23.5 s | 0 failed, the longest 28.5 s | **28 failed** |

In all three failures whose words I printed it is the two Rust hands that fall, never the Python ones. The old lock
fails only where a run lasts well over 20 seconds, so 60 runs beside a lighter load do not show it. The last column does.

**Must the lock be fair across languages?** Yes, and it is now: there is one row, and it is Windows' own. The
words after 20 seconds stay right for one case, a program that has the file and does nothing with it. As an
answer to a script that is only busy they were not acceptable: at the desktop a person could not work.
**Owed before the switch: nothing.** An older program beside a new one still starves as it did.

## 8. The order (460cbf1a9)

The commit changes tests, one line for tests in `Cargo.toml`, and two statements that only a test build has.
The code that ships is the same (VERIFIED, and MEASURED in c). The whole crate `strehl-edit` from this tree:
483 pass, 5 left out, 0 fail.

**(a) Is "who asks first" the promise a person needs?** What a person needs is two other things: not to be
starved, and not to be written over. The row gives the first. The second does not hang on the order
(MEASURED, `seen6.py`): a person and a script change the same slider, both having seen the same line.

| Who came first | What stands | What the later one is told |
| --- | --- | --- |
| the script, then the person | the person's | the person's step names the line it had not seen |
| the person, then the script | **the person's** | the script's step is put aside: "the person changed the same thing at step 2, after you last looked. That stands" |
| either, two different sliders | both | |
| two scripts, the same slider | the later one's | |

So one road is left where nobody chose the order: two *scripts* that set the same thing at the same moment. The
later in the file stands, and which that is can turn on how fast each opened the file (up to 3 seconds on a
disk that never rests, by the author's stamps). Both steps are in the history, and either can be taken back.
Two steps of one window cannot change places: one thread writes them (VERIFIED).

**(b) The 13 of 200.** I asked the row by itself, with the author's own signal and a stamp just before
Windows is asked (`r6-order.rs`). Five ask, the next as soon as Windows says that the one before has a request open.

| | Rounds | Served in another order than asked |
| --- | --- | --- |
| straight on, quiet PC | 660,000 | 2, by 0.14 ms at the most |
| straight on, 24 disk writers | 60,000 | 0 |
| straight on, more busy programs than cores | 480,000 | 4, each by under 0.6 ms |
| 1 ms (quiet) or 20 ms (busy cores) after the signal | 480,000 and 200,000 | **0** |
| with two more who try without a pause | 100,000 | 0, and none pushed in before the row was through |
| the old way of asking, as the control | 60 | 59 |

- **So the row has a small hole, and it is before the row, not in it.** Windows says "a request is open" a moment before
  the request stands in the row. A thread that is put aside in that moment is overtaken. With time to get there it
  never happened. About three were to be expected in those 680,000 rounds, so chance alone would give none about once in
  twenty times: likely, not proven. It moves an order by less than a millisecond.
- **The author's new test has the same hole.** It will fail about once in a few hundred thousand runs, more often on
  a busy PC (DERIVED). That is no fault of the lock. A word in its comment would save the next reader a day.
- **It cannot be what failed 13 times.** There 400 ms lay between those who asked. Nothing that I saw comes
  within a factor of 600 of that. Thirteen at one moment, in programs that share no history, is a thing of the whole PC: a
  healthy run at that moment would have shown hands that *asked* in another order than they began, and were
  served as they asked (ARGUED).
- **I did not see it either.** The second form, 36 at once beside the disk writers: 216 runs warm and 900 runs
  from fresh copies that Windows did not hold in memory: 0. Held still from outside for 0.7 seconds at 216
  moments: 0. **The cause of the 13 stays unknown.**
- **Is that enough to merge on? Yes.** Not because of the 9,600, but because of what a break would do. By (a) no
  step is lost and no person's setting falls to it. A break that came again and again would show as
  starving, and that was looked for by itself: 0 of 200, and point 7. No trace is owed first. It would be cheap to
  let the test print both orders and the times when it fails, so that the next one explains itself.

**(c) Does the new line change a release program?** No.

- The workspace has resolver 3, which keeps what only tests ask for out of other builds. `cargo tree` without tests
  shows no `Win32_System_Threading` for `strehl-edit`, with tests it does (MEASURED).
- `Cargo.lock` does not change, and holds windows-sys 0.61.2 already. `--locked` passes.
- **MEASURED on the bytes** (`bytes6.py`): the three programs of both trees have the same lengths, and differ in
  73, 33 and 77 bytes: the time of the link, its id, the commit's name, and up to five line numbers in the words
  of a panic, each 4 higher.

**(d)** Confirmed: point 7.

## 9. The programs

For the merge: `strehl 0.1.0-alpha.6 (a188c6613d66)`, from the clean worktree, in `R/bin5/460cbf1a9/`. Hold the merge to
`crates` = `56600d9808b01c82fc9e2dc208c632865149e249`.

| Program | Bytes | SHA-256 |
| --- | --- | --- |
| `strehl.exe` | 38,142,464 | `f8a038e73580cbdc588c77c86c8bcb28b9bc9cf8ab151d16a5e7e528ce33ad42` |
| `strehl-history.exe` | 3,425,280 | `4e1f5a205bce2b82e1aafcf6362946cfcf176e31fcd54dd30b3a9cc028da1d3d` |
| `strehl-ui.exe` | 75,253,248 | `71d7d6100f48c213e548c83f571ad79a08b9caa58d74dc073d9e6522ad029261` |

Those of the first tree, with which points 1 to 7 were run, are in `R/bin5/head/` (3c161b817256, 593ba2d8e549,
8e31daea1a90).

## What bars switching on now

1. Lines 6 and 7 of the trial, on a quiet PC.
2. The owner's own acts at the desktop.
3. F13, one sentence on the page. F14 may come with it.

## Not verified

The installed program's own files. Times. A photograph of the owner's: everything here is made, but for the
kept window. The cause of the 13 of 200. The lock on another system than Windows.

*A slip of my own:* one probe fell over and left a `strehl-history.exe` of mine suspended. I had not noted
its id, so I have not stopped it. It holds one file in my scratch and nothing else.

## Two numbers, round five

- Lines written by hand for this round: 581 in 18 probes, and the small scripts that start them. Bench calls: `layer`
  and `undo`.
- Time to the first result that could be repeated: about 70 minutes, of which an hour was the quiet flag.

# Round six (43c943667, merged with main 13036c7eb)

**MAY MERGE, the switch still off.** F13 and F14 are closed, and no new fault was found. Owed before the switch may
go on: lines 6 and 7 of the trial on a quiet PC, and the owner's own acts at the desktop. Nothing else.

`R` is `G:/strehl-work/tb-review-history-on`. "Main" below is the three programs of a188c6613. No photograph of the
owner's was used, and nothing was timed.

| My merge | Tree id | `crates` | `third-party` |
| --- | --- | --- | --- |
| 9deea64dc | `b8e54b62d706c8043cd227ea4dc8c07d225c5100` | **`0af33ca8959820427c3224b2a4fe0977efee8d5d`** | `799b7b6d08d752226c0a95e80ad2c1e94d25426b` |

The merge is clean. In `crates` the round changes one product file, `history-spare.rs`, and three files of tests
(VERIFIED).

## 1. F13, the page of `layer`: every clause is true

| The page | Held against |
| --- | --- |
| after the curve no pixel beside it, with Relief too | round five: 0 px, Relief on and off (MEASURED) |
| before the curve none, unless Relief is on | round five: 0 px in PNG and TIFF; with Glints 0 px (MEASURED). Glints take their level from the photograph's own samples (VERIFIED) |
| the whole subject changes a little, mostly close to it | 1,262,711 px, half of them by less than 31 of 65,535 (MEASURED) |
| up to 10 of 255 beside one over the edge | 2,697 of 65,535, which is 10.5 (MEASURED) |
| under 1 of 255 from about 100 px on | the farthest px that changes by 1 or more lies 101 px away (MEASURED) |
| pure black ground stays black | 0 px (MEASURED) |
| as if it were in the photograph | the same light put into the photograph gives the same picture to 1 of 65,535 (MEASURED) |

Two things are not on the page. Neither bars anything.

- The numbers were taken with Relief at 0.8. "with Relief at 0.8" would say so in four words.
- A file that is made smaller, sharpened, or packed as JPEG or AVIF mixes neighbours besides. The README says it. A
  person who compares two exported files would want half a sentence here: up to 3 of 255 in an AVIF, far from the
  layer as well (MEASURED in round five).

## 2. F14: closed

`shut5.py`, the 49 cases of round five, with these programs (MEASURED). Of the ten cases with only a piece of line 0,
zeros or blank lines, **nine are told now**: at the first look, and for good in the history begun next. Before it was one.
The tenth has no second file and no kept pixels: a beginning broken off, rightly silent. The other three "to see" are
those of round five, and no fault: a hold whose last sign is missing was never answered (two), and two files that I made to
contradict each other.

`shut4.py`: 57 cases, 0 to see, as before. `History::open` is asked before any lock is held, so the new line cannot
wait for itself (VERIFIED).

**The words where the second copy is away** ("is gone, or was cut off as it began: its file has no whole line, and
the second copy is away"): true in both cases, and calm enough. The end is less even: "Its steps and versions
are not here any more, and nothing that you held is held: hold it again" speaks as if there had been some. Where a first
step was cut off there were none. It is not false for the one who reads "or", and it asks for nothing
harmful. If the sentence is touched again: "If it had steps, versions or holds, they are not here any more". Not owed.

## 3. The order test explains itself

With a lock that asks again and again in the place of the row, it failed and printed both orders and each event
with its time (MEASURED). The comment names the hole, and how to tell it from a broken row. 100 runs with
nothing taken out: 0 failed.

One thing for whoever reads such a print: "number 2 asks" gives the order of asking, not whose hand it was.

## 4. What was taken out

One program, each removal by itself (MEASURED). With nothing taken out all pass.

| Taken out | Seen by |
| --- | --- |
| the box one pixel narrower | `a_layer_is_left_out_of_the_last_pixel_that_a_key_reads`, "left: mended" |
| the word for files without a whole line | `files_without_a_whole_line_are_a_history_that_is_gone` |
| "or was cut off as it began" | the same |
| the silence after a refused first step | `a_photograph_that_lost_nothing_is_never_told_that_its_history_is_gone` |
| the row of the lock | `hands_that_write_at_once_take_turns` |

**5 of 5 seen.**

## 5. Off is main

| Compared, switch off | Result (MEASURED) |
| --- | --- |
| `strehl.exe`, the bytes | the same but for 153: the commit's name, the time and id of the link, one folder's name |
| `strehl develop` | 108 of 108 pairs alike, 72 files among them |
| `strehl-history`, 26 questions and the 11 lines written | alike but for the times in the lines |
| 15 damaged histories: report, settings, a step, a shutting out, all files | alike in all 15 |
| the 12 new cases (`offpiece6.py`: four kinds of piece, second copy away, the same, empty) | alike in all 12. With the switch on all 12 differ, as they should |
| the desktop, 32 commands, every export, the preview | alike |
| the bench on a made picture: every line said, every file | alike but for times and names made from times |

`strehl-history.exe` and `strehl-ui.exe` have the same lengths as main's, but their code has moved, so for these two
the rows above are the proof and not the bytes.

## 6. Suites

`strehl-edit`: 485 passed, 5 ignored. `test-history.py` without programs: 77 run, 73 skipped. `test-history-file.py` with
its program: 8 run, one skipped. The merged head's own `with-a-program.py`, with these programs:
**12 of 12 sets well** (101 in `test-bench-withstack.py`, for main has one more; one skipped in each of two sets). `strehl-cli` and `strehl-ui` have no change of their own and were built, not tested, again.

## 7. The programs

`strehl 0.1.0-alpha.6 (9deea64dc2cc)`, from a clean worktree, in `R/bin6/`.

| Program | Bytes | SHA-256 |
| --- | --- | --- |
| `strehl.exe` | 38,142,464 | `601092e1eed195f9ac1cd256f62a808aaa96f13741d186a36b8c9772fb34234a` |
| `strehl-history.exe` | 3,425,280 | `843d072783bd8ae1a5401dc53ccbf2a3e75aa542ce241b69d0689389c3d64ee7` |
| `strehl-ui.exe` | 75,253,248 | `661efad7959c14dafb45cf20b3dcd21cff1da38bdb41633091ae235d369f4a1f` |

## Not verified

The new notice in the desktop's window (it takes the words from the same
function: VERIFIED). A power cut that really happens: the files were laid as it would leave them. The lock on
another system than Windows. Times.

*A slip of my own instrument:* `cli.py` said "the lines alike: False". It compares the times too, and passed in round
five because both ran in the same second. Read line by line they are alike.

## Two numbers, round six

- Lines written by hand for this round: about 95, in two probes, one patch and four starting scripts. Bench calls: none
  of my own.
- Time to the first result that could be repeated: about 40 minutes, nearly all of it the build.
