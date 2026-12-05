# External techniques: what computational imaging, microscopy and vision could add

Date: 2026-12-05. Literature research only. Nothing in this file was measured on the rig.
It continues the outside-research appendix of the first survey
([external-research.md](../../improvement-opportunities-2026-11-28/reviews/external-research.md))
and does not repeat what that file and
[the November proposal](../../../docs/proposals/2026-11-improvement-opportunities.md)
sections 4, 5, 6, 10 and 14.3 already cover (flash-frozen pixel shift, cross and parallel
polarisation banks, direction channels in outline, f/22 guide frames, exposure ladders,
kernel-regression assembly, the layered matte of Liu et al., two-layer separation for wings,
depth-map outputs, stereo, tile stitching, splats). Where a technique below touches one of
those, it says so and adds only what is new.

## How to read this

**Labels.**

- **[S]** a source was opened during this work and says it. Short quotes are the source's words.
- **[S-x]** seen only in a search-result extract; the page itself was not opened.
- **[D]** the DOI or link was checked and resolves to the expected record (journal, volume, page
  or title), but the page text could not be read (publisher blocked the fetch). What is said
  about the paper is from prior knowledge of it.
- **[M]** from prior knowledge of the literature; nothing checked this session.
- **[I]** my inference or arithmetic. Not in a source.
- **[U]** not verified.
- The word "negative" after a label marks a search that returned nothing relevant.

**How it was done.** Topics 1 to 7 and 9 to 11 were gathered by four delegated research passes
whose citations I relay; topics 8, 12 and 13 I researched myself. I spot-checked three relayed
items: the electronic-shutter readout table (confirmed), the time-constrained-photography page
(confirmed at abstract level), and the 200 nm height figure of Yang, Kessel and Häusler (the
abstract does not carry it; the pass read it in the PDF body, so it stays [S] as relayed).
The session's web-search allowance ran out twice, so every pass worked mainly by opening known
papers directly. Coverage of 2020 to 2026 work is therefore thinner than intended, and "none
found" below means "none among what could be opened or searched", not "none exists". Optica,
ACM, Nature, Springer and ScienceDirect pages mostly refused the fetcher; their facts come from
PubMed, Crossref, arXiv or authors' copies. Section 14 lists what stayed unverified.

**Verdicts.** *Promising*: the physics fits this rig and a cheap experiment can decide it.
*Long shot*: possible in principle, with a named obstacle that may be fatal. *Does not apply*:
the published conditions cannot be met here, or a simpler thing the rig already does is
provably at least as good.

## 0. The rig in numbers used below

All [I], from the rig facts in the brief. Green is taken as 0.53 µm.

| Quantity | Value | Arithmetic |
| --- | --- | --- |
| Object-side NA at 2.8x | 0.108 ("0.1" below) | m / (2 N_eff) = 2.8 / 26 |
| Object-side NA, bare lens at 1.4x | 0.108 | 1.4 / (2 x 6.5): the converter does not change it |
| Aperture half-angle | 5.7° | asin 0.1 |
| Object pixel | 1.34 µm at 2.8x; 2.69 at 1.4x; 3.76 at 1x | 3.76 / m |
| Field at 2.8x | 12.9 x 8.6 mm | 36 x 24 / 2.8 |
| Diffraction cutoff, object side | 0.377 cycles/µm, period 2.65 µm | 2 NA / λ |
| Four-shot Nyquist, object side | 0.372 cycles/µm at 2.8x | 1 / (2 x 1.34) |
| Cutoff on the sensor at N_eff 13 | 171 / 145 / 122 cycles/mm at 450 / 530 / 630 nm = 0.64 / 0.55 / 0.46 cycles/px | 1 / (λ N) |
| Depth of field | 53 µm | λ / NA² |
| Airy radius | 3.2 µm = 2.4 px | 0.61 λ / NA |
| Geometric blur circle at defocus Δz | diameter 0.2 Δz | 2 NA Δz |
| Sway at 1 s exposure | transfer J0(2π f A), A = √2 x rms | exposure spans 2.6 cycles of 2.6 Hz |
| Electronic readout | about 100 ms, **unmeasured on the A7CR** | A7R IV 100.30 ms, A7R V 100.49 ms measured [S] https://horshack-dpreview.github.io/RollingShutter/ |

Defocus loss used in several sections [I]: for defocus z, with u = 2π z NA² / λ and reduced
frequency s = f λ / NA (0 to 2), the transfer is multiplied by about 2 J1(a) / a, where
a = u s (1 - s/2) (the Stokseth approximation of Hopkins' defocused transfer function). Mid
frequencies (s = 1, period 5.3 µm, 4 px) are the most sensitive; frequencies near the cutoff
are the least.

At 1x the object pixel is 3.76 µm and the lens passes far more than the sensor samples (the
effective f-number at 1x is not on record), so at low magnification the system is limited by
sampling and at 2.8x by diffraction. Every "does not help near the diffraction limit" below is
a 2.8x statement.

## 1. Fourier ptychography

### 1.1 Transmissive, LED matrix under a thin specimen

**Sources.**

- Zheng, Horstmeyer, Yang (2013), "Wide-field, high-resolution Fourier ptychographic
  microscopy", Nature Photonics 7:739. https://pmc.ncbi.nlm.nih.gov/articles/PMC4169052/
  [S] "2x apochromatic objective lens (Plan APO, 0.08 NA, Olympus)"; 32 x 32 RGB LED matrix,
  4 mm pitch, "about 8 cm" under the sample, 632/532/472 nm with about 20 nm bandwidth; 137 LEDs
  used; "maximum synthetic NA ... is 0.5"; "resolution of 0.78 μm" (line width); field about
  120 mm²; "resolution-invariant depth-of-focus of 0.3 mm" by digital refocusing against a native
  80 µm; 5.5 µm sensor pixels; about 3 minutes; "we also assume that samples are effectively
  two-dimensional".
- Ou, Horstmeyer, Yang, Zheng (2013), Optics Letters 38:4845 (quantitative phase).
  https://pmc.ncbi.nlm.nih.gov/articles/PMC4277232/ [S] same 2x / 0.08 objective, 15 x 15 red
  LEDs, 225 images, LED emitter "~150 μm"; thickness error on beads 0.25 to 0.41 µm.
- Horstmeyer, Chung, Ou, Zheng, Yang (2016), "Diffraction tomography with Fourier ptychography",
  Optica 3:827. https://pmc.ncbi.nlm.nih.gov/articles/PMC5521281/ [S] the thin-sample
  approximation "requires the sample thickness to be much less than 2/kθmax²"; their tomographic
  version needs a weakly scattering sample (first Born) and reached 0.39 µm lateral, 3.7 µm
  axial over about 110 µm of depth with a 20x / 0.4 objective and 675 images.
- Tian, Waller (2015), multi-slice, Optica 2:104. https://doi.org/10.1364/OPTICA.2.000104
  [S, abstract] a multislice model "without any weak or single-scattering approximations".
  Chowdhury et al. (2019), Optica 6:1211. https://pmc.ncbi.nlm.nih.gov/articles/PMC10956703/
  [S] multiple-scattering samples at NA 1.2, 20.3 h for one volume, no back-scattering.
- Tian, Waller (2015), "Quantitative differential phase contrast imaging in an LED array
  microscope", Optics Express 23:11394. https://doi.org/10.1364/OE.23.011394 [S, abstract]
  phase from "a pair of images with asymmetric illumination patterns", "2x better lateral
  resolution" than coherent methods, 10 Hz.
- Zheng, Shen, Jiang, Song, Yang (2021), Nature Reviews Physics 3:207.
  https://doi.org/10.1038/s42254-021-00280-y [S] hard cases include "specimens with many phase
  wraps (such as rough reflected surfaces)"; dark-field overlap "can be reduced to 20% or less",
  cutting acquisitions "from 137 ... to 68"; the multiplication model "assumes the object
  section is infinitesimally thin". Konda et al. (2020), Optics Express 28:9603.
  https://doi.org/10.1364/OE.386168 [S, abstract only].
- Aidukas, Eckert, Harvey, Waller, Konda (2019), Scientific Reports 9:7457.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC6520337/ [S] a Raspberry Pi build for "about $150":
  0.15 NA, 1.5x, a 16 x 16 LED HAT at 60 mm, 780 nm resolution from 256 images in about 45
  minutes; a Bayer sensor needs about twice the magnification for Nyquist; simultaneous RGB
  lighting gave artefacts, so colours were sequential; pupil recovery per 128 px tile and LED
  position self-calibration. Dong et al. (2014), "FPscope", Biomedical Optics Express 5:3305.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC4206303/ [S] a phone lens at NA 0.15, 64 images,
  0.78 µm.
- Insect wings: no LED-array FPM or DPC of an insect wing was found [U]. Two phase images of
  wings by other coherent methods exist: a wasp wing by quantum-correlation ptychography
  [S-x] https://arxiv.org/pdf/1906.06569 and a damselfly wing by single-pixel imaging
  [S-x] https://arxiv.org/pdf/2202.02527.

**What it needs.** A 32 x 32 RGB LED matrix under the specimen (4 mm pitch, $29.95 [S]
https://www.adafruit.com/product/607, plus a driver bonnet) on the Pi's header. 68 to 225 LED
positions per colour, each a four-shot group; dark-field positions need long exposures. Tile-wise
phase retrieval on a GPU: hours per field at 61 MP [I].

**Physics at this rig.**

- The original prototype is almost this rig [I]: 2x / 0.08 NA with 2.75 µm object pixels and a
  120 mm² field there; 2.8x / 0.1 NA with 1.34 µm object pixels and a 111 mm² field here. At
  80 mm, a 4 mm LED pitch steps the illumination by 0.05 in NA, half the lens NA, which gives
  about 68 % overlap between neighbouring spectrum discs (enough by Zheng 2021).
- Sampling [I]: raw frames must sample the intensity band 2 NA / λ, a pixel of λ / (4 NA) =
  1.33 µm. Four-shot green at 2.8x is 1.34 µm: exactly enough. A single Bayer frame is short by
  two (as Aidukas found), so **four-shot is what makes this work at 2.8x**. Blue at 470 nm
  needs 1.18 µm and is slightly under-sampled.
- Gain [I]: with LEDs out to NA 0.3 to 0.4 (25 to 35 mm off axis at 80 mm), the synthetic NA is
  0.4 to 0.5 and the full-pitch resolution λ / NA_syn is 1.3 to 1.1 µm against 2.65 µm: a 2 to
  2.5 times linear gain, about 1.6 gigapixels over the field at 0.26 µm pixels.
- Coherence [I]: a 150 to 200 µm emitter at 80 mm is coherent over about 0.2 mm at the sample;
  a 20 nm bandwidth has a coherence length of 14 µm. Both match Zheng 2013.
- Thickness [I from Horstmeyer's criterion]: 2 / (k θ²) is 17 µm at θ = 0.1 rad, 4 µm at 0.2,
  **0.7 µm at 0.5**. Dragonfly and damselfly membranes measure 1.5 to 6 µm, most often 2.3 µm
  (Brydegaard et al. 2018, section 9.5); *Aeshna* cuticle fitted at 1.2 to 4.1 µm (Hooper et
  al. 2006). So at the full synthetic aperture a membrane sits at or beyond the strict thin
  limit; stained tissue sections a few µm thick are imaged routinely this way [M], so the limit
  is soft for weak absorbers. Veins are pigmented tubes tens to hundreds of µm thick [M]: not
  thin by any reading.
- Tilt and pleats [I]: the synthetic aperture's own depth of field is λ / NA_syn² = 2.1 µm at
  NA 0.5. Digital refocusing fixes a tile that sits at one unknown depth (Zheng's 0.3 mm), not a
  tile that slopes. On a 10° slope a tile stays inside 2.1 µm only if it is 12 µm (9 px) wide.
  A staged, tilted, corrugated wing therefore needs a forward model with defocus per pixel,
  which none of the sources above demonstrates.
- Geometry [I]: across a 13 mm field at 80 mm the illumination angle of one LED varies by
  ±0.08 in NA, as much as the lens NA, so one LED is bright-field for one side of the frame and
  dark-field for the other. Tile-wise processing with LED position self-calibration (Aidukas)
  is the standard answer.

**Failure modes.** Model mismatch on thick or tilted parts shows as ringing and false phase;
phase wraps (a 2.3 µm membrane is about 2.4 waves of optical path: (n - 1) t / λ); LED position
and brightness errors; long dark-field exposures; the specimen must sit over the matrix, so the
black ground is the unlit matrix.

**What an LED matrix under a wing would do here.**

1. At once, with no phase retrieval [I]: transmitted bright field (venation, pigment), sector
   dark field (edges, hairs and scatterers glowing on black, which keeps the black-ground
   look), any oblique direction, and differential phase contrast from two frames per axis (the
   membrane's thickness gradient as relief). Each is a registered channel per plane. This is the
   programmable version of the survey's wing mode (R8).
2. With phase retrieval, on a wing mounted flat or on flat cells between veins: 1.1 to 1.3 µm
   resolution and a phase (optical thickness) image. A by-product is the lens's pupil function
   per tile, which is a measured, field-dependent aberration map of this lens and converter.
3. Not: veins, pleats, or the tilted staged wing as a whole.

**Verdict.** The LED matrix as a programmable transmitted, dark-field and phase-contrast light:
**promising** (cheap, linear, no thin-sample condition for the first two). Fourier ptychography
proper: **long shot** for staged wings, **promising** only for a flat-mounted wing.

### 1.2 Reflective, macroscopic and camera-scanning variants

**Sources.**

- Dong et al. (2014), "Aperture-scanning Fourier ptychography for 3D refocusing and
  super-resolution macroscopic imaging", Optics Express 22:13586.
  https://doi.org/10.1364/OE.22.013586 [S, abstract] the camera-scanning variant can "bypass the
  diffraction limit of the photographic lens", with resolution "ultimately determined by the
  camera's traveling range". Zheng 2021 [S]: with modulation on the detection side "the
  thickness of the object is irrelevant".
- Holloway et al. (2016), IEEE Trans. Computational Imaging 2:251.
  https://arxiv.org/abs/1510.08470 [S] transmissive, 1.5 m, HeNe laser, 75 mm lens at f/32,
  23 x 23 camera positions, 1.26 to 8.98 line pairs/mm. Holloway, Wu, Sharma, Cossairt,
  Veeraraghavan (2017), "SAVI", Science Advances 3:e1602564.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC5392025/ [S] reflective, 1 m, 532 nm laser, 361
  images, "a sixfold improvement in resolution"; rough objects give speckle, treated as noise.
- Reflective microscopy: Pacheco, Zheng, Liang (2016), J. Biomedical Optics 21:026010.
  https://doi.org/10.1117/1.JBO.21.2.026010 [S, abstract]; Lee, Chon, Ahn (2019), Optics Express
  27:34382. https://doi.org/10.1364/OE.27.034382 [S, abstract] USAF target and an integrated
  circuit; Wang et al. (2023), "Fourier ptychographic topography", Optics Express 31:11007.
  https://doi.org/10.1364/OE.481712 [S, abstract] NA 0.28 to 0.84, patterned reflective samples.
  Zheng 2021 [S]: reflective LED-array ptychography "is only effective for single-layer
  surfaces".
- Recent long-range work: Xiang et al. (2021) https://arxiv.org/abs/2008.00388 [S] smooth and
  rough objects, 4.5 times; Zhang et al. (2023) https://arxiv.org/abs/2310.14515 [S] 120 m.

**Physics at this rig [I].** Every verified macroscopic case is a planar or near-planar target
at 1 m or more under a laser. A synthetic aperture six times larger has a depth of field 36
times smaller: 53 µm becomes 1.5 µm on a subject several millimetres deep. Rough cuticle under a
laser is the "many phase wraps" case. The lens is already at NA 0.1 from 150 mm, so there is no
small aperture to synthesise from.

**Verdict.** **Does not apply** to opaque three-dimensional specimens.

## 2. Structured illumination for sectioning or depth

### 2.1 Optical sectioning (grid, speckle, HiLo)

**Sources.**

- Neil, Juškaitis, Wilson (1997), Optics Letters 22:1905. https://doi.org/10.1364/OL.22.001905
  [S, abstract] a "single-spatial-frequency grid pattern", "three spatial positions of the
  grid", images "substantially similar to those obtained with confocal microscopes".
- Lim, Chu, Mertz (2008), HiLo, Optics Letters 33:1819. https://doi.org/10.1364/OL.33.001819
  [S, abstract]; Mertz (2011), Nature Methods 8:811. https://doi.org/10.1038/nmeth.1709
  [S, abstract]. Mertz laboratory page https://sites.bu.edu/biomicroscopy/research/hilo/ [S]:
  the signal may be "reflectance, fluorescence, etc."
- Low magnification: Mertz, Kim (2010), J. Biomedical Optics 15:016027.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC2917465/ [S] 1x and 2x macroscope objectives, fields
  2.3 to 8 mm, NA about 0.25, background rejection estimated at 30 to 60 µm for 10 to 20 µm grid
  periods.
- Reflectance, incoherent: Hoffman, DiMarzio (2013), J. Biomedical Optics 18:061216.
  https://doi.org/10.1117/1.JBO.18.6.061216 [S, abstract] sectioning "using an incoherent light
  source in reflectance only". Kang et al. (2018), Current Optics and Photonics 2:568.
  https://koreascience.or.kr/article/JAKO201809242560061.page?lang=en [S] HiLo surface profiles
  at 50x / 0.95.
- Insects: Qian, Dang, Wang, Zhou, Dan, Yao et al. (2019), "Large-scale 3D imaging of insects
  with natural color", Optics Express 27:4845. https://doi.org/10.1364/OE.27.004845
  [S, abstract] a "structured illumination-based approach" giving "580nm lateral resolution
  full-color 3D images" of "centimeter-sized insects". Objective and NA [U].
- Technical surfaces: Yang, Kessel, Häusler (2015), "Better 3D inspection with structured
  illumination: signal formation and precision", Applied Optics. https://arxiv.org/abs/1504.04556
  [S, PDF body as relayed] fringes projected "through a micro objective", contrast maximum found
  in a z-scan; "theoretical height uncertainty of around 200 nm can be achieved with a 5x/0.15
  micro objective and standard video equipment"; "the width of the contrast curves goes with the
  inverse square of the aperture"; optimum fringe frequency "around 1/4th of the cutoff";
  "only three sampling points over the width (FWHM) of the contrast curve are necessary".

**Physics at this rig [I].**

- Section thickness: a pattern at reduced frequency s loses half its modulation at
  a = 2.215. For a pattern defocused once (projected from elsewhere, viewed by this lens): period
  5.3 µm (4 px), full width 75 µm; period 10.6 µm, 100 µm; period 21 µm, 171 µm. These are no
  thinner than the depth of field that natural texture already gives (53 µm). **Sectioning at NA
  0.1 does not buy thinner slices.** It buys two other things: a focus signal that does not need
  the specimen to have texture, and rejection of low-frequency out-of-focus light, which is what
  halos are made of.
- Scaling Yang's figure: 200 nm at NA 0.15 times (0.15 / 0.1)² is about 450 nm of height
  uncertainty at NA 0.1, on a smooth surface, with the pattern projected through the taking lens.
- With sectioned slices, "something is at this depth here" becomes a measurement independent of
  texture, so "nearest surface wins" is a well-posed rule at a bristle. That is the opacity
  estimate the survey's occlusion attempts lacked (Q18). It is how confocal and
  structured-illumination profilers render opaque surfaces [M].
- The obstacle is where the pattern is sharp. All of the above project through the imaging
  objective, so the pattern is in focus exactly where the camera is. A camera lens has no
  illumination port. A projector beside the lens has its own focal plane, tilted against the
  camera's, and a fine pattern (period under 20 µm) is itself in focus over only tens of µm. The
  two planes would stay together only if the subject moved instead of the lens focus.
- Laser speckle as the pattern fails in reflectance [I]: the speckle a lens forms from a
  laser-lit rough surface has full contrast at every focus setting, so it carries no focus cue.
  HiLo's speckle works in fluorescence because emission is incoherent. Reflectance versions use
  incoherent patterns (Hoffman and DiMarzio).

**Failure modes.** Mirror-like cuticle returns no pattern toward the lens except at the specular
angle; transparent membrane returns almost none; pattern residue (stripes) from sway between
phase steps.

**Verdict.** Sectioning through or co-focused with the lens: **long shot** on this rig, because
of the projection path, not the theory. It becomes promising if the stacking axis ever moves the
subject. A coarse side-projected pattern as a texture source: see 2.2.

### 2.2 Projected texture for shape from focus

**Sources.** Noguchi, Nayar (1994), "Microscopic Shape from Focus Using Active Illumination",
ICPR. https://www.cs.columbia.edu/CAVE/publications/pdfs/Noguchi_ICPR94.pdf [S] "A strong
texture is forced on imaged surfaces"; a checkerboard matched to the focus operator, projected
"via the same optics used to image the sample", with crossed polarisers "to minimize
specularities"; no accuracy figure. Nayar, Watanabe, Noguchi (1996), "Real-Time Focus Range
Sensor", IEEE PAMI 18:1186. https://www.cs.columbia.edu/CAVE/publications/pdfs/Nayar_PAMI96.pdf
[S] "512 x 480 depth estimates at 30 Hz with an average RMS error of 0.2%", telecentric, coaxial.

**Physics at this rig [I].** A side projector with a long depth of field paints texture on the
surface; the camera's own defocus then removes the pattern away from focus. A 40 µm period needs
a projector NA of only about 0.013 (pattern sharp over about 3 mm) and is washed out by camera
defocus when the blur circle reaches the period: 0.2 Δz = 40 µm, Δz = 200 µm. So it localises a
textureless surface to a few planes, coarser than textured cuticle localises itself.

**Verdict.** **Long shot**: it helps only where the cuticle is smooth, matte and textureless,
which is rare at 1.3 µm sampling. Fringe triangulation (2.3) uses the same projector better.

### 2.3 Fringe projection (triangulation) with a focus stack

**Sources.**

- Hu, Chen, Feng, Zuo (2020), "Microscopic fringe projection profilometry: A review", Optics and
  Lasers in Engineering 135:106192. https://doi.org/10.1016/j.optlaseng.2020.106192
  [S, abstract only; numbers U].
- Chen, Zhang (2023), "Large depth-of-field microscopic structured-light 3D imaging with focus
  stacking", Optics and Lasers in Engineering 167:107623.
  https://doi.org/10.1016/j.optlaseng.2023.107623 (open copy
  https://par.nsf.gov/servlets/purl/10478433) [S] field "approximately 4 mm x 3 mm with a pixel
  size at the object space of approximately 2.6 μm", depth of field about 2 mm ("approximately
  10 x"), tunable lenses on both camera and projector, focus measured by fringe contrast, stack
  aligned by phase; noise 1.2 µm rms, plane error 5.6 µm rms; depth of field is "limited of the
  projector's DOF".
- Stark, Osadare, Guo, Gentsch, Boettger, Brehm, Franke (2025), "Telecentric stereo 3D imaging
  with isotropic micrometer resolution bridges macro- and microscale in small Lepidopterans",
  Scientific Reports 15:28690. https://pmc.ncbi.nlm.nih.gov/articles/PMC12329043/ [S] two
  telecentric cameras (2.74 µm pixels, effective magnification 1.46) at a 38.5° stereo angle; a
  consumer mini projector reduced to a 10 x 10 mm field with two 75 mm doublets; lateral
  resolution 8.0 µm, axial precision 4.46 µm on a plane; one moth; depth of field obtained only
  by stopping down ("the rather short field-of-depth"); errors grow with slope.
- Yang, Kessel, Häusler (2015) [S]: fringe projection "cannot, generally, measure specular
  surfaces. Moreover, it lacks depth of field". Feng et al. (2018), high-dynamic-range fringe
  projection review, Meas. Sci. Technol. 29:122001. https://doi.org/10.1088/1361-6501/aae4fb
  [D].
- Projectors: TI DLPDLCR2000EVM https://www.ti.com/tool/DLPDLCR2000EVM [S] up to 30 lumens,
  parallel RGB; DLPDLCR230NPEVM https://www.ti.com/tool/DLPDLCR230NPEVM [S] 1080p, 100 lumens,
  works with a Raspberry Pi 4 out of the box; DLPLCR4500EVM https://www.ti.com/tool/DLPLCR4500EVM
  [S] 912 x 1140, binary patterns to 4225 Hz, two trigger lines. Prices [U].

**What it needs.** A small projector with a reducing relay (a reversed camera lens or two
doublets, as Stark did) at 20 to 45° to the lens axis; 4 to 12 phase-shifted frames at perhaps
one focus position in ten; phase unwrapping; a flat reference for calibration.

**Physics at this rig [I].** Height sensitivity is δz = p δφ / (2π tan θ) for fringe period p on
the object and triangulation angle θ. With p = 100 µm, θ = 30° and phase noise of 1/100 fringe,
δz = 1.7 µm; with p = 50 µm, 0.9 µm. The unambiguous range per fringe is p / tan θ = 173 µm, and
focus position resolves the fringe order because depth from focus is good to well under that.
The camera still sees a 100 µm fringe at reduced contrast until its blur circle is about a
period wide, Δz of about ±0.25 to 0.5 mm, so one focus position in five to ten suffices. Chen
and Zhang's 1.2 µm noise at a 2.6 µm pixel is the published number closest to this rig's scale.

**Failure modes.** Mirror-like cuticle and transparent membrane (little diffuse return);
inter-reflection in punctures; shadowing at 30°; hairs; sway between phase steps (0.5 px of
1.34 µm against a 100 µm fringe is 1/150 fringe: tolerable).

**Verdict.** **Promising** for texture-independent depth on matte and satin subjects, at a few
hundred dollars and a real build. Its worth depends on what the depth is for: depth from focus
already exists wherever there is texture, so this pays only if smooth-surface depth turns out to
be the limit of the depth-map products.

### 2.4 Deflectometry for mirror-like surfaces

**Sources.** Knauer, Kaminski, Häusler (2004), SPIE 5457:366. https://doi.org/10.1117/12.545704
[D]. Häusler, Richter, Leitz, Knauer (2008), "Microdeflectometry", Optics Letters 33:396.
https://arxiv.org/abs/0710.4505 [S] "lateral resolution better than 1μm and slope resolution in
the range of 1 mrad"; the uncertainty product "δx · δα = λ/Q"; "an angular range as big as the
aperture of the microscope". Burke et al. (2023), "Deflectometry for specular surfaces: an
overview", Advanced Optical Technologies 12.
https://www.frontiersin.org/journals/advanced-optical-technologies/articles/10.3389/aot.2023.1237687/full
[S] "convex surfaces create very small virtual images even of large reference screens"; a
curved screen "covers a larger solid angle"; focusing on the object costs angular resolution and
focusing on the screen costs surface resolution. Willomitzer et al. (2019)
https://arxiv.org/abs/1907.10700 [S] a phone screen with multiple views.

**Physics at this rig [I].** Coaxial microdeflectometry reaches only slopes inside the aperture
half-angle: 5.7°. A screen beside the lens reaches more, limited by its angular extent
(section 5.4). No deflectometry on a beetle-like object was found [U].

**Verdict.** Coaxial form: **does not apply**. Screen form: folded into 5.4.

### 2.5 Direct and global separation, projector defocus

**Sources.** Nayar, Krishnan, Grossberg, Raskar (2006), ACM TOG 25:935.
https://www.cs.columbia.edu/CAVE/projects/separation/separation.php [S] separation "with just
two images taken with a high frequency binary illumination pattern and its complement" in
theory, 25 in their practice, three with shifted sinusoids; global covers inter-reflection,
subsurface and volumetric scattering. Gupta, Tian, Narasimhan, Zhang (2012), IJCV 98:146.
https://wisionlab.com/wp-content/uploads/2016/09/1DefocusGlobalIJCV.pdf [S] defocus and global
transport both act "as low pass filters on the incident illumination"; "We assume that there is
no camera defocus" (a small camera aperture). Achar, Narasimhan (2014), ECCV.
https://mlanthology.org/eccv/2014/achar2014eccv-multi [S]. Zhang, Nayar (2006), ACM TOG 25:907.
https://doi.org/10.1145/1141911.1141974 [S, abstract]. Moreno-Noguer, Belhumeur, Nayar (2007),
ACM TOG 26:67. https://doi.org/10.1145/1276377.1276461 [S, abstract].

**Physics at this rig [I].** The published theory excludes camera defocus by stopping the camera
down. Here camera defocus is the dominant low-pass, so with a pattern sharp on the surface the
"direct" image is the in-focus, single-scattered part and the "global" image is subsurface glow
plus everything out of focus. That would give a crisper rendering of pale translucent cuticle
and wing veins, and is the same measurement as 2.1 seen from the graphics side. It shares 2.1's
obstacle (a fine pattern must be sharp where the camera is focused).

**Verdict.** **Long shot**; rides on a projector bought for 2.3.

## 3. Focal-stack inversion with an occlusion-aware formation model

**Sources: the classical results.**

- Hasinoff, Kutulakos (2007), "A Layer-Based Restoration Framework for Variable-Aperture
  Photography", ICCV. https://people.csail.mit.edu/hasinoff/pubs/hasinoff-aperture-2007.pdf [S]
  Images at several apertures with focus fixed (f/8, f/4, f/2). The scene is K fronto-parallel
  layers; the image is the sum over layers of (A_k L_k) blurred by B_k, each attenuated by the
  product of (1 - A_k' * B_k') over nearer layers: "defocusing each scene layer independently,
  and combining the results using image compositing". Additive models cause "serious artifacts
  at depth discontinuities" and "erroneous spill from the occluded background layer". Binary
  mattes, Gaussian blur, hidden radiance in-painted; 500 x 333 px; nothing on thin structures.
- Hasinoff, Kutulakos (2006 ECCV; 2009 IJCV 81:82), "Confocal Stereo".
  https://people.csail.mit.edu/hasinoff/pubs/hasinoff-confocal-preprint-2009.pdf [S] "as the
  lens aperture varies, the pixel intensity of a visible in-focus scene point will vary in a
  scene-independent way". 13 apertures by 61 focus settings; alignment to "approximately 0.15
  pixels"; depth "at the resolution of individual strands of hair", where 3 x 3 variance depth
  from focus "exhibits thick 'halo' artifacts and fails to detect most of the foreground
  strands". Stated failure: constancy "does not hold exactly for pixels that are both near an
  occlusion boundary and correspond to the occluded surface because the assumption of a
  fully-visible aperture breaks down". The word "diffraction" does not occur.
- Jacobs, Baek, Levoy (2012), "Focal Stack Compositing for Depth of Field Control", Stanford
  report 2012-1. https://graphics.stanford.edu/papers/focalstack/ [S] halos are "the
  manifestation of the 'double-counting' of rays"; the fix constrains the focus map so that no
  two composite pixels are "collinear with a point on the aperture", at the price of
  "blurriness near depth edges"; with a focus and aperture block, "we should reduce the aperture
  near occlusion boundaries".
- Vaish, Szeliski, Zitnick, Kang, Levoy (2006), CVPR.
  https://graphics.stanford.edu/papers/sap-recons/ [S] with 81 views, median and entropy costs
  see through occluders up to about 50 % occlusion; a single lens gives a 3-D stack, not a 4-D
  light field, which "prevents us from using robust cost functions based on medians and
  entropy".
- Schechner, Kiryati (2000), IJCV 39:141.
  https://webee.technion.ac.il/~yoav/publications/dfdstereot2a.pdf [S] focus methods "do not
  avoid the occlusion problem any more than triangulation techniques, but they are more stable".
- Asada, Fujiwara, Matsuyama (1998), IEEE PAMI 20:155. https://doi.org/10.1109/34.659933 [S,
  as described by Hasinoff 2007] the exact model back-projects a cone and integrates unoccluded
  radiance, "computationally intensive". Favaro, Soatto (2003), "Seeing beyond occlusions",
  CVPR. https://doi.org/10.1109/CVPR.2003.1211519 [S, record]. McGuire et al. (2005), "Defocus
  video matting", ACM TOG 24:567. https://doi.org/10.1145/1073204.1073231 [S, abstract].
- Levin, Durand (2010) (in the first survey): [S] the prior is "violated by occlusion boundaries
  and when the scene is non-Lambertian". Blocker, Chun, Fessler (2018)
  https://web.eecs.umich.edu/~fessler/papers/files/proc/18/web/blocker-18-lrp.pdf [S] the only
  stack-to-light-field method opened that targets occlusion, on a simulated two-disc scene.

**Sources: differentiable and learned.**

- Ikoma, Nguyen, Metzler, Peng, Wetzstein (2021), ICCP.
  https://www.computationalimaging.org/publications/deepopticsdfd/ [S] linear models "do not
  model defocus blur at occlusion boundaries accurately"; theirs quantises depth into layers and
  alpha-composites, "a more faithful approximation of a raytraced ground truth image".
- Xin, Wadhwa, Xue, Barron, Srinivasan, Chen, Gkioulekas, Garg (2021), ICCV.
  https://arxiv.org/abs/2110.05655 [S] fits a multiplane image (12 layers of colour and alpha)
  to one dual-pixel capture by optimisation: "10,000 iterations ... takes 2 hours on an Nvidia
  Titan RTX GPU"; ground truth from a 36-slice focus stack.
- Wang, Serrano, Pan, Wolski, Chen, Myszkowski, Seidel, Theobalt, Leimkühler (2023), "An
  Implicit Neural Representation for the Image Stack: Depth, All in Focus, and High Dynamic
  Range", ACM TOG 42(6). https://taf.mpi-inf.mpg.de [S] neural fields for breathing flow, depth,
  all-in-focus colour and tone response around "a differentiable thin lens model"; takes focal
  or exposure stacks. Occlusion handling and limits are not stated on the page [U].
- Kang, Zhang, Yu, Ji (2023; Nature Machine Intelligence 2024). https://arxiv.org/abs/2307.03812
  [S] one widefield z-stack in, structure and wavefront out, self-supervised. Lin et al. (2023;
  IEEE PAMI 2025), "Learning Lens Blur Fields". https://arxiv.org/abs/2310.11535 [S] a small
  network models the point spread over image position, focus and depth, fitted from focal
  stacks.
- Radiance fields and Gaussian splats with a finite aperture (DoF-NeRF
  https://arxiv.org/abs/2208.00945, Deblur-NeRF https://arxiv.org/abs/2111.14292, DOF-GS
  https://arxiv.org/abs/2405.17351, CoCoGaussian https://arxiv.org/abs/2412.16028, Cinematic
  Gaussians https://arxiv.org/abs/2406.07329, DoF-Gaussian https://arxiv.org/abs/2503.00746)
  [S]: every one opened needs posed multi-view input; none reports thin-structure results;
  DOF-GS uses 13 to 39 GB at 1200 x 800 to 2400 x 1600.
- Learned depth and all-in-focus from stacks: AiFDepthNet https://arxiv.org/abs/2108.10843,
  differential focus volume https://arxiv.org/abs/2112.01712, Si et al. 2023
  https://arxiv.org/abs/2303.10752 [S]. Small stacks, small images.

**What it needs.** No hardware: the stack, a stopped-down guide frame (survey section 5.1, N5)
as the opacity prior, a measured kernel (13.4) and GPU hours per tile.

**What the literature says about bristles and see-through.**

1. The artefact is the linear model's fault. Any merge that treats the image as a sum of
   independently blurred depths leaks the occluded background (Hasinoff 2007, Ikoma 2021).
2. Halos are double-counted rays, and the stated cure is geometric: a focus map that respects
   the aperture cone, or **a smaller aperture near occlusion boundaries** (Jacobs 2012). This is
   the published form of the survey's guide-stack idea (N5, N8).
3. A second axis identifies the affected pixels. An in-focus, unoccluded point keeps its
   calibrated intensity as the aperture changes; an occluded background point does not
   (Hasinoff 2009). The break in constancy is the see-through signature.
4. A focal stack alone cannot use the robust "see through the occluder" statistics of a camera
   array, because it has three dimensions, not four (Vaish 2006).
5. What works in publications is an explicit layered model with alpha, solved by optimisation,
   at sizes thousands of times smaller than a 61 MP, 200-plane stack.

**Physics at this rig [I].**

- See-around: a bristle of width d is fully seen around once the blur circle exceeds it,
  0.2 Δz > d: a 10 µm bristle from 50 µm (one depth of field) behind it, a 50 µm seta from
  250 µm. Focused on the background, the bristle is a veil that blocks about 4 d / (π 0.2 Δz) of
  the cone: 13 % for a 10 µm bristle 0.5 mm in front. The background is seen at 87 % contrast
  "through" it, which a detail-seeking merge keeps.
- Confocal constancy is a per-pixel, geometric-optics property. Here the diffraction spot is
  4.5 px across wide open and about 17 px at f/22 (N_eff about 51), so the intensity of any
  textured pixel changes with aperture whether or not it is occluded. The per-pixel trick that
  resolved hair strands in Hasinoff's 85 mm f/1.2 setup is **broken by diffraction at this
  magnification**; it survives only on images low-passed to the small aperture's resolution.
- The published layered models use thin-lens discs or Gaussians. At 1.3 µm sampling the blur
  must be the wave-optical defocused point spread, or the fit will put its model error exactly
  where the bristle is (7 px wide). A lens blur field fitted from the calibration slide (Lin et
  al.) is the right kernel source.
- Compute: Xin's fit took 2 GPU-hours for 12 layers on one phone image. Whole-frame inversion of
  a 61 MP, 200-plane stack is out of reach; a 512 px, 30 to 40 plane tile around a flagged
  bristle crossing is the same size as the published problems.

**Failure modes.** Occluder and background of the same colour (as Liu et al.); a gap under one
depth of field; glints (non-Lambertian, section 5.2); in-painted background that was never seen.

**Verdict.** Whole-image inversion: **does not apply** (scale). Tile-wise layered fit at flagged
bristle crossings, with the stopped-down frame supplying the opacity prior and a measured kernel:
**promising**, and it is the only published route that renders the correct central view.
Confocal stereo proper: **long shot** (diffraction, 13 apertures on every plane, 0.15 px
alignment per aperture). Radiance-field and splat models: **do not apply** to a single-view
stack.

## 4. Aperture as a measurement axis

**Sources.**

- Hasinoff, Kutulakos (2008 ECCV; 2011 IEEE PAMI 33:2203), "Light-Efficient Photography".
  https://people.csail.mit.edu/hasinoff/pubs/hasinoff-lightefficient-preprint-2011.pdf [S]
  With a continuously variable aperture the optimal sequence has "sequential DOFs whose tuples
  all have the same aperture"; "The most light-efficient way to span a given DOF ... is to use
  images whose DOFs are very narrow". With discrete apertures, an integer programme. A per-shot
  overhead shortens the optimal sequence. Measured: 14 photos at f/1.2 in 70 ms against 800 ms
  at f/16; "11.9x and 2.5x" on two cameras; 3.6x with a 17 ms overhead. Thin lens, a fixed blur
  criterion, a fixed exposure level; "diffraction" does not occur.
- Hasinoff, Kutulakos, Durand, Freeman (2009), "Time-Constrained Photography", ICCV.
  https://people.csail.mit.edu/hasinoff/timecon/ [S] "read noise leads to a penalty for each
  photo ... photon noise does not penalize multiple shots"; with zero additive noise the optimum
  is "as many photos as overhead allows"; "Multi-shot standard camera outperforms single-shot
  extended-DOF cameras"; at one budget, 1 photo 17.5 dB, 8 photos 21.8 dB, 30 photos 20.1 dB;
  "we ignore occlusion of defocus blur at depth discontinuities".
- Kutulakos, Hasinoff (2009), "Focal Stack Photography", MVA.
  https://people.csail.mit.edu/hasinoff/pubs/hasinoff-focalstack-2009.pdf [S] "dense
  wide-aperture focal stacks confer a significant advantage"; its model "takes diffraction into
  account".
- Levin, Hasinoff, Green, Durand, Freeman (2009), SIGGRAPH.
  https://people.csail.mit.edu/hasinoff/pubs/LevinEtAl09-lattice.pdf [S] only a 3-D manifold of
  the 4-D spectrum carries focus; focal sweep and wavefront coding fall below the bound; pure
  geometric optics; assumptions "violated by highly specular objects or at occlusion
  boundaries".
- Cossairt, Gupta, Nayar (2013), IEEE TIP 22:447. https://doi.org/10.1109/TIP.2012.2216538
  [S, abstract] coded cameras "do not provide a significant performance advantage" in bright
  light, because decoding amplifies noise.
- Schechner, Kiryati (2000) [S]: depth sensitivities of focus methods "are not different than
  those of stereo ... having the same physical dimensions"; "the disparity is equal to the size
  of the blur kernel". Green et al. (2007), "Multi-aperture photography"
  https://people.csail.mit.edu/green/multiaperture/ [S]; Tang et al. (2017)
  https://www.dgp.toronto.edu/WildDFD/ [S].

**What it needs.** Nothing new: the aperture command and the aperture series already on disk.

**Is "wide open, many planes" provably optimal?** Under Hasinoff and Kutulakos' assumptions,
yes: the count of planes grows with aperture diameter D and the exposure per plane falls as
1/D², so total time falls as 1/D [I from their setup], and the theorem says use one aperture,
the widest, and as many narrow slices as it takes. Two of their assumptions fail here, in
opposite directions [I]:

- A per-shot overhead moves the time optimum toward fewer, slower frames. This rig has a large
  one (a 4.3 s floor per plane against 1 s of exposure). Capture time is cheap, so this does not
  matter.
- They ignore diffraction. Stopping down here lowers the cutoff in proportion, so for quality
  the case for wide open is stronger than their theorem.

**What the theory says about the step [I].** In their model the step is the depth of field for a
chosen blur diameter. In wave optics, the worst case (a subject point half a step from the
nearest plane) keeps this fraction of mid-band modulation (s = 1):

| Step | Step / depth of field | Worst-case factor at 4 px period |
| --- | --- | --- |
| 55 µm | 1.0 | 0.70 |
| 40 µm | 0.75 | 0.83 |
| 27 µm | 0.5 | 0.92 |
| 20 µm | 0.38 | 0.96 |
| 11 µm | 0.2 | 0.99 |

Below about a third of the depth of field there is nothing left to gain in sharpness, and
because photon noise does not penalise splitting, extra planes are neutral for noise if the
merge pools neighbours. That agrees with the survey's measured rejection of "a finer focus step
for detail or noise" (14.3) and can inform the owner's open step decision (14.1). For depth
alone, Yang, Kessel and Häusler's rule is three samples across the focus curve's width, which at
mid band is a step of 25 to 33 µm.

**Splitting exposure [I].** The body's median site holds about 75 electrons at 1 s (survey N14).
Splitting one exposure in two adds one more read: with a read noise of about 2 electrons [U for
this body] the noise rises about 3 %. So the rig sits where Hasinoff 2009 says more, shorter
frames cost almost nothing, which supports lucky members and exposure tiers.

**Two apertures as a depth cue.** The stereo equivalence gives the available precision:
σ_z = σ_x / (2 NA). A lateral precision of 0.05 px (0.067 µm) gives 0.34 µm; 0.2 px gives
1.3 µm. Sub-plane depth is there to be had on textured surfaces (section 8).

**Verdict.** The theory **confirms the present design** (wide open, dense, photon-limited) and
nothing needs building. Aperture bracketing on every plane (confocal stereo): **long shot**. The
aperture as an occlusion detector on low-passed data: **promising**, with files already on disk.

## 5. Specular highlights as information

### 5.1 Glints and image pairs as blur probes

**Sources.**

- Hu, Cho, Wang, Yang (2014), "Deblurring Low-light Images with Light Streaks", CVPR.
  https://www.cv-foundation.org/openaccess/content_cvpr_2014/papers/Hu_Deblurring_Low-light_Images_2014_CVPR_paper.pdf
  [S] a streak is the kernel convolved with a small disc source, then clipped; the best streak
  needs a source "well in-focus", small and "well separated"; deconvolution "on a large
  saturated region" fails even with the true kernel. Hua, Low (2011), ICIP.
  https://www.comp.nus.edu.sg/~lowkl/publications/interactive_deblurring_icip2011.pdf [S].
- Yuan, Sun, Quan, Shum (2007), "Image deblurring with blurred/noisy image pairs", SIGGRAPH.
  https://cse.hkust.edu.hk/~quan/publications/yuan-deblur-siggraph07.pdf [S] the example pair is
  "1 second, and ISO 100" blurred with "1/100 second, and ISO 1600" noisy; a shift between the
  shots "only results in an offset of the kernel". Later pair methods: LSD2
  https://arxiv.org/abs/1811.09485 [S], D2HNet https://arxiv.org/abs/2207.03294 [S].
- Joshi, Szeliski, Kriegman (2008), "PSF estimation using sharp edge prediction", CVPR.
  http://neelj.com/projects/psf_estimation/ [S] sub-pixel, spatially varying, per-channel
  kernels from edges of all orientations. Cho, Wang, Lee (2011), ICCV.
  https://doi.org/10.1109/ICCV.2011.6126280 [S, abstract] saturation causes "severe ringing"
  even with an accurate kernel.
- Sinusoidal vibration: Wulich, Kopeika (1987), Optical Engineering 26:529.
  https://doi.org/10.1117/12.7974110 [S] "High vibration frequency MTF is known. Low vibration
  frequency MTF is a random process". Du et al. (2016), J. Optical Society of Korea 20:762.
  https://doi.org/10.3807/JOSK.2016.20.6.762 [S] the transfer is "based on a Bessel function of
  the first kind". Hadar, Dror, Kopeika (1994), Optical Engineering 33:566.
  https://doi.org/10.1117/12.153186 [S] measured agreement "justifies implementation in image
  restoration".

**Physics at this rig [I].**

- The rig already shoots Yuan's pair: a 1 s group (blurred by sway, clean) and a 1/60 s group
  (peak smear 12 px/s x 1/60 s = 0.2 px, noisy) on every second plane.
- The kernel has a known form. With the exposure spanning 2.6 sway cycles, it is close to the
  arcsine density along one axis, with transfer J0(2π f A). Two numbers per plane (amplitude and
  axis) fit it, from the ratio of the two groups' spectra over all texture; glints help only
  where they are small and unclipped in the short frame.
- Values: at 0.4 px rms the factor is 0.81 / 0.56 / 0.35 at 0.25 / 0.4 / 0.5 cycles/px; at
  0.6 px rms it is 0.60 / 0.15 and passes through zero near 0.45 cycles/px. A zero cannot be
  deconvolved.
- That is where the short group earns its keep. It has 1/60 of the light: 0.13 of the long
  group's amplitude signal-to-noise where photon noise dominates, and about 0.07 on the dark
  body, where 1/60 s collects about one electron and read noise takes over (2 electrons
  assumed [U]). Along the sway axis at 0.6 px rms and 0.4 cycles/px the long group retains
  0.15. **On the worst planes the short group carries about as much fine detail along the sway
  axis as the long one in the brighter parts, about half as much on the dark body**, and all of
  it near the zero. A noise-weighted fusion of the two in the frequency domain, with the fitted
  kernel, is the optimal linear use of both. At 0.4 px rms the long group retains 0.56 and the
  short group adds under 3 % in amplitude: not worth doing.
- One trap: the short frame is sheared by the rolling readout (section 11), so it must be
  registered with a row-dependent term before any ratio is taken.

**What it needs.** Nothing new: the long and short groups already on disk.

**Failure modes.** Deconvolution was measured harmful on the A7C II (survey 14.3, M115) and is
only a hypothesis on the A7CR; a known kernel changes the case but not the risk of ringing
beside pinned samples. All of this is moot once flash or the rigid frame removes the blur.

**Verdict.** **Promising, transitional**: software only, on files already on disk, and useful
as a per-plane sway instrument even if the restoration is never shipped.

### 5.2 A glint is a virtual image at another depth

**Sources.**

- Oren, Nayar (1997), "A theory of specular surface geometry", IJCV 24:105.
  https://cs.columbia.edu/CAVE/publications/pdfs/Oren_IJCV96.pdf [S] "a virtual feature is the
  reflection by a specular surface of another physical scene point"; for a sphere it converges
  "exactly midway between the center of the sphere and its surface".
- Swaminathan, Kang, Szeliski, Criminisi, Nayar (2002), ECCV.
  https://cs.columbia.edu/CAVE/publications/pdfs/Swaminathan_ECCV02.pdf [S] for a distant source
  "dV = ρ/2 sec θ ... the virtual image sits at the focal point behind (or in front of) the
  reflector for head-on viewing condition, and further away for tilted surfaces".
- Muryy, Welchman, Blake, Fleming (2013), PNAS 110:2413.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC3568321/ [S] the virtual surface "generally falls
  behind the true surface for convex surfaces and in front for concave surfaces"; "the lower the
  curvature, the further the virtual surface is from the true surface".
- Zisserman, Giblin, Blake (1989) https://www.robots.ox.ac.uk/~vgg/publications/1989/Zisserman89/
  [S]; Blake, Brelstaff (1988) https://doi.org/10.1109/CCV.1988.590016 [S, record].
- Focus: Burke et al. (2023) [S] the reflection and the surface are not in focus together.
  Kumar G., Sahay (2017), ICCV Workshops.
  https://openaccess.thecvf.com/content_ICCV_2017_workshops/papers/w10/G._Accurate_Structure_Recovery_ICCV_2017_paper.pdf
  [S] shape from focus gives "erroneous estimates ... at specular regions as image intensities
  are saturated"; it blames saturation and in-paints. Tao et al. (2016), IEEE PAMI 38:1155.
  https://cseweb.ucsd.edu/~ravir/specular_final.pdf [S] light-field point consistency "is a poor
  metric for glossy surfaces".
- **Not found**: any paper that models a highlight focusing at a different depth from its
  surface in focus stacking, depth from focus or microscopy (two searches and the reviews
  opened).

**Physics at this rig [I].** A glint on smooth cuticle is the lamp's image, formed by the
surface acting as a mirror of radius ρ, lying ρ/2 behind a convex surface and ρ/2 in front of a
concave one (a puncture).

| Local radius | Focus offset | In depths of field | Glint disc when the surface is in focus |
| --- | --- | --- | --- |
| 20 µm (micro-sculpture, bristle) | 10 µm | 0.2 | 2 µm, 1.5 px |
| 50 µm | 25 µm | 0.5 | 5 µm, 4 px |
| 200 µm | 100 µm | 1.9 | 20 µm, 15 px |
| 1 mm (a small elytron) | 0.5 mm | 9 | 100 µm, 74 px |
| 3 mm | 1.5 mm | 28 | 300 µm, 223 px |

The disc is NA x ρ across when the pupil is filled. So on a smooth beetle the highlight can
never be sharp in the plane where the cuticle under it is sharp, and the plane where it is sharp
shows the cuticle hopelessly blurred. This is the rig's "glint focusing at a different depth
from the surface", "blur at glints", and the survey's measured "0.45 of peak at 5 planes"
(Q20). A fibre tip 5 mm across at 100 mm images to 5 x (0.5 / 100) = 25 µm (19 px) for
ρ = 1 mm: a sharp glint is a small picture of the lamp.

**What follows.**

- The correct central view shows the small sharp lamp image *added to* the sharp cuticle:
  specular and diffuse light add. That is a two-layer additive problem, the one Schechner,
  Kiryati and Basri posed for semi-reflections (first survey), and it is well conditioned
  whenever the offset is many depths of field, which is exactly when it matters.
- The short-exposure group is the specular layer's own stack: unclipped and bright only near
  the glint's focus. Fuse the body from the long groups with glint sites censored, fuse the
  specular layer from the short groups at its own depth ("brightest in the short group", Q20),
  and add. Develop then has a physical glare layer with its own tone curve.
- The depth map at a glint is the virtual depth, not the surface. It should be masked there,
  and it explains confident-wrong depths on smooth subjects.
- By-product: ρ = 2 x offset x cos θ at every glint, with sign (convex or concave). A sparse
  curvature map from data already captured.
- Alignment on dark glinting subjects: a glint whose reflected beam fills only part of the
  pupil, off centre, moves sideways as focus changes (the principle of phase-detection
  autofocus), and its disc is centred on a point at another depth. Glints are therefore
  outliers for a similarity fit and belong in the mask.

**What it needs.** Nothing new: the short groups already taken on every second plane.

**Failure modes.** Small-radius glints (under about 100 µm) are inside a depth of field of the
surface and need no special treatment; astigmatic surfaces give two line foci; a glint that
under-fills the pupil blurs less than the table says (the survey's aperture series saw bright
sites fall to 0.6 by f/16 to f/22, which is this effect or a mix).

**Verdict.** **Promising**, software only, and apparently unpublished for focus stacks.

### 5.3 Separating specular from diffuse without polarisers

**Sources.** Shafer (1985), Color Research and Application 10:210.
https://doi.org/10.1002/col.5080100409 [S, abstract] interface and body reflection. Tan, Ikeuchi
(2005), IEEE PAMI 27:178. https://doi.org/10.1109/TPAMI.2005.36 [S, abstract]. Yang, Wang,
Ahuja (2010), ECCV. https://doi.org/10.1007/978-3-642-15561-1_7 [S]. Artusi, Banterle,
Chetverikov (2011), Computer Graphics Forum 30:2208. https://vcg.isti.cnr.it/Publications/2011/ABC11/
[S] the dichromatic model needs "an opaque inhomogeneous medium with one significant interface"
and a surface that "does not have fluorescent and thin film properties". Healey (1989), JOSA A
6:920. https://doi.org/10.1364/JOSAA.6.000920 [S, abstract] "a unichromatic reflection model is
a useful approximation for metals". Tominaga (1994), Color Research and Application 19(4).
https://doi.org/10.1002/col.5080190408 [S, abstract] "metals that have only the interface
reflection". Feris, Raskar, Tan, Turk (2006), J. Brazilian Computer Society 12:35.
https://doi.org/10.1007/BF03192386 [S] highlights reduced from several light positions. Lamond,
Peers, Ghosh, Debevec (2009), ICCP. https://doi.org/10.1109/ICCPHOT.2009.5559012 [S, abstract]
separation rests on "the low-pass filtering nature of diffuse reflections". Wen, Zheng, Lu
(2021), IEEE TIP. https://doi.org/10.1109/TIP.2021.3104188 [S, abstract] colour methods are
"unstable when the illumination color is close to the surface color".

**Physics at this rig [I].** Colour-based separation assumes the highlight has the lamp's colour
and the body has its own. A structurally coloured or metallic beetle has no such split: its
colour *is* an interface reflection from a multilayer (the literature's thin-film and metal
exclusions). The method would call the green "diffuse" and remove only the white overtone. It
fits pigmented matte subjects (a weevil's scales) with white glints. Separation by several light
positions (highlights move, body stays) is the survey's direction channels (R7). Separation by
exposure does not exist: exposure changes the scale, not the mixture.

**Verdict.** Colour-based: **does not apply** to metallic and iridescent subjects; usable on
matte pigmented ones. Circular polarisation does this job for scarabs (section 9.1).

### 5.4 Shape and reflectance from specularities with a controlled light

**Sources.**

- Ma, Hawkins, Peers, Chabert, Weiss, Debevec (2007), EGSR.
  https://diglib.eg.org/handle/10.2312/EGWR.EGSR07.183-194 [S] "four spherical gradient
  illumination patterns" give a normal map; specular normals carry the fine detail.
- Francken, Cuypers, Mertens, Gielis, Bekaert (2008), CVPR.
  https://doi.org/10.1109/CVPR.2008.4587782 [S, abstract] "only requires a simple LCD monitor
  and a digital camera", coded illumination, "only a handful of images". Chen, Goesele, Seidel
  (2006), "Mesostructure from specularity", CVPR. https://doi.org/10.1109/CVPR.2006.182
  [S, abstract] works on "translucent, low albedo, and highly specular objects". Aittala,
  Weyrich, Lehtinen (2013), ACM TOG. https://doi.org/10.1145/2461912.2461978 [S, abstract] "an
  LCD display, an SLR camera", no moving parts.
- Ghosh et al. (2009), Computer Graphics Forum 28:1161.
  https://doi.org/10.1111/j.1467-8659.2009.01493.x [S, abstract] roughness from "only three
  second order spherical gradients". Ghosh et al. (2010), SIGGRAPH Asia.
  https://doi.org/10.1145/1866158.1866163 [S, abstract] circularly polarised illumination gives
  albedos, index and roughness.
- Nam, Lee, Wu, Gutierrez, Kim (2016), "Simultaneous acquisition of microscale reflectance and
  normals", ACM TOG 35:185. http://vclab.kaist.ac.kr/siggraphasia2016p2/ [S] the nearest
  published instrument to this rig: "374 white LEDs" on a 40 mm printed hemisphere, a 5:1 macro
  lens at 41 mm, "620 nm per pixel", depth of field "less than 100 um", "three thousand
  snapshots per object", lights "in 7-degree intervals" with a hole of about 20° at the zenith,
  a machine-vision camera because a DSLR's shutter vibrates. Flat samples, no focus stacking.

**What it needs.** A small HDMI panel on the Pi beside the lens (about $40 to $70 [U]) or a
phone as a first test; 4 to 8 patterns per placement (full, x and y gradients and their
inverses); two or three placements.

**Physics at this rig [I].**

- A normal tilted by α sends the camera's ray to 2α from the lens axis. A panel covering polar
  angles 20° to 80° serves tilts of 10° to 40° in its azimuth range. The lens barrel hides
  the smallest tilts, under roughly 10° (half the barrel's half-angle seen from the subject; the
  working distance is not on record [U]), unless a beam splitter fills the hole. Burke's
  caution holds: convex surfaces image a large screen very small, so coverage, not resolution,
  is the limit.
- Exposure: the camera sees the panel's luminance in the mirror. A 500 cd/m² panel at N_eff 13
  and ISO 100 exposes in about 0.04 s at full reflectance, 0.2 s at 20 %, 0.9 s at 5 %. Diffuse
  parts of the subject get far less light from a panel than from the fibre lamp, which is fine:
  this channel is for the specular component.
- The panel also acts as a large soft source (glints become sheens, the survey's R10), and an
  LCD's light is linearly polarised, which an analyser can use or must respect.
- The reflection is in focus at the virtual depth (5.2), but a smooth gradient has no detail to
  lose, so capture at the surface plane works.

**Failure modes.** Rough or scaled cuticle spreads the reflection (the gradient method then
returns a blurred normal and Ghosh's second-order patterns return roughness); inter-reflection
in deep punctures; coverage holes.

**Verdict.** **Promising** for mirror-like and satin beetles: normals where depth from focus has
nothing to hold, plus a programmable soft box, for under $100.

### 5.5 Rendering and tone for sparkle and iridescence

**Sources.** Belcour, Barla (2017), ACM TOG 36(4). https://hal.science/hal-01518344 [S, abstract]
thin films over a rough base. Guillén et al. (2020), ACM TOG 39(6).
https://doi.org/10.1145/3414685.3417782 [S, abstract]. Yan et al. (2014), ACM TOG 33(4).
https://rgl.epfl.ch/publications/Yan2014Rendering [S] "the energy is concentrated in tiny
highlights that take up a minuscule fraction of the pixel". Meylan, Daly, Süsstrunk (2007),
SPIE 6492. https://doi.org/10.1117/12.706472 [S, abstract] a tone scale "that focuses on the
representation of specular highlights", from a diffuse and specular segmentation. Didyk et al.
(2008), Computer Graphics Forum. https://doi.org/10.1111/j.1467-8659.2008.01265.x [S, abstract].
Spencer et al. (1995), SIGGRAPH. https://doi.org/10.1145/218380.218466 [S, abstract] glare
"can substantially increase the 'perceived' dynamic range". Nothing was found on tone mapping
sparkle in photographs.

**For this rig [I].** The display literature tones speculars separately after *guessing* which
pixels are specular. A physically separated specular layer (5.2 or 9.1) removes the guess. It
is design guidance for Develop, not an experiment.

### 5.6 Goniometric and reflectance capture of insect cuticle

**Sources.** Stavenga, Wilts, Leertouwer, Hariyama (2011), Phil. Trans. R. Soc. B 366:709.
https://pmc.ncbi.nlm.nih.gov/articles/PMC3049007/ [S] jewel beetle elytra: "100-150 nm broad
reflectance bands, peaking at about 530 and 700 nm", shifting shorter and becoming "highly
polarized" obliquely; index 1.6 to 1.7. Stavenga et al. (2009), imaging scatterometry, Optics
Express 17:193. https://doi.org/10.1364/OE.17.000193 [S, abstract]. Vukusic, Stavenga (2009),
J. R. Soc. Interface 6:S133. https://pmc.ncbi.nlm.nih.gov/articles/PMC2706471/ [S] methods
review. Seago et al. (2009), J. R. Soc. Interface 6:S165.
https://pmc.ncbi.nlm.nih.gov/articles/PMC2586663/ [S] multilayers, photonic crystals, gratings.
Månefjord et al. (2022), Rev. Sci. Instrum. https://doi.org/10.1063/5.0095133 [S, abstract]
BIOSPACE: multiplexed LEDs from ultraviolet to near infrared with motorised angles and
polarisers.

**For this rig [I].** A fixed view with moving lights samples one slice of the reflectance
function. That is enough for a look (hue against light elevation per pixel) and not for a
measurement.

**Verdict.** **Long shot** as measurement; free as a by-product of direction channels.

## 6. Multi-frame super-resolution and deblurring with known sub-pixel motion

**Sources.**

- Delbracio, Sapiro (2015), "Burst Deblurring: Removing Camera Shake Through Fourier Burst
  Accumulation", CVPR.
  https://www.cv-foundation.org/openaccess/content_cvpr_2015/papers/Delbracio_Burst_Deblurring_Removing_2015_CVPR_paper.pdf
  [S] a "weighted average in the Fourier domain, with weights depending on the Fourier spectrum
  magnitude", exponent p = 11; it assumes "each image in the burst is generally blurred
  differently"; it does no inversion. The video version (IEEE TCI 1:270,
  https://arxiv.org/abs/1509.05251) [S]: where frames carry the same content "the algorithm will
  not do any blur removal".
- Garrel, Guyon, Baudoz (2012), PASP 124:861. https://doi.org/10.1086/667399 [S] selection per
  spatial frequency; Mackay (2013) https://arxiv.org/abs/1303.5108 [S]; Fruchter, Hook (2002),
  "Drizzle", PASP 114:144. https://arxiv.org/abs/astro-ph/9808087 [S].
- Limits: Lin, Shum (2004), IEEE PAMI 26:83.
  https://zhouchenlin.github.io/Publications/2004-TPAMI-SR.pdf [S] "The practical limit is 1.6
  ... The theoretical limit is 5.7". Baker, Kanade (2002), IEEE PAMI 24:1167.
  https://doi.org/10.1109/TPAMI.2002.1033210 [S]. Robinson, Milanfar (2006), IEEE TIP 15:1413.
  https://doi.org/10.1109/TIP.2006.871079 [S]; (2004), IEEE TIP 13:1185.
  https://doi.org/10.1109/TIP.2004.832923 [S]. Lecouat, Ponce, Mairal (2021), ICCV.
  https://arxiv.org/abs/2104.06191 [S] "aliasing is an ally in this setting".
- Measured sensor shift: Kasson on the A7R IV (first survey; [S-x]): sixteen-shot "buys us no
  resolution at all" in cycles/mm, less aliasing. Kasson, GFX 100S [S-x]
  https://blog.kasson.com/gfx-100s/fujifilm-gfx-100s-pixel-shift: MTF50 3001 against 2477
  cycles per picture height (plus 21 % for four times the pixels); extinction "about the same,
  but there is far less aliasing". DPReview, A7R IV [S]
  https://www.dpreview.com/reviews/sony-a7r-iv-review/7: four-shot is "without increasing
  spatial resolution"; sixteen-shot shows "odd cross-hatching artifacts".
- Low-frequency vibration: Wulich, Kopeika (1987) [S] plots of the number of frames needed for a
  "lucky shot"; "The probability of achieving higher resolution improves noticeably as relative
  exposure time is decreased."

**What it needs.** Nothing new: the camera's sixteen-shot mode and one stack with the converter
off.

**What limits the gain near the diffraction limit [I].** Super-resolution recovers what is
aliased. With the converter at 2.8x, green's cutoff is 0.546 cycles/px against a four-shot
Nyquist of 0.5: the aliased band is 0.5 to 0.546, where lens and pixel together pass under
2 %. Red's cutoff
(0.46) is inside Nyquist. Blue at 450 nm reaches 0.64, with about 8 % modulation at Nyquist
(diffraction 0.12 times pixel aperture 0.64). So at 2.8x there is nothing for super-resolution
to find except a little blue; four-shot is the right mode, and sixteen-shot buys alias
suppression. This matches both measured reports above.

**Sixteen shots on the bare lens: a refinement of the survey's N10 [I].** The converter does
not change the object-side NA, so both routes face the same diffraction, and sixteen shots at
1.4x sample the object at the same 1.34 µm pitch as four shots at 2.8x. The difference is the
pixel's own aperture, which is twice as large on the object without the converter:

| Object frequency | Bare lens, sixteen-shot (diffraction x pixel) | Converter, four-shot |
| --- | --- | --- |
| 0.15 cycles/µm | 0.54 x 0.75 = 0.41 | 0.54 x 0.94 = 0.51 |
| 0.20 | 0.40 x 0.59 = 0.24 | 0.40 x 0.89 = 0.35 |
| 0.25 | 0.27 x 0.41 = 0.11 | 0.27 x 0.83 = 0.22 |
| 0.30 | 0.15 x 0.23 = 0.035 | 0.15 x 0.75 = 0.12 |

For the same photons per unit of subject area, the bare-lens route delivers about half the
modulation in the top third of the band, a third at 0.30. It still covers four times the area
without a stage, and it is aberration-limited differently (no converter). The survey's "would
resolve what the converter resolves over four times the area" should read "about half the fine
contrast, recoverable only at a noise cost". Lin and Shum's practical 1.6 says the same.

**Fourier burst accumulation and frequency-wise lucky fusion [I].** Their one assumption is that
frames are blurred differently. A 1 s exposure spans 2.6 sway cycles, so every frame has nearly
the same J0 kernel and the method reduces to the mean. It helps only when the exposure is well
under the 0.385 s period (Kopeika's low-frequency case), where it is a sharper form of the
survey's lucky members. With flash there is no blur to fuse away.

**Per-frame kernels from the image itself.** See 5.1: two parameters, fitted from the pair.

**Verdict.** Super-resolution at 2.8x: **does not apply** (no aliased signal). Sixteen-shot on
the bare lens: **long shot**, worth its one test stack with the corrected expectation. Fourier
burst accumulation at 1 s: **does not apply**; at short exposures it is a refinement of an idea
already on the list.

## 7. Self-supervised denoising with a known noise model

**Sources.**

- Lehtinen et al. (2018), Noise2Noise. https://arxiv.org/abs/1803.04189 [S] learns "by only
  looking at corrupted examples". Krull, Buchholz, Jug (2019), Noise2Void.
  https://arxiv.org/abs/1811.10980 [S] no pairs; "cannot be expected to outperform methods that
  have more information". Batson, Royer (2019), Noise2Self. https://arxiv.org/abs/1901.11365 [S]
  needs noise independent across pixels. Laine, Karras, Lehtinen, Aila (2019), NeurIPS.
  https://arxiv.org/abs/1901.10277 [S] blind spot plus a noise model, "on par" with supervised
  for Gaussian noise, "not far behind" for Poisson. Krull, Vicar, Jug (2020), Probabilistic
  Noise2Void. https://arxiv.org/abs/1906.00651 [S]. Pang et al. (2021), Recorrupted-to-Recorrupted.
  https://doi.org/10.1109/CVPR46437.2021.00208 [S]. Moran et al., Noisier2Noise.
  https://arxiv.org/abs/1910.11908 [S] one noisy image plus "a statistical model of the noise
  distribution".
- Stacks: Papkov et al., Noise2Stack. https://arxiv.org/abs/2011.05105 [S] Noise2Noise using "a
  shared signal between spatially neighboring planes". Pertuz, Puig, Garcia, Fusiello (2013),
  IEEE TIP 22:1242. https://doi.org/10.1109/TIP.2012.2231087 [S] selection by maximum sharpness
  is "sensitive to noise"; their fusion adapts "to reduce noise while preserving image
  features". No paper was found that denoises a focal stack as a guide for selection while
  keeping measured values [S-x, negative].
- Classical: Mäkitalo, Foi (2013), IEEE TIP 22:91. https://doi.org/10.1109/TIP.2012.2202675 [S]
  exact unbiased inverse of the generalised Anscombe transform. Dabov et al. (2007), BM3D.
  https://doi.org/10.1109/TIP.2007.901238 [S]. Maggioni et al. (2012), V-BM4D.
  https://doi.org/10.1109/TIP.2012.2199324 [S]; (2013), BM4D.
  https://doi.org/10.1109/TIP.2012.2210725 [S].
- Bursts: Godard, Matzen, Uyttendaele (2018) https://arxiv.org/abs/1712.05790 [S]; Mildenhall et
  al. (2018) https://arxiv.org/abs/1712.02327 [S].
- Practice in microscopy: Weigert et al. (2018), Nature Methods 15:1090.
  https://doi.org/10.1038/s41592-018-0216-7 [S]. Li et al. (2021), DeepCAD.
  https://doi.org/10.1038/s41592-021-01225-0 [S]. Bepler, Kelley, Noble, Berger (2020),
  Topaz-Denoise, Nature Communications 11:5208. https://doi.org/10.1038/s41467-020-18952-1 [S]
  pairs from "even/odd frames"; and the warning: "denoised particles should not be relied on for
  reconstruction".
- Bounding invention: Scheres, Chen (2012), Nature Methods 9:853.
  https://doi.org/10.1038/nmeth.2115 [S] two halves refined independently, resolution where the
  correlation "drops below 0.143". Nieuwenhuizen et al. (2013), Nature Methods 10:557.
  https://doi.org/10.1038/nmeth.2448 [S]; Koho et al. (2019), Nature Communications 10:3103.
  https://doi.org/10.1038/s41467-019-11024-z [S] Fourier ring correlation for optical images.
  Culley et al. (2018), NanoJ-SQUIRREL, Nature Methods 15:263.
  https://doi.org/10.1038/nmeth.4605 [S] compare the restored image, re-blurred, with the raw
  image of the same field. Bhadra et al. (2021), IEEE TMI. https://arxiv.org/abs/2012.00646 [S]
  a hallucination map from the null space. Antun et al. (2020), PNAS 117:30088.
  https://doi.org/10.1073/pnas.1907377117 [S] small perturbations cause artefacts. Blau,
  Michaeli (2018). https://arxiv.org/abs/1711.06077 [S] "distortion and perceptual quality are
  at odds". Laine et al. (2021), Nature Methods 18:1136.
  https://doi.org/10.1038/s41592-021-01284-3 [S] "DL cannot be used on any dataset without prior
  validation". Belthangady, Royer (2019), Nature Methods 16:1215.
  https://doi.org/10.1038/s41592-019-0458-z [S].

**What it needs.** No hardware: one stack as training data, GPU hours, and the half-stack
correlation the project already computes.

**Physics at this rig [I].**

- Training pairs are free and nearly ideal. In a four-shot group each site's two green samples
  come from different exposures: independent noise, same signal up to the measured member
  offsets (median 0.16 px), which bias a network slightly toward blur. Odd and even planes
  (Noise2Stack) are a worse pair: at a step of a third of the depth of field the signal itself
  differs.
- A blind-spot network with the known photon and read variance (Laine; Probabilistic
  Noise2Void) is the family that matches an engine with an explicit noise model. Variance
  stabilisation plus BM3D is the non-learned baseline. Block matching along the focus axis
  (V-BM4D, BM4D) would group sharp and blurred versions of the same patch and leak blur.
- The engine already pools: its measured ceiling is about 7.6 best frames per site (survey
  14.3). A spatial prior is the only remaining lever, and a spatial prior is where invention
  comes from.
- Two uses with different risk. (a) **Decisions only**: run the election or the depth estimate
  on a denoised copy and take every output value from measured data. This is Topaz's rule
  (pick on denoised, reconstruct from raw); invention can then enter only as a selection error,
  which the hull clamp bounds. (b) **Pixels**: a finishing step for the dark body, off by
  default, with the half-stack correlation the project already computes as the guard (the
  gold-standard half-set rule) and a SQUIRREL-style check against the undenoised render.
- The survey's rejection of "temporal-energy guidance (the placebo reproduces the gain)" is the
  warning for (a): any gain must survive the same placebo.

**Verdict.** As a selector guide: **long shot** (the pooling may leave little to gain). As an
optional finishing step with a correlation guard: **long shot**, and a product-identity
question for the owner more than a technical one. The scientific community's bounds (independent
halves, correlation thresholds, re-blur consistency) are **directly applicable** as house
metrics whatever is decided.

## 8. Photometric methods combined with focus stacking

**Sources.**

- Lu, Tai, Ben-Ezra, Brown (2010), "A framework for ultra high resolution 3D imaging", CVPR.
  https://www.eecs.yorku.ca/~mbrown/pdf/UltraHighRes3D_lu_cvpr10.pdf [S-x] over 600 samples per
  mm², structured light plus photometric stereo. Lu, Tai, Deng, Ben-Ezra, Brown (2013), IJCV.
  https://www.eecs.yorku.ca/~mbrown/pdf/ijcv2012.pdf [S, outline read] sections "Focal Stack
  Photometric Stereo", "Normals Refinement Using Deconvolution", "Depth-from-Focus Exploiting
  Photometric Lighting", with a "DSLR with Macro Lens" system; [S-x] the authors say they know
  of no other work combining the two.
- Nehab, Rusinkiewicz, Davis, Ramamoorthi (2005), "Efficiently Combining Positions and Normals
  for Precise 3D Geometry", SIGGRAPH. https://gfx.cs.princeton.edu/pubs/Nehab_2005_ECP/index.php
  [S] a linear fusion that takes low frequencies from positions and high frequencies from
  normals, "avoiding low-frequency bias".
- Nam et al. (2016) (section 5.4) [S]: photometric normals and reflectance at 5:1, flat samples.
- Near lights: Quéau, Durix, Wu, Cremers, Lauze, Durou (2018), "LED-based Photometric Stereo",
  JMIV. https://arxiv.org/abs/1707.01018 [S] a calibrated point-source model with a provably
  convergent solver.
- Learned: Ikehata (2023), "Scalable, Detailed and Mask-Free Universal Photometric Stereo",
  CVPR. https://arxiv.org/abs/2303.15724 [S] unknown, spatially varying lighting; uses "all
  available information in high-resolution input images"; [S-x] inference at about 2048 px
  after training at 512; code under "MIT License with a non-commercial clause"
  https://github.com/satoshi-ikehata/sdm-unips-cvpr2023.
- Relighting of small specimens: Hammer, Bengtson, Malzbender, Gelb (2002), Palaeontologia
  Electronica. https://palaeo-electronica.org/2002_1/fossils/issue1_02.htm [S, title]; Béthoux,
  Llamosi, Toussaint (2016), Fossil Record 20:1. https://fr.copernicus.org/articles/20/1/2016/
  [S-x] insect imprint fossil; Schädel, Schubert (2024), Palaeontologia Electronica 27(2):a27.
  https://palaeo-electronica.org/content/pdfs/1353.pdf [S-x] photometric stereo of compression
  fossils with a flatbed scanner. No photometric stereo on pinned insects was found [S-x,
  negative].
- Shape from focus: Pertuz, Puig, Garcia (2013), Pattern Recognition 46:1415.
  https://doi.org/10.1016/j.patcog.2012.11.011 [S-x] operators compared under noise, contrast,
  saturation and window size. Yang, Huang, Zhou (2022), CVPR. https://arxiv.org/abs/2112.01712
  [S] a probability regression that "provides uncertainty estimation". Wang et al. (2021), ICCV.
  https://arxiv.org/abs/2108.10843 [S]. Won, Jeon (2022). https://arxiv.org/abs/2207.09658 [S].
  Fujimura et al. (2022). https://arxiv.org/abs/2202.13055 [S] a defocus model for
  camera-setting invariance. All on small stacks.
- Focus-variation metrology: Danzl, Helmli, Scherer (2011), Strojniški vestnik 57:245.
  http://www.sv-jme.eu/article/focus-variation-a-robust-technology-for-high-resolution-optical-3d-surface-metrology/
  [S, abstract] roughness within "a few nanometers" of a tactile instrument; form repeatability
  "< 100 nm". Bruker Alicona InfiniteFocus objective table
  https://www.alicona.com/en/products/infinitefocus/ [S]: at a 1.77 µm point distance (3.8 mm
  field, 30 mm working distance) measurement noise 80 nm and vertical resolution 250 nm; at
  0.72 µm, 40 nm and 130 nm. NA not stated.

**What it needs.** For depth: nothing new. For normals: four to eight lamp positions (the
hardware of the survey's R7), as a stack per direction or as extra groups on a subset of planes.

**Sub-plane depth precision [I].** Three independent lines agree on the order of magnitude:

- Stereo equivalence (section 4): σ_z = σ_x / (2 NA) = 0.34 µm for 0.05 px, 1.3 µm for 0.2 px.
- Structured-illumination scaling (section 2.1): about 0.45 µm at NA 0.1.
- A commercial focus-variation instrument at this rig's sampling claims 0.25 µm.

So 0.3 to 1 µm, a fiftieth to a hundred-and-fiftieth of the depth of field, is the realistic
target on textured matte cuticle, with a step no coarser than a third of the focus curve's width
and a fitted peak. It is not available on textureless areas, at glints (virtual depth, 5.2) or
on membranes. A per-pixel uncertainty follows from the noise model and the curve's curvature;
the learned methods' uncertainty outputs are trained on small scenes and are not a substitute.

**Combining normals with the stack [I].** The published pattern (Lu; Nehab) is: stack per light
direction, estimate normals from the fused images, then let depth from focus supply the low
frequencies and the normals the high ones. Near-light "cupping" lives in the low frequencies
and is removed by that fusion, so the chrome-ball calibration of the survey (R7) matters less
than it seemed. One fused index map must serve all directions, or the normals inherit selection
noise. No published method uses normals to guide the fusion itself; the natural form is that
normals predict the local slope of the index map and regularise the election (survey Q17).

**Failure modes.** Lambertian solvers on glossy cuticle; shadows in punctures; hairs; a learned
solver's licence and its 2048 px ceiling.

**Verdict.** Normals fused with focus depth: **promising**, and already on the survey's list in
outline; the literature adds the fusion rule and a ready learned comparator. Sub-micron depth on
textured surfaces: **promising**, software only.

## 9. Polarisation and spectral imaging of insects

### 9.1 Circular polarisation in scarab cuticle

**Sources.**

- Neville, Caveney (1969), Biological Reviews 44:531.
  https://doi.org/10.1111/j.1469-185X.1969.tb00611.x [S, abstract] "All of the optically active
  species reflect left hand circularly polarized light, irrespective of the wavelength ... They
  therefore appear dark when viewed through a right hand circular analyser."
- Arwin, Magnusson, Landin, Järrendahl (2012), Philosophical Magazine 92:1583.
  https://doi.org/10.1080/14786435.2011.648228 [S, full text] with 3-D cinema glasses, "*Cetonia
  aurata* becomes almost black with a right-hand filter and virtually no difference ... with a
  left-hand"; it is a "left-hand narrow-band elliptical polarizer": below 500 nm and above
  650 nm the cuticle "can be considered as a dielectric surface"; the "left-handed effect
  decreases with increasing angle of incidence". *Coptomia laevis*, also a flower chafer, shows
  "no difference".
- Arwin et al. (2015), Optics Express 23:1951. https://doi.org/10.1364/OE.23.001951 [S, abstract]
  the cuticles of *C. aurata* and *Chrysina argenteola* are approximately "a sum of Mueller
  matrices from an ideal mirror and an ideal circular polarizer".
- Finlayson, McDonald, Vukusic (2017), J. R. Soc. Interface 14:20170129.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC5493795/ [S] "The CP handedness is preserved upon
  reflection, in stark contrast to the action of a plane mirror, which reverses the CP
  handedness." McDonald, Finlayson, Wilts, Vukusic (2017), Interface Focus 7:20160129.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC5474034/ [S] a flower chafer photographed through
  left and right analysers with a consumer camera; the right one "leads to the specimen's colour
  being effectively extinguished"; scarabs "exclusively reflect left-handed CP ... at normal
  incidence", with *Chrysina resplendens* the exception.
- Which beetles: Seago et al. (2009) [S] circular polarisation is "restricted to Scarabaeidae,
  occurring predominantly in Rutelinae, Scarabaeinae and Cetoniinae". Pye (2010), Biol. J.
  Linnean Society 100:585. https://doi.org/10.1111/j.1095-8312.2010.01449.x [S, abstract] about
  19,000 species surveyed with circular filters, "in some cases registering 97%".
- Detail: Sharma, Crne, Park, Srinivasarao (2009), Science 325:449.
  https://doi.org/10.1126/science.1172051 [S, abstract]. Jewell, Vukusic, Roberts (2007), New J.
  Physics 9:99. https://iopscience.iop.org/article/10.1088/1367-2630/9/4/099 [S]. Hegedüs, Szél,
  Horváth (2006), Vision Research 46:2786. https://doi.org/10.1016/j.visres.2006.02.007
  [S, abstract]. Caveney (1971), Proc. R. Soc. B 178:205.
  https://doi.org/10.1098/rspb.1971.0062 [S, abstract] *C. resplendens* reflects both hands.
  Fernández del Río, Arwin, Järrendahl (2016), Phys. Rev. E 94:012409.
  https://doi.org/10.1103/PhysRevE.94.012409 [S, abstract] "green-colored beetles polarize
  reflected light mainly at off-specular angles. The gold-colored beetles polarize light
  left-handed near circular at specular reflection." Soltani et al. (2025), Optics Express
  33:14858. https://arxiv.org/abs/2412.16399 [S].

**The idea, which the sources imply but none builds [I].** The helicoidal cuticle returns
left-circular light as left-circular. An ordinary surface reflection (the glint from the smooth
outer layer) returns it right-circular. Arwin's "ideal mirror plus ideal circular polariser" is
exactly these two parts. So a circular polariser of the same hand over the lamp and over the
lens separates them:

| Light | Analyser | What passes |
| --- | --- | --- |
| Left | Left | the structural colour (hand preserved); the surface glint is blocked |
| Left | Right | the surface glint; no structural colour |
| Right | Right | neither: only depolarised light from under the cuticle |
| Unpolarised | Left minus Right | structural colour alone (the published analyser experiment) |

This is the scarab's answer to the survey's remark that crossed linear polarisers turn metallic
cuticle "nearly black" (R5): linear crossing kills the colour with the glare, the circular
isolator keeps the colour and kills the glare. With left-circular light the cuticle can return
close to all of the in-band light, where it returns half of unpolarised light.

**How well the glint is blocked [I].** A dielectric of index 1.56 reverses circular light
completely only at normal incidence. The preserved-hand fraction of the glint, from the Fresnel
amplitudes (|r_s| - |r_p|)² / ((|r_s| - |r_p|)² + (|r_s| + |r_p|)²), is:

| Lamp angle from the lens axis | Incidence at the glint | Glint leaking through | In stops |
| --- | --- | --- | --- |
| 20° | 10° | 0.04 % | 11 |
| 30° | 15° | 0.2 % | 9 |
| 45° | 22.5° | 1.1 % | 6.5 |
| 60° | 30° | 3.7 % | 5 |
| 90° | 45° | 21 % | 2 |

The glints are 5 to 7 stops over the body. A lamp within about 45° of the lens axis would bring
them down to the body's level. Real film polarisers will do worse than this (their retarders are
a quarter wave only near 550 nm) [U].

**What it needs.** Circular polariser film over the lamp exit and the lens front, in both hands:
cinema 3-D glasses for a first look (one eye of each hand), sheet film for the full aperture
(tens of dollars [U]). Orientation matters [M]: each film is a linear polariser with a
quarter-wave layer on one face, and that face must point at the specimen on both the lamp and
the lens. For cinema glasses that means as worn over the lens (outer face to the subject) and
back to front over the lamp. A photographic "circular" filter has its retarder facing the
camera and must be reversed to act as a circular analyser. One to four groups per plane.

**Failure modes.** Only helicoidal scarabs: not jewel beetles (multilayer, linear effects at
oblique angles, Stavenga 2011), not weevils, not wings, and not every flower chafer (*Coptomia*).
The effect is narrow-band and weakens obliquely (Arwin), and green *Chrysina* polarise mainly
off-specular (Fernández del Río), so the separation will be cleaner on some species and some
parts of the body than others. About one stop lost to each polariser.

**Verdict.** **Promising**, and the cheapest experiment in this file, if the owner's green
scarab is a ruteline or cetoniine with helicoidal cuticle: which the two-dollar test itself
answers.

### 9.2 Stokes and Mueller imaging

**Sources.** Hegedüs et al. (2006) [S, abstract] a rotating-analyser imaging polarimeter on
three scarabs at 650, 550 and 450 nm. Arwin et al. (2015) [S, abstract] Mueller-matrix images of
cuticle. Soltani et al. (2025) [S] polarisation-resolved hyperspectral imaging at about
20 x 10 µm. Foster et al. (2018), Science of Nature. https://doi.org/10.1007/s00114-018-1551-3
[S, abstract] methods guide.

**For this rig [I].** A rotating retarder before a fixed linear analyser gives the full Stokes
vector in 4 to 6 frames. The product would be a map of the degree and hand of circular
polarisation at 1.3 µm sampling, finer than any of the above. The left and right pair of 9.1
captures most of it in two frames.

**Verdict.** **Long shot** as a product; it becomes cheap if the 9.1 filters go on a motor.

### 9.3 Birefringence of wings and cuticle

**Sources.** Oldenbourg, Mei (1995), J. Microscopy 180:140.
https://doi.org/10.1111/j.1365-2818.1995.tb03669.x [S, abstract] liquid-crystal retarders,
"0.1 nm of specimen retardance". No birefringence imaging of insect wings with an ordinary
camera was found [U].

**For this rig [I].** Transmitted light between two polarising films (with the LED matrix of
section 1) shows oriented chitin in veins as interference colour. A look, not a measurement,
without a calibrated compensator.

**Verdict.** **Long shot**; nearly free once a transmitted light exists.

### 9.4 Shape from polarisation

**Sources.** Atkinson, Hancock (2006), IEEE TIP 15:1653. https://doi.org/10.1109/TIP.2006.871114
[S, abstract] "smooth dielectric objects", "accurate near object limbs". Miyazaki, Kagesawa,
Ikeuchi (2004), IEEE PAMI 26:73. https://doi.org/10.1109/TPAMI.2004.1261080 [S, abstract]
transparent objects; the ambiguity is resolved with a second, slightly tilted view. Kadambi,
Taamazyan, Shi, Raskar (2015), "Polarized 3D", ICCV.
https://www.cv-foundation.org/openaccess/content_iccv_2015/papers/Kadambi_Polarized_3D_High-Quality_ICCV_2015_paper.pdf
[S] "three photos at different rotations of a polarizing filter" plus a coarse depth map;
assumes unpolarised ambient light, no specular inter-reflection, "only dielectric materials".

**For this rig [I].** It gives normals exactly where focus fails (smooth, glossy, textureless),
and Kadambi's coarse depth is what depth from focus supplies. But it needs unpolarised light
from all around (a dome), a rotating analyser, and a plain dielectric: chiral and multilayer
cuticle break the model, as does a metal-like reflector. Plain black glossy beetles and wing
membrane are the candidates.

**Verdict.** **Long shot**. The screen method (5.4) reaches the same surfaces with fewer
assumptions.

### 9.5 Multispectral LED imaging and wing-membrane thickness

**Sources.**

- Brydegaard, Merdasa, Jayaweera, Ålebring, Svanberg (2011), Rev. Sci. Instrum. 82:123106.
  https://lup.lub.lu.se/search/files/3312815/2338968.pdf [S] "13 spectral bands ranging from 375
  to 940 nm", transmittance, reflectance and scattering modes, a monochrome 5 MP camera. Park,
  Lee, Grossberg, Nayar (2007), ICCV. https://cs.columbia.edu/CAVE/publications/pdfs/Park_ICCV07.pdf
  [S] an RGB camera with multiplexed LED clusters. Shrestha, Hardeberg (2013), Color and Imaging
  Conference 21. https://doi.org/10.2352/CIC.2013.21.1.art00003 [S, abstract] an RGB camera with
  two or three LED sets gives "six or nine channels" in "two or three shots". Troscianko,
  Stevens (2015), Methods in Ecology and Evolution 6:1320.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC4791150/ [S] calibration practice.
- The stock sensor's passband: measured spectral sensitivities for the A7R IV (same 61 MP
  sensor family; not the A7CR) in the Academy's rawtoaces data
  https://raw.githubusercontent.com/AcademySoftwareFoundation/rawtoaces-data/main/data/camera/Sony_ILCE-7RM4_380_780_5.json
  [S]: in the file's units, blue is 0.06 at 400 nm, 0.10 at 405, 0.29 at 410, 0.56 at 420 and
  peaks at 0.85 near 460; red is 0.16 at 650, 0.036 at 680 and 0.001 at 700. Kolari Vision
  https://kolarivision.com/uv-filter-effectiveness-article [S] Sony bodies cut ultraviolet "at
  409nm".
- Wing membranes as thin films: Shevtsova, Hansson, Janzen, Kjærandsen (2011), PNAS 108:668.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC3021046/ [S] visible colours come from "membrane
  thickness from 100 to about 600 nm"; thicker membranes fade to "uniform pale gray". Hooper,
  Vukusic, Wootton (2006), Optics Express 14:4891. https://doi.org/10.1364/OE.14.004891 [S] a
  dragonfly membrane: cuticle fitted at 1.2 to 4.1 µm between wax layers of 0.1 to 0.6 µm,
  index 1.56. Brydegaard, Jansson, Schulz, Runemark (2018), Ecology and Evolution 8:5369.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC6010746/ [S] dragonfly and damselfly membranes "vary
  from 1.5 to 6 um. The most frequently observed thickness was 2.3 um"; per specular pixel the
  spectrum is projected on fringes periodic in reciprocal wavelength; modulation "some 12%" near
  630 nm. Li, Runemark, Hernandez, Rota, Bygebjerg, Brydegaard (2023), Advanced Science
  10:2304657. https://pmc.ncbi.nlm.nih.gov/articles/PMC10700183/ [S] per-pixel "membrane
  thickness and modulation depth maps" by correlating against model fringes from 0.35 to 4 µm;
  left-right discrepancy "just 10 nm"; veins give no fringes; "240 um/pix". Müller et al. (2023),
  Advanced Science. https://doi.org/10.1002/advs.202207110 [S, abstract] a damselfly wing at
  87 m: "1412 nm with ±4 nm precision". Kitagawa (2013), three-wavelength interference colour
  analysis of film thickness, Applied Optics 52:1998. https://doi.org/10.1364/AO.52.001998 [D].

**Physics at this rig [I].**

- The stock body sees 410 to 680 nm. Ultraviolet reflectance and near infrared need a converted
  body; ultraviolet-induced visible fluorescence does not (survey R9).
- Inside that window, three narrow LED sets and four-shot capture give nine measured bands at
  every site (Shrestha's scheme at full resolution): better colour for spectrally spiky
  structural colours than three broad channels.
- Thin-film fringes have a spectral period λ² / (2 n t): 450 nm for a 0.2 µm membrane, 90 nm for
  1 µm, **39 nm for 2.3 µm**, 30 nm for 3 µm. A Bayer channel is about 100 nm wide and averages
  the fringes of any dragonfly membrane to grey, which is Shevtsova's "pale gray" and the reason
  three-channel colour cannot give thickness here. The iridescent bands the owner sees must come
  from the thinner parts or the wax layers.
- With bands of about 10 nm from 420 to 680 nm, a 2.3 µm membrane shows 2 n t (1/0.42 - 1/0.68)
  = 6.5 fringes: enough for Brydegaard's reciprocal-wavelength analysis. Expect a few tens of
  nanometres of precision from the visible alone, against 10 nm from their 288 infrared bands.
- The product would be a membrane thickness map at 1.3 µm sampling. The published maps are at
  240 µm per pixel.
- It needs the specular geometry: only facets that glint carry fringes. A broad source (5.4)
  makes more of the wing glint at once, at the cost of mixing incidence angles slightly.

**What it needs.** Narrow bands at the lamp: 13 to 26 interference filters of 10 nm on a wheel
(tens of dollars each [U]), or a linear variable filter on a stepper (Edmund 400 to 700 nm,
7 to 20 nm bandwidth, about $1,700 [S-x]
https://www.edmundoptics.com/p/linear-variable-vis-bandpass-filter/30623/). One plane per band
where the membrane is in focus; no stack per band is needed if thickness is read at each site's
own best plane.

**Verdict.** Nine-band colour: **long shot** (benefit unproven). Thickness map: **promising** as
a product nobody else can make at this scale, at a real hardware cost; a three-filter feasibility
look is cheap.

### 9.6 Narrow-band light as a resolution lever and a cure for axial colour

**Sources.** The diffraction cutoff 1 / (λ N) (first survey). Joshi et al. (2008) [S]
per-channel kernels. The survey's own measurement: red focuses 3 to 3.5 planes after green, blue
2 to 2.5 (Q32).

**Physics at this rig [I].**

- Cutoff scales as 1/λ: 171 cycles/mm at 450 nm against 145 at 530 nm, 18 % more. At
  0.4 cycles/px the diffraction modulation is 0.27 under 450 nm light against 0.16 under green:
  1.6 times the contrast at the finest scale the sensor holds. Four-shot measures blue at every
  site, so a blue-lit capture is a fully sampled monochrome image. Under blue, sixteen-shot
  would also have something to find (8 % modulation at Nyquist).
- The blue channel is good from 420 nm (0.56 against its own peak of 0.85) and poor at 405 nm
  (0.10). A 440 to
  460 nm LED is the choice.
- Both red and blue focus behind green, the signature of a lens corrected at two wavelengths, so
  the focus curve is flat across the green band and steep across the red and blue bands. A
  halogen-lit red or blue channel is therefore a blend of planes perhaps one to two planes
  apart; a 20 nm LED is not. Narrow-band light should sharpen red and blue even before any
  per-channel fusion. Estimate only: the slope inside each band is not measured.
- Each channel captured under its own narrow light and fused at its own depth has no axial
  colour by construction. This is not the rejected "per-channel focus offset by borrowing
  frames" (14.3): nothing is borrowed, each channel has its own full stack.

**What it needs.** A 450 nm LED in place of the lamp (plus red and green ones for the
axial-colour test); four-shot groups as now.

**Failure modes.** The lens may be less well corrected at 450 nm than in the green [U]; the
slanted-edge test would show it. A blue detail image is the specimen's blue reflectance. Dark
cuticle absorbs blue [M], and a green structural colour reflects little of it, so the detail
image can be dim
and its contrast can differ from the luminance it is meant to sharpen. Narrow-band red, green
and blue render spectrally spiky colours wrongly (metamerism), so white light must still supply
the colour.

**Verdict.** **Promising** as a cheap, decisive experiment on the calibration slide and one
beetle tile.

### 9.7 Hyperchromatic depth of field ("sharpness transport")

**Sources.** Guichard, Nguyen, Tessières, Pyanet, Tarchouna, Cao (2009), SPIE 7250:72500N.
https://doi.org/10.1117/12.805915 [S, abstract] "copying the high frequencies of the sharpest
color onto the other colors". Cossairt, Nayar (2010), "Spectral focal sweep", ICCP.
https://cs.columbia.edu/CAVE/publications/pdfs/Cossairt_ICCP10.pdf [S] it "requires objects
being imaged to possess reasonably broad spectral reflectance distributions". Trouvé et al.
(2013), Applied Optics 52:7152. https://doi.org/10.1364/AO.52.007152 [S, abstract].

**For this rig [I].** These designs trade a deliberately chromatic lens for depth of field in
one shot. Here the stack already contains every channel's own best plane, 2 to 3.5 planes apart,
so nothing needs transporting; and structural colours are the narrow spectra where the
assumption fails. Because red and blue both focus behind green, the channel order does not even
give the sign of defocus.

**Verdict.** **Does not apply.**

## 10. Fast or exotic focus mechanisms and their computational counterparts

**Sources.**

- Focal sweep: Häusler (1972), Optics Communications 6:38.
  https://doi.org/10.1016/0030-4018(72)90243-X [S, record]. Nagahara, Kuthirummal, Zhou, Nayar
  (2008), "Flexible depth of field photography", ECCV.
  https://www1.cs.columbia.edu/CAVE/publications/pdfs/Nagahara_ECCV08.pdf [S] the integrated
  point spread is "nearly invariant to scene depth"; a depth range "10 times larger"; it "has
  the SNR of a normal camera with f/2.8, but produces the DOF of a normal camera with f/8";
  "we have not explicitly modeled occlusions". Miau, Cossairt, Nayar (2013), ICCP.
  https://www1.cs.columbia.edu/CAVE/publications/pdfs/Miau_ICCP13.pdf [S] a tunable lens on an
  800 mm f/5.6 photographic lens, 20 frames per second.
- Tunable lenses: Optotune EL-16-40-TC https://www.optotune.com/el-16-40-tc-lens [S] 16 mm clear
  aperture, -2 to +3 dioptres, "5 / 13 ms" rise and settle, 0.15 waves rms. Chen and Zhang
  (section 2.3) stack with it. Mermillod-Blondin, McLeod, Arnold (2008), Optics Letters 33:2146.
  https://doi.org/10.1364/OL.33.002146 [S, abstract] acoustic lens, microsecond time scales.
  SD Optics micro-mirror lens http://www.sdoptics.com/ [S] product description only.
- Deformable mirror: Shain, Vickers, Goldberg, Bifano, Mertz (2017), Optics Letters 42:995.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC13007118/ [S] 20 kHz, depth extended to about 64 µm
  at 20x / 0.5, at the cost of "a background haze that worsens as D increases".
- Light field: Levoy et al. (2006), ACM TOG 25(3). https://graphics.stanford.edu/papers/lfmicroscope/
  [S] "diffraction places a limit on the product of spatial and angular resolution". Broxton et
  al. (2013), Optics Express 21:25418. https://doi.org/10.1364/OE.21.025418 [S, abstract].
- Coded aperture and wavefront coding: Levin, Fergus, Durand, Freeman (2007).
  https://groups.csail.mit.edu/graphics/CodedAperture/ [S]. Zhou, Lin, Nayar (2011), IJCV.
  https://www1.cs.columbia.edu/CAVE/publications/pdfs/Zhou_IJCV11.pdf [S]. Dowski, Cathey (1995),
  Applied Optics 34:1859. https://doi.org/10.1364/AO.34.001859 [S, abstract]. Liang et al. (2008),
  programmable aperture. https://doi.org/10.1145/1360612.1360654 [S, record].
- The comparison that settles most of this: Hasinoff et al. (2009) [S] "Multi-shot standard
  camera outperforms single-shot extended-DOF cameras"; Levin et al. (2009) [S] sweep and
  wavefront coding fall below the bound; Cossairt et al. (2013) [S] no significant advantage
  when photon noise dominates.

**Physics at this rig [I].**

- Every device in this list exists to get depth of field in one exposure or to refocus faster
  than a motor. This rig has neither need: the specimen is still for days, and the lens has
  fast, repeatable focus-by-wire with absolute positions.
- To first order (geometric optics) a sweep and a stopped-down frame have the same
  signal-to-noise scaling. Extending depth of
  field by a factor S costs a factor S in contrast for the sweep (each depth is sharp for 1/S of
  the exposure) and S² in light for the small aperture: both give signal-to-noise proportional
  to 1/S. The sweep keeps the wide aperture's cutoff; the small aperture gives a true narrow
  cone, which is the opacity cue the guide frame is wanted for.
- Here S is the subject depth over the depth of field: 8 mm / 53 µm = 150, against the 10
  demonstrated. In-focus contrast of under 1 % before deconvolution, and Shain's haze.
- A 16 mm tunable lens in front of the macro lens would become the aperture stop: NA 0.05 to
  0.08 at 100 to 150 mm, below the lens's own 0.1.
- A light-field or coded-aperture design divides the same diffraction-limited étendue; at NA 0.1
  there is nothing to divide.

**What could give a real-time all-in-focus preview or depth for planning.** Two things, neither
exotic [I]:

1. A live-view sweep: 30 frames per second while the lens runs its focus range gives about 150
   small planes in 5 s; fuse them at live-view size. The focus peak per tile is the depth extent.
2. Stopped-down live view: at f/22 (N_eff about 51) the Airy disc is about 66 µm on the sensor,
   about 17 sensor pixels, but under 2 live-view pixels if live view is about a thousand pixels wide
   [U for the live-view size]. A stopped-down live view is already all-in-focus at its own
   resolution, at four stops less light.

A single swept exposure with the lens's own motor (Häusler's and Nagahara's method with no new
hardware) would be a 61 MP proof in one frame, if the camera accepts a focus move during an
exposure [U].

**Verdict.** Tunable lenses, acoustic lenses, micro-mirror lenses, light-field optics, coded
apertures, wavefront coding: **do not apply**. Swept exposure with the lens's own motor: **long
shot**, an evening's test. Live-view sweep and stopped-down live view: already within reach.

## 11. Vibration

**Sources.**

- Rows as a clock: Davis, Rubinstein, Wadhwa, Mysore, Durand, Freeman (2014), "The Visual
  Microphone", SIGGRAPH. https://people.csail.mit.edu/mrub/VisualMic/ [S] "we can recover an
  audio signal for each row, rather than each frame, increasing the sampling rate from the frame
  rate of the camera to the rate at which rows are recorded"; a 60 frames-per-second camera;
  "exposure time caps the maximum recoverable frequency at around 2000Hz"; motions of "one
  hundredth to one thousandth of a pixel", averaged over the object. Sheinin, Chan, O'Toole,
  Narasimhan (2022), "Dual-Shutter Optical Vibration Sensing", CVPR.
  https://imaging.cs.cmu.edu/vibration/ [S] "up to 63kHz" from "sensors rated for only 130Hz".
  Baker, Bennett, Kang, Szeliski (2010), "Removing Rolling Shutter Wobble".
  https://www.microsoft.com/en-us/research/publication/removing-rolling-shutter-wobble/ [S]
  jitter "posed as a temporal super-resolution problem".
- Small motions: Wadhwa et al. (2017), PNAS 114:11639. https://doi.org/10.1073/pnas.1703715114
  [S] "the smallest motion we can detect is on the order of 1/100th of a pixel". Wadhwa et al.
  (2013). https://people.csail.mit.edu/nwadhwa/phase-video/ [S]. Guizar-Sicairos, Thurman, Fienup
  (2008), Optics Letters 33:156. https://doi.org/10.1364/OL.33.000156 [S].
- Jitter from detectors read at different times: Mattson et al. (2009), "HiJACK", EPSC 2009-604.
  https://meetingorganizer.copernicus.org/EPSC2009/EPSC2009-604-1.pdf [S] offsets between
  overlapping detectors obey f(t) = j(t+Δt) - j(t), solved in the frequency domain; each pair is
  "'blind' to jitter at frequencies with an integer number of cycles during the time offset".
  Sutton et al. (2017), ISPRS Archives XLII-3/W1:141.
  https://isprs-archives.copernicus.org/articles/XLII-3-W1/141/2017/ [S]. Pan et al. (2017),
  Sensors 17:83. https://doi.org/10.3390/s17010083 [S] satellite jitter of about a pixel below
  1 Hz recovered from parallax images. Teshima, Iwasaki (2008).
  https://doi.org/10.1109/TGRS.2007.907424 [S-x].
- Readout time: the 500 Hz light method, https://horshack-dpreview.github.io/RollingShutter/ [S,
  confirmed]: A7R IV 100.30 ms, A7R V 100.49 ms. The A7CR is not listed; a forum figure of 1/20 s
  in compressed raw is all there is [S-x].
- Tilt by speckle: Zalevsky et al. (2009), Optics Express 17:21566.
  https://doi.org/10.1364/OE.17.021566 [S] tracking "the movement of the secondary speckle
  patterns".
- Gating and stabilisation: Taylor et al. (2019), Nature Communications 10:5173.
  https://doi.org/10.1038/s41467-019-13112-6 [S] "day-long phase-lock" of exposures to a
  heartbeat using the image itself. Wulich, Kopeika (1987) [S] lucky-shot statistics. McGorty,
  Kamiyama, Huang (2013), Optical Nanoscopy 2:3. https://doi.org/10.1186/2192-2853-2-3 [S] the
  specimen's own bright-field image as the position sensor, "within 10 nm". McCloskey (2011),
  "Temporally Coded Flash Illumination for Motion Deblurring", ICCV.
  https://mlanthology.org/iccv/2011/mccloskey2011iccv-temporally [S].

**What it needs.** Nothing for the first step (files on disk); a Pi-driven LED to measure the
readout time; a laser pointer for the tilt test.

**Physics at this rig [I].**

- 6,336 rows in about 100 ms is a row clock of about 63 kHz. Bands of 32 rows give 198 samples
  per frame at about 2 kHz (motion up to 1 kHz); bands of 64 rows, 99 samples at 1 kHz (up to
  500 Hz). A band 9,504 px wide on a textured target should register to a few hundredths of a
  pixel.
- The exposure time is the low-pass. A 1 s frame averages everything (no row signal). A 1/60 s
  frame resolves up to about 30 Hz: the 2.6 Hz sway and a tripod's 5 to 15 Hz modes. A 1/1000 s
  frame reaches 500 Hz, the range of the rigid frame's predicted modes (300 to 400 Hz), which
  neither 30 frames-per-second live view nor any long exposure can see. At 1/1000 s the lamp
  gives only a few electrons per pixel, so this needs the calibration slide's contrast, a high
  ISO and more light.
- **The short highlight groups already on disk are sway recordings.** In a 1/60 s member the
  rows sample the sway over 100 ms, a quarter of a cycle. For 0.5 px rms (amplitude 0.71 px) the
  top and bottom of one frame are displaced by up to 2 x 0.71 x sin 47° = 1.0 px relative to
  each other. Comparing the four members band by band gives HiJACK's difference equation with
  the member interval as Δt.
- The same number is an engine fact: a short group is **sheared by up to a pixel** against its
  long partner, whose rows all average the full cycle. Fusing the two needs a row-dependent
  registration term. (The survey's R2 and R3 name the shear for short exposures; this is
  its size for the groups the rig already takes.)
- Readout time itself is one test: a Pi-driven LED at a known frequency and a count of bands, or
  the survey's pulse-delay experiment (R2).
- A laser pointer on the subject mount with the lens defocused turns relative *tilt* into
  speckle translation, which would say whether the sway is the camera pitching or translating.

**Active or computational compensation.** There is no actuator to command (the body's
stabiliser is not a remote axis [U]), so active compensation does not apply; computational
compensation is section 5.1; phase-gated exposure is on the survey's list (R13), with Taylor et
al. as the published precedent for gating on the image itself. The survey rejected live view
for settle timing (14.3), which is a caution for any live-view phase estimate.

**Verdict.** The row clock as a vibration instrument: **promising**, software only, and the
first step costs no capture at all. The rigid frame remains the cure.

## 12. Geometry

**Sources.**

- Zerene Stacker documentation, "ring versus rail".
  https://zerenesystems.com/cms/stacker/docs/troubleshooting/ringversusrail [S] focusing by rail
  moves the viewpoint, so the subject changes apparent shape through the stack, which "can't be
  corrected in software"; scale change alone could be. "keep your lens in one place as much as
  possible"; for a subject the size of a raisin either method works.
- Li, Nguyen (2019), "Perspective-consistent multifocus multiview 3D reconstruction of small
  objects", DICTA. https://arxiv.org/abs/1912.03005 [S] conventional stacking yields images that
  violate perspective formation; a fixed-lens multifocus capture with scale and shift
  calibration gives camera poses "at least 3-times less noisy".
- Nguyen, Lovell, Adcock, La Salle (2014), PLoS ONE 9:e94346.
  https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0094346 [S] a rail-stacked,
  144-view insect scanner; transparent wings, hairs and iridescence are its stated limits.
  Ströbel et al. (2018), DISC3D, ZooKeys 759:1. https://doi.org/10.3897/zookeys.759.24584 [S]
  stacking with "a novel calibrated scaling algorithm".
- Stark et al. (2025) (section 2.3) [S]: telecentric stereo on a moth; an antenna measured
  2.576 mm in 2-D and 3.733 mm in 3-D.
- Cardini (2014), Hystrix 25:73. https://doi.org/10.4404/hystrix-25.2-10993 [S, abstract] 2-D
  images of 3-D structures are "an approximation" that "inevitably implies measurement error";
  a test protocol, no general figure. Fruciano (2016), Development Genes and Evolution.
  https://doi.org/10.1007/s00427-016-0537-4 [D]. The first survey's dragonfly figure: forewings
  read 1.6 % short in 2-D scans.
- Motorised lens calibration: Willson (1994), "Modeling and calibration of automated zoom
  lenses", Carnegie Mellon.
  https://publications.ri.cmu.edu/modeling-and-calibration-of-automated-zoom-lenses/ [D]
  repeatability, hysteresis and model fitting for motor-driven focus and zoom.

**Already on the list.** The first survey and the proposal hold the outline: scale as a
measured property with a pinhole or orthographic render (survey idea 38, proposal S4), 3-D
distances from a metric depth map with a tilted micrometer slide as the test (idea 40, O2), and
stage metrology by image (R15). This section adds the error budget, the difference between
breathing and perspective, and how one target yields both constants.

**What it needs.** A ruled slide on a wedge of known angle; no other hardware.

**Physics at this rig [I].**

- Focusing with the lens, camera and subject fixed, keeps one centre of projection (the
  entrance pupil) for the whole stack, provided the pupil does not move with focus. After each
  plane is rescaled to a reference, the result is a true perspective view from that point. That
  is the capture mode Li and Nguyen argue for and the mode Zerene recommends. This rig's stacks
  are the kind multi-view reconstruction wants; rail stacks are not.
- What registration measures is not the perspective. A point at height X and depth z lands at
  c(u) X / z in the frame at focus setting u, where c(u) is the image-side scale. Between
  frames every point scales by the same ratio of c whatever its depth: that is the breathing
  the alignment solve fits (13 to 18.5 ppm a unit in the survey's records), and it says nothing
  about where the pupil is. The check for a fixed pupil is that the frame-to-frame scale fitted
  on near content equals the one fitted on far content; a difference is pupil travel.
- After registration the fused image is x = c X / z: scale falls as 1 / z, so a depth change
  δz changes scale by δz / L, with L the distance from the entrance pupil to the subject. L is
  not on record; 150 to 300 mm is plausible for this lens at closest focus [U]. A subject 5 mm
  deep then spans 1.7 to 3.3 % in scale, 1 mm spans 0.3 to 0.7 %. A tilted wing measured in the
  fused image is wrong by that much from one end to the other, the size of the published
  1.6 % or more.
- Orthographic re-projection needs only a coarse depth: X = x (1 + (z - z0) / L), with z
  increasing away from the lens, z0 the depth at which the scale bar is right, and x measured
  from the optical axis. An error σ_z moves a point at the field edge (6 mm) by
  6 mm x σ_z / L: a 20 µm depth error moves it 0.4 to 0.8 µm, under a pixel. So the depth map
  the engine already measures is good enough; the rest is knowing L and where the axis is.
- One target gives both constants. A ruled slide tilted at a known angle θ shows a sharp band
  that moves by δz / tan θ along the slide per focus step: the band's position across the range
  gives micrometres per focus unit, backlash and repeatability. In the registered stack the
  ruling's apparent pitch changes along the slide as 1 / z, and that gradient is L. The tilt
  angle can be checked from the ruling's foreshortening.
- True telecentricity needs the stop at the front group's rear focal point. It cannot be added
  to this lens, and an aperture in front of it does not do it. It is not needed: the software
  re-projection above is exact for an opaque surface with a depth map.

**Failure modes.** Depth holes (membranes, glints) leave re-projection undefined; a pupil that
moves with focus makes the "one centre" statement approximate.

**Verdict.** Orthographic output and metric depth from a tilted target: **promising**, software
plus a slide, and already on the survey's list in outline; what this section settles is that a
coarse depth map suffices and that the alignment's scale law is not the perspective. Telecentric
optics: **do not apply**.

## 13. Other things that fit a studio where light, focus and camera are all software

### 13.1 Shadows from lamps beside the lens: a cue for what is in front

**Source.** Raskar, Tan, Feris, Yu, Turk (2004), "Non-photorealistic Camera: Depth Edge
Detection and Stylized Rendering using Multi-Flash Imaging", SIGGRAPH.
https://www.merl.com/publications/docs/TR2004-050.pdf [S, PDF read] lights "close to the
camera's center of projection" cast "a narrow sliver of shadow" beside every depth edge; the
ratio of each image to the maximum image removes albedo; "minimum 2, but typically 4 to 8"
lights; the edges are signed (which side is in front). Shadow width in the image is
"d = fB(z2 - z1)/(z1 z2)". Edges are missed with "detached shadows, lack of background, low
albedo of background"; pixels are mislabelled "due to specularities or near silhouettes of
curved surfaces".

**Physics at this rig [I].** On the object the shadow is displaced by about B δz / z for a lamp
B from the lens axis at distance z. With B = 40 mm and z = 150 mm: a 0.2 mm gap gives 53 µm
(40 px), a 50 µm gap 13 µm (10 px). A bristle is narrower than its shadow's displacement, so its
shadow detaches (Raskar's stated failure for narrow objects). Detached is still informative:
the shadow's offset is the bristle's height above what lies behind it, δz = offset x z / B, and
four lamp positions make the pairing unambiguous. Against the black ground there is no shadow
(Raskar's "lack of background"), but see-through matters only where a bristle lies over the
body, which is where the shadow falls. A stopped-down guide frame per lamp (four exposures)
gives the whole subject's front-to-back relations at once.

**Limits [I].** Diffraction washes out the shadow of a thin object. The shadow of a bristle of
width d stays clean only while the Fresnel number d² / (4 λ δz) is above about one, a gap under
d² / (4 λ): 47 µm for a 10 µm bristle, 0.4 mm for 30 µm, 1.2 mm for 50 µm. Seeing around a
bristle starts at a gap of 5 d (section 3): 50 µm, 150 µm, 250 µm. So for setae of 20 µm and
more the shadow is clean over the range where see-through happens, and for the finest bristles
it is gone by the time they matter. The f/22 frame's own resolution (an Airy disc of about
23 µm on the subject) draws the same line. Glossy cuticle under the shadow adds Raskar's
specular mislabelling.

**Verdict.** **Promising** for setae and wing edges from about 20 µm, **long shot** for the
finest bristles: four LEDs on Pi outputs, four f/22 frames. It supplies a signed ordering cue,
the thing the survey's occlusion attempts lacked, by a route independent of focus.

### 13.2 Multiplexed lights (Hadamard patterns)

**Sources.** Schechner, Nayar, Belhumeur (2007), "Multiplexing for optimal lighting", IEEE PAMI.
https://www.ee.technion.ac.il/~yoav/publications/hadamPAMIr.pdf [S-x]. Ratner, Schechner (2007),
"Illumination Multiplexing within Fundamental Limits", CVPR.
https://www.ee.technion.ac.il/~yoav/publications/Netanel_CVPR.pdf [S, PDF read] "existing
multiplexing schemes, including Hadamard-based codes, are inhibited by fundamental limits set by
Poisson distributed photon noise and by sensor saturation. The prior schemes may actually be
counterproductive due to these effects."

**For this rig [I].** Lighting several directions at once and decoding gains only against read
noise. The rig is photon-limited at every level measured, and its glints already saturate, so
multiplexing would raise noise and clip more.

**Verdict.** **Does not apply.** Light one direction at a time.

### 13.3 Detail-enhancing renders from several light directions

**Source.** Fattal, Agrawala, Rusinkiewicz (2007), "Multiscale shape and detail enhancement from
multi-light image collections", SIGGRAPH. https://doi.org/10.1145/1275808.1276441 [D] a single
image that keeps the best-revealed detail at each scale across differently lit photographs,
without computing normals.

**For this rig [I].** A renderer for the survey's direction channels that needs no reflectance
model, so it does not fail on glossy cuticle the way a Lambertian normal solve does.

**Verdict.** **Promising** as a Develop output once direction channels exist.

### 13.4 A measured blur field for the lens

**Source.** Lin et al. (2023), "Learning Lens Blur Fields" (section 3) [S]: the point spread as
a smooth function of field position, focus setting and depth, fitted from focal stacks.

**For this rig [I].** The survey's Q35 already asks for the lens's response measured once per
lens from the slide and stored by focus position. The paper adds the parametrisation: one smooth
model over field position, focus setting and defocus, fitted from the stacks the slide sittings
already produce. Sections 3 and 5.1 need the defocused response, which Q35 does not store.

**Verdict.** **Promising** as the form Q35's measurement should take.

### 13.5 Structured-illumination resolution gain on non-fluorescent objects

**Sources.** Shroff, Fienup, Williams (2009), JOSA A 26:413.
https://doi.org/10.1364/JOSAA.26.000413 [D]. Chowdhury, Dhalla, Izatt (2012), Biomedical Optics
Express 3:1841. https://doi.org/10.1364/BOE.3.001841 [D]. Dong et al. (2015), "Incoherent
Fourier ptychographic photography using structured light", Photonics Research 3:19.
https://doi.org/10.1364/PRJ.3.000019 [S, record].

**For this rig [I].** Fringes finer than the lens resolves, projected from the side at a higher
NA, shift object detail into the passband. The fringes must be sharp over the specimen's depth,
which incoherent projection cannot do at 2 µm periods and laser interference does only with
speckle.

**Verdict.** **Long shot.**

### 13.6 Fusing views from several directions

**Sources.** Preibisch et al. (2014), Nature Methods 11:645. https://doi.org/10.1038/nmeth.2929
[D]. Swoger et al. (2007), Optics Express 15:8029. https://doi.org/10.1364/OE.15.008029 [D].

**For this rig [I].** With a rotation axis, stacks from views 20 to 30° apart see steep flanks
face on and exchange axial for lateral resolution. This belongs with the survey's rotation-axis
item (R16) and adds nothing until that exists.

**Verdict.** **Long shot**, deferred with the axis.

### 13.7 Coaxial light through a plate in front of the lens

**For this rig [I].** A thin glass plate at 45° in front of the lens (a long-standing macro
practice [M]) puts light on the lens axis. It fills the hole in the normals a screen cannot
reach (5.4), lights a wing membrane at one incidence angle so its interference colour depends on
thickness alone, and is where the circular isolator (9.1) works best. A half-silvered
plate passes a quarter of the light overall; plain glass sends under a tenth of the lamp's light
to the subject and keeps about nine tenths of what returns. Either adds a ghost.

**Verdict.** **Long shot**, cheap; worth one frame alongside 5.4 or 9.1.

## Most promising for this rig

Ranked by expected value for this studio per unit of effort, given what is known today. Costs
are rough and unverified unless a source is given. "Files on disk" means the experiment needs no
new capture.

1. **Circular-polariser pair on scarabs** (9.1). *Promising.* Keeps the metallic colour and
   blocks the surface glint, which crossed linear polarisers cannot. *Smallest experiment:* hold
   the two eyes of cinema 3-D glasses over lamp and lens in the four combinations (quarter-wave
   faces toward the specimen), one plane, green scarab; measure glint and body levels in each.
   *Hardware:* glasses ($2 to $5), then sheet film in both hands ($20 to $50).
2. **Fuse glints as a separate, additive layer at their own depth** (5.2). *Promising.* A glint
   on smooth cuticle focuses half a radius of curvature from the surface (9 depths of field for
   a 1 mm radius); nothing published treats this in stacking. *Smallest experiment:* on an
   existing stack, for twenty glints, plot short-group brightness against plane and the
   surrounding texture's focus against plane; check the offset against local curvature. *Files
   on disk; no hardware.*
3. **The row clock as a vibration instrument** (11). *Promising.* Kilohertz sampling of
   camera-against-subject motion from ordinary frames; also sizes the shear between short and
   long groups (up to about 1 px). *Smallest experiment:* band-wise registration between the
   four members of existing 1/60 s groups; then a burst of the slide at 1/250 to 1/1000 s; then
   a Pi LED at a known frequency to measure the readout time. *Files on disk first; an LED
   ($5).*
4. **A programmable screen as the light** (5.4). *Promising.* Normals for mirror-like cuticle
   from four gradient patterns, plus a controllable soft box. *Smallest experiment:* a phone or
   tablet beside the lens showing full, left-right and top-bottom gradients; one plane of the
   shiniest beetle; compute normals from the ratios and compare with the stack's depth
   gradient. *Hardware:* a phone, then a small HDMI panel ($40 to $70).
5. **Tile-wise layered fit at bristle crossings** (3). *Promising.* The only published route to
   the correct central view; whole-image inversion is out of reach. *Smallest experiment:* one
   512 px, 40-plane tile with a bristle over textured cuticle; fit two or three layers with
   alpha under a measured kernel, with the f/22 frame as opacity prior and judge. *Files on
   disk; GPU time.*
6. **Long and short groups as a blur-measuring pair** (5.1). *Promising, transitional.*
   Per-plane sway amplitude and axis from data already captured; on the worst planes the short
   group holds about as much sway-axis detail as the long one in the brighter parts. *Smallest
   experiment:* fit J0 to the spectral ratio on ten planes; compare with member-registration
   sway; then a noise-weighted frequency-domain fusion on one bad plane, flat-area control
   first. *Files on disk.*
7. **Blue narrow-band detail capture** (9.6). *Promising.* 1.6 times the contrast at
   0.4 cycles/px, and no axial colour inside the band. *Smallest experiment:* slanted edge on
   the slide under a 450 nm LED against the halogen, blue channel, four-shot; then one beetle
   tile. *Hardware:* a royal-blue LED and driver ($15 to $40).
8. **Shadow cue for front-to-back order** (13.1). *Promising* for setae and edges from about
   20 µm; *long shot* for the finest bristles, whose shadows diffraction washes out. A signed
   ordering signal independent of focus. *Smallest experiment:* four f/22 guide frames, each
   lit by one small LED 30 to 50 mm off the lens axis, on the bristliest subject; look for
   displaced seta shadows on the body and compare their offsets with the stack's depths.
   *Hardware:* four LEDs and resistors on Pi outputs ($10 to $30).
9. **Wing-membrane thickness map** (9.5). *Promising.* Thickness at 1.3 µm sampling where the
   literature has 240 µm. *Smallest experiment:* three or four 10 nm filters at the lamp, one
   plane of a glinting membrane cell; check that the reflectance oscillates with wavelength as a
   1.5 to 6 µm film predicts. *Hardware:* a few filters ($60 to $200) for the look; a filter
   wheel set ($300 to $800) or a linear variable filter (about $1,700) for the map.
10. **LED matrix under the wing** (1.1). *Promising* as light, *long shot* as ptychography.
    Transmitted, dark-field and phase-contrast channels; resolution to about 1.2 µm on flat
    membrane. *Smallest experiment:* the calibration slide over the matrix at 80 mm; bright
    field, four dark-field sectors and a left-right pair; then 9 x 9 green LEDs through an open
    reconstruction to see whether resolution improves on a flat target. *Hardware:* 32 x 32
    matrix and bonnet ($45).
11. **Normals fused with focus depth** (8). *Promising.* Depth supplies the low frequencies,
    normals the fine relief. *Smallest experiment:* six to eight lamp positions by hand on one
    matte region, fused with one index map; a classical solve with shadow and highlight
    rejection, with the learned solver as a comparator only (non-commercial licence).
    *Hardware:* the existing lamp, moved; later an LED ring ($20).
12. **Aperture consistency as an occlusion detector** (3, 4). *Promising.* Published as the
    signature of see-through; valid here only on low-passed data. *Smallest experiment:* on the
    survey's f/5.6 to f/45 series, low-pass to the f/22 resolution, normalise, and map where
    intensity changes with aperture; compare with known bristle crossings. *Files on disk.*
13. **Sub-micron depth from the stack** (8). *Promising.* Three independent estimates put 0.3 to
    1 µm within reach on textured cuticle. *Smallest experiment:* a tilted flat textured target;
    fitted focus peak per tile; residual against a plane, flat-area control first. *Files on
    disk or one slide stack.*
14. **Fringe projection with the focus stack** (2.3). *Promising, heavier.* About 1 µm depth
    noise without texture on matte subjects. *Smallest experiment:* any small projector through
    a reversed lens at 30°, four phase steps, one focus position, on a flat card and a matte
    elytron; measure height noise and how far fringes stay readable out of focus. *Hardware:*
    projector and relay ($150 to $700).
15. **Orthographic output and metric depth** (12). *Promising; the outline is already on the
    survey's list (ideas 38 and 40, O2, S4).* Removes 1.5 to 3 % of scale error across a 5 mm
    deep subject, and a coarse depth map is enough. *Smallest experiment:* a ruled slide tilted
    at 30 to 45°; micrometres per focus unit from the moving sharp band, the pupil distance from
    the change of apparent pitch along the slide; check lengths along the tilt after
    re-projection. *Hardware:* a slide and a wedge ($0 to $100).
16. **A measured blur field as the form of the lens response** (13.4; refines the survey's Q35).
    *Promising.* One kernel source, including defocus, for restoration, deblurring and layered
    fits. *Smallest experiment:* fit a smooth point-spread model over field, focus and defocus
    to the slide stacks already on disk. *No hardware.*
17. **Detail render from light directions** (13.3). *Promising* once direction channels exist.
    *Smallest experiment:* run a multiscale multi-light fusion on the frames from item 11.
    *No hardware.*
18. **Sixteen-shot on the bare lens, with a corrected expectation** (6). *Long shot.* Expect
    about half the fine contrast of converter plus four-shot for the same light. *Smallest
    experiment:* the one stack the survey already asks for (N10), scored against these numbers.
    *No hardware.*
19. **Swept-focus exposure as a one-frame proof** (10). *Long shot.* *Smallest experiment:*
    command a focus move during a 2 to 4 s exposure; if the camera accepts it, deconvolve with
    the integrated kernel and compare with the f/22 guide frame. *No hardware.*
20. **Denoising for decisions, not pixels** (7). *Long shot.* *Smallest experiment:* train a
    blind-spot or pair network on the two green samples of one stack; use it only to drive the
    election; require the gain to beat the placebo that sank temporal-energy guidance.
    *GPU time.*
21. **Full polarisation state and shape from polarisation** (9.2, 9.4). *Long shot.* *Smallest
    experiment:* rotate a linear polariser by hand through three angles on a plain black glossy
    beetle under a paper dome. *Hardware:* a polariser, later a stepper ($40).
22. **Sectioning by structured light** (2.1, 2.5). *Long shot* while the lens is the stacking
    axis; the principled fix for halos if the subject ever moves instead.

**Do not build** (each for a stated physical reason): reflective or camera-scanning Fourier
ptychography on beetles (1.2); super-resolution at 2.8x (6); Fourier burst accumulation at 1 s
(6); colour-based highlight removal on metallic subjects (5.3); hyperchromatic depth of field
(9.7); tunable or acoustic lenses, light-field optics, coded apertures and wavefront coding
(10); multiplexed lights (13.2); telecentric optics (12); coaxial deflectometry (2.4).

## 14. Not verified, and limits of this research

- **Search.** The shared web-search allowance (200 calls) was exhausted twice. Most findings come
  from opening known papers; searches for recent work on focal-stack inverse rendering, glint
  focus in stacking, insect photometric stereo, insect-wing ptychography and denoising before
  fusion returned nothing relevant, which is weak evidence of absence.
- **A fifth delegated pass could not be started**, so topics 8, 12 and 13 rest on fewer opened
  sources than the others.
- **[D] items** (content from prior knowledge, link resolved only): Fattal et al. 2007 (the
  resolver reached the ACM page but the title was not confirmed); Shroff et al. 2009; Chowdhury
  et al. 2012; Preibisch et al. 2014; Swoger et al. 2007; Kitagawa 2013; Fruciano 2016; Willson
  1994; Knauer et al. 2004; Feng et al. 2018.
- **Abstract-only** for most Optica, ACM, Springer, Elsevier and Nature papers: Neil 1997 (its
  axial-response formula as printed and whether it was shown in reflection), Tian and Waller
  2015 (both), Konda 2020, Hu 2020 (all numbers), Qian 2019 (objective and NA), Francken 2008 and
  Chen 2006 (hardware and image counts), Hegedüs 2006 and Goldstein 2006 (degrees of circular
  polarisation), Guichard 2009 and Trouvé 2013 (failure cases).
- **Relayed, not re-read by me:** every quote in topics 1 to 7 and 9 to 11 except the three
  spot-checks named at the top.
- **Rig facts assumed:** the A7CR's readout time (taken as the A7R IV's 100 ms); the effective
  f-number at 1x; the entrance-pupil distance (150 to 300 mm assumed) and the working distance;
  the live-view size; read noise at base ISO; whether a focus move is accepted during an exposure; whether the
  owner's green scarab has helicoidal cuticle; the lamp's angular size; micrometres per focus
  unit.
- **My arithmetic rests on approximations:** the Stokseth defocus factor; the arcsine sway
  kernel (exact only for whole cycles; 2.6 cycles leaves some frame-to-frame variation); ideal
  Fresnel reflection at index 1.56 for the glint; ideal circular polarisers; a filled pupil for
  the glint's blur disc; a square pixel aperture of full width for the sixteen-shot table; a
  Fresnel number of one as the edge of a clean shadow; photon-limited noise except where stated.
- **Prices** other than the Adafruit matrix and the Edmund filter are from memory.
- **Not found at all:** Fourier ptychography or phase-contrast LED imaging of an insect wing;
  ptychography through a photographic macro lens at NA 0.1; fringe projection or deflectometry
  on a beetle; a measured section thickness for structured-illumination sectioning at NA 0.15 or
  below; photometric stereo on pinned insects; birefringence imaging of wings with an ordinary
  camera; tone mapping of sparkle in photographs; a measured stills readout time for the A7CR.
