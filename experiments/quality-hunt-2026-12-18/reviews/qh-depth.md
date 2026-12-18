# Review of qh-depth (quality hunt, 2026-12-18)

Independent review of lane `qh-depth` at its head 31c279efe. Worktree
`C:\strehl-scratch\impl\wt\qh-review-depth`, branch `impl/qh-review-depth`. Scripts, tables, crops and
products under [qh-depth/](qh-depth/). Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. No
render was run and the GPU lock was never taken; no RAW was restored. Inputs were the lane's kept work
in `C:\strehl-scratch\impl\qh-depth\` and the atlas renders in `C:\strehl-scratch\impl\qh-atlas\r\`
(candidate 19 renders), read only. Python 3 with numpy 2.4.4, scipy 1.17.1, OpenCV 4.13.0.

## Verdicts

| Item | Verdict | In one line |
| --- | --- | --- |
| qh-depth-01 aperture views | **lowered** | The parallax test is circular: the measured slope follows the shear the method applies, not the lens (true rho 0.40 or 0.62 both read 0.68 to 0.70 when 0.51 is applied). The views are a depth-implicit warp on smooth surfaces. On a synthetic stack they partly see behind an edge and partly show a one-sided glint; neither is shown on real data. At the Web size they carry 0.79 and 0.58 of the picture's two finest bands, with much of their fine power noise. The products use a depth map. |
| qh-depth-02 depth-page pair | **lowered** | Geometry confirmed: sign right, vertical disparity nil (p95 0.16 to 0.29 Web px on measured surfaces), monotone with depth, far ground pure black in both eyes. Faults: the page's wells push glossy stripes and margins 8 frames deep as pocks (2.4 % of the scarab's interior cells), and glints are glued to the surface like stickers. The pair is a depth-map rendering at half the natural stereo angle, not a faithful view. |
| qh-depth-03 page worth, 1 % offset | **confirmed, cause now shown** | The offset is exactly `fit_to_cover`'s k (render log: 0.9872, 0.9907, 0.9905, 0.9908; lane's fits agree to 0.001). The proposal reduces to recording k in `result.depth.json`. The page's other measurements were not re-run. |
| N1 matte from focus evidence | **confirmed for the arms run; the collar claim lowered** | Evidence alone loses smooth dim subject, as stated. The collar limit is the prototype's reach, not shown to be fundamental: at a leg the collar is a smooth glow the finest evidence does not mark. |
| N2 relief from depth | **confirmed** | The lane's own per-pixel depth on the smooth elytron (made, not reported) gives more dark blotches than the page, not fewer. |
| N3 coverage map | not checked | |

## What 01 really is

**The operation.** The lane does the following, VERIFIED by reading `lfview.py` and `lfpair.py`. Each aligned
member-1 frame k is shifted horizontally by u rho (k - k0), and the frames are summed. The sum is divided
(Wiener, lambda 1e-3 K^2) by the kernel H_u that a point would carry if the stack were a symmetric run
of uniform discs of radius rho |k - z| times a Gaussian of 0.5 px. For the products, five such divisions
(kernel depths 6 to 54) are blended per pixel by the lane's per-pixel depth (filled, smoothed 6 px). So
the products are not "with no depth map". Only the lane's slope crops used one kernel.

**What it rests on.** The view is exact only for a Lambertian scene without occlusion, where every pixel
holds a single depth or a transparent sum of depths. For such a scene the stack is a fixed function of
the all-in-focus picture and its depth, so the view is a warp of that picture by a depth the method
never writes out: each detail moves by u rho (z - k0), where z is the frame in which the detail is
sharpest (DERIVED from the formula). A side view can hold more than a warp only where the scene breaks
the model, at occluding edges and at angle-dependent reflection.

**The slope test cannot tell the two apart. VERIFIED** (`scripts/synthrho.py`, `results/synthrho.txt`).
Stacks were made with a true disc growth of 0.40 and of 0.62 px a frame, and the views were synthesised
with the applied 0.51. The lane's own estimator reads 0.679 and 0.704: the applied shear, not the lens.
With the applied rho equal to the true one it reads 0.542 and 0.852. So the "82 to 96 % agreement with
the disc" checks the implementation, not the physics. The physics is all in rho, the measured blur growth
per frame, and rests on the textbook identity that the defocus cone is the parallax cone. Its accuracy
is the disc fit's: the planted disc reads back, and the NA cross-check agrees within 10 % (lane,
DERIVED).

**The 18 % shortfall is the estimator's, on real data. MEASURED** (`synth.txt`, `scapecheck.txt`,
`pairsplit.txt`).
- On an exact-model stack (disc blur, depth 0 to 31, K 64, k0 32) the lane's estimator reads 0.977 of
  2 u rho with one kernel at zc 11.4, and 0.992 with the blend. So truncation and kernel depth cost
  1 to 2 % when the model holds.
- On the real close-up, the same two crops read 0.624 and 0.640 in the blended product views (0.87 and
  0.90), against 0.584 and 0.598 in the lane's single-kernel views. Over all depth-confident blocks of
  the whole region the product views read 0.682 (0.955) with Spearman 0.995.

So the reading moves with the kernel and the estimator. The likely cause is that the real defocus is not
the model's disc: the lane's own disc fit reads r 0 to 0.25 within 4 frames of focus. That is ARGUED,
not shown. The pupil-edge hypothesis is unneeded. The close-up depth-warp pair was built with 0.584, so
it carries 0.82 of the parallax the disc fit implies.

**Occlusion and glints: partly more than a warp, on a synthetic stack. VERIFIED** (`scripts/synthtest.py`,
`results/synth.txt`, crop `crops/synth-occlusion-centre-truthL-lf1-lfblend-dibr.png`).

- *Occlusion.* The stack was rendered ray by ray (870 pupil samples): an opaque textured bar at depth 44
  over a textured ground at depth 14, K 48, rho 0.5, u 0.7.
  - In the 10 to 11 px strip of ground that a side view uncovers, the lane's view correlates with the
    true ground at NCC 0.73 to 0.80, but at gain 0.44 to 0.55: half contrast, a ghost of the bar mixed
    in, rms error 0.57 to 0.61 of the ground's sd.
  - A depth-map warp of the true centre view reads NCC 0.18 to 0.19 (rms 1.02 to 1.23): a smear.
- *Glint.* Dots at depth 20 were radiant only through the left 35 % of the pupil. The truth is 1.95 from
  the left and 0 from the right. The views read 0.79 and 0.21, and 0.32 at the centre. The angle
  dependence is reproduced at about 40 % amplitude, with a 4:1 ratio where the truth is all or none.
- *Real data.* The lane's scarab crop shows view-dependent fringes and a specular band that differ
  between the eyes at the leg's edge (`crops/fault-ggs-aperture-fringe-cropvol-x60-y60-200px-L-C-R-diff.png`,
  crop volume origin (1324, 1724) on the reference grid, offset (60, 60), 200 px, the lane's camera-RGB
  gamma transform). With no ground truth, that cannot be told from deconvolution artefact. No clean
  occluding edge with textured ground behind it is in the close-up's range. **UNVERIFIED on real data.**

**Softness. MEASURED with a control** (`scripts/bandpower.py`, `results/bandpower.txt`, `bandpower-lr.txt`).
- *Method.* The render's result was brought onto the views' grid with the lane's affine, and both images
  were compared as the same 8-bit tone. 281 in-focus windows of 128 px were used, with a
  shift-compensated transfer (the real part of the cross-spectrum over the picture's power) per band.
- *Control.* The picture against itself blurred by a 1 px Gaussian reads 0.93, 0.79, 0.43 and 0.09
  against a true 0.94, 0.75, 0.35 and 0.04, so the top band overreads a little.
- *Plain band power is fooled.* In flat out-of-range blur the views have 12 to 88 times the picture's
  power in the two finest bands, from noise and ringing. Plain band power therefore calls the views
  sharper (1.3 to 2.2 times).
- *Native scale.* At plane px (half the master's linear resolution) the views carry 0.96, 0.91, 0.80 and
  0.36 of the picture in bands 0.03 to 0.08, 0.08 to 0.16, 0.16 to 0.30 and 0.30 to 0.50 cycles per px.
  Coherence squared is 0.89, 0.69, 0.37 and 0.07. At the master's own scale the views have no content
  above plane Nyquist (member 1 only, one value per Bayer quad).
- *Web size.* The views carry 0.99, 0.93, 0.79 and 0.58, with coherence squared 0.89, 0.81, 0.51 and
  0.21. Half or more of their power in the two finest bands is not the picture's detail.
- *The two eyes differ.* The left eye is softer: 0.54 against 0.61 in the finest Web band, and 0.33
  against 0.40 at plane px.

**Limit of the method or of the prototype?** Partly each (ARGUED).
- *The prototype's:*
  - member 1 only (a quarter of the photons and none of the four-shot resolution, restoration or
    highlight fusion);
  - a disc-plus-Gaussian kernel that the real near-focus blur does not follow;
  - lambda chosen by hand;
  - Fourier wrap at the region's edges (trimmed in the products).
- *The method's:* views exist only inside the pupil (|u| <= 1, about 10 degrees total at the close-up).
  Occlusion and angle-dependent light are recovered only in part (above). Fine detail comes from the few
  frames within the depth of field, scaled up by K over that number, which costs noise.
- *The literature agrees on the Lambertian and occlusion limits.* Levin and Durand 2010 and the later
  focal-stack view-synthesis papers note it. A 2023 method that builds a 9 x 9 light field from a focal
  stack and an all-in-focus picture still estimates depth explicitly, and argues the stack helps fill
  occluded regions ([Sharma, Perry, Cheng, Sensors 2023](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC9965901/);
  record [here](https://api.crossref.org/works/10.3390%2FS23042119), which also cites Kubota 2006 on
  dense light fields from multi-focus images). That is consistent with the synthetic result here: about
  half of the hidden ground comes back.

**In two sentences.** On smooth surfaces the lane's "views from inside the aperture" are a warp of the
in-focus detail by its focus depth, scaled by the measured blur growth. The parallax test confirms the
shear the code applies, not the lens. On a ray-exact synthetic they recover about half the contrast of
ground hidden behind an edge and about 40 % of a one-sided glint, which a depth warp cannot. On real
data they are softer and noisier than the picture, and neither gain has been shown there.

## The products sent, as an owner would see them

The author of this review cannot fuse a pair either. These are judged by measured disparity fields
(`scripts/pairgeom.py`: 32 to 48 px blocks, NCC >= 0.7, sub-pixel in both axes; a planted shift of
(-3.25, -1.5) reads (-3.15, -1.50)), difference images and native crops.

| Pair | Vertical disparity on depth-confident blocks | Horizontal against depth | Range, % of width | Sign |
| --- | --- | --- | --- | --- |
| scarab, page warp (Web) | median 0.00, p95 0.29 px, trend under 0.04 px / 1000 px | 0.295 Web px a frame (= 0.552 plane), Spearman 0.985 | -19.95..+6.02 px = 1.02 % | left image is the left eye's; cross file is right on the left: correct |
| close-up, aperture views (Web) | median 0.00, p95 0.16 | 0.362, Spearman 0.994 | -11.7..+11.0 px = 1.7 % of the eye image | correct |
| close-up, per-pixel warp (Web) | median 0.00, p95 0.13 | 0.313, Spearman 0.995 | -9.7..+9.7 px = 1.46 % of the eye image | correct |

(`results/pairsplit.txt`, `pg-*.txt`; ranges over all textured blocks for the scarab, over
depth-confident blocks for the close-up; the scarab's confident blocks give -15.9..+6.0 = 0.86 %.) Vertical disparity is nil by construction; the shift is
horizontal only. Over unmeasured, out-of-range blur, 46 % of the aperture-view blocks show |dy| over
1 px. That is matching failure on smooth content whose blur is rendered differently in the two eyes, not
a geometric offset.

**The depth direction is right.** DERIVED from two independent lines.
- The warp map's per-frame scale grows with the index (close-up 0.9895 to 1.0073, scarab 0.9945 to
  1.0062). That means more magnification, so focus moves closer, so a higher index is nearer. The
  close-up sits at 60 000 to 61 071 units, by the lens's closest-focus end.
- On the scarab the leg passing under the elytral margin reads 45 to 55 frames and the margin 70 to 100.

Faults found (crops in [qh-depth/crops/](qh-depth/crops/)):

1. **Pocks at the depth page's wells (scarab pair, also the wiggle).** MEASURED, `results/wells.txt`.
   - *Size.* 2.35 % of the green-gold scarab's interior subject cells sit more than 5 frames (median 8)
     below the median of their 7 x 7 neighbours; 4.2 % on the green scarab, 0.5 % on the harlequin. At
     the pair's scale a well is about 2.4 Web px of disparity over a 16 to 32 px patch. Fused, that is a
     dimple on the shell; in the wiggle it is texture swimming.
   - *Where.* They follow the glossy black stripes and the pronotum's rear margin. The per-pixel depth
     there reads even deeper (median 34 frames below the surrounding page; 2 % within 2 frames of it).
     So they mark something deep in those cells: mirror reflections focused at their virtual depth, or
     true crevices. That is ARGUED, not separated.
   - *What it does.* The page drags the whole cell of surface with it. The rings in the left-right
     difference vanish when wells are clamped to their neighbours' median
     (`fault-ggs-page-wells-web-x1100-y500-300px.png`: Web (1100, 500), 300 px; picture | the sent
     pair's |L - R| x 4 | the same after clamping | the page's high-pass).
2. **Glints glued to the surface (scarab pair). MEASURED** (`results/glint-ggs.txt`, `glint-gs.txt`).
   - *What was measured.* At 295 clipped glints on the green-gold scarab, the per-pixel depth sits
     +0.9 frames from the surface around it (p10 -1.7, p90 +16; control at random places -0.05). The
     page at the glint equals the page around it (median -0.07).
   - *Reading.* The pair draws each highlight at the surface's depth and moves it with the surface, as a
     sticker. A real side view would slide a mirror highlight across the surface. That is expected of
     any depth warp. It is the main thing that will look unnatural on chrome scarabs.
3. **The aperture-view products' ground is not pure black.** MEASURED, `results/ground.txt`.
   - *How much.* The far ground (more than 40 px from any lit pixel of the picture) is above 0 on 91 %
     of its pixels in the PNG views, up to 4 to 6 of 255, with a magenta cast. In the JPEGs sent it is
     1 to 2 of 255 on 66 %.
   - *The loop.* The loop GIF has no pixel at 0 in its first frame; 22 % are at 1 to 8.
   - *The other products.* The depth-warp pairs keep the far ground at exactly 0 in both eyes, PNG and
     JPEG, over 2.78 M px on the scarab.
   - *Crop.* `fault-n11-lf-ground-web-x24-y24-380x200.png`: Web (24, 24), 380 x 200; picture |
     aperture view as sent | picture x 8 | view x 8 | warp view x 8.
   - *Cause.* Tone by quantile mapping with no ground key. Fix: apply the develop's own key or a
     zero-clamp.
4. **Bokeh rings and a purple cast in out-of-range blur (aperture views).**
   `fault-n11-lf-bokeh-rings-sentjpg-x0-y1104-220px-lf-dibr-x4.png` (the sent JPEG's left eye at
   (0, 1104), 220 px, as sent and x 4, beside the warp view). Each frame's defocus disc survives the
   division as a faint ring, and the shadows turn purple where the picture is green (the 3 x 3 colour
   fit has r^2 0.917). It is faint at normal display and visible to a critical eye on a bright screen.
5. **The aperture views are softer and noisier, the left eye more so.** See the numbers above.
   `n11-softness-web-x180-y100-300px-picture-lfL-lfR-dibrL.png`: Web (180, 100), 300 px; picture |
   left view | right view | warp view.
6. **Checked and clean.**
   - Hairs and tarsal claws on the scarab pair stay attached and move with the leg (looked at x3).
   - The 1.09 % holes are 1 px cracks; the widest non-black fill along a row is 1 px.
   - No stair steps from the 16 px cells were seen; the page is smoothed by one cell before the warp.
   - The products' trimmed edges show no Fourier wrap.

**Is the scale honest, and is it enough?** DERIVED.
- *What the lens saw.* At the close-up the disc growth gives an object-side half-angle of about
  0.087 rad. At u = +-0.7 the two views converge by about 7 degrees.
- *Natural viewing.* A person looking at a small object at 25 cm with 6.5 cm between the eyes converges
  by about 15 degrees. So the sent pairs carry about half the natural stereo angle: shallow, but
  readable.
- *Readable.* The depth range is 0.9 to 1.7 % of the image width. Shown at 640 CSS px per eye on a screen
  of 0.25 mm pitch at 60 cm, that is about 0.16 degrees. That is well above stereoacuity (20 to 60
  arcsec) and far inside the 1 degree comfort limit of Lambooij et al. 2009
  ([J. Imaging Sci. Technol. 53(3)](https://library.imaging.org/jist/articles/53/3/art00001); see also
  [this review of stereo discomfort](https://arxiv.org/pdf/1703.04574), which cites Mendiburu's rule
  of a total parallax budget of about 3 % of the width).
- *Natural or exaggerated.* Twice the lens's scale is about the natural angle and stays inside the 3 %
  budget. Three times is the most I would call plausible.
- *What it is.* At any scale the depth-warp pair is a depth-map rendering scaled to the lens's
  parallax, not a faithful stereo view. Disocclusions are invented, glints are glued, and the page's
  errors are drawn as shape. Only the aperture views could be faithful, and only in part.

## New for the owner

[qh-depth/products/](qh-depth/products/): two Web-size pairs at **twice** the lens's parallax, cross and
parallel, JPEG 92 with 4:4:4 colour (`scripts/makepair.py`, `results/report-x2.json`).
- `ggs-stereo-x2-nowells-{cross,parallel}-web.jpg`: the green-gold scarab from today's picture and
  page, with the page's wells clamped (2 464 cells). Depth range 1.9 % of the width; holes 2.1 %
  (3.3 % inside the subject, all cracks); far ground exactly 0 in both eyes.
- `n11-closeup-stereo-x2-{cross,parallel}-web.jpg`: the close-up region (as the lane's) from the
  picture and the lane's per-pixel depth. Range 3.0 % of the width; holes 2.3 %; far ground 0.
- *Not fixed in these.* Glints are still glued to the surface. At twice the parallax the invented
  disocclusions are twice as wide. A side-by-side look at these against the pairs already sent (1 %)
  would settle the preferred scale.

## What the engine would need to write, per surviving product

- **Depth-warp pair or wiggle (02):** already possible from `result.tiff` and `result.depth.tif`. Add
  to `result.depth.json`:
  - the cover scale k and its centre (03);
  - the disparity scale, as the stack's disc growth per frame in plane px, or the NA and um per frame;
  - the sign convention (index increases toward the camera).

  Clean the page's wells before warping (median clamp), or carry a per-cell confidence the exporter can
  use. Key the ground with the develop's own key after warping.
- **Aperture views (01), if pursued:** a separate default-off command (rule 51). It needs:
  - the warp map;
  - a measured defocus kernel per stack, not a disc;
  - all four shots (the site-lift fold's resolution);
  - the develop's colour and key rather than a fitted matrix and quantile curves;
  - padding instead of Fourier wrap.

  Before any of that it is worth a real-data test of what it alone can do: a hair over a textured,
  deeper surface on the rig, with a side view checked against a capture from a tilted camera.
- **03:** record k (one number from `cover_or_explain`, already in the render log) in the sidecar. The
  per-pixel page is a separate proposal, not reviewed here.

## N1 and N2 in more detail

**N1.** The lane's union arm (level OR evidence) is already the "level decides, evidence vetoes within
reach" combination. At 0.1 to 0.2 nit it zeroes only 3 to 42 px over 0.5 nit on three stacks (lane's
tables, not re-run), and every arm leaves the far ground black. So "pure black with every hair" is not
what evidence adds; today's key already nearly has it. What evidence cannot do in the lane's form is
remove the glow within about 16 px, and that reach is the window (sigma 1.5) plus a 3 px dilation.
Crops at the finest evidence (sigma 0.7, contrast >= 65, the lane's `gs-sd07` on the master grid):
- `n1-collar-gs-master-x1712-y4352-256px-render-x16-evidence.png` (master (1712, 4352), 256 px; the
  render | x 16 | evidence in yellow): at a leg the collar is a smooth red glow the evidence does not
  mark.
- `n1-collar-gs-master-x5072-y4640-256px-render-x16-evidence.png`: at the elytral margin the band
  holds real fine structure, and the evidence marks it.

So "it cannot remove the collar" is a property of the prototype's reach at some places and of real
structure at others. Not shown either way: UNVERIFIED. A collar fix belongs with qh-code-06's pedestal
work, not a focus matte.

**N2.** The lane's per-pixel relit crop of the smooth elytron, made but not reported
(`C:\strehl-scratch\impl\qh-depth\work\relief\ggs-fine-x4200-y2600-384px-today-relit.png`, master
(4200, 2600), 384 px), shows dark smudges beside every puncture, more than the page version. The
per-pixel depth reads odd depths exactly at punctures and glints. The verdict stands.

## Not checked

- 03's page-worth table and N3 were not re-run.
- No real-data test of occlusion or of view-dependent glints. That needs either a capture from a tilted
  camera as truth, or a hair over a deeper textured surface in range.
- The through-focus curves at the wells were not inspected for double peaks, to separate reflection from
  crevice.
- Measurements and scale bar. The record carries no magnification or metric step:
  - the manifest says `focus_units: normalized-uint16-not-metric`;
  - `result.depth.json` has no k, um or magnification;
  - um a frame (15.0 to 16.3, +-4 %) comes from the tiled-capture recheck, and the NA cross-check agrees
    within 10 %.

  A true scale bar needs the magnification per stack, from the Setup page's open item, written into the
  sidecar.
- The wiggle GIFs were only spot-checked (frames 0 and 4, the ground level).

## Kept on disk

Nothing large. `C:\strehl-scratch\impl\qh-review-depth\` was deleted after this record was written.
The lane's kept folder `C:\strehl-scratch\impl\qh-depth\`, the atlas renders and the captures were only
read, and nothing in them was changed.
