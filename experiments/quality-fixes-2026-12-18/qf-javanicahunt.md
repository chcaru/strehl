# qf-javanicahunt: a defect hunt on the jewel beetle's finished picture

> **Status, 2026-12-22: done, author-run, not reviewed.**
> **Later findings, 2026-12-22:** the haze of section 4 is taken further in [qf-haze.md](qf-haze.md).

Ledger row `quality-fixes-qf-javanicahunt-2026-12-22`, base becd3fbb3, branch
`impl/qf-javanicahunt`. Nothing was built and nothing was rendered. Evidence in
[qf-javanicahunt/](qf-javanicahunt/): crops, scripts, tables.

Subject: Cyphogastra javanica, pass 1, 107 planes, four 6 s shots a plane at f/8, a 0.6 s highlight
group on every second plane. Picture 9504 x 6336. All places are in full-size picture pixels.

## In short

- **Most visible:** out-of-focus yellow blobs at the head's front and a soft antenna. They lie outside the
  captured depth. The capture makes them, not the program (section 5).
- **Most important for the program:** beside bright things the finish loses the skin's texture, though the
  frames hold it. It is gone in 0.9 % of the dark skin, most of it round the white flakes. The clamp
  to the frames' range fills a hole there with the least light of all planes. With the clamp off the
  hole is black (section 4).
- 196 places in 14 classes, 171 new and 25 known. All 384 tiles were looked at, the 356 with animal twice.
- **Not obtained:** the render with the clamp at every level. It stopped twice for lack of memory.

## 1. Inputs (VERIFIED by hash)

| What | Path under `C:\strehl-scratch\impl\` | sha256 |
| --- | --- | --- |
| HDR export, full size | `qf-javanicafinish\runs\p1-HDR.avif` | b131eeaf96f87504 |
| Web export, 2546 x 1697 | `qf-javanicafinish\runs\p1-Web.avif` | cd278fb893185896 |
| Linear master | `qf-javanicafinish\runs\p1\master.tiff` | d8cc0d6c4dcadf16 |
| Master without the 0.6 s groups | `qf-javanicafinish\runs\p1-nohl\master.tiff` | 7f7ebc09f9ff3357 |
| Master with the final glint fix | `qf-glintsquares\flakes\runs\g4-rank\master.tiff` | f60ff952f44fa559 |
| Capture, read only | `rig\caps\javanica\stack-1797937805213-651` | the finish lane's record |

The other passes and the joined stack were not opened.

## 2. The viewer and its commissioning

- **Decode.** `ffmpeg -v error -i <avif> -f rawvideo -pix_fmt yuv444p10le <file>`, then full-range
  BT.2020 to RGB and the PQ curve to nits ([tile.py](qf-javanicahunt/scripts/tile.py)).
- **Against another decode (MEASURED).** The finish lane's own decode of the same file: the light
  differs by a median of 0.00077 in log10, 0.0089 at most. Moved by one pixel, the same comparison
  gives 0.55 at the 99.9 % point, so it would have shown an error of place.
- **One transform for the whole hunt** ([view.py](qf-javanicahunt/scripts/view.py)). Rec.2020 light to
  sRGB primaries. The largest channel, in units of 203 nits, is kept up to 0.5 and bent above it, so
  that nothing up to 1000 nits clips and the hue stays. Then the sRGB curve. "x3", "x8" and "x64"
  multiply the light first. Native pixels. The second pass repeats each pixel twice, nothing is
  resampled.
- **Planted input (MEASURED).** Dots of 3, 20 and 200 nits read back as 2.9 to 3.0, 19.6 to 20.0 and
  199 to 204, at the right pixel. Ground of 0.02 nits reads 0.020 to 0.021. A 1 % step at 50 nits is
  one code.
- **What the eye found of it (looks).** Found: dots of 200 and 20 nits, a patch with red and green
  exchanged, a 0.3 nit dot on the ground. **Not found:** a 3 nit dot in skin texture, a 5 % step in
  texture, a 2 x 2 dot on bright blue, ground dots of 0.02 and 0.1 nits, and the 1 % step without a
  special view. So steps under about 5 % on the body and faint single dots are outside what this hunt
  can see.

## 3. What was looked at

| Pass | Sheets | Scale | Light | Notes |
| --- | --- | --- | --- | --- |
| First | 96 of 96, all 384 tiles | native | x1 and x8 side by side | findings only; quick, about two seconds a sheet |
| First, ground | 53 of 53 sheets that hold ground | native | x64 | 25 lit pieces over 1 nit off the animal, by a detector |
| First, Web export | 12 of 12 | native Web pixels | x1 and x8 | |
| Second | 89 of 89 sheets that hold animal (356 tiles) | native, each pixel shown as 2 x 2 | x3 | a written note for each sheet |

VERIFIED from the session's own log: [opened.csv](qf-javanicahunt/tables/opened.csv).

**A row for each tile:** [tiles.csv](qf-javanicahunt/tables/tiles.csv), 384 rows, with both passes in
separate columns and what was seen or "nothing obvious". The notes themselves:
[first-pass.txt](qf-javanicahunt/tables/first-pass.txt),
[second-pass.txt](qf-javanicahunt/tables/second-pass.txt).

**Hit rate of the second pass (MEASURED).** 24 faults were planted at places kept in a file that was not
opened before the last note was written ([second-score.txt](qf-javanicahunt/tables/second-score.txt)).

| Planted | Written down |
| --- | --- |
| Disc of 60 px, texture blurred away | 7 of 8 |
| Disc of 24 px, red and blue exchanged | 8 of 8 |
| One pixel at 5 times the light round it | 4 of 8 |

The discs had hard edges, so they are easier than a real soft patch. Single dots on the body are
under-counted by about half.

## 4. Haze: skin texture lost beside bright things

**Finding (MEASURED).** The texture is sharp in the frames and missing in the finish. In its place the
finish holds the least light over all planes at each pixel. The program makes it.

- **The figure.** Three planes, the least light, the finish, all at one scale, each frame pixel shown as
  2 x 2: [beside the white
  flakes](qf-javanicahunt/crops/haze-planes_x3262_y4722_256x256_planes60-66-75-least-finish.png)
  (planes 60, 66, 75) and [right of the
  rim](qf-javanicahunt/crops/haze-planes_x2072_y1022_256x256_planes51-57-63-least-finish.png) (planes
  51, 57, 63). At the flakes the skin is sharp in plane 75. The finish shows flat dark patches there,
  and their outlines are those of the least-light picture.
- **How much is left** ([kept.py](qf-javanicahunt/scripts/kept.py)). In blocks of 32 px, the finish's
  fine green detail projected on the detail of the plane where it is sharp. 1 is all of it, 0 none.
  The two halves of a plane's shots are used against each other, so noise averages out, and detail is
  clipped, so lone bright dots do not decide.

| Place | Blocks | Kept |
| --- | --- | --- |
| Clean skin (5000,2600), (3400,3700), (700,1500) | 192 | 0.94 to 1.68 |
| Beside the flakes (3390,4850) | 53 | 11 under 0.25, median 0.67 |
| Right of the rim (2200,1150) | 45 | 5 under 0.25, median 0.60 |
| Rim, dark stripe (2290,1320) | 39 | 4 under 0.25, median 0.77 |
| Round the crumb at (1390,3050) | 47 | 5 under 0.25, median 0.79 |
| Crumb (3745,4315) | 48 | none under 0.25, median 0.91 |

- **What the finish holds instead** ([least.py](qf-javanicahunt/scripts/least.py)). In blocks that lost
  their texture the finish's medium detail goes with the least light, and lies just under it with a
  narrow spread. Blocks that kept it follow the sharp plane. That is the control. Correlations:

| Place | Lost: with the sharp plane | Lost: with the least light | Held: sharp plane | Held: least light |
| --- | --- | --- | --- | --- |
| (3390,4850) | 0.45 | 0.87 | 0.99 | 0.68 |
| (2290,1320) | 0.33 | 0.91 | 0.98 | 0.63 |
| (2200,1150) | 0.57 | 0.61 | 0.99 | 0.70 |
| (1390,3050) | 0.74 | 0.85 | 0.98 | 0.72 |
| (3070,4680) | 0.80 | 0.78 | 0.99 | 0.67 |

  The third and the last line do not separate the two. At (2249,5375) the two lost blocks follow the sharp
  plane (0.82 against 0.40), so that is another fault: there the least-light reading fails.
- **The plane picked.** No single plane was picked. The fold sums bands from many planes. The depth map
  has patches at planes 16 to 40 in these places, where the skin is sharp at 63 to 75, and at those
  planes the frame holds only the soft light of the bright thing.
- **Extent over the whole animal (MEASURED).** The same measure in all 44,543 textured blocks of the
  animal ([table](qf-javanicahunt/tables/haze-extent.json),
  [map](qf-javanicahunt/crops/haze-extent-map_whole-picture_overview.jpg): magenta under 0.3, yellow
  under 0.6). Dark skin is under 60 DN, 27,922 blocks.

| Kept | Share of all textured skin | Share of dark skin |
| --- | --- | --- |
| Under 0.3, texture gone | 0.65 % | 0.88 % |
| Under 0.4 | 1.16 % | 1.62 % |
| Under 0.6, about half gone | 4.54 % | 6.68 % |

  - The largest patch is at the white flakes: 352 x 512 px from (3072,4576), 61 blocks, 0.24 kept. The
    second lies on their other side: 288 x 384 px from (3232,4960), 28 blocks. In that field 16 % of the
    blocks are gone, against 0.30 % on the shield and head. Then the field left of (2272,4384), and both
    sides of the rim at (2112,1024) and (2240,1280).
  - It goes with bright things: of dark blocks whose brightest neighbour within 100 px is over 5900 DN,
    1.86 % are gone. With nothing over 1630 DN near, 0.42 %.
  - The yellow on the blue wing cases (10 % under 0.6 there, 1.3 % on the shield and head) may be partly
    the measure: it reads green light, and the colour matrix mixes the channels most in deep blue.
  - **Inputs that make the measure fail**
    ([keptplant.txt](qf-javanicahunt/tables/keptplant.txt)): at three clean places the finish reads 1.22
    to 1.32. Blurred by 3 half-size px it reads 0.13, replaced by the least light 0.08 to 0.14, moved by
    20 px 0. Blurred by 1 px it reads 0.87 to 0.91, so a slight softness is not caught.
  - **Limit.** Over all 266 lost dark blocks the least light is not proven block by block: 74 % of their
    pixels lie on it (median), against 62 % in held blocks
    ([leastall.txt](qf-javanicahunt/tables/leastall.txt)). The clear cases are the flakes and the rim.
- **The list by eye against the measure.** Of the 28 haze places found by eye, 23 have a block under 0.5
  within 80 px. The other five, (2920,4220), (3830,3340), (4290,2160), (4500,3690) and (6170,2660), do
  not. They are faint, or not haze.
- **At Web size.** Not lifted, only the field right of the flakes shows, as a plain brown patch with a
  cut edge. The rim and the crumb show when lifted (looks).
- **With the final glint fix** it looks the same at the rim, the flakes and the crumb. Without the 0.6 s
  groups it looks the same too (looks).

### Is it Q49 or Q59?

DERIVED. It is the same step as Q49: the clamp to the frames' range. Q49's review found that under it the
dim band "is the frames' minimum". Q59 names the family: far planes let into a fold that sums bands. The
look is new. Q49 is a line of green points beside a fused stripe. This is a broad dark loss of texture,
and no fused light is needed for it.

### The clamp off, and the clamp at every level

One render of pass 1, and one that did not finish ([arm.py](qf-javanicahunt/scripts/arm.py),
[armstat.py](qf-javanicahunt/scripts/armstat.py),
[armkept.py](qf-javanicahunt/scripts/armkept.py)), authorised by the root. Candidate 23's
packaged program (`54092a1e55f27006...`), the default master's environment and memory settings,
`STREHL_PIXEL_SHIFT=remosaic`, a fresh cache folder, pass 1's own warp map reused (`cd6ecfb95424d803`), the
finish lane's recipe and presets. The only change is `STREHL_HULL`. The code takes `input-range` (the
default, the clamp), `per-level` and `unclamped`, and stops at any other value (VERIFIED in `pyramid.rs`,
`hull_from`).

**`unclamped` (MEASURED).** Master `fb3472bd87827ac6...`. The device folded it, like the default. The texture
does not come back. The places turn black.

| Place | Blocks | Default: median kept, share under 0.3 | Unclamped |
| --- | --- | --- | --- |
| Flakes, the figure's field (3262,4722) | 68 | 0.86, 25 % | 0.97, 34 % |
| Flakes, north (3072,4576) | 137 | 0.68, 30 % | 0.83, 31 % |
| Rim (2030,1050), 400 px | 132 | 0.73, 5 % | 0.99, 26 % |
| Rim, right side (2112,1024) | 22 | 0.39, 18 % | 0.06, 68 % |
| Crumb (1240,2900), 400 px | 184 | 0.88, 2 % | 0.91, 4 % |
| Crumb (3545,4115), 400 px | 177 | 1.06, 1.1 % | 1.08, 0.6 % |
| Clean skin, two places | 160 | 1.21 and 1.19, 0 % | the same |
| The 289 blocks gone by default | 289 | 0.18, 100 % | 0.16, 67 % |

- Skin that is only touched gains a little: blocks under 0.6 fall from 4.5 to 3.7 % of all.
- **What the clamp protects.** Exact black on the animal grows from 419,191 to 1,083,651 pixels in the HDR
  export. The worst is one field of 104,684 pixels right of the rim round (2242,1256), then 80,776 round
  the flakes at (3306,5095), then (2137,1544) and (2064,1417). These are pieces that fell under a quarter
  of their light, 1,812 of them.
- **Colour.** 175 pieces over 5 nits changed their colour share by more than 0.15. The largest lie along
  the rim, 8,590 pixels at (1992,1185), and at the flakes, (3267,5110).
  Next to the holes the rim's skin turns violet.
- **The ground.** Nothing is lit where it was black. In a sample far from the animal, (9000,600), the
  master agrees with the default to 0.2 %. So the ground does not need this clamp here.
- **Q49's own case**, a line of coloured points beside a fused stripe, was not seen in this subject in either
  picture (looks, two crops).
- **Limit.** The program cuts the sum at zero before the colour matrix, so this arm cannot tell whether
  texture lives below zero.
- **Figures**, light x4 on both sides, default left:
  [flakes](qf-javanicahunt/crops/haze-arms-flakes_x3190_y4750_400x400_default-unclamped_x4.png), and the
  worst it does, [the
  rim](qf-javanicahunt/crops/haze-arms-rim_x2030_y1050_400x400_default-unclamped_x4.png).
  Numbers: [arm-unclamped.json](qf-javanicahunt/tables/arm-unclamped.json).

**`per-level`: NOT OBTAINED.** Two tries, both stopped by the memory rule, at 9.5 and 9.8 GB available,
at about plane 35 of 107. The second had one decode thread and 512 MB read-ahead in place of 4 and 2048,
and it got no further, so read-ahead is not what fills the memory. The program folds this value on the CPU only
("GPU fold unavailable: the per-level hull is on"). It also turns the site lift off, so the arm would have
changed two things. There is no picture and no number from it.

**What this leaves open.** Whether a bound at each level stops the sum from falling where it starts.
Of the two arms, `per-level` is the one to look at further. The other is settled: the clamp must stay, and
it hides a hole that the fold makes.

## 5. The blobs at the head's front and the soft antenna

**Finding (MEASURED).** They are outside the captured depth. The capture makes them, not the program.

| Place | Sharpest plane of 0 to 106 | Fine detail at planes 0 and 6 (DN) | The finish |
| --- | --- | --- | --- |
| Blob (8425,1985) | 1 | 78, 32 | looks like plane 0 |
| Known blob (8570,2480) | 1 | 238, 144 | looks like plane 0 |
| Antenna (8620,4050) | 1 | 101, 31 | looks like plane 0 |

Detail still rises towards plane 0 and the thing is still blurred there, so its focus lies beyond that
end. Figures:
[blob](qf-javanicahunt/crops/front-blob-planes_x8296_y1856_256x256_planes0-6-53-least-finish.png),
[antenna](qf-javanicahunt/crops/antenna-planes_x8492_y3922_256x256_planes0-6-53-least-finish.png)
(planes 0, 6, 53, least light, finish). The antenna at (8690,5000) is not such a case: its detail peaks at
plane 5, inside the stack.

## 6. Every fault class

Places, sizes and light: [faults.csv](qf-javanicahunt/tables/faults.csv). Crops are in
[crops/](qf-javanicahunt/crops/), the origin in each name, `_web_` for the same place at Web size.

| Class | New or known | Places | Seen at Web size | Made by | How sure |
| --- | --- | --- | --- | --- | --- |
| Haze beside bright things | new look, family of Q49 and Q59 | 28 by eye, 23 by the measure | flakes yes, others lifted only | program: fold and range clamp | MEASURED |
| Blobs at the head's front | new (3), known (1) | 4 | yes | capture: outside the depth | MEASURED at two |
| Antenna soft | new | 5 | yes at (8600,4050) | capture at (8620,4050) and (8600,4200); the strips at (8690,5000) and (8690,5380) keep 1.09 and 1.03 of the sharp plane, so they are soft in the frames | MEASURED at four |
| Dashed lines of hot sites | known, `qf-hotsites` | 11 | lifted only | sensor | by its look |
| Ground key cutting skin to black | known | 9 | yes | program: ground key | by its look |
| Dark line, violet or red at rim and flakes | known | 4 | barely | program | by its look |
| Soft smooth patch in sharp skin | new | 11 | (1940,2956) yes | two kinds, see below | MEASURED at four |
| Veil at a depth step | new places of the known veil | 9 | (3480,420) lifted only | the blur of the nearer part | looks at two |
| Dark ring and ripples round a dot or glint | new | 81 | no | program: not traced to a stage | UNVERIFIED |
| Glint with cut, stepped sides | new | 3 | no | program: round in the frames | looks at one |
| Glint broken into red and blue | new | 1 | no | program: with the 0.6 s groups | MEASURED |
| Broken fragments | new | 7 | no | not decided | UNVERIFIED |
| Lone dot | new | 16 | (7377,4506) barely | one shot of 428 | MEASURED at ten |
| Pale out-of-focus thing on the ground | new | 7 | lifted only | program at (8230,5650) and (4540,125): nothing stands there in the planes looked at | looks at two |

- **Lone dots** ([raws.py](qf-javanicahunt/scripts/raws.py)). Ten dots on the ground were followed through
  every shot. Each stands in one shot of 428, at 126 to 1138 DN, with 15 to 25 DN at most in any other.
  So they are not hot sites. Three ringed dots on the animal, (441,1476), (4460,2094) and (4287,2258),
  are the same thing. Likely particle hits (ARGUED). The check between the shots let them through.
- **Coloured glints** ([glints.py](qf-javanicahunt/scripts/glints.py)). 642 bright pieces. Nine gain
  colour with the 0.6 s groups, eight with the final glint fix, and one is truly broken into red and blue,
  (8046,784). An even tint over a whole glint is not counted.
- **Square glints.** (1912,6262) is about 25 px, yellow-green, with straight stepped sides and black
  lines. It is a round spot in plane 75. Without the 0.6 s groups the large one is round and burnt white,
  and its small neighbour is still cut. The final fix softens it and does not remove it. The finish lane
  wrote "not a visible fault here", so it is new. **Count:** three by eye. A detector for
  stepped edges ([steps.py](qf-javanicahunt/scripts/steps.py)) finds 766, 761 and 764 places in the three
  masters, most of them dots on the ground. Of the 30 strongest on the animal
  ([sheet](qf-javanicahunt/crops/stepped-30-strongest_48x48_x1_enlarged4.png)) one is a cut glint,
  (385,2280), and one is ragged, (2138,1095). The rest are round or long glints with thin rings. The
  detector misses the other two found by eye, so three is a lower bound. With the groups off or with the
  final fix it no longer finds (385,2280).
- **Soft patches are of two kinds.** At (1940,2956) and (2056,1790) the skin is smooth in the sharp plane
  too, and the finish keeps 0.89 and 0.85 of what is there. At (910,3146) and (340,4380) the frame is
  sharp and the finish has a smooth blue or violet patch: kept 0.74 and 0.78 over the crop, 0.15 and 0.44
  at the worst block. The second kind is made by the program, like the haze.
- **Pale things on the ground.** At (8230,5650) the planes looked at (0, 30, 60, 106) show only the wide
  blur of the hair and the leg, and the finish has a grey and violet patch there. So it is a rest of
  that blur, not dust (ARGUED: four planes of 107 were looked at).
- **Coloured confetti in dark skin is real (MEASURED).** The two halves of the shots agree on it: 0.84
  to 0.96 for red against green and blue against green. Noise would give 0.
- **Real things, not counted.** Scratches with coloured sides, lint, crumbs, the lamp's grid in the eye.

## 7. Ranked by what shows, known and new together

1. Blobs at the head's front, known and new: bright, out of focus, plain at both sizes. Capture.
2. Antenna by the lower eye soft, with coloured rims: plain at both sizes. Capture.
3. Ground key cutting skin to black with scalloped edges. Known.
4. Haze beside bright things: flat dark patches in skin at full size, the one at the flakes at Web size.
   Program.
5. Dark line, violet and red at the rim and flakes. Known.
6. Soft smooth patches: one shows at Web size, and that one is the skin itself.
7. Veil at depth steps: full size, or lifted.
8. Dashed lines of hot sites on dark skin and ground: lifted, or full size. Known.
9. Cut glints, the red and blue glint, broken fragments: full size only.
10. Dark rings, lone dots, pale things on the ground: full size, close up.

## 8. What to find out next, one line for each new fault

- Haze: why the fold's sum falls so far under zero. Render `STREHL_HULL=per-level` on a smaller
  input, for example every second plane or a crop, with a default beside it whose site lift is off too.
  Or dump the bands at (2242,1256). Then the per-place depth window of Q59.
- Front blobs and antenna: start the stack earlier at the plane-0 end, until the blob at (8570,2480) passes
  its sharpest plane.
- Antenna strips at (8690,5000) and (8690,5380): nothing for the program. The frames are soft there.
- Soft patches: (1800,4285) has a block at 0.17, so read it like the haze. The rest keep 0.35 or more.
- Veil: `STREHL_VEIL_SEAM` (`f80aee115`, on record, not on main) at (3480,420) and (1180,655).
- Rings: one render with the restoration off, looked at (4893,1312).
- Cut glints: one render with the glint layer off, looked at (1912,6262).
- Red and blue glint: read the group's planes at (8046,784) one by one.
- Fragments: planes at (1180,655) and (2660,5475), one by one.
- Lone dots: whether a check of one shot against the other three can catch 126 DN on the ground.
- Pale things on the ground: whether the ground key can reach them. They are a rest of blur.

## 9. Counts

- Tiles looked at: 384 of 384 once, 356 with animal twice, 238 with something written.
- Places listed: 196. New 171, known 25. By class: section 6.

## 10. Limits

- Steps under about 5 % and single faint dots are not seen (section 2). Dots on the body are
  under-counted by about half.
- The raws were read at 46 places, so for most places the cause is taken from the class.
- Light in the frames is averaged from 2 x 2 sites, so detail finer than about 2 px is not judged.
- No band of the fold was dumped, so why the sum falls is not shown.
- The tiles, raw crops and renders were deleted when the hunt ended. Kept for the lane that repairs the
  haze: `C:\strehl-scratch\impl\qf-javanicahunt\kept` (337 MB: the sharp plane's detail and the least
  light, which `kept.py` and `armstat.py` need to judge another master).
