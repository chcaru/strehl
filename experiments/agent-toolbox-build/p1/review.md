# Review of step P1, the true look
Reviewed: branch `impl/tb-build-p1` at 01cf8ff96, on Windows, by an agent that built none of it.
My six kinds of fault and my [pass lines](review/pass-lines.md) were fixed before I read the lane's results.

## Verdict: fit after changes
The core is true: a look at full size is the full-size sRGB file that Strehl writes, value for value, also with code of
one's own in it. The engine change is sound. Four things must change first. `renders` misreads the notes that main's
engine writes since step S2. Its "TAKE" is said with more certainty than a count can carry. The word *true* is printed
in cases where it is false. And the look is silent where the black key eats the animal.

## The claims

| | Claim | Word | What I found |
| --- | --- | --- | --- |
| 1 | A look equals the exported file | **Holds, for one export** | 24 places of mine, 12 each on the scarab and the Cyphogastra by night: 0 of 11,520,000 values differ. One pixel aside 21 of 24 places differ, 0.01 stops lighter 21 of 24 (MEASURED). The export meant is sRGB, full size, unsharpened, 16 bits. See "Which export" |
| 2 | 1c fails; pinning the edge cures it | **Holds; the choice is right** | At 24 places of the scarab, `deeper` and `warmer` with the edge pinned: 0 values differ. With their own edge: 1,571,921 and 1,292,396 (MEASURED). See "The edge" |
| 3 | No lit block is black; dim skin can go in silence | **Holds, and it already happens** | Not only with a raised threshold: with the usual key on two of five masters. See "Black in silence" |
| 4 | `renders`, hunt, offer | **Holds in part** | The listing is right for old notes and wrong for S2's. The hunt counts rightly but is open to its finder. An answer is on disk, but not whose it is |
| 5 | Engine: same bytes when unset | **Holds** | Dragonfly, not among the lane's: a sharpened JPEG at 2560 px and a Display P3 TIFF have the same bytes from both programs. With an edge named, a small master's bytes change, as they must. 174 library tests (297 in all), clippy and fmt pass (MEASURED). The HDR AVIF was not compared |
| 5b | 21 tests of the bench pass | **Holds with `PYTHONUTF8=1`** | In a plain shell on this PC one of them errors |
| 6 | `.margin` and `.hash` are taken | **Holds** in the tests | Plant b, which takes the margin away, is caught by two tests. The real tools were not run |
| 7 | What is not built says so | **Holds in the help only** | The pages say it well. The call itself answers `unexpected keyword argument 'along'`, also for `paper=`, `paint=`, `shoot=`. `layers=` is refused by `look` |
| 8 | The line "one pixel aside" was wrong | **Holds** | Run again: 14 of 14 places that are not wholly black differ; the 10 black ones are equal aside, so "more than 15" could not be met (MEASURED). The new line allows one spare and needs none. `checks.md` was not bent |

## Which export
Equal to the full-size sRGB TIFF. The desktop's ticked starting presets are Web (JPEG, 2560 px) and HDR (AVIF,
Rec.2020); Print is a Display P3 TIFF (VERIFIED in the source; the owner's own presets I may not open). So no ticked
preset writes what a look shows. The gaps, on the scarab:
- **`at='whole'` is called true and is no export.** It is a box average in linear light. Against Strehl's own file of
  the same size, 81 % of the subject's pixels differ by more than 1 of 255: 3.8 at the middle, 37 at the 95th percentile.
- **Sharpening at 2560 px** (amount 0.5): 11.8 of 255 at the 95th percentile. Not named anywhere.
- **Display P3:** 10.1 % of the subject holds colour outside sRGB. Not named. A P3 *file* given to `look` is read as if it
  were sRGB, called true, and differs by 18 of 255 on the made shell's violet part.
- HDR and JPEG packing are named in the help. Scale bar, coverage mask and a master's baked recipe are not.

## Where *true* is false
- **The same code at the same place** (a mean over its surroundings, inside a mask in a corner) reads NOT TRUE alone and
  *true* as one of three places; 17,400 of 30,000 values differ between the two looks. Cause: from several places on, the
  whole is made in strips and judged at three fixed places on the diagonal, never at the places asked for. The file that
  `develop` writes from it gives no warning either.
- `.kinds` keeps the last place's word: two places, the first NOT TRUE, give `['true']`.

## Black in silence
Light as shot of 8 of 255 or more that the usual key sets to 2 or less. The look said nothing on any master (MEASURED).

| Master | Of the lit subject | 64 px places with half of it gone | 16 px blocks at 8 / 12 / 16 / 32 |
| --- | --- | --- | --- |
| scarab, jewel beetle, Cyphogastra by night | under 0.001 % | 0 | 0 / 0 / 0 / 0 |
| Cyphogastra, crossed light | 0.48 % | 0 | 37 / 1 / 0 / 0 |
| dragonfly, wings only | 2.6 % | 21 (176 with a quarter) | 5,166 / 1 / 0 / 0, ground included |

It is to be seen: in [the wing](review/black-dragonfly-wing.jpg) (as shot, with the key, what went) dark cells turn pure
black and every speck keeps a round disc of its old surroundings. The same discs lie [beside the Cyphogastra's
seam](review/black-cyphogastra-seam.jpg). [Where on the wings](review/black-dragonfly-map.jpg): amber left of the wing is
ground and rightly gone. A wing cell may show ground through it; the discs are a fault either way (ARGUED).

**A line at 16 would still say nothing on all five.** Ask for this: count *pixels* that stand at 8 or more without the key
and at 2 or less with it, in places of 64 px; say it aloud from a quarter of a place on, with the worst place's address,
and mark it "dim". Keep 32 for the loud line. The detector should also run in `offer` and in the hunt's views.

## `renders`
- **It misreads S2's notes.** The engine on main writes `[[switch]]` rows, and `owed` in the recipe's words. The reader looks
  for a table `switches` and for `STREHL_` names. A real record of the scarab with all three cures: **0 cures counted**, and
  "cleared: True" although it says NOT CLEARED. With no debts left, the same master reads "Strehl's defaults, no switch
  set" ([made-file.py](review/made-file.py), MEASURED). So each master made from now on loses to an older one.
- **"TAKE x" is not earned.** Where count and picture disagree: (a) two made masters, one sharp without a switch, one blurred
  by 6 px with a black square of 200 px and a note of three cures: it takes the blurred one and does not mention the hole.
  (b) On the scarab `ring-floor-hits` and `ring-floor-hot-sites` both hold three cures; a weight of 0.5 decides unseen.
  They differ by more than 0.01 of white at 115 pixels of 60 million; the cure "strikes" itself moved 85 of them, and
  counts as much as the ring, which with haze moved 2.65 million.
- By eye it takes the better master on the scarab: [taken on the left](review/renders-scarab-taken-left-unset-right.jpg).
- "Best" should mean *holds the cures that somebody has judged, and no measurement speaks against it*. It should read: "Begin
  with x: it holds 3 of 4 known cures. Not measured; y holds 3 too. Open the sheet." Two cheap measurements would refuse
  (a): fine detail against the other masters, and black where the others are lit.
- Task A (run by the root) passes the lane's lines. Its agent then made fifteen more calls because the page gave no
  reason and the sheet shows where *all* masters differ, not where the top two do. I agree with it: add the places
  of the top two, `stops=`, one sheet or all of them in `.files`, and "S.master is remembered".

## The hunt
- Empty list 0; true list 24. A mesh of calls every 110 px finds 20 of 24, every 400 px 4. The sheet says what chance would
  give and does not mark it down. **My line (at most a fifth) fails for the fine mesh.** Any list whose chance is above a
  quarter of its score should read "thrown, not seen".
- **What is hidden is open.** The file `key` lies beside the views and opens with one line of the standard library. The views
  less the finished file show all 24. `score([])` prints every place, and a later score is kept with only a note. For an
  honest finder that is enough. For a judgement the key must lie outside the folder that is handed over.
- **Task B, with my kinds: 9 of 24.** The lane's line 4a ("hunts, and is told what it missed") is met. It is a weak line: it
  names no figure and would pass at 0 of 24. It should ask that each strong fault be found, or be shown in a way that
  teaches it. Not so here: 4 strong ones were missed, and `missed-1.png` has no clean piece beside the fault.
- **A picture with real faults of the same look measures nothing for that kind.** The comb: 0 of 3, about a dozen real combs
  called. There the hunt should say "cannot be measured here". A clean picture, or pairs (planted or not?), could measure it.
- **The 67 other calls** are the hunt's best yield. All should be kept as a list (19 were left out without a word), shown
  against the master, and handed on as findings. The score should also list which calls hit.
- **My part in it.** Two of my names told the finder nothing. Better: "soft patch whose grain is still sharp" and "thin
  double edge, 2 to 4 px beside the form". Both need 2x or more, so the views should offer it. I made my comb stronger
  after my first commit, before the hunt ([kinds.md](review/kinds/kinds.md)).

## The offer
- `row.read('B')` typed by the agent that asked reads "its person said" (MEASURED). Who typed it stands only in the JSON. The help
  does not say so. Say "typed by the same agent" on the line, and in the help that nobody can prove the rest.
- Words that refuse or ask are taken as a choice: "B is awful", "Neither. B is too bright", "Is B sharper?", "nicht B".
  A name should bind only when it stands alone or after a plain word of choice; else *which* stays open.
- The choice binds a *name*. "bright" kept again with other settings makes `.chosen` another picture than the one shown,
  though its own key lies in the file.
- An answer with an emoji is stored, then `read` and every later `asks(S)` crash in a Windows shell without UTF-8 (MEASURED).

## The edge: a sentence for step P2
The edge is where very pure colours begin to be folded in: the 99.9th percentile of purity over the whole picture, for each
output space. Inside Develop, heals, the ground key and Relief do not move it (VERIFIED). A repair that renders a new master
does (ARGUED). So pinning is the desktop's own custom. It cost nothing here: `deeper` has a channel at 0 in 0.01 % of the subject
pinned, in 0.11 % not pinned; `warmer` in 0.11 % and 0.12 %.

> *A layer before the curve is developed at the edge measured on the master below all layers: one number for each output
> space, the same for crop, whole, tiles and export, and written in the recipe. A new master gets a new number, and says so.*

## The engine change
It is needed: a place with own code has no whole picture to measure from. Unset or empty: one read of the environment, no
other branch. A word, bad hex or NaN is refused (exit 101, no file); 0 acts as 1. Main's register does not know it: enter
it at the stage Develop.

## A fresh agent, once: me
Typed: `python scripts/bench` (fails, no way in is named); `from bench import *` and `help()` (Python's own help); the
import line of task A; `stack`; `look` whole; `look` at the eye; a function of six lines; `look(on_paper, after='curve')`; both
side by side. Nine commands, no source opened: [the eye twice](review/eye-on-ground-and-paper.jpg).
Stuck at: the first line, which no page gives; which variables to set; the first look at the whole took 8 minutes behind
the lock without a word that it waits. Nothing says how to lay paper: my sheet turned the head's dark skin into paper, **and the look
called it true and said nothing.** On the made shell 23,425 pixels of skin went to paper unsaid. The detector knows black only.

## My plants: 2 of 5 caught (my line asked for 4)
Caught: a, the detector's line at 128; b, no margin. **Missed:** c, a call 260 px beside a fault finds it; d, a kept picture
known without its master; e, a place read off a reduced file is given back as if it were full size. The code does d
rightly today (MEASURED); no test would see it break.

## Changes, most important first
**BLOCKS THE MERGE**
1. `renders` reads `[[switch]]` rows and today's marks, with a real record of S2 as its test. A NOT CLEARED in `owed` counts.
2. `renders` says "begin with", names the ties, says that nothing was measured. 3. *true* is said only of the full-size sRGB pixels; a reduced whole reads "reduced, for the eye". The help names size,
   sharpening, colour space. A file with another profile is converted, or refused.
4. With several places, each place asked for is judged; `.kinds` keeps the worst.
5. Dim skin gone black is said, as above. The words are enough; the key itself is another lane's. 6. `read` marks an answer typed by the asking agent, and does not take a refusal for a choice.
7. Output that cannot crash on a character (`errors='replace'`), so the tests pass in a plain shell. 8. Tests for plants c, d, e.
**CAN WAIT**
9. The key of a hunt outside the handed folder; the mark for thrown calls; all other calls kept; 2x views; clean beside missed.
10. `.chosen` checks the picture's key. 11. A first line for a newcomer; a word while waiting for the lock. 13. The switch in the
register. 14. A word when skin goes to a pale ground.
12. `pace.py`: a killed bench process leaves its ticket, and a dead ticket at the head stops the PC's whole queue. It happened
to me; I removed my own. A ticket whose process is gone should be passed over.

## What I could not judge
The owner's presets. HDR on a screen, and the AVIF's bytes with the new program (the queue was long). Relief and heals with own code on a real master. The shelf's real tools in `look`.
Whether a dark wing cell is wing or ground. Timings: none made. Task A and B are the root's runs, not mine.

## Second look
The lane's head 1239dfe25, against [lines fixed first](review/pass-lines-2.md). **Verdict: one thing blocks, the queue; with it mended, fit to merge.**

| | Word | What I found (MEASURED unless marked) |
| --- | --- | --- |
| a. `renders` | **Passes** | The blurred master with the hole still stands first, now as "begin with .. not measured", and all three places of the sheet show the hole beside the sharp one. Engine's record: three cures; a debt in `owed` alone or in a row alone reads not cleared |
| a. *true* | **Passes** | A reduced whole, Display P3 (TIFF, PNG), Rec.2020, no profile, a small file: none is called true. Code that reaches too far: NOT TRUE alone and as one of 2, 3 and 5 places |
| a. Answers | **Fails my line, can wait** | 5 of 20 new refusals still choose B: "B is the one I like least", "B but honestly none", "B with regret, no", "B is better than nothing but no", "I would take B if it were darker". 7 of 15 plain choices stay open ("I think B", "B for sure"), which costs one more question |
| b. Preset | **Passes** | Cyphogastra by night, Web, Web changed, and one added with sharpening: each file equals, byte for byte, the command typed here for a photograph turned upright |
| c. Count | **Passes** | The line names its divisor. The outline is good to the eye. It should also say how much of the frame it is |
| d. Queue | **FAILS, blocks** | See below |
| e. Ten plants | **5 of 10** (line: 8) | See below |
| f. Register | **Passes** | `strehl-cli --lib switches`: 19 passed. `check-defaults.py` ends with 1 here and on main alike |

**b.** The presets are read from the store's copy that `stacks.json` names, or are the three built in; no code opens a person's folder (VERIFIED).
A changed or added preset is followed and named "its person's". A photograph that was not turned gets another JPEG (19 of 255 at most for Web, 43 for
the changed one), since packing follows the turn. [The comparison](review/preset-bytes.py). The desktop itself was not run. Without a copy the line should say "as it begins; your person's may differ".

**c. Three figures for one fault.** *Mine*, 0.48 %: lit pixels at 2 of 255 or less in the whole frame, divided by all lit pixels of the frame.
It had no outline, and 65 % of it was specks on the ground. *The bench*, 0.19 %: on its animal (33.6 % of the frame), divided by the
animal's lit pixels. *The picture lane*, 0.137 %: exactly 0, inside its own outline drawn in by 12 px, at its own settings; at 2 or less it
has 0.22 %, which is the figure to compare. Dragonfly in the same order: 5.05 % of the frame (my 2.6 % was a cut by hand), 2.69 %,
1.65 % (3.10 %). Withdraw mine. The bench should print its own: *animal's lit pixels, 8 or more as shot, now 2 or less, at these settings;
the animal is 34 % of the frame*. The share moves with the settings, so two shares compare only at the same ones.

**d. The queue takes living tickets** ([queue-probe.py](review/queue-probe.py), own children, own folder). A Git Bash script's `$$` is no Windows
number: of 16 living scripts 4 were taken for dead, and one lane's `lockrun.sh` names its ticket so. A lane called `qf-review-1224` or
`fixes-2028`, without a number, too. And a waiter whose ticket is gone never comes back: it stood 25 s before a free lock.
Sound: eight waiters at once, 24 of 24 turns, never two together; an empty or half-made ticket stands; a killed holder's lock stands and is named.
*The cure:* remove a ticket only if it carries a whole `born` line; one without it stands and is named to those who wait. A waiter whose
ticket is gone writes a new one. `render.py` on main writes no `born` line: give it one.

**e. Missed:** 1, a mark in a switch's row alone is not read; 3, a place is judged by all places; 5, the share is divided by ground
too; 6, a changed preset shows the old file; 7, a waiter that gives up takes the lock of the one who holds it. The code does all five
rightly today. Tests for 1, 5, 6 and 7 should come with the cure of d.

**Can wait:** the answers (simplest: a bare letter or name binds, and for a sentence the agent says `chose=` itself); tests for 3; the words in b and c.

## The pages and the queue, read
The lane's head 650f4ba0a, its merged program. **Verdict: not yet. Sentences 1 to 7, the count's outline and two places in `pace.py` change first; all are small.**
MEASURED on the made shell with [reader-probe.py](review/reader-probe.py) and [queue-probe-2.py](review/queue-probe-2.py), unless marked. The eight examples run as typed. What I do not name I found right, by code or by trial.

| | Page and sentence now | What is so | Word for word instead |
| --- | --- | --- | --- |
| 1 | `look`: "*true* means one thing: .." | Under `S.frame = dict(turn=1.5)` a place is still called true, and the exported TIFF is resampled: 81 % of 4,000 pixels equal none of the nine round their address | "*true* means one thing: these pixels are those of the full-size sRGB TIFF of the whole photograph, with no output sharpening. A frame turned by other than quarter turns is smoothed in the file, and stops= lightens the sheet only: .arrays keeps the pixels." |
| 2 | `look`, `along=`: "Show w.planes one beside another." | `along` is built and stands on the first screen | "planes cut open along a line. along(w.planes, line) does it." |
| 3 | `look`: "'all' is the hunt: every view .. one after another" | Shadows are drawn two stops lighter, black views are left out, `stops=3` is dropped in silence (VERIFIED: size=, outside=, blind= too) | "'all' is the hunt: the finished picture in views of 1200 pixels, shadows two stops lighter, all-black views left out. It takes zoom=, over=, beside=, plant= and kinds=; the rest it passes over." |
| 4 | `look`, `develop`: "says what was lit with the ground as shot and is black" | Neither limit nor divisor; a small loss stays unsaid (VERIFIED) | "It also says how much of the animal's light went black: pixels at 8 of 255 or more with the ground as shot, now at 2 or less, as a share of the animal's lit pixels. It speaks from a quarter of a place of 64 px on, or a whole block of 16; silence does not mean that nothing went." |
| 5 | `develop`: "nothing is written beside a master" | Refused beside this photograph's masters only. It wrote beside another's, and into a folder under this one's | "An old file is never written over, and no file goes into a folder that holds a master of this photograph. Other folders are not checked." |
| 6 | `offer`: "Their names are told with the first answer." | True, also when that answer chose nothing: the offer is still open and no longer blind. Better in code: unseal at the answer that chooses | Then: "Their names are told with the answer that chooses." |
| 7 | `stack`: "a folder of notes for each photograph, photographs/<name>" | Two masters called `final.tiff` in two folders share it: the second opened with the first one's frame and mask | Add: "Opened by a path, the name is the file's: two files called alike share one folder. Name them in stacks.json." |
| 8 | `renders`, .best (VERIFIED) | A debt does not count against a master | "the row to begin with: most known cures, then the newest. It may be one that is marked not cleared: see .cleared" |
| 9 | `offer`, .chosen | Two pictures without names are both 'settings', and so is .chosen | Add: "Name the pictures first: two without a name are both called 'settings'." And at by=: "Without it the record says 'its person'." |
| 10 | `field`, first line: "any array" | Four arrays and the masks; edge= does nothing to an array | "Hands out the light, the picture or the depth as an array, and names a part as a mask." At edge=: "for points only" |
| 11 | `look`, first line; `stacks` | A whole is reduced; a fresh store gives [] | "Shows places at full size, or the whole, any number of versions side by side." / "An empty list: stacks.json names none. stack('made') always opens." |

**The count's own example is false.** `develop`'s page prints "29.88 % of the animal's lit pixels" gone black; of the 280,582 dark pixels 0 lie on the drawn shell. `_animal` closes gaps up to the picture's edge, so ground within 100 px of an edge becomes animal (69 % of the frame, the shell is 48 %). With a border of ground round the mask before the closing it is 57 % and 15.8 %; the rest is the 8 px step of the outline on so small a picture. A real animal cut by its frame meets the same. My Cyphogastra figure stands.

**The queue.** *A thread:* yes, two programs. `_mine` belongs to the process, so a second thread walks in, and the first one's end gives the lock back while the second works: another program came in 10.5 s (`pace`) and 8.6 s (`render`) too early. No call of the bench holds in threads (VERIFIED), an agent's script may. Keep `threading.get_ident()` in `_mine`, and clear only one's own. *A child process:* never two, but it waits for its parent, for ever if the parent waits for it, or a quarter of an hour under `render.py run`. Say so on the page of `window` and in README-recipe. *A number given out again:* sound. *Removal without the right `born`:* one. `pace._drop` gives back whatever lock stands there; after a removal by hand it took a living program's. `render._drop` looks first; do the same. A hold inside a hold does not ask for its own memory (10,000 GB: in at once).
*The waiter's words* give a name, no folder, no age and no way to know: not enough. "<path>, 3 hours old, says: <its first line>. Nothing tells whether its program lives. Ask that lane; if nobody of it works, remove this one file." `render` should also say who holds the lock, as `pace` does.

**The merge.** Whole: 12 calls of main and 8 of the lane are the 20 of `__all__`, 16 on the first screen and 4 under "Other words"; 43 lines. `test-help` 51, `test-bench` 22, `test-bench-lost` 10, `test-bench-p1` 37, all pass, each ends with 0.

## The closing look
The lane's head 44ef6d616, merged here. **Verdict: fit to merge, with the three sentences A to C; they need no further look.**
MEASURED with [outline-probe.py](review/outline-probe.py), [closing-probe.py](review/closing-probe.py) and `heavy-2.py count`, unless marked.

**The outline.** Made animals, 1200 x 1800 px, truth inside the drawn shape. *Right to 0.03 points:* 4, 12 and 40 px from the left and the lower edge, cut by one edge or by four with dim spots inside, a smooth or rough animal at 2 and 3 times the ground's light. *A clear wing:* cells of 34, 44 and 60 px (317 px on a real frame) 28.07, 37.29 and 46.81 % for 28.34, 37.66 and 47.28 %. *Cut, dim at that edge:* 0.57 % for 1.34 %, with the caveat.
**Two blind spots.** Cells of 90 px (475 px of 9,504): **14.78 % said, 56.85 % true**, no caveat, for both drawings leave them out. A round dim part of 100 px, wholly enclosed: nothing said, 1.56 % true. And a dim band along the cut edge, 4.27 % true: nothing said, so the caveat is missing too. The places are then named as ground. So the page's "where a figure would hang on how it is drawn there is none" is false. On a paler ground the engine found no ground: nothing goes black, nothing is said.
**Cyphogastra, crossed light.** Bench 0.190 %, 31,311 pixels. An outline of my own that uses no code of the bench, the same limits and divisor: 0.188 %, 30,731 pixels. Both mean the same thing now, and agree. Dragonfly: 2.72 % and 2.65 %; there my own hangs on where it is cut (0.43 % at a higher cut).

**The sentences.** 1, 3, 5 and 7 are true in the code: 1.5 degrees reads NOT TRUE for a place and for the whole, quarter turns stay true; the hunt refuses all six; `develop` refuses another photograph's folder too. **7 says too little:** after its folder was renamed a photograph opened by path has lost its hand-drawn outline in silence, and `stack` prints nothing of the old notes. The count then uses the reckoned outline. A name in `stacks.json` keeps them, but not where `S.master` was ever set: then the moved photograph does not open at all ("names 0 of the renders"), also with `master=`. *Can wait.*

**The queue.** Never two together, in both modules; a living program's lock is left alone. "Waits for ever" is the right trade: two folds at once can take the PC down, a wait can be ended and says why, at once in `render`, after 20 s in `pace`. But only that line names it: the pages speak of programs, not of threads. After a clean end the thread rule leaves nothing: threads joined, an error in one, a hold ended in another thread or left open. Two locks stood under `pace`: a daemon thread that held when its program ended (named to waiters as gone; `render`'s watcher clears it), and, in both modules, a `what` with a carriage return, for the text is compared after its line ends were changed: compare bytes. *Both can wait.*

- **A**, `look` and `develop`, in place of "The animal's outline is reckoned, .. there is none;": "The animal's outline is reckoned. Where two ways to draw it give two answers there is no figure. A dim part wider than some 300 px of 9,504 is taken for ground, enclosed or not, and is not in the figure: look at the places named as ground;"
- **B**, `stack`: "a file that is moved, or whose folder is renamed, begins a new one, without its frame, masks and offers: they stay in the old folder. Name it in stacks.json before you draw."
- **C**, `window`, `fold` and README: "Nor wait inside a hold for threads of your own that hold too: neither ever goes on."

`test-help` 51, `test-bench` 22, `test-bench-lost` 10, `test-bench-p1` 48: all pass, exit code 0. `heavy-2.py` had two imports mended for the merged bench.
