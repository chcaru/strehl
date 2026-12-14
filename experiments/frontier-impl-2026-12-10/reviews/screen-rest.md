# Review of lane screen-rest

Reviewer: independent, branch `impl/review-screen` from the lane's head 7a72aaa69. Under review:
[screen-rest.md](../screen-rest.md) and [screen-rest/](../screen-rest/), against its
[brief](../briefs/screen-rest.md), the plan's section 14.5 and the specifications in
`docs/proposals/2026-12-image-quality-frontier/`. Scripts, outputs and pictures of this review are in
[screen-rest/](screen-rest/); every number below is in `screen-rest/results/outputs.txt` with its command.
Build: candidate 10's command line, SHA-256 `8cb96750...f2f9f3`, copied to scratch. The lane's three developed
pictures were rebuilt and match its hashes (VERIFIED).

## Verdict

**The conclusion does not stand as written.** "Nothing left in the engine shows in a finished picture" survives
for most of the engine items, but four of its findings are wrong or unproven:

1. **D3's proxy is not D3.** It shows the owner the master's hue, which strips the owner's own recipe and, on the
   scarab, a hue computed from clipped negative channels. D3 as specified leaves the harlequin's orange golden; the
   lane's "salmon" comes from the proxy. D3 is a small change, not "plain at a glance". (MEASURED, DERIVED)
2. **D4's proxy runs after the finish with a pivot that moves with the crop.** At the specification's stage the
   operator keeps colour, but both versions darken the bright subject by half a stop to a stop and a half. A pair
   shown to the owner is a brightness choice first. (MEASURED on proxies, DERIVED)
3. **The restoration's refusal is not absent on candidate 10.** The two night-5 arms the lane could not read (D1,
   D3, 5 s) and the product-path render of D1 are written unrestored. The lane's "8 of 8" missed exactly the
   cases that fail. The cause is not clipping: no tile is planned, or depth fails. (VERIFIED from logs)
4. **F5's plant was the wrong operation in the wrong place.** Planted as the specification describes it, the
   veil is at the edge of visibility at its claimed size, not invisible. It still does not earn a lane. (ARGUED)

The verdicts on P3, P4's exact assembly (see the P4 section for this review's own renders), P1, P5, P6, R2, R4,
R5, C3, C4, C7, D7, D8 and D9 stand, with the notes in the table. The lane's controls are weaker than the
record says (below), and three items were closed without looking at the part of their claim that could show
(C2's near end, D6, P3's glint rims).

## 1. Did the lane look for the right thing?

The lane's one-line defect against the plan and the specification, for every item it closed.

| Item | The lane's defect | The specification's claim | Match | Consequence |
| --- | --- | --- | --- | --- |
| P3 | finest band 7 % lower in amplitude in patches 150 px apart | the same (14 % of B3 power, period 147 px on the butterfly); also soft quiet patches beside crisp grainy ones, the coherence loss of a mix (a few % of B3 signal-to-noise) and less error at glint rims | partly | Only the pattern was screened, in busy texture. The glint-rim part was not looked at. Verdict stands (section 3). |
| F5 | a layer behind a hair 3 % lower in contrast; planted as detail removed in a 24 px diagonal band | an additive smooth veil of the nearer hair's light within one blur radius (6.7 px) of the hair, 12 % of the background's level in one frame, half kept in the master (fold.md, F5) | **no** | Wrong operation and wrong place. Corrected plant below: at the edge of visibility. |
| P4 exact | grain and colour detail where groups are rebuilt or folded as one shot | the same; "most in dim stacks" | yes | The lane tested the right thing, on two stacks without moved members. |
| P1 | tone that follows depth from the lamp's wander | nothing today; needed under F2 and flash | yes | Stands. |
| P5 | a grain floor in the deepest shadows | nothing at today's tone; a floor after F2 or a lift by hand; the shared part sits in B1 and B2 and includes row structure (before-the-fold.md, P5, fusion.md 3.6) | mostly | The lane planted white noise, not a coarse, row-structured pattern, which the eye sees more readily. At 0.01 to 0.10 of an 8-bit code the difference cannot matter. Stands. |
| P6 | blue noise and hit detection on one row pair in six | the same; "probably nothing by itself" | yes | Measured on the green product master; a blue subject was not tried, but the colour carry rebuilds blue from green (p6.md, DERIVED there). Stands. |
| (R) | an unrestored, softer picture when a well-exposed short stack has too few clean tiles | restoration refused near clipping on a well-exposed stack (restore-bright.md) | yes | The check was incomplete (section 4). Overturned. |
| R2 | delivered sharpness about 0.6 of the target; gain only with R3 | "nothing alone" | yes | Stands. |
| R4 | corners restored differently from the centre | the same; "nothing now" | yes | Stands. The lane cites only the flat f/7.1 : f/8 row; the same table has f/8 : f/11 B2 falling from 2.88 at the centre to 1.49 in the corners and a v/h focus split of 13.7 units at f/8 centre (restoration.md, R4). The plan still says nothing now. |
| R5 | none in pixels | the same | yes | Stands. |
| C2 | none at the owner's step; saves planes | also step 4: the span runs past the nearest surface by red's focus offset plus one width (25 to 104 units), or red is soft at the near end (capture.md, C2) | partly | The near-end red was not screened. Not overturned; not confirmed. |
| C3 | none in pixels; the hold buys stillness | the same | yes | Stands. |
| C4 | f/7.1 finer only after a rebuilt restoration | the same | yes | Stands. |
| C7 | none in pixels | the same | yes | Stands. |
| D6 | none in pixels: a file format | "one file that is right on an SDR display and on an HDR display" (finish.md, D6). The owner's Web preset is an HDR AVIF; what a viewer with an SDR screen sees of it is the browser's tone mapping | **no** | The lane's Web emulation is the SDR rendition, a file the owner never exports, so it cannot see D6's defect. Not confirmed (section 6). |
| D7 | none directly | the same | yes | Stands. |
| D9 | 23 to 35 % of fine noise power, invisible | the same; not proposed | yes | Stands. |

Two items the lane marked visible were also misread, through their proxies: D3 and D4 (section 5).

## 2. The lane's controls

- **The eye.** Every visibility verdict is a model looking at PNG panels. The lane's P3 eye control (the finest
  band removed everywhere, side by side) shows that a uniform loss is seen. It does not show that the pattern's own
  structure can be seen. This review planted the band removed inside the half-phase patches only (B3 power 0.11 of
  today's there, 1.00 elsewhere): at 200 px native it is seen only faintly
  ([p3pair, patch](screen-rest/pictures/p3pair-moth-full-x1650-y1350-s200-patch1.0.png)). The display and eye
  chain is near blind to B3 patches at this period. That supports "not visible" for P3, for the same reason that
  any defect in this band cannot show (ARGUED).
- **P3's sizes** (MEASURED, `p3check.py`, the specification's own bins). The plant labelled 7 % reads 0.94 of
  today's B3 power in the half-phase bin, under half of the claimed 0.857. The 21 % plant reads 0.82, about the
  claimed size; 50 % reads 0.61. The record's "plants of 7, 21 and 50 %" therefore span about 0.4 to 2.8 times the
  claimed defect. Not seen at any of them (this review's eye agrees: [p3 lane 21 %](screen-rest/pictures/p3pair-moth-full-x1650-y1350-s200-lane0.21.png)).
  The plant was applied to the finished picture, after the restoration; the specification shows the restoration's
  gain flat across B3, so the stage does not change the ratio (DERIVED there).
- **F5's plant** removed fine detail; the defect adds light. See section 3.
- **P4** had no control that makes the measure fail; the lane says so.
- **(R)** was called VERIFIED on 8 of 10 arms; the 2 missing were the 2 that fail.

## 3. Adversarial looks

The six highest-ranked items among those the lane closed: P4 (rank 2), C2 and C3 (3), R2 (6), P3 (9), P6 (14),
P1 (15). R2, C3 and P1 change no pixel alone by their specifications, and C2's step costs nothing at f/8; there
is nothing for an adversarial crop to find in them. The rest:

- **P3.** The pattern was measured on the butterfly (`D:\StrehlCaptures\stack-1796648455445-2293`), which is the
  lane's "moth" (its `render.log` names that stack): the lane did look at the right subject. Adversarial regions:
  the wing's scale rows (the finest regular structure in the library) and a black wing field where grain carries
  B3. Neither shows the claimed pattern, and the band removed in patches is barely seen (above). Verdict stands:
  measurable, not visible (ARGUED). Not screened: the glint-rim error the specification also claims.
- **P6.** Not re-measured. The adversarial case would be a blue subject with colour carry off; the owner's weevil
  in the library is such a master (rendered 2026-12-05 with carry off). Left as an open check, not a lane.
- **F5** (rank 18, looked at because its plant was wrong). Planted as specified: the hair's excess light, in the
  hair's colour, spread by a 6.7 px disc and added beside the hairs, scaled so that the mean added light within
  one radius is 6 % (the master's share), 12 % (one frame) and 30 % of the background's level there; harlequin,
  cream hairs over dark pits ([f5 veil](screen-rest/pictures/f5-harl-full-x6800-y3000-s300-today-veil6-veil12-veil30.png),
  origin 6800, 3000, 300 px). At 6 % a faint haze in the dark gaps, at the edge of what can be seen; 12 % is seen;
  30 % is plain (ARGUED). The plant covers in-focus hairs too, which overstates where the real veil lives. F5 is
  not "invisible"; it is at the edge, and it still needs F4's mattes, which are not built. No lane.
- **P4.** See the P4 section.

## 4. The refusal (R) on candidate 10

Lane expose-long's candidate-10 logs of night 5 (read only), the two the lane had not yet seen and the product-path
render made since (VERIFIED from the logs; `screen-rest/results/outputs.txt`):

| Render | Exposure, planes | Restoration |
| --- | --- | --- |
| D1 | 5 s, 8 | NOT APPLIED: 0 usable in-focus tiles (0 planned, 0 near clipping) |
| D3 | 5 s, 8 | NOT APPLIED: the same |
| P (D1 on the product path) | 5 s, 8, the product's ladder | off: depth measurement failed, 3 908 of 235 224 cells with a focus peak |

This review's own renders of the product-path stack reproduce it, default and exact alike (depth failed: 3 908
and 3 519 cells; MEASURED, P4 section). So 3 of 11 candidate-10 renders of night 5 are written unrestored, all at 5 s with 8 planes. The cause is not the
near-clipping test the item is named for: no tile is planned at all, and the stored fit (1 to 7 usable tiles) and
the member fallback (8 or more merged) do not cover zero. The picture defect is the item's: an unrestored, softer
picture. This review did not show it at native scale, because no restored twin of these stacks can be made with
the switches in the build. It does not arise at the owner's present exposure (today's planner keeps it on the
scarab, plan row 36). It arises if a longer exposure from C1's parked change is adopted. Verdict: **occurs**,
not absent; a short investigation (why an 8-plane 5 s stack plans no tile and finds no depth) belongs with C1's
exposure work, not on its own.

## 5. The proxies for D3 and D4

### D3

The specification (finish.md, D3): after the knee and gamut map, replace the per-channel display curve
`T(x) = x + (3x^2 - 2x^3 - x) c` with the same curve on luminance; scale OKLab L and C by `(Yd / Y)^(1/3)`; scale
C by `1 + kappa (gamma - 1)`; reduce chroma at constant L and h into the gamut. It holds the hue of the colour
that reaches the display curve, which already carries the owner's recipe.

**The lane's proxy is wrong in three ways** (`d3hue.py crop`):

1. It takes the hue from the master, so it also removes every hue change made by the owner's recipe: vibrance
   +25 to +50, saturation +10 to +25, the Adaptive layer's colour 0.9 and the highlights control, which D3 does
   not touch (MEASURED: every recipe read holds them).
2. Its OKLab conversion clips negative channels to zero before taking the hue. The scarab's master has a negative
   channel in 57 % of the crop's lit pixels; the clipped hue differs from the true one by up to 6.6 degrees at the
   90th percentile (MEASURED). The "pink points" in the scarab's cores are this fault.
3. It keeps today's lightness and chroma, so it cannot show what D3 does to them.

**A proxy that follows the specification** (`d3spec.py`, DERIVED): the full-size SDR picture is the display curve
applied per channel to the post-knee colour (`crates/strehl-edit/src/image.rs`, `display_finish`), and the curve
is monotone, so each channel is inverted exactly to that colour; then D3's steps 2 to 5. Controls: a neutral ramp
changes by 0 codes; a gold swept over 7 stops drifts -6.5 to +9.9 degrees today and 0.0 under the proxy
(MEASURED).

| Crop | Hue change against today, median (D3 / lane proxy) | OKLab difference x100, median / p95 (D3 / lane) |
| --- | --- | --- |
| harlequin 6800, 3000, 400 | -0.5 / -3.2 degrees | 1.30 / 4.41 against 0.81 / 3.32 |
| scarab 6400, 3000, 400 | +4.1 / +3.6 | 0.91 / 2.28 against 0.42 / 1.29 |
| moth 1600, 1400, 400 | +6.2 / +4.9 | 1.18 / 3.63 against 0.59 / 1.64 |
| harlequin Web region 6300, 2500, 1494 | | 0.54 / 2.70 against 0.08 / 2.25 |

What it looks like (ARGUED, this review's eye):
[harlequin](screen-rest/pictures/d3-harl-full-x6800-y3000-s400-today-laneproxy-specproxy.png): today, lane proxy,
D3. Under D3 the orange stays golden and its brightest hairs go a little paler; the lane's salmon does not happen.
[Harlequin at Web size](screen-rest/pictures/d3-harl-webregion-x6300-y2500-s1494-to400-today-specproxy.png): a
slight paling of the band's highlights. [Scarab](screen-rest/pictures/d3-scarab-full-x6400-y3000-s400-today-laneproxy-specproxy.png):
the yellow ridges a little lighter, no pink points. [Moth](screen-rest/pictures/d3-moth-full-x1600-y1400-s400-today-laneproxy-specproxy.png):
a small change. Over the whole moth D3 moves orange-gold +4 to +6 degrees in the low and mid tones and -5 to -7
in the highlights; on the harlequin +2 to +3 and -3 (MEASURED, survey).

**Fit to show the owner:** the lane's D3 pictures are not; they would mislead. The review's pictures are fit as
"what D3 does on the SDR path", with two limits: they do not show the HDR finish D3 also changes, and on colours
outside sRGB they show the sRGB gamut cut only. D3 is a small change of lightness and chroma in golds, visible
side by side on the harlequin's highlights; it is not the item that "shows plainly".

### D4

The specification (finish.md, D4): the local Laplacian on the master's log2 luminance, residual about the
subject's matte-weighted median level, its gain multiplying the master before the finish.

**The lane's proxy** (`d4relief.py`) runs on the display-linear luminance of the finished picture and takes the
pivot from the 1 600 px window around each crop, so the residual law changes with where the crop sits. Its gain
multiplies display values after the display curve, so the orange loses chroma with its lightness: OKLab chroma
0.136 to 0.115 on the harlequin's orange, chroma over lightness unchanged at 0.188. At the specification's stage
the finish's curve acts on the lowered level and the orange keeps more colour: chroma 0.128, chroma over
lightness 0.199 (MEASURED on the panels, `d4chroma.py`). "The orange flattens" is partly the proxy's doing.

**A proxy at the specification's stage** (`d4spec.py`, DERIVED): the same operator and parameters on the master's
luminance, the pivot from the whole picture's subject (matte: what today's picture shows above black), the gain
written into a scratch copy of the master and developed by candidate 10's command line with the owner's recipe.
The ground is unchanged (0 px, MEASURED).

| Crop | Display luminance change, p5 / p50 / p95 stops; mean (lane / specification stage) |
| --- | --- |
| harlequin 6800, 3000, 400 | -0.83 / -0.73 / +0.95, x0.60 against -0.62 / -0.50 / +0.98, x0.70 |
| harlequin, one exposure gain keeping the window's median | -0.51 / -0.41 / +1.09, x0.75 |
| scarab 6400, 3000, 400 | -1.16 / +0.08 / +0.52, x0.57 against -1.53 / -0.25 / +0.27, x0.52 |

([harlequin](screen-rest/pictures/d4-harl-full-x6800-y3000-s400-today-laneproxy-specstage-relief0.6.png),
[matched exposure](screen-rest/pictures/d4-harl-full-x6800-y3000-s400-today-laneproxy-specstage-relief0.6m.png),
[scarab](screen-rest/pictures/d4-scarab-full-x6400-y3000-s400-today-laneproxy-specstage-relief0.6.png).)
At the specification's stage the orange keeps its colour and the pits open by about a stop, but both versions
darken the bright subject: half a stop on the harlequin's band, about a stop and a half on the scarab's brightest
ridges (MEASURED on the proxies). The specification's "slightly less brilliance" understates it at the owner's
placement; the operator was only ever rendered on the lifted prototype (finish.md, D4, "Depends on").

**Fit to show the owner:** neither as it stands. A fair pair needs the exposure matched on the subject (the
`match` variant above is a start), so that the owner judges relief, not brightness, and it should be made at the
specification's stage, not after the finish.

## P4: the exact assembly on moved members

The lane rendered the product stack and night 5's A1, where windows-first already assembles almost every group.
The adversarial cases are stacks whose members moved: night 5's S-on (the furnace running, "Moved while shooting:
14 of 16 planes", `stack-1797247975739-52011`) and D1 on the product path (5 s, the longest groups,
`stack-1797247677323-52011`, members up to 0.55 photosite from their places in its log). Four renders, candidate
10, GPU fold, the lane's render script with this review's paths (a fresh private cache per arm holding a copy of
the owner's cutoff store, `gpu.lock`, 35 GB free at each start), every exit 0, capture listings unchanged
(MEASURED; `screen-rest/results/p4-renders.txt`, `p4-log-lines.txt`):

| Arm | Master SHA-256 | Groups (log) | Restoration |
| --- | --- | --- | --- |
| S-on default | `ea7e9cea...` | 5 assembled, 11 rebuilt from measured positions | on |
| S-on exact | `a3ad7541...` | 7 assembled (4 exactly), **9 still rebuilt**: "witness tiles disagree locally" | on |
| D1 default | `99695a36...` | 6 assembled, 2 rebuilt | off: depth failed |
| D1 exact | `00df49ad...` | 8 assembled exactly | off: depth failed |

Both pairs developed with the default recipe; 200 px tiles over the subject, including dim tiles and edges
against the ground (`p4look.py`; MEASURED):

| Stack | Worst tile, luminance rms (8-bit codes) | Worst tile, chroma rms (OKLab x100) | Fine-band power, exact over default, p5 / median / p95 |
| --- | --- | --- | --- |
| S-on | 0.71 at (8900, 4900) | 0.22 | 0.93 / 0.99 / 1.01 |
| D1 | 2.44 at (8100, 4300) | 0.44 | 0.89 / 0.98 / 1.03 |

At the worst tiles, native, default beside exact, the two are the same picture to this review's eye
([S-on](screen-rest/pictures/p4-son-default-vs-son-exact-lum-full-x8900-y4900-s400.png),
[S-on chroma](screen-rest/pictures/p4-son-default-vs-son-exact-chroma-full-x6100-y2900-s400.png),
[D1](screen-rest/pictures/p4-d1-default-vs-d1-exact-lum-full-x8100-y4300-s400.png); ARGUED). Exact carries
about 2 % less fine-band power at the median: less grain or less detail; this measure cannot say which.

**Verdict stands: measurable, not visible.** One finding the lane could not have seen: on the stack where members
moved most, the switch does not reach the groups that matter. It still rebuilds 9 of 16 because their witness
tiles disagree locally (VERIFIED from the log). Exact assembly is not the cure for a moving stand.

## 6. What the screen could not see

- **HDR on an HDR screen.** The owner's Web preset is an HDR AVIF; every Web crop here and in the lane is the SDR
  rendition. Glint cores above SDR white, D3's change to the HDR finish and D4's loss of brilliance are judged
  only in SDR.
- **An SDR screen showing the HDR file.** What a browser's tone mapping makes of the owner's Web file is D6's
  whole claim and was not looked at.
- **Wide-gamut display.** Crops are sRGB; the scarab's master holds colours far outside it (a negative channel in
  57 % of one crop). Colour differences a Display P3 or Rec.2020 screen shows (D3, D8) are cut here.
- **Motion in the desktop.** Phase patches (P3) and aliasing in the zoomed-out view (D5's note) while panning or
  zooming; the preview against the final.
- **Print.** A 9504 px master printed at 300 ppi is about 80 cm wide and is viewed nearer than a screen
  crop: closer to native scale for P3 and F5 than any Web view.

## 7. Items that deserve a build lane now

None. D3 is the only candidate and it is small: show the owner the specification-stage pairs first
(`d3-harl-...-specproxy.png`, full and Web). D4 needs an exposure-matched pair at the specification's stage before
anyone asks the owner. The unrestored 5 s stacks of section 4 belong to C1's exposure work. F5 waits on F4.

## Scratch

`C:\strehl-scratch\impl\review-screen\` (developed pictures, four renders, the D4 masters) was deleted at the
end, one `Remove-Item -LiteralPath` per subfolder. Under rule 58 the renders are replaced by their command
(`screen-rest/scripts/batch.ps1`, `render.py`), the build identity and their masters' SHA-256
(`screen-rest/results/p4-renders.txt`); the developed pictures by `develop.py` and their hashes in
`screen-rest/results/outputs.txt`. No review of them is scheduled. The captures and the owner's library were
read only.

## Second pass, 2026-12-14: the lane's follow-up (eca345691)

Asked by the coordinator: D6 in a real viewer, how the owner's pictures reach visitors, the fixes, and one line
each on the lane's C2 and D3/D4 follow-ups. Scratch `C:\strehl-scratch\impl\review-screen2\`, deleted at the end.
Scripts `screen-rest/scripts/d6-*`, numbers `screen-rest/results/d6-*`, pictures `screen-rest/pictures/d6-*`.

### D6 in a real browser

**What could be run.** Only Microsoft Edge 159.0.4402.55 is installed (no Chrome, no Firefox). It was run headless
(`--headless=new`), from local files, with a fresh profile folder in scratch, every network path closed (proxy to
127.0.0.1:9, background networking, sync and component update off), device scale 1. Each run exited 0; no Edge
process with this profile was left (`d6-edge-runs.txt`). The owner's running Edge windows and profile were not
touched. Windows Photos was not tried: it cannot be scripted without the owner's session.

**Files** (DERIVED from the owner's recipes, candidate 10's command line): for harlequin, moth and scarab, the full
picture once as the Web preset writes it (`develop --hdr`: PQ, Rec.2020) and once as an SDR AVIF, both at quality
90. They are full size, not 2546 px: the CLI has no reduced export. A tone map acts per pixel, so the size does not
change what it does to light and colour. The owner's real Web file
(`strehl-1794242079224-12992-0\green-gold-scarab-result-Web.avif`, broad bright green elytra) was also shown; it
has no SDR twin.

**Controls** (MEASURED, `d6-edge-measure.json`). The SDR panels equal the libavif decode of the same file to 1 code
(mean 0.5, the 10-bit to 8-bit rounding). `--force-color-profile=srgb` gives byte-identical screenshots to the
default, and `hdr10` changes them. So a headless screenshot is composited for an sRGB screen and does not read this
PC's display or its HDR switch. What a windowed Edge does on an HDR screen is not shown here.

**What Edge shows of the HDR Web file on an SDR screen** (MEASURED, mean display-linear light against the SDR export
of the same edits):

| Picture | File peak (lane) | Native 400 px crops | Whole picture (scaled to 600 px) | At code 255: SDR / HDR file |
| --- | --- | --- | --- | --- |
| harlequin | 221 nits | 0.97 | 0.91 | 2.8 % / 2.6 % (crop) |
| moth | 1 199 nits | 0.51 to 0.53 | 0.44 | 2.0 % / 0.07 % (crop) |
| scarab | 1 064 nits | 0.51 to 0.52 | 0.41 | 1.1 % / 0.06 % (crop) |

Edge does not clip at reference white (the lane's arm A) and does not keep the light (arm B). It darkens the whole
picture in step with the file's own peak: where the recipe keeps the peak near 203 nits the picture is nearly the
SDR one, and where glints reach 1 000 nits it shows about half the light, and the highlights lose their white
(ARGUED from these three; Chromium's curve was not read). To the eye
([moth](screen-rest/pictures/d6-edge159-headless-moth-x1600-y1400-s400-sdr-vs-hdrweb.png),
[scarab](screen-rest/pictures/d6-edge159-headless-scarab-x6400-y3000-s400-sdr-vs-hdrweb.png),
[moth, whole picture, orientation only](screen-rest/pictures/d6-edge159-headless-moth-overview-600-sdr-vs-hdrweb.png)):
plainly darker and duller, about a stop, on any subject with bright glints. The harlequin pair is the same
picture to the eye ([harlequin](screen-rest/pictures/d6-edge159-headless-harl-x6800-y3000-s400-sdr-vs-hdrweb.png)).
The owner's real file is shown dim but whole
([owner's Web file](screen-rest/pictures/d6-edge159-headless-owner-web-file-overview-1206.png), 225-nit peak).

**Firefox** could not be run. The lane's arm C is its own arithmetic on a reading of Mozilla bug 1793091. The
arithmetic is consistent (203 nits as a share of 10 000 is 0.02 of white), but whether today's Firefox behaves so
is UNVERIFIED here.

**Verdict on the lane's claim 1.** D6 is visible, and more so in Chromium than the lane modelled: not "close to the
SDR picture" but about half the light on bright subjects (MEASURED in Edge 159). The Firefox half stands
unverified.

### How the owner's pictures reach visitors

Read only: `tools/README.md`, `tools/photos/README.md`, `tools/photos/build_photos.py` and
`app/src/components/photography/MacroImmersiveGallery.tsx`.

- **The site never serves the Strehl Web export.** The macro album's sources are the full-size HDR exports
  (`result-edited.avif` in the Strehl library folders; `build_photos.py`, `ALBUMS`, "macro").
- **SDR visitors** get thumb, medium and large SDR AVIFs. `build_photos.py` makes them by tone-mapping the HDR export
  with ffmpeg: PQ to linear with `npl=100`, then `tonemap=hable:desat=0` (`tonemap_to_srgb`).
- **HDR visitors** get 640, 1 600 and 3 200 px PQ AVIFs (`build_travel_assets.py --hdr-only`) through
  `<source media="(dynamic-range: high)">`.
- **The download** ("original") is a byte copy of the HDR file.

**What SDR visitors see** (MEASURED: the site's filter chain, run with this PC's ffmpeg 8.1.1 on the same PQ samples
decoded by libavif, against the Strehl SDR export of the same edits; `d6-site-hable.jsonl`): mean light 0.82 to
0.85 of the SDR export, and median chroma down 16 to 27 % (harlequin 0.051 to 0.040, moth 0.049 to 0.036). The ffmpeg used here cannot
open the CLI's AVIF directly, so the samples were passed raw with the file's tags; that the site's own ffmpeg
decodes them the same way is ARGUED. To the eye the site's copy is flatter and paler: the harlequin's orange loses
its depth ([harlequin](screen-rest/pictures/d6-site-harl-full-x6800-y3000-s400-sdrexport-vs-sitehable.png),
[moth](screen-rest/pictures/d6-site-moth-full-x1600-y1400-s400-sdrexport-vs-sitehable.png),
[scarab](screen-rest/pictures/d6-site-scarab-full-x6400-y3000-s400-sdrexport-vs-sitehable.png)).

So on the site, D6's defect does not reach SDR visitors. A different one does: the gallery's own tone map replaces
the owner's SDR rendition. D6 as found reaches people who are sent the Web file itself, and people who download
the original. A Firefox visitor on an HDR screen would be sent the PQ tier, if Firefox reports
`dynamic-range: high` there (UNVERIFIED).

### The fixes, smallest first (none built)

1. **The Web preset exported as SDR.** The command line already writes an SDR AVIF (`develop` without `--hdr`). It
   costs a preset change. Anyone sent the file sees the owner's SDR rendition exactly, in every browser. HDR
   screens lose the glints' headroom.
2. **Two files, chosen by the page.** The site already chooses by `dynamic-range`. The fix is in the site's build:
   make the SDR tiers from an SDR export of the same edits instead of hable from the HDR file. That means one more
   export per picture and a change to `build_photos.py` (a source per tier). SDR visitors then see the owner's
   rendition; HDR visitors keep the PQ tier. It does not help a file sent on its own.
3. **One file, an SDR base with a gain map (D6).** This needs encoder work: ISO 21496-1 metadata; JPEG first, AVIF
   when the container gains the derived item; one more full-size 8-bit plane; file size not measured. SDR viewers
   that read the map see the SDR rendition, HDR viewers the headroom, and viewers that ignore the map see the SDR
   base. Largest cost; viewer support varies.

### The lane's other claims

- **C2's near-end red, "not found": stands.** It has a planted control the measure sees, and blue as a control that
  falls further. Not re-measured here (ARGUED).
- **D3, the grey-blend fault: stands.** `d3spec.py` inverts the curve after `gamut_map`, which D3 replaces. The
  lane's 1 to 8 % of lit pixels (12 % of the harlequin's saturated orange, -8.4 degrees there) was not re-measured.
  The review's D3 pair is fit to show the owner as "approximately what holding hue would do on the SDR path", with
  the most saturated tenth of the orange labelled approximate. It must not be shown as the Web picture.
- **D4 matched: stands as stated.** Matched to today's mean light, Relief lifts the darkest tenth by 1.2 to 1.6
  stops, close to the body lift the owner refused (Q47). The owner should be told so with the pair.
