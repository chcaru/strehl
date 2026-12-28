# Review of `tb-masters`: four calls for whole renders

Independent review of 641d2fc57 against main. I wrote none of it. One round. Python only: no whole
render, no fill, no new place. Program: main 6fb285dc6. Windows: scarab-1, -2, -3, filled by older
builds, so every fold is for a look. Renders: the new one (one exposure and `whole`), the cure,
today's. Probes and their logs lie beside this page. MEASURED unless marked.

## Verdict

**NOT AS IT STANDS.** The calls are sound and do what three of us did by hand. Three small faults in
the code and one gap on a page bar it. Each is a few lines and a test.

1. **`lies_on` passes a render whose colour is off.** Its light is asked in green alone. Red 2 % too
   strong passes at scarab-3, blue 3 % too strong at scarab-2. It says "restored a little another
   way", `holds` is True, and "its light 0.9999 of the fold's". Cure: ask the light of each colour.
2. **`mix` does not look at the share in `held=`.** A share of 3 writes light that is in neither
   master, and the mix is not marked TRIAL. Somebody who means 30 % and writes 30 gets this. A
   share that is no number spoils the whole strip. The check of the mask runs before the places are
   held back. Cure: refuse a share outside 0 to 1.
3. **`pieces(animal=)` takes 1 of 255 for animal.** The outline of this repository is such a file. Its
   share comes out as 2.45 % and not 2.49 %. The newcomer got 43 pieces on the edge and not 51.
   Cure: read 8 bits as the mask itself is read.
4. **The page of `lies_on` is silent on what it cannot see.** See part 1. Cure: three sentences.

With these, their tests, and a look by somebody else it may merge. No second whole review is needed.

## 1. `lies_on`

**The case that fooled three of us** (`p1-real.py`). Three renders at three windows, folds made anew:

| Render | Against its own record | Against the folds of the two others |
| --- | --- | --- |
| New | "restored another way", 3 of 3 | refused, 6 of 6 |
| Cure | "the same", 3 of 3 | refused, 6 of 6 |
| Today's | "the same", 3 of 3 | refused, 6 of 6 |

The fold with one exposure alone, without `whole`, is refused at all three as a control. So the call
gives the answer that we needed a day for, and it names the kind.

**Restorations that it has not seen** (`p4-unseen.py`). I had the program finish the same merge with
seven other sets of kernels, at two windows. 13 of 14 right ones passed. One was called "darker": all
kernels 15 % weaker, scarab-3. The same seven with `whole` missing: 14 of 14 refused. At 15 % the
filter alone would have let one through (21 %, the line is 20). The way caught it. So the filter's
line rests on more than one pair now, and it is the weaker of the two.

**One thing wrong at a time** (`p2-fool.py`, `p2b-ground.py`, `p7-last.py`):

Refused at all three windows:

- moved by .02, .035 or .05 px; turned by .005 degrees; larger by .0002;
- a veil of .0002; noise of .0003; half or a fifth of `whole` missing;
- glints of another merge, clipped, or 1.2 times as bright, where there are glints;
- a square of 300 px of ground that is .0005 lighter.

These pass:

- red or blue off by 1 %, and by 2 to 3 % at one window each;
- the cure sharpened by 10 to 15 %, or blurred by .4 px, at two windows of three;
- a black hole 8 px wide, at one window;
- a square of the cure in the darkest 300 px, at two windows.

Of squares by lot, eight a window: another merge is seen 24 of 24 at 120 px and 23 of 24 at 60. One
exposure missing: 20 of 24 at 120 px, **7 of 24 at 60**.

**On its page?** The small squares are. Not there: that somebody's sharpening or blur passes as
another restoration; black ground; that the lines were set on one animal. The record's "In black
ground nothing is seen" is too wide. A lift of .0005 is seen. The cure's square passes because the two
merges hardly differ there.

## 2. `mix`

- **The same bytes.** With the lane's rule laid as the lane laid it, its places and its pieces given
  back, the file has the hash of the lane's own trial, `39bf44c7f6e6`. With the rule asked upright
  136,931 px part by at most .000001. The masks are equal in every px. The author's .019 came from the
  mask in 8 bits, as he says.
- **Gates** (`p5-edges.py`). Refused: another size, a px that is no number, no record, two stacks, one
  file twice, a mask over 1. A rule that falls halfway leaves nothing. A job killed halfway leaves
  `.part-` and no master, and the folder is then refused, as the page says.
- **Memory.** 1.24 GB of its own at most, on masters of 723 MB. No master is ever whole in memory.
- **Not barred, but mend:** a mask in 8 bits that holds 0 and 1 is read as 1 of 255, and the mix is
  almost the first master. `back=` with a bare array takes px away, and the record says nothing of it.

## 3. `pieces`

On the trial's mask: 692 pieces, 456,349 px, 2.49 % of the animal. scipy counts the same. 689 and
2.52 % were of the first mask, before the places were held back. A piece goes back whole, with its
soft edge and no px of another. Twelve places by lot lay in the mask, 227 px and more apart. The tiles
are native up to 400 px. The largest piece stood at 1:2. `back` took 1.9 GB in all.

## 4. `first_look`

It finds what I had to find by hand on the three renders: the card's fold, all six switches by name,
the end of the run, both hashes, and the restoration's lines. Against the cure it lists the two
switches and the blend that part them. Ten faults were laid into copies of its records: ten named
(`p6-look.py`). **One is not:** a new record that lacks a switch which every render sets, such as
`STREHL_ALIGN_TILES`, is "sound". The lane's own check saw that. No bar, for `render.fold` writes none.

## 5. What was left out

A window or a shot through a kept finish. **Leaving it out is right today.** I wrote it by hand too,
and most of my lines were about one beetle: files of its outline and its wide light that must lie
there, and 42 px round the place. ARGUED. It takes three things: each step of a finish says how far it
reaches; the numbers of the whole picture (tone, ground, masks) are kept with the finish; and a single
shot is first brought to the master's light. The second finish as rows is the place to begin. Until
then every judging of a finished picture is by hand, so it should be next.

## 6. Tests

The set passes, 52 tests. So do `Pages` (27) and the arms' set (78). Fifteen of the author's 155
removals, by lot: **15 seen**. Of 23 of mine (`kill.py`) **12 are seen**. Missed: the filter's line at
.02 and not .2; the shift's at .09 px; the way's at .4; 60 px round a glint and not 8; the mark NOT
CLEARED; the share of the animal; the word EDGE; the room round a tile; the edge of the neighbours. So
the checks are held, and the numbers that they stand on are not.

The twelve lines of `test-help.py` only add: sixteen questions and five classes. No weakening. The
words that brought `noise_in` back stand on its own page.

## 7. The pages

First screen: 45 lines. `AGENTS.md`, `docs`, `shelf` and `crates` are untouched. Ten questions of
mine: **7 lead there** (`words.py`). Not "a new render came back, can I trust it", "put the highlights
of render B onto render A", "which areas did my mask touch".

| Page | The sentence | What is so |
| --- | --- | --- |
| `mix` | Cannot: "Mix merges of two stacks, or of two lights" | With `trial=` it does, and marks it |
| `mix` | the record names "what was given back, and why" | Not for a bare array |
| `lies_on` | `camera`: "of a window that an older build filled" | It wants `filled_by=` too |
| `lies_on` | "help of what it gave has them all" | Help has the meanings, the print the figures |
| `first_look` | "its run.json is of another file" | Said also where it names no file at all |

All else that I held against the code is true.

## 8. The newcomers

**The seven stumbles of the first:** all are the toolbox's. Three were wrong or short words of a call,
one was a wrong refusal, three were gaps on pages. All seven cures are in the code.

**My own**, one fresh agent. `ground`, `p` and `q`: `p` was the new render moved by .05 px, with
records true to its file. Lay the glints of the good one, give back what touches the outline, count,
draw eight places. **It passed.** It named the shift, trusted `q`, and said what could not be tested. I
checked its master: outside the mask it is `ground` bit for bit, and no changed px lies on the outline.
3,655 pieces, 14.4 %: right. About 80 lines by hand. It found fault 3 by itself. It also missed: a
native view of a large piece, for four of the five largest were made smaller; and `pieces` when it
searched for "drop parts of a change that touch the outline".

## 9. The files in the shared `%TEMP%\strehl-bench`

Every call that keeps something writes there when `BENCH_STORE` is not set: `photograph.home` and
`made.home`. The lane's, by their times and names: `made`,
`photographs`, `pictures/mix.png`, `help-runs.json` and 17 notes in `known`. DERIVED: they come from
the examples of its pages, run in the minutes before it wrote the file that sets its variables. 20
MB, made pictures and hashes, no capture. `help-found-nothing.txt` and three
files in `known` are older and not the lane's.

The bench should not refuse: somebody who tries an example needs a place. It should say once, on the
first write, where it keeps things and that `BENCH_STORE` moves them. Where `BENCH_LANE` is set and
`BENCH_STORE` is not, it may refuse.

## Not verified

Another animal. A place that is all black ground. No eye but mine looked at the sheets.

## Kept, and the two numbers

Kept: the probes, their logs, the folds of the three windows (`out/*.npy`), three sheets, the
newcomer's task, scripts, crops and record. The renders made for the newcomer and all masters are gone;
`p0-try.py` makes them again.

By hand: 260 lines of probes. Calls used: 6 (`window`, `arms`, `first_look`, `lies_on`, `mix`,
`pieces`). From the start to the first result that one command repeats (`p1-real.py`): 17 minutes.

## Short look

Head 68e2c605f, detached, clean. No file of the branch was changed: checks were taken out in a copy.
**MAY MERGE.** Nothing below stops it. The merge into today's main wants two small mends, see 5.

### 1. The four bars

MEASURED, `s2-colour.py`, with the kept folds of the three windows of the green scarab:

| Asked | Before | Now |
| --- | --- | --- |
| Own record | 9 of 9 pass | 9 of 9 pass |
| Held on the folds of another render | 18 of 18 refused | 18 of 18 refused |
| Unseen restorations, right | 13 of 14 pass | 13 of 14 pass, the same one is refused |
| The same with the lift missing | 14 of 14 refused | 14 of 14 refused |
| Red 2 % at scarab-3, blue 3 % at scarab-2 | passed | refused, "another colour" |
| Red or blue off by 1, 1.5, 2, 3 %, both ways | many passed | 48 of 48 refused |
| Off by .8 % | not asked | 10 of 12 refused |
| Off by .5 % | not asked | 6 of 12 refused |

So asking every colour cost no true answer. The one false alarm is still "darker": all kernels 15 %
weaker, at scarab-3. Sound renders part by up to .32 % here. The line is .6 %.

Each cure was taken out, `s3-kill.py`. Seven changes of the colour, five of `mix`, three of the animal,
three of the page's sentences and two of the folder line: 20 of 20 seen, each by the test that the
author names. A further one was not seen: the sentence that `camera=` wants `filled_by=` too. That is a
word on a page. My 23 old removals: 23 of 23 seen. It was 12.

### 2. The changes that no test sees

I ran the author's own program on 74 of its 526: those that I thought were the twelve, others beside
them, and 45 by lot. The 45 by lot: all seen. Missed: the lines below, and no other.

| Change | What it does |
| --- | --- |
| `lies_on` 78, `a or b` always true | one more column, all zeros, in a least-squares fit |
| `mix` 99, `all_` always true | the middle of an empty list, which nothing then uses; numpy warns |
| `mix` 175, `on.any()` always true | writes back the bytes that it read |
| `mix` 294, turn differs, always true | sets the turn to what it is |
| `pieces` 123, `k > 1` always true | shrinks by 1 |
| `pieces` 99, .0031308, two ways | the foot of the tone curve, under one step of 255 |
| `pieces` 14, height and gap of a sheet, three | look alone |
| `pieces` 128, .5, two ways | where the drawn edge of a shrunk tile lies |

I agree with the author: none alters an answer. Five of them alter how a sheet looks.

### 3. Ten new questions

`words2.py`, written before I read the pages again. **4 of 10 lead there.** Yes: "which program made
this master", "the full render does not match what fold gave me", "take the eyes from one render and
leave the rest", "replace a bad area in a master with another render". No:

- "is this render finished or did it break halfway" and "are there broken pixels in the big file". Both
  are what `first_look` is for.
- "is the whole picture the same as my small trial". It is what `lies_on` is for.
- "how many separate spots did I change" and "show me everything I altered, one by one": `pieces`.
- "I have a tiff from last week and no notes". It is vague, and I count it all the same.

So the author's 10 of 10 says only that my ten old questions were answered. These four pages are still
hard to find by somebody who does not know them.

### 4. The folder line

`s5-store.py`, with no store and a temp folder of my own. Reading a page says nothing. `pieces` without
sheets says nothing. The first call that keeps something says once: "bench: BENCH_STORE is not set, so
what the bench keeps goes to (the full folder). To have it elsewhere, set BENCH_STORE to a folder of
yours." A second one says nothing. It is plain, and it names the folder.

### 5. "More pages"

No name was cut. Four hints became shorter: "several sets of switches" is now "switches", "how
strongly" is "strength", "shots beside them" is "beside shots", "to weigh merges" is "for merges". Six
plain questions about those pages: 6 of 6 lead there. 45 lines with nothing set, 43 with my settings.

**With today's main (cdf36789c) it is 46 again**, MEASURED in a copy of the merged tree: main's
`attend` came in since. Four tests hold it at 45. There is also one conflict, in `__init__.py`: both
sides added names at the end of the same list. Keep both. The mends are the merger's.

### 6. The page of `lies_on`

It says all three: that a render sharpened by 10 % or blurred a little passed at two places of three;
that it can not speak for black ground, and a square of another merge passed there; and that its lines
were set on one animal, the green scarab.

### 7. The black jewel beetle's newest merge

**The program that made the merge is not kept, and it was `-dirty`: `3b821beb8b27`.** The folds here
come from main's kept program, `5ab563decc18`, version line `6fb285dc6b1e`.

The merge is `ddae31f69ef8`, as the finish names it. One kept window of its stack exists, 131 planes,
800 x 800 px with the middle at 4368, 3856: 1.06 % of the picture. The window is older. Build
`083262495d74` filled it, and it holds no numbers of the whole picture. I handed in the numbers that
another lane had rebuilt from a render's logs and master (`53ab4619f5b2`). No fill, no whole render.
MEASURED, `s4-jewel.py` and `s6-jewel2.py`:

| The file | Its own switches, folded by main's program | 99 % of the values within | The greatest |
| --- | --- | --- | --- |
| the newest merge | **holds, "the same"** | 21 of 65535 | 404, beside a glint |
| the chosen one, `2880e8cc6074`, a control | holds, "the same" | 13 of 65535 | 270, beside a glint |
| the newest on the folds of the chosen one | refused, "another merge" | | |
| the chosen one on the folds of the newest | refused, "another merge" | | |

- It lies on the fold to .00001 px. Green .9999, red .9995, blue .9998 of the fold's.
- Four switches of the record are in its light, each to 1.000 of its way, also in the worst block: the
  ring of the glint layer, the haze switch, its finest band, and the pit cure in two reads. Each fold
  that lacks one was refused. So was a move of .1 px.
- `STREHL_SITE_HITS` can not be seen: it acts before the merge.
- A tint of 1 % in red or blue was refused, 4 of 4. So the lines of `lies_on` held on a second animal,
  at one place.

**What it proves.** From the kept planes on, at this place, main's program does with these switches what
the lost program did. The rest is of the size that rebuilt numbers gave before.

**What it does not prove.** That the bytes will be equal. That the steps before the planes are the same
in main's program: decoding, the placing, the filling in of glints from the short shots, the hits of
single sites. An older build did those here. That the lens will be measured to the same numbers. That
the other 99 % of the picture agrees. The depth map was not asked. The records name no placement map,
so the call could not compare that.

So a whole render by main's program has good odds of the same picture (ARGUED). Only that render, held
against this master by its hash and by `first_look(..., against=)`, says so.

### Kept, and the two numbers

New probes: `s1-where.py`, `s2-colour.py`, `s3-kill.py`, `s4-jewel.py`, `s5-store.py`, `s6-jewel2.py`,
`words2.py`, their logs, and the beetle's folds in `out/jewel-*.npy`. The copies and the store are gone.

By hand: 141 lines, long ones. Calls used: 6 (`window`, `first_look`, `lies_on`, `pieces`,
`made_stack`, `help`). From the start to the first result that one command repeats (`s2-colour.py`): 7
minutes.

One slip of mine: I started `s2-colour.py` without looking at the memory first. The PC could promise
only 1.2 GB then. The job held half a GB and ended by itself.
