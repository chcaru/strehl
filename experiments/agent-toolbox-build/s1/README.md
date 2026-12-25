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
away, so that the next call asks the engine. The form on disk is now 3. Windows of form 2 are refused
and filled again.

**A window says what the engine refused while it was filled:** four-shot groups refused and what became
of them, planes that could not be placed, a fold that fell back to the processor. It says so aloud
whenever `window` opens it, in `print(w)`, in `w.refused` and at the end of `w.why`. The facts come from
the engine's log and its record of the groups, and lie in `fill.json` beside the window. If the engine
did not say, or nobody wrote it down, the window says "not known". `w.worst` is None where the window is
the whole picture: nothing was cut off there, so a distance of 0 would prove nothing.

**`lost(where, at)`** lays the sharpest shot, its two neighbours and the master side by side and gives
one of five answers. The shots come from a new hidden command, `strehl shots`, which decodes one shot a
plane and cuts the place out where the render's own map says; it corrects and merges nothing.

**`fold(w).written_by`** names, for each value, the weights, the average of all, the lower or the upper
clamp. The clamp is the merge's last step, so it folds once more without it: where the two differ, the
clamp wrote.

**`w.why(x, y)`** tells one pixel in words, from the planes to the clamp.

**`along(w.planes, [a, b])`** cuts the planes open along a line, one row a plane.

## The checks

Engine: a release build of the round's code; the lines on refusals and the test suite are from the build after main was merged. Each line
was run by the author; the review is still to come.

| Check | The input that makes it fail | Result |
| --- | --- | --- |
| An edited list is refused by the engine itself: two planes changed over, a noise list times 16, a plane dropped, thresholds times 3 | The second reading folded all four with exit 0 on the build before, up to 9,006 DN off | PASS, exit 1 each time; the same window untouched folds, exit 0. MEASURED on the made beetle |
| The same in Python, and the next call fills again | The code before opened it: three tests failed | PASS |
| `planes.bin` cut to two thirds | Before: "failed to fill whole buffer" | PASS: "holds 93333333 bytes and should hold 140000000: 6 of 16 planes are cut off, from plane 10 on" |
| One bit turned in a plane; the plane is read, `window` is called again | Before, the fill said "kept already" and left the damage | PASS: refused, filled again in the same folder, all planes sound, nothing left beside it |
| A window tells of refused groups, unplaced planes, a fold on the processor | Three tests failed on the code before: it said nothing, and `w.worst` read 0.0 | PASS |
| The same with the engine: the made beetle with no light in its border | the same beetle with 4 lit pixels there | PASS: "16 of 16 four-shot groups were refused and 16 rebuilt from where the shots landed", with the reason, aloud, in `print(w)` and in `w.why`; with the lit pixels "Nothing was refused". MEASURED |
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
four full runs; alone it passed 5 of 5 times, with its module 6 of 6. That other tests change a setting
of the whole process under them is ARGUED, not shown.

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
(MEASURED). The answer is "in both" at 98 and "in the shots only" at 15.

![Four of the 15 spots](scarab-lost.png)

*Four of the 15, 48 x 48 pixels each, green light, drawn six times larger, one light a row. Left the
plane that was named, middle the plane that agrees best with the merge (in the third row the two are
neighbours), right the merge. Window rows and columns 210, 360; 360, 110; 110, 260; 460, 410.* In the
first three rows the merge is a flat fill where the shots hold structure, so the answer is right. The
fourth is on the border: the merge has 0.45 of the detail, and the line is at 0.5. In the first two rows
the plane that is named is still a glint's rim.

So: **trust the answer more than the plane it names**, and look at the picture beside a glint. At the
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
| "each depth at which the place is sharp" | `.sharp` | as written |
| nothing | `.holes`, spots inside a place that the master lost | A place of 200 pixels round a lost pit reads "in both", because the skin round it is good |
| `look(w.planes, along=)` | `along(planes, line)` in a file of its own | `look` is step P1's file. It can hand `along=` on in two lines. It is exported so that it can be used before that, and needs no page of its own once `look` has it |
| `.written_by` | the same, folded again when first asked | The engine need not learn a new output |
| `w.why` "to your last layer" | to the merge's clamp, and it says that the rest is not told | The later steps come with S4 |

New engine command: `strehl shots`, hidden. It is read by `lost` alone.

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
10. The full look at an old window before a render: some seconds of reading, once, and only where a window is
    already kept. It has not been timed.
