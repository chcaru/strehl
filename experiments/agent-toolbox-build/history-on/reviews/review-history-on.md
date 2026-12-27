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
