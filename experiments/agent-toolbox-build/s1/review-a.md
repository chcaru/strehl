# Review of round A of step S1: `lost`, `written_by`, `w.why`

Read at 564e424e1, with the lane's `strehl-r5.exe`. Folds on the reviewer's own window of the black jewel
beetle: 131 planes, 20 million values; "the place" is the 800 pixels in its middle. Pass lines were written
before the results. No render, no fill. Scripts and logs: `s1_*.py`, `s1-*.log` in the reviewer's scratch.

## Verdict: fit to merge after three small changes, all in Python

`written_by` is true to the engine at every value under the default clamp, and wrong under another one. A
window does not say that its merge was folded on the processor. `w.why` calls a blurred mirror "the sharp
plane" at the very pit the next lane works on, and finds a sharp plane in plain noise.

## (b) `written_by`

**True, value by value (MEASURED),** on the card and on the processor. Called "lower clamp" and not the darkest
plane, or "upper clamp" and not the brightest, bit for bit: 0 values. Label against the unclamped sum and the
131 planes, read with the reviewer's own reader: 0 differ. The two folds give the same bits, with and without
the haze switch, with and without the clamp.
**It can say so of a value the clamp did not write**, when the recipe carries `STREHL_HULL=per-level` (the
processor takes it). Then every value is called clamped, and 76 % of them equal neither the darkest nor the
brightest plane (MEASURED).
**Where two parts acted, only the clamp is named**, rightly: it is the last step. `a.chosen` tells the rest.

**What the pit lane must know (MEASURED on this window, at the place):**

1. *The label alone convicts nobody.* The lower clamp wrote 47 % of all values, 23 % with the haze switch.
   The record's "99 % at the pit, 0 and 0.3 % on good skin" is a few picked spots.
2. *Clamped is not flat.* Of 304 blocks of 24 pixels that it wrote over 90 %, 40 keep two thirds of the sharp
   plane's grain or more. But flat is nearly always clamped: only 2 of the flat blocks have little clamp.
3. *It is the last hand, not the first cause.* The sum lies 46 DN under every plane at the median, and 28 % of
   all sums are below zero. At the pit (4950, 3580) it is 500 DN too low where the merge has 58. Without the
   clamp there would be black holes: the sum's light is wrong first.
4. *In 65 % of the 172 flat blocks the sum still held the grain*, and the clamp wiped it out. In 35 % the fine
   sizes had lost it too, or the block's sharpest plane is a glint's rim. The haze switch, clamp left in,
   brings 47 % of them back, but not the pit (4587, 3810), seen by eye.
5. *How far the sum fell is not told*, so a touch (3 % moved by less than 1 DN) looks like a wipe-out.

Cannot be judged: whether a window's unclamped sum equals a whole render's. `w.worst` compares after the clamp,
which hides any error below the darkest plane.

## (a) The two findings again: mended

Twelve new edits (MEASURED): eight of the list, two of its hash, `planes.bin` too long and too short. The engine
refused all with exit 1, and one turned bit by its plane's number. Python refused eleven: it opens a window
whose `planes.bin` is too long, and the engine then refuses the fold.

**A window of form 2.** The engine says "of another form; fill it again". Python says "window.sha256 is
missing", which sounds like damage. `window(...)` never meets the old folder, since form and program are in its
name (by reading): it fills a new one, the old 6 GB stay for good, and nothing says so.

## (c) `lost` on the scarab: a better plane and a weaker answer than its record says

Ten of the 113 spots by lot, by eye at five times. The answer is right at nine; at the tenth ("in both", 0.65)
the merge has lost the grain of the skin beside a glint. The plane is the sharp one or close to it at nine; at
one it is about three off, beside a glint.

**The nine "more than 4 off" were judged by the wrong reference**, the shot most like the merge. By eye `lost`
named the sharp plane at seven of them, and the *reference* is the blurred shot, because the merge had lost the
detail. Two are wrong (rows and columns 210, 360 and 360, 110), both a glint's blurred rim: 2 known errors, not 9.

**"Trust its answer more than the plane" fails beside a glint**, for the answer is reckoned from that plane. At
210, 360 it says "in the shots only"; from planes 112 to 120 alone it says "in both" (MEASURED). The page
warns of the plane and of `.holes`, not of the answer. `lost` is also silent on planes that could not be placed:
`shots.json` lists them, `lost.py` never reads the list.

## (d) `w.why`: the pass line is not met

**At the real pit (4587, 3810)** it says "the finest detail is in plane 82" and "2 px: most from plane 83, 1
plane from the sharp one". By eye planes 94 to 96 show the floor's grain, and plane 82 is a blurred mirror. The
story turns the fault round: the merge took its finest size from a wrong plane, and is told right.

| Planted in 40 real planes, nine pixels each (MEASURED) | What it said |
| --- | --- |
| Fault: the sharp planes blurred away | Right: none of them is named |
| Fault: a far plane with a false, stronger copy | Right: that plane, with 63 to 100 % of the weight |
| Fault: one plane 60 % too dark | **Missed:** "the darkest plane's value", not which plane |
| No fault: one plane 40 DN lighter; two planes the same | Right, both |
| No fault: smooth skin, noise alone | **Wrong at 8 of 9:** "the finest detail is in plane 114"; "most from plane -1, 115 planes from the sharp one, with nan% of the weight" |

On planes of equal noise and nothing else its rule, 1.5 times the middle plane, finds a sharp plane at about 6 %
of pixels with 12 planes, 15 % with 40, and **half of them with 131** (MEASURED).

## (e) What a window still swallows

A real log prints `gpu fold` and `alignment` **twice**, for the colour preview and then for the merge, and
`_refused` reads the first. On a real log with one line changed at a time (MEASURED) it says **nothing** of: the
merge folded on the processor; the card lost and the pass begun again on the processor; no fully covered crop; a
placement that "could not certify itself"; short exposures given up; the colour correction not applied. If only
the *preview* fell back, it says that the card did not fold, which is false. By reading, it also drops planes
that moved, light steps and demoted highlight groups. The lane's test uses a log with one `gpu fold` line.

## (f) `strehl shots`, (g) unset bytes, (h) help, (i) the unsteady test

**(f)** It decodes one shot of each plane, cuts the place out and writes two files into `--out`. `strehl --help`
does not list it, but an installed build runs it, and offers it when a name is mistyped. For rule 51 that is
"reachable from an installed build": timings, or a Cargo feature that a package leaves out. Before a package.
**(g)** VERIFIED by reading the diff: a default render reaches no changed line but the list of commands. One whole
render is owed before a package, not before this merge.

**(h)** Only `lost` has a page: all its lines are there, its defaults are the code's, "Changes: nothing" is right.
Its example needs `made_stack` from another branch and was not run. `window` and `fold` have pages on
`impl/tb-build-m0`, which conflicts with this branch in `scripts/bench/__init__.py`; `written_by`, `w.refused` and
`w.why` must be put into them by hand. `along` is exported and has no page.

**(i)** Older than this round. In the failing log a second test fell too, one that merges for real: "glint layer: 3
planes of 77 x 59 for 4 of 137 x 95". The first is the unsteady test's layer: both use the one place that the
program shares, and only one takes the lock (VERIFIED from log and code). 60 runs of both did not repeat it.

## Changes, most important first

1. **BLOCKS THE MERGE.** `w.why`: a line for "sharp" that grows with the number of planes, tested on noise alone
   at 131; never plane -1 or nan; beside something bright, that its sharp plane may be a glint's rim.
2. **BLOCKS THE MERGE.** `written_by` refuses when the recipe's `STREHL_HULL` is not the default.
3. **BLOCKS THE MERGE.** `_refused` reads the last `gpu fold` and `alignment` lines, and "again on the CPU fold";
   its test takes the shape of a real log.
4. CAN WAIT, but before the pit lane leans on it: how far the clamp moved each value, and which plane was the
   darkest. "A flat fill" goes: at a real spot the clamp wrote the sharp plane's own value.
5. CAN WAIT: `lost`: the page on answers beside a glint, the planes it did not see, the record's nine errors.
6. CAN WAIT: the other lines of (e); Python names an older form, and says which old windows can go.
7. BEFORE A PACKAGE: one Cargo feature for `window`, `--keep-window` and `shots`; one whole render.

## Fourth look, at 74eaf3dcb: fit to merge now

**(a) The three blockers are gone (MEASURED, own plants).** *`w.why`:* smooth skin names no plane at 9 of 9 pixels,
with no -1 and no nan; my own noise at 12, 40 and 131 planes names none in 60 tries each. The blurred, lighter and
twin plants read right. With the false copy it now names the true plane at 5 of 9, and says that the merge took
its fine sizes from plane 80. *`written_by`:* refused under `per-level`, `unclamped` and in a window filled so;
answered under the haze switch and a plain `input-range`, 0 wrong labels of 1.9 million. *`_refused`:* seven
changed lines of my real log are read right; the log as it was gives nothing.
**A correction of (d).** My "one plane too dark" was void: that plane was never the darkest there, so "Missed"
was not shown. Laid again at the pit, half as light as any other plane, it is named wherever the clamp acted.

**(b) The split by size is true of the engine, at the pit (4587, 3810) (MEASURED).** A second way: a faint pattern
of one size, 0.5 DN, was added to one plane, the place folded without the clamp, and the part that came out read.

| Pattern | Plane | Came out | `w.why` says |
| --- | --- | --- | --- |
| 2 px | 83 / 96 | 0.65 / 0.01 | plane 83, 66 % |
| about 32 to 64 px | 95 / 83 | 0.18 / 0.005 | plane 95, 28 and 18 % |

Over the whole place, where more than half of a plane's 2 px pattern came out, `w.why` names that plane at 96 to
98 % of the samples. The clamp's sentence is right to its last digit by my reader: 20.6, 371.5 and 146.8 DN,
planes 1, 85 and 11. This is one pit: plane 83 leads the 2 px size at 311 of 160,000 samples of the place.
**(c)** Its limit does not make it unsafe: sizes, weights and clamp are what the engine did, and only "the sharp
plane" is a guess. The page should say so, and: "it cannot know that the sharp plane is missing. Look at the plane
it names before you trust the distances from it."

## The pages, read, at 36e59aafd: five false sentences first, then fit to merge

All seven examples run as typed and show what is promised. `test-help.py` 38 of 38, `test-bench.py` 22 of 22,
`test-bench-lost.py` 10 of 10. The merge of main is whole (MEASURED): one refusal names both missing names; a
refused switch has its kind in front of the engine's words (four kinds tried); an edited list and a turned bit are
refused and filled again to the same bits; the clamp's calls refuse and answer as before. `along`: nothing false.

| Page | Says | Should say |
| --- | --- | --- |
| **`fold`, FALSE** | On real beetles it did not mend pits whose floor was filled. | At one place of a real beetle it brought back the grain of about half of the flat blocks, and not that of the pit that was looked at. |
| **`fold`, FALSE** | 'pooled': sharpness judged over a neighbourhood (left out only with on='processor'). | 'pooled': sharpness judged over a neighbourhood (left out only with on='processor', and then 'lift' is out too). |
| **`lost`, FALSE** | `.sharp` lists every plane at which the place is sharp: two may be two surfaces. | `.sharp` lists every plane where its detail has a hill: two may be two surfaces, or one is the blurred rim of a glint. |
| **`lost`, FALSE** | `.holes` lists the spots of 24 pixels that the master lost | `.holes` lists the spots of 24 pixels that the master may have lost |
| **`why`, FALSE** (19 % of clamped values had two such planes or more) | and .clamped_to the plane whose value that is. | and .clamped_to the plane whose value that is, the first where several hold it, None where no clamp acted. |
| `why` | its planes, their weights, and the last clamp. | the plane with the most weight at each size of detail, and the last clamp. |
| `why` | the plane with the most weight, its share | the plane with the most weight or -1 where none had any, its share |
| `why` (measured: 13) | it held 11 GB of memory | it held about 13 GB of memory |
| `written_by` | -1 where it did nothing. | the first where several hold it, -1 where it did nothing. Where the clamp wrote, the number hides who made the sum under it: a.chosen tells. |
| `written_by`, add to Cannot | | Nor was a.moved ever compared with a whole render: w.worst compares after the clamp. |
| `written_by`, example | white where each of the four wrote | white where each of the four wrote, a colour where it wrote only some colours |
| `window`, Costs | The same call finds it again at once. | The same call finds it again at once. A new build of the program, or any other switch, even one the engine does not know, is a new render and a new folder. |
| `print(w)`, empty list | Nothing was refused in the fill. | Nothing that help('refused') looks for was seen in the fill. |
