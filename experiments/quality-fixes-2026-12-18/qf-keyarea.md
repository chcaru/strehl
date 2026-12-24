# qf-keyarea: a region keeps the animal from the ground key, or makes ground black

Lane `impl/qf-keyarea`, based on 6db5aa103; ledger row `quality-fixes-qf-keyarea-2026-12-23`. The dark
skin lane ([qf-darkskin.md](qf-darkskin.md)) found no sign in the picture that tells an animal's dark skin
from true ground by itself. This lane builds its proposal: a person draws the area and says it. The owner
agreed to the by-hand cure, and the root gave the word to build it after the finished pictures of step 1.

## In short

- **A region has one more choice, Key, Keep or Black**, in the Adjust panel under "Adjusting". The key
  takes nothing in a Keep region. A Black region is ground. Black wins where two overlap.
- **The skin comes back.** Exact black inside the drawn areas falls from 3.083 to 0.003 % (Cyphogastra,
  ground key), from 1.817 to 0.004 % (dragonfly wing, ground key) and from 49.262 to 0.045 % (the same
  wing, the owner's dark key) (MEASURED, full-size 16-bit files).
- **Nothing else moves.** No pixel outside an outline differs, with Relief off and on (MEASURED).
- **A photograph without an area is unchanged**: the HDR and the Web export are byte for byte
  those of candidate 24 on three photographs (MEASURED).
- **A Keep region gives back what it covers, ground too.** The tool cannot know the ground from the skin.
  It says so, and Clipping shows it in green ([picture](qf-keyarea/shots/sloppy-marks.png)).
- **The desktop and the command line write the same bytes**, Web and Print, with areas, Adaptive and
  Relief on (MEASURED).
- **Not run:** timings and smoothness. What is owed is [listed](#timings-not-run).
- **[After the review](#after-the-review)** a choice is bound to its region's outline, the regions wrap in the
  panel, and the tests the review missed are there.

## What it does

**The rule.** The key gives each pixel a share m, 1 for black. A Keep area with share w makes it
`m (1 - w)`; a Black area then makes it `max(m, w)`. Dust dots cleared by hand stay black after both.

**Which keys.** The measured ground key and the dark key, which clean to black through the same share.
The light ground's key is left alone: it replaces the ground by a smoothed ground and not by black, so
"Black" would have no meaning there. The choice does not show for it, and an area saved earlier does
nothing while it is on.

**The edge.** An area comes in over an edge of its own, inwards only. It is 64 px on the 9504 px master
and the same fraction of the long edge on any other picture (32 px at half size, 17 px at 2546), so the
view, a preview and the export agree. Why 64: it is wide enough that no line shows where the key's black
meets kept skin in the crops of step 1, and narrow enough that the lost skin along a hand-drawn outline
comes back (0.003 to 0.045 % of the area stays exact black). A small area gets a narrower edge, at least
4 px, so that its middle is whole.
There is no fade along a side that lies on the photograph's border. The region's Feather is not used: at
its usual 0.4 it left 0.035 and 0.244 % of the area black where the fixed edge left 0.003 and 0.004 %
(MEASURED). It keeps its meaning for the region's other adjustments.

**What does not read the areas.** "Measure again" measures the master. Relief's own field is built without
them, and inside a Keep region a second one takes over ([below](#relief-a-second-field-inside-a-keep-region)).
The subject's outline (Crop and straighten) reads the key alone, as it already ignores healed spots
and cleared dots.

**The file.** `<name>.strehl-key-areas.json` beside the edits, `{"format":1,"areas":[{"region":"...",
"choice":"keep","outline":"..."}]}`; what `outline` is for stands [below](#a-choice-is-bound-to-its-outline). A recipe file refuses a field it does not know, so an area in it would make every
older build refuse the photograph's edits. The file is saved as the plate's is: one this session did not
read is never replaced or removed, a later build's fields are written back, a file it cannot read is kept
and the tool says why no area can be set. A choice goes with its region, and one whose region an older
build removed does nothing. Versions, copies, the render queue, recovery, the archive export and a
duplicated region carry the choices.

**The command line and the agent.** `strehl develop --side-files` reads the file; without that option or
`--without-side-files` it stops, as for the other side files. A TIFF with the recipe embedded names the
areas in its description. The agent has `set_key_area`; a snapshot has `key_areas`.

## What it shows while drawing

A Keep region drawn over true ground turns that ground from pure black to its dark grey: at the median
[344, 1099, 838] of 65535 on the dragonfly with the ground key, [414, 1183, 1042] with the owner's dark
key, [5, 119, 61] on the Cyphogastra (MEASURED). On black this shows. The tool does three things, with no
new setting and no guess:

- beside the switch it says "ground inside is not black", with the reason on hover;
- **Clipping**, which already marks pure black in blue, marks in green every pixel that a Keep region
  holds back from the key's black. A green patch that runs on past the animal is a spill;
- a **Black** region over the spill takes it back.

**Where the choice is.** It was planned for the Backdrop strip, beside "Measure again". The first screenshots
refuted that: in a window 1680 px wide it lay under After, Before and Split, and at 1280 it was cut off. The
tests had drawn the strip 2400 px wide and did not see it. It is now a row in the Adjust panel, directly
under "Adjusting", while a region is selected and the ground key or a dark key is on, and the strip is as it
was. One test draws whole windows of 1280 and 1680 px, checks that each word lies in the panel and over
no other, and clicks it. Screenshots: [1280](qf-keyarea/shots/panel-1280.png),
[1680](qf-keyarea/shots/panel-1680.png); with Clipping on, [a careless region](qf-keyarea/shots/sloppy-marks.png),
[a Black one over part of it](qf-keyarea/shots/black-marks.png).

**A separate finding, not touched here.** The Backdrop strip, which this lane leaves as it was, does not fit a
window of 1280 px. In the 1280 px screenshot After, Before and Split lie over the soft edge's slider, the
switch "Find the ground in every pocket" and its words. "Remove", half of the surround's swatches and
Clipping are not to be seen (MEASURED). "Measure again" stands behind the same words with the measured
key, so it must be hidden too (DERIVED).

## How far a lasso may stray over ground

True ground inside a careless Keep region, by its depth inside the outline (MEASURED, full-size 16-bit
files). First the share of the ground that is still exact black, then the share at 1 or more in 8 bit:

| Depth (px) | Cyphogastra, ground key | Dragonfly, ground key | Dragonfly, dark key |
| --- | --- | --- | --- |
| 0 to 1 | 99.97 %, 0 % | 85.8 %, 0 % | 82.0 %, 0 % |
| 1 to 2 | 95.6 %, 0 % | 50.8 %, 0 % | 42.2 %, 0 % |
| 2 to 3 | 65.8 %, 0 % | 8.1 %, 0 % | 6.7 %, 0 % |
| 4 to 6 | 14.7 %, 0 % | 0 %, 0 % | 0 %, 0 % |
| 6 to 8 | 9.9 %, 0 % | 0 %, 0 % | 0 %, 1.4 % |
| 8 to 12 | 2.7 %, 0.02 % | 0 %, 13.2 % | 0 %, 25.8 % |
| 16 to 24 | 0.07 %, 2.3 % | 0 %, 95.0 % | 0 %, 95.9 % |
| 32 to 48 | 0.05 %, 52.9 % | 0 %, 100 % | 0 %, 100 % |

So some ground stops being exact black in 16 bit already within the first pixel. In 8 bit none of it
shows up to 6 px on the dragonfly and up to 8 px on the Cyphogastra. Past that it is a spill to take back.

## Black over a spill

A Black region was drawn over the ground a careless Keep region had taken in (MEASURED). That ground is
exact black again everywhere deeper than the Black region's own 64 px edge: the lit pixels fall from
225,573 to 73,546 (Cyphogastra) and from 272,377 to 172,063 (dragonfly), and all that are left lie in that
edge. **So a Black region must be drawn about 64 px past the spill.** Over ground the key already cleaned
it changes nothing: 0 lit pixels before and after, and no pixel anywhere is brighter. Steps between
neighbours along the Black outline are the same with and without it (median 0, 99th percentile 147 and
371, largest 1530 and 700 of 65535), and the lifted native crops show no seam.

## Relief: a second field inside a Keep region

Relief builds a map of gains from the picture after the key. If that map read the areas, a region would
change the light far outside its outline: 2,084,843 pixels of the dragonfly moved, the median by 4 and the
largest by 30 codes of 255 (MEASURED). So the first build made the map without the areas. That kept the
outside still and was wrong inside: the map took the skin the key had eaten for black. At one place on
the dragonfly's wing, under the owner's dark key, it lifted the returned skin 1.21 stops where 0.54 was
right, and printed the shape of the key's old patches on it.

**The cure.** Outside a Keep region the map is the one of today, bit for bit. Inside, the gain comes from a
second map, built from the same picture with the key switched off, and the region's own share blends the
two evenly in stops over its 64 px edge. A Black region does not ask for the second map, and neither does
a photograph without a Keep region or with Relief off.

**Checked before it was accepted.** The code was drafted before these figures came, but kept uncommitted. The
line had been fixed by the root beforehand and did not move: a mean difference under 0.1 stop inside the
regions against a map that had read the areas, and no shape of the key in the gain. Where the share is
whole (MEASURED, full size, Relief 1):

| | Mean | 99th percentile | Worst pixel |
| --- | --- | --- | --- |
| Cyphogastra, second map | 0.0004 stop | 0.002 | 0.004 |
| Dragonfly, dark key, second map | 0.036 stop | 0.213 | 0.572 |
| Dragonfly, dark key, first build (the fault) | 0.264 stop | 0.947 | 2.429 |

The first build stands in the table to show that the measure sees the fault. It reads 0.001 on the
Cyphogastra, where there was no fault to see. In [the crop](qf-keyarea/relief-inside.png) (x 7928, y 1152,
400 px) the gain of the second map follows the key's own share with a correlation of -0.07, against 0.32 for
the first build. The same correlation over the whole region says nothing: the good map itself reads 0.44
there, because the light and the key go together over a wing.

**The worst place** ([crop](qf-keyarea/relief-worst.png), x 4487, y 803, 400 px; the pixel is x 4687, y 1003)
is a bright vein crossing near the wing's front edge, 86 px inside the outline. The map that read the
areas still sees the key's black on the far side of the outline there and lifts the vein by 0.71 stop; the
second map sees the picture without the key and lifts it by 0.21. It is 44, 76, 88 of 255 against 53, 90,
104, and 41, 70, 82 without Relief. No mark, ring or line shows there, as exported or lifted 3 stops.

**As built** (MEASURED, full size, Relief 1, Adaptive on in both recipes):

- Outside the outlines 0 pixels change, on both photographs and with both keys. The first build and this
  one are equal bit for bit without an area, with Relief off, and with Relief 1 and no area.
- Inside, where the share is whole, the picture is the one with the key off to within 1 of 65535
  (Cyphogastra), 12 (dragonfly, dark key) and 5 (dragonfly, ground key).
- [The border](qf-keyarea/relief-border.png) under the owner's dark key, lifted 3 stops (x 4656, y 3005,
  400 px), shows no band, ring or step. Over the whole outline the median gain of the lit pixels is 0.65 to
  0.69 stop outside and 0.59 to 0.65 from 32 px inside. Between 8 and 24 px it reads 0.30 to 0.40: there the
  returned skin is still near black, where Relief eases to nothing by design.
- [Black over Keep](qf-keyarea/relief-black.png) (x 1875, y 5521, 400 px, 3 stops): the ground fades to black
  with no seam. A blue-grey patch at the careless region's own corner is the ground's real colour: it is
  there with the key off as well, and with Relief off.
- The first Keep region builds one map. After that Key, Keep, Black, a moved region and back built none
  (counted at full size). With Relief off, or only a Black region, none is built. The cache holds both maps:
  two of 241 MB under its limit of 640 MB. A third full-size map, as from another strength, pushes the
  oldest out, which is then built again when wanted.
- The view at native size equals the 16-bit development of the same 1024 px, 0 codes of 255 apart, on both
  photographs. Zoomed out by 2, 4 and 8 the view averages before the tone curve, as it always has, so it is
  not the average of the finished pixels. That difference is the same size with an area as without (mean
  0.45 against 0.39, 0.92 against 0.88 and 1.75 against 1.80 codes on the dragonfly).

### The other things that are fitted from the picture

| What | What it reads | Inside a Keep region |
| --- | --- | --- |
| Adaptive (Balance), whole picture or one region | The master, before any key | Right as it is: 0.000 stop |
| Restore highlights | The master, before any key | Right as it is: 0.000 stop |
| The colour limit of an sRGB picture | The master alone | Right as it is |
| "Measure again" | The master with a plain recipe | Right as it is |
| Clearing a dust dot | The key alone, around the click | Unchanged by an area |
| The subject's outline | The key alone | Unchanged: it is the key's outline |

0.000 is the largest difference in any of Adaptive's tone curves between a recipe with the areas, the same
one without them and one with the key off, on both photographs; the curves themselves reach 0.91 stop.

## Unchanged without an area

The owner's HDR and Web presets, from the command line of this build and from candidate 24's (MEASURED, the
first 16 digits of the SHA-256; each pair is equal):

| Photograph | HDR | Web |
| --- | --- | --- |
| Cyphogastra, ground key | 44530505c2dc5b9b | 936e296095ea59c5 |
| Dragonfly, dark key | ce69d680c700c5ad | 07a3e3fdd399e1ff |
| Glitter weevil | 6be229eae38dd83f | 96943a74dd3fca20 |

## The desktop

A scratch desktop on a copy of the dragonfly, driven through `strehl-control.py` with its own library and
settings (`session.py`, MEASURED; Relief 1 and the owner's Adaptive on):

- Regions alone write no areas file. Keep writes it, undo removes it, redo writes it again.
- Two Keep regions and a Black one are saved, and a later session reads them. The edits file names none.
- A choice for a region that does not exist is refused: "This region no longer exists".
- The desktop's Web and Print files equal the command line's byte for byte (Web 9d23fb9636fee22a, 3,817,039
  bytes; Print 6c4571697df894a3, 361,310,458 bytes).
- **Round trip with candidate 24** (rule 56): it opens the photograph without a warning, saves a changed
  exposure and leaves the areas file byte for byte. Its Print file is the one this build
  writes when the areas file is taken away, byte for byte (c4abd59306f460fe). The script's own check of that
  said "False" at first: it had left out Relief together with the areas. Back in this build the areas and the
  new exposure are both there.

## Tests

`cargo test --locked`: strehl-edit 169 unit tests and its integration tests, strehl-ui 2097, strehl-cli's
16 `develop` tests, all passed. Clippy with `-D warnings` is clean for strehl-edit and strehl-ui. strehl-cli
fails it on other files, as before; none of the messages name `develop_cmd`.

New tests: 10 in `key-areas-tests.rs`, 5 in `relief-tests.rs`, 8 in `edit-key-areas-tests.rs`, 2 for the
panel's row, and 1 each for the agent and the command line. The queue's, the versions', the archive's and
the new stack's tests now carry an area too.

**One test that is not this lane's fails now and then under load.** In two of four full runs of strehl-ui
`a_run_injects_due_events_at_their_targets_and_writes_once` failed, and nothing else did. It needs a pause
of 20 ms to last under 30 ms, and other lanes were working on the PC. Alone it passed 30 times of 30. This
lane changes neither of its files.

Each test was seen to fail. `mutate.py` breaks the code one way at a time and runs them (MEASURED):

| Break | Tests that failed |
| --- | --- |
| Keep ignored | 3 |
| Mask shifted by 1 px | 5 |
| Edge not scaled with the picture | 4 |
| Keep wins over Black | 1 |
| Fade along the photograph's border | 1 |
| Dark key left out | 2 |
| Relief's field reads the areas | 1 |
| A later build's field refused | 1 |
| "Measure again" reads the areas | 1 |
| Desktop: a removed region's choice kept | 1 |
| Desktop: Clipping marks outside too | 1 |
| Desktop: a later build's field dropped | 1 |
| Desktop: choice shown for the light key | 1 |
| Desktop: the row back in the Backdrop strip | 1 |
| Command line: areas not read | 1 |

| Second map: never used | 3 |
| Second map: its cache key names the regions | 1 |
| Second map: gain 0.01 % too large outside | 3 |
| Second map: blend the wrong way round | 1 |
| Second map: its own exposure left out | 2 |
| Second map: wanted without a Keep region | 1 |
| Second map: built for a Black region too | 2 |
| Second map: its build stopped as stale | 1 |
| The view ignores the second map | 3 |
| The view reads one row's gain for a whole block | 1 |

Two breaks were not caught at first, "wanted without a Keep region" and "one row's gain for a whole
block". Each got a check of its own, and the figures are from after that. Two others first proved nothing:
the command line's break ran against a target with no test in it, and "the view ignores the second map" did
not compile. Both were corrected and run again.

A half-size preview's mask against the export's: the mean difference is under 0.01 and the largest under
0.1 of the share, over five shapes (test `a_half_size_preview_has_the_exports_share`).

## After the review

The [independent review](reviews/qf-keyarea.md) found the tool fit to join and not yet fit to be installed.
What it asked for, and what was done:

### A choice is bound to its outline

The review found one hole. The file knew a region by its name alone. Every build calls a duplicated region
`region-copy-N`, with the lowest free number. So an older build can delete a kept `region-copy-1` and give
that name to a new region elsewhere, and this build then gave the old Keep to the new region without a word.

Each choice in the file now carries `outline`: 24 characters hashed from the shape's kind and its exact
numbers. A choice whose region has another outline when the photograph opens is dropped. Develop then says:
"Keep was taken off the region “Skin 2 copy”: the region is not the one it was given to. Another version of
Strehl moved it, or made a new region under its name. Choose Keep again if it belongs there."
([screenshot](qf-keyarea/shots/name-again.png)). A queued Start whose photograph is not open says it as a
notice, the command line as a warning, and a recovery record when it is restored.

- **Why the outline and not a new kind of name.** A name that older builds never hand out would survive a move
  made there. It would also change the names that the layers, the agent and the undo steps use. The outline
  needs none of that. If the new region has exactly the old outline, the choice is right for it anyway.
- **What it costs.** A region that an older build only *moved* loses its choice too, and it is said. Its
  sliders, name, order and visibility may change freely.
- **What it does not do.** Edits and areas are two files, written one after the other. A crash between the two
  writes, just after a region was moved, drops that region's choice with the same words (DERIVED). A file
  written by hand without `outline` goes by its name, as before.
- **Checked with candidate 26** (`guard.py`, MEASURED on scratch copies): it opened and saved the photograph and left the
  file as it was, byte for byte; this build then read both choices beside the older build's edits. With the name
  given to a new region elsewhere the new region got nothing, the words above stood in the panel, opening alone left the file as it was, and the next
  save dropped that one choice and kept the other.

### The regions wrap

With three regions "Adjusting" was wider than the panel and pushed the right column of sliders out of view,
in candidate 26 too. The regions now go on in further ruled rows under the first, square like their neighbours
and sharing a line with them; a name longer than a row is cut with an ellipsis and stands whole when pointed
at. One row looks as it did. A test draws whole windows of 1280 and 1680 px with one, three and six regions,
finds every word of the panel inside it, and clicks each region. Screenshots:
[three at 1280](qf-keyarea/shots/regions-3-1280.png), [six at 1680](qf-keyarea/shots/regions-6-1680.png).

### Tests for what nothing caught

The review broke the code in five places without a test noticing. The code was right in all five. Each has
a test now, and each break was made again in a scratch copy of the tree, with this follow-up's own
(`mutate2.py`, MEASURED):

| Break | Test that failed |
| --- | --- |
| A recovery record read back without its areas | `a_held_file_refuses_a_choice_and_a_refused_save_is_recovered` |
| Duplicate drops the choice | `a_duplicated_region_brings_its_key_choice` |
| A queued Start of a photograph that is not open drops the areas | `a_queued_start_carries_the_key_areas_of_a_photograph_that_is_not_open` |
| A repaired stack loses the areas | `a_repaired_stack_keeps_the_key_areas` |
| A long ellipse's radii exchanged | `a_long_ellipses_edge_is_measured_square_to_its_outline` |
| The guard left out | 1 in strehl-edit, 3 in strehl-ui, 1 in strehl-cli |
| The outline forgets an ellipse's, a rectangle's or a brush's second pair of numbers | `a_choice_does_not_pass_to_another_region_of_the_same_name` |
| The file has no outline | 4 in strehl-ui |
| Opening, a queued Start or a restored record drops a choice without a word | 1 each |
| The regions do not wrap, or a long name is not cut | `the_regions_wrap_inside_the_panel_at_both_window_sizes` |

The breaks need a build folder of their own. They first shared the lane's, and a run of the suite then took a
broken build for the real one and failed a test. The lane's code was built again from its sources and the
figures here are from after that.

### Still unchanged without an area

HDR and Web, this build's command line against candidate 26's (MEASURED, first 16 digits of the SHA-256):

| Photograph | Export | Both builds |
| --- | --- | --- |
| *Cyphogastra javanica* | HDR | `44530505c2dc5b9b` |
| *Cyphogastra javanica* | Web | `936e296095ea59c5` |
| Dragonfly | HDR | `ce69d680c700c5ad` |
| Dragonfly | Web | `07a3e3fdd399e1ff` |

With two Keep areas and Relief 1 the dragonfly's TIFF is the one the reviewed build wrote (`eed480f78ed6a8c6`).

Suites (MEASURED): strehl-edit 171 and its integration tests, strehl-ui 2103, strehl-cli's 16
`develop` tests. Clippy is clean for strehl-edit and strehl-ui, and finds nothing in the files of strehl-cli
that this lane touched. Programs: command line `3f4b487196de7f37`, desktop `e96a6d55409287d1` (the
frame trace's fields and the snapshot's count came after the tests above; the suite was run again with them).

### Memory

The review measured the peak private memory of a full-size TIFF export of the dragonfly with Relief 1: **3.3 to
3.5 GB without an area and 4.4 to 4.5 GB with Keep**, four runs of each. So the first Keep region costs about
1 GB more at the peak, while the second map is built. The 241 MB named above is what that map holds
afterwards.

## Timings, not run

Rule 51's timings stand between this and an install. They wait for the root's word. "Today" is candidate 26;
"off" is this build without an areas file. One command takes all ten in order and writes one table:

```powershell
python timings.py --plan                 # the ten as fixed beforehand; starts nothing
python timings.py --check                # every script shows that it measures what it says; no time is taken
python timings.py ON-THE-ROOTS-WORD      # the timings
```

It refuses to start unless the root's idle probe shows `idle_s` of 300 or more and `wow=0`, the quiet flag is
up and the lock is free. It reads the probe and the host's load before and after each timing. If somebody comes
to the PC or the flag goes down, the timing it was in is not counted and it stops; the table then says what is
incomplete or was not timed (rule 54). From the lengths of the check's runs it needs about an hour
and a half (DERIVED).

| | What | Photographs | Builds | From, to |
| --- | --- | --- | --- | --- |
| 1 | Zoom and drag in Develop | dragonfly | today; off; two Keep and a Black; the row shown; Clipping on | the input is due, its frame is out |
| 2 | Letting go of a moved corner or a lasso | dragonfly | this build, no choice and Keep | the button goes up, the photograph is finished on the screen |
| 3 | Key, Keep, Black, against an exposure change | dragonfly | today; off; with areas | the change is sent, its finished picture has arrived |
| 4 | Relief 1 without an area, export (its view is in 3) | both | today; off | the program starts, it has ended |
| 5 | The first Keep with Relief on | dragonfly | Relief turned on, today and off; the first Keep | as 3, once in a program's life |
| 6 | Relief's strength changed | dragonfly | today; off; Keep | as 3, each strength new |
| 7 | Full-size TIFF (Relief 0 and 1) and HDR (Relief 1) | both | today; off; Keep | as 4 |
| 8 | A lasso of 256 points, a stroke of 1024 ([both drawn](qf-keyarea/shots/timing-areas.png)) | dragonfly | no area; Keep; each of the two | as 4 |
| 9 | Clipping's marks after a moved corner | dragonfly | this build, no choice and Keep | the button goes up, the new marks are on the screen |
| 10 | Two photographs back and forth | dragonfly, weevil | today; off; Keep on both | the other is asked for, its finished picture has arrived |

"Both" are the dragonfly with its dark key and the Cyphogastra with a seeded ground key. All use Relief 1
except where 7 says 0.

**Peak memory** is read beside every one: private bytes and working set. For an export and for a launch of 1, 2
and 9 it is Windows' own peak, which never falls. For 3, 5, 6 and 10 it is read every 10 ms within the sample,
with the rise over the sample's start.

**A regression**, fixed before any figure is seen:

- off over today by more than 5 % and 0.05 s, or by more than 5 % and 0.1 GB (3 to 7 and 10);
- in 1, a p95 or p99 over the arm before it by more than 10 % and 1 ms, as `check-smoothness.py` has it;
- areas that build no map (3; 7 with Relief 0) over off by more than 25 % and 0.1 s in the view, 10 % and 0.3 s
  in an export; the lasso and the stroke over the plain Keep by more than 25 % and 0.5 s, or 0.2 GB;
- the first Keep over turning Relief on, which builds as many maps, by more than 15 % or 0.2 GB;
- where Keep builds one more pair of maps (2, 6, 7 with Relief 1, 9, 10), more than 1.25 times what one pair takes
  in timing 5; in an export also more than 1.4 GB over off.

Expected (ARGUED): without the file one test of an empty list per band. With areas, rows are decided 64 px at a
time from the distance to the outline, and only the edge's own pixels are computed one by one; the cost grows
with the points of a lasso.

### What the scripts got wrong before

Each script has a `--check` that shows what each arm does and no time. Writing the checks found these faults:

- `smooth.py`, the view arms: their wheel steps in and out were equal in number, so they ended at the opening
  view, where a drag moves nothing; and a press fell on a region and dragged that.
- `smooth.py`, letting go: a zoom had moved the corner away, the path ended where it began, and the frames read
  were those with the button down, when nothing is developed. "Finished" could not be read from the frame trace,
  because detail tiles do not count in its `texture_bytes`. The trace has two more fields now, `photo_settled` and
  `photo_view`, written only while a trace is recorded.
- `smooth.py`, Clipping: the marks were built before the script began, so nothing timed their second
  overview. That is timing 9 now, by the upload of the marks' own picture.
- `toggle.py` asked for a larger preview than the desktop gives. Its clock also started after the change had been
  accepted, when up to 7 % of the work was done. `waits.py` replaces it.
- Every program was started below normal priority. The timings run at normal priority.
- **Timing 10 rested on a wrong reason.** The review and this record took it that Keep makes the maps of two
  photographs overflow the cache (964 MB against 640). The check counts the maps: two are built at each switch
  *without* Keep, and four with it. Relief takes every load of a photograph for a new one, so its maps are never
  found again after a switch, in candidate 26 too (that code is unchanged). Keep doubles that work and does not
  begin it. A key from the photograph's content would spare it for both, and is not this lane's work.

What the checks say (MEASURED; `waits.py` counts maps by a number the snapshot now has, `relief_maps_built`; an
overview's small map and the full-size one make a pair):

| Script | What the check read |
| --- | --- |
| `waits.py`, 13 arms | maps built inside the clock: 0 for an exposure or a switch, 2 for Relief turned on, for the first Keep and for a strength, 4 for a strength with Keep, 2 and 4 for a change of photograph without and with Keep; none after it. At least 98 % of the program's work falls inside. Today and off give the same pictures, Keep others |
| `exports.py`, 22 arms | today and off write the same file in all six pairs, every area another one. HDR was checked at 1024 px |
| `smooth.py`, 10 arms | view arms: 0.30 of the photograph's width in view, moved by 0.12 by 0.07, regions unchanged. Let go: the corner went from 0.02 to 0.98 of the width and the others stayed, a lasso made one region; nothing develops while the button is down. Clipping: no marks' picture before the release, one after it |
| `timings.py` | on made-up samples each arm made slower, or 2 GB larger, is called a regression in its own timing; a missing sample is called incomplete; the gate stays shut at 299 s, with the game, and without the flag; one real launch of each script lands in its place in the table |

Two limits. Candidate 26 writes neither new field nor counts its maps: its arms are held to the same pictures as
"off" and, in 1, to the same zoom read from its end picture. And `waits.py` asks for a picture of 1024 px
without a window, so the time until every tile is on the screen is timing 2's alone.

## Limits

- A choice holds on to its region's outline. A region that an older build only moved therefore loses its choice, and
  the panel says so. A crash between the writing of the edits and of the areas, just after a move, does the same
  (DERIVED).
- The owner has to see the loss and draw the area. Nothing finds it for him.
- The second map costs one more build of Relief's map the first time a Keep region is in effect with Relief on:
  about 1 GB more at the peak and 241 MB held afterwards, at full size. Its time is not measured.
- "Nothing outside moves" holds for the developed picture and the full-size TIFF and PNG. A smaller or
  sharpened export mixes neighbours over a few pixels, and AVIF codes in blocks, so there the border is as
  soft as those are.
- The engine's own `result.tiff` keys its ground separately and does not read the areas.
- Two dead insects were used, both on black, from one camera.
- In a dragonfly's wing the clear membrane comes back as grey between the veins. Veins on pure black may
  be what he wants there; nothing changes unless he draws an area.

## Files

In [qf-keyarea/](qf-keyarea/):

| File | What |
| --- | --- |
| `relief-inside.png`, `relief-worst.png` | Relief inside a Keep region: the four arms, and the worst place |
| `relief-border.png`, `relief-black.png` | The Keep border and Black over Keep, Relief 1, lifted 3 stops |
| `black-dragonfly.png`, `black-cyphogastra.png` | Black over a spill, lifted 3 and 4 stops |
| `shots/` | The desktop, offscreen |
| `scripts/newrec.py`, `run.py`, `lock.py` | The recipes with their areas, and the exports |
| `scripts/arms.py`, `black.py`, `arms6.py` | Outside, inside, stray and Black; the second map at full size |
| `scripts/cond1.py`, `cond1c.py`, `worst.py` | The check before the second map was accepted |
| `scripts/common.py`, `session.py`, `check24.py`, `shots.py` | The scratch desktop |
| `scripts/mutate.py` | The breaks |
| `scripts/timings.py`, `gate.py` | The one command for the ten timings, and what it stands behind |
| `scripts/smooth.py`, `waits.py`, `exports.py` | What it runs; each has a `--check`, no time taken yet |
| `scripts/areas8.py`, `draw8.py` | The lasso and the stroke of timing 8, and their picture |
| `scripts/guard.py`, `shots2.py`, `mutate2.py` | After the review: the older build, the regions' rows, the breaks |

`hold2.py` also ran a small program over the library for Adaptive, the zooms and the count of built maps. It
was scratch code and is not kept here. The scripts name the scratch folders they ran in; the library's path
is written `<library>`.

Programs: the figures under "How far", "Black over a spill" and "The skin comes back" come from the first
build (commit 05d3e1654, before the second map). With Relief off the next build's files are equal to its
files bit for bit. The figures "As built" come from a build one style change before commit d78d9b902. Two of
its files were made again from that commit's code and are equal, as are the six HDR and Web files. The
desktop session used that commit's desktop and command line. The screenshots are from the desktop of commit
3d4452feb, which only moves the choice; the session was not repeated with it.
