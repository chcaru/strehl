# gs4 lane: GS4, the faint grey discs (2026-12-07)

Owner, 2026-12-07 (3.4): "[GS4, the faint grey discs] if it's worth it and gives an image quality
improvement, yes."

GS4 is the specular plan's veil subtraction (`docs/proposals/2026-12-specular-subject-quality-plan.md`,
section 4, GS4): with depth and the glints' in-focus images known, predict the light each plane
receives from glints focused elsewhere and subtract it before the merge. Its own first step: measure
the veil in the surface plane between beads against the through-focus minimum there; under 10 % of
the body level, stop.

**Verdict: the gate fails on both subjects (and on the f/8 butterfly). Nothing was built.** The veil
from glints focused elsewhere, at the surface plane between beads, is a few per cent of the body:
the plan's measure reads medians of 1.1-4.6 %, at the level of its own noise (0.5-2.8 %), on the
darkest quads 0.2-3.3 %; the gaps' floor 0.1-1.8 %; and GS4's own model of the veil predicts a
median of 0-2.4 %. Each measure was shown to read a planted veil of 30 %.

The faint grey discs the owner sees are real at 1:1, but they are not that veil. They are in the
single frame at the glint's own focus (6-12 px from the glint, 0.4-0.85 of the body level on the
scarab), they keep their size through focus (a defocused disc grows), and widening GS3's ring from 4
to 6 or 8 plane px does not change them. GS4 would not remove them (section 3).

Captures (read only): green scarab `D:\StrehlCaptures\stack-1796268703331-23913` (S1, f/5.6,
182 planes, 2.5 s with 1/30 s); butterfly f/5.6 `D:\StrehlCaptures\stack-1796590004308-2293` (S2, 99
planes, 0.5 s with 1/20 and 1/200 s); butterfly f/8 `D:\StrehlCaptures\stack-1796648455445-2293`
(S3, 99 planes, 1 s with 1/10 and 1/100 s). Renders: [gs4/render.py](gs4/render.py) (the GS3 lane's
harness: every `STREHL_*` cleared, `STREHL_PIXEL_SHIFT=remosaic`, private `STREHL_CACHE_DIR`, 32
workers), CLI built from `origin/main` `cfd53382c` (GS3 on by default). Every command in order:
[gs4/run.sh](gs4/run.sh). Numbers: [gs4/results/](gs4/results/).

## 1. The measurement

[gs4/crop-cube.py](gs4/crop-cube.py) cuts member 1 of every plane and tier at fixed regions (512
master px; 8 on the scarab, 6 on each butterfly, chosen on the render: pronotum, elytra, margin,
the elytra's lower edge, apex, wing glints, a black wing spot, abdomen). The engine's own warp sidecar
carries each region into each frame. [gs4/veil-gate.py](gs4/veil-gate.py) resamples every frame's
quad luma (four raw sites over black, 2 master px a quad) onto one grid, so a quad follows one scene
point through focus. The surface plane is the argmax of the long frames' fine-band texture energy
per 32-quad tile. The body level is the tile's median at that plane. Between beads means: no glint
(scaled short frame over 3 x the body) within 3 quads, never clipped, under 1.5 x the body, in a
tile with a texture in focus.

- **The plan's measure.** V = R(s) - min_k R(k), with R the 3-plane running mean of the long
  frames, over the body. Noise lowers the minimum, so V reads high. The noise of R, from second
  differences far from focus, is reported beside it.
- **The darkest quads.** A quad brighter than its neighbours reads its own defocus as V: its
  minimum lies off focus, where it averages with darker neighbours. That is texture, not veil.
  The quads under 0.7 x the body are the clean reading.
- **The gaps' floor.** VF: the same difference on the darkest 3 x 3-quad mean within a 9 x 9
  box. A veil is a smooth pedestal and raises the floor; texture does not.
- **GS4's own model** ([gs4/veil-model.py](gs4/veil-model.py)). Every glint is found once, at its
  own focus, in the short frames scaled by the exposure ratio measured here. Its energy is spread
  over a disc of radius c |k - focus|; c is the measured growth, 0.63 px a plane on the scarab and
  0.64 on the butterfly (glints lane), and 0.45 at f/8 (DERIVED from N, not measured). The model
  sums those discs at each quad's surface plane from glints focused more than 3 planes away. This is
  the light GS4 would subtract. Evaluated 16 quads inside the region, so discs of up to 50 planes
  from outside are counted.

### Controls that can fail

Glints of known energy were planted into every frame at 15, 30 and 45 planes from their tile's
surface, 16 per offset and region, each giving a disc of 30 % of the body at the surface plane.

- **The plan's measure fails as it should at 15 planes.** It reads 22-33 % on the planted quads,
  against 1-17 % on the same quads unplanted.
- **It is blind to slow veils.** At 30-45 planes it reads only 7-27 %, and the gap floor 2-14 %.
  A glint focused far away has a disc that barely changes within a few planes of the surface, and
  the minimum is taken there.
- **The model covers that case.** It finds the planted glints (8-16 of 16) and predicts 22-53 %
  (mostly 26-34 %) on their discs at every offset, on all 20 regions.

So the plan's measure alone could not have ended GS4 for far-focused glints; the model can.
Tables of every control: `results/s?-gate.json` (`control_plant`) and `results/s?-model.json`.

## 2. Results (MEASURED, all values per cent of the body level)

Green scarab (S1, exposure ratio measured 78.9-80.3):

| Region | Body (DN) | Quads | Noise of R | Plan's measure: median / p90 / > 10 % | Darkest quads (< 0.5 / 0.5-0.7 x body), median | Gap floor: median / p90 | GS4 model: median / p90 / > 10 % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| pron-a | 99 | 12,438 | 2.8 | 2.6 / 17.1 / 17.8 | 1.0 / 1.8 | 0.8 / 4.1 | 0.0 / 2.1 / 0.1 |
| pron-b | 39 | 6,893 | 2.2 | 4.5 / 28.4 / 29.0 | 3.3 / 2.2 | 1.6 / 7.8 | 2.3 / 8.3 / 6.9 |
| pron-c | 47 | 7,442 | 2.7 | 4.6 / 29.1 / 29.6 | 1.8 / 2.6 | 1.8 / 16.9 | 2.4 / 10.2 / 10.3 |
| elytra-a | 627 | 16,811 | 1.1 | 1.4 / 19.8 / 18.5 | 0.5 / 3.0 | 0.2 / 1.4 | 0.0 / 0.0 / 0.0 |
| elytra-b | 261 | 25,656 | 1.8 | 1.5 / 17.4 / 16.9 | 0.7 / 1.8 | 0.3 / 1.9 | 0.0 / 0.0 / 0.0 |
| margin | 261 | 23,531 | 2.0 | 1.4 / 15.8 / 15.7 | 0.6 / 1.3 | 0.2 / 1.6 | 0.0 / 0.0 / 0.0 |
| edge | 70 | 22,257 | 2.8 | 3.3 / 20.2 / 23.4 | 2.1 / 2.3 | 0.9 / 9.6 | 0.2 / 3.0 / 0.9 |
| apex | 73 | 23,500 | 1.6 | 2.8 / 25.0 / 24.1 | 1.4 / 1.5 | 0.6 / 2.5 | 0.0 / 1.3 / 0.7 |

Butterfly f/5.6 (S2, the 1/200 s rung, ratio measured 100.1-101.1):

| Region | Body (DN) | Quads | Noise of R | Plan's measure: median / p90 / > 10 % | Darkest quads, median | Gap floor: median / p90 | GS4 model: median / p90 / > 10 % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| wing-a | 735 | 31,040 | 0.8 | 3.5 / 29.2 / 31.2 | 0.7 / 1.8 | 0.5 / 4.4 | 0 / 0 / 0 |
| wing-b | 485 | 25,253 | 1.0 | 1.9 / 22.7 / 22.4 | 0.5 / 1.3 | 0.2 / 1.6 | 0 / 0 / 0 |
| wing-c | 443 | 35,880 | 1.0 | 3.3 / 31.0 / 31.7 | 0.6 / 1.4 | 0.4 / 3.9 | 0 / 0 / 0 |
| dark-spot | 226 | 27,575 | 1.1 | 2.0 / 21.6 / 20.4 | 0.5 / 1.0 | 0.3 / 1.5 | 0 / 0 / 0 |
| abdomen | 745 | 31,621 | 0.5 | 1.9 / 37.6 / 28.6 | 0.5 / 1.3 | 0.3 / 1.9 | 0 / 0 / 0 |
| upper-wing | 817 | 27,648 | 0.5 | 1.7 / 21.0 / 19.4 | 0.6 / 0.8 | 0.5 / 2.1 | 0 / 0 / 0 |

Butterfly f/8 (S3, the 1/100 s rung, ratio 100.0-101.1): plan's measure medians 1.1-2.9 %, darkest
quads 0.2-1.4 %, gap floor medians 0.1-0.4 % (p90 at most 3.3 %), the model 0 everywhere
(`results/s3-*.json`).

Reading the tails. The plan's measure has p90s of 16-38 %, and 16-32 % of quads read over 10 %.
That tail is texture, not veil: by the quad's own darkness, the quads at 1.0-1.5 x the body read
medians of 14-34 %, those at 0.7-1.0 read 1-9 %, and the darkest read 0.2-3.3 % (all regions, all
three captures). A veil would show in the dark gaps first, where the floor measure looks, and the
floor's medians are 0.1-1.8 %. The only regions where the model predicts a share of quads over
10 % are pron-b and pron-c, at 7 and 10 %. Those are the pronotum's sloping sides, where the
glints' focus is a median of 23 planes from the tile's texture focus. There the tile's surface
plane is itself uncertain, and the gap floor's median is 1.6-1.8 %.

**Verdict (MEASURED, on the stated regions):** the veil is under 10 % of the body level on the
scarab and on the butterfly at f/5.6 and f/8. The plan's rule applies: GS4's veil subtraction
stops here. Nothing was built; no switch, no timing, no default, no byte-freeze change.

A trap found on the way, for whoever returns to GS4: a first disc model fed by every local maximum
of the short frames predicted veils with medians of 8-310 % of the body, which the profiles do not
show. It counted noise maxima (19,094 "glints" in one region) and every glint's broad through-focus
peak.
veil-model.py finds each glint once at its own focus, at 10 x the short frame's noise and compact,
and the plants show it then reads a veil correctly.

## 3. The grey discs the owner sees

**Visible at 1:1, normal display transform.** Crops of the delivered sRGB `result.tiff`, unscaled,
GS3 on (the default) beside GS3 off, in `C:\strehl-scratch\day\shared\gs4\`:

- `scarab-pronotum-x7350-y3050-200px-result.png`
- `scarab-pronotum-x7300-y2900-400px-result.png`
- `scarab-elytra-x4600-y2700-400px-result.png`
- `butterfly-wing-x5700-y2500-200px-result.png`

On the pronotum the default shows compact points. Around the brightest of them is a faint olive
disc of about 12-16 px across, much fainter than GS3-off's rimmed discs. It is visible on close
inspection at 1:1 (VERIFIED by inspection). On the elytra and the butterfly no disc stands out.

**They are in the single frame at the glint's own focus.** Measured by
[gs4/disc-origin.py](gs4/disc-origin.py) and [gs4/halo.py](gs4/halo.py). The glints are found once
at their own focus, in focus at their surface, with no other glint within 16 px. The disc is the
annulus 6-12 px from the glint, above the gaps' floor, over the body. The long frame is taken at
the glint's own focus (its core clips; the annulus is unclipped).

| Region | Glints | Single frame at own focus | Render, GS3 on (default) | Render / frame: by body, by the glint's core energy | GS3 ring 6 / 8 plane px: render / frame by body |
| --- | --- | --- | --- | --- | --- |
| scarab pron-a | 100 | 0.85 | 1.20 | 1.39, 1.37 | 1.41 / 1.40 |
| scarab pron-b | 21 | 0.39 | 0.72 | 1.69, 1.63 | 1.61 / 1.62 |
| scarab elytra-a | 24 | 0.70 | 0.94 | 1.06, 1.41 | 1.07 / 1.06 |
| scarab apex | 6 | 1.03 | 1.72 | 1.45, 3.37 | |
| butterfly wing-a | 26 | 0.58 | 0.63 | 1.13, 0.98 | |
| butterfly wing-b / wing-c / dark-spot | 16 / 13 / 21 | 1.11 / 1.09 / 1.06 | 1.38 / 1.30 / 0.99 | 1.14 / 1.25 / 1.04 by body | |

What this shows:

- **The disc is in the single frame at the glint's own focus.** On the pronotum it is 0.85 of the
  body (MEASURED). The light is there in focus, so it does not come from glints focused elsewhere.
- **It does not grow through focus** (`enlarged-scarab-pronotum-through-focus-quads.png`, an
  enlarged inspection strip, quads x 4: planes -12 to +12 around the surface). From -3 to +6 planes
  the grey discs keep their size. A glint's defocused disc grows by 0.63 px of radius a plane on
  this lens (VERIFIED by inspection; the growth rate is the glints lane's measurement).
- **On the scarab the render draws the disc at 1.06-1.7 times the frame's level.** The masters are
  restored and twice the frame's resolution, so their gaps are darker and D reads higher; part of
  that excess is the comparison itself (ARGUED). Widening GS3's ring to 6 and 8 plane px, with
  ring = min, changes nothing: 1.34-1.41 on pron-a. Linear witness
  `linear-scarab-pronotum-ring-radius-4-6-8-x7400-y2985-200px.png`: radius 4, 6 and 8 look the same.
  So the remaining disc is not the election's disc outside GS3's ring (MEASURED), and a wider
  ring is not a remedy.
- **On the butterfly the render matches the frame** (0.98-1.25). Its "disc" is mostly the
  neighbouring scales.

**What the disc is (ARGUED, not settled):** the lens's own halo of each glint at its focus, plus the
lit bead under the glint on sculptured surfaces. On smooth leg and tarsus cuticle (no beads) the
same annulus holds 1.4-7.2 per mille of the glint's core energy per quad, about 0.1-0.6 of the core
energy over the annulus; the pronotum holds 4.6, within that range. Pronotum glints are about 200
times the body in core energy against 28-51 elsewhere. A halo of the same share is therefore 0.85
of the body there, which is why the discs show on the pronotum and nowhere else. Against that, the
slope of log disc on log energy is 0.51 on pron-a and 0.33 on the elytra (1.14 on pron-b, 21
glints), where a pure halo gives 1. Part of the disc does not follow the glint, which fits the bead. Small samples: leg 11 glints,
tarsus 9. Neither reading makes it GS4's veil.

Linear witness strips (native, one display transform: luminance; frames matched to the first
master's body median, the short frame also by the measured ratio; white at the first master's 99.5th
percentile; RAW panels are quads replicated 2 x 2; offset check after placement within 0.2 quads):
`linear-scarab-pronotum-x7400-y2985-200px.png`, `linear-scarab-elytra-x4674-y2783-200px.png`,
`linear-butterfly-wing-x5782-y2582-200px.png`. The pronotum strip shows the same grey discs
around the points in the long frame at the surface plane as in the render.

## Open

- **Removing the discs** would mean taking the lens's halo off each glint: a measured halo kernel
  from isolated glints, subtracted around every glint in proportion to its energy. That is a
  restoration of the glints, which GS3 carries around the optical restoration today. It is a new
  item, not GS4. It is worth proposing only if the owner calls these discs a defect: they are in
  the single frame, so the render is faithful to them. Not built, not measured beyond section 3.
- **The butterfly's logged exposure ratio.** At the same plane, raw medians give 10.1 (1/20 s rung)
  and 100.9 (1/200 s rung) against the 0.5 s base (MEASURED here: `upper-wing` crop, planes 49, 51,
  61). The render log says "ratio 24.231-24.987" with rung ratios 9.85-10.13 and a hand-over median
  of 0.996, so the engine's fusion is self-consistent. The logged base ratio is not the shutter
  ratio, and on the scarab it is (78.6-82.4 logged, 79-80 raw). Cause UNVERIFIED; worth a look by
  whoever owns the ladder's log line. The glints and GS3 lanes scaled the butterfly's 1/200 s
  frames by 245 for their witness strips, so those panels show the short frames about 2.4 times
  too bright. Their size measurements are normalised and unaffected (ARGUED).
- The plan's measure (veil against the through-focus minimum) is blind to veils from glints
  focused 30 or more planes away (section 1, controls). Any later use of it needs the model beside
  it.

## Hygiene

- No engine change, so no tests, clippy or rule 51 timings were needed or run; the host-quiet lock
  was never taken.
- Renders, caches and crop cubes were in `C:\strehl-scratch\day\gs4` and are deleted. The PNGs above
  remain in `C:\strehl-scratch\day\shared\gs4`. Nothing was written to D: or to a capture folder.
- Author-run, not independently reviewed.
