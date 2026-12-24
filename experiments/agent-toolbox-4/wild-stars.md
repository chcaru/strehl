# The stack measures its own lens, and a photograph with error bars

A glint is a tiny mirror. Out of focus, it draws the lens that took it. Sixty of them, followed through
the planes of an ordinary stack, gave the lens's own errors. No test chart was used, and nothing new was
captured. **Wide open (f/5.6, green scarab) the lens keeps 0.61 of a perfect lens's peak (its Strehl
ratio), give or take 0.07. At f/8 (black jewel beetle) it keeps 0.95.** What it loses is mostly coma:
light leans to one side of each point. Putting that lens into the restoration took the lean from 12 % to 0
% on 231 points it had never seen. The same lens turned round, as a control, made it 26 %. A made lens
laid into real planes came back right to 0.002 in its Strehl ratio. The smaller piece gives every pixel of
a merge its standard error. On smooth skin the claim is right (0.68 of differences inside one error, 0.68
expected). In busy detail it is too small, by up to 1.6 times. **Weak:** the restoration turns 2 % of lit
pixels too dark, so it is not ready to use on a finished picture.

Made and checked by one author; nobody has reviewed it. Code: [wild-stars/code](wild-stars/code).

## The demonstrations
| Look at | What it shows |
| --- | --- |
| [glints-through-the-lens.mp4](wild-stars/glints-through-the-lens.mp4), [frames](wild-stars/glints-through-the-lens-frames.jpg) | Three glints through focus: captured, computed from the measured lens, and what a perfect lens would draw |
| [lens-from-beetles-2400.jpg](wild-stars/lens-from-beetles-2400.jpg) | The lens at two apertures, read from two animals |
| [scarab-own-lens-2400.jpg](wild-stars/scarab-own-lens-2400.jpg) | One window: the engine today beside the measured lens, at full size |
| [scarab-whole-own-lens-2400.jpg](wild-stars/scarab-whole-own-lens-2400.jpg) | The whole animal, with the lens of one window laid over its finished master |
| [beetle-error-bars-2400.jpg](wild-stars/beetle-error-bars-2400.jpg) | A merge, the error of every pixel, and its test |
| [still-that-shivers.mp4](wild-stars/still-that-shivers.mp4), [frames](wild-stars/still-that-shivers-frames.jpg) | Eight equally likely merges, one after the other |

## How it works
One lens is fitted to all glints at once, in every plane from far in front to far behind. Shared by all:
the lens's errors (coma, trefoil, spherical), the size of its iris, the focus step. Each glint keeps its
own: place, depth, brightness, size, two bends of its little mirror, and how evenly it lights the iris. So
the blur at any depth is known, and the mirror's bend is kept apart from the lens. The restoration then
undoes the in-focus blur (Richardson-Lucy, 25 rounds). A change stays only where it beats its own noise.

## The test with the known answer
A separate program laid 24 points, seen through a known lens with photon noise, into real planes of the
beetle. **It passes** (MEASURED, `made.py`, `allfit.py`).

| | coma, two ways | trefoil, two ways | spherical, two orders | iris | Strehl |
| --- | --- | --- | --- | --- | --- |
| Put in (waves rms) | .045, -.030 | .020, -.015 | -.030, .010 | .560 | .835 |
| Found | .044, -.029 | .020, -.015 | -.030, .010 | .562 | .837 |
| A perfect lens put in, found | 0, 0 | 0, 0 | 0, 0 | .562 | 1.000 |

Each made mirror's own bends came back within .011 waves. *Not tested:* finding them, or a far start.

## The real lens
| Green light | f/5.6, scarab | f/8, jewel beetle |
| --- | --- | --- |
| Strehl, middle of six groups of ten glints | **.607**, spread .07 (one group .756) | **.950**, spread .005 |
| Coma, nm rms | -56 ± 4, -4 ± 1 | -16.5, -4.2 (± .4 at most) |
| Trefoil across, nm | 7.5 | 5.6 |
| Spherical, two orders, nm | 19, 10 | 5.9, 3.3 |

MEASURED (`allfit.py`; the spread is between groups). Three things speak for it:

- **Two animals, one signature.** Coma has the same sign on both, and trefoil is nearly the same (ARGUED:
  it is the lens). At f/8 blue, green and red give the same coma within about a fifth.
- **An older record agrees.** An earlier survey of another animal found f/5.6 worse than f/8 in coarse
  detail, and better in the finest. These two lenses give that dip and that crossing; two perfect lenses
  give neither (DERIVED from [that survey](../quality-fixes-2026-12-18/aperture-closeup.md)). It blamed
  spherical error. Here coma leads.
- **Pale dust leans like metal.** 31 nearly white points leaned 10 %, 137 coloured ones 14 %; after, -1 %
  and 2 % (an earlier fit, 72 stars).

**The shape itself is the witness:** in the film the bright side of each ring stays on the same side in
front of focus and behind it. Coma does that. Uneven light swaps sides, and planes laid down askew only
shift the ring (DERIVED). Over 4,220 lone points of the whole scarab the lean has nearly one direction
(`field.py`), as if an element, or the converter, sat a little off its axis (ARGUED).

## One window restored
231 points that took no part in the fit (MEASURED, `rest.py`, `held.py`):

| Version | Light within 1.5 px | Lean along rows |
| --- | --- | --- |
| Plain merge | 42 ± 1 % | 11 ± 1 % |
| The engine today | 43 ± 1 % | 12 ± 1 % |
| Same steps, a perfect round lens | 49 ± 1 % | 13 ± 1 % |
| **Same steps, the measured lens** | **58 ± 2 %** | **0 ± 1 %** |
| Same steps, the lens turned round | 57 ± 2 % | 26 ± 1 % |

**Tightness proves nothing:** the wrong lens tightens as well. Only the lean tells right from wrong. Over
the whole picture the lean falls from 14 to 0 % up to 1,500 px from the window, and from 16 to 3 % beyond
(`whole.py`, `field2.py`; there the lens was laid over a master the engine had already restored). At f/8
there is little to win: a round lens gives 56 %, the measured one 57 %, the lean goes from 4 to -1 %.

**Where it is weak.** Lit pixels that fall under half of their darkest neighbour in the plain merge:
engine 0.8 %, round lens 0.4 %, measured lens **2.1 %**, turned round 4.1 % (`pits.py`). Black pits round
large glints, worms on dark skin. Flat grain is 1.09 of the plain merge's; the engine's is 1.28.

## What must be true for a glint to be a fair star
- **Small.** Under about a pixel. A wide one looks like a smaller iris: the iris found was .49 to .52 in
  groups of ten glints and .45 with all sixty. The Strehl ratio hardly moved.
- **Alone**, out to the widest ring used, and not clipped in any plane.
- **It lights the whole iris.** A curved mirror does; a flat facet lights a part.
- **Its bend must average out.** Each mirror bends the light, like a lens with astigmatism. One star
  cannot tell its own bend from the lens's; many can, if they lie every way. **A shared bend cannot be
  told apart:** here .020 and .030 waves are shared. Given to the lens they make the ratios .936 and .595.
- **How it fails.** Furrows that all run one way pass for astigmatism in the lens. A matte animal has no
  stars, but dust may serve. Real rings are crisper than computed ones: the model is not complete.

## A photograph with error bars
Fresh noise, drawn from the engine's one noise model, was added to all 131 planes. Then the engine's own
merge ran again, 8 times. The spread at each pixel is its standard error (MEASURED, `bars3.py`).

- **The middle pixel is known to 5.1 %; one in ten is worse than 9.8 %.** Worst are dark skin, the ground,
  and thin rims beside glints. There the merge may take another plane each time (ARGUED).
- **The test:** the odd planes and the even planes were merged apart. Their difference, over the
  difference claimed, from smooth skin to busy detail: 0.98, 1.09, 1.20, 1.40, 1.64, 1.41 (green).
- **What it means.** In detail the halves hold different planes of focus, so they differ by more than
  noise (ARGUED). The bars are a floor: noise only, not focus, not placement, and before glint layer and
  restoration. The noise model agrees with real planes to about 20 % (`noise.py`).

## Ten that go further, ranked
"Seen" means search extracts or abstracts only; no paper was read in full.

1. **The merge that knows its lens.** Solve for the one surface that explains *all* planes under the
   measured blur, not choose first and restore after. *Seen:* Aguet and others 2008, with a gaussian blur.
2. **A lens passport.** Every stack quietly adds stars to a map of this lens: by place, aperture,
   distance. *Seen:* Dietz 2014, the out-of-focus point as a fingerprint of a lens.
3. **The still that shivers.** A film of equally likely merges: what is certain stands still, noise
   trembles. *Built* ([film](wild-stars/still-that-shivers.mp4)). *Seen:* hypothetical outcome plots.
4. **A camera that shoots until sure.** The rig takes more light only where the error map asks. *Seen:*
   uncertainty-driven scanning microscopy; scene-adaptive focal stacks.
5. **Detail that states its odds.** Structure under two standard errors fades to flat. UNVERIFIED.
6. **The bends of ten thousand mirrors.** Each glint's own bend is the curve of a facet smaller than a
   pixel: a map of the skin's polish. *Seen:* curvature from highlights with two views or moving lamps.
7. **Glints as altitude marks.** Focus fitted to a part of a plane: sparse, fine heights. UNVERIFIED.
8. **Any lens you like.** Undo the measured lens, then lay on another: a perfect one, or an old one with
   its swirl. *Seen:* Shih and others 2012, a calibrated lens model used to sharpen.
9. **A star beside the subject.** A speck of steel ball on the pin: a fair star for a matte animal too.
   UNVERIFIED.
10. **Colour by angle from one blur disc.** Each point of a disc left the glint in another direction.
    **Tried, and it failed here:** a true angular colour must swap sides through focus, and on the scarab
    it stays (r = +.65 and +.61, `iris.py`). *Seen:* imaging scatterometers do this with a mirror.

**Prior art for the two built here.** Lens errors from through-focus images of a point are long
established: the star test, phase diversity, phase retrieval of the Hubble telescope (Fienup and others).
US 8025399 (summary of its page read) takes the wavefront from the glint on an eye. Hirsch and Schölkopf
2015 calibrate a lens from natural pictures (extract). Searched: "phase retrieval from through-focus
images of glints or specular highlights", "photograph with error bars per-pixel standard error focus
stacking". No first page showed either done with a focus stack: a short search, not a claim to be first.

## What the design needs
`w.planes`, `w.noise` and `fold` gave everything here. Three sentences are missing:

- **Section 6, after the row `glints`, `restored`, a new row:** "| `lens` | the blur of the lens, at each
  depth and place | one measured from the subject's own glints | S1 | S6 |". *This is the one to fight
  for.* Today the restoration takes one number, a cutoff, so no agent can hand it a lens that leans.
- **Section 7, under `fold`:** "`fold(w, again=8)` merges again with fresh noise and also returns the
  standard error of each pixel, from noise alone."
- **Section 5, under `look`:** "A tool that sharpens shows its flipped lens beside it: what looks as good
  flipped was not measured." Then a card on the shelf, `stars`: *finds glints, fits the lens.*

## Doubts
- One lens, two animals, one window each. In the fit coma changed across the f/5.6 window; over the whole
  picture the lean is nearly constant. Those two do not fit together yet.
- No chart, pinhole or second method has confirmed the ratio. The made test shares its optics, though not
  its code. Turning the converter by a quarter would show where the lean comes from.
- The error map rests on 8 draws, evened over 1.5 px, at f/8 only, before the restoration.
