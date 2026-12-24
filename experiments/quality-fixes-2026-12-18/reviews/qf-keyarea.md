# Review of qf-keyarea: Keep and Black areas for the ground key

Independent review of lane `qf-keyarea` ([../qf-keyarea.md](../qf-keyarea.md), branch `impl/qf-keyarea`,
head `2c1af25c6`, base `6db5aa103`). Ledger row `quality-fixes-qf-review-keyarea-2026-12-23`. The
author's worktree, builds and scripts were read only. The release build used here is this review's own,
of the final commit: command line `57eb77528c77c6bd`, desktop `eb9d7a137e2e978a`, against candidate 26,
the installed build (`fc01530b56dd074d`, `6a674cd2ca852d65`). Every run used scratch copies, a scratch
library and scratch settings. Four of the five photographs are ones the author did not use. Numbers are
in [qf-keyarea/result.json](qf-keyarea/result.json), scripts in
[qf-keyarea/scripts/](qf-keyarea/scripts/). Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.
Codes are of 65,535 unless said otherwise.

## Verdict

- **Fit to join main as it stands.** No picture the owner has changes, nothing outside an outline moves,
  and inside a Keep area the picture is the one without the key. It merges with main without a conflict.
- **Not yet fit to be installed.** Between it and an install stand the timings of rule 51 (section 7),
  two mended scripts to take them with, and one small change on the screen: the row of regions must wrap
  (section 6), because this tool brings the owner to three regions at once.
- **Wanted soon, not a condition:** four tests, and a guard for a region name used twice (sections 1 and
  5).

## 1. What the owner already has

**No areas file (MEASURED).** Candidate 26's command line against this build's, same photograph, same
edits:

| Photograph and develop | Files | Result |
| --- | --- | --- |
| Rusty scarab, ground key, his develop | HDR, Web | equal, whole files |
| Green scarab, ground key, Relief 1 | HDR, Web, 16-bit TIFF | equal, whole files |
| Moth, key seeded on opening, Relief 1, regions drawn without a choice | TIFF | equal |
| Rusty scarab, plate turned 7 degrees, Relief 1, regions drawn without a choice | TIFF | equal |

This settles the byte question the author left open: the gain applied row by row writes the same bytes.
The desktop's own view agrees too: with Relief 1, off and 1 again, three previews equal candidate 26's.
No areas file is made.

**Older and newer build in turn, on the final commit (MEASURED).** Candidate 26 opens a photograph with
three areas without a warning, saves a changed exposure and leaves the areas file byte for byte. Its
Print file equals this build's with the areas file taken away. Opened here again, the areas and the new
exposure are both there.

**What happens to the choices (MEASURED unless said):**

| Done | The areas file |
| --- | --- |
| Regions reordered, in the list or as layers | unchanged, and the picture is the same |
| Region deleted | its choice goes, the others stay; undo brings it back |
| Version saved, later restored | the version has a copy of its own, and all choices come back |
| Photograph copied or renamed in the library | the desktop has no such action (DERIVED from a search of the code) |

**One hole in the round trip (MEASURED).** The file knows a region by its name inside the file only. The
Duplicate button names a copy `region-copy-1`, the lowest number free, in older builds too. If candidate
26 deletes a region called `region-copy-1` that carries Keep, and then makes another copy, the new build
gives Keep to the new region, elsewhere on the photograph, and says nothing. It needs a return to the
older build, so it is rare. A line in the file with the outline's corners, compared on opening, would
close it.

## 2. Outside an area

Three photographs with contrast 20, vibrance 50, saturation 10 and the owner's own saved Adaptive curves,
and three areas each (the Sternocera has no Adaptive). Restore highlights acts when those curves are
measured, from the master; the file does not say whether it was on, and it was not measured again here.
The picture with the areas was compared with the same one without them:

| Arm (MEASURED) | Pixels changed inside | Pixels changed outside |
| --- | --- | --- |
| Rusty scarab, Relief 1 | 1,960,360 | 0 |
| Dragonfly, dark key | 18,542,547 | 0 |
| Dragonfly, dark key, Relief 1 | 18,925,270 | 0 |
| Moth, key seeded on opening, Relief 1 | 4,262,306 | 0 |
| Sternocera, key seeded on opening | 1,083,216 | 0 |
| Rusty scarab, plate a quarter turn, Relief 1 | 1,748,370 | 0 |
| Rusty scarab, plate turned 7 degrees, Relief 1 | 1,853,899 | 0 further than 4 px out |

"Outside" begins at the outline itself, because the edge lies wholly inside. The 4 px of the last arm
are the resampling of a tilted plate. I found no arm in which something else moves. "Measure again"
takes the master picture alone, so an area cannot reach it (DERIVED from its signature; the button was
not pressed).

## 3. Inside and at the border

**Inside, Keep is the picture without the key (MEASURED).** Where an area's share is whole, the largest
difference from the export with the key off is 1 code, in eleven areas on four photographs, with Relief 1
on three of them. The author's worst place (x 4687, y 1003 on the dragonfly) is one pixel in a fine
glint. At native size, at four times and lifted 3 stops I cannot tell
[Keep](qf-keyarea/crops/author-worst-keep.png) from
[the key off](qf-keyarea/crops/author-worst-key-off.png). The same holds at nine places of my own.

**What it gives.** On the dragonfly's wing it brings back veins, cells and a grey membrane
([key alone](qf-keyarea/crops/wing-key.png), [Keep](qf-keyarea/crops/wing-keep.png)). On the black
thorax of the Sternocera it gives back 688,382 px and nearly nothing to see, even lifted 3 stops
([key](qf-keyarea/crops/thorax-key-lifted.png), [Keep](qf-keyarea/crops/thorax-keep-lifted.png)): that
skin is almost black in the photograph itself. The tool is worth most where the key took grey skin.

**The border (MEASURED).** I looked for steps that neither the key alone nor the key off has, after a
lift of 3 stops, over 5.1 million edge pixels:

| Photograph | Largest extra step, Keep | With a Black area over it |
| --- | --- | --- |
| Rusty scarab | 0.15 of 255 | 94 of 255: one glint, dimmed half way |
| Moth | 0.11 | 2.2 |
| Dragonfly | 16.3 | 16.3 |

The worst place is x 7375, y 2315 of the dragonfly
([lifted 3 stops](qf-keyarea/crops/border-worst-lifted.png)): a blue cell fades into black over the
edge's width. There is no line, ring or collar, and no disc round bright specks. The 94 is a bright
glint lying on Black's own edge; it dims, and no seam shows.

**A careless area.** Ground inside a Keep area is no longer 0. How much that shows depends on the
ground:

| Careless area over true ground (MEASURED) | Brightest channel, median, of 255 | 95 % below |
| --- | --- | --- |
| Sternocera | 0.2 | 0.4 |
| Moth | 0.6 | 0.7 |
| Rusty scarab | 1.4 | 1.7 |
| Dragonfly, dark key | 6.6 | 30.0 |

On the three clean grounds nobody would see it as exported
([lifted 3 stops](qf-keyarea/crops/careless-keep-lifted.png),
[key alone](qf-keyarea/crops/careless-key-lifted.png)). On the dragonfly it shows, and then he sees it
while drawing.

**Is it shown clearly enough?** With Clipping on, yes: the green could not be plainer
([350 px of the screen](qf-keyarea/crops/careless-marks.png)). With Clipping off, only a small grey line
says "ground inside is not black" ([1680](qf-keyarea/crops/panel-keep-1680.png)). It stands there for
every Keep area, right or careless, so it will soon not be read (ARGUED).

**Is there a cure? A promising one, not a cheap one (MEASURED on finished exports).** I tried the rule the
brief names: inside Keep, black that is joined to the open ground outside stays black. "Joined" means by a
passage at least about 40 px wide, and "open ground" a patch of 500,000 px or more.

| Area | Careless: share it would keep black | Careful: share it would keep black |
| --- | --- | --- |
| Cyphogastra (author's areas) | 99 % | 0 % |
| Rusty scarab | 99 % | 99 % of 11,504 px, and rightly: my outline had strayed on to ground |
| Dragonfly, my areas | 81 % | 0 % |
| Moth | 60 % | nothing given back |
| Sternocera | 64 % | 0.7 % |

So it takes most of the spill and leaves the skin. Three things speak against asking for it now. I chose both
numbers after seeing these photographs. They matter: with passages of any width the Sternocera loses 40 %
of its given-back skin again, and with patches of 2,000,000 px the moth's ground stays in. And it makes each
pixel's share depend on the whole photograph, which costs time in the view and in the export. By hand, with a
warning, is the right size for this join (ARGUED). The rule is worth a small lane of its own, first as the
warning: "ground inside is not black" shown in the warning colour only when the rule finds ground, or the green
marks put on by themselves then. A wrong answer costs nothing there.

## 4. Relief's second field

**Without a Keep area it is never built (VERIFIED in the code, MEASURED by breaks).** `relief()` asks
`KeyAreas::kept` first, which is empty without an effective Keep area, and `relief_want` names only the
one field. Two breaks of mine in the second field were caught by one and by three tests. Without an area
an export with Relief 1 peaks no higher than candidate 26's (3.3 against 3.5 GB, one run each).

**What it costs in memory.** Peak private memory of a full-size TIFF export: 3.3 to 3.5 GB without an
area and 4.4 to 4.5 GB with Keep (dragonfly, Relief 1, four runs of each, MEASURED). So the first Keep
costs about 1 GB more at the peak. The author's 241 MB is what a field holds afterwards. The peak is
what rule 51 asks for, and the record does not have it.

**Can a stale one be used? No (DERIVED).** Its key is the photograph's identity, the healed spots, the
glints, the cleared dots and the strength, with the ground key left out because it is off. It must not
depend on the areas, and does not: they only blend it. The cache lives in memory alone, so the running
program is part of it by nature (rule 52). A new photograph has a new identity, and an old build of the
field stops when it is no longer wanted. One small waste: a cleared dot rebuilds the second field too,
though the picture without the key does not use the dot.

## 5. Do the tests fail when the tool is broken?

Sixteen breaks of my own, in places the author's list does not name, one at a time with the tests of the
crate they are in (MEASURED).

- **11 are caught:** an edge left out of the fast rows, Keep skipped too early, a hidden region that
  acts, the last rows lost, a brush's edge by the wrong radius, the second field read at the wrong place
  of a view, the second field built with the key, a hidden region acting in the preview, a removed
  region's choice kept, a version saved without its areas, and the agent's develop command dropping
  them.
- **5 are not caught**, each with the whole suite of its crate (169 or 2,097 tests). The code is right in
  all five today; nothing would tell if it broke.

| Break | Weight |
| --- | --- |
| A recovery record read back without its areas | a test is wanted: it is read after a crash |
| Duplicate drops the choice | a test is wanted: it is a button he presses |
| A queued Start of a photograph that is not open drops the areas | a test is wanted |
| A repaired stack loses the areas | a test is wanted |
| A long ellipse's edge computed with its two radii exchanged | small: only the edge's width inside changes |

The third was hidden at first by another test that failed in that run,
`a_pan_shows_prefetched_tiles_at_once_and_develops_only_new_ones`. With the break left in, that test
passes alone (MEASURED), and it uses a recipe without areas: it is a second test that a busy PC can fail
(ARGUED).

**Senseless input (MEASURED on the desktop, and by tests of my own that are not committed to the
code).**

| Areas file | What the desktop does |
| --- | --- |
| zero bytes, a list, 2 MB of blanks, an unknown choice, 500 areas, one region twice | opens, areas off with a word, the file kept byte for byte, other edits saved |
| a region that does not exist | opens; the dead line goes at the next choice |
| a later build's extra field | opens; the field is written back |

A region of one point, a line, a needle and a speck touch nothing and do not hang. A figure of eight, a
spiral and the whole photograph work. On six random outlines the share equals that of the exact distance
to 0.00001. A recipe with 500 regions is refused by the limit of 128 that was there before.

**The test the author reported.** `a_run_injects_due_events_at_their_targets_and_writes_once` did not
fail by itself on the base `6db5aa103`: once plain, and 60 times with eight busy programs beside it, all
passed (MEASURED). It sleeps 20 ms and must wake within 30. With that sleep made 45 ms, as a slow moment
of the PC would, it fails on the base at the assertion "the scrub is not due yet" (MEASURED). The lane
changes neither the test nor what it tests (VERIFIED). So it is a weak test and not this lane's fault
(ARGUED).

## 6. The desktop

- **The row (VERIFIED on screen)** is readable at 1680 and at 1280 px, square and ruled like its
  neighbours.
- Undo, redo, a later session, a version and a deleted region behave (section 1).
- **Desktop equals command line (MEASURED)** with three areas, Relief 1 and Adaptive on the final
  commit: Web 2,713,425 bytes and Print 361,310,458 bytes, equal whole files.

**The row of regions does not wrap.** With three regions the switch "Adjusting" is wider than the panel,
and the whole panel is cut at the right: the name of the third region, and the numbers and half the
sliders of the right column (Contrast, Shadows, Blacks, Tint, Saturation), at 1680 px as at 1280
([1280](qf-keyarea/crops/three-regions-1280.png)). It is no fault of this lane: candidate 26 does the
same ([candidate 26](qf-keyarea/crops/three-regions-candidate-26.png)) (MEASURED). But this tool makes
it an everyday case, since two wings and one Black area are three regions. The Key, Keep, Black row
itself stays in view. With two regions of short names all fits.

**The two scripts that were never run.** Run here without reading a time:

- `toggle.py` stops at its first preview. It asks for 2048 px, and the desktop takes 64 to 1024. With
  1024 the row does toggle: three different pictures for Key, Keep and Black, and the same three the
  second time.
- `smooth.py`'s two corner arms do not do what they say. (1) After the zoom the press no longer meets
  the corner: the whole region moves, by about 7 px. (2) While a region is dragged only its outline
  moves. The picture is developed once, when the button is let go (VERIFIED in `edit-regions.rs`: the
  draft is not the recipe). So "every step moves what the key leaves" is not true, and the arm would
  call the tool smooth without having measured it. (3) The path ends where it began, so a corner drag
  alone changes nothing.
- Its lasso arm does draw a region, and its other arms zoom and pan. Its "today" must be candidate 26.

## 7. What must be timed before an install

The author's list, with what is missing in bold:

1. Zoom and pan in Develop: candidate 26, this build without areas, with two Keep and a Black, with
   Clipping on.
2. Relief 1 without an area, against candidate 26: export and view (the gain by rows).
3. The first Keep with Relief on: time and **peak memory** of the second field.
4. **A Relief strength change while a Keep area is in effect: two fields are built each time.**
5. **From letting go of a moved corner, or a finished lasso, to the finished picture**, with and without
   Keep. This replaces the corner arms.
6. The switch between Key, Keep and Black (`toggle.py`, mended).
7. Full-size export with and without areas, **HDR as well as TIFF, on a photograph with a ground key and
   on one with a dark key**, **with a lasso of 256 points and with a long brush stroke**.
8. Clipping's marks with a Keep area.
9. **Going back and forth between two photographs with Relief and Keep: two fields each is 964 MB
   against the cache's 640, so they are built again and again** (DERIVED).

None was taken here. The runs above were for bytes and pictures.

## Asked for

Before an install, smallest first:

1. `toggle.py`: 1024 instead of 2048, and candidate 26 in both scripts.
2. `smooth.py`: item 5 above in place of the corner arms.
3. The row of regions wraps, or shortens, so that the panel keeps its width.
4. The timings, on the root's word.

Wanted soon: the four tests of section 5; the warning of section 3 that speaks
only when ground is inside; the outline's corners in the file; the peak memory in the record.

## Limits

- The same dead insects on black, one camera, one lamp. No light ground, no glossy ground.
- "Measure again" and the older build's Duplicate button were not pressed; the first is derived, the
  second was done through the agent's command with the name the button gives.
- No timing and no smoothness was measured.
- **A machine fault during the review, not a finding.** Three jobs started within two minutes, two of
  them this review's, stood still in a kernel wait, could not be ended, and ended by themselves after
  five to seven minutes. A fresh copy of the same export ran in seconds. Disks and the system log showed
  nothing. One export and one unpacking of sources ran across it; both were done again, and the export
  is the same picture. Section 1's exports had ended before it.

## Second look at c3eb05257

2026-12-24. The author's answer to this review: branch `impl/qf-keyarea` from `0a20cee6a` to
`c3eb05257`. Builds of my own from those sources: command line `b5391b9f66dcd589`, desktop
`7b5d3ce2766cea5c`. The author's programs were not used. No time was taken. It merges with main
`d213f15da` without a conflict.

**Verdict: fit to join and, once the timings pass, fit to be installed.** Four readings must be added to
the table of the timings, because its own limits cannot fail on what they are there for. They need no
change to the author's scripts: `scripts/extra-limits.py` makes them from the samples the run keeps.

### The timings: do they measure what they say?

The clock starts and stops at the thing named in all ten (VERIFIED in the scripts, and for "today" of
timing 1 MEASURED here). I read the author's `--check` logs and did not run those checks again; the four
counts of maps and the drag are measurements of my own.

| | What starts and stops the clock | Same work for candidate 26 and this build? |
| --- | --- | --- |
| 1 | an input is due; its frame is out. Right. | Yes. After one straight drag of the zoomed photograph both builds show the same picture (largest difference 1 of 255), and 48 % of it differs from the undragged one. So the drag does move candidate 26's view. |
| 2 | the button goes up, the last event of the script; the last unfinished frame is over. Right. | No arm of candidate 26. |
| 3, 6 | a change is sent; its finished 1024 px picture is there. Right. The start of the small client is inside, for every arm. | Yes: the same pictures. |
| 4, 7, 8 | the program starts; it has ended. Right. | Yes: the same files. |
| 5 | as 3, once in a program's life. Right. | Yes: the same picture. |
| 9 | the button goes up; the frame that uploads the marks. Right. | No arm of candidate 26. |
| 10 | the other photograph is asked for; its picture is there. Right. | Yes: the same pictures. |

**The next faults are in the judging, not in the clock (MEASURED with the author's own `judge` on
made-up samples, `scripts/limits2.py`):**

- **Timing 3 puts Key, Keep and Black into one median.** Any one of the three can take five times as
  long and the table says "within the limit": four slow samples of twelve do not move the middle one.
- **Timings 2 and 9 allow a whole pair of maps that is never built.** The record says Keep builds one
  more pair there. It does not: with a Keep area and Relief 1 a moved corner builds no map (MEASURED, 0
  twice), and the marks' second picture uses the first field (DERIVED: the areas are not in its key). So
  a build that did make the maps again at every moved corner, the very fault to look for, would pass.
- **The lasso of timing 2 is held against nothing.** Ten times as long passes.
- **Small: timing 1 rests only 1.5 s after the wheel; the other scripts rest 6.** On a busy PC candidate
  26 still had one column of tiles unsharp after 3 s, once; at 8 s both builds show the same picture, no
  pixel different. "Today" does not write whether it is sharp, so its drag may begin too early, which
  would flatter this build. Six seconds there too would settle it. In the quiet slot it is unlikely
  (ARGUED).

The limits for the four readings, set here before any figure is seen: each choice of the switch over an
exposure change, a moved corner with Keep over one without, and a lasso over a moved corner with Keep,
each by more than 25 % and 0.1 s; the marks with Keep over those without by more than twice and 0.1 s,
for they develop two pictures. The lasso's arm holds three areas and the corner's one, so a little over
the limit there is a reason to look, not to refuse.

**Is what remains a fair comparison under rule 51? Yes (ARGUED).** Everything he does today is timed on
both builds: moving the view, changing a slider, Relief, a change of photograph, every export. The fold
is not touched, so its passes need no timing for this lane. What is missing: letting go of a region (2)
and the marks (9) have no "before". The development behind both is the one timing 3 compares, and
without a choice the lane adds an empty list to it. A candidate 26 with the trace commit `bde5ee8cf` and the
start word that selects a region would close the first, should timing 3 show anything odd.

### The regions' row

Drawn with three and with six regions of long names, at 1280 and 1680 px, the six also with the tool's
own row under them: square, ruled, nothing cut, the right column of sliders whole ([three at
1280](qf-keyarea/crops/second-rows-3-1280.png), [six at 1680](qf-keyarea/crops/second-rows-6-1680.png)).
Rows share a line. A name longer than the panel ends in an ellipsis. Long names stand one to a row, so
the right edge is a staircase; that is honest and readable.

### A choice and its outline

Candidate 26 changed scratch copies of the rusty scarab (three areas), then the new build opened them.
In every case candidate 26 opened without a warning, saved its own edit, and left the areas file byte
for byte (MEASURED).

| What candidate 26 did | The new build |
| --- | --- |
| deleted a region and made another with its id | the new region gets nothing; the other two keep theirs |
| moved a region as a whole | that choice is dropped, the others stay |
| moved one point of 133 by 3 px | dropped |
| exchanged two outlines | both dropped, the third stays |
| turned the list round | all three stay |
| new name, feather and exposure for a region | all three stay |

Opening writes nothing. The next edit takes the dropped line out of the file, and then it opens in
silence.

**Is it acceptable that a region only moved loses its choice? Yes (ARGUED).** The file cannot tell a
moved region from a new one, a wrong Keep puts grey on black ground, and choosing again is one click.
**Is it said clearly? The words, yes** ([1280](qf-keyarea/crops/second-lost-words-1280.png)): they name
the region, both causes and what to do. They stand first in the panel but in its faintest grey, like a
remark. The amber mark that a queued Start already uses would suit them better. The agent's snapshot
does not hold them. Both are wishes.

**A later build's file:** extra fields are read and written back; another format number, or an outline
that is not text, keeps the file as it is and refuses a choice in words. One trap for later: if a later
build computes the outline by another rule and leaves the format at 1, this build drops every choice and
the next save removes them. Such a change must raise the format number.

### My five breaks, and three new ones

Each in a scratch copy of the sources with the whole suite of its crate. Unbroken: 171 and 2103 tests
pass.

| Break (MEASURED) | Caught by |
| --- | --- |
| Recovery record read without its areas | `a_held_file_refuses_a_choice_and_a_refused_save_is_recovered` |
| Duplicate drops the choice | `a_duplicated_region_brings_its_key_choice` |
| Queued Start drops the areas | three tests |
| Repaired stack loses the areas | `a_repaired_stack_keeps_the_key_areas` |
| Ellipse's radii exchanged | `a_long_ellipses_edge_is_measured_square_to_its_outline` |
| New: a dropped choice is not returned | `a_choice_does_not_pass_to_another_region_of_the_same_name` |
| New: the words do not reach the panel | `a_name_an_older_build_used_again_gets_no_choice_and_it_is_said` |
| New: the kind of outline left out of the hash | nothing. No weight: an ellipse and a rectangle would need the same four numbers |

### What he already has

No areas file, candidate 26's command line against this one's (MEASURED, whole files): the moth with a
seeded key and Relief 1, HDR `95de321acd86ae61` and Web `da72d5fc4ecdbea5`; the Sternocera with a seeded
key, HDR `d42fc722f3984bf4` and Web `02342caf00e3e564`. Each is equal in both builds.

### The two additions nobody asked for

`photo_settled` and `photo_view` are read inside `if let Some(trace)`: without a trace nothing is
computed. `relief_maps_built` reads a counter that was there before, only when a snapshot is made, and
is not part of what moves the snapshot's revision number. All three only read. They cost nothing
otherwise and cannot change a picture (VERIFIED in the code; the equal files above agree).

### Relief's maps at a change of photograph

**True.** Moth and rusty scarab back and forth, Relief 1, no area: two maps are built at each of four
switches (MEASURED, this build). Each load of a photograph gets a new number (`register_load`, called in
`load_tiff`), that number is in the field's key, and so an old map is never found. That code is the same
in the sources packed with candidate 26, whose own maps cannot be counted (DERIVED for candidate 26). My
reason in section 7, item 9, was wrong: it is not the cache that is too small. Keep doubles the work and
does not begin it.
