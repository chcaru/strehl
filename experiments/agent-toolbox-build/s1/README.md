# Build step S1, round A: a window that mends itself, and four ways to ask

Step S1 of [the design](../../../docs/proposals/2026-12-agent-toolbox-4.md), sections 5 to 7. The window
and its `fold` came first and are described in [their own
record](../../agent-toolbox-3/window/README.md). This round answers the two findings of [the second
reading](../../agent-toolbox-3/window/review-2.md) and adds `lost`, `written_by`, `w.why` and the cut
along a line. Round B (the winner, the weights and the planes of a whole picture, and the row's own
test) is not begun.

Files: `crates/strehl-cli/src/merge_cmd/window.rs`, `window-tests.rs`, `window-shots.rs` (new);
`scripts/bench/__init__.py`, `detail.py`, `lost.py`, `why.py`, `along.py` (the last four new);
`scripts/test-bench.py`, `scripts/test-bench-lost.py` (new).

## What was built

**A damaged window is refused, and the next fill takes its place.** `window.sha256` beside `window.json`
holds the hash of that list, so an edited list of planes, noise or thresholds is refused. The length of
`planes.bin` is compared with the list when the window is opened; the message gives both lengths and the
first plane that is gone. A render that keeps a window reads an old one in full first. If that is
damaged it says so, fills beside it, and only when the new one is whole puts it in the old one's place.
In Python the same call of `window` does all this; a plane that is found changed takes the window's note
away, so that the next call asks the engine. A file of planes that is too long is refused as well. The
form on disk is now 3. A window of an older form is refused by that name; a fill makes a new one beside
it, and the bench says that the old folder still lies there, and how large it is.

**A window says what the engine refused while it was filled:** four-shot groups refused and what became
of them, planes that could not be placed or not laid on each other, no crop that every plane covers, a
placement that could not certify itself, short exposures given up or standing as one shot, any step that
says "NOT APPLIED" (the lens's colour among them), a card lost on the way, a fold on the processor. It
says so aloud whenever `window` opens it, in `print(w)`, in `w.refused` and at the end of `w.why`. The
facts come from the engine's log and its record of the groups, and lie in `fill.json` beside the window. If the engine
did not say, or nobody wrote it down, the window says "not known". `w.worst` is None where the window is
the whole picture: nothing was cut off there, so a distance of 0 would prove nothing.

**`lost(where, at)`** lays the sharpest shot, its two neighbours and the master side by side and gives
one of five answers. The shots come from a new hidden command, `strehl shots`, which decodes one shot a
plane and cuts the place out where the render's own map says; it corrects and merges nothing.

**`fold(w).written_by`** names, for each value, the weights, the average of all, the lower or the upper
clamp. The clamp is the merge's last step, so it folds once more without it: where the two differ, the
clamp wrote. `.moved` gives how far, in DN, and `.clamped_to` the plane whose value it wrote. **The name
alone proves no fault:** in the 800 x 800 pixels round the pit the lower clamp wrote 47 % of all values, and
the sum lay 46 DN under every plane at the median (5 % of them 1.6 DN or less, 5 % over 465 DN); with the
haze switch it is 23 % (the review). In the 16 pixels round the pit it is 99 %, and 118 DN. All 911,127 values
of the place that a clamp wrote are, bit for bit, those of the plane that `.clamped_to` names (MEASURED). All three are refused when `STREHL_HULL` is not
`input-range`.

**`w.why(x, y)`** tells one pixel in words, from the planes to the clamp. Where no plane is clearly sharp
it says that and names none.

**`along(w.planes, [a, b])`** cuts the planes open along a line, one row a plane.

## The checks

Engine: a release build of the round's code; the lines on refusals and the test suite are from the build
after main was merged. Each line was run by the author. The review came after them; what it changed stands
below under "What the review changed".

| Check | The input that makes it fail | Result |
| --- | --- | --- |
| An edited list is refused by the engine itself: two planes changed over, a noise list times 16, a plane dropped, thresholds times 3 | The second reading folded all four with exit 0 on the build before, up to 9,006 DN off | PASS, exit 1 each time; the same window untouched folds, exit 0. MEASURED on the made beetle |
| The same in Python, and the next call fills again | The code before opened it: three tests failed | PASS |
| `planes.bin` cut to two thirds | Before: "failed to fill whole buffer" | PASS: "holds 93333333 bytes and should hold 140000000: 6 of 16 planes are cut off, from plane 10 on" |
| One bit turned in a plane; the plane is read, `window` is called again | Before, the fill said "kept already" and left the damage | PASS: refused, filled again in the same folder, all planes sound, nothing left beside it |
| A window tells of refused groups, unplaced planes, a fold on the processor | Three tests failed on the code before: it said nothing, and `w.worst` read 0.0 | PASS |
| The same with the engine: the made beetle with no light in its border | the same beetle with 4 lit pixels there | PASS: "16 of 16 four-shot groups were refused and 16 rebuilt from where the shots landed", with the reason, aloud, in `print(w)` and in `w.why`; with the lit pixels no group was. (The program of the merged tree also tells, there, that the restoration was not applied: too little of so small a picture is sharp.) MEASURED |
| `lost`: nine made scenes with a known answer, eight to 80 noises each | Ten faults put into the code one after another, each caught | PASS |
| `lost` against the made beetle's own truth | the drawn sharp plane | mirror 3 of 3, hair 2 of 2, pit 4 of 5, plain skin 4 of 4; the ground reads "in neither". No surface off by more than one plane |
| `lost` on the Sternocera, a window and a finished master | see below | the pit is named; at 40 to 200 pixels a blurred shot agrees at -0.05 to 0.17, the sharp one at 0.82 to 0.95 |
| `written_by` at that pit, 16 pixels round it | the share at two places on good skin | lower clamp 99.2 %; on good skin 0.3 % and 0 % |
| What the clamps wrote is the darkest and the brightest plane's value | any other number than 0 | PASS: 0.0 DN off over the whole 800 x 800 place, and no value lies outside the planes. MEASURED |
| `w.why`, `written_by`, `along`: made windows | Five faults put into the code, each caught | PASS |
| `lost`'s page under the reader of step M0, its example run | `faults` of that reader | no fault; the example runs |
| `cargo test -p strehl-cli` | | After the merge of main (the recipe): 833 passed, 13 failed, the 13 that fail without this work too. Clippy and rustfmt name none of these lines |
| `w.worst` on the green scarab with the wide border | over 1 DN | OPEN. The fill needs 38 GB of commit room and 40 GB of memory free. In an hour of asking there were never more than 32 and 36, so it was not started |

Commands: `python scripts/test-bench.py`, `python scripts/test-bench-lost.py`; the others are scripts of
the lane's scratch folder. The windows used for the Sternocera were filled by the build before and
opened by name, for a look only.

Not tried: `lost` on a stack of one shot a plane; it comes with round B's own test. Not shown: that a
render with nothing asked gives the bytes it gave. The new code is reached only through `--keep-window`,
`window` and `shots` (VERIFIED by reading), and no whole render was made in this round.

**What the made beetle cannot show.** Every window of it is the whole picture, because at least 1800
pixels a side are kept. So no line above takes it for proof that a window equals its whole render. That
rests on real stacks: the Sternocera (0.125 DN, by the second reading) and, in round B, the row's own
test.

**Two tests trip now and then in the full run.** `independent_actual_writer_layout_and_power` does so on
the base as well. `adding_prepared_weights_equals_adding_the_frame` of the glint layer failed in one of
four full runs; alone it passed 5 of 5 times, with its module 6 of 6. The review found why: two older
tests use the one place that the program keeps for that layer, and only one of them takes its lock. It is
older than this round, and is not mended here.

## What the review changed

[The review](review-a.md) was made by another reader. Three of its findings stopped the merge. Each has a
test now that the code before failed.

**1. `written_by` under `STREHL_HULL=per-level`** called every value clamped, and 76 % equalled neither the
darkest nor the brightest plane. The clamp acts there inside the sum, size after size. It is refused now,
with that reason, for a recipe given to `fold` and for the recipe of the window.

**2. `w.why` took a blurred mirror for the sharp plane** at the pit of the Sternocera, and on noise alone
found a sharp plane at half of all pixels. Its measure was the variance of a band of fine detail within 8
pixels. It now asks how much that band changes in the direction in which it changes least, within 12
pixels, over the noise that the merge reckons with in that plane. A blurred rim changes one way only.

At the pit, in full (MEASURED, the window of the review's build, for a look):

```text
At 4587, 3810 the finest detail is in plane 96.
Plane 86 has a hill of detail of its own: another surface, or the blurred rim of something bright. Look at both planes before you trust the first.
Detail of 2 px: most from plane 83, 13 planes from the sharp one, with 66% of the weight.
Detail of 4 to 8 px: most from plane 88, 8 planes from the sharp one, with 17% to 32% of the weight.
Detail of 16 px: most from plane 94, 2 planes from the sharp one, with 28% of the weight.
Detail of 32 to 64 px: most from plane 95, 1 plane from the sharp one, with 18% to 28% of the weight.
Detail of 128 px: most from plane 97, 1 plane from the sharp one, with 12% of the weight.
Detail of 256 px: most from plane 98, 2 planes from the sharp one, with 8% of the weight.
In every colour the sum of these fell 20.6, 371.5, 146.8 DN below every plane, so the lower clamp wrote the value of the darkest of each, planes 1, 85 and 11.
The merge: 62.0, 229.0, 85.0 DN. The sharp plane: 249.0, 538.0, 206.0 DN.
What the engine refused when this window was filled is not known.
What came after the merge (glints, restoration, Develop) is not told here yet.
```

A hair runs one way too. Where no plane stands out by the least direction, the strongest one decides, and
the words say so. A plane is named only if it stands out of the middle one by a factor that grows with the
number of planes: 1.6 for 3, 1.9 for 12, 2.3 for 131.

| Check of `w.why` | Before | Now |
| --- | --- | --- |
| The pit (4587, 3810) | plane 82, the blurred mirror | plane 96, and it says that plane 86 has a hill of its own. Of the planes 78 to 98 by eye, 94 to 96 show the floor's grain |
| 65 places of the 800 x 800 pixels, 60 of them by lot | not run | a plane at every place, all from 91 to 108; two carry the warning. MEASURED; that each is the sharp one was seen only at the pit |
| Noise alone at the light and the noise of the same 131 planes, one place each | the review: 8 of 9 pixels wrong | 0 of 65 name a plane, also where every plane has one light and its own noise |
| Made noise, 3 to 400 planes, 3,000 stacks each | 50 % at 131 planes (the review) | 0.1 % at 3 planes, 0 of 3,000 at 12, 40, 131 and 400 |
| The 65 places with the planes 80 to 118 taken away, so that nothing sharp is left | not run | 33 of 65 still name a plane: what is left is the blurred light of glints |

The last line is its limit: **where the sharp plane is missing from the stack, it can name a blurred one.** Sizes,
weights and clamp are what the engine did; only the sharp plane is a guess, and the page says so.

[The fourth look](review-a.md) found the round fit to merge. It proved the split by size at this pit in a second way: a
faint pattern of 2 px laid into plane 83 came out at 0.65 of its strength, laid into plane 96 at 0.01. **That is one
pit and not a general cause:** plane 83 leads the 2 px size at 311 of the 160,000 samples of the place. It also
took back its own finding that `.clamped_to` misses a plane that is too dark: laid again at the pit, it is named.

**3. A window read the wrong lines of the fill's log.** A real log says `alignment` and `gpu fold` twice, for
the small pass that measures the lens's colour and then for the merge. The first was read. Now only what
stands after that pass counts, and of a pass begun again the last line. Tried on seven real logs: two with
nothing refused, two folded on the processor, two with 2 planes left without short exposures (one of them
on the processor), two with 80 planes whose short exposures stood as one shot; each was told and nothing
else (MEASURED). No real log was found of a lost card, of no covered crop, of planes laid without a map or
of a colour correction not applied; for these a line of a real log was changed to the words in the source.

**What a window still cannot know:**

- planes that moved while they were shot, and steps of the light. The check of a capture writes them beside
  the owner's cache, and a fill has an empty cache of its own, so the engine is silent;
- how well the planes are placed. 84 of 84 logs of real renders say "held-out err: NOT MEASURED", because the
  solve on what is in focus does not measure it. The bench does not call that a refusal. The sentence
  "could not certify itself" is told, but the pyramid merge never says it (by reading);
- what a step after the merge did, unless its line says NOT APPLIED. A restoration that was skipped says so and is told,
  though the window ends before it. This line said the opposite until the help's tests ran on the made beetle;
- anything of a window that was filled by hand, without `window(...)`: it says "not known".

**Small ones.** `.moved` and `.clamped_to`; "a flat fill" is gone from the words; `lost` tells which planes
could not be placed (`.unplaced`), and its page says that beside a glint a false "in the shots only" can
turn to "in both" with the right planes. **39 faults** were put into a copy of the code one at a time, and a
test caught each.

## The pages of the help

Step M0 came to main after this round, so the round's calls got their pages when main was merged in.

| Page | Why it is a call |
| --- | --- |
| `along`, `lost` | they were calls |
| `why(w, x, y)`, `written_by(a)`, `refused(w)` | new names for `w.why(x, y)`, `a.written_by` and `w.refused`, which stay. The help holds a page, a search and a line on the first screen for calls only, and these are what one looks for first |

`window`'s page says what `.refused` gives, that it is None for a window filled before it existed, and that a switch
which the engine does not know is passed on without a word (MEASURED: `STREHL_NONSENSE` in a fill is named nowhere).

**The help's tests found a false sentence of mine.** Page, manual and this record said that `w.refused` cannot know
what a step after the merge did. On the made beetle it tells that the restoration was not applied, which is such a step.
The words were mended, not the code: a step that says NOT APPLIED is told, any other is not.

`written_by` and `why` differ at one kind of pixel: planes might be chosen, and none had any weight. `why` calls it
the average; `written_by`, which has no weights from the card, calls it the weights. Its page says so.

| Check on the merged tree, with a program built from it | Result |
| --- | --- |
| `python -B scripts/test-help.py`, `BENCH_PROGRAM` set, under the lock | 41 tests, OK, none skipped. Eight new ones hold the pages against the engine and this record; 15 of 15 new wishes lead to their call |
| `python -B scripts/test-bench.py`, `test-bench-lost.py`, `test-shelf.py` | 22, 10 and 64 tests, OK |
| 39 faults, one at a time in a copy | 39 caught |
| `python scripts/shelf.py --check`; `python -I experiments/agent-toolbox-4/final/check.py .` | sound; every file ok |

**The pages were then read against the code by another reader** ("The pages, read" in [the review](review-a.md)): five
sentences were false and eight promised too much. All thirteen are changed, in words only:

- `fold` said that the haze switch did not mend filled pits. At one place of a real beetle it brought back the grain of
  about half of the flat blocks (47 %), and not that of the pit that was looked at. With `pooled` left out, `lift` is out too;
- `lost`: a plane in `.sharp` may be the blurred rim of a glint, and a spot in `.holes` is one that the master may have lost;
- `.clamped_to` is the first plane that holds the value: 19 % of the clamped values at the reader's place are held by two
  or more. `why` gives the top plane at each size, not the weights of all, and held about 13 GB, not 11;
- `written_by`: its number hides who made the sum under a clamp, and `.moved` was never compared with a whole render;
- a new build or any other switch is a new render and a new folder; an empty list of refusals is no proof that nothing was refused.

The reader's own sentence stands in all but one place: for the first line of `why` it was too long for the first screen.
The 13 GB, the 19 % and the half were measured on real stacks. The tests hold the pages to this record for the
first and the last, and on the made beetle that `.clamped_to` is the first of several. The engine's own test suite was not run again after this merge.

## A finding about the product, not mended here

Before a group of four shots is assembled, the engine checks that there is room round the picture for
shots moved by a pixel (`margins` in `pixel-shift-cmd.rs`). It counts the rows and columns that the file
has round the picture, not whether they hold light (VERIFIED in the source). A border that holds none
therefore passes as room, its black samples are read as picture, and the groups are refused later for
another reason, "witness tiles disagree locally". The render goes on by its fallback and ends with exit
0. The reader of step M0 found it on the made beetle: 16 of 16 groups. Whether a camera's file can meet
it is UNVERIFIED.

## What `lost` got wrong at first

The first measure of sharpness was a band of 1 to 4 pixels in plain light. It passed every made test and
the pit of the Sternocera, and it was wrong. At six of 14 spots of that beetle, 40 pixels a side, it
took the blurred rim of a glint in another plane for the sharpest thing there, and at three of them
called a good master invented. The crops showed it, no number did. In light bent to even noise, with a
band of 1 to 2 pixels, the sharpest plane is the right one at all 14: that of the good skin round it,
and the master agrees with it (MEASURED). The band was chosen on these same 14 spots, so they do not
prove it elsewhere. A made glint with a soft wide rim is now a test, which the old measure fails.

**On a subject the band was not chosen on**, the green scarab, 144 spots of 40 pixels in 600 x 600
pixels round (4600, 4700). At 113 of them some shot agrees with the merge over 0.7, which tells the true
plane. The sharpest plane is more than four planes off it at 9 spots, and at 26 with the first measure
(MEASURED). **Two of the 9 are errors of `lost`, not nine:** the review looked at them, and at seven the
plane that `lost` names is the sharp one and the reference is wrong, because the merge had lost the detail
there. The answer is "in both" at 98 and "in the shots only" at 15.

![Four of the 15 spots](scarab-lost.png)

*Four of the 15, 48 x 48 pixels each, green light, drawn six times larger, one light a row. Left the
plane that was named, middle the plane that agrees best with the merge (in the third row the two are
neighbours), right the merge. Window rows and columns 210, 360; 360, 110; 110, 260; 460, 410.* In the
first three rows the merge is a flat fill where the shots hold structure, so the answer is right. The
fourth is on the border: the merge has 0.45 of the detail, and the line is at 0.5. In the first two rows
the plane that is named is still a glint's rim.

So **look at the picture beside a glint**. The answer is no safer there than the plane, for it is reckoned
from that plane: at 210, 360 it says "in the shots only", and from the planes 112 to 120 alone "in both"
(the review, MEASURED). At the
pit of the Sternocera (4587, 3810), 24 pixels a side, the answer is "in the shots only" too, but the
crop there shows mostly the soft rim of the mirror beside a smooth floor: it does not prove that grain
was lost there.

`.holes`, the spots inside a larger place, named that pit and nothing else in 200 pixels round it; two
spots in 200 pixels at (1200, 8800), where the master looks good; and 167 spots in the scarab's 600
pixels, some of them true. It says where to look, and no more.

## The design says, I built

| The design says | I built | Why |
| --- | --- | --- |
| `lost(S, at, stops=)` with a stack `S` | `lost(window or folder, at)`; `stops=` belongs to `.save` | `S` comes with step P1 or S2. For a folder it needs `master=` and `map=` |
| `lost(at='grid')`, a list for the whole picture | not built, and refused by name | It would decode every shot whole. The design's table of ports puts it at S4 |
| "each depth at which the place is sharp" | `.sharp`, every plane where its detail has a hill | One of them may be the blurred rim of a glint |
| nothing | `.holes`, spots inside a place that the master may have lost | A place of 200 pixels round a lost pit reads "in both", because the skin round it is good |
| `look(w.planes, along=)` | `along(planes, line)` in a file of its own | `look` is step P1's file. It can hand `along=` on in two lines. It is exported, with a page, so that it can be used before that |
| `.written_by` | the same, folded again when first asked | The engine need not learn a new output |
| `w.why(x, y)`, `.written_by` | also `why(w, x, y)`, `written_by(a)`, `refused(w)` | so that each has a page; see The pages of the help |
| `w.why` "to your last layer" | to the merge's clamp, and it says that the rest is not told | The later steps come with S4 |

New engine command: `strehl shots`, hidden. It is read by `lost` alone.

## For round B, from the first lane that used these calls

A picture lane hunted a real fault with them, the flat pit floors of the black jewel beetle. Its record,
section 8 of `qf-pitdiscs.md`, says what it had to write by hand. In this order, before the rest of round B:

1. **`a.sizes(place)`**: for an area, the light of each size of detail, the planes it came from with their
   weights, and the sum before the clamp. The lane's whole diagnosis rests on these: the smallest sizes took
   their light from other planes than the larger ones did.
2. **A fold in Python to try a cure in**, held against the engine's on a kept window, and saying how equal the
   two are. The lane offers its `replay.py` and `cure.py` for the shelf. How far that replay is from `fold`
   is being measured by an independent reader; nothing is claimed here.
3. **Ready measures** (texture against the sharp plane, foreign light, a seam) and **a maker of blind sheets**
   with the key kept apart. Three lanes wrote their own on one day.
4. **`w.why` with a recipe and with `filled_by`.** It tells only the fold that the window was filled for, and
   the lane had to put its own folds in through a private field.
5. **`lost` from the window alone**, for a reader who may not open the folder of the shots. The placed planes
   are in the window, but they are not the shots, so it must say which of the two it compared.

What the lane found good is to stay as it is: `along` ("the best of them"), `w.planes` as an array, and
`w.wide`, without which its first pit was out of reach. Its complaint that `w.why` names plane 82 at the
second pit is about (4587, 3810), the place mended above. At the other pit (4950, 3580) the
new measure gives plane 84 as the old one did, which that lane found right; 83 or 84 at two places 10
pixels off (MEASURED, on the planes of `w.wide`, without a fold).

**`fold` does not take the PC's lock**, and now its help and the manual say so. It was left to the caller on
purpose: a fold that took a ticket of its own would wait on the lock that its caller holds, and four folds in
one hold would become four waits.

## Owed before a package

For the candidate lane. None of it is done here.

1. `strehl window`, `--keep-window` and `--window-store` are to be hidden from the command line's help, or put
   behind a Cargo feature (`shots` is hidden already).
2. A limit for the kept rectangle, and a look at the free space before a fill begins.
3. Dead `.part-` folders of a fill that was killed are to be cleared.
4. A keep that fails must not end the render that carries it.
5. The green-pair switch is to be refused by name for twelve planes.
6. `STREHL_GPU_FOLD=on` in the bench's list, so that a fill never falls back to the processor unseen.
7. The log of a failed fold is to be kept.
8. A test on the card of a fold in two pieces.
9. Rule 51's list. *Unset against the base:* a typical stack, one with short exposures everywhere, one of
   single shots; both passes; the card and `STREHL_GPU_FOLD=off`; `STREHL_FOLD_TRACE=1`. *Set against unset:*
   the smallest and the largest window, with the share of the copy, the hashes and the flush, on the slowest
   disk. *Folding:* card and processor, disk cold and warm. *Each time:* committed memory, working set, the
   card's memory, and the master's bytes on both folds.
10. One whole render with nothing asked, its bytes against the base. That a default render reaches none of the
    new lines was read twice and never run.
11. `strehl shots` is hidden from the help, but an installed build runs it, and offers it for a mistyped name.
    By rule 51 that is reachable from an installed build. So `shots`, `window` and `--keep-window` need their
    timings, or one Cargo feature that a package leaves out.
12. The full look at an old window before a render: some seconds of reading, once, and only where a window is
    already kept. It has not been timed.
