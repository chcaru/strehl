# qf-sternocera: white paper for the light, then the second jewel beetle

Lane `impl/qf-sternocera`, ledger row `quality-fixes-qf-sternocera-2026-12-22`, base main f3b9660e6. Not reviewed. The
plan for the beetle is [plan.md](qf-sternocera/plan.md); the paper, the two passes and what the pictures show follow in this order.

## The white paper (2026-12-22)

It serves [2026-12-light-source.md](../../docs/proposals/2026-12-light-source.md), section 8, step 0, item 1.

**The target:** a sheet of white printer paper on a PTFE block at the subject's place. The block is slightly bent and
scuffed; the white backing keeps light from being lost through the sheet. **The lamp:** Schott KL 1500 LCD at its highest
level, 6, aperture E, both by the owner's words. So this is the most it gives with the guides where they stood. It drew
202 to 203 W and had been lit by the owner for an unknown time. **The camera:** single frames, f/8, ISO 100, focus 59523 as found.
The polarisers were
on the lens and on the light guides, crossed by hand as for the first beetle (the owner's word, asked afterwards). The
crossing changes a little each time it is set.

**Eleven frames**, in `C:\strehl-scratch\impl\rig\caps\sternocera\`: `stack-1798003947104-651` (1/30, 1/8, 1/2, 2 s) and
`stack-1798003982809-651` (1.6 s three times, 1/60, 1/250, 1/1000 s, 1.6 s). All eleven match the size and SHA-256 the
host wrote down (MEASURED, `whole.py`). Measured by `paper-measure.py`; figures in [paper.json](qf-sternocera/paper/paper.json).

### Light

- **Signal:** 8,790 electrons a second in green (MEASURED, with the proposal's 0.400 DN per electron; two repeats give
  0.402). Every colour lay under 0.4 of full scale at 1.6 s. The rate agrees within 0.4 % from 1/30 to 2 s.
- **By the proposal's own sum: about 890 lux** (DERIVED; 600 to 1,380). This is the figure to put beside its 1,400.
- **Probably nearer 440 lux in truth** (DERIVED; 300 to 690). The proposal takes 0.47 for the polariser on the lens and
  then a further 0.5 that it does not explain. Paper scatters light in every polarisation, and 0.47 already counts that
  loss. With the further half left out the light is half as strong.
- **Assumed:** paper reflects 0.90 (0.80 to 0.95) and equally to all sides; working f-number 15.1 (5 % either way),
  measured on an earlier close-up near this focus; saturation at 0.78 lx s for ISO 100 (25 % either way), a figure for
  daylight, used here for halogen light; lens 0.9; polariser on the lens and crossed.
- **What would make it wrong unseen:** a polariser that was not there, or not crossed. The electrons a second would not
  show it. If none was on the lens, the light is about 210 lux.
- **For the decision:** every reading is far below the 5,000 lux at which the proposal calls new heads a weak buy. On its
  own sum the two heads gain about 0.7 of a stop more than it says. How much of their light arrives is still not measured.
- **The weevil's body** gave 770 electrons a second. Against this paper that is a reflectance near 8 % (DERIVED), if the old
  bulb was as bright as this one. The proposal assumed 5 to 10 %.

### Evenness

[Map](qf-sternocera/paper/paper-evenness.png). Smoothed, the brightest place is 1.27 times the darkest. The brightest lies
up and right, at (7970, 1658); the darkest is the bottom left corner. Left edge 0.91 of the middle, right edge 1.03; the middle
is 1.05 times the mean of the corners (MEASURED). **The lamp's unevenness and the lens's fall-off cannot be told apart from
this frame alone.** A lens darkens evenly round its middle, so the slope from left to right is not the lens's: it is the
lamp's, or the sheet's tilt on the bent block (ARGUED). No hot patch shows.

### Bands across the read-out

| Time | Wave in the row means, amplitude | Floor |
| --- | --- | --- |
| 1/60 s | 0.30 % | 0.05 % |
| 1/250 s | 3.1 % | 0.11 % |
| 1/1000 s | 4.2 % | 0.85 % |
| One 1.6 s frame over another | 0.007 % | 0.001 % |
| The same with 1 % planted | 1.00 % | |

All MEASURED; from crest to trough it is twice the amplitude. Each has the same 12.1 waves over the frame, which is 120 Hz in a read-out of
0.10 s. All three fit one ripple of the light of 4.3 to 4.7 % (DERIVED). The hunt log had 3.1 % at 1/250 s too. **So highlight
groups at 1/250 s and shorter carry bands.** 1/60 s is nearly clean.

### Steadiness

The repeats read +0.24 and +0.29 % over the first in green, the last frame +0.25 % (MEASURED). That covers about half a
minute, not the few minutes that were asked for.

### The session

- The driver refused to start at first, because the camera and the lamp were on already. The owner had switched them on and
  gave them over.
- Restored in full: both plugs off at 0 W twice, no timer left, the heating at the setting found, camera, lens and plan as
  found.
- **The host's own "lamp off" did not come through in 150 s.** The host accepted the command (its request log); its state never
  showed the lamp off. The direct cut then read it off at 0 W. Whether the host had switched it late or the cut did is
  not known, because the driver did not read the plug in between. The cause is not known either: plug reads have failed
  before. The driver now waits 30 s, reads the plug, then cuts it.

## A first look at the beetle (2026-12-22)

Three single frames, 1.6, 6 and 25 s, f/8, ISO 100, `peek.py`; read by `peek-look.py`. Folder
`caps/sternocera/stack-1798006279660-651`. Restored in full; the host's own "lamp off" took 7 s this time.

| Body, green, one site | 6 s | 25 s | First beetle, 6 s, plane 54 |
| --- | --- | --- | --- |
| Electrons, 10th, 50th, 90th percentile | 27, 62, 312 | 105, 244, 1,235 | 43, 168, 710 |
| Share of clipping, median | 0.16 % | 0.62 % | 0.43 % |
| Signal over noise, median (DERIVED, injected model) | 7 | 15 | 13 |
| Sites at the clip | 6 | 2,788 | 3 |

- **1.45 stops darker than the first beetle in the median** (MEASURED), 0.7 to 1.45 over the three percentiles. Smoothed
  light, so blur moves the median less than it moves the glints. At 1.6 s no site clips.
- **The focus was far off on the wing cases.** The clip counts are therefore lower bounds. The host puts the lens back to 59523,
  the place it remembers, whatever was set by hand.
- The discs of out-of-focus glints are up to about 280 px wide. On the first beetle such discs of about 210 px stood
  2,400 focus units from their focus. By that rule the wing cases lie near 62,500 to 63,000 (DERIVED, rough), if they are
  the nearer part. The lens ends at 63,487.

## The second and third look (2026-12-22)

The owner brought the view out and turned the lens polariser about 10 degrees from crossed, by hand. The second look
(`stack-1798007563820-651`) was shot at the remembered focus, 59523, and shows nothing but blur. The third searched the lens's
travel first (`find-focus.py`, 21 single frames, `stack-1798007903701-651` and `stack-1798007988175-651`) and found the
subject sharp at 36231. Its 1.6, 6 and 25 s frames are in `stack-1798008032790-651`. All restored in full.

| At 6 s, green | Third look | First look | First beetle |
| --- | --- | --- | --- |
| Body, electrons, 10th, 50th, 90th percentile | 103, 317, 1,494 | 27, 62, 312 | 43, 168, 710 |
| Signal over noise, median (DERIVED) | 17 | 7 | 13 |
| Sites at the clip | 229,693 (0.38 %) | 6 | 3 |
| Ground, darkest 2 %, DN | 10.8 | 2.4 in the free corner | 2.6 |

- At 1.6 s 57,707 sites clip, at 25 s 622,637 (1.0 %); 95 % of those at 1.6 s are green (MEASURED).
- The body gained 2.3 stops on the first look. The turn, the framing and the smaller magnification all have a part in it.
- Red over green in the body's middle tones went from 0.37 to 0.47; the white paper reads 0.49. The dark parts are greyer,
  the bright ones still green (MEASURED ratios; the framing differs).
- Sharp tiles lie at 33,600 to 36,200 on the body, most at 34,900 and 36,200. The head, the legs and the antennae are lower.

## A finding about the product: the calibration can miss the subject after a change of framing

Not mended here. On connecting, the host puts the lens back to the place it remembers. The one-button calibration then
searches only about 3,000 focus units either side of it, or of the marks if they are set (VERIFIED in the code,
`capture-measure.rs` `seed`, `capture-sweep.rs` `window`). When the owner changed the framing, the subject's focus moved from
about 59,500 to 36,231 (MEASURED), 23,000 units away. The calibration would have searched where nothing is sharp
(DERIVED; it was not run). A search of the whole travel exists in the product as a separate command. Using it as the
fallback when the near search finds nothing would cure this.

## The capture (2026-12-23, at night)

The rig ran for 3 h 35 min. Everything planned was captured. The settings and the reasons for them are in
[settings.md](qf-sternocera/settings.md), written before each pass.

### The state left behind

- **Camera and lamp off,** by the host itself; both plugs read off at 0 W twice, no timer on them, their saved settings as found.
- **The heating** given back by the hold program's own release; the setting equals the one found, read twice. The Heating tick as found.
- **The lens rests at 35,788,** where the calibration found the most of the subject sharp. It was found at 59,523. This is the
  root's decision, so that the next calibration starts at the subject.
- **The host's Start and End marks are set,** at 34,830 and 36,174. They were unset, and the driver cannot unset them.
- **The product's note of the kept survey points to a folder that has moved.** The survey's frames went from `caps/javanica` to
  `caps/sternocera` with the rest. The file is the product's own and was not edited.
- Camera settings, the rest of the host's plan and managed power as found. The guard was disarmed, the test desktop closed, the background
  receiver was not touched.

### What was captured

All in `caps/sternocera`; [complete.json](qf-sternocera/night/complete.json) (MEASURED: `complete.py` on the runs' own files, no missing group, frame
or receipt; one frame planted as missing is reported).

| | Folder | Planes, focus | Groups, frames | Size | First to last frame |
| --- | --- | --- | --- | --- | --- |
| First dark set | `stack-1798023666379-651` | 8 groups, 6 and 25 s in turn | 8, 32 | 0.7 GB | 8.5 min |
| **Pass A** | `stack-1798026419110-651` | 131, 33,390 to 36,510, step 24 | 264, 1,056 | 30.6 GB | 46.2 min |
| Exposure test, 2.5 s | `stack-1798029270938-651` | 10, 35,550 to 35,766 | 10, 40 | 1.5 GB | 2.0 min |
| Exposure test, 10 s | `stack-1798029426875-651` | the same | 10, 40 | 1.9 GB | 6.6 min |
| Exposure test, 2.5 s again | `stack-1798029890702-651` | the same | 10, 40 | 1.5 GB | 2.0 min |
| **Pass B** | `stack-1798032169768-651` | 169, 34,830 to 36,174, step 8 | 339, 1,356 | 40.3 GB | 61.0 min |
| Last dark set | `stack-1798035902616-651` | 8 groups, 6 and 25 s in turn | 8, 32 | 0.8 GB | 8.5 min |

Also there: six steadiness groups, the calibration's survey (99 frames), 15 single frames beyond the ends, 20 headroom groups.

- **Both passes:** 2.5 s, highlight groups of 1/3 and 1/30 s on every second plane, four shots, f/8, ISO 100, the heating held and settled.
- **One group was taken again,** in pass A at focus 35,070: tiles disagreed by 0.53 px against a limit of 0.51. The second try passed. Pass B
  needed none. Every plane of both passed the checker while it ran.
- **The host's reaction to pinned glints never fired,** so 1/30 s held them by the host's own count.
- **The lamp** drew 202.6 to 204.1 W through both passes.

### What went differently from the plan

- **The subject is shallower than thought.** Parts peak from 33,700 to 36,130, not from 32,000 to 37,000. Pass A needed 131 planes, not 240.
  That is why the root chose 2.5 s over 1.6 s with two rungs, and why the test fitted into pass A's hold.
- **Pass B has 169 planes, not 230:** what one hold allows with the last dark set in it.
- **The test desktop was not ended after pass A.** The heating hold belongs to the desktop that took it. The automatic stack it began was
  cancelled through the control interface about 3 s after the pass, and its cache folder was then blocked (`nostack.py`).
- **The first call for the calibration was refused,** because the lens was still moving. The second one ran.

### A first reading of the dark sets

Mean over black in smoothed patches, two frames of each time read from each set: 0.15 to 0.38 DN in the first, 0.07 to 0.53 DN in the last. No gradient
that would point to stray light. In the last set, with the camera on for over three hours, the first frame at 25 s has 12,117 sites over
60 DN and one taken about seven minutes later 3,694; in the first set it was 23 and 24 (MEASURED). So the camera after the passes makes far more hot sites,
and they fade within minutes in the dark set; that warmth is the cause is ARGUED. The full analysis is item 4 below.

### What the checker saw while it shot

Counted by `checker.py` from the checker's own journal; no capture file was opened ([checker.json](qf-sternocera/night/checker.json), MEASURED).

| | Pass A | Pass B |
| --- | --- | --- |
| Base groups | 132, one of them the retake | 169 |
| Base groups slipped by a whole photosite | **0** | **0** |
| 1/3 s groups rated `demote` | 2 of 66 | 0 of 85 |
| 1/30 s groups rated `demote` | 35 of 66 | 34 of 85 |
| of these, too dark to measure their offsets | 17 | 1 |
| of these, offsets that do not cover the four sites | 8 | 1 |
| Light, first frame of a plane against the plane before, median and largest | 0.12 %, 1.3 % | 0.09 %, 0.9 % |

- **No base group slipped.** On the first beetle, at 6 s, 16 to 26 of 107 did. The subject, its framing and the exposure all differ, so the shorter
  time is a likely cause, not a shown one. The count can fail: eleven highlight groups show offsets that are not the nominal ones.
- **About half of the 1/30 s groups are rated `demote`**, as on the first beetle's highlight groups. Most of that frame is dark, so the measure
  has little to hold on to. What the stack does with them is in item 6 below.
- **The light** added up over a pass drifts by 5 to 6 %. That sum also holds the change of the scene with focus, so it is not the lamp's own drift.
- **The exposure test has no reading yet.** The checker was off for it by plan, so the host gives nothing without opening frames.

## The pictures (2026-12-23, stage C)

> Status: author-run, one subject, not reviewed. Program: candidate 25 (`desktop-525a1b1d3f5a7df5`), GPU fold, the desktop's default environment, every
> experimental switch unset unless named. Its wall times are not the product's.

### 1. The whole animal

Pass A, 131 planes, rendered in 91 s, peak 32.0 GB private, least free memory 31.7 GB. All 131 groups were assembled from four shots. A second render with the
kept alignment gave the same bytes, so an arm that takes that alignment differs by its switch only (MEASURED).

| Develop | What it looks like | Median body pixel, of 255 |
| --- | --- | --- |
| The usual one (contrast 20, vibrance 50, saturation 10, Adaptive), as shot | two mirror patches and green points on black, hardly a body | 0.8 |
| Upright, Exposure +1, Whites -50 | little better | 1.8 |
| Upright, Exposure +3, Whites -50 | outline, blue-green skin, orange legs; the mirrors are white | 8.5 |
| **Upright, Exposure +3, Highlights -100, Whites -100** | the same, and the mirrors keep colour and scratches ([whole-small.jpg](qf-sternocera/crops/whole-small.jpg)) | 8.5 |

- **The ground is black:** 99.98 % of the ground's pixels are at exact 0 in all four; 2.4 % of the body's are (the control).
- **The ground key also takes dark skin** at the front of the thorax: 32.7 % of the frame is keyed, the ground outside the outline is 29.7 % without its 32 px margin.
- The rear of the body is cut by the frame, so the plates' framing rule cannot be met. The upright picture is the full frame, turned.
- At exposure 0 Adaptive finds too little lit structure and leaves the tones alone.

### 2. A step of 8 against a step of 24: no gain

Pass B against itself with every third plane kept (`join.py thin`, the same reference plane). `finer.py`, with pass A as a witness whose noise is its own (MEASURED):

| | Full pass over thinned |
| --- | --- |
| Fine detail, 0.12 to 0.4 cycles a px, 2,283 blocks | 1.005 (1.003 to 1.008) |
| Places nearest to a plane the thinned pass has, and furthest | 1.006, 0.998 |
| The full pass blurred by 0.5 px (the measure must fail) | 0.892 |
| Fine noise on the black ground | 1.46 |

- A real gain would grow with the distance from the thinned pass's planes. It does not, so the half per cent is not the step's.
- Nothing is seen in six places chosen by rule, nor at the three largest gains and losses ([step-rule.png](qf-sternocera/crops/step-rule.jpg)).
- The full pass costs 61 min and 40.3 GB, a third of it about 21 min and 13.4 GB (DERIVED).
- **A first version of the measure said 13 %.** It placed the witness on the full arm only and charged the thinned one for a small shift. The gain did not grow with the distance
  either, which is what gave it away.
- Why the full pass has more noise on the ground is not known. Both levels are far under the key.

### 3. 10 s against 2.5 s: cleaner, not visibly

| | Relative noise, 2.5 s over 10 s |
| --- | --- |
| One frame, 5 DN at 2.5 s (`light.py`) | 2.7; the injected model says 2.5, shot noise alone 2.0 |
| One frame, 14 to 160 DN | 1.5 to 1.9 (surface texture leaks into the difference and lowers it) |
| Ten-plane stack, ground (`armsflat.py`) | 2.3 |
| Ten-plane stack, flattest tenth of the skin | 1.9 |
| Ten-plane stack, busier 70 % of the skin | 1.1 or less |

- So read noise matters in the darkest skin, as the model says. In the finished picture the skin's own texture is above the noise already at 2.5 s.
- No difference is seen in three lifted crops ([arms.png](qf-sternocera/crops/arms.jpg)).
- No group slipped by a whole photosite in the 10 s arm. The largest leftover shift was 0.40 px, against 0.23 and 0.29.
- Cost: about 28 s more a plane, about an hour more for pass A (DERIVED).
- **At 10 s the restoration did not run.** 63 of 67 sharp areas were too bright to measure the lens in. The arms are therefore compared without it.
- `arms.py`, a difference of placed arms, could not measure this: resampling and texture outweigh the noise. It is kept because its control says so.

### 6. The mirrors and the mottled patch

- **The mottled patch with straight edges belongs to the beetle.** The author first reported it as a likely fault of the fold. Seven single frames, developed without any fold, show it
  with the same edges ([single-frames.png](qf-sternocera/crops/single-frames.jpg)). Its bounds, columns about 3,750 to 4,033 and rows 2,145 to 2,350, are on no tile grid.
- **The mirrors are not clipped in the master.** Its highest value there is 58.6 times the sensor's white in green. Without highlight fusion the same places are a plateau at 1.07.
- **The groups the checker marked down did no harm here.** All 1/30 s groups on the mirrors' sharpest planes passed it. The render judges again by itself; it used every group and
  rebuilt one. Handled the other way (`STREHL_PIXEL_SHIFT_ASSEMBLY=gated`), 3,828 px change by more than 1 %.
- **Rungs on every second plane:** at a step of 24 the borrowed groups miss the light by 3 to 7 % on 15 planes; at a step of 8 on none. Not seen in the picture.

**Square glints, a fault of the fold.** Small bright glints come out as filled squares or square outlines of about 10 to 20 px. In single planes they are not square
([square-glints.jpg](qf-sternocera/crops/square-glints.jpg): default, glint layer off, one plane alone; each with its middle four times as large).

| | Default | `STREHL_GLINT_LAYER=off` |
| --- | --- | --- |
| Square outlines by the detector of `qf-glintsquares`; it does not count filled squares | 92 | 12 |
| Light in 15 px over the glint's own plane, 479 glints that clip in the base frame, median | 1.03 | **0.75** |
| The same, 1,125 dimmer glints | 1.04 | 1.00 |
| Clipping glints whose peak is under 0.7 of the plane's | 9 % | **44 %** |
| The three on the sheet, light | 1.01, 1.04, 1.04 | 0.74, 0.70, 0.48 |

So switching the layer off trades squares for dull glints (`glintlight.py`, MEASURED). A single first frame is not restored, which lifts the finished peaks a little; the light in 15 px does not
depend on that. The switch that lane built for the squares is not in candidate 25 and was not tried.

### 4. Hot sites against the dark sets

Pass A ran on a cooler camera and is held against the first dark set; pass B, on a warm one, against the last (`hot.py`, `hotcompare.py`, MEASURED). The script finds as many sites as the program: 104 and 45.

| | Pass B, last dark set | Pass A, first dark set |
| --- | --- | --- |
| Sites the stack finds in itself | 104 | 45 |
| of them hot in the dark set too (the map moved by (10, 6): 0 and 0) | 85 | 42 |
| **False: not in the dark set** | **19**, all over 20 DN | 3 |
| Dark sites over 60 DN at 6 s | 29: 26 found, 3 missed | none |
| Dark sites over 60 DN when scaled to 2.5 s | 7: all found | none |
| Dark sites over 20 DN when scaled to 2.5 s | 30: 27 found, 3 missed | 2: both found |

- **The strongest false ones lie on the mirror patches**, at 1,000 to 2,000 DN: real light that stays on one place of the sensor. In the finished picture no pixel of the two mirrors
  changes by more than 5 %. The program left 1,750 clipped samples alone, which is probably why (ARGUED).
- The three missed sites (62 to 108 DN at 6 s) are not seen in the finished picture at their places.
- **The strongest warm site draws a visible dashed line** about 50 px long, over a leg that is out of focus. The switch takes it away and leaves a new magenta mark of about 7 x 3 px at its end,
  where green falls to a tenth ([hot-sites.jpg](qf-sternocera/crops/hot-sites.jpg), first pair). The second pair is a red line in the ground that goes too; the ground key hides it anyway.
- The thousands of sites over 60 DN in the last dark set are at 25 s and fade within minutes. At 2.5 s seven remain.

### 5. The three switches, each alone on pass B

`switches.py`, 9,850 body blocks of 64 px; `truth.py` against single frames of the sharp plane (MEASURED). The baseline against itself changes no block.

| Switch | Body blocks changed | What is seen |
| --- | --- | --- |
| `STREHL_SITE_HITS=reject` | 0 | 103 specks repaired in 676 frames, 0.15 a frame; a few green dots go |
| `STREHL_HOT_SITES=stack` | 1 | item 4 |
| `STREHL_PYRAMID_COARSE_EVIDENCE=relative` | 1,428 (light up in 1,326, down in 32) | **texture comes back beside the mirrors, over large areas** |

The haze rule against single frames:

| | Pass B, changed blocks | Pass A, changed blocks | Pass B, wrong plane (control) |
| --- | --- | --- | --- |
| Blocks | 213 | 815 | 213 |
| Light off, default and switch on | 9.6 %, 2.8 % | 11.6 %, 2.7 % | 19.4 %, 11.7 % |
| Switch on is nearer in light | 96 % | 94 % | 85 % |
| Detail shared with the frame, default and switch on | 0.959, 0.971 | 0.861, 0.910 | 0.084, 0.085 |
| Switch on shares more detail | 92 % | 85 % | 49 % |

The light alone proves little: the control passes it too. The detail does not pass the control. In pass A 6 % of the changed blocks are further off in light with the switch.

**The whole picture:** at phone size the two look nearly alike. At native scale the switch shows scratches and grain that single frames have and the default has turned into flat green
([haze-rule.jpg](qf-sternocera/crops/haze-rule.jpg): default, switch on, one plane).

**The harms known from other subjects**, on pass A (`harms.py`):

- **False patches: yes.** Smooth green patches appear on the dark thorax, up to seven times brighter than any single plane shows there
  ([haze-rule-patches.jpg](qf-sternocera/crops/haze-rule-patches.jpg), first two columns). They lie where the skin has no texture to choose by. The default has its own in other places (last two columns), and
  the switch weakens those. Blocks of 32 px that are too bright, where the depth map is torn: 14 by default, 23 with the switch. Elsewhere: 15 and 2, and too dark 88 and 10.
- **Glint discs brighter: hardly.** Round the three brightest glints the light is 1.01, 0.91 and 0.96 of the plane's by default, 1.02, 0.97 and 0.99 with the switch.
- **Ground glow: no.** Median and 99th percentile are the same within 0.1e-5 at 32 to 300 px from the outline, without the key.
- **Yellow patches: fewer.** Blocks yellower than the sharp plane: 132 by default, 86 with the switch. None was seen.

### What this says

- For this beetle a step of 24 and 2.5 s are enough.
- The haze rule is the largest gain seen here, with one harm that can be seen. It was held against first frames of single planes, on one subject.
- The hot-site rule needs a guard for light that stays in place.

Scripts are in [qf-sternocera/](qf-sternocera/), figures in [qf-sternocera/stage-c/](qf-sternocera/stage-c/). `render.py` and `join.py` are copies from `qf-javanica`, `adaptive.py` from
`qf-javanicafinish`, `locked.py` from `qf-hotsites`. All masters are kept in scratch, under `qf-sternocera/stage-c/out`.
