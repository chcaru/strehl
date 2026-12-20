# Review qf-review-huekeep: a hue-keeping HDR shoulder above white (lane qf-huekeep, log entry Q57)

Independent review of lane `qf-huekeep` (record `../qf-huekeep.md`, head `28e73f716`). Worktree
`C:\strehl-scratch\impl\wt\qf-review-huekeep`, branch `impl/qf-review-huekeep`, based on the lane's
head. Scratch `C:\strehl-scratch\impl\qf-review-huekeep\`. Work from about 00:15 to about 01:25 on
2026-12-20, the owner away at every export and heavy step (`idle.ps1`: `idle_s` over 1 000, `wow=0`;
ledger `tables/exports-ledger.tsv`). No render, no desktop, no rig. Under `%LOCALAPPDATA%\strehl`
nothing was opened: the lane's scratch copies of the presets and its settings files were used. The
owner's masters and recipes were only read (two recipes, lycorma and harlequin, copied to scratch).

## Verdict

**`hue` is fit to offer the owner as it is, as an A/B and not as a default, with four of the lane's
pairs and the costs said plainly. `hue-lum` is not fit as built.** The code is correct, off is
today's bytes (two pictures), the lane's `hue` file reproduces byte for byte, the export, the
developed pixel and the view agree, and the gain is real: glint cores turn 0.2 to 0.9 degrees
against 8.5 to 15.9 today in Oklab, u'v' and ICtCp alike, on five pictures. Against an independent
reference, the colour of each glint's own rim, `hue` halves the cores' error on three pictures
(dragonfly 22.3 to 11.3 degrees) and doubles it on the glitter weevil (11.2 to 15.5).

What the lane undersold: the dimming. It is the main cost, not a small one: a fifth of the
dragonfly's above-white pixels and a sixth of the weevil's lose over 20 % of their light. So `hue`
changes light and hue at once, and the owner, who preferred today's hue before, may be answering
about the light. `hue-lum`, meant to remove that, puts near-black specks in deep blue and cyan
highlights (13 to 83 pixels per picture at under a quarter of today's light) and is not monotone in
exposure on real colours. A clamped luminance target fixes both in numpy (section 5); that form,
built and measured through the peak, is the fair test of "hue alone".

Rulings: P5 (a) mis-set (agree); P5 (c) a real cost (agree); P6 mis-set (agree, re-run); P8 not
mis-set (agree, and a form meeting all of it exists); new: P8's order clause fails for `hue-lum`.

## Method

- **Build (mine).** `scripts/build.ps1` at `28e73f716`: release example `qf-huekeep-export` and
  release lib tests, own target folder, "Compiling strehl-edit" seen twice, exit 0 and 0. The
  example's hash differs from the lane's (`d2537a41...` against `33f44039...`; the worktree path is
  in the binary), so the proof is in the files below.
- **Exports** (`scripts/exports.py`): the owner's HDR preset (Rec.2020 PQ, quality 100, speed 2,
  full size) through the shared queue and `gpu.lock`, one at a time, each after the quiet flag and
  the idle probe were checked. SHA-256 in `tables/exports-ledger.tsv`.
- **Analyses are mine** (`scripts/col.py`, written without the lane's `hk.py`): Rec.2020 to BT.709
  from the primaries (equal to the product's matrix to 1e-6), Oklab, ICtCp (BT.2100), u'v'. The
  lane's dumps (`C:\strehl-scratch\impl\qf-huekeep\dump\`) give the above-white mask and `pre`, the
  developed colour before the HDR curve; I checked them against the files (below). For lycorma and
  harlequin I made my own dumps with my build (`scripts/dump.ps1`, exit 0, `product_changed_under_white`
  0 on both).
- Every number below is MEASURED unless marked; commands are the scripts named, outputs in `tables/`.

## 1. The build is the build that was measured (task 1)

| File | Mine | The lane's | |
| --- | --- | --- | --- |
| dragonfly HDR, switch unset | `659f576c74716a2c` | base `659f576c74716a2c` | equal |
| green scarab HDR, switch unset | `bbdd41f3fa7c1d3a` | base `bbdd41f3fa7c1d3a` | equal |
| dragonfly HDR, `hue` | `7726642dc638b35e` | `7726642dc638b35e` | equal |

Off is byte-identical to the base build on two pictures; one of the lane's on-exports reproduces
byte for byte. VERIFIED. The decoded `hue` export equals the product's `developed_sample` light
(the lane's whole-frame dump with the switch on) on all 393 003 above-white pixels of the dragonfly
to the codec: p50 1.0 PQ code, max 5.9 (`tables/export-vs-developed.txt`); the base export equals
today's light the same way (max 7.1). So the file is the developed pixel.

## 2. The headline, re-measured with my own estimator (task 2)

**Controls first** (`scripts/rev.py`, every picture). Under white, lit over 20 nits, on against off
in the decoded files: median turn 0.000 to 0.001 degrees in all three spaces, p99 1.1 to 4.3 (the
codec; codes differ on 6 to 28 % of those pixels); uncoded, the largest difference under white is
exactly 0. A planted 10-degree Oklab rotation of `pre` on the dragonfly's cores reads 10.00 in Oklab,
10.9 to 12.6 in u'v' and 9.5 to 14.7 (opposite sign convention) in ICtCp. Today's file is the failing
input: it reads 10.4 to 15.9 degrees on the cores of every picture. A pure scaling reads 0 in Oklab
and u'v' and 0.0 to 0.35 degrees in ICtCp (not scale-free, as expected).

**Cores** (the lane's set: `pre` R < 0 < G, B and Y of 2 or more), median |turn| of the decoded file
against `pre`, today / `hue`:

| Picture (cores) | Oklab | u'v' | ICtCp |
| --- | --- | --- | --- |
| dragonfly (89 152) | 10.85 / 0.64 | 12.78 / 0.50 | 11.75 / 0.85 |
| green scarab (1 528) | 10.37 / 0.17 | 12.82 / 0.21 | 15.42 / 0.26 |
| glitter weevil (1 709) | 8.50 / 0.24 | 10.71 / 0.30 | 11.84 / 0.36 |
| butterfly (20 272) | 10.82 / 0.17 | 13.26 / 0.20 | 15.86 / 0.25 |

The lane's headline (0.50 against 13.24 degrees, u'v', decoded) reproduces, and holds in Oklab and in
ICtCp, against `pre` at its own scene light or scaled to the file's luminance (dragonfly 12.14 / 0.68).
Uncoded, `hue` reads 0.00 in Oklab and u'v' (by construction) and 0.42 in ICtCp: the perceptual turn
of compressing light at a fixed chromaticity is under half a degree. **Confirmed.**

**Is `pre`'s hue the right target? An independent reference: the glint's own rim.** For each
connected above-white blob, the pixels 3 to 8 px outside it (under white, lit, the same in both arms
to the codec) give the hue the look shows for that surface just below white. Median |turn| of the
cores against their rim (blobs with a coherent rim; Oklab, u'v' and ICtCp agree):

| Cores against their rim | `pre` | today | `hue` | `hue-lum` |
| --- | --- | --- | --- | --- |
| dragonfly | 11.5 | 22.3 | 11.3 | 11.1 |
| green scarab | 10.5 | 20.1 | 10.5 | |
| butterfly | 11.9 | 20.9 | 12.1 | |
| glitter weevil | **15.6** | **11.2** | **15.5** | |

So on three pictures today's shoulder pushes the cores about twice as far from the colour of their
own surroundings as the developed colour sits, in the same direction, and `hue` halves that. On the
glitter weevil it is the other way: today's turn carries the cores toward their rim's hue and `hue`
takes them away again. Over all coloured above-white pixels the picture is mixed (dragonfly 18.8 to
11.1, butterfly 13.1 to 10.3; green scarab 4.5 to 5.1 and weevil 15.5 to 20.4 move away). Read
plainly: `pre`'s hue is a defensible target and the better one where the error is largest, but even
kept exactly it differs from the rim by 5 to 22 degrees; neither reference shows the specimen's
colour (UNVERIFIED, as the lane said).

**Through white, no jump.** Median Oklab turn against `pre` by brightness (log2 of `pre`'s largest
channel, sampled pixels under white): on every picture `hue` follows today under white and moves
smoothly to 0 by one stop over (dragonfly -3.0, -3.6, -3.2, -2.3, -0.9, -0.1, 0.0 across bins from
just under white to one stop over; today goes on to -9 to -10.5). The hue of a cyan glint thus runs
0 in the dark, -3 at white (the look), 0 again above: a 3-degree dip, not a contour.

## 3. Rulings on P5, P6 and P8 (task 3)

- **P5 (a), hue steps against today's: mis-set. I agree.** A sound result must fail it: `pre`
  itself, which any form that meets P1 reproduces from a stop over white, has 3.7 times today's
  step share on the green scarab (Oklab, neighbours both above white: `pre` 8.52 %, today 2.32 %,
  `hue` 7.42 %) and over a tenth more on the dragonfly. Today flattens highlight hue variation, so a
  line against today punishes keeping it. Read against `pre` instead, one real cost is left
  (section 4, hue grain): the glitter weevil.
- **P5 (c), more pixels at the peak: a real cost, not mis-set.** A hue-keeping result need not fail
  it: the lane's own unbuilt scale-to-peak map keeps the cores coloured, and `hue-lum` puts fewer
  pixels at the peak than `hue` (24 929 against 28 029). The owner sees it as whiter centres in the
  brightest glints (section 4).
- **P6, tests pass with the switch on: mis-set. I agree.** My own run of the lane's listing copy of
  `export-freeze` (`scripts/freeze.ps1`, copied into my tree for the run and removed): unset 0 of 86
  cases differ; `hue` and `hue-lum` exactly the six HDR AVIFs of the `placed` fixture. A byte freeze
  of HDR files that pass through the shoulder must fail for any form meeting P1. The owner sees
  nothing of it.
- **P8, continuity tolerance: not mis-set, a real property of `hue`. I agree, more strongly than the
  lane.** The lane showed only that its `c1` met continuity and failed order. A form exists that meets
  every clause: hand the ratios over from today's own per-pixel ratios (not the look's at white) with
  a smoothstep on log2 of the largest channel over two stops, at today's luminance (`r2`, numpy only,
  `scripts/forms.py`): gap 8.6e-10 at 1 + 1e-4 (line 1e-5), no falls on the lane's six colours
  (`tables/forms.txt`). `hue` has a change of slope at white (gap 2.1e-5). On screen: no contour
  (section 2), so the owner sees at most a highlight that holds its colour a little more abruptly.
- **P8's order clause fails for `hue-lum` on real colours (new).** The lane checked order on six
  synthetic colours. On 2 000 random above-white colours of each picture, ramped from white to 21
  times: `hue` never falls; `hue-lum` falls on 0.1 to 1.75 % of colours (dragonfly 35 of 2 000), every
  one where today's own luminance falls with exposure (a negative channel passed linearly)
  (`tables/order.txt`). In the pictures this makes dark specks (section 5).

## 4. Costs, whole frame (task 4)

Decoded full-size HDR files, `hue` against today, every above-white pixel (`tables/rev-*.txt`,
`tables/gamutedge.txt`, `tables/windows-*.txt`). The dragonfly is the lane's tuning picture; the
lane audited the other three but did not tune on them. The two pictures it never exported are in
section 4b.

| | dragonfly | green scarab | glitter weevil | butterfly |
| --- | --- | --- | --- | --- |
| Above-white pixels, share of frame | 0.65 % | 0.50 % | 0.22 % | 1.99 % |
| Light `hue` / today, p5 / p50 | 0.70 / 0.93 | 0.86 / 0.98 | 0.69 / 0.96 | 0.73 / 0.95 |
| Share dimmer than 0.8 of today | 20.0 % | 1.2 % | 17.2 % | 14.6 % |
| ICtCp intensity change x720, p5 / p50 | -24 / -5.4 | -11 / -1.7 | -25 / -2.9 | -23 / -4.3 |
| Cores whitened (Oklab C/L under half `pre`'s), today / `hue` | 13.7 / 21.1 % | 0 / 0 | 0 / 0 | 1.7 / 1.9 % |
| Pixels with a channel at the peak code, today / `hue` | 19 971 / 28 029 | 91 / 120 | 0 / 0 | 1 736 / 1 747 |
| Across the gamut map's edge: neighbour intensity step p50, today / `hue` | 12.3 / 19.1 | 17.5 / 16.5 | 16.8 / 19.1 | 20.4 / 15.7 |
| Hue steps over 10 degrees, first stop over white, `pre` / today / `hue` | 12.4 / 12.0 / 11.7 | 10.3 / 3.1 / 8.2 | 13.7 / 10.7 / **16.1** | 11.4 / 18.4 / 12.5 |
| Open ground made non-black | 0 of 31.8 M | 0 of 40.1 M | 0 of 39.5 M | no keyed ground |

- **Dimming** is the largest cost and the lane's "median 0.93 to 0.98" undersells it: a fifth of the
  dragonfly's above-white pixels and a sixth of the weevil's lose over 20 % of their light, about
  25 ICtCp intensity steps at the twentieth percentile. It peaks between one and two stops over white
  (dragonfly median 0.80 there, weevil 0.85, falling to 0.71 at two to three stops). The dimmest
  window of the dragonfly with enough highlight (5376, 2176) has a median of 0.756; the lane's two
  dragonfly windows have 0.87 and 0.95.
- **Whitening at the peak** confirmed: dragonfly cores 13.7 to 21.1 %; 6 713 coloured pixels whitened
  by `hue` and not today; the worst window is at (8960, 1536), next to the lane's pair 2. Where the map
  starts to act, neighbours differ by more light with `hue` on the dragonfly and the weevil (19.1
  against 12.3 and 16.8 x720); fewer on the other two. That is the edge of the whitened centres, a
  possible ring, small in area (40 493 neighbour pairs on the dragonfly). UNVERIFIED on a display.
- **Orange flecks** (`tables/flecks.txt`, the lane's pair 3 window): they are in the master. Of 10 862
  yellow core pixels, 1 117 lie over 10 degrees toward orange from the median; their master G/R is
  0.61 against 0.89 for the rest, and they are not the brightest pixels (master largest channel p95
  8.1 against 10.9), so not a clipped channel. They are 406 specks, 224 of them single pixels. Today's
  curve hides a real variation of the master (steps 2.3 % against `pre`'s 8.5 %); `hue` does not invent
  it (uncoded 7.3 %, under `pre`). Whether it is the cuticle or sampling at sharp ridges: UNVERIFIED.
- **Hue grain above white**: only the glitter weevil has more steps than its developed colour, 1.18
  times `pre`'s in the first stop (decoded 16.1 against 13.7; uncoded 16.0, so not the codec); the
  lane's 1.31 was on a wider mask. On the butterfly `hue` has far fewer steps than today (12.5 against
  18.4). For `pre` the share roughly doubles from 1 to 2 px apart (weevil 14.7 to 31.3), which is
  structure, not pixel noise; the extra steps are the blend weight following each pixel's own
  brightness, as the lane argued.
- **At white**: no jump or contour in any picture (section 2's bins).
- **Ground**: no open-ground pixel leaves black on the three keyed pictures; exactly-black counts
  move by about 100 to 220 pixels near the subject, the codec.

## 4b. Pictures the lane never exported

Full-size HDR exports with my build, switch unset and `hue` (`tables/rev-green-gold-scarab.txt`,
`tables/rev-harlequin.txt`; the green-gold scarab mask from the lane's dump, the harlequin's from mine).

| | green-gold scarab | harlequin |
| --- | --- | --- |
| Above-white pixels | 0.32 % | 0.05 %, all within one stop of white |
| Coloured above-white: Oklab turn against `pre`, today / `hue` | 2.40 / 0.56 | 9.46 / 7.99 |
| Same, u'v' saturation against `pre`, today / `hue` | **0.70 / 0.99** | 0.96 / 0.98 |
| Coloured above-white against their rim (Oklab), `pre` / today / `hue` | 11.2 / 12.4 / 11.3 | **2.6 / 7.7 / 6.4** |
| Light `hue` / today, p5 / p50; dimmer than 0.8 | 0.88 / 0.97; 1.7 % | 0.95 / 0.98; 0 % |
| Pixels at the peak code, today / `hue` | 98 / 77 | 0 / 0 |
| Coloured pixels whitened, today / `hue` | 1.9 / 0.3 % | 0 / 0 |
| Hue steps, first stop, `pre` / today / `hue` | 14.4 / 15.5 / 15.5 | 0.00 / 0.01 / 0.00 |
| Open ground made non-black | 0 | (no keyed ground) |

- **Green-gold scarab: the cleanest gain of all six pictures.** Its broad gold highlights keep their
  saturation (0.70 of the developed colour's today, 0.99 with `hue`) at a small cost in light (median
  0.97), with fewer pixels at the peak and no added grain. The lane's pair 5 shows it.
- **Harlequin: little gain, and a limit of the form.** Its highlights all lie within the first stop,
  where `hue` still blends from the look's ratios at white, so it keeps most of today's turn (8.0
  against 9.5 degrees). Against their rim the highlights sit at 2.6 degrees in `pre` and 6.4 to 7.7 in
  both arms: the look's own turn at white, which `hue` keeps for continuity, is the error here. No cost
  either. A form that should fix such highlights would have to change the look at white, which is
  under-white territory and outside this switch.
- Lycorma has only 214 above-white pixels (my dump, `product_changed_under_white` 0). Its unset
  export was made (`a960f6b9...`); the `hue` export was withdrawn from the queue to save the other
  lanes' turns, so lycorma is not measured.

## 5. `hue-lum`, and a form between (task 5)

**`hue-lum` as built: unusable, though its idea is the better trade.** On the dragonfly it keeps the
gain (cores 0.58 degrees Oklab, 0.47 u'v'), keeps today's light (p5 0.989, intensity p5 -0.7 x720),
whitens fewer cores than `hue` (16.6 % against 21.1 %, today 13.7 %) and puts fewer pixels at the
peak (24 929 against 28 029). But its luminance target is today's, and today passes a negative
channel linearly, so for strongly out-of-gamut colours today's luminance can be near zero or fall as
exposure rises. There `hue-lum` scales the colour toward black, and where today's luminance reaches
0 it jumps back to `hue`'s value (`tables/huelum-vs-today.txt`, uncoded, the lane's dumps):

| Above-white pixels at under a quarter of today's light | dragonfly | butterfly | green scarab | glitter weevil |
| --- | --- | --- | --- | --- |
| `hue` | 0 (least 0.51) | 0 (0.57) | 0 (0.54) | 0 (0.55) |
| `hue-lum` | 81 (least 0.001) | 83 (0.003) | 37 (0.002) | 13 (0.007) |

These are dark specks in dim, deep blue or cyan highlights (dragonfly: today 21 nits, `hue-lum`
2.5 nits at the median), with a fall in exposure order on 0.1 to 1.75 % of sampled colours. Few
pixels, but a form that can put a black speck in a highlight is not fit to offer. The lane's pair 8
window holds 4 of them; the worst window is the butterfly's (3712, 3264), 27 specks
(`tables/huelum-hole-windows.txt`; evidence crop in `pairs/`).

**A form between, not built (numpy only, `tables/huelum-clamped.txt`, ARGUED for the product):**
`hue`'s colour scaled to the luminance of today's light **with negative channels clamped to 0**, and
never below `hue`'s own luminance (k = max(1, Y(max(today, 0)) / Y(max(hue, 0)))). On the four
pictures' above-white pixels: no fall in order on 8 000 ramped colours, no speck (light against today
at least 0.986 at the thousandth percentile), light today's at the median (p95 1.01 to 1.31: brighter
than today only where today's negative channel had darkened the colour). Its cost is the one
`hue-lum` already has: the largest channel rises (dragonfly p50 1.13, p95 1.47), so it must be
measured through the peak's gamut map before anyone trusts it there. A smoother hand-over at white
(`r2`, section 3) can be combined with it; on the weevil it trades a little gain (coloured turn p50
6.5 degrees against 1.75 for `hue`) for fewer steps (16.1 % against 16.9 %), so I would not add it
unless the owner sees the weevil's grain. Of the measured costs, this form removes the dimming and the
specks and leaves the whitening at the peak, which a change to the peak's map would address.

## 6. The engine side (task 6)

- `cargo test --locked -p strehl-edit --no-fail-fast` (`scripts/tests.ps1`, own target folder,
  "Compiling strehl-edit" seen): switch unset, exit 0, every binary passed; `hue`, exit 101, only
  `export-freeze` fails (`placed-neutral-Srgb-Avif-true changed bytes`, the frozen HDR hashes); the
  relief race did not fire. VERIFIED.
- Developed pixel, preview and export agree: the lane's `tests/hdr-shoulder-hue.rs` passed in my run
  with the switch on (four readers bit for bit, the HDR view's float texture included); my decoded
  export equals `developed_sample`'s light to the codec (section 1). The desktop itself was not
  started (UNVERIFIED on screen).
- A default change would move exactly the six frozen HDR hashes of the `placed` fixture (unset 0 of
  86, on 6 of 86), every HDR and Web export of a picture with pixels over white, the desktop's HDR
  view, and the adaptive analysis that reads `developed_pixel` (not measured, as the lane said).

## 7. The pairs (task 7)

**Are the pairs fair?** (`scripts/pairs.py`, `tables/pairs.txt`, `tables/crop-vs-full.txt`.)
- Both sides of every pair carry the same `colr` (nclx), `av1C` and `pixi`: same encoder settings,
  same colorimetry. Outside the above-white pixels the two sides differ by at most 6 to 8 codes (two
  separate encodes); inside by a median of 8 to 53 codes. Each crop equals the same window of the
  full-size export to within 7 codes (mean 0.47 to 1.09, not the lane's 0.25; immaterial).
- **One display-side difference:** the `clli` box (MaxCLL, MaxFALL) differs between the sides of six
  of the eight pairs (for example butterfly (0, 1344) 810 against 824 nits, weevil 541 against 532).
  A viewer that tone-maps by MaxCLL on a display under those levels would map the two sides slightly
  differently, under white too. The difference is 1 to 2 %: not misleading, but the owner should view
  them on a display that reaches 1000 nits or in a viewer that ignores `clli`.
- **Window choice is honest.** My own ranking puts the lane's cost windows at or next to the worst:
  the dragonfly's most-whitened and most-darkened window is (8960, 1536), beside pair 2 (9024, 1536);
  the butterfly's most-darkened is (0, 1408), beside pair 7; the weevil's (5056, 3136), beside pair 6.
  The one place the lane did not show is the dragonfly's dimmest window by median, (5376, 2176), 0.756
  of today's light: my pair (below).
- **Pair 8 misleads by omission:** it shows `hue-lum` as the no-dimming option, but its window holds
  4 of the dark specks of section 5 and the form is not fit to offer. Leave it out.

**Show these, on the HDR display, side by side at 100 %:**
1. Pair 1, dragonfly (5952, 2496): the gain, with its whiter cores.
2. Pair 2, dragonfly (9024, 1536): the worst whitening and dimming.
3. Pair 7, butterfly (0, 1344): the worst dimming on another picture (median 0.80).
4. Pair 3, green scarab (5760, 3072): the flecks today hides.
Optionally mine, dragonfly (5376, 2176) (`pairs/`, set A): the place where `hue` costs most light for
least change of colour: median 0.76 of today's light, the dimmest twentieth 0.64, while the hue moves
from 3.5 to 0.6 degrees. Set B (butterfly (3712, 3264), with `hue-lum`) is evidence for section 5,
not for the owner.

Tell the owner plainly that `hue` changes two things at once: the hue and, on a fifth of the
dragonfly's highlights, a fifth or more of the light. A preference for today could be a preference
for the light, not the hue; only a form at today's light (section 5) separates the two.

## 8. Not checked

- Anything on an HDR display. Every visibility statement is UNVERIFIED.
- Whether `pre`'s glint hue, the rim's or today's is the specimen's colour.
- The orange flecks' origin (real cuticle colour, or sampling or registration at sharp ridges).
- The `r2` and clamped-target forms of section 5 through the product, the peak's gamut map and the
  codec: numpy only, before the map.
- Lycorma with the switch on (withdrawn from the queue); `hue-lum` on any picture but the dragonfly
  and one butterfly window; the gain-map file ("Both in one file").
- No timings (none allowed). CPU fold: not relevant (no fold change).

## Files

- `qf-huekeep/scripts/`: `col.py` (colour), `rev.py` (whole-frame measures), `windows.py` (window
  ranking), `pairs.py` (pair container check), `forms.py`, `r2check.py`, `order.py` (forms in numpy),
  `exports.py`, `build.ps1`, `dump.ps1`, `tests.ps1`, `freeze.ps1`.
- `qf-huekeep/tables/`: every output cited.
- `qf-huekeep/pairs/`: sets A and B with `captions.txt`.
- Kept in scratch until the root's word: `C:\strehl-scratch\impl\qf-review-huekeep\` (exports,
  dumps of lycorma and harlequin, target folders, binaries).

## Round 2: `hue-light` (lane head `735ad8adc`, code `48fa3c21e`)

Checked on the root's message of 2026-12-20, about 04:30 to about 04:43, the owner away (`idle_s` over
11 000, `wow=0`). My branch merged the lane's head (`e76a36a96`) and I built it again
(`scripts/build.ps1 r2`, "Compiling strehl-edit" twice, exit 0 and 0). The form is the one this
review described: the two-stop hand-over from today's own ratios (`r2`) at the clamped light target,
`k = max(1, Y(max(today, 0)) / Y(max(base, 0)))`.

**Reproduction (MEASURED, `tables/exports-ledger.tsv`).** Switch unset, dragonfly HDR:
`659f576c74716a2c`, today's bytes. `hue-light`, dragonfly HDR: `2686a08a25ad9167` against the lane's
`2686a08a25ad9167` (equal, byte for byte). The lane's SDR, P3 and sRGB files with the switch on equal its base
files by its ledger (not re-run by me).

**My measures on the lane's decoded files** (`scripts/rev.py`, `tables/r2-rev-*.txt`,
`tables/r2-specks.txt`; median |turn| against `pre`, u'v', today / `hue` / `hue-light`):

| | dragonfly | green scarab | glitter weevil | butterfly | green-gold scarab |
| --- | --- | --- | --- | --- | --- |
| Cores | 12.8 / 0.50 / 0.53 | 12.8 / 0.21 / 0.37 | 10.7 / 0.30 / 0.85 | 13.3 / 0.20 / 0.27 | 11.1 / 0.30 / 0.31 |
| Glints from 1 to 2 times white | 14.6 / 0.38 / 1.34 | 9.9 / 0.31 / 4.19 | 11.7 / 0.49 / 3.06 | 11.5 / 0.34 / 4.34 | 10.6 / 0.31 / 1.69 |
| All coloured above-white | 10.7 / 0.73 / 2.78 | 3.9 / 0.61 / 1.40 | 9.5 / 1.84 / 6.43 | 6.6 / 0.45 / 2.28 | 3.0 / 0.63 / 1.13 |
| Cores against their rim (Oklab), `pre` / today / `hue-light` | 11.5 / 22.3 / 11.7 | 10.5 / 20.1 / 10.8 | 15.6 / 11.2 / 15.1 | 11.9 / 21.0 / 12.3 | 33.0 / 42.2 / 33.5 (115 px) |
| Light against today, above-white p5 / p50 / p95 | 0.99 / 1.00 / **1.28** | 0.99 / 1.00 / 1.02 | 0.99 / 1.00 / 1.02 | 0.99 / 1.00 / 1.02 | 0.99 / 1.00 / 1.01 |
| Cores' light against today, p50 / p95 | **1.14 / 1.49** | 1.03 / 1.09 | 1.02 / 1.06 | 1.02 / 1.11 | 1.02 / 1.21 |
| Pixels at the peak code, today / `hue` / `hue-light` | 19 971 / 28 029 / **36 820** | 91 / 120 / 147 | 0 / 0 / 5 | 1 736 / 1 747 / 2 186 | 98 / 77 / 374 |
| Cores whitened, today / `hue` / `hue-light` | 13.7 / 21.1 / **26.1 %** | 0 / 0 / 0 | 0 / 0 / 0 | 1.7 / 1.9 / 2.0 % | 0 / 0 / 0 |

- The lane's numbers reproduce. No speck: no above-white pixel under 0.91 of today's light on any
  picture. Order: no fall on 2 000 ramped colours of four pictures (`tables/h10-order.txt`). Open
  ground stays black on the three keyed pictures.
- **"At today's light" is not true of the dragonfly's glints.** The clamp sets the target from today's
  light without its negative red, which today subtracts; so the cores come out brighter than today:
  median 1.14, p95 1.49, and 23 852 above-white pixels over 1.25 times today's light (p99.9 2.55).
  On the other four pictures this stays under about 1.2 at the p95 of cores.
- **The "share of the gain kept" figure** (70 to 83 %, weevil 40 %) is right for the pixel set it uses,
  all coloured above-white pixels against `pre` (mine: 79, 76, 40, 70 % on dragonfly, green scarab,
  weevil, butterfly). It depends on the set: on cores 95 to 100 %, on glints from 1 to 2 times white 60
  (green scarab) to 93 % (dragonfly). Against the rim instead of `pre` it is 74 to 77 % on the
  dragonfly and butterfly; on the green scarab and the weevil there is no gain to share against the rim
  (today is nearer the rim), but `hue-light` is nearer to it than `hue` on the weevil (17.6 against
  20.4 degrees over coloured pixels; today 15.5).

**H10, the whitening (MEASURED in numpy before the peak's map, `scripts/h10.py`, `tables/h10.txt`,
`tables/r2-cap-windows.txt`).** On the dragonfly, of the 11 788 above-white pixels `hue-light` sends
over the peak that today keeps under it, 11 711 come from the light target `k` and 77 from the
hand-over. So the cause is the clamp lifting light into the peak's gamut map, which whitens. It
is visible in the pair if anywhere: pair 2's window (9024, 1536) goes from 15.0 % of highlight pixels
over the peak today to 22.3 % (1 469 pixels newly whitened, in the large glint's centre); the worst
window, (8960, 1536), is beside it. Visibility on the display: UNVERIFIED.

**A form that keeps the gain without pushing more to the peak (numpy only, not built):** cap `k` so
the largest Rec.2020 channel never exceeds the larger of the peak and today's own largest channel
(and keep `k` at 1 or more where that allows). On the dragonfly it puts exactly today's pixels over
the peak (33 870 against today's 33 873; built form 45 658), pushes none of the 58 844 cores that
today keeps under the peak over it (built form 10 205), keeps the cores' turn at 0.00 and the glints'
at 1.29 degrees, has light p5 / p50 / p95 1.00 / 1.00 / 1.22, and no fall in order on 8 000 ramped
colours. Butterfly and green scarab: the same (over the peak 1 947 and 131, today's 1 948 and 131).
Pair windows: 14.7 and 15.0 % over the peak, today's values. It cannot whiten fewer cores than today,
since it leaves today's own over-peak cores as they are. The gain is clear, so this one build is
worth making before the owner sees `hue-light`.

**The pairs' fairness.** The two sides of each pair share `colr`, `av1C` and `pixi`, but the `clli`
box differs on pairs 3 (MaxCLL 810 against 1000) and 5 (940 against 1000), and MaxFALL on pairs 1 and
2 (67 against 74; 40 against 45). Static light levels are hints that a display or player may use to
choose its tone mapping when the content exceeds the panel: HDR10 televisions and several video
players do; whether the owner's viewer and display do is UNVERIFIED (I did not test any). On a panel
that shows 1000 nits without mapping they change nothing. To make the curve the only difference,
write the pairs so that both files carry the same `clli`: either patch the four payload bytes of each
file's `clli` to the same values (the larger MaxCLL and MaxFALL of the two; same box length, no
re-encode, then decode both to confirm the pixels are unchanged), or encode the two windows side by
side in one file. The lane's caption that states the display needed is honest but leaves the fairness
to the viewer.

**Pairs to show** (after the cap is built and the pairs rewritten): 1 dragonfly (5952, 2496), the gain;
2 dragonfly (9024, 1536), the cost (whiter glint centres, and brighter cores); 4 green scarab
(5760, 3072), the flecks; 3 butterfly (0, 1344), where the hand-over leaves 4 to 5 degrees of
today's turn; and a new green-gold scarab pair at (4800, 4224), the cleanest gain (coloured highlights
at 0.96 of the developed colour's saturation against 0.70 today). Pair 5 (5376, 2176) shows little.

**Verdict, round 2.** `hue-light` is nearer to a default than `hue`: no dimming, no specks, monotone,
smooth at white, every under-white pixel and every SDR file unchanged. As built it is fit to show the
owner as a comparison only with pair 2 as the stated cost and with the captions corrected ("same
light" is not true of the dragonfly's cores, which are brighter). It is better to build the peak cap
first, which removes H10's excess in numpy at no cost to the hue, and to rewrite the pairs with equal
`clli`. Not verified: anything on a display, the cap through the product and the codec, the owner's
viewer's use of `clli`, and lycorma.

Files: `scripts/h10.py`, `tables/r2-rev-*.txt`, `tables/r2-specks.txt`, `tables/h10.txt`,
`tables/h10-order.txt`, `tables/r2-cap-windows.txt`, `tables/r2-windows-dragonfly.txt`.

## Round 3: the capped `hue-light` and its pairs

This round covers lane head `2321cb535` (code `0e4a76139`) and `365cef71e`, which adds a record only:
it checks the signed light target in numpy and does not build it. I ran no build and no export this
round. Every measure below reads the lane's files: `owner-pairs-r3/`, and its full HDR exports
`exports/unset-h4/` and `exports/hue-light/` with dump `r3-dragonfly`.

**The code.** `k` becomes `min(k, max(peak, top2020(today)) / top2020(base))`, with `peak` read from
the recipe (1000 / 203). This is the cap I described in round 2 without its floor at 1, so `k` can
fall under 1 at the cap. The lane reports this as 0.02 % of the dragonfly's above-white pixels under
0.8 of today's light, with no specks. Unset, the developed value is unchanged.

**Pair fairness (MEASURED, `scripts/boxes3.py`, `scripts/exif3.py`, `tables/r3-boxes.txt`,
`tables/r3-exif.txt`).**
- *Form B.* Each file differs from the product's crop export in at most one byte, the `clli` patch.
  The two sides of each pair carry identical `clli`, `colr` (nclx 9/16/9, full range), `pixi` (10
  bit, three channels), `ispe`, `av1C` (profile 1, 4:4:4) and Exif items (38 bytes, software
  "Strehl"). Their AV1 sequence headers are also identical. Neither side has an `mdcv` box. Only
  the AV1 data and the `iloc` offsets differ. Encoder speed and quality are not recorded in the
  file. The two sides share the head's export path, which the lane shows by byte equality of each
  side's payload.
- *Form A.* One file with one `clli`, `colr`, `pixi` and `av1C`, the same as form B's, and no Exif.
  "Each side is the product's crop byte for byte" holds for the single-side encodes the test also
  writes, not for the form-A file itself. Form A is one joint encode. Its halves decode within 7
  codes of the form-B files, with mean differences of 0.16 to 0.43 codes. The differences are
  nearly symmetric: the right half's error is 0.03 to 0.10 codes larger. One AV1 tile boundary
  falls inside the right half, because rav1e's two tile columns split 776 px unevenly. At quality
  100 neither difference matters. The gap decodes to 0.
- The pairs are fair in both forms. Show form A first: one file means one label, so a viewer cannot
  tone-map the two sides differently. Form B is for flipping.

**H10 untangled (MEASURED on the decoded product files; the over-peak count uses my numpy copy of
the built form; `scripts/h10r3.py`, `scripts/h10r3b.py`, `tables/r3-h10.txt`,
`tables/r3-h10-cores.txt`).** Dragonfly figures:

| What is counted | today | capped `hue-light` |
| --- | --- | --- |
| A Rec.2020 channel over 1000 nits before the peak's map, the pixels the map acts on | 33 873 | **33 870** |
| Held exactly at the cap: hue kept, not mapped | none | 11 802 |
| Largest channel decoding at the peak code (769) | 19 971 | 35 100 |
| Cores with Oklab C/L under half of `pre`'s ("whitened") | 13.7 % | 21.0 % (`hue` 21.1 %) |

- **The over-peak count.** The cap did what my numpy promised, through the product: 33 870
  against 33 873, no pixel pushed over that today keeps under, and the cores' turn at 0.00 degrees.
- **The peak-code count measures pixels that reach the panel's maximum, not whitening.** Of the
  17 191 extra pixels:
  - 10 193 are over the peak in both arms, where today's map lands just under the code (median 19
    codes);
  - 6 481 are held at the cap with their hue kept: the largest channel sits at 1000 nits where
    today's is at a median of 842 (p5 588);
  - 517 are neither.

  This count matters on a panel that cannot show 1000 nits and must tone-map. On a 1000-nit panel
  it is a small flattening of the top channel in the brightest glints.
- **The whitened-cores share is the cost the eye sees, and it does not come from the cap or the
  light target.** Of the 18 748 whitened cores, 18 497 are over the peak before the map, as are
  11 908 of today's 12 240. Over the peak (30 308 cores, a third of the cores), the map turns the
  developed colour paler than it turns today's colour, which is turned and over-saturated:
  - median C/L against `pre`'s: today 0.73, `hue-light` 0.33, `hue` 0.33;
  - near grey (under 0.1): 23 % against 35 %.

  Under the peak, today over-saturates the cores (C/L 1.22 of `pre`'s), while `hue-light` keeps
  `pre`'s (1.00).

  So in a flip, the brightest third of the dragonfly's cores look paler and a little brighter (light
  median 1.09, p95 1.37 of today's) than today's. Everywhere else they look truer and slightly less
  saturated than today's over-saturated cyan. This belongs to the peak's map: it blends toward grey,
  as section 3 of the lane's record says, and `hue` pays the same price. I said in round 2 that the
  cap cannot whiten fewer cores than today. I did not foresee that it whitens more. It does, at the
  same rate as `hue`.
- **The cores are brighter.** The lane's median 1.10, p95 1.34 and 10 052 pixels over 1.25 times
  stand. I did not re-derive them this round.

**The signed target (round 4, read only).** The lane's falls are real but small: the median
largest drop is 0.00 to 0.03 % and the largest single drop 1.4 % (dragonfly cyan), at 3 to 19
times white. Refusing the signed target on order is strict but right while a monotone form exists.
A 1.4 % drop at seven times white is very unlikely to be visible. That is ARGUED, not measured.

**Verdict, round 3.** The build and pairs are fit to show the owner. Use form A first and form B for
flipping, with the costs stated:
- the brightest glint cores are paler than today's;
- the dragonfly's cores are about a tenth brighter than today's.

The captions for pairs 1 and 2 understate the paleness. In those windows the whitened shares are
8.5 against 6.7 % and 6.9 against 3.7 %. Not verified: anything on a display, whether the paler
bright cores are visible, the owner's viewer's use of `clli`, lycorma, and the other four pictures'
peak-code split.

Files: `scripts/boxes3.py`, `scripts/exif3.py`, `scripts/h10r3.py`, `scripts/h10r3b.py`,
`tables/r3-boxes.txt`, `tables/r3-exif.txt`, `tables/r3-h10.txt`, `tables/r3-h10-cores.txt`.
