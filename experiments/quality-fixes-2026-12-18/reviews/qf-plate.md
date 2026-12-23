# Review of qf-plate: the Plate tool

Independent review of lane `qf-plate` ([../qf-plate.md](../qf-plate.md), branch `impl/qf-plate`, code
`156285ce5`, head `17f9a155b`, which adds record changes only). Ledger row
`quality-fixes-qf-review-plate-2026-12-23`. The author's worktree, builds and proofs were read only.
Builds used: the author's new command line `10f103e14943c1a9` and desktop `347843bb1f11bf38`, against
candidate 24. Every run used scratch copies, a scratch library and scratch settings. Numbers are in
[qf-plate/result.json](qf-plate/result.json), scripts in [qf-plate/scripts/](qf-plate/scripts/). Labels:
MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. Codes are of 65,535 unless said otherwise.

## Verdict

- **Fit to join main as it stands.** No picture the owner has changes, added black never touches the
  photograph, and senseless input is refused in words.
- **Fit to be installed after one small change.** The suggestion must say so when the outline it draws
  reaches the photograph's edge, or is only a tiny part of the picture. Today it proposes a wrong frame
  for the jewel beetle and for the dragonfly's wings with no word of doubt (section 4).
- **Wanted soon, not a condition:** six tests (section 5), and a word when moving a plate removes the
  crop an older build left beside it (section 1).

## 1. What the owner already has

**No plate (MEASURED).** One photograph with a dark key, Adaptive, exposure 1.02 and the usual colour:
the HDR and the Web export are the same whole files as candidate 24's (23,232,320 and 2,926,466 bytes).

**Crops saved by the earlier build itself (MEASURED).** The author had not tested this. Candidate 24's
own desktop saved six crops: turned 7.3, -12.6 (touching the edge), 45 and 0.1 degrees, and two unturned
ones at the edges.

| Check | Result |
| --- | --- |
| 16-bit TIFF, all six | equal, whole files |
| HDR on two, Web on three | equal, whole files |
| Opened in the new desktop (three of them) | edits file unchanged, no plate file made |
| Another edit made there and saved | the crop's numbers unchanged |
| Exported by the new desktop (7.3 and -12.6, HDR and Web) | equal to candidate 24's |

The number shown changes sign: 7.3 becomes -7.3. The record says this, and the picture is the same.

**Older and newer build in turn (MEASURED).** Candidate 24 never touched the plate's file. It opens such
a photograph whole and unturned and says nothing, which cannot be mended from here. Undo and redo
between a crop and a plate restore both exactly. A crop made by the older build beside a plate is kept
by an edit, and Reset brings it back. Smaller points:

- Moving the plate drops that crop without a word. Undo brings it back.
- A version restored in the older build leaves the plate's file, so the new build then shows the plate
  over the restored crop. The new build has words for this case (DERIVED from the code).
- `studio.json` with the tool's settings survives a session of candidate 24 (MEASURED).

## 2. Added black

**It never changes the photograph (MEASURED).** The green-gold scarab was cut in half so that lit animal
lies along the edge: 5,618 lit pixels there, median code about 22,700. With Adaptive on and the usual
develop, a tight frame was compared with one that adds much black, upright and after a quarter turn,
plain, sharpened and reduced to a third. Pixels that differ: 0. The control, one pixel aside, differs in
7.2 million. A plate of the whole photograph equals no plate. So neither the resize, the sharpening nor
Adaptive reads the frame.

**It is exactly 0 in every file but one kind (MEASURED).** Frame 6,762 x 10,143 px turned 0.7 degrees,
25.7 million added pixels.

| Develop | Files read | Added pixels that are not 0 |
| --- | --- | --- |
| usual | TIFF, HDR, Web, JPG (two sizes), PNG, gain map base | 0 in all seven |
| shadows and exposure lifted | TIFF, Web | 0 |
| key off | TIFF | 0 |
| key off | JPG | 7, at most 2 of 255 |
| key off and lifted | TIFF | 0 |
| key off and lifted | JPG | 29,514 (0.1 %), at most 19 of 255 |

The two JPG cases lie within 16 px of the photograph's edge: it is the JPG's own ringing against a
ground that is not black (ARGUED). The tool already warns in orange when the ground is not keyed.

**The tilted edge (MEASURED).** I signed the author's difference, against the same picture uncut:

| Distance inside the edge | Plain | Sharpened | At a third |
| --- | --- | --- | --- |
| -0.5 to 0.5 px, median | -6,570 | -5,300 | -5,082 |
| 0.5 to 1.5 px, median | 0 | +570 | +696 |
| 0.5 to 1.5 px, share over 1.1 times the truth | 0.1 % | 2.1 % | 3.4 % |
| 1.5 to 2.5 px, median | 0 | 0 | +37 |

The truth there is about 26,600. This is a soft dark edge and not a bright rim. At native size I see a
clean cut. It needs no mending before a join (ARGUED).

## 3. What the turn costs

Flat control first: one code, 38,196, at every angle (MEASURED). A quarter turn is a copy of the same
samples (MEASURED). A small angle is one Catmull-Rom resampling and no more: my own single pass gives
the same loss to within 0.001 and correlates at 0.99999 (MEASURED).

| Share of contrast kept, cycles per pixel | 0.23 | 0.33 | 0.43 | 0.48 |
| --- | --- | --- | --- | --- |
| 0.2 degrees | 0.967 | 0.887 | 0.764 | 0.712 |
| 1 degree | 0.967 | 0.888 | 0.766 | 0.712 |
| 5 degrees | 0.967 | 0.888 | 0.766 | 0.714 |
| 20 degrees | 0.969 | 0.895 | 0.785 | 0.733 |
| 45 degrees | 0.974 | 0.906 | 0.803 | 0.753 |
| Lanczos 3 at 1 degree | 1.014 | 0.993 | 0.875 | 0.798 |

- It is the kernel the old straighten used, so nothing gets worse than today.
- Lanczos 3 would keep 9 to 11 points more of the finest contrast, but overshoots a step by 11.8 %
  against 7.4 % (MEASURED). Not asked for.
- The loss is the same at 0.2 degrees as at 5. At small angles it comes and goes across the picture,
  with a period of 82 px at 0.7 degrees. In the owner's green-gold plate fine contrast is 19 % lower
  half way between samples (MEASURED). In a native crop I could see no grid.
- At Web size the turn costs 0.4 % at most (DERIVED). A plate for a full-size print is best made with a
  whole quarter turn where the angle allows it.

## 4. The suggestion where it fails

| Photograph (MEASURED) | What it proposes | Does it say so? |
| --- | --- | --- |
| Jewel beetle, key seeded on opening | outline is 65 % of the picture, all 8 corners on its edge; axis about 26 degrees off the body; frame 10,134 x 15,201 px | no |
| Dragonfly's wings, dark key | outline is 0.36 % of the picture, two bright bands; frame 2,772 x 4,158 px round them | no |
| Green-gold cut in half | 2 corners on the edge, axis 4.1 degrees, plausible | no |
| Weevil with its head cut away | 3 corners on the edge, axis 33 degrees | no |
| Green-gold, whole | axis 0.5 degrees, right | not needed |
| Only ground, only animal, or no key | nothing | yes, in plain words |

Overviews, reduced and for orientation only: [the beetle](qf-plate/crops/beetle-head-overview.png), [the
wings](qf-plate/crops/review-head-overview.png).

Nothing is applied until an end is clicked, and one undo removes it, so no photograph is harmed. The
tool's only words of doubt are for a body as wide as it is long (under 1.15), and the beetle's false
outline reads 1.50. The outline already knows its corners and its share, so the test is cheap. **Asked
for:** one line in the panel when corners lie on the photograph's edge, or when the outline is under
about 2 % of the picture. The capture's own outline, where one exists, would be the better source in
those cases; today the key's always wins.

With suggestions off, the shapes, size, centre, turn and handles all stay (DERIVED from the panel's
code). With the key off and a capture outline present, the tool uses that outline and names it (VERIFIED
on screen).

## 5. Do the tests fail when the tool is broken?

Twenty-nine separate breaks, each with the whole strehl-edit suite (274 tests), 288 desktop and 10
command line tests. Those that got through were run again with all 2,079 desktop tests (MEASURED). An
unbroken control passes.

- **21 are caught:** the direction of quarter turns, the small angle and a typed angle; the place of
  regions and Adaptive; black of 0.001; the centre half a pixel, one pixel and 20 px off; the locked
  shape; the loader; the largest area; the resize and the sharpening reading added black; Reset; saving.
- **8 are not caught:**

| Break | Weight |
| --- | --- |
| A frame saved as a crop with its angle reversed | a test is wanted: this is the owner's everyday straighten |
| The straighten slider turning the wrong way | a test is wanted |
| No ramp at a tilted edge | a test is wanted |
| A saved version loses the plate | a test is wanted |
| An archive loses the plate | a test is wanted |
| A new stack loses the plate | a test is wanted |
| A crop beside a plate wins in the export | minor: only after an older build's crop |
| The command line's own size check removed | none: the export refuses the same frame (DERIVED) |

All of these work today as far as I looked: the slider on screen, the ramp by measurement (section 2), a
version with a plate by restoring it. The saved crop's angle, the archive and the new stack I only read
in the code. In one run seven tests of other parts timed out while the PC was busy; the repeat passed
all 2,079.

**Senseless input (MEASURED).** Command line: zero and negative size, angle 1e9, angle 46, turns 7 and
-1, null, 1e300, 60,000 x 60,000 px, 4.1 times the area, and wholly outside. Each ends in about half a
second with exit code 1, a plain sentence and no file. The desktop refuses nine such frames the same
way. A plate file that is cut short, of a newer format, or senseless leaves the photograph open, other
edits save, the file stays as it was and a new plate over it is refused. No panic, no hang.

**Memory at the largest frame, 4 times the area (MEASURED).** TIFF 2.8 GB against 1.8 GB without a
plate; Web 4.5 GB against 2.3 GB. HDR at that size was not run.

## 6. Speed and feel

**The late frame, repeated (MEASURED, PC idle before and after).** One launch to warm up, then four on
the green-gold scarab and two on the weevil. The new build was used as delivered once, and otherwise as
a private build of the same source that prints what blocks.

| | Slider turn, median | Slowest frame |
| --- | --- | --- |
| Green-gold, four launches | 13.2 to 13.5 ms | 51 to 69 ms, once in each |
| Weevil, two launches | 13.6 and 14.0 ms | 18 and 19 ms |

- The late frame repeats, always once, 0.19 to 0.24 s after the first gesture begins.
- It is not drawing: that frame's own work is about 1 ms. No tile was being developed or uploaded then;
  the last had ended about 0.4 s before. No wait for the graphics card, no input step and no overlong
  sleep of 8 ms or more was seen. **The cause is not found.**
- It is not the new tool alone: in the author's traces today's build shows it in 2 of 4 launches on this
  scarab and in 4 of 4 on the weevil, where the new build has none.
- One hitch of four frames, once after opening a photograph. I do not expect it to be felt (ARGUED), and
  it does not hold up a join.

**Export times (NOT COUNTED).** The PC was touched during this part, so it breaks the timing rule. For
what they are worth, seconds, median:

| | TIFF | Web | HDR (one run) |
| --- | --- | --- | --- |
| Candidate 24, no plate | 1.2 | 30.7 | 45.9 |
| New, no plate | 1.2 | 30.7 | 43.3 |
| New, quarter turn, same size | 1.2 | 31.5 | 44.3 |
| New, 0.7 degrees, 6,762 x 10,143 px | 2.4 | 30.4 | 45.9 |

They show nothing against the author's statement that a build without a plate costs the same. Peak
memory without a plate is the same within 0.05 GB. A real window on a display was not measured by either
of us.

## 7. The desktop

- Square, ruled and with the instrument look. No rounded generic parts (VERIFIED on the screenshots).
- The pair of the changed behaviour is honest: the frame now stands and the photograph turns, and the
  sign flips. I made my own pair from a crop saved by candidate 24 at 7.3 degrees and saw the same
  change.
- A second photograph opened after a plate has no plate, no file and no undo of the first one's. A plate
  on each is kept apart. A version with a plate restores it (MEASURED).
- Nits: when an end lies outside the canvas its "HEAD?" label is cut off. The slider shows the small
  angle while the number beside it shows the whole turn.

## Not checked

- Keyboard use by hand, and a real window on a display.
- The owner's judgement of the new direction of turning.
- Archives and new stacks with a plate, by running them.
- Export times under the timing rule.
