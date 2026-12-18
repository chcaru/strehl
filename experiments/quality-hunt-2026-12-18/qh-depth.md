# qh-depth: what the stack's depth can add to the picture (quality hunt, 2026-12-18)

Lane `qh-depth`, worktree `C:\strehl-scratch\impl\wt\qh-depth`, branch `impl/qh-depth` from lane
`qh-compute`'s head b26f5b6cc. Scratch `C:\strehl-scratch\impl\qh-depth\`. Scripts, tables, crops and
products under [qh-depth/](qh-depth/), captions in [qh-depth/captions.txt](qh-depth/captions.txt).
Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. Author-run, not reviewed.

## Summary, ranked by gain and confidence

| Id | What | Label | Confidence |
| --- | --- | --- | --- |
| [01](#qh-depth-01-views-from-inside-the-lenss-aperture-synthesised-from-the-focal-stack) | A focus stack holds real parallax: views from either side of the lens's own aperture can be synthesised from the aligned frames, with no depth map; their disparity follows the measured defocus disc (82-96 %) on two subjects | MEASURED | medium-high (physics), medium (picture quality) |
| [02](#qh-depth-02-a-stereo-pair-and-a-wiggle-from-todays-depth-page-scaled-by-the-lenss-own-parallax) | A stereo pair and a wiggle from the picture and the depth page every render already writes, with the disparity the lens recorded (checked against 01: 0.3 plane px on the scarab, about 1 on the close-up) | MEASURED (geometry), owner look owed | medium |
| [03](#qh-depth-03-the-depth-pages-worth-and-a-1--geometry-offset-any-depth-product-must-carry) | The depth page's worth measured; per-pixel depth from the RAWs reaches 3 to 3.5 um; the master and its page sit about 1 % larger than the alignment reference frame, which a depth product must record | MEASURED | high |

Negatives: N1 a ground matte from focus evidence cannot replace the level key (it loses smooth, dim and
out-of-range parts, and its own reach keeps the collar); N2 relief and relighting from depth (blotches
where the depth fails, mottled on scales); N3 a coverage map of parts outside the stack's range (does not
separate them from untextured parts). Ideas not tested: nine, each with its test.

The one-line reading: the depth map is good enough for a stereo pair today, and the stack itself is a
small light field whose parallax can be shown truthfully; it is not good enough to cut the ground or to
relight a surface.

## Inputs, builds and the geometry (shared by the entries)

- Renders (read only, made tonight by candidate 19 for lane qh-atlas, `C:\strehl-scratch\impl\qh-atlas\r\`):
  `ggs` green-gold scarab (`D:\StrehlCaptures\stack-1796516720085-650`, 135 planes, step 6 units), `gs`
  green scarab (`stack-1796268703331-23913`, 182, step 7), `hq` harlequin (`stack-1795371396674-6430`,
  162, step 5), `gw` glitter weevil (199, step 7), `dfly`, `bfly7-decode8`, and `n11-decode8`, the rig's
  close-up of tonight (`C:\strehl-scratch\impl\rig\caps\night11\product\stack-1797591159745-115392`, weevil
  at 2.85x, 64 planes 60 000 to 61 071 step 17, f/8). Each render's `result.depth.tif` (focus page and
  contrast page, cells of 8 plane px = 16 master px) and `result.depth.json`.
- Reference build: `C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe` (`align --out` into
  scratch with `STREHL_PIXEL_SHIFT=remosaic STREHL_ALIGN_TILES=infocus`, scratch `STREHL_CACHE_DIR` and
  `LOCALAPPDATA`; `develop` with scratch copies of the owner's recipes). The archive reader
  `strehl-raw-archive` was built in this lane's scratch (`cargo build --locked --release -p
  strehl-raw-codec --bin strehl-raw-archive`, exit 0, target `C:\strehl-scratch\impl\qh-depth\target`).
  No render was run by this lane; the GPU lock was never taken.
- Frames: the render's own member-1 list (`result.depth.json` `frames`), restored to scratch one at a time,
  read by a direct TIFF walk (lane qh-raw's reader), black subtracted, one plane px per Bayer quad (R, mean
  G, B), pulled through the engine's own warp sidecar (`scripts/dcommon.py`, `volume.py`). Captures were
  only read; every restored ARW was deleted after reading.
- **Geometry (MEASURED, matters for every entry).** The engine's master and its depth page are not on the
  alignment reference frame's scale: an affine fit of the master's green to a focus composite of the
  aligned close-up volume gives a scale of 0.98735 / 0.98759 about the centre (ECC 0.966,
  `results/n11-pair-geometry-consistency.json`), and fits of the page's contrast to the per-pixel contrast
  give 0.9906 / 0.9915 (ggs), 0.9904 / 0.9899 (gs), 0.9917 / 0.9918 (hq) (`results/page-steps.txt`). So
  the master is about 1 % larger than the reference frame, 20 to 30 plane px at the frame's edges. The
  first matte and pair runs of this lane omitted this; every number below is from the registered reruns,
  and the superseded lines are marked in the result files.
- Depth direction (ARGUED from the subjects): a higher frame index is nearer the camera (the dorsal top of
  the green-gold scarab's elytra has the highest index, its legs and the ground lower).

## What the depth map is worth (task 1)

| Quantity | Value | Label, source |
| --- | --- | --- |
| Page resolution | one value per 8 plane px cell = 16 x 16 master px; the page is smoothed by the fill (normalised Gaussian, sigma 1.5 cells, `depth-guide.rs` `analyse`) | VERIFIED in code |
| Which band | band 0 (green, sigma 0-1 plane px, the finest), peak of a log-parabola on the twice-smoothed energy curve; contrast = (peak - floor) / floor, capped 50 | VERIFIED in code |
| Cells filled from neighbours (contrast 0) | 9 % (butterfly), 24 % (ggs, gw, hq), 29 % (gs), 35 % (dragonfly), 73 % (close-up) | MEASURED, `results/depth-page-worth.txt` |
| Ground cells | carry spurious peaks of contrast 1 to 3; subject cells mostly 20 to 50 | MEASURED, same |
| Page roughness on confident cells | 0.034 to 0.075 frames (gs 0.145) after a local quadratic; a planted white noise of sd 1 frame per cell reads 0.051 through the same smoothing, so the cells' own noise is at most about 0.7 to 1.5 frames (real micro-relief included) | MEASURED with control |
| Per-pixel depth from the RAWs (close-up, window sigma 1.5 plane px) | odd minus even half-stacks: robust sd 0.454 frames at contrast >= 20, 0.371 at >= 50; full stack at most 0.23 / 0.19 frames = **3.5 / 2.9 um** (15.5 um a frame); placebo (even map shifted 40 px) 3.28 | MEASURED (half-stack truth), um DERIVED |
| um per frame, close-up | 17 units x 0.88 to 0.96 um a unit = 15.0 to 16.3 um | DERIVED (`tiled-capture-scoping-2026-12-16/review/recheck.txt`) |
| Page against per-pixel depth, smooth cells (range under 2 frames) | median abs difference 0.55 (ggs), 0.41 (hq), 1.15 (gs), 1.01 (close-up) frames | MEASURED, `results/page-steps*.txt` |
| Same, cells holding a depth step (over 6 frames) | page off by more than 5 frames on 54 % (ggs), 41 % (hq), 58 % (gs), 37 % (close-up) of the pixels | MEASURED |
| Thin or faint structure | 3.3 % (hq) to 12 % (gs) of confident per-pixel samples sit in page cells of contrast under 5 (the page calls them ground or empty); 32 % on the close-up | MEASURED |
| Defocus disc growth | radius 0.51 plane px a frame (close-up, 40 flat patches, both sides of focus), 0.38 to 0.43 (ggs, 7 patches); planted disc of 4.0 read back 4.00 | MEASURED, `results/*-disc-fit.txt` |
| Object-side aperture, close-up | 1.02 master px x 1.32 um / 15.5 um = NA 0.087, against 0.079 derived from f/8 and N_eff / N 2.25 | DERIVED (a 10 % cross-check of the um per frame) |

In one line: the page is a smooth, cell-sized surface, right to about half a frame on smooth surfaces and
wrong by several frames at depth steps; the stack holds per-pixel depth to about 3 um at the close-up.

## Entries

### qh-depth-01: views from inside the lens's aperture, synthesised from the focal stack

- Where: engine (a new product from the aligned frames) and export.
- What is lost today: the stack records the subject from every point of the lens's aperture (about +-5
  degrees at the close-up) and the picture keeps only the centre view. Nothing in the picture is lost;
  a truthful 3-D view of the specimen is not offered.
- Evidence:
  - Physics (ARGUED, written from Levin and Durand's description of focal stacks and light fields; no code
    consulted): in an aligned stack a point at frame depth z is, in frame k, a disc of radius rho |k - z|
    about its chief-ray position. Light through pupil position u (in units of the pupil radius) lands on
    the side u of that disc. Shifting frame k by u rho (k - k0) and summing puts the point at
    X + u rho (z - k0), convolved with a kernel that does not depend on z while the stack covers the
    point's defocus; a Wiener division by that kernel gives the view from u. Telecentricity does not
    enter: the parallax is the aperture's cone, present in every focus stack; a non-telecentric lens only
    adds perspective to the centre view, which the alignment's scale track measures.
  - Prototype `scripts/lfview.py` (sheared sum in Fourier, kernel for five depths blended by depth, lambda
    1e-3) and `scripts/lftest.py`; aligned volume of the close-up (64 frames at plane px, 5.8 GB float16,
    94 s to build), and a 768 px crop volume of the green-gold scarab (135 frames).
  - Parallax against depth (MEASURED; NCC block search, 48 px blocks with depth contrast >= 20; prediction
    2 u rho from the measured disc growth):

    | Stack, crop (plane px) | u | Measured slope, px a frame | Predicted | Ratio | Corr | Placebo (odd vs even centre views) |
    | --- | --- | --- | --- | --- | --- | --- |
    | close-up, scape (380, 700) 640 | +-0.7 | 0.584 | 0.714 | 0.82 | 0.991 | 0.001 |
    | close-up, scape | +-0.35 | 0.311 | 0.357 | 0.87 | 0.992 | 0.001 |
    | close-up, pronotum (700, 1900) 640 | +-0.7 | 0.598 | 0.714 | 0.84 | 0.997 | -0.002 |
    | green-gold scarab, elytron edge and leg (1300, 1700) 768 | +-0.7 | 0.552 | 0.574 | 0.96 | 0.998 | 0.000 |

    (`results/lf-*-check.txt`.) The views carry the parallax the lens recorded; the shortfall at the
    close-up (0.82 to 0.87, larger at larger u) is not explained (UNVERIFIED: a pupil lit less at its
    edge would do it).
  - Crop `crops/lf-scape-plane-x504-y824-256px-left-centre-right-plainsum.png` (plane px (504, 824),
    256 px, camera RGB, one fixed transform, gamma 1/2.2): views from -0.7, 0 and +0.7 are sharp where
    the plain sum of the frames (fourth panel) is a blur; detail moves with depth between the side
    views; a dark ring follows high-contrast edges (the Wiener division).
  - Whole region (plane (0, 608), 2560 px, `scripts/lfpair.py`; colour by a 3 x 3 fit to the master, r^2
    0.917; tone by quantile mapping to the render's own picture): product
    `products/n11-closeup-stereo-lf-cross-web.jpg` (and `-parallel`), Web size, 24 px trimmed at each side
    (the Fourier shift wraps at the region's edge). Looked at, resized: the shape reads as the picture's,
    softer than the finished picture and slightly noisier; out-of-range parts stay as blurred as in the
    picture.
  - A rocking loop from eight pupil positions on a circle of 0.7 (`scripts/lfwiggle.py`, the region
    reduced 2 x 2, 8 views in about 4 minutes on the CPU): `products/n11-closeup-aperture-loop-512.gif`
    (512 px, resized from 1256). Looked at frame by frame: the scape and the pronotum's rim move against
    each other as the viewpoint circles; colour and tone hold from view to view.
- Cause: not a defect; a capability (ARGUED physics, MEASURED slopes).
- Proposed fix (a product): `strehl-cli views <capture> --u 0.7 --out` (a new subcommand, default off,
  nothing in the stack path): gathers each frame through the render's warp map (the fold already does),
  accumulates the sheared sum per view, divides by the kernel for a few depths blended by the depth page,
  and writes the views in the master's geometry (see 03). Kernel from the stack's own disc growth
  (`discfit.py`'s measure, or the coherence widths the engine already fits).
- Expected gain: a truthful stereo pair or a rocking animation of the specimen, about 6 to 7 degrees of
  convergence at u = +-0.7 at the close-up; disparity about 20 Web px over the close-up's 64 frames.
- Cost and risks: one more gather of every member-1 frame per view (about the depth tap's cost) plus a
  2-D FFT per frame and view: in Python 250 to 330 s for two views of a 2560 px region on the CPU; on the
  device a fraction. Memory: one accumulator per view (a master-size complex buffer). The views lack the
  engine's four-shot, restoration and highlight fusion (they come from member 1 of the base group); edge
  rings from the deconvolution; low frequencies are carried by a kernel that depends on the depth range,
  hence the blend. Rule 51: off by default, a separate command.
- Data it needs: frames covering the subject's depth with some margin each side (the kernel assumes the
  stack spans a point's defocus; at the stack's ends the blend of kernels carries it); stillness within
  the alignment's own floor (0.5 to 0.7 plane px tonight), since sway smears every view; a step at which
  the per-frame shear u rho stays under about one plane px (0.36 at the close-up's step 17; a step three
  times coarser would still pass, UNVERIFIED). Nothing new to capture.
- What the engine would write: the views themselves (a new command); the per-frame warps it already has.
- What the owner would see: a "3-D" button on a photograph in the Library or Stack station, a pair (cross
  or parallel) and a rocking loop, exported at the Web preset's size.
- Control: placebo (odd against even frames, no u) reads 0.000 to 0.003 px a frame; the slope follows u
  (0.311 at 0.35, 0.584 at 0.7); the planted disc reads back exactly; the depth-map warp of 02 agrees with
  these views (02).
- Known ground: S1 O2 (stereo, survey idea, never tested); F1 depth product stopped; no record of a
  light-field reading of the stack. New: the physics, the measured parallax and the prototype.
- Confidence: medium-high that the parallax is real and correctly scaled (two subjects, a dose in u, a
  placebo); medium that the views are good enough to publish as they are (softer than the picture); the
  experiment that would raise it is the owner's look at the pair and a hair over a deeper textured surface
  (does the side view see behind the hair).

### qh-depth-02: a stereo pair and a wiggle from today's depth page, scaled by the lens's own parallax

- Where: export (or the site), from files every desktop render already writes.
- What is lost today: a 3-D view of the specimen at no capture cost; the depth page is written and unused.
- Evidence:
  - Prototype `scripts/dibrpair.py`: the render's own `result.tiff` reduced to the Web width (2546 px), the
    depth page (nearest, smoothed one cell) resized to it, each view forward-warped by half the measured
    disparity either way with a depth test (higher index wins), holes filled from the deeper neighbour
    along the row (here the black ground). Disparity per frame from 01's measurement at u = +-0.7 (0.552
    plane px a frame on the green-gold scarab, 0.584 on the close-up), so the pair shows what the lens
    itself saw. Left-eye view: near content further right.
  - Green-gold scarab (full body): disparity 2nd to 98th percentile -17.6 to +6.6 Web px about the
    subject's median depth; holes 1.1 % of the frame, 2.0 % inside the subject
    (`results/ggs-dibr-page-report.json`, `results/ggs-dibr-cracks.txt`). Products
    `products/ggs-stereo-page-cross-web.jpg`, `-parallel-web.jpg` and `products/ggs-wiggle-third-web.gif`
    (five views, a third of the Web size).
  - Close-up: the depth-map warp checked against the aperture views of 01 in one geometry (MEASURED,
    `scripts/n11pair.py`, `results/n11-pair-geometry-consistency.json`): per 64 px block the x shift of each
    warped view against the aperture view of the same side has median -0.06 / +0.14 plane px, robust sd 1.06
    / 1.39, and a slope against depth of -0.04 / +0.05 px a frame where each view moves 0.29 px a frame. So
    the warp reproduces the recorded parallax to about 15 % and 1 plane px. Products
    `products/n11-closeup-stereo-dibr-cross-web.jpg`, `-parallel-web.jpg`.
  - Green-gold scarab, the same check on the 768 px crop of 01 (leg with setae, elytron edge; MEASURED,
    `scripts/ggscheck.py`, `results/ggs-page-warp-vs-aperture-views.txt`): the page warp against the
    aperture views has median shift +0.33 / +0.04 plane px, robust sd 0.20 / 0.27, slope -0.005 px a frame
    where each view moves 0.276. Crop
    `crops/stereo-ggs-leg-setae-plane-x1300-y1820-256px-aperture-vs-pagewarp.png` (plane px (1300, 1820),
    256 px; aperture views left | right above, camera RGB with gamma; page-warp views below, the render's
    sRGB): the leg's setae stay attached and move with the leg in both kinds of view.
  - The per-pixel depth (03) is too rough to warp as it is: 7.3 % of subject pixels crack open in a view
    at the Web size against 2.0 % with the page (`results/ggs-dibr-cracks.txt`).
  - Looked at (resized and at the Web size, by eye, not fused: the author cannot view a pair
    stereoscopically): no tearing of scales or setae is visible in either view; legs and setae move with
    the body because the page is smooth; at depth steps the page puts a thin structure at the depth of
    what lies behind it (03: 41 to 58 % of step-cell pixels off by more than 5 frames), which at the Web
    size is at most 5 x 0.30 = 1.5 px of disparity: the structure is flattened onto its background
    rather than detached from it.
- Cause: not a defect; a product (ARGUED).
- Proposed fix: an export option "Stereo pair" (cross and parallel, the Web preset's size, JPEG or AVIF)
  and "Wiggle" (a short loop) in the desktop's Export, computed from `result.tiff` or the developed
  picture and `result.depth.tif`; the disparity scale from the disc growth per frame (measured once per
  lens and magnification on the Setup page, or from the render's own coherence widths), u = 0.7 default.
  The depth sidecar must record the page's geometry (03).
- Expected gain: a new product for the site at no capture or render cost; about 1 % of the frame width
  of disparity, within comfortable viewing.
- Cost and risks: 0.42 s per view at the Web size in numpy (MEASURED, one run, the green-gold scarab;
  reading the 16-bit picture and reducing it dominates the script's own time).
  Disocclusions are filled from the ground (black: honest on this ground, not on a lit one). Depth steps
  are flattened at the page's 16 px scale. The scale assumes the measured disc growth; the close-up's
  views reach 0.82 to 0.87 of the disc prediction, so the prediction itself overstates by about 15 %.
- Data it needs: nothing beyond a render (the picture and `result.depth.tif`), plus the disparity scale
  (the disc growth a frame, once per lens, magnification and aperture). The engine would add the page's
  geometry (03) to the sidecar.
- What the owner would see: in Export, "Stereo pair (cross / parallel)" and "Wiggle", with a preview of
  the pair; on the site, a pair or a loop beside the picture.
- Control: the agreement with the aperture views (above) is the control: a wrong sign or scale would
  show a slope near +-0.28 px a frame, not 0.005 (scarab) or 0.05 (close-up).
- Known ground: S1 O2, O3 (stereo, clips; never tested); qh-compute idea 2 (this test). New: the
  physically scaled disparity, the check against the lens's own parallax, the owner-ready pairs.
- Confidence: medium. Raised by the owner's look at the two pairs (cross-eyed or parallel) on the site's
  page size, and by a hair over a deeper surface in a stereo crop.

### qh-depth-03: the depth page's worth, and a 1 % geometry offset any depth product must carry

- Where: engine (`depth-guide.rs` `write_map`, the sidecar).
- What is lost today: nothing in the picture. A consumer of `result.depth.tif` that combines it with the
  RAWs or with the alignment's frames is off by about 1 % of the distance from the centre (20 to 30 plane
  px at the edges), because the sidecar does not say that the master's grid is about 1 % larger than the
  reference frame's. This lane's first matte and pair runs fell into it (the evidence sat beside the legs).
- Evidence: the table above; the geometry fits (Inputs). The page and the master agree with each other
  (the page's scale to the per-pixel map equals the master's, 0.990 to 0.992).
- Cause: MEASURED that the offset exists on four renders; which stage sets the master's scale (an output
  scale chosen so that every frame covers it, presumably) is NOT SHOWN.
- Proposed fix: write the master grid's similarity to the alignment reference frame into
  `result.depth.json` (`master_from_reference`: scale, rotation, shift), and optionally a per-pixel page
  (`STREHL_DEPTH_MAP=fine`, default `on` as today): the tap's band-0 energies kept per plane px with a
  streaming peak (running maximum, its two neighbours and the floor: five buffers of the plane's size), one
  float16 depth and one contrast page at plane px (about 30 MB per photograph uncompressed).
- Expected gain: depth products that line up with the RAWs and the picture; a per-pixel depth precise to
  about 3 um at the close-up for measurement, matting research and the aperture views.
- Cost and risks: the streaming peak is per-pixel work on the energies the tap already computes (rule 51:
  off by default until timed). The per-pixel map is rough at low contrast and needs regularising before a
  warp (02).
- Control: the half-stack placebo (3.28 frames when unrelated pixels are compared, against 0.45 at the
  same pixels); the white-noise plant for the page's roughness; the planted disc.
- Known ground: S1 O1 (the depth map as an output, default on in the desktop); F1 (a second layer and
  uncertainty, stopped "not now"); SYNTHESIS fact 286 (through-focus curves 84 to 512 sigma above their
  own curve). New: the page's measured error by class, the per-pixel precision, and the geometry offset.
- Confidence: high for the measurements; the proposed per-pixel page is cheap but its first use (02)
  showed it needs smoothing, so its worth rests on 01 and future measurement products.

## Negatives

### qh-depth-N1: a ground matte from focus evidence cannot replace the level key

- Question (task 2): the ground is out of focus everywhere; the subject has focus evidence. Can a matte
  built from evidence take the ground to pure black without losing a hair, and remove the collar the key
  leaves beside the outline (0.04 to 0.4 nits, lanes qh-atlas-04 and qh-code-06)?
- Arms (`scripts/mattearms.py`, `matte.py`; the per-pixel contrast streamed from the RAWs, window sigma
  1.5 plane px, `streamdepth.py`, moved onto the master's grid): evidence alone (contrast >= 20, the far
  ground's 99.9th percentile is 16.6; specks dropped; dilated 3 plane px; holes filled), a level cut alone
  at L nits, and their union (hybrid). Develops with the owner's recipes (scratch copies): the green
  scarab keyed (`backdrop.key = ground`, the one that uses today's key) and unkeyed; the green-gold scarab
  and the harlequin unkeyed (no key), as the owner's files are. Measured against one fixed outline (the
  unkeyed develop over 1 nit).
- Results (MEASURED, `results/gs-arms.txt`, `ggs-arms.txt`, `hq-arms.txt`, `gs-w07-arms.txt`), pixels over
  0.5 nit in the unkeyed develop that an arm zeroes (the risk):

  | Arm | Green scarab | Green-gold scarab | Harlequin |
  | --- | --- | --- | --- |
  | today's file | 28 (keyed) | 0 (unkeyed) | 0 (unkeyed) |
  | evidence alone | 149 720 | 140 912 | 30 884 |
  | level 0.5 nit alone | 123 443 | 44 682 | 212 234 |
  | hybrid 0.5 nit | 4 209 | 6 437 | 901 |
  | level 0.2 / hybrid 0.2 | 246 / 42 | 137 / 34 | 718 / 27 |

  and the collar: 9 to 16 px outside the outline the evidence arm keeps 0.26 (gs), 0.20 (ggs), 0.18 (hq)
  nits on 91 to 99 % of the pixels, against today's key 0.28 nits on 98 % (gs). With the finest window
  (sigma 0.7, threshold 65 = the far ground's 99.9th percentile, dilation 1) evidence is still present on
  73 % of those pixels.
- Seen (crops, the develop's own transform above, linear x16 below; panels unkeyed | today | matted):
  `crops/matte-gs-evidence-only-x560-y3400-256px.png` (evidence alone cuts a soft leg: no texture in focus
  there), `crops/matte-gs-hybrid05-x7150-y4580-192px.png` (the hybrid punches dark holes into dim smooth
  cuticle, visible at the develop's own transform as blotches),
  `crops/matte-hq-rescue-L05-x3868-y1830-256px.png`
  (panels unkeyed | level 0.5 | hybrid 0.5: the evidence keeps dark textured body that a level cut would
  hole).
- Reading: focus evidence is a strong "keep" signal for textured subject (it rescues 86 to 99.6 % of what
  a 0.5 nit level cut would lose), but it misses smooth, dim and out-of-range parts, and its own reach
  (window and dilation) protects the glow within about 16 px of every in-focus edge. It cannot do both:
  beyond about 65 px the ground is black under every arm except for 1 % of specks the evidence keeps
  (today's key: 0 %); the collar stays. The
  presence of focus evidence in 73 to 99 % of the collar band also says part of what is called collar may
  be dim in-focus structure; this was not separated (UNVERIFIED).
- What would reopen it: a narrower evidence (per pixel, no window) that is not noise-limited, or a matte
  from the aperture views of 01 (the ground's parallax is the stack end's, the subject's its own).
- Known ground: SP GT1 and FX1 (ground key, robust region, outline is not a matte), qh-code-06 (the
  pedestal and disc fixes, which this does not replace), qh-compute idea 1 (this test).

### qh-depth-N2: relief and relighting from depth: blotches where the depth fails, mottled on scales

- Prototype `scripts/relight.py`: normals from the depth, light from the upper left at 45 degrees,
  `out = in x (1 + 0.6 (S - 1))` on linear light, only where depth was measured.
- Smooth surface, green-gold scarab with the page (height 3 plane px a frame, an assumption: its um per
  frame is not known): at the Web size a gentle sense of the elytra's dome
  (`products/ggs-relief-today-vs-depth-shaded-web.jpg`, today | shaded); at native scale a soft dark
  blotch where the page is wrong beside a dark stripe and a glint
  (`crops/relief-ggs-page-x4200-y2600-384px-today-relit.png`, origin (4200, 2600), 384 px, sRGB as
  rendered).
- Scaled surface, close-up with the per-pixel map (5.9 plane px of height a frame, DERIVED from 15.5 um a
  frame and 2.64 um a plane px): `crops/relief-n11-x1700-y4300-384px-default-relit15-relit6-relief1.png`
  (default develop | shaded from depth smoothed 1.5 px | smoothed 6 px | Develop's Relief 1.0, the same
  develop): at 1.5 px each scale gets a random light or dark side (depth noise and glints), at 6 px the
  shading is too broad to model a scale; Relief 1.0 lifts local contrast without either fault.
- How Relief differs (VERIFIED in `crates/strehl-edit/src/relief.rs`): Develop's Relief (D4) is a local
  Laplacian on the log2 luminance that keeps variations under one stop at every scale and compresses
  larger steps (beta 0.6 at strength 1), with no depth; it changes local contrast. Depth shading
  changes form at the scale of the depth's smoothing. They are complementary in principle; in practice
  the depth page's errors at dark stripes and glints show as blotches.
- Reading: not usable as a default; a form-scale shading at the Web size might please on smooth domes
  once the page's failures are masked (contrast under 20). Not pursued.

### qh-depth-N3: a map of the subject the stack did not cover

- `scripts/coverage.py` (`results/coverage.txt`): subject cells (by level) without an interior peak: 1.4 to
  9.1 % on the owner's full-body stacks, 70 % on the close-up (planned for part of the subject only).
  Only 2 to 26 % of them peak at an end of the stack: most are untextured or saturated, not out of
  range. As built it does not separate the two, so it would mislead as a capture check. Reopen with a
  curve-shape test (energy still rising at an end) on a stack with a known missed part.

## Ideas not tested (each with the test that would settle it)

1. **Edge-aware regularisation of the per-pixel depth for the warp.** A guided filter on the picture
   should keep the per-pixel map's edges and remove its noise. Test: cracks inside the subject under the
   page's 2.0 % with silhouettes following setae in a stereo crop; owner's look.
2. **The aperture views of a whole full-body picture.** 01 was run on the close-up's region and a crop of
   the green-gold scarab. Test: a full frame at plane px (needs a streamed sum rather than a 12 GB
   volume) against the depth-page pair of 02, both shown to the owner.
3. **Seeing behind thin structures.** A side view from 01 sees part of the surface a hair hides from the
   centre (the aperture's cone). Test: a hair over a deeper textured surface on the close-up, the side
   view against the centre view at the hair; if the surface shows through, a two-layer product (F1) has
   new evidence.
4. **A matte from the aperture views' parallax** (N1's reopen line). Test: the ground's apparent shift
   between views (none, the stack end's) against the subject's; count hair pixels cut on the harlequin.
5. **True measurements and a 3-D scale bar.** Lateral scale from the magnification, depth from frames x
   um a frame, corrected for the breathing the warp map records per frame. Test: a ball or a stage
   micrometer of known size stacked on the rig; needs the um per lens unit (the Setup page's open item).
6. **Depth-of-field re-rendering for separation** (blur by distance from a chosen plane, the aperture
   enlarged synthetically). Test: one picture shown to the owner; on a black ground there is little to
   separate from, so likely a matter of taste.
7. **Depth-dependent restoration strength.** At step 17 units the close-up has about 6 frames per depth of
   field (01's disc growth: NA 0.087), so residual defocus between planes is small. Test: restoration's
   delivered gain against the distance to the nearest frame's focus on the close-up; likely nothing.
8. **The disc growth as a calibration.** The stack's own rho per frame gives NA x step; with NA from the
   aperture and magnification it gives um a frame for every stack (a cross-check gave 10 % here). Test: a
   stack of a target of known depth.
9. **The 15 % parallax shortfall at the close-up** (01). Test: the aperture views at u = 0.9 and 0.5 on a
   flat textured target tilted by a known angle; if the shortfall grows with u, it is the pupil's edge.

## Not done, and why

- Hairs: no subject with free hairs over a deeper surface was in the close-up's range (its in-focus part
  is the scape and pronotum); the harlequin's leg hairs were judged only through the matte arms.
- The aperture views were made for the close-up and one crop of the green-gold scarab only; a full-frame
  full-body pair from 01 was not made (a 135-frame volume at plane px is 12 GB in float16).
- The glint method for the disc growth failed on the weevil: no isolated glint (its scales glitter
  everywhere); flat textured patches were used instead (`scripts/glintdisc.py` kept as the attempt).
- The stereo pairs were not viewed fused by the author; the owner's look is owed.

## References

- A. Levin, F. Durand, "Linear view synthesis using a dimensionality gap light field prior", CVPR 2010:
  a focal stack as a slice of the light field, views by a linear filter (the idea of 01; formulas here
  derived independently, no code consulted).
- H. Nagahara, S. Kuthirummal, C. Zhou, S. K. Nayar, "Flexible depth of field photography", ECCV 2008:
  the depth-invariant kernel of an integrated focus sweep (the kernel 01 divides by is its sheared form).
- C. Fehn, "Depth-image-based rendering (DIBR), compression and transmission for a new approach on 3D-TV",
  Proc. SPIE 5291 (2004): forward warping with hole filling (02).
- The project's own: `depth-guide.rs` (the page), qh-compute ideas 1 to 3, qh-ground rows (F1, D4, GT1,
  S1 O1 to O3), qh-atlas-04, qh-code-06, `tiled-capture-scoping-2026-12-16/review/recheck.txt` (um a unit).

## Kept on disk, and the commits

- Kept in `C:\strehl-scratch\impl\qh-depth\` (about 1.5 GB) for the review: the per-pixel depth maps
  (`work\n11-fd15.npz`, `work\gs-sd15.npz`, `gs-sd07.npz`, `ggs-sd15.npz`, `hq-sd15.npz`), the warp maps
  (`align\`), the scratch copies of the owner's recipes (`owner\`), and the full-size pair, loop and
  relief images (`work\pair`, `work\dibr`, `work\relief`, `work\lf`). Deleted after their numbers were
  recorded: the close-up's aligned volume (5.4 GB) and the scarab's crop volume, every develop TIFF, the
  matte TIFFs (the first, unregistered set entirely), the half-strip test map and the archive tool's
  build; each is rebuilt by the scripts above (the volume in about 95 s). Captures were only read;
  restored ARWs were deleted one by one.
- Evidence in git: `qh-depth/scripts/`, `qh-depth/results/`, `qh-depth/crops/` (PNG and orientation JPEG),
  `qh-depth/products/` (owner-ready JPEG and GIF at or below the Web size).
