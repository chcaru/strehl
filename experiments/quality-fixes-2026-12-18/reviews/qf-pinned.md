# Review of qf-pinned (quality fixes of 2026-12-18)

Independent review of the lane's record `qf-pinned.md` at its head `2036fe231` (code `f4f7e3830`, base main
`06310a46f`). Reviewer's branch `impl/qf-review-pinned`. Work ran from 09:20 to about 10:20 on 2026-12-19, the owner
away at every start (`idle.ps1`: `idle_s` over 85 000, `wow=0`). Every render and export under a queue ticket and
`gpu.lock`, 27 GB available to start, a watchdog at 10 GB (never fired; lowest available 15.2 GB). Every capture's
listing was equal before and after each render. Scripts and tables in [qf-pinned/](qf-pinned/), crops with
`captions.txt` in the same folder. Evidence labels as in `AGENTS.md`.

## Verdict (G)

**(1) White is a gain on the 12-05 scarab and safe on every other capture in hand; ready for the CPU-fold proof,
timings and a candidate build, used for this picture, on two conditions that are not about this picture:** the Checks
sentence (on by default) must count something true before it ships (section F), and before the switch is offered
beyond this picture it needs a saturation guard, which costs nothing here (the prototype `lift`, section C). Not
refuted, unlike the last two highlight repairs, but several of the lane's statements are corrected below.

- **The gain survives the whole-frame audit and the RAW frames.** The lime flames and the violet patches are faults of
  today's engine: the RAW frames put green-white light at the core (white is 0.4 stops off it, off 0.9 to 1.0) and a
  milder green at the edges than off draws (off 0.25 to 0.5 stops too green; white beside the ladder master). Seen at
  T1 at full size and at the Web size.
- **The cost is smaller in kind than it looked, larger in size than the lane said.** White adds net blue-violet and
  lavender at stripe edges (2264 new against 968 gone; the worst, four components along about 190 px of one edge, not
  one of 2 x 30), but 74 % of it is blue in the ladder too: the engine's ordinary edge colour that off's flames
  covered. About a quarter is white's own.
  Faint at 1:1, plain at zoom 2, absent at the Web size.
- **The side effect the lane under-rated is the tone, not the glow.** The switch shifts the tone subject's white by
  1.15 %, which brightens the whole picture by 1.2 % and is most of the uncoded whole-frame change (8.2 % of pixels by 4
  codes against 3.2 % for the stripes' own change). Under what a side-by-side shows; the clean version holds it fixed.
- **The 12-05 render with white is fit to replace the published file** (as the candidate 20 re-stack was, with the same
  caveat that the ground is not black because the recipe has no key), **and it is better than the same render with the
  switch off**: the flames and the violet patches outweigh the rims. Let the owner see `owner-pairs/1-cost-*` first.

## A. Is the ladder a fair reference? The RAW frames as a second line

**Registration** (MEASURED, `scripts/rawflame.py`): the two masters' luma over (4300..5700, 4200..5200) phase-correlate
at (7, 11) px with a peak 48 times the next best, the lane's offset. The ladder is the same pose a day later, its framing
shifted by a whole-pixel offset at these places; good enough for 16 px blocks and for places of tens of pixels.

**The RAW frames** (MEASURED). `qfr-rawdump` (qf-review-restack's diagnostic, SHA-256 `3ecab880...`, reads through
`strehl_raw::decode` only) read photosites (4400..5600, 4300..5100) of all 812 frames of the 12-05 capture and all 1084
of the ladder capture, and (5300..6200, 4300..5100) of the 12-05 capture for the glow. `rawtruth.py` registers every
frame to its master (phase correlation of log luma; control: a planted (-11, 7) shift read exactly); 330 and 277 frames
reach a correlation of 0.9 or more (the sharp planes near the stripes), the rest take the nearest such frame's offset.
Colour is white-balanced camera RGB (decoder gains), and for comparison with a master it is taken through `M`, a 3 x 3
matrix fitted to the off master on smooth unpinned quads of the sharpest frame (`tables/colour-transform-control.txt`).
Control of `M` first: on a held-out frame it predicts the master's chroma of sums to 0.05 stops and, per colour bin,
to 0.01 to 0.15 stops; the standard matrix from the decoder's XYZ matrix misses the least green bin by 0.36 and 0.48
stops. So `M` is the engine's own rendering of unclipped light here; it carries a 13 % per-quad scatter, and its
colour for light more neutral than the elytra is an extrapolation. The standard matrix is given as a bracket.

**The pinned core** (the off master's violet patches, 765 px; `tables/raw-flame-core.txt`, `masters-at-places.txt`):

| Source at the violet place | log2 R/G | log2 B/G |
| --- | --- | --- |
| Ladder RAW, 1/125 s rung, nothing pinned (8448 quad samples), camera WB | -0.22 | -0.19 |
| 12-05 RAW, 1/15 s rung, quads with nothing pinned (2168), camera WB | -0.24 | +0.08 |
| 12-05 RAW, 1/15 s rung, G pinned and R, B not (4317), camera WB | +0.23 | +0.40 |
| The same truth (ladder 1/125 s) in BT.709: standard matrix / `M` | -0.42 / -0.70 | -0.39 / -0.75 |
| Ladder master (no pinned site there) | -0.34 | -0.28 |
| Off master | +0.52 | +0.75 |
| White master | +0.04 | +0.14 |

The true light of the specular is green-white (green about 1.2 times red and blue), not white. The ladder master renders
it so. Off is violet by 0.9 to 1.0 stops against the ladder; white is near neutral, 0.4 stops off in each ratio. **White
is much nearer the truth than off at the core, and it is not true** (MEASURED; DERIVED for the BT.709 figures).

**The green "flames"** (`tables/raw-flame-core-unbiased.txt`). Place: every off-master pixel within 40 px of the fused
plateau with green at least 0.4 and 1.6 times red and blue (14 861 px, chosen on off alone, so not by what white
changed). In the window of the 40 base frames sharpest at the stripe and their highlight groups, every frame has green
light there: green over the larger of red and blue 1.47 to 1.57 (median per frame, through `M`) in each of the 64
frames, at 0.89 to 1.06 of white in the 1/15 s frames. Averaged per quad over the highlight frames and compared with
the masters:

| At the flame place | log2 R/G | log2 B/G | G level |
| --- | --- | --- | --- |
| 12-05 RAW frames through `M` | -0.68 | -0.77 | 1.06 |
| Ladder RAW frames through `M` (same scene points) | -0.70 | -0.77 | 0.84 |
| Ladder master | -0.58 | -0.52 | 0.60 |
| Off master | -1.02 | -1.15 | 0.87 |
| White master | -0.71 | -0.64 | 0.64 |

Where white changed most (the lane's flames proper, 6001 px), off is greener still (-1.17, -1.69), white (-0.55, -0.41)
and the ladder master (-0.27, -0.23); there the frames read 1.37 to 1.48 (G 0.42 to 0.79), and in 83 % of the quads no
frame of the 64 reaches the off master's green ratio.

So: **the stripes' edges are truly green-tinted, and the lime flames are the engine's exaggeration of that.** In colour,
off is 0.25 to 0.5 stops too green against the RAW frames and the ladder master; white sits beside the ladder master, a
little less green than the frames. In level the evidence splits: the frames read 0.84 to 1.06 of white, off 0.87, white
0.64, the ladder master 0.60; both masters sit under the frames next to the stripe (the fold's clamp holds bands beside a
bright edge near the frames' minimum, `reviews/qf-fusion.md` section A), so white's darker edge (about a quarter darker
than off) agrees with the ladder's rendering, not with the frames (MEASURED; registration is good to about one quad, so
levels beside a sharp edge carry that error). The mechanism is not isolated: ARGUED that a green-starved core next to a
green edge makes the fold's bands ring differently by colour.

**Is "nearer the ladder" sound?** At bright places, yes: the ladder master agrees with its own and the 12-05 RAW frames
in direction, and white beats off against all three. In the dim glow, no (the lane said so): the ladder's 40 x stripe
lifts its own glow through the fold (`reviews/qf-restack.md` section 3), so the lane's "91 % nearer in luma in the dim
glow" is not evidence of truth. Section B tests the glow against the RAW frames instead.

## B. Whole-frame audit, white against off (12-05 capture)

Instruments (each with its control, MEASURED): `glow.py`, change by distance ring from the pixels white moves by 0.01
of white or more (control: a copy of off scaled by 1.02 beyond 200 px reads 1.0200 there and 1.0000 inside, and an HDR
array planted +5 codes beyond 200 px reads 100 % moved there, 0 inside); `ground.py` (off against itself reads 0);
`glowraw.py` (masters against the RAW frames, control: a planted x 1.05 beyond 64 px reads 1.050); `tilecmp.py`;
`diffmap.py` (the lane's, re-run). My own renders reproduce both masters (section E), and my own HDR export of the
white master is byte-identical to the lane's file (`0a64721e...`), so the lane's files are what this build gives.

**Where the HDR file moves** (`tables/glow-ggs-white-vs-off.txt`; the SDR develop to a 16-bit TIFF, no AV1 step,
`tables/glow-sdr-white-vs-off.txt`, read in 10-bit-equivalent codes):

| Ring from the core change | Share of frame | Master luma white/off p5, p50, p95 | HDR moved >= 4 codes (share of ring) | SDR TIFF moved >= 4 (share of ring) |
| --- | --- | --- | --- | --- |
| 0-16 px | 1.5 % | 0.98, 1.000, 1.01 (core 0.78, 1.00, 1.24) | 28 % (core 76 %) | 65 % (core 90 %) |
| 16-128 px | 6.6 % | 0.94, 1.000, 1.04 | 24 to 28 % | 48 to 55 % |
| 128-256 px | 7.3 % | 0.986, 1.000, 1.029 | 17.6 % | 27 % |
| 256-512 px | 15.2 % | 0.996, 1.000, 1.002 | 7.4 % | 12.4 % |
| 512-1024 px | 22.0 % | 1.000, 1.000, 1.000 | 1.8 % | 3.9 % |
| beyond 1024 px | 47.5 % | 1.000, 1.000, 1.000 | 0.69 % | 0.05 % |

- **Beyond 1024 px the HDR file's changes are the AV1 coder's** (0.69 % in the file, 0.05 % without the coder): invisible
  scatter (MEASURED).
- **Within about 1000 px of the highlights the changes are real** and coherent, not scatter: the master's p95 moves by
  3 to 4 % up to 256 px out; the uncoded develop moves 27 % of the 128-256 px ring. In the glow tile (5632, 4608) the
  master's luma rises 4.5 %, the HDR file's light 12 % (R +4.8, G +7.1, B -2.4 codes: brighter and a little yellower);
  at the Web size the same tile moves R +4.9, G +7.0, B -2.5 codes. Near the pronotum's highlight a Web tile turns
  bluer (B +6.3 codes over 55 % of it) (MEASURED, `tilecmp.py`, Web arrays).
- **The cascade.** The masters carry the tone baseline in their TIFF description: white 0.43570 (off) against 0.43070
  (white), so the develop renders every pixel of the white file 1.2 % brighter before its curve. Split on the uncoded
  SDR develop (MEASURED; `work/ggs-white-offtone`: a copy of the white master with off's white written into its
  description, same length, nothing else changed; `tables/glow-sdr-pixels-only.txt`, `glow-sdr-tone-only.txt`): white's
  pixels alone move 3.2 % of the frame by 4 codes or more, all within 512 px of the stripes and none beyond; the tone
  baseline alone moves 8.2 %, across the whole bright beetle (mean green +0.4 to +3.2 codes), out to 1024 px. **So the
  largest whole-frame effect of the switch is the tone shift, not the stripes.** In the HDR file the same 1.2 % stays
  under 4 PQ codes on most of the beetle, which is why the lane's count found less of it there. The blob at the beetle's
  right edge in the lane's change map (tile (6144, 2816), B +6.4 codes over 74 % of the tile) is the ground at codes
  (7, 1, 13), about 0.001 nits: in the HDR file only, 0.1 % in the uncoded develop, so the AV1 coder (MEASURED).
- **Is the brighter dim glow true?** Against the RAW frames (`tables/glow-raw.txt`; 1300 blocks of 16 px in
  (5200..6300, 4200..5200), the 40 base frames sharpest there and their highlight groups, through `M`): 16 to 128 px from
  the plateau white moves the master by 0.0 to 0.9 % (white nearer the RAW in 39 to 45 % of blocks); 128 to 256 px by
  +4.1 % where off sits 7.4 % under the RAW (white nearer in 61 %, the change correlating 0.55 with the deficit); 256 to
  400 px by +4.4 % where off is already 11.6 % over (white nearer in 27 %). **Neither a gain nor a loss: a few per cent,
  toward the RAW in one ring and away in the next** (MEASURED; the RAW level is a mean over frames, a fold is not, so
  only the direction is read).
- **The ground** (`tables/ground-ggs.txt`; 66.4 % of the frame, master luma under 2e-4 and 64 px from anything over
  0.01): **not black in either file**, as qf-restack found (the recipe has no key): median codes (21, 17, 32), about
  0.01 nits, 0.7 % of it at code 0. White changes it by +0.14, +0.13, +0.23 codes on average; 1.0 % moves by 4 codes or
  more (coder scatter); the light's median is unchanged (MEASURED).
- **Would the owner see it beside the published file?** At the stripes and the pronotum, yes: that is the gain (and the
  cost, section C). Elsewhere: a 1.2 % brighter picture and a few per cent in the glow within a few hundred pixels of the
  stripes; at T1 and T2 the glow tile looks the same (`crops/b-glow-*`, seen). ARGUED: under the threshold of a side by
  side, except the glow's yellow shift at T2.

**What a clean version would hold fixed.** The direct effect (white puts more light into the fused stripe, so the fold's
coarse bands carry a little more into the glow) belongs to the switch. The rest are measurements taken from pictures
the switch has changed: the tone subject's white (0.43570 -> 0.43070), the lateral-colour refinement from the 17-plane
preview (red shift (+0.058, -0.075) -> (+0.057, -0.079) px, the lane's log) and the restoration's reference tiles (237 ->
239). A clean version takes those three from the same data as off: the preview pass and the tone and tile measurements
without the substitution (or with the pinned sites excluded from them in the white arm only), so that off stays
byte-identical and white differs only through the fold. The tone part is the one that matters: holding it alone (the
`offtone` develop) cuts the uncoded whole-frame change from 9.2 % to 3.2 % and confines it to 512 px of the stripes. The
refinement and the tiles move the master by at most about 2e-5 of white away from the highlights (the lane's figure; my
ring table agrees: 0.02 % of pixels beyond 1024 px move by 1e-4 or more) and are invisible. ARGUED: the tone shift is not
a fault (the tone subject's measure honestly sees a slightly different picture), but it makes every comparison of white
against off a comparison of two exposures as well, and the owner would get a 1.2 % brighter picture they did not ask
for. A 1.2 % change is at or under the threshold of a flip comparison and not seen side by side (ARGUED).

## C. The cost: blue-violet rims and lavender specks, whole frame

`rims.py` (whole frame, PQ -> BT.709 light; "cool" = luma at least 0.25 of white, visible at T1, and blue at least 1.2 x
green; "new" = cool in white with no cool pixel within 2 px in off). Controls (MEASURED): off against itself 0 new, 0 gone;
a planted 2 x 30 px rim and 20 lavender 3 x 3 specks beside the right-hand stripe: 233 of 240 planted pixels found, nothing
else (the 7 missed not traced). Results (`tables/rims-*.txt`, maps `rims-*-map.png`):

| File | Cool px off / white | New (components, of 9 px or more, of 25 or more, of 60 or more) | Gone |
| --- | --- | --- | --- |
| HDR full size, luma >= 0.25 | 15 025 / 18 564 | 2264 px (558, 54, 10, 5) | 968 px |
| HDR full size, luma >= 0.1 | 33 230 / 38 745 | 3048 px (799, 68, 14, 5) | 1551 px |
| Web size, luma >= 0.25 | 709 / 926 | 170 px (88, 1, 0, 0) | 61 px |

- **The lane under-counted the worst rim.** It is not 2 x 30 px: along the left edge of the right-hand stripe it runs from
  y 4728 to 4921 at x 5345 to 5365 in four components of 119, 106, 75 and 38 px (boxes about 10 x 30, B/G 1.33 to 1.47 at
  0.5 to 0.9 of white); the left stripe's right edge holds lavender components of 67, 66, 50 and 39 px at x 4327 to 4334
  (R/G about 1.1, B/G 1.3). 2264 new against 968 gone at T1 levels: **white adds net cool pixels** (MEASURED). The lane's
  violet test (green under 0.85 of both red and blue) misses most of them: they are blue more than violet.
- **But the ladder draws them too** (MEASURED, `tables/rims-vs-ladder.txt`, window (4200..5600, 4200..5200), the ladder's
  HDR file read at +7, +11 with the same detector): 74 % of white's new cool pixels have a cool ladder pixel within 2 px
  (82 % within 4 px), against 27 % for as many bright pixels near them that white did not turn cool (the control); of the
  cool pixels white removes (the violet patches), only 9 % are cool in the ladder. The window holds 10 893 cool pixels in
  the ladder, 10 119 in white, 7 365 in off. In the masters at these places (`tables/masters-at-places.txt`, 1876 px):
  B/G +0.01 off, +0.43 white, +0.34 ladder. The RAW frames averaged over the window read the light there as green-cyan
  (1/15 s frames, nothing pinned: camera WB log2 R/G -0.27, B/G -0.04; about -0.48, -0.12 in BT.709 by the standard
  matrix), so the blue is how the engine renders this edge from unclipped data (lateral or axial colour at a bright edge,
  ARGUED), not light that is there. **So most of the "cost" is the engine's ordinary edge colour, which off's green
  flames covered; about a quarter of it (the lane's owner-3 spot among it) is not in the ladder and is white's own.**
- **Visible?** At the Web size no (largest new component 11 px, seen, `crops/c-web-*`). In the HDR file at 1:1 T1 a faint
  lavender edge where off has a green-yellow one; at zoom 2 plain (`crops/c-hdr-*`, `rim-hdr-*`, seen).
- **A better small variant?** The lane's narrow feather would not help: most of the rim is the engine's ordinary edge
  colour (above), and a feather of white toward a green-starved sample cannot restore green. I built one other variant
  as a review prototype behind a new value, `STREHL_HIGHLIGHT_PINNED_HUE=lift` (its own commit, patch
  `qf-pinned/lift-prototype.patch`; off and white untouched, re-proved below): where the photosite triggers as for white,
  **only a colour whose own sample is at 0.9 of the companion's pin or more is raised to the photosite's largest
  white-balanced level; the other colours keep their samples.** It never lowers a colour and never greys a colour that
  did not clip. Results on the 12-05 capture (MEASURED, master `60f780e1...`, HDR `05d8df5f...`,
  `tables/masters-at-places-lift.txt`, `rims-hdr-lift-*.txt`, `diff-*-white-lift.txt`): at every place it equals white
  within 0.03 stops (violet place +0.03 / +0.14; flames -0.71 / -0.64; rims -0.16 / +0.43); violet pixels in the window
  765 off, 197 white, 177 lift; new cool pixels 2209 against white's 2264, lift against white 110 new and 109 gone, none
  of 9 px or more; the masters differ in 0.09 % of pixels by 0.01 or more, all on the stripes and the pronotum, where
  the fold's own scatter of near-zero blue (present in every arm) moves a few pixels by hundreds of codes. **So on this
  picture lift is not better than white, only as good; its gain is elsewhere** (section D): by the code's arithmetic it
  keeps a saturated glint's hue where white greys it. The crops show the same rim (`crops/d-*`).

## D. Other captures

**Byte identity with white on, my build** (MEASURED, section E's table): the green scarab (`af2f8af5...`), the dragonfly
(`75458842...`) and the butterfly (`542524b1...`) give candidate 20's masters with white on. Their logs say "0 near the
companion's own pin"; the butterfly's violet glints and the dragonfly's blue eye and cyan glints are bit for bit as before.

**The corpus** (MEASURED, `scripts/corpus.py`, `corpus-pins.sh`, `tables/corpus-pins-summary.txt`; events journals and
RAWs read only): 15 owner captures in `D:\StrehlCaptures` and one rig capture (night 11) have highlight groups; for each,
24 frames of the shortest rung spread over the stack were read whole. Only the 12-05 capture pins (24 of 24 frames, up
to 6099 G1 photosites a frame); the ladder pins one photosite in one frame; all others none (their brightest green 197 to
12 839 DN of 15 871). The other rig captures listed hold no frames. **No capture in hand is at risk today.**

**Where white would do harm** (DERIVED, `scripts/glintcase.py`, `tables/glint-cases.txt`, the code's arithmetic):
white has no saturation guard. A saturated glint whose dominant colour clips in every rung is drawn grey: a blue
structural glint (true log2 B/G +1.74) goes from +1.52 (off) to 0.00 (white); a violet glint with red and blue over the
pin (+1.36, +1.51) from (+1.35, +1.51) to (0, 0); a saturated green glint from (-0.74, -0.42) to (0, 0). Off keeps the hue
direction in each. That is exactly the butterfly's and the dragonfly's kind of subject, with a shallower ladder. The
prototype `lift` (section C) keeps each of these as off does and equals white on the 12-05 case (-0.05, 0.00 against
white's 0.00, 0.00; truth -0.23, -0.18).

## E. Code review of `f4f7e3830`

**Off identity and agreement** (MEASURED; my build of `2036fe231`, `cargo build --locked --release -p strehl-cli --bin
strehl -p strehl-ui --bin strehl-ui`, exit 0, "Compiling strehl-core / strehl-gpu / strehl-cli / strehl-ui",
`strehl.exe` SHA-256 `53ad5461...`; GPU fold; the integration's four-shot environment; candidate 20's own maps):

| Capture | Arm | Master | Against |
| --- | --- | --- | --- |
| green-gold scarab 12-05 | unset | `3e15e96f0d2c5e6d` | candidate 20: equal |
| the same | white | `025e6fcb25ac74eb` | the lane's white (device and CPU preparation): equal |
| green scarab | white | `af2f8af5f5405132` | candidate 20: equal |
| dragonfly | white | `754588422a1482eb` | candidate 20: equal |
| butterfly ladder | white | `542524b15043f69c` | candidate 20: equal |
| 12-05, region repair (planes 97..111 over the stripe) | white | `02175ffc7eed807f`, exit 0 | renders |
| the same | unset | `5d81a7a3e8cc49d3`, exit 0 | renders |
| 12-05, the review's prototype build (`2036fe231` + `lift-prototype.patch`; "Compiling strehl-gpu / strehl-cli / strehl-ui", exit 0; `strehl.exe` `1efcb150...`) | unset | `3e15e96f0d2c5e6d` | candidate 20: equal |
| the same build | white | `025e6fcb25ac74eb` | the lane's white: equal |
| the same build | lift | `60f780e169cfc332` | (the prototype) |

Exports: my HDR export of my white master (`develop --hdr --color-space rec2020 --quality 100 --speed 2`, the published
recipe as qf-restack copied it) is `0a64721e...`, the lane's file byte for byte; the SDR develops to TIFF of off, white,
white with off's tone, and lift are in the ledger (`tables/ledger.txt`).

**By construction** (VERIFIED by reading): unset, `plan_for` stores `PinnedHue::Off`, the CPU blend's `white` is `None`
so `b = v` (the old expression), the gather callback blends each native site at once and the carried blends run as
before; on the device `pinned_white` is false, so `ensure_fusion_scratch` allocates the old two planes and `hl_blend`
gets the old flags (0, 1, 2, 4) and the old dispatch order. The new kernel is appended to the entry-point table, so no existing index moves.
White: `hl_pin_max` writes its two maxima at `w2 + n` and `w2 + 2n`, where `n` is the rect (`n0 = lw * lh`), exactly the
two planes added; the variance kernel reads only `w1` and `w2`. CPU and device take the companion sample the same way,
the device's zero for an uncovered native site cannot change a maximum that reaches the pin, and `level * (1 / gain)` is
the same operation on both sides; the lane's measured agreement stands.

**Region repair with white on works** (MEASURED): the re-stack with a source-range region over the stripe exits 0 (the
knee of qf-fusion failed here), folds its 15 planes, and inside the region white still removes most violet (off-repair
1306 px, white-repair 414 px, same rule as the lane's) and some bright green (5354 -> 4624 px). Region repair switches
colour carry off, so this also ran white's quad-group path (four sites, no carried planes) on the device.

**Defects and risks** (VERIFIED by reading unless said):

1. No saturation guard (section D): white greys any glint whose dominant colour clips in every rung.
2. A wrong value (`STREHL_HIGHLIGHT_PINNED_HUE=White`) fails the render only when a frame has a companion; on a capture
   without highlight groups it is silently ignored. `report_use` and `summary_of` treat an unreadable value as off.
3. The device needs two more level-0 planes with white (`floats` grows by `2 n0`); on a device with a smaller binding
   limit white can fail where off renders ("GPU highlight fusion needs ... bytes"). Not seen on this card (UNVERIFIED
   elsewhere).
4. The CPU blend recomputes the photosite's maxima once per plane of the group (12 x the work at each companion
   sample); the device computes them once. Timings are owed anyway (rule 51).
5. The still-clipped count is samples summed over 12 planes and every fused frame (section F).

**Checks of the touched crates** (`scripts/checks.sh` on the lane's code, the prototype removed from the tree first,
lean environment, every `STREHL_*` unset, `--locked`, never `-q`; "Compiling strehl-core / strehl-gpu / strehl-cli" and
"Checking strehl-gpu" seen; logs not kept in git) (MEASURED):

| Check | Exit | Result |
| --- | --- | --- |
| `cargo test -p strehl-gpu` | 0 | 9 passed, the lane's two new tests among them |
| `cargo test --no-fail-fast -p strehl-cli --lib` | 101 | 702 passed, 13 failed, 37 ignored: the base's 13 private controls the lane lists (`m194f`, `m194g`, `native-green-probe`, `native-parallel-writeback`); the lane's five tests pass |
| `cargo test -p strehl-ui` | 101 | 2041 passed, 1 failed, 65 ignored: `frame_trace::...a_run_injects_due_events...` ("the scrub is not due yet": a 20 ms sleep against a 30 ms settle, run while the AV1 export loaded the machine); alone afterwards it passes (exit 0, 5 of 5); the lane's `the_highlight_groups_use_is_reported_for_the_checks` passes. A timing-sensitive test, not the lane's |
| `cargo clippy ... -D warnings`, gpu / cli / ui | 0 / 101 / 0 | cli: the base's errors (lib 8, lib test 33), all in files or lines the lane did not touch (`image_out.rs`, `measured-assembly.rs`, `merge_cmd.rs` 2367, 3839, 5140, `experiments/...`); none in `highlight-fusion.rs`, `ui-progress.rs` or at the lane's `merge_cmd.rs` 7406 |
| `cargo fmt -- --check`, gpu / cli / ui | 0 / 1 / 0 | cli: the base's hunks (`image_out.rs`, `session-*.rs`, `lib.rs`, `merge_cmd.rs` away from 7406, others); none in a file or line the lane touched |

## F. The Checks line

- **Report only** (MEASURED): masters byte-identical with the switch unset (section E); the line changes no pixel.
- **Fires on 12-05, silent elsewhere** (MEASURED, my render logs): 12-05 off "highlights still clipped in the shortest
  exposure at 3251229 sites; colour there is not true" (and 405 895 in the 17-plane preview's line), white the same with
  "(drawn white, STREHL_HIGHLIGHT_PINNED_HUE=white)"; green scarab, dragonfly and butterfly print no such sentence and no
  `clipped=` token.
- **The wording is not true as a number.** "Sites" is companion samples summed over the 12 fold planes and the 135 fused
  frames; the pinned area of the picture is about 0.3 % of the frame (the lane's map). 3 251 229 "sites" reads as millions
  of clipped pixels. The threshold (64 summed samples) can be reached by a handful of photosites in a few frames.
- **The desktop** (VERIFIED by reading `capture-station.rs`, `capture-flight.rs`): the sentence appears in one place only,
  the capture panel's "Highlight groups:" line after a stack of the capture just received, where `clean()` turns it to
  the warning colour. Not in the library or a re-stack. It could not be exercised without a capture received from the
  rig in a scratch desktop: **UNVERIFIED in a running desktop**; the parse and the words are unit-tested.
- **Recommendation:** keep it on by default (the owner should be told; Q17's point), but before it ships count something
  the owner can act on: the planes (as Q8 proposed, "on planes N..M") or the share of the picture, and drop "sites".

## G. Verdict

At the top. In short, for the root:

| Question | Answer |
| --- | --- |
| Gain on 12-05? | Yes: flames and violet patches gone at both sizes, the core nearer its true green-white (MEASURED against the RAW frames and the ladder) |
| Safe elsewhere? | Yes in hand: byte-identical on every capture without pinned sites (three re-proved), no other capture in the corpus pins its shortest rung. Not in general: no saturation guard (DERIVED) |
| Side effects to fix first? | None in the picture. Before shipping: the Checks count. Before offering the switch generally: a guard such as `lift`. Recommended: hold the tone subject's white (and the preview and tile measurements) at off's |
| Replace the published file with the white render? | Yes, better than off; owner to see the rim crop first |
| Owed | The four-shot CPU fold with white (and with `lift` if the root takes it); timings; the desktop exercise |

## What was not done

- No four-shot CPU fold (the root's rule); owed for white (and for any variant) before a candidate.
- No timings of any kind.
- No running desktop (section F).
- The flames' mechanism is not isolated by an arm; the RAW comparison reads levels as means over frames.
- The literal "pin in every colour" was not rendered (the lane's argument against it was not tested).
- The real AV1 Web file (only the emulation); the gain-map file.
- `lift`: no CPU-preparation arm, no unit test, no clippy; it is a review prototype, not a proposal for shipping as is
  (its 0.9 own-sample share is a guess, not tuned).
- The colour-transform `M` extrapolates for light more neutral than the elytra; the standard matrix brackets it, and
  the conclusions above hold under both.

## Kept and deleted

- In git: this record and `qf-pinned/` (three owner crops, ten crops, `captions.txt`, `tables/` with the render ledger,
  `scripts/`, `lift-prototype.patch`). The prototype's code is its own commit on this branch, after the record's; it
  is not for merging as is. Scripts reused and not copied: `web.py`, `atlas.py` (`quality-hunt-2026-12-18/qh-atlas/
  scripts/`), `diffmap.py` (the lane's `qf-pinned/scripts/`); `rv.py` is copied with one change (`path@dx,dy` panels).
- Kept in scratch `C:\strehl-scratch\impl\qf-review-pinned\` until the root says otherwise: the masters the crops and
  tables come from (`work/ggs-white`, `ggs-lift`, `ggs-white-offtone`), the exports (`exports/`), the decoded arrays
  (`npy/`), the RAW regions (`raw/`), every render's log and map. Deleted: the masters equal to another (`ggs-off`,
  `ggs-white-proto`, `ggs-off-proto`, `gs-white`, `dfly-white`, `bfly-white`), the region-repair masters, every
  render's `result.tiff` and cache, the planted control arrays.
- The worktree's `target` folder is left (it holds the prototype's release build).
- No key-holding file was opened, no settings file was read (the recipes were qf-restack's scratch copies), no desktop
  was started, nothing was written into a capture or another lane's folder; the RAW dump tool was qf-review-fusion's
  copy of qf-review-restack's binary, copied, not rebuilt.

## After the fix round

Re-review of the lane's answer on `impl/qf-pinned`, head `11dfed38b` (`ddd0ed2c2` lift, `830a4b468` the preview held,
`2e128cbb2` the Checks planes, the record's "After the review"). Delta only, 11:30 to about 12:30 on 2026-12-19; no
build or render while the root's quiet flag stood (until 11:42). My build: the lane's head checked out into this
worktree (`crates`, `scripts/check-defaults.py`; equal to `11dfed38b` by `git diff`), `scripts/build.sh`, exit 0
(section 6). Tables added under `qf-pinned/tables/` with the prefix `after-`;
scripts `liftcase.py`, `farcount.py`, `b4.txt`.

### Verdict after the fix round

**Yes: ready for integration into a candidate build, with the switch off by default and the Checks sentence on.** Off
is byte-identical (re-proved), the sentence changes no pixel, is now true and is silent on every capture without the
fault. **And yes: the 12-05 green-gold scarab rendered with `lift` is fit to replace the published file**, better than
the same render with the switch off; it is the white render's picture (no place found where the two differ visibly),
1.09 % brighter than off by the tone, with the same rim cost (owner to see `owner-pairs/1-cost-*` first).

One defect remains in `lift` itself, for the switch on, not for this picture: it raises a **second** bright colour to
a saturated glint's clipped dominant one (section 1), so an orange glint clipped in every rung turns yellow and a deep
blue one cyan. It cannot touch a render with the switch off, it does not arise on the 12-05 capture, and the Checks
sentence names such captures. A one-line change on each side fixes it (raise a clipped colour only to the largest
**unclipped** balanced level); do it before the switch is offered beyond this picture or made a default.

### 1. `lift` as the lane built it

**Against my prototype and its own description** (VERIFIED by reading `ddd0ed2c2`): the CPU rule `pinned_lift` and the
device's `hl_blend` (flag 8) are my prototype's, operand for operand: the photosite triggers when its largest raw
companion sample reaches `companion_pin`, and then a colour whose own sample is at `LIFT_OWN * companion_pin` or more
takes `max(v, wb * inv)`. Both sides compute the share as an f32 product of 0.9 and the pin (WGSL folds the literal to
the same f32), so the boundary is the same on both. The white balance is the companion member 1's `wb_gains`, as in
the first build; the device multiplies by the same gains in `hl_pin_max` and divides by them in the blend. It is never
lowered (`max`), and a colour under the share keeps its sample. The device and the CPU preparation agree on the 12-05
capture (the lane's `ggs-lift-cpu`, `STREHL_GPU_PREP=off`, gave the device's `e102666a...`; not re-run by me). The
lane removed `white` (an unknown value now) and moved the value check to the render's start (`merge_cmd.rs` 10909), so
a typo fails also on a capture without highlight groups: my defect 2 is fixed.

**A site where only one rung pins.** A ladder's rungs are fused shortest into longest before the blend, and the pin is
scaled by the shortest rung's `top` (`highlight-fusion.rs` 3868-3871). A site that pins only in a longer rung takes
the shorter rung's sample there, under the scaled pin, so it does not trigger (VERIFIED by reading; MEASURED: the
12-06 ladder capture, whose 1/15 s rung pins green in about 64 % of the core's quads (the RAW dump, section A) and
whose 1/125 s rung pins 6 samples, renders with `lift` to `6816d8d2...`, candidate 20's master bit for bit; the first
build's white changed 644 pixels there).

**The tests.** The unit test covers the 12-05 case, a blue glint and a green glint whose second colour is far under
the share (0.30 and 0.20 of full), the violet case, the share's edge and "never lowered". It does not cover the case
below, a second colour at or above the share.

**Where `lift` still does harm** (DERIVED, `scripts/liftcase.py`, `tables/after-lift-cases.txt`, the 12-05 gains).
`lift` raises every colour at 0.9 of the pin or more to the photosite's brightest balanced colour. When a saturated
glint's dominant colour clips in every rung and a second colour is also clipped, or merely bright (0.90 to 0.98 of the
pin, a true sample), that second colour is raised to the first:

| Case (true balanced colour) | True log2 R/G, B/G | Off | Lift |
| --- | --- | --- | --- |
| Red-orange glint, red and green clip | +1.58, -2.74 | +0.84, -1.74 | 0.00, -2.57 (green x 1.8) |
| Deep blue glint, blue and green clip | -2.00, +1.32 | -1.74, +1.36 | -3.10, 0.00 (green x 2.6) |
| Orange glint, red clips, green true at 0.93 of the pin | +2.10, -2.22 | +0.94, -2.22 | 0.00, -3.16 (green x 1.9) |
| Blue glint, blue clips, green true at 0.92 of the pin | -2.20, +1.93 | -2.20, +1.48 | -3.69, 0.00 (green x 2.8) |

So **an orange or gold glint turns yellow and a deep blue or cyan glint turns cyan-white**, with green doubled, in the
core of any such glint that clips in the shortest rung: gold and orange highlights (this scarab's own orange glint on
the pronotum, gold chrysomelids, copper weevils) and blue iridescent ones (the dragonfly's eye and cyan glints, blue
morphos) with too shallow a ladder. In every row off is nearer the truth than lift. None of the captures in hand has
such a glint clipped in every rung (only 12-05 pins, and its orange glint is unchanged in every arm, `crops/e-*`), and
the Checks sentence would name the planes. The fix is one line on each side: **raise a clipped colour only to the
largest balanced level among the photosite's colours that are not clipped** (`lift_unclipped` in the script; all three
clipped: as now). It equals `lift` on the 12-05 cases and equals off in all four rows above.

### 2. The preview hold

**True, reproduced on my own masters** (MEASURED, `scripts/farcount.py`, `tables/after-farcount-off-lift.txt`; rings
from the pixels that move by 0.01 of white or more, as in section B): with `lift`, 236 master pixels move by 1e-4 of
white or more between 512 and 1024 px (0.0018 % of that ring, largest 5.7e-4) and 51 beyond 1024 px (0.0001 %, largest
2.1e-4), the lane's figures exactly. The first build's `white` moved 19 111 (0.145 %) and 4 757 (0.017 %), largest
8e-3: the hold removes about 99 % of the far change. What remains out there is under 1e-4 of white, the fold's coarse
bands (3.2 % of the 512-1024 px ring move by 1e-5 or more), invisible. In my logs the refinement (red (+0.058, -0.075)
px, +302.5 ppm, 276 of 282 tiles), the 770 predicted and 250 kept reference crops and the member-1 plan (82 of 200)
read the same in off and `lift`. **A race?** The hold reads a process-global flag (`ca_refine::preview_active`, the
stride set at the preview's start and cleared at `end_preview`) inside `plan_for`, which runs on the decoder threads.
A main-pass plan made before the flag clears would silently blend as off. ARGUED absent: the main pass starts after
`end_preview`, and three renders of `lift` (the lane's device and CPU preparations, my device render) give one master,
`e102666a...`; a timing-dependent leak would be unlikely to repeat to the bit. Not proved by an arm.

### 3. The tone

**The explanation is right in direction, and the decision is sound** (ARGUED, with one MEASURED check). With the
preview held, the tone subject's white is the only measurement left that sees the switch; it is the 99.9th percentile
of the subject's brightest colour after the highlight set-aside, and `lift` takes away exactly the kind of quad that
sits near it: on the 12-05 master the bright green pixels within 40 px of the plateau (G at least 0.4 and 1.6 x red
and blue) fall from 14 861 (off) to 4 495 (my prototype) (`tables/masters-at-places-lift.txt`), and the diffuse top
falls with them (0.37034 to 0.36630, my render logs: -1.09 %). Off's value is therefore partly made by the flames, the
defect the switch removes; holding it would hold a measurement of the fault. An exact hold needs an off fold (the
lane's (b)), and a set-aside in both arms moves off; neither is worth it for 1.09 %.

**Visible?** 1.09 % is 0.016 stops. My uncoded SDR split (section B) put the first build's 1.2 % at 8.2 % of pixels
moved by 4 codes, but a 4-code step in a 10-bit SDR rendition of bright texture is itself near the threshold, and in
the HDR file it is under 4 PQ codes on most of the beetle. Side by side it is not visible; in a flip on a calibrated
screen perhaps just, on large bright areas. If the owner wants the published file's brightness exactly, a recipe
exposure of -0.016 EV does it without an engine change (ARGUED; not run). I would not do more.

### 4. The Checks sentence

- **True** (MEASURED from the lane's `ggs-lift1` highlight report and my render logs): every one of the 135 main-pass
  planes holds 14 674 to 32 903 companion samples at the pin (planes 80, 97 and 98 also have a partial record with 0,
  superseded by their full one), so "on 135 planes (1 to 135)" is exact: the specular pins in the shortest rung at
  every focus position. Silent elsewhere (MEASURED, my logs): the ladder capture (6 samples at the pin), the green
  scarab and the dragonfly (0) print no sentence and no `clipped_planes` token.
- **Useful:** it says the shortest rung was too long for this subject over the whole stack, which is the re-shoot
  decision (a shorter rung, log Q8). It no longer claims millions of anything.
- **The threshold** is sound with wide margins both ways: 12-05 holds 57 to 128 times it on every plane; the ladder
  capture holds 6 samples in the whole stack, every other capture 0 or 1. "About 64 quads" holds with colour carry (12
  colour planes); without it (a region repair turns carry off) the same 256 samples is about 128 quads, a little less
  sensitive. Not a reason to change it.
- **Minor:** the render log carries the sentence twice, first for the 17-plane preview ("on 17 planes (1 to 129)") and
  then for the main pass; the desktop keeps the last event, so it shows the main pass's. The preview's line could be
  left out of the log. Not exercised in a running desktop (still needs a capture from the rig).

### 5. The rims with `lift`

**Unchanged** (MEASURED, `rims.py` on the lane's `lift` HDR file, which my own export reproduces, section 6): 18 547
cool pixels, 2215 new against off in 582 components (60 of 9 px or more, 9 of 25, 4 of 60) and 983 gone, the lane's
count. The same places: 102, 88, 62 px at x 5345 to 5365 (y 4728 to 4921) and 68, 57 px at x 4327 to 4330. Against the
ladder (`tables/after-rims-vs-ladder-liftL.txt`): 77 % of lift's new cool pixels are cool in the ladder within 2 px
(white's: 74 %), against 26 % for the nearby control; 9 % of the gone ones. The cost is what it was.

### 6. Proofs with my build of `11dfed38b`

My build of `11dfed38b` (the head's `crates` and `scripts/check-defaults.py` checked out into this worktree, equal by
`git diff`; `cargo build --locked --release -p strehl-cli --bin strehl -p strehl-ui --bin strehl-ui`, exit 0,
"Compiling strehl-cli / strehl-gpu / strehl-ui", `strehl.exe` SHA-256 `7eef5adb...`, version line `292dbfd3b12c-dirty`
because the worktree's HEAD is my branch). GPU fold, candidate 20's own maps, the integration's environment, the queue
and the lock; every capture's listing unchanged (MEASURED, `tables/ledger.txt`):

| Capture | Arm | Master | Against |
| --- | --- | --- | --- |
| green-gold scarab 12-05 | unset | `3e15e96f0d2c5e6d` | candidate 20: equal |
| the same | lift | `e102666adb2c25ca` | the lane's device and CPU preparation: equal |
| green scarab (no pinned site) | lift | `af2f8af5f5405132` | candidate 20 (off): equal |
| dragonfly (no pinned site) | lift | `754588422a1482eb` | candidate 20 (off): equal |
| green-gold scarab ladder 12-06 (6 samples at the pin) | lift | `6816d8d2b1a51015` | candidate 20 (off): equal |

The HDR export of my `lift` master with the published recipe and preset (`develop --hdr --color-space rec2020
--quality 100 --speed 2`) is `ac2498cf347fba7d...`, 52 355 346 bytes: the lane's kept `exports\ggs-lift-HDR.avif` byte
for byte (MEASURED). Its frozen `builds\final\strehl.exe` is `19a34dc7...` (a build of the same files from a dirty
tree; not run by me). **An incident, no harm:** my first chain's build failed on a relative log path and the batch it
fed started waiting in the queue with the previous (prototype) `strehl.exe`; I stopped it (my own process) and removed
its ticket before it took the lock, so no render ran on that build; the guarded chain then built and rendered.

### 7. Owner crops

**No new pair.** `lift` against `white` (the lane's two HDR files): 2.0 % of pixels differ by 4 codes or more, mostly
the coder and the 1.09 % against 1.15 % tone; the densest place (128 px about (4470, 2114), the dark band under the
pronotum, a few pixels by up to hundreds of codes in near-zero blue, present in every arm) looks the same at T1 and T3
(`crops/f-hdr-4406-2050-128-*-off-white-lift.png`, seen). The owner pairs of the first round stand for `lift`.

### Kept and deleted (fix round)

Kept in scratch: my `lift` master (`work/ggs-lift-L`, `e102666a...`), its HDR export (`exports/ggs-lift-L-HDR.avif`),
the decoded arrays, every render's log and map. Deleted: the masters equal to candidate 20's (`ggs-off-L`,
`gs-lift-L`, `dfly-lift-L`, `ladder-lift-L`) and every `result.tiff`. The worktree's `target` folder now holds my build
of the lane's head (`7eef5adb...`); the branch's sources are back at my head.

## After the lift fix

Check of the lane's `982eec951` on `impl/qf-pinned` (head `ffaf45595`), 14:45 to about 15:40 on 2026-12-19. My build:
the head's `crates` and `scripts/check-defaults.py` checked out into this worktree (equal by `git diff`), exit 0,
"Compiling strehl-cli / strehl-gpu / strehl-ui", `strehl.exe` SHA-256 `37b66091...`; my sources restored afterwards.
GPU fold, queue and lock, every listing unchanged (`tables/ledger.txt`). Tables `qf-pinned/tables/after2-*`.

**Verdict: ready for integration, yes (switch off by default, Checks sentence on); and the 12-05 scarab rendered with
the fixed `lift` is still fit to replace the published file**, the same picture as the first lift and white.

**1. The diff is my rule, on both sides** (VERIFIED by reading). CPU: `pinned_largest` keeps a third maximum, the
balanced level of the colours under `LIFT_OWN * companion_pin`, starting at `LIFT_NONE` (-1e30); `pinned_lift` raises
a triggered colour at the share to `max(v, open * inv)`, or to `wb * inv` when `open` is none. Device: `hl_pin_max`
writes the same level into a third plane (-1e30 for a clipped colour and for a native site without a sample, which
the CPU skips); `hl_blend` reads it with the same fallback, written as `!(level > -1e29)`, so a NaN also falls back on
both sides. The share test is `v < 0.9 * pin` on the device and `v < share` (the same f32 product) on the CPU. The
sentinel never reaches arithmetic: it is only compared. The lift arm allocates one more level-0 plane (five); off is
untouched. **The all-clipped fallback is right**: with every colour clipped nothing bounds the hue, the largest
balanced level is the site's only lower bound, and white is what both earlier builds drew there.

Cases the tests miss (ARGUED, none a defect):
- *One colour unclipped but dark* (a saturated glint): the clipped ones keep their own samples, since they are
  already above that level. That is the intended behaviour, and the four new cases test it.
- *A near-white specular whose red reads a true 0.89 of the pin while green and blue clip* (`scripts/liftcase.py`
  extended in the table): the fix gives log2 B/G +0.70 (green raised to red's level, blue left at its higher clip),
  where the first lift gave R/G -0.70. Blue's clipped reading is a lower bound above red, so that blue is real
  information, not a fault. It happens only at sites whose true light is bluer than red.
- *A missing native sample*: skipped by both sides. It is exercised by the 12-05 master's CPU = device agreement
  (the lane's `704a43aa` both ways), not by a unit test.

**2. The 12-05 master** (MEASURED): my fixed-lift render is `704a43aa6ca53337`, the lane's. Against the first lift,
50 379 pixels (0.084 %) move by 0.01 of white or more, in the lane's components (stripes at (4826..4961, 4444..4878)
and (5353..5419, 4620..4972), pronotum at (4593..4752, 2059..2151)). On those pixels (`tables/after2-masters-lift1-
lift2.txt`, log2 R/G, B/G of the sums):

| Place | Off | First lift | Fixed lift | Ladder |
| --- | --- | --- | --- | --- |
| Stripes (34 321 px) | -0.25, -0.24 | -0.23, -0.15 | -0.23, -0.16 | -0.41, -0.32 |
| Pronotum (7 096 px) | -0.13, -0.61 | -0.11, -0.57 | -0.13, -0.60 | -0.15, -1.38 |
| Pronotum gap, 16 px at (4652, 2088) | -0.25, -0.70 | -0.17, -0.62 | -0.24, -0.68 | -0.18, -1.26 |

The fix is within 0.03 stops of the first lift and a touch nearer the ladder (15 of 26 components of 16 px or more).
Violet pixels in the stripes' window: 182 against 177; cool pixels 5744 against 5817; the pronotum unchanged (0 and
185). **The same picture**, the gap a hair greener, between off and the first lift. The tone (diffuse top 0.36630,
white 0.43095), the refinement and the reference crops read as the first lift's. The preview hold holds: beyond 512
px, 236 pixels move by 1e-4 of white, and beyond 1024 px 33 (`tables/after2-farcount-off-lift2.txt`).

**The finished HDR export** of my fixed-lift master (the published recipe, speed 2; `exports/ggs-lift-F-HDR.avif`,
`3229261c...`, 52 360 084 bytes; the lane made none) against my first-lift file `ac2498cf...` (MEASURED,
`tables/after2-diff-hdr-lift1-lift2.txt`): 0.63 % of pixels move by 4 PQ codes or more. That is the coder's scatter
over the ground and the beetle (densest tile (6144, 2816), the near-black ground, up to 23 codes) plus the pronotum's
highlight (4390..5109, 1965..2430; up to 572 codes on a few near-zero-blue pixels present in every arm). Cool pixels
against off are 2153 new and 959 gone (the first lift 2215 and 983), the same four rim components. **The flames and
the patches stay gone** at full size and at the Web size (`crops/g-hdr-4600-4500-*`, `g-web-1220-1180-*`, seen).
**The pronotum gap:** off's small green spot under the highlight (about 16 x 10 px at (4652, 2088)) comes back at
about half off's strength (`crops/g-hdr-4600-2040-128-T1z3-*`, `-T3z3-*`); the first lift and the ladder have none.
At 1:1 T1 it is a faint dot, hard to see (`g-hdr-4540-1990-240-T1z1-*`). **A hair worse there, the same
everywhere else**, and the fix is right for glints this capture does not have. Not a reason to hold it.

**3. Proofs** (MEASURED, my build): off `3e15e96f0d2c5e6d` (candidate 20); fixed lift on the dragonfly (no pinned site)
`754588422a1482eb` (off and candidate 20).

## The auto value

Review of lane `qf-pinned-auto` (`STREHL_HIGHLIGHT_PINNED_HUE=auto`, the default in its last commit), its record
`qf-pinned-auto.md` at head `d26bc9e19` (code equal to `2fde1a3ae`). Reviewer's branch `impl/qf-review-pinned-auto`,
from about 00:50 on 2026-12-20. My builds, release, CLI and desktop as the package builds them, each with
"Compiling strehl-cli" in its log:

| Build | Code | `strehl.exe` SHA-256 (first 16) |
| --- | --- | --- |
| exe-head | `d26bc9e19` as committed | `579cef7a108f1971` |
| exe-thr | the head plus a review switch, `STREHL_REVIEW_AUTO_MIN`, that replaces the threshold in `auto_choice` (unset: 256, the head) | `44db251d7da977c0` |

The patch is `qf-pinned-auto/scripts/patch-threshold.py`; the source was restored after the build. GPU fold, queue
and lock, candidate 20's maps through `STREHL_WARPMAP`, private caches, every capture's listing unchanged. The runner is
the lane's `run.py` with my paths (`scripts/adapt.py`). One render ran out of turn under the root's quiet flag, which
named this lane for the first ruling (`scripts/run-now.py`). Lowest available memory 21.9 GB. Ledger in
`qf-pinned-auto/tables/ledger.txt`, scripts and tables in [qf-pinned-auto/](qf-pinned-auto/).

### Verdict

**Ready for integration.** The threshold change (the lane's `61de4d866`, final head `7bf9dd1db`) replaces 256 with 1
and is the only fix this review asks for. I rendered it in section 7. The owed items below stay with the
root's session. Under auto, the decision depends only on the setting, the pass and the companion's own count. It
takes the off path exactly where nothing pins, and it gives lift's master where every rung pins.

### 1. Per frame or per run, and the threshold (the first ruling, sent at about 01:45)

**Ruling: per frame, with the threshold lowered from 256 to 1 photosite at the pin.** The root accepted it, and the
lane changed the constant.

**A frame that is not lifted keeps off's colour where it is in focus. Nothing nearby repairs it** (MEASURED, exe-thr,
12-05 scarab, `STREHL_REVIEW_AUTO_MIN=12000`). That threshold lifts planes 75 to 128 (54 of 135; the log says so, and
the device held 5 planes). The master is `070176994cc8e1e4`. On each pixel that lift moves against off by 0.01 of
white or more (188 892 pixels), `t` places the partial master on the line from off (0) to lift (1). The pixel's
in-focus plane comes from the run's depth map (`scripts/partial.py`, `tables/partial-thr12000.txt`):

| Pixels (in-focus plane) | n | off's value (t < 0.1) | mixed | lift's value (t > 0.9) |
| --- | --- | --- | --- | --- |
| lifted plane | 186 332 | 0.1 % | 5.2 % | 94.7 % |
| unlifted plane, within 10 planes of a lifted one | 886 | 3.2 % | 1.5 % | 95.4 % |
| unlifted plane, farther | 1 674 | 75.3 % | 0.2 % | 24.5 % |

- Mixing across the boundary is narrow. Pixels within a few planes of it take lift's value from their lifted
  neighbours.
- Farther away, an unlifted plane's flame stays off's. The clusters at (5981, 2952), planes 36 to 42, and (2155, 3277),
  planes 54 to 59, are off's to the pixel.
- So the risk is not small flames spread over many planes. The risk is a glint whose own frames fall under the
  threshold: it is not touched at all.
- The mixed 5 % on lifted planes sits mostly in planes 101 to 120, at `t` of about 1.04. It is not off's colour.

**Under 256, real flames go untouched.** The lift's change on 12-05 falls into 3 406 connected regions (8-connected,
0.01 of white; `scripts/blobs.py`, `tables/blobs-ggs-off-lift.txt`). 98.9 % of them are under 256 px and carry 12.5 %
of the changed pixels. Every frame of 12-05 lifts anyway, because its large glints put each companion at 7 105 to
15 019. But a capture whose only clipped highlights are small would stay at off's colour under 256. The Checks line
would then still report the clipped planes. Its count, `companion_near_pin`, counts fold samples: 2.05 to 2.27 times
auto's member-1 count on 12-05 (`scripts/twocounts.py`). So the Checks line flags a plane from about 120 of auto's
photosites. At 256, a plane in that band is reported clipped and not lifted.

**A low threshold costs no pixels** (MEASURED, exe-thr, 12-06 ladder, `STREHL_REVIEW_AUTO_MIN=1`). Eight planes lift and
the device held 5 planes, yet the master is candidate 20's `6816d8d2b1a51015` bit for bit. The 1 or 2 photosites in
those companions sit on planes 103 to 108 and 115 to 116, moving from plane to plane (`scripts/counts.py`). That is a
real glint coming into focus, not a hot photosite: a hot photosite would pin in every frame. In my earlier corpus scan,
none of the other captures holds a pinned photosite in its sampled shortest frames (section D).

**Per run** (any frame over the line lifts all) would give the pixels of per frame at threshold 1, because lift on a
frame with no pinned photosite changes nothing (the lane's dragonfly control, `75458842` with lift). It would add the
lift's planes and kernels to every frame, and it needs every companion's count before the first fold, which is an
extra read or a wait.

Costs of the three:

| Choice | Pixels | Cost |
| --- | --- | --- |
| per frame, 256 | small glints keep off's colour | the least |
| per frame, 1 | every frame with a pinned photosite lifted | the lift path on those frames only (8 of 135 on the 12-06 ladder) |
| per run | as per frame at 1 | the lift path on every frame of a stack with one pinned photosite, plus the extra read |

A hot photosite pinned in every short exposure would, at threshold 1, put a whole stack on the lift path. Its pixels
would be unchanged (the lift raises nothing where the other colours are dark), and the cost would be lift's: the
lane's profile shows `hl_pin_max` at 13.6 % of the main pass's device time on 12-05. That case is not seen in the
corpus (ARGUED from the scan; not timed).

The partial-lift crops (`qf-pinned-auto/crops/a-*`, `b-*`: off, lift and threshold 12000, master, T3, native) show
the clusters above. At native scale and -2 stops the differences are a few pink or violet pixels on the glint's edge,
hard to see. The small-flame crops (`c-*`, `d-*`: off and lift) are the same kind. These are master crops, not a
finished picture.

### 2. The off path, by path and not only by bytes

The lane's controls hold (read in its record and logs). With nothing pinned (the dragonfly, the green scarab), auto
prints 0 lifted, 2 device planes, and no `hl_pin_max` in the profile. Lift on the same dragonfly shows 5 planes and
`hl_pin_max`. So the probes can fail, and they did not. My runs agree:
- exe-thr at threshold 12000 printed 54 of 135 and 5 planes.
- exe-thr at threshold 1 on the ladder printed 8 of 135 and 5 planes, against 2 at 256 in the lane's run.
- `off` on exe-head printed no auto line and wrote no `pinned_hue_auto` record (`ggs-off-cold`).

In the code, `plan_for` sets `Fusion.pinned` from `frame_choice`. The CPU blend takes the lift arm only when that is
`Lift`, and the device sizes its scratch from `Companion::pinned_lift`, which is the same field (VERIFIED by reading).

### 3. Purity of the decision

- **Inputs.** `frame_choice(setting, preview, clipped)`. The setting is read once (`OnceLock`). The preview flag is
  `ca_preview_active()`. The count is made once, in the companion's decode (`Loaded.clipped`, its only constructor),
  from its files. No fold mode, cache or journal enters it, and the CPU fold, the device and the CPU consumers all go
  through `plan_for` (VERIFIED by reading).
- **Cache history** (MEASURED, exe-head, 12-05, one shared cache): `off` first, giving `3e15e96f`. Then unset on the
  same cache, now warm from `off`, giving `704a43aa`: lift on 135 of 135, 5 planes, 287 group measurements reused.
  The third arm, `off` after unset on that cache, gives `3e15e96f` (section 7).
- **The ladder caveat** (ARGUED): the count is taken from the shortest rung actually fused, so it follows the fused
  companion even when the plan journal decides the rung. The decision cannot disagree with the picture it lifts.
- **A count blind spot** (ARGUED, harmless on the evidence): the count reads member 1 only, but the lift triggers on
  the assembled group. On the 12-06 ladder, planes 113 and 114 hold a companion sample near the pin with a count of
  0, so they take the off path. Lift there would change nothing that the threshold-1 render shows. A glint pinned only
  in members 2 to 4 could be missed. This is a matter of one or two photosites.

### 4. The default commit

- `d26bc9e19` changes the parse, `PinnedHue::default`, two test assertions and `check-defaults.py`. Byte-freeze
  passes 5 of 5 (the lane's run, MEASURED there). The freeze's coffee bean has no highlight groups, so it cannot see
  this default.
- The lane's `61de4d866` takes the default out again for the threshold change. The default commit must come back as
  the last commit.
- Nothing else declares this default: the desktop removes inherited `STREHL_*` variables, so it takes the engine's
  default.
- One wording nit: under auto, the highlights line says "(clipped colours lifted, STREHL_HIGHLIGHT_PINNED_HUE=lift)".
  It should name auto.

### 5. Which captures in `D:\StrehlCaptures` change under the default

Read only, from records already on disk:
- 129 highlight reports left by earlier renders in scratch (`scripts/reports.py`, `tables/reports-by-capture.tsv`).
- My earlier corpus scan (section D: 24 sampled shortest-rung frames per capture with highlight groups).

Findings:
- **The 12-05 green-gold scarab changes** (every plane).
- **The 12-06 ladder** lifts 8 planes with the same bytes (MEASURED at threshold 1).
- **No pinned sample in any full render** of the dragonfly, the green scarab and the 12-07 moth.
- **No pinned photosite in the sampled frames** of the other highlight-group captures. Captures without highlight
  groups never fuse, so they cannot change.
- **Not checked:** the unsampled shortest-rung frames of about ten captures, and captures outside `D:`.
- No capture on `D:` is newer than 2026-12-09.

### 6. Owed to the root's session

- The CPU fold (`STREHL_GPU_FOLD=off`) at the lean settings: unset at the final head equal to `704a43aa` on 12-05,
  and `off` equal to candidate 20.
- Rule 51 timings of auto against off. The cost of the count on a stack without clipping, and the lift path on a
  ladder that lifts few planes.
- A render from the desktop's own window (since done by the root's session: `704a43aa`).
- The lift's 5-plane scratch against a smaller GPU's binding limit, now reached by default on pinned stacks.

### 7. Closing renders (after the quiet flag, 04:04 to 04:22 on 2026-12-20)

MEASURED, GPU fold, queue and lock in turn, owner away:
- **Third cache arm** (exe-head, `off` on the cache that was warmed by `off` and then by unset): `3e15e96f`, candidate
  20's off master. Cache history across settings changes nothing: the sequence off, unset, off gives `3e15e96f`,
  `704a43aa`, `3e15e96f`.
- **The lane's final head `7bf9dd1db`** (threshold 1, auto the default; its `crates` built in this worktree, exit 0,
  "Compiling strehl-cli", `strehl.exe` `c94c46c903ae6202...`; my sources restored afterwards). The 12-05 scarab unset,
  fresh cache, gives `704a43aa`: the lift path on 135 of 135 and 0 of 17 in the preview, 5 device planes.
- I did not repeat the ladder or the dragonfly. The root's session proved them on candidate 22's package (`6816d8d2`
  with 8 of 135 lifted; `75458842`), and nothing here gives a reason to doubt those hashes.

**The verdict stands: ready for integration.** The threshold change is in, and the record's other owed items are the
root's (CPU fold, now proved twice at `79f7d1b2` lean by the root's session; rule 51 timings; the smaller GPU).
