# Review of `qf-stripes` at 9a4e53f13

Places are x, y of the finished file. All my own runs unless it says otherwise. Probes with their
logs lie in `probes` and `out` beside this file.

## Verdicts

- **The picture: PLACE IT BESIDE THE NEWER FINAL.** For a phone: "The same picture; at 26 tiny
  spots, seen only when you zoom far in, a woven pattern and a false glow are gone." Better: let it
  take the newer final's place, so that the owner has two files to choose from and not three.
- **The call and the record: MAY MERGE.** Four sentences should change, below. None holds it back.

## 1. Can it be seen?

One fresh reader, 93 pairs from the chosen scarab: the same 24 places at each size, 12 worst and 12
cells by lot, with 3 plants of 12 % and 4 shams. It was told to look near the middle, so this is the
most that an eye can do. It used only its eyes: 48 looks and one file written. MEASURED:

| Size | 12 worst | 12 by lot | Plants | Sure, and right |
| --- | --- | --- | --- | --- |
| three times | 12 | 11 | 3 of 3 | 19 of 19 |
| **full size** | **11** | 8 | 3 of 3 | 5 of 5, all among the worst |
| half size | 5 | 8 | 2 of 3 | none sure |

- "Seen at three times": right. "Not at full size": **right for a usual cell, wrong for the worst
  dozen places.** The author drew places by lot, so his 9 of 16 is about usual places. A coin gets
  11 of 12 once in 315.
- No sham was called sure. The reader leans to A at full size (22 of 31, where the key has 16).
- **Screen:** at 100 % on a common monitor the worst places can be found by one who looks there; at
  fit-to-screen or on a phone, no. Zoomed in, yes.
- **Print:** at 300 dots an inch the whole picture is 57 x 77 cm, and the lines are 0.17 mm apart.
  That is at the limit of a good eye at 30 cm. Any smaller print averages them away. DERIVED.
- Between full and half size a viewer that does not smooth leaves about 60 % of the grid's strength
  (1.7 of 2.9 steps of 255), one that smooths a third. I saw no false pattern from it.

## 2. The call

- **Counts, my run:** chosen 723, newer 10, candidate 3; beetle 25 and 13. The author's figures hold.
  My own writing of the first reviewer's rule gives 330, 36 and 9; he counts 344 since he counts a
  cell twice when it has rows and columns.
- **The two measures differ by twice on the chosen scarab (723 to 344), not twenty times.** On the
  newer the call has a quarter (10 to 36). Two causes:
  - the call asks each colour alone; his asks their mean. His rule asked of each colour gives 481;
  - the call also takes weaker cells that touch a found one, over a wider field. His field is 9 px,
    so he finds narrow grids that the call misses.
- **Nearer to an eye:** by lot and blind to the source, I saw lines in 11 of 15 cells that only the
  call names and in 9 of 15 that only he names. On the chosen picture neither is the truth, and
  together they are nearer. **On the newer picture his 36 is nearer:** the call shares 2 of them,
  and I see lines at nearly all of those that were mended. So "10" is too few there.
- **Controls of mine, all new:**

| Asked | Result |
| --- | --- |
| the real grid of 60 places laid over other skin | 44 of 60; at half strength 16; at a tenth 0 |
| planted 3.5 %, patch 24, 16, 12, 8 px | 60, 52, 45, **0** of 60 |
| the same beside a glint | 60, 53, 41, **0** |
| planted .35 %, any size | 0 of 480 |
| three finished pictures at half size, where real detail is finest and no grid lives | 0 cells |
| noise of 3 and 10 % | 0 of 8,464 each |
| the JPG instead of the TIF | 642 for 723, 6 for 10 |

- It hardly ever cries wolf, and it is blind to small patches. A real grid is mostly small.
- The sharp shots, from the author's log: 0 of 388 at the merge's cells; .0057 % in whole planes and
  .0011 % in the mean of three. The newer scarab (.003 %) and both pictures of the beetle (.002,
  .004 %) lie **between** those two. So there the count alone proves nothing; an eye must look.
- **Line 1a:** the line was not changed; the pass lines are the same words since the first commit
  (`git diff` by word: line breaks only). The call was changed. The new lot was fair: new places from
  a new seed, and a further seed of the author gives 60 and 60. Two limits. Its places are smooth
  skin and its patches are 24 px wide, larger than most real ones. And it is the same picture.

## 3. Is the candidate the newer final and nothing else?

- **Merge:** 33,920 px differ in 26 patches, 0 outside the mask, bit for bit. 22,090 of them are the
  second render's own px. The rest is the soft edge.
- **Finished:** over 12 px from a changed px, 6 px move by over .5 of 255 and 1 by over 1.
- **4c, that px:** 1654,2444, a dim red px near the rim: 18 to 19 of 255 in red. The finish spreads
  light widely. Nobody can see it.
- **4d, the two lit px:** 1663,2422 and 1629,2450. In the 16-bit file 23, 9, 23 and 25, 9, 8 of
  65,535. Both touch a px that is lit in the newer final. **The JPG has 0, 0, 0 at both**, and so has
  the newer JPG. No px went black. Neither line bars the picture.
- JPG: far from the patches some px differ by up to 18 of 255, from its packing. The black ground is
  as clean as before (61,284 px over 0 before, 61,280 now, at the edge).

## 4. Better and truer?

My direct test: the single sharp shot drawn through the same finish, against both finished files, over
the changed px (`probes/p4-direct.py`). I find a sharp shot for 17 cells of 32, in 13 patches.

| | Newer final | Candidate |
| --- | --- | --- |
| off the shot, of 255, middle | 12.1 | **8.5**, nearer at 17 of 17 |
| likeness of the fine drawing | .91 | **.94**, better at 15 of 17 |
| strength of the two-pixel lines | 8.1 % | **2.0 %** (the shot: 2.6 %) |

- **Controls:** a second render 8 % brighter passes here too (8.1), as in the two-ways test. It has
  to: the shot is 2.6 steps brighter than the candidate. So neither test can speak about brightness
  of that size. 8 % darker is nearer at 14 only, and one px out of place at 10 only. The test does see
  place and drawing.
- **By eye, five times as large** (`out/direct-0..4.png`): the grid is gone, and with it a false
  yellow glow of some ten px beside the glints, which the shots do not have. That is the larger gain.
- **The cells without a shot:** their light is the one-exposure render of the same shots, and nothing
  else: no paint, no smoothing. It differs from the newer merge by 5.0 % in level where no shot is
  kept and by 5.9 % where one is; the lines fall from 7.9 to 1.8 % there and from 8.1 to 2.0 % here;
  the light falls by 5.2 and 5.3 steps. So the two groups behave alike. That it is truer there is
  ARGUED.
- **What it costs:** three real specks go dim or away: 2144,5302 (42 to 8 steps above its
  surround), 2780,5079 (40 to 18), 3142,2450 (51 to 17; the sharp shot has it). The first two have no
  shot. The READ-ME's "nothing found by eye" is not quite true. They could be held as the four others
  were. Not needed for a look.

## 5. The black jewel beetle

- **Not worth a job.** At six times I see faint lines at two or three of its 12 places, and none that I
  would find unasked. Its share of cells is near that of single shots.
- The render that the author names is the likely cure: `whole` is the switch that ends the net, and it
  cannot stand beside the pit cure. That it works on this animal is ARGUED. None of the cells lies
  in the beetle's kept window, so it cannot be tried small there.
- If a whole render of it is made for another reason, set the switches then.

## 6. The failing page tests

Run with main's program and its history program set, on a copy of main 235f12c12: `Examples` and
`Binds` of `test-help.py`, 25 tests, 893 s. **All five fail on main too, and two more.** `stripes`
passes both of its own.

| Example | Test | Why | Since the merge |
| --- | --- | --- | --- |
| `price` | every example runs | its last line gives None; numbers are wanted | 8615a13df |
| `lies_on` | the same | its last line gives a word | 10d53bb3f |
| `remake` | the second line | the page says "It may ask"; the test wants "never asks" | 1661ac6c3 |
| `attend` | the same | the page does not say how to delete its trace | 78b8f874b |
| `pieces` | the same | the test does not see the file that it writes | 10d53bb3f |
| `cover` | the same | the page does not say how to undo | 1ca83324e |
| `sheet` | the same | the same, and only in my order of the tests | not a merge |

No example crashes. For `price` and `lies_on` the test is at fault. For `remake`, `attend` and `cover`
it is the page's wording against a rule of the test. The merge numbers are read from the history; I did
not run the older trees.

**Corrected afterwards (28 Dec), when I mended them:** `pieces` and `sheet` are the test's fault too.
Both examples write into a temporary folder, and the test watched only the store. So it saw no file. `sheet`
failed only since I had asked for `Examples` before `Binds`: then a font that it keeps in the store on
its first use was in memory already, and nothing at all was seen. In the usual order it passes.

## 7. The code

- Nothing under `crates`. First screen 43 lines. `test-bench-stripes.py`: 17 pass.
- **Removals:** seven of the first ten seen, 9 of 14 in all. Not seen: the stricter bar for a chequer;
  the mean of the colours no longer asked; a cell kept with no sure one beside it; the coarser floor for
  8 bits; places joined wrongly. The third matters most: it is what keeps weak cells out.
- **The page, sentence by sentence.** True where I tried it, but for:
  1. "up to five degrees off": lines eight degrees off are still taken (77 % of cells); at twelve none.
  2. "a grid under ten px wide": right, and at 12 px one in four is missed too.
- **The record:** its table says "not shown to be seen" at full size. Add that this is for places by
  lot, and that the worst dozen are seen. And the READ-ME's line about specks.
- **Ten plain questions of mine:** 7 find `stripes` among the first three. Not found: "faint parallel
  lines beside the glitter", "does the export have line artefacts", "corduroy look on the shell".

## What I did not do

No test of brightness at the places without a shot. No second reader for the candidate itself: that
its gain shows at three times is my own eye, and the reader's on the chosen picture. My two eye checks
in part 2 are one eye's.

By hand: 280 lines of probes. Bench calls: 2 (`stripes`, the search). First result that one command
repeats, the counts: about 5 minutes.

## Short look (head 837d0b5ee)

**Verdict: MERGE the branch. PLACE THE CANDIDATE when the READ-ME's sentence about specks is put
right.**
The sentence is not true as it stands. Putting the points back would be better; the words would do.

**1. Specks.** MEASURED, `s1-specks.py`: every light or thin line that stood 10 steps or more and
lost a
quarter of its height, over all changed px. 69 places. I looked at all of them; most are the grid or
its
glow. The eight that were put back are there again. No hair is lost. These points are still dim or
gone.
The figures are steps of 255 over the ring round the point, grid off (`s3-points.py`):

| Point | Newer | Candidate | In the sharp shot? |
| --- | --- | --- | --- |
| 2961,2030 | 25 | 7 | yes, in several planes one after another |
| 4117,5091 | 52 | 37 | yes, by eye: a yellow point beside the glint. As a point it is gone |
| 2993,2865 | 21 | 10 | yes, by eye, and strong there. Gone |
| 3953,5331 | 29 | 11 | weak |
| 3942,5321 | 23 | 8 | weak |
| 3984,5133 | 19 | 11 | weak |
| 2168,4494 | 37 | 12 | no shot is kept |
| 2821,4526 | 40 | 20 | no shot is kept |

All eight were just as dim in the candidate of before, so this round made none of them worse.
2821,4526 is a pale green point three px wide. It is half as high as it was. The second render
hardly has
it. Whether it is real cannot be said. `lost-specks.py` (I ran it) names 2961,2030 too; its author
judged that one to be glow, but a shot has it. It does not name the other six. ARGUED: it takes a
mean of 3 x 3 px first, and that hides a point of one or two px.
The READ-ME's other sentences hold. The one to change:

> One faint point, at 2821,4525, is still dimmer.

should be:

> Eight small points are still dimmer or gone: 2961,2030, 4117,5091 and 2993,2865, which a sharp
> shot has;
> 3953,5331, 3942,5321 and 3984,5133, which a shot shows weakly; 2168,4494 and 2821,4526, where no
> shot
> is kept.

The lane's README says the same of 2821,4525 alone, and needs the same words.

**2. The candidate.** MEASURED. 33,768 px changed in 26 patches, 0 outside the mask. Ground: the
same two
px lit as before, (23,9,23) and (25,9,8) of 65,535, and 0,0,0 in the JPG. Off the sharp shot 12.08
before,
8.47 now; nearer at 17 of 17 cells; likeness .91 to .94; alternation 8.05 to 2.02 %, the shot 2.63.
Counts: the call 10 to 3, the first measure 36 to 9.
Files: the record's two hashes are those of the TIFF and of `merge\master.tiff`. The JPG is the
TIFF's
picture (mean .7 of 255 apart), the small JPG is the JPG's (1.3), and both carry one profile. The
specks put
back are in all three.

**3. The owner's sheet.** 1,346 px wide. The pictures are honest. Two sentences are not quite.
- Title: "the three worst places that were mended". They are the three strongest by the call. By the
  first
  measure, asked of each colour, 2540,4316 (26 %) and 2180,4508 (19 %) are stronger, and by eye they
  are
  no weaker than the third row. Say: "three of the worst places that were mended".
- Footer: the worst dozen were indeed of the CHOSEN picture (11 of 12 seen). The newer picture was
  never
  tried at full size, and the sheet shows the newer picture. As it should stand:
  "Seen: at three times. At full size: in your chosen picture only the worst dozen, if you look
  there; the
  newer picture was not tried. Not seen: at half size (so not on a phone either, unless you zoom
  in)."
- "A place as strong as these, 3732,1572, was left": two more were, 4764,3068 at the ground and
  3132,2676
  (14 and 13 % by the first measure). Say: "Three places about as strong were left: 3732,1572,
  4764,3068
  and 3132,2676."

**4. "(grain)".** No test and no page leans on it. The first screen still names `noise_in`, bare, as
it does
`texture` and `seam`. "is there more grain" finds it first. Enough.

**5. Trial merge** with 5ff57f6ba: tree cf1469be3, no file needs a hand.

**6. Sets**, no program set. On the branch: stripes 22, arms 78, bench 27, guards 64 pass. The whole
of
`test-help.py`: 80, one error, "unable to allocate 10.7 MiB"; that test passes alone, so it was the
machine's memory. On the merged tree all five pass, `test-help.py` with 81 (65 skipped). First
screen 45
lines on both. My 14 removals: 14 seen.

**7.** See the top.

By hand: 126 lines. Bench calls: 1 (`stripes`). First result that one command repeats, the list of
`s1-specks.py`: under a minute from my first note of the time, which I made after I had read the
round's changes.

**Last check (head f57ef7659): PLACE IT, with one READ-ME sentence replaced.** MEASURED: 0 px outside the
mask, ground as before, files and record agree, sheet right. 54 places by my search, no light gone. Of the
author's eleven, nine are grid or glow; 4466,3149 (20 to 10, three shots have it) and 2842,4525 (11 to 5,
both renders) are faint real-looking points, only dimmer. Not named: 3166,5402 (15 to 8, both renders).
The sentence: "Eleven places are left. By eye nine are lines of the grid or its glow. Two are faint
points, still there but dimmer: 4466,3149, which a sharp shot has, and 2842,4525.
A third, 3166,5402, is softer too."
