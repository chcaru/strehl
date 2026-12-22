# Lane qf-closeupfinish: the whole-depth close-up of the glitter weevil, finished

> **Status, 2026-12-22: done, not independently reviewed.** No code. The picture stands ready in scratch
> and is not in the owner's library. Section 7 (the highlight colour roll-off switched off) corrects one
> sentence of "The answer": enlarged, the largest burnt glints can be found at Web size too.

Branch `impl/qf-closeupfinish`, based on main f39f06b7c. No engine change, no build, no capture. Nothing
was published, and nothing was written into the owner's library, captures or settings. Scripts, tables,
the recipe and the crops are under [qf-closeupfinish/](qf-closeupfinish/). Scratch is
`C:\strehl-scratch\impl\qf-closeupfinish\`. "Looks" means my eye on native crops. No independent review
has been made.

Program: the package of candidate 23, build `strehl 0.1.0-alpha.6 (desktop-86ea3d4578ae6eba)`, sha256
`Strehl.exe` 0594b762..., `strehl-cli.exe` 54092a1e.... The desktop ran offscreen, with its own
settings, library, state and `LOCALAPPDATA` in scratch.

## The answer

**The picture is fit to stand beside the published ones at the owner's Web size.** At full size it shows
more in the scales, the hairs and the eye than the published weevil enlarged to match (looks).

**What holds it back most are the burnt glints.** 757 small spots of the master are over white (10,740
px). At full size they have a white middle and a blue or yellow rim, and some show a fine dot pattern.
They do not show at Web size (looks). Shots that hold the missing light are on disk, but this program
cannot use them; see "The burnt glints".

## The files

In `C:\strehl-scratch\impl\qf-closeupfinish\library\strehl-1797911876632-14232-0\`:

| File | Size | sha256 |
| --- | --- | --- |
| `Glitter weevil close-up-result-Web.avif` | 2546 x 1697, 4.0 MB | 93ce231c73ee9170... |
| `Glitter weevil close-up-result-HDR.avif` | 9504 x 6336, 46.7 MB | 3a118ccb5b423018... |

The pairs and their captions are in [crops/captions.txt](qf-closeupfinish/crops/captions.txt):
`pair-1-web.png`, `pair-2-eye.png`, `pair-3-leg.png`, and `worst-glints.png` for the worst fault left.

Later finding: the white middles come from a colour step that can be switched off, and the picture is better
without it. See section 7, which also corrects the statement about Web size.

## 1. The stack

`scripts/mkarm.py` rebuilt the folder of 141 single shots (focus 55,837 to 62,137, step 45), and
`scripts/s1-stack.py` stacked it in the scratch desktop.

- MEASURED: exit 0, 141 frames placed, none refused, 4 planes on the prior alone. The input folder was
  unchanged afterwards.
- MEASURED: the master is **equal to the kept one**, sha256
  `8bfc410b934c3deb3f023a10187975561ea25a00f91756136e65ea297557a15c`.
- The desktop's Checks. Fine: colour fringe refinement measured and applied; 5.6 % of the width dropped
  for coverage; no near-empty planes at either end. Marked: 25.71 % of samples had colour outside sRGB
  and were brought in by the knee (limit 1.30). Not measured: soft spots, light steady.
- The desktop drops `STREHL_*` variables it inherits, so the memory rule's three switches cannot reach a
  desktop stack. Four workers were set instead. The lowest memory available was 32.3 GB.

## 2. The recipe

The recipe as used is in [recipe/](qf-closeupfinish/recipe/).

| Part | Value | Why |
| --- | --- | --- |
| Contrast, highlights, vibrance, saturation | 20, -30, 50, 10 | the published picture's own edits |
| Adaptive | the published settings, measured on this stack at the final exposure | the task |
| Exposure | +0.85 | my choice, to match the published light |
| Ground key | this stack's own, pedestal 0.0001307, threshold 0.0003337 | seeded by the desktop |
| Body lift | none | the ground stays black |
| Heals | none | the published picture's two heals belong to its own frame |

The owner's saved GlitterWeevil preset has highlights at +30. The published picture has -30, and the
picture was followed. Three exposures were tried.

MEASURED (`qf-closeupp0/scripts/level.py`, [tables/level.txt](qf-closeupfinish/tables/level.txt)),
published over close-up, median of the cells:

| Exposure | Whole animal | Leg | Back | Snout |
| --- | --- | --- | --- | --- |
| 0.60 | +0.26 stops | +0.21 | +0.31 | +0.28 |
| 0.91 | -0.06 | -0.14 | -0.01 | -0.01 |
| **0.85, the export** | **0.00** | -0.07 | +0.05 | +0.05 |

Saturation is 0.56 on both sides. The quarters of the cells lie 0.8 stops either way, because the glints
do not match point for point. The animal was mounted again between the two captures.

## 3. Cleaning

`scripts/dotfind.py` lists lit things on open ground. `scripts/trace.py` follows each through all 141
raw frames.

**Cleared: nine dots on the ground.** MEASURED: each is bright in exactly one raw frame (107 to 632 DN
there, at most 36 DN in any other), so each is a particle hit and not part of the scene
([tables/dots-trace.txt](qf-closeupfinish/tables/dots-trace.txt)). The desktop's "Clear to ground" took
them. They were 0.2 to 124 nits before and are exactly black after
([tables/check.txt](qf-closeupfinish/tables/check.txt), `crops/dots-before.png`).

**Left as they are:**

- Four faint points beside hairs and scales: (7980, 1493), (9284, 1641), (1054, 1674) and (8038, 5628).
  The first three stay through three or four neighbouring frames and the last shows in two. They are
  real things in the scene, and nothing shows that they are dust.
- Points inside the black snout and the eye. The rows in the eye are light in its facets.
- (5393, 5120), a bright point under the eye. It stays through four neighbouring frames, so it is real.
- Crumbs and fibres on the knee. The published picture shows the crumb too.
- Particle hits on the animal. `scripts/hitsonbody.py` carried the review's 26,493 candidate hits into
  the picture; 39 of them fall on a small peak. In the ten places looked at, none could be told from a
  glint, so none was healed.
  This was done on the review's earlier export of the same master, not on the final export.
- A faint veil at the root of the leg, round (1052, 3939), at most 0.44 nits.

MEASURED, open ground over 60 px from the animal: 98.9 % exactly black; over 200 px, 99.999 %
([tables/ground.txt](qf-closeupfinish/tables/ground.txt)). That count includes parts of the black snout
and eye, which are lit, so the ground itself is blacker than it says.

## 4. The burnt glints

**The light is on disk.** MEASURED ([tables/shortframes.txt](qf-closeupfinish/tables/shortframes.txt)):
the survey folder has 92 single shots at 1/25 s beside those at 1.3 s, one for every second plane of
this stack. At the eight blue and three yellow glints read, the 1.3 s shot is pinned, and the 1/25 s
shot of the same or the next plane holds real values.

**This program cannot use it.**

- VERIFIED by reading the source: `highlight-fusion.rs` and `pixel-shift-cmd.rs` take only complete
  four-shot groups, for the base and for the highlights. The other route, a stack over two exposures, is
  compiled only into experimental builds.
- MEASURED on 16 planes with their short shots recorded as highlights (`scripts/tierarm.py`,
  `scripts/tierrun.py`): with the four-shot path on, exit 1, "no complete four-shot group is recorded".
  With it off, the program took all 24 files as 24 planes, ignored the highlight mark, and stopped with
  "the in-focus solve is singular". That second error may come from the small arm itself. It shows only
  that the mark is not read.

What is missing is highlight fusion for a single-shot base with single-shot highlight frames. The glints
were left as they are.

## 5. Framing, tags and scale bar

- **Crop: none.** The full frame has the published picture's 3:2 shape. The leg and foot run across the
  upper part, the antenna and snout sit at the lower right, and the back fills the lower left. The last
  hairs of the foot touch the right edge, so any crop there cuts the foot. About a tenth of the height
  above the leg is empty black, which keeps the leg clear of the edge (looks).
- **Tags** as the presets set them: Strehl, the owner's name and the copyright line, as in the published
  files. MEASURED with exiftool.
- **Scale bar: none.** The published file carries none in the picture either. One here would need this
  capture's own scale, and that has not been calibrated.

## 6. Are the exports what the desktop shows

`scripts/s3-export.py` set the recipe, cleared the dots and exported the two ticked presets, Web (speed
0) and HDR (speed 2). `scripts/s4-check.py` and `scripts/previewcheck.py` checked them. MEASURED:

- The HDR export against the same recipe developed by the command line: median difference 0; no pixel
  over 0.5 nits is lit in one and black in the other, away from the cleared dots.
- The Web export against the HDR export reduced the same way: median difference 0, 99 % within 4.5 %.
- The desktop's 1,024 px preview, taken before the dots were cleared, against the HDR export:
  correlation 0.913 when the export is averaged down, 0.987 when it is sampled point by point as the
  preview seems to be. Light agrees to 0.6 % in green and blue and 4.3 % in red
  ([tables/preview.txt](qf-closeupfinish/tables/preview.txt)). No screenshot of the window was taken.

## 7. Follow-up: the same picture with the highlight colour roll-off off

Another lane found that the white middles come from the engine's colour roll-off for highlights
(`highlight::desaturate`), not from the clip step. This section tests that on the finished picture.

**In short: the glints keep their colour, nothing else a person would notice changes, and the version
with the roll-off off is the better picture.** It does not bring back the lost light, and the fine dot
pattern stays.

**What was compared.** The other lane's master of this stack with `STREHL_HIGHLIGHT_KNEE=off`, sha256
2022e522651a78bb..., was developed with the edits, ground key, cleared dots and presets of the finished
picture.

- That master comes from another build (51297513726a). MEASURED (`scripts/kneemasters.py`,
  [tables/knee-masters.txt](qf-closeupfinish/tables/knee-masters.txt)): 99.976 % of its pixels equal the
  finished master's bit for bit. Where the two differ the luminance is the same and only the colour
  moves. So the roll-off is the only difference that matters.
- MEASURED control (`scripts/s5-kneeoff.py`, `scripts/kneeweb.py`,
  [tables/knee-web.txt](qf-closeupfinish/tables/knee-web.txt)): the finished master through the same
  command line gives both of the desktop's exports again, identical as shown.

**How many spots change.** MEASURED: 581 of the 757 burnt spots change by more than 0.01 of white, and
516 by more than 0.1. The brightest pixel is neutral in 246 spots of the finished picture and in 11 with
the roll-off off.

**What a person sees** (looks; `crops/knee-worst-glints.png`, `knee-blue.png`, `knee-yellow.png`, and
`knee-enlarged.png`):

- Yellow glints: the white middle turns yellow. This is the plainest gain. A few white pixels can
  remain.
- Blue glints: the white middle turns bright cyan-blue, like the scale round it. Single white pixels
  remain.
- The fine dark dot pattern round the blue glints is unchanged. So is the hard, flat look of a burnt
  middle.

**Is it the true colour?** The 1/25 s shots of the survey are not burnt, so they give the true hue.
`scripts/kneetruth.py` compares the raw colour of the burnt places in both exposures
([tables/knee-truth.txt](qf-closeupfinish/tables/knee-truth.txt)). It reads the raw frames, not the
finished pixels. 66 places were asked for, 60 of them drawn at random from the changed spots of 6 px and
more; 29 had enough burnt sites to read. MEASURED:

- 21 of 29 keep their hue within 15 degrees. The median turn is 9 degrees. Bright places that are not
  burnt agree to 1 degree (median of 29).
- **Yellow-green glints turn towards yellow**, by about 20 degrees at the ones that burn most: true hue
  74 to 80, shown 53 to 56. Green burns first and red catches up.
- Blue glints turn slightly towards pure blue, by 4 degrees at the median.
- Three places turn by more than 30 degrees: (3526, 1889) and (4084, 1878) from yellow to orange or red,
  and (7469, 1091) from cyan to blue-violet.

ARGUED: these places are strongly coloured in the unburnt shots, so white is wrong there. A yellow or blue a few
degrees off is nearer the truth. That is less sure for the three places that turn far.

**The rest of the picture.** MEASURED at Web size: 0.046 % of the pixels (1,978) change by more than 20
of 255 levels, and the ten places that change most are all burnt glints. The mean level moves by at most
0.03 of 255. At full size
0.022 % (13,068 px) change by more than 20 levels. Side by side at Web size I see no difference in brightness, ground or overall colour; a few
yellow points are a little more yellow.

**Correction to "The answer".** I wrote that the burnt glints do not show at Web size. That holds at a
glance. Enlarged, the white middles of the largest yellow glints can be found in the Web file too.

**Would I show it?** Yes, in place of the finished picture. The limits: this is one stack, and whether
the roll-off should be off for others was not tested here. The desktop drops the switch, so the owner
cannot make this version in Strehl today, and the steps below give the picture as first sent. Both
exports with the roll-off off are in `C:\strehl-scratch\impl\qf-closeupfinish\runs\`:
`knee-off-Web.avif` and `knee-off-HDR.avif`. They lack the name and copyright tags.

## To have it in the owner's own library

UNVERIFIED as a whole: these steps were not run end to end. The parts rest on section 1 (the same folder
gives the same master) and on the edits files, which carry no picture identity.

1. Copy `C:\strehl-scratch\impl\qf-closeupfinish\capture\glitter-weevil-close-up` (4.6 GB) to where the
   owner keeps captures.
2. In Strehl, add that folder to the Library and stack it with the usual settings.
3. Close Strehl. Copy the two files in [recipe/](qf-closeupfinish/recipe/) whose names start with
   `result.strehl` into the new stack's folder, beside its `result.tiff`.
4. Open Strehl again. Develop should show exposure 0.85 and nine cleared dots.
5. Export the ticked presets, Web and HDR.

## Kept on disk

`C:\strehl-scratch\impl\qf-closeupfinish\`, 7.3 GB: the input folder, the stack with both exports,
copies of the owner's preset files and published pictures, and the working files. No desktop started
here is still running.
