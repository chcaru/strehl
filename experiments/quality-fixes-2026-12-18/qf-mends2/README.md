# The black jewel beetle's worst lost places mended, as a trial

2026-12-28. Lines first: [pass-lines.md](pass-lines.md). For this photograph only, not timed, not
cleared. **This is a trial and no candidate.** The one kept window of this animal was filled by an
older program whose version line ends in `-dirty`, and without `STREHL_SITE_HITS=reject`. On a clean
window of the same place [mends.py](mends.py) runs again with no step by hand, and only that result
may be shown as a picture. That run was made on 2026-12-29 and stands in the next section. All after
it is the trial, but for the fill.

## The clean run

2026-12-29. `python -B mends.py WINDOW OUT C` on the clean window, with this tree's own bench, equal to
main e5b890318, and the kept program de6b1b86df55. For this photograph only, not timed, not cleared. **Read
blind, and not placed by this lane.** All lists: [clean-run.json](clean-run.json). MEASURED:

| Asked | Answer |
| --- | --- |
| Line 0, does the window give the chosen merge back | yes, in all 576 cells, at most 10.6 of 65535 off. The old window missed one cell. Without the haze switch it fails, as it must |
| Mends | 115. Of 120 places tried five went out: four are not nearer the finished shot, and one brought a hit of one site, at 4285, 3266, green |
| The trial's 106 mends | all back, at the same place and size |
| New | 9. Four lay at the cell that the old window did not give back. Four the trial took out for a red light that `fallen` called "added and false". One is nearer the shot now, at 4408, 4072 |
| Nearer the sharp shot, in the merge | 114 of 115, alike 1. The middle distance in the finished file is .43 of the chosen file's |
| Discs by rule C | 2, both red: 4983, 3512 and 4140, 3843 |
| Line 3, by rule C's measure | three lights, the same as in the trial: 3603, 3826 and 3606, 3832 and 4336, 4079, all red. They are listed and carded, and nothing is laid |
| Lights that only the ring names | 102. 60 have a card: the 30 largest falls and 30 by lot. The largest fall among the other 42 is 28.2 to 22.3 steps |
| Squares of 9 px | 283 px in 17 patches lie farther from the shot, and 87,523 px nearer by as much |
| Lines 2 and 4 | 349,062 px moved, no ground px lit, none newly black. The farthest moved px lies 20 px from a mend, and the finish reaches 36 |

The controls: all 20 wiped lights were named. Of the 20 planted hits 16 were found, so that line
**FAILED** again, as in the trial. A merge of planes twelve away was called nearer at none of 115 places.
But `nearer` called itself blind there and told nothing of any, so this control says little.

**The deck** has 219 cards: one for the middle of each of the 115 mends, 83 for what is named (3 lights of
line 3, 17 patches, 60 lights of the ring, 2 discs, the glint's rim at 4222, 4125), the 6 largest changes,
and 15 hidden checks. No card and no word for the reader says of which kind it is. The key's SHA-256 begins
58be6e855bd2, and it lies outside the deck's folder.

**The blind read: none farther.** Three readers who had not seen the beetle read 73 cards each, by eye. The
count was fixed and tried on a made key before the real key was opened
([clean-count.py](clean-count.py), [the whole count](clean-count.txt), [the answers](clean-deck-answers.json)):

    python -B clean-count.py clean-deck-answers.json CLEAN OUT

| | Cards | Nearer | Alike | Farther |
| --- | --- | --- | --- | --- |
| The mends, at their middle | 115 | 107 | 8 | 0 |
| The lights of line 3 | 3 | 3 | 0 | 0 |
| The lights that only the ring names | 60 | 49 | 11 | 0 |
| The discs | 2 | 2 | 0 | 0 |
| The glint's rim at 4222, 4125 | 1 | 1 | 0 | 0 |
| The patches | 17 | 16 | 1 | 0 |
| The largest changes | 6 | 2 | 4 | 0 |

No reader slipped: 3, 6 and 3 hidden checks, all right, and three more with grain added, also right. So
**line 5 passed**, none farther and over nine in ten mends nearer, and no mend goes out. How that could
fool one: many cards show parts of one mend, so 204 cards are not 204 votes; the first reader had no card
with one picture on both sides and none with a planted light; 42 lights that only the ring names were not
asked; and the shot beside the pair is of the planes that the mend was made from or next to them.

**Nothing goes out, and the way for it was tried.** `python -B mends.py WINDOW NEW C after READ`, with the
read deck of a copy, takes no mend out and gives the candidate back: 0 px differ. The way has not yet
taken a mend out. It also does not know the stricter reading of a hidden check that shows a place again; here
none said farther.

**The candidate** is made by [candidate.py](candidate.py) in this lane's scratch, with the sheet, the JPEGs,
`.made.json` and a READ-ME ([the sheet](clean-sheet.jpg)). VERIFIED from the two files alone: 349,062 px differ from
the chosen file, 181,405 of them by over one step of 255. The farthest lies 36.7 px past the r of a mend, which is
20 px from its mask. No ground px is lit and none is newly black. The window covers 17.1 % of the animal, and places
were searched in 6.8 %. The sheet shows the ten places that changed the most, none within 160 px of another.

**The trial's window with main's bench** does not give the trial's file to the px: 48,455 px differ. The
106 mends, their planes and the finished shots are the same. What moved: the four mends of the red lights
stay in; `fallen` with the merges asks for more discs under rule A, 26 of 104 against 7 of 81; and `fold`
gives back more small lights of another depth.

**What the script still does by hand, and a call should do**: the soft mask of a mend with its discs cut
out; rule C, a light's own level in three pictures; the count over the ring; the squares of 9 px; the
hits of one site; line 0, whether a window gives a merge back; the px that moved and the reach. And in the
deck: which named places get a card, and the key put outside the folder. `sharpest(w, at=..., into=...)`
and `w.inner` are on main now and could take the place of `referee` and `opened`; they were not
exchanged here, so that the trial and the clean run have one referee.

## Which picture, and why this one

MEASURED, by reading `window.json`, `run.json` and `finish.json` of every kept store:

| Chosen picture | Kept windows | Of the animal in them | Of it searchable | Made its base merge |
| --- | --- | --- | --- | --- |
| Black jewel beetle | 1, of 131 planes | 17.1 % | 6.8 % | strehl d496e64911e1, a kept clean program |
| Rainbow beetle, the mix | 0 | 0 | 0 | two merges, mixed |
| Dragonfly | 1, of 151 planes | not asked: no chosen file | | |
| Green scarab, for comparison | 3 | 24 to 25 % | | two merges, mixed |

"Searchable" is 500 px and more from a cut edge, where `lost` judges.

## The place for a clean fill

- **Place**: round 4368, 3856, 2592 x 2592 px, from 3072, 2560 to 5664, 5152 of the upright merge
  (6336 x 9504). 131 planes, all that the merge used. It searches 3572 to 5164 by 3060 to 4652.
- **Switches that act when it is filled**: `STREHL_SITE_HITS=reject`. In the merge:
  `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`. After it: `STREHL_GLINT_LAYER_RING=layer`. These
  three are all that `run.json` of the chosen master names.
- **Needs**, with the kept program de6b1b86df55: 28 to 30.5 GB of memory. DERIVED by the lane of the
  whole jobs for this place, with three switches that change no pixel: `STREHL_DECODE_THREADS=3`,
  `STREHL_READ_AHEAD_MB=512`, `STREHL_PYRAMID_WORKERS=1`. At the bench's usual pace it is up to 34 GB.
  The older window of this size takes 6.5 GB of the disk.
- **Ready to go**: `python -B clean-fill.py --go`, once and only once, on the coordinator's written
  word. It calls `window` itself, under `attend`, and asks for 34 GB of room, the figure agreed for one
  whole render at a time. It refuses while the quiet flag stands, for less room, for less than 45 GB of
  disk, while the PC's other heavy work is at work, and when its new store is there already. What counts
  as such work stands in a file outside the repository, which the variable `FILL_BESIDE` names.
  `BENCH_LOCKS` must name the lock folder. Without either it is refused. Without `--go` it looks and
  starts nothing.
- **What a named figure costs.** The bench does not look on for half an hour, and adds nothing for what
  other programs take and give back. It does watch the other heavy work until the engine starts, and
  wants to have seen it rest for ten minutes. A program that only lies there keeps nothing back. One that
  computes, is new, or moves its memory by half a GB begins the ten minutes anew. So the engine starts ten
  minutes after the script at the earliest. The bench's guard ends the job under 3 GB of room, and
  then no window is kept.
- MEASURED: the look was refused for the room and for other work that ran, and `--go` without one of the
  two variables was refused. The way behind `--go` was walked with stand-ins for the room, the forecast
  and the call that fills. Stand-in programs were set beside it: one at rest kept nothing back, and one
  that computed was refused by the look and put the start off in the wait, also in the wait for room (the
  ten minutes were played as one).
- **Where the shots lie.** No kept window says it. The script reads the folder out of
  `result.four-shot-groups.json` beside the chosen render, and prints no name. It takes it when that
  record names one folder and as many groups as the window has planes, and when the placement has the
  fingerprint that the window wrote down. After the fill it holds the fingerprints of all shots
  against the older window's.

## What the clean fill took

MEASURED on 2026-12-29, one fill by `python -B clean-fill.py --go`, on the coordinator's word, with the
other lanes paused. The figures of the bench's own guard, which looks twice a second:

    WHAT IT TOOK: [{"how": "well", "why": "", "exit": null, "minutes": 1.9, "waited_minutes": 10.2,
    "private_gb": 29.8, "least_room_gb": 6.2, "lowest_free_gb": 28.1, "back_seconds": 0}]

| What | Figure |
| --- | --- |
| Room at the start | 36.0 GB, with 41.0 GB free |
| The floor that was asked | 34 GB of room |
| The peak of the engine's memory | 29.8 GB. Reckoned before: 28 to 30.5 |
| The least room left | 6.2 GB. The guard ends a job under 3 GB |
| The time | 1.9 minutes, after 10.2 of waiting. No timing for a claim of speed |
| The pace | `STREHL_DECODE_THREADS=3`, `STREHL_READ_AHEAD_MB=512`, `STREHL_PYRAMID_WORKERS=1` |
| The window on disk | 6.51 GB, of them 6,426,170,928 bytes of planes. The bench foretold about 8 |
| The stack | 131 planes in groups of four shots, some with a shorter exposure too |

DERIVED: from exactly 34 GB of room the same fill would leave about 4 GB. That is 1 GB over the guard.
One run is no spread, and a stack with more planes was not measured at this pace.

The window has all 131 planes, the same shots and the same rect as the older one, and its own
`finish.json`. The engine refused nothing and warned of nothing.

## What rests on the old window and would move

- **The hits that it kept.** A clean fill refuses hits on dark ground only. By the engine's own words
  it leaves one that stands on skin of over a tenth of its height. So the search for them is needed
  after a clean fill too.
- **The numbers of the finish.** The window has none of its own. They were rebuilt by another lane
  from the whole picture (`beetle-finish.json`). A clean fill writes them.
- **The noise.** The window has none in it, so the calls take the camera's from a table (`camera=`).
- **The planes that `lost` names**, and so each mend's share of sharpness, by the grain of the two
  fills.

Not at risk: the merge itself. The untouched window, folded and finished, gives the chosen merge back
in 575 of 576 cells of 64 px. Middle difference 1.0 of 65535, worst 173.6. Without the haze switch it
does not, as it must not. The one cell, at 4980, 3572, is left out of all mends.

Could the same mends be laid into the candidate of 2026-12-27? Not by this window. That file has a
newer merge under it, whose program is lost. ARGUED: a clean window with that merge's switches could
carry them.

The same question put to the green scarab's final, and what came of it: [scarab-discs.md](scarab-discs.md).

## The four whole runs

Each started in an empty folder, by the same call, with the window as its only input.

| Run | What the script did with a real light that a mend dims by over a fifth | Mends that stay | Real lights lower by over a fifth |
| --- | --- | --- | --- |
| First | Nothing | 95 | 34 |
| Second | Took the whole mend out | 68 | 25, all at .84 or more of their own shot |
| Third | Kept the old light in a disc as wide as the light, by a rule for its width that was wrong | 102 | 0 |
| Fourth | Keeps the old light in a disc that starts at 2 px and grows by 2 px while the light is still dim | 106 | 0 |

The third run's discs were too wide: 24 of 70 had 12 px, and eight of them kept a band of the smear
that the first run had cured. It was stopped after its loop. The first and the second run counted as
real a light under .8 of its own shot too, and the later ones hold to the strict words of the line.

## The mended picture

MEASURED, `python -B mends.py WINDOW OUT`, on the chosen file of 2026-12-26 (sha b8ac250fd52e). `lost`
named 1,043 places, 551 of them without a doubt. The worst 120 were taken, 4 touch the cell that is
not given back, and 116 were mended. 10 were taken out again, and **106 mends stay**, of 24 to 35 px
radius. The distance to the finished sharp shot falls to 0.47 of what it was, at the middle place. The
best is at 0.13, the worst at 0.89. This number leans to the mend, which was made of the planes next
to that shot.

The file is `trial-4/files/black-jewel-beetle-b-deep.tiff` in the lane's scratch, sha 581199fffd06.
The deck for a blind reader lies beside it in `deck`, 53 cards. Its sealed key, sha 9ad5a565c176, was
moved to `deck-key`, for it should not lie where the reader works. `judge(folder).read(...)` opens it
only when it lies in `deck` again. The reader called the mend nearer at 41 of 41 true pairs, some 20
separate places, and farther at none.

**The discs.** 81 lights keep the light from before, 39 red, 9 green and 33 blue. 53 of them needed 2
px, the smallest, and 2 needed 8 px or more. They stood 8 to 105 steps of 255 high. 7 came from
`fallen` and the others from the search by hand. Each has its place, its size, its colour and its
light before and after in [mends.json](mends.json). `trial-4/discs.png` in the scratch draws each four
times: the shot, the chosen file, the mend without the disc, the mend with it.

What the eye sees, by the author, who is not blind and looked at all 106: at 3 times, smears turn back
into the grain of the skin, and flat patches and red ones that no shot has are gone. The smear at 4200
to 4300, 3880 is mended again as in the first run, with the hair at 4284, 3872 whole. Two flat spots
of some 8 px are left in it, near 4210, 3858 and 4275, 3862, where discs lie. At full size, side by
side, the author sees that the smear is gone. The two spots need 3 times. At half size no difference
is seen. [smear.jpg](smear.jpg) shows the finished shot, the chosen file, this run and the first run.

**One place that a disc made worse.** At 4061, 3853 lies a violet light, 14 px long. The mend had it
whole. Three discs, at 4067, 3858, at 4068, 3854 and at 4073, 3852, put half of the old light back, so
it stands there half old and half new. It is seen at 3 times ([violet.jpg](violet.jpg): the shot, the
chosen file, this run, the first run). The author leaves it, for the rule was written first.

**Why, and a question.** The rule, like line 3, asks how high a light stands over the ring round it.
That height also falls when the ring gets brighter. MEASURED: of the 81 lights only 16 get darker
themselves by over a fifth (this said 13, counted in a file that held some discs already), and 33 do not get darker at all, among them the three on the violet light.
So most discs keep old light where the mend took nothing from the light itself. For the clean fill the
author would ask both: the height falls by over a fifth, and so does the light itself. That is looser
than the line, so it is not the author's to change.

**Three rules, and a blind reader decides.** The first reader measured that 71 of the 81 discs take their
place farther from the shot, and 4 nearer. So the coordinator set three rules against each other. A lays
a disc where the height falls, 81. B asks that the light itself falls too, 16. C is the reader's, and asks
that it falls under four fifths of the shot's level as well, 0. `mends.py WINDOW OUT A`, `B` or `C`.
[second-deck.py](second-deck.py) made one card for each of the 81 lights, with 16 hidden checks: 97
cards in `second-deck` in the scratch, the key in `second-deck-key`, sha b4d1db0c4767. The rule that lays
the farther side at the fewest lights is the rule for the clean run. The line was committed before a card
was drawn.

Every card comes from `discs.png`, which holds the four pictures px for px, so nothing was folded. A
light with other discs near it shows them all on the one side, and none on the other.

**Rule C stands. It was settled by a blind read, and not by the author or the coordinator.** A reader who
had never seen this work read all 97 cards. The answers were sealed before the count and lie here as they
are: [second-deck-answers.json](second-deck-answers.json), sha
4268ec7d8602b3044d461abace755b501dbd49898c093ad64bd58ecc0a219095. The coordinator counted them with
`second-deck.py count`. No slip in any check.

| MEASURED, 81 lights | |
| --- | --- |
| The mend nearer, alike, the disc nearer | 62, 16, 3 |
| Lights where the rule lays the farther one | A 62, B 14, C 3 |
| Its discs | A 81, B 16, C 0 |

The clean run is `mends.py WINDOW OUT C`.

*The 81 answers are not independent.* Several places come back on more than one card. Lights whose cards
overlap, under 33 px apart, join into **35 separate places**, one of them with 18 lights. At 25 of the 35
the mend is nearer at some light, at 3 the disc is, at one of these both, and at 8 all is alike. Joined
under 90 px, as the first review did, they are 14.

*What made cards hard*, by the reader: both sides often differ from the shot in the same way, some places
are very dark, and places come back.

*The three lights where the disc was nearer*, and why C lays none there:

- 4859, 4179 red: the level falls to .91 of the old and .92 of the shot's. Nothing to see: the two sides
  differ by 4 steps at most, and the reader was not sure.
- 4222, 4125 blue: the blue does not fall at all, it is full in every picture. The mend brings too much
  red into the rim of a glint, up to 143 steps in 16 px. At 3 times one sees a small white cap, larger
  and whiter than in the shot. A rule about darker lights cannot see that.
- 4027, 3264 red: the level falls to .83 of the old, just above four fifths, and to .61 of the shot's. The
  sides differ by 18 steps at most. The author sees no difference at 3 times. Both are much softer than the
  shot.

**Line 3 by C's measure, on the trial file as it lies (with the discs of A).** The author asks it of every
light, also where the height did not fall. MEASURED: it names 3 lights, none of them at a disc, so on this
file the line would not pass as it is worded:

- 3603, 3826 and 3606, 3832, red: the rim of one flat green patch that no shot has. The mend took it
  away, and the shot is dark there too. It ends some steps darker than the shot.
- 4336, 4079, red: 59.6 before, 42.3 now, 55.7 in the shot. It lies in a blue hollow between pale
  fields, and the form there is nearer to the shot than before. The red alone is lower.

Seen at 9 times, none is a light lost. Rule C laid no disc there, for it is asked only of lights whose
height fell too. The control: of 60 lights wiped in one colour, C's measure names 54 and the ring's all
60. So the ring's count beside it is needed: a small light on bright ground can go while the level falls
by less than a fifth.

**In the clean run nothing named stays unjudged.** `mends.py` gives each such light and each patch of the
9 px squares a card of its own in the blind deck. On the trial's file that would be 18 cards: 3 lights, 14
patches and the glint's rim at 4222, 4125. The lights that only the ring names get cards too, 60 at the
most. On the trial's file there are none, for its discs hold them; without the discs there will be some. A mend that the reader calls farther goes whole, by
`mends.py WINDOW NEW C after OUT`. Tried with a made-up reader on the kept record: three cards took out
two mends, and a deck with slips took out none. UNVERIFIED: the folds and the deck of that path, which
wait for the clean window.

Every mend stands in [mends.json](mends.json) with its place, size and planes, and in the `every-mend`
pages at 3 times: the shot through the finish, the chosen file, the mended file.

## The lines

| Line | Fourth run, 106 mends | What must fail or be found | |
| --- | --- | --- | --- |
| 0. The window gives the chosen merge back | 575 of 576 cells | Without the haze switch 99 of 576 | One cell left out |
| 1. Every mend listed, crops at 3 times | 106 of 106 | | PASSED |
| 2. No ground px lit | 0 lit, 0 gone black | not planted here | PASSED |
| 2. Every changed px within a mend and the finish's reach | reach 36 px to each side, by the finish's own definition. 0 of 321,364 changed px lie farther out, the farthest at 20 px | A spot 60 px off every mend: 284 px named | PASSED |
| 3. No real light dimmer by over a fifth | 0. 448 lights fell by over a fifth, and the finished shot has none of them at four fifths | 20 of 20 wiped in one colour named | PASSED by its old words, down to the floor. By C's measure 3 are named, see above |
| 4. Folds by the kept program only | de6b1b86df55 | | PASSED |
| 5. A blind reader | 41 of 41 pairs nearer, 0 farther | 12 of 12 checks read right | PASSED |
| 6. Nothing placed, one sheet | trial-4/for-the-owner.png, 3 times, marked as a trial | | PASSED |
| The author's: planes twelve away | nearer at 0 of 106 | | PASSED |
| The author's: hits of one site | 0 left | 15 of 20 planted ones found | **FAILED**: the search is blind where a hit sits on a real light |

**Line 2.** The reach is the widest step of the finish's last row, `look.py`, which alone runs again:
a blur of sigma 9, and OpenCV cuts it at 36 px. MEASURED on one bright px: 36 to each side. The second
run was held against 15 px, which came from a mend, and stays failed.

**Line 3's floor** is 8 steps of 255 over the ring round the light, each colour by itself. A broader
or fainter light is not asked. The ring is 5 x 5 to 11 x 11 px, and the 0 hangs on it. MEASURED over the
reader's narrower ring, 2.8 to 5.6 px, floor 6: 94 real lights stand lower by over a fifth, 41 red, 25
green, 28 blue. In 6 of them the brightest px falls by over a fifth too. The reader looked at the 24
largest, and none is a loss.

**Small faults.** `q` is one mean over a whole place and cannot see a fault of 5 to 12 px. So `mends.py`
now tells the same distance in squares of 9 px. MEASURED on this trial: 286 px in 14 patches lie farther
than before by 30 % and 4 steps, and 75,385 px nearer by as much. Both counts are the reader's own.
UNVERIFIED: rules B and C, and what is told beside the lines, have not gone through a whole run yet.
Their functions were tried on the kept files, and the end of the routine on the kept record. One run with an early form of B was stopped, unused.

**What `fallen` leaves unsettled**: 2,195 lights. 40 of them, by lot, were read by hand at 6 times by
the author, who saw the names. None is a real light lost and none a false light added. 27 are nearer
to the shot than before, at 11 no difference is seen, and two are doubtful: at 3982, 3287 the mended
light is pinker than the shot, and at 4318, 3325 a disc keeps a pink that the shot has not. That is
1.8 % of them. With none of 40 found, up to some 7 % of all could still be bad (DERIVED, the rule of
three).

**What the mends add.** 2,059 lights stand higher than before by over a fifth. 327 of them stand under
four fifths of their new height in the finished shot. The 36 largest were looked at. The shot has a
light at each, and the mend shows it stronger. The author sees no light that the shot lacks.

**The hits of one site.** 18 of 20 planted ones were found in the second run and 15 of 20 in the
fourth, by another lot. MEASURED: all seven that were missed sit on a light that is really there. At
six the neighbour planes hold .20 to .51 of it in the same colour, at the seventh another colour holds
.40. The search takes them for points of light, as its rule says. A clean fill does not make the line
needless. `STREHL_SITE_HITS=reject` takes a hit only where the ground round it is under a tenth of its
height in every colour, and in each lot one of the 20 stood on ground so dark. So a clean window can
hold such a speck on lit skin, and this search will miss some of them.

## How the ranking of the next fills was made

`python -B rank.py truth | signs | try | rank`. No window was filled for it.

`lost` was asked in the four windows that are kept, three of the scarab and one of the beetle. That is
the truth, 9,523 lost cells of 8 px. Four signs that need no shot were then held against it, in
squares of 256 px:

| Rank agreement with the lost cells | Beetle | Scarab one | two | three |
| --- | --- | --- | --- | --- |
| The rim of the glints, 1 to 6 px wide | 0.63 | 0.95 | 0.76 | 0.82 |
| Disorder of the render's depth map | 0.54 | 0.30 | -0.08 | -0.17 |
| Fine drawing | -0.52 | 0.27 | 0.01 | 0.50 |
| Cells of the fine grid, by `stripes` | -0.26 | none there | 0.35 | -0.04 |

All four together, fitted on the scarab, foretold the beetle the wrong way round (-0.24). So only the
rim is used. That was chosen after the numbers were seen. With a window left out it foretells the
scarab's three within a factor of 1.5 of the count, but the beetle at a third of it. So each animal is
scaled by its own windows, and the numbers of the two animals must not be held against each other.

`stripes` names 25 cells of the fine grid in the whole beetle and 3 in the scarab's final. There is
nothing to fill for.

**The black jewel beetle.** Windows of 2592 px, of which the middle 1592 px can be searched:

| | x, y | Lost cells foretold | What lies there, and how one would be fooled |
| --- | --- | --- | --- |
| 1 | 2296, 5864 | 7,900 | The broad mirror on the left wing case. Much of the rim is of one burnt area, and there may be little drawing to win |
| 2 | 4504, 5144 | 4,000 | The mirror on the right wing case, and a sixth of it is searched already. The same doubt |
| 3 | 2648, 4440 | 2,100 | The left rim of the neck shield, with pits and hairs, the mirror image of the place where this trial gained most. The author would fill this one first |
| 4 | 2088, 7448 | 1,700 | Many small glints on an even wing case. Many rims and perhaps nothing torn |
| 5 | 2680, 2808 | 900 | Pits on the neck shield. The depth map is in the greatest disorder here |
| 6 | 4536, 3192 | 500 | Half of it is searched already. Not worth a fill |
| 7 | 2904, 5672 | 400 | What is left beside the first |
| 8 | 936, 3368 | 300 | A leg's root. Only a third of it is animal |

**The green scarab's final.** x, y are px of the merge. The file's are x + 44, y - 181:

| | x, y | Lost cells foretold | What lies there |
| --- | --- | --- | --- |
| 1 | 3256, 4088 | 10,900 | The middle of the wing cases, all rough and full of glints |
| 2 | 2968, 5176 | 6,000 | The same skin, further back |
| 3 | 3288, 2504 | 4,600 | The small shield between the wing cases. Nearly half of it is searched already |
| 4 | 1672, 4696 | 1,700 | The left edge and a leg |
| 5 | 4840, 3640 | 1,600 | The right edge, with hairs |
| 6 | 4360, 5288 | 1,200 | The right edge further back. Three tenths searched already |
| 7 | 2504, 8104 | 300 | A foot. A fifth of it is animal |
| 8 | 4232, 6136 | 200 | The hind edge |

How the whole list would fool one: the number counts cells that `lost` would name, and not cells that
can be mended, or that anybody sees. Of the beetle's 1,043 places 492 were in doubt. A rim round a
burnt area counts as much as one round a pit. And the numbers rest on squares that overlap by half in
few windows.

## The bench

The calls came from the lane `tb-near2`, pinned at 8f5dc1946 and not reviewed: `lost` with its doubts,
`near`, `finish` with `measured=`, `through` with `.lay` on this finish, `nearer`, `fallen` with
shots.

**What worked.** `through` had never been tried on the beetle's finish. It gives the chosen file back
to the px. `lost` named the same 946 places and 2,607 cells in the scarab's second window as main's
did in the first lane, and 1,252 and 3,501 in the third. `fold` kept 52 small lights of another depth
by itself.

**Gaps and faults, the worst first**, each with an input that a reviewer can run again:

1. **`nearer` is blind on a finished file of this look, and an answer does not say so.** Give it the
   sharp shot itself, taken through the same finish, as the new picture. It says nearer at 16 of 116
   places, alike at 48, farther at 38. `python -B gaps.py WINDOW OUT`. Its print does warn, for the
   blurred control passes at 24 of 106. But `.places` and `.count` carry no warning, and a script
   reads those. It leads the shot to the picture's colours by one map fitted round the place, and this
   finish is not one map. In the light of the merge it told right at 111 of 116. Wanted: refuse when a
   control passes too often, or take the shot through the finish, as `judge` does.
2. **A light of one or two px can smear, and a mean does not see it.** The plainest case, on the green
   scarab: the blue light at 4068, 5271, two px wide, from `both-3` to `both-4` in the first lane's scratch. Its
   brightest px falls from 38 to 29 steps, where the shot has 43. The mean of 3 x 3 px does not fall, 21.7 to
   22.1: the same light lies on more px. So rule C and line 3 asked by it do not name it. The ring's
   measure, which takes the brightest px, does: 15 to 5, the shot 19. MEASURED: **`fallen` does not name it in
   blue either.** Its ruler is the mean within 1.3 px, and by that the light stands 4.7 steps high, under its
   floor of 6, so it is never asked. It names the place in green and in red. Wanted: ask a light's
   brightest px beside its mean, in `fallen` and in every call of its kind.
3. **`fallen` speaks against sound mends in the same way.** For the shot itself as the new picture, as in 1,
   it says 86 times "added and is false" and 211 times "fell and is real". On the first turn's mends
   32 of its 34 false lights are nearer the finished shot than before.
4. **`t.lay((w, fin, a.near))` cuts the rims of the mends.** `fold` lets a mend end up to 16 px past
   r, where it finds a quiet way. `lay` takes a disc of r. In the first run 46,669 of 224,353 mended
   px, 21 %, lay past r. The page's own example lays it so. Way round here: a mask made of `a.laid`.
   Wanted: `lay((w, fin, a))`.
5. **No call takes a sharp shot through a finish**, place by place. It is the one referee that told
   right here, and it took 25 lines by hand (`referee` in mends.py).
6. **No call opens all that `finish` may take.** `finish(window(F).wide, ...)` is refused for its
   outer 256 px, and there is no word for "the rest". The way round uses private names (`opened` in
   mends.py). Of these `w._rect` is as the picture lies and `w.where()` is upright, and that fooled
   the author once.
7. **`sheet` takes no picture that `through` gave**, nor its `.codes`, though `judge` does. It takes
   the file, and then prints "as Strehl develops it" over it, which is not so.
8. **`windows(S, stores)` without `animal=` starts a program** and waits behind the quiet flag without
   a word, though its page says no program and no card. With `animal=` it took seconds.
9. **`lost(w, at='grid')` keeps nothing.** The same window and merge are read anew each time, from 2
   to 15 minutes here, as busy as the disk was.
10. **`real-fill.py --dry`** prints a stack's label as "the folder above the placement of" it, and a
   kept window cannot say where its own shots lie, so the planes were not counted. The way round is in
   clean-fill.py.

**After main's third round of these calls** (2026-12-29). Answered: 1 (`nearer` says that it is blind, and
refuses finished pictures without a finished shot), 4 (`lay` takes the mask), 5 (`sharpest` with
`into=`), 6 (`w.inner`) and 9 (the readings are kept). 2 stands. New or clearer, with inputs:

- **`fold(inside=)` gives back more small lights of another depth than the trial's did, and not always
  rightly.** The old window's folds are `trial-main/fold-mended-cb2db9f7.pkl` (60 lights in `spared`) and
  the clean window's `clean/fold-mended-3bb7e9a5.pkl` (85), in this lane's scratch. Between the trial's
  file and main's, eleven patches of over 90 px differ that lie at no other mend and no other disc. Nine lie
  within 9 px of a light that was given back, the largest at 4209, 3837. At the 613 px that moved there by
  over a step the chosen file is 17.1 steps from the finished shot, the trial's 13.4 and main's 15.1.
  Wanted: give a light back only where the shot holds it.
- **The 102 lights that only the ring names** in the clean run are a second input: `named by the ring
  alone` in clean-run.json, each with its height before, after and in the shot.
- **The trial's `fallen` called red lights "added and false" at 3591, 4109 and 4778, 3652**, and that cost
  four mends. They are .39 to .68 of the chosen file's distance from the finished shot. Main's calls none
  false there. Whether the lights are true is for the blind read.
- **A control that comes back blind.** Planes twelve away, asked as the new picture in the merge:
  `nearer` says "cannot tell" at 115 of 115. It is right to call none nearer, but a script that wants a
  control to fail learns nothing from it.

**Seen in the picture, and not the bench's**: thin green bars inside bright violet lights, 1 px wide
and 3 to 4 high. The chosen file has one at 4658, 4214 to 4216, and a second at 4662, 4213 to 4215
([green-bars.jpg](green-bars.jpg), 49 px round 4659, 4209 at 9 times, on the right its green alone).
MEASURED in the chosen file: red falls from some 190 to 30 there, while green and blue stay at 240 and
200 to 255. So it is a hole in the red, and not green light. The finished shot has one at 4062, 3850
as well, where the chosen file has none, and the mend brings it in. Left as they are, for a lane of
its own.

**The two numbers.**

| | This lane | The first lane, first round |
| --- | --- | --- |
| Lines of Python by hand | 1,115, of which mends.py 546, checks of the judges 183, the ranking 156, the second deck 130, the call for the clean fill 100 | 908 |
| Bench calls used | 12: `stack`, `through`, `window`, `windows`, `lost`, `fold`, `finish`, `nearer`, `fallen`, `stripes`, `sheet`, `judge` | 10 |
| First result that a reviewer can repeat | 13 minutes: the account. 4 more to the chosen file from `through`, and 56 in all to 112 of 116 mends nearer by hand | 7 minutes: the cover of the windows |

The work that the first lane did by hand, choosing, mending, laying in, drawing and the deck, is one
script now. But much of the rest went into finding out which of the new calls can be believed.

**The author's slips.** The view of the specks showed a control in the place of the mended file, and
nothing was read from it. A fold of 2 places from an older run was taken up by a file name that told
only the turn; a check of the count stands there now. The ranking first took the searched part from
the wrong coordinates. A program of this lane was stopped by a number found after its start, not
written down at it; it had ended by itself. In the third run the discs were sized by a wrong rule, and
twice a control was drawn in the place of the mended file before the count of its px told so.
