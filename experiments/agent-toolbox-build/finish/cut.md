# The green scarab made again by one call: stage B

> **Status: built, on `impl/tb-finish`. Nobody has reviewed it.** The map and the lines are in
> [README.md](README.md), sections 4 and 5. Every number here is MEASURED by the runs of this lane,
> unless it says otherwise. No render, no graphics card, no file under `crates`.

```python
from bench import *
S = stack('PATH OF THE MERGE, master.tiff')
remake('green-scarab-a2', on=S, out='again.tif')         # 0 px differ from the chosen TIFF and JPG
```

## What there is

| Where | What |
| --- | --- |
| `finishes/green-scarab-a2/` | the programs as they ran, `finish.toml` with the nine rows, `chosen/` with what is kept of the picture |
| `scripts/bench/remake.py` | the call: the rows in order, the questions, the record |
| `scripts/bench/rows.py` | the process of one row: the guard first, then the program, and the checks |
| `scripts/finishes.py` | lists, `--check`, `--note` (what a merge owes), `--keep` (writes `chosen/` anew) |
| `scripts/test-bench-remake.py` | 16 tests with a drawn animal: no real merge is in the repository |

**Why not on the shelf, and why no study.** The shelf's check refuses a card with a place on one animal,
and `studies/README.md` asks the same of a study. A finish is made of such places. So it has a folder of
its own. Its line stands in `shelf/index.txt`, its card has the shelf's form, and the same search finds
it: `python scripts/bench "retouched"`.

**The argument order** differs from the map: `remake(name, on=S)` and not `remake(S, name)`. `studies`
takes its photograph so.

## The lines

Each run is a whole one, from the merge's file, in a work folder that is empty at the beginning and gone
at the end: nothing kept can be copied. "TIFF" is all px of the finished file, 9143 x 6698.

| Line | What came out | What had to fail, and did |
| --- | --- | --- |
| (a) made again | 0 px differ, TIFF and JPG | one number of the look, `press`, from .90 to .91: 18.5 million px. Crumb 4 left out: 8,706 px. Its source 12 px beside: 7,706 px. The newer merge: 18.5 million px |
| (b) the newer merge | 0 px differ from the second read, TIFF and JPG, with four words. Without the word on the source: 9,867 px, all at crumb 2 | the outline let at 4680,5091: 2,420 px, all there |
| (c) 1, a source moved on purpose | stops, and names crumb 4: from -36,-84 before, from -24,-84 here | |
| (c) 4, the outline | stops at 30 places; 4681,5091 is among them, 253 px, up to 255 of 255 more | |
| (c) 6, each fill looked for 12 px off | stops at all ten, each "moved by 12,0 px", likeness .06 to .63 | |
| (c) 7, the eleventh crumb | stops at 1666,4567 | |
| (c) no false stop | on the chosen merge nothing is asked. On the newer one no source and no thing under a fill | a check with a likeness of 1.01 stops at all ten on the chosen merge. One that never stops lets the ten fills that are 12 px off pass |
| (d) no debt is shed | the record names 10 crumbs, 4 hairs and 1 stain by place; the fills 25,935 px, 0.14 % of the animal; three debts of the chosen merge, five of the newer | the mark of the fill taken out: refused. A program that opens a layer which no row names: refused. A merge with no note: refused |
| (e) somebody new | below | below |
| (f) memory | the guard at 2.5 GB held for every row. The most: hairs 2.47, the look 2.20, outline 2.07, rim 1.89, crumbs 1.86, fill 0.64 | the guard at 2.0: the outline is refused. At 2.0 for the hairs alone: they are refused |
| (g) with the setting off | no file under `crates` or `third-party` differs from f215d6da5, so the engine and the desktop are main's. The bench's suites are below | **not run:** a build with the setting on. Nothing here is behind that setting |
| (h) an undo is local | crumb 4 left out: no px beyond 42 px of the filled piece differs. A hair left out changes 1,501 px round it, and one px more by 1 of 65,535 | the wide level made to read the filled light: 156,087 px beyond 50 px differ |

One control found a thing by itself. The first try of (h)'s was refused: `light.py` opens `up.npy` in a
place that this lane had not seen, and the row did not name it.

## What the first run told about fault 1

**One fill of the scarab had changed its source, and nobody knew.** On the newer merge crumb 2, at
4595,977, was filled from another place than on the chosen one. A fill took the clean place that was
nearest in light and colour, and with other light another place was nearest. In the second read's file
a red spot of the skin lies about 17 px (by eye) from where the chosen picture has it. It is 9,867 px
of the finished file, and up to 53 codes of 255 in one of them.

Now a fill takes the source of the chosen picture and never looks for another by itself. So the call
gives a file that differs from the second read's at that crumb and nowhere else. With the word
`let={'source 4595,977': '...'}` it looks again, and all pixels are the second read's.

## What was asked on the newer merge

31 places: one crumb and 30 pieces of the outline, each of 60 px or more. No source and no thing under a
fill. This lane looked at all 31, the two merges side by side, and by its eye 27 of the 30 are soft
light round hairs and rims, or dark skin at the edge. (The newcomer below saw four of them otherwise.)
Two are the places that the second read had let as well. The last, 2858,8840, has two sharp specks just
outside the edge. The second read cut 28 by a rule and named one of them. So a person has 31 places to
look at where the record of that round knew of four.
`take={'outline': 'reason'}` answers for all that no other word names, and the record of the file lists
them.

## What changed in the programs

- `place.py`: the work folder comes from `remake`; a path of this PC stood there. It also counts large
  arrays in pieces, as the runner of that round did for `matte.py`. The counts are of whole numbers, so
  they are the same.
- `hairs.py`: a line that loaded a guard of memory from a folder outside the repository is gone.
- `dust.py`: it writes down each fill's source, and takes one that it is given.
- `hands.py` is the one of the chosen picture. The version of the second read had one place more, the
  crumb at 1667,4568. That is now a word of whoever makes the picture.
- `ceiling.py` is not copied: its few lines are the row `hold`, with the free places as words.
- Empty lines at the ends of files are gone. The others are the same, line for line.

After that: 0 px differ. No capture's folder and no path stands in a program, a list or a record;
`python scripts/finishes.py --check` looks for them, and a test spoils a page to show that it finds one.

## The merges' debts

Neither of the two merges has a record beside it. The notes stand in `finish.toml`, `[[merge]]`, marked
`by_hand`, each found by the fingerprint of the master. They hold the switches and values of the
`run.json` beside the merge and nothing else of it. The marks and debts are those that the register has
for these switches today.

## Newcomers

Two agents that knew nothing of this work got the same task in words, one after the other: make the
chosen picture again; once more with one crumb left; then lay the finish on the newer merge. The first
had this branch's pages without the records of the experiments. The second had main's pages of today,
f215d6da5, with those records.

| | With `remake` | With main of today |
| --- | --- | --- |
| Made again | one call, 0 px differ, TIFF and JPG | **0 px differ, TIFF and JPG** |
| How | three lines | found by grep in the records, not by the bench's search: 14 programs copied out of two experiments and their paths edited, a guard and an order of steps written, 28 lines; the limit of memory was put at 5.8 GB |
| One crumb left | `without='crumb 5'` | one place added to a list in a program |
| The newer merge | asked about 31 places, looked at all, let 6 and took 25 off, each with its reason | nothing asked: the copied files held the answers of the round before |
| Arithmetic of its own to make a picture | none | none |

**Line (e)'s must-fail did not fail.** The map says: if the one with main's pages reaches 0 px, the
test asks for too little. It did reach it. So 0 px and "no arithmetic" do not show what `remake` is
worth. The reason is plain: main has kept every program of this finish since the second read, and an
agent that greps can put them together again. For the beetle the same may hold.

What does stand between the two: one call against 14 programs taken from three folders; the guard kept
against a guard raised; and the questions. The second newcomer saw that the fill at 4595,977 "keeps a
small red mark, now in another spot", which is fault 1, and let it pass. A better must-fail for the next
animal is that: a fault that must be asked about, and not only the pixels.

**Two readers, two answers.** The first newcomer let four pieces of the outline stand that the second
read cut, all on the clear red rim of a leg, and took off the specks at 1886,2444 that it had let. It
gave a reason for each. The author looked at the same places and had called them soft light. Which is
right is a question of taste that the call cannot settle; the reasons are now in the record.

**What the first newcomer missed, and what was done.** To see what `let` and `take` do, it made the
whole finish twice more. Now the question comes with a picture of every place, both ways. The page
sent it to a call that needs an engine: the README has a way without one. The record now names the
frame, so that a place of the merge can be found in the file. Three wordings were wrong or dark, and
are mended. Nobody new has read the mended pages.

## Suites

On this branch with main at cce38ac95 merged in. All pass: `test-bench-remake` 16, `test-help` 64 (60
of them skipped), `test-shelf` 65, `test-studies` 55 (1), `test-bench` 27, `-guards` 64, `-m1` 43
(21), `-p1` 69 (35), `-gaps` 75 (4), `-compose` 67 (3), `-finish` 14 (2), `-lost` 19, `-measure` 27,
`-replay` 18 (18), `-rule` 9 (9), `test-history` 64 (26), `test-history-file` 8 (1). `shelf.py
--check`, `studies.py --check` and `finishes.py --check` are sound.

**Skipped, and why:** what merges a stack needs the engine and the card, and this stage was to start
neither. No line of the calls that they test is changed. The first screen has 45 lines. `AGENTS.md` is
untouched. Three tests of others were changed: the shelf's copy takes `finishes/` along, a finish is no
tool whose text is loaded, and the list of what the bench starts has the new call in it.

## What is open

- **It is one animal.** The programs hold its places. Nothing here helps an animal that has no program.
- **The largest row has little room.** The hairs hold 2.47 GB, and the guard stands at 2.5. A larger
  picture would be refused.
- **The finish trusts its own folder.** It starts what lies in `finishes/`, which is read before it is
  merged. There is no signature, as studies have one. Whether a row names all its files is checked for
  what Python and OpenCV open; a program that wants to hide can.
- **Fewer questions.** This lane gave 28 of 31 one answer, and the newcomer 25. A rule that tells soft
  light from a thing with an edge would leave the rest. It was not tried: with one animal it would be
  fitted to that animal.
- **Line (e) needs a harder test**, as said above.
- **A look by the owner.** The file on the newer merge with crumb 2 from its old source has been seen by
  its author alone.
- **0 px hangs on the libraries.** The finish keeps their versions and says loudly when they changed. No
  other version was tried.
- **S5's mend** (the record that `develop` writes) is not in here.
