# Frontier 2026-12-10, rendering lane: from the linear master to the picture

Ledger row `frontier-rendering-2026-12-10`. Status: **in progress** (author-run; no independent review).
Scripts in [rendering/](rendering/), results in `rendering/results/`, crops in
`C:\strehl-scratch\frontier\shared\rendering\` (native px unless the name says `overview-box6`, one
display transform per strip, variants left to right as named in the file).

## Question

With the same master, what rendering would make the developed picture look a level better? The audit's
finish lane measured defects; this lane asks what the best rendering of a glinting insect on a black
ground is, as tone reproduction and colour science, with prototypes on real masters.

## Material and identities

- Masters: the census lane's current-build renders (engine 3fa3a84c3, desktop settings), copied before it
  deleted them: butterfly f/8 `stack-1796648455445-2293` (baseline black 0.000238, white 1.845, contrast
  0.55, shoulder 0.8) and green scarab `stack-1796268703331-23913` (black -0.000114, white 1.315, contrast
  0.55, shoulder 0.8), 9504 x 6336 float, linear BT.709. The product's key-off and key-on exports of each
  (the census lane's `ground-key-review` example) give the product's default view and its ground key.
- **Python twin of the product's SDR path** (`rendering/rl.py`: placement with its toe, shoulder on the
  largest channel, gamut knee with the picture's lattice limit, grey blend, sRGB code, per-channel display
  contrast), VERIFIED against the product's key-off export on every sample of both masters: largest
  difference 1 code of 65535.
- The owner's own recipes (`C:\Users\chris\Pictures\Strehl\...\result.strehl-edits.json`, read only) and
  presets: every recipe carries the Adaptive treatment at its "signature" parameters, contrast +5 to +20,
  highlights +30, vibrance +5 to +50; the exports are HDR AVIF (Rec.2020, PQ), full size and 2546 px with
  Mitchell and the default output sharpening. Developed with the product (`strehl develop --recipe`) on
  the current masters for the "owner's view" below.

## 1. What the default rendering does to these subjects (MEASURED)

Subject = key matte over 0.5; "placed" = after the baseline placement, 1 = display white.

| | butterfly | green scarab |
| --- | --- | --- |
| subject median, placed luminance | 0.033 | 0.016 (box-6), 0.0076 native |
| 95th / 99th / 99.9th percentile | 0.24 / 0.67 / 1.9 | 0.37 / 1.28 / 3.4 |
| largest sample | 27.6 | 34.0 |
| subject samples over white | 1.1 % | 2.0 % |

The engine places white near the 99th percentile of the subject. On the scarab that percentile is the
field of granule glints, so the cuticle between them, the legs and the head sit six to seven stops under
white: median display code about 0.10 after the contrast curve, in the curve's toe (slope 0.45). The
owner's recipe (Adaptive signature) moves this little: the developed picture is the same dark beetle
(`scarab-default-overview-box6.png`, `scarab-owner-recipe-overview-box6.png`).

Three separate mechanisms flatten the dark body, each measured below:
1. **Placement**: the body is exposed for the glints (the largest effect).
2. **The ground's light is not subtracted.** The keyed-out ground reads (R, G, B) 0.00028, 0.00056,
   0.00119 master units on the scarab and 0.00041, 0.00061, 0.00062 on the butterfly: a bluish pedestal
   the key hides on the ground but which stays under the subject and inside the key's margin. On a body at
   0.004 to 0.02 it is 5 to 25 % of the light.
3. **The placement toe** (`soft = (y + sqrt(y^2 + 0.004^2)) / 2`) halves contrast near black: on the
   scarab's dark zone (56 % of the subject) the fine band of log luminance keeps 0.47 of its contrast
   through placement plus pedestal, against the de-veiled master.
