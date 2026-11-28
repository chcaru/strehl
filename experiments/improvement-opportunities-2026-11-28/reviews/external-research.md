**Labels.** [S] = the source says it. [S-x] = seen only in a search-result extract; the page itself was not opened. [I] = inference or arithmetic, not in a source. [U] = not verified. Area 2 I researched directly. Areas 1 and 3-6 came from three parallel research passes whose citations I relay; I spot-checked only the two 2026 arXiv items, which are real.

## 1. Competitor capabilities

**Zerene Stacker**
- [S] PMax (pyramid) is "very good at finding and preserving detail even in low contrast or slightly blurred areas" but "tends to increase noise and contrast, and it can alter colors somewhat". DMap (depth map) keeps smoothness and colour but finds less detail. "Neither method is ideal by itself", so users combine them by hand with a retouch brush whose source is any input frame or any output. https://zerenesystems.com/cms/stacker/docs/howtouseit
- [S] Why DMap halos at bristles, from the developer: "the depth map cannot slew quickly enough from background to bristle and back again"; "DMap is never able to show detail from two very different depths in a small neighborhood". https://www.photomacrography.net/forum/viewtopic.php?t=33128
- [S-x] "Transparent foreground": focused on the background, the lens "sees around small foreground objects" and the software keeps the strongest detail, so bristles go see-through; PMax is "very vulnerable". The documented fix is a sub-stack (Stack Selected). https://www.photomacrography.net/forum/viewtopic.php?t=34245
- [S] Slabbing is built in (slab size and overlap, run as batch tasks), but pre-crop, pre-rotate and pre-size break it ("a long-standing bug"). https://www.photomacrography.net/forum/viewtopic.php?t=41356
- [S-x] Practitioners report 10-13 frame slabs with 3 frames of overlap and 1-2 hours of retouching per image. https://blogs.otago.ac.nz/si-geology/?p=580
- [S] Synthetic stereo and rocking: each frame is shifted "in proportion to their position in the stack"; default 9 views from -4 % to +4 %; "Output image quality degrades for larger shifts". Built-in output is a side-by-side pair only; anaglyph, GIF and video need other tools. https://zerenesystems.com/cms/stacker/docs/syntheticstereo
- [S] No raw input (16-bit TIFF first); the DMap depth map saves as TIFF in Pro only; at least 100 MB of memory per megapixel; PMax "inversion halos" at strong contrast. https://www.zerenesystems.com/cms/stacker/docs/faqlist
- [S] StackShot control: start/end, step, settle time, pause/resume; a watch-folder PMax preview of about 1500 x 1000; Zerene "never communicates with the camera directly". https://www.zerenesystems.com/cms/stacker/docs/stackshot
- [S] Requests: a pause button ("on the list for some time"), batch slabbing, raw input, feathered brush with undo, click the output to jump to the source frame at that depth. https://www.photomacrography.net/forum/viewtopic.php?t=47928
- [S-x] Complaints: slower than Helicon (about 1.8:1 in the developer's own 100 MP test); preview and retouching not colour-managed. https://www.photomacrography.net/forum/viewtopic.php?t=13302

**Helicon Focus and Helicon Remote**
- [S] Method A is a contrast-weighted average, B a depth map (strict frame order), C a pyramid (handles crossings and deep stacks, can raise contrast and glare). Retouching copies from source frames. Exports: 3D model, depth map, aligned layers, an HTML focus animation. DNG output needs raw input plus Adobe DNG Converter. The scale bar is calibrated by hand and is valid only for the "same lens, focus, and camera position". Split stacks, command line, a dust map from one defocused white frame, and a shift-only "micro panorama". https://www.heliconsoft.com/focus/help/english/HeliconFocus.html
- [S] Helicon Remote combines focus and exposure bracketing with time lapse, drives StackShot, WeMacro and Trinamic motors, and supports "all modern Canon, Nikon and some Sony camera bodies". https://www.heliconsoft.com/heliconsoft-products/helicon-remote/

**Other stackers**
- [S-x] Affinity Photo has one algorithm and a Sources panel; Photoshop Auto-Blend draws "horrible results" complaints on deep stacks. https://community.adobe.com/t5/photoshop-ecosystem-discussions/focus-stacking-in-photoshop-horrible-results/m-p/8960499
- [S-x] Picolay (free): depth map, 3D views, red-cyan anaglyphs, rocking and rotating animations. https://www.majorgeeks.com/files/details/picolay.html
- [S-x] Focus Projects (Franzis): up to 400 frames, Windows only; no independent artifact test found. https://www.projects-software.com/tutorials/consistent-depth-of-field

**Rails and controllers**
- [S] StackShot 3X: three axes, rotary table, 0.5 s default settle, vertical load verified at 4.5 kg. https://cognisys-inc.com/focus-stacking/stackshot-3x-controller.html
- [S-x] WeMacro: 100 mm travel, 1 µm minimum step, no live view. https://luminous-landscape.com/focus-stacking-on-a-budget-a-review-of-the-wemacro-focus-stacking-rail/
- [S-x] MJKZZ: three-axis controller whose software runs on Windows or a Raspberry Pi. https://cdn.shopify.com/s/files/1/0081/7158/5651/files/FSS3AX.pdf
- [S-x] Novoflex Castel-Micro: "smallest repeatable stepsize: 0.2µ", 100 mm travel. https://novoflex.de/en/Focusing-rail-stepper-motor-driven-w-control-unit-network-cable-and-AC-adapter/CASTEL-MICRO
- [S-x] OM System in-camera stacking merges 3-15 frames to a JPEG. https://support.jp.omsystem.com/en/support/imsg/digicamera/qa/products/om1/
- [I] Every one of these controllers is blind to image content: none closes the loop from pixels to step size, exposure, retake or end of subject.

**Institutional rigs**
- [S] ALICE (NHM London): six cameras (dorsal, lateral, four angled at labels), baffled LEDs, barcode-driven renaming. https://dissco.github.io/PinnedInsect/ALICE.html
- [S-x] scAnt (Plum & Labonte, PeerJ 2021): about EUR 200 of hardware, two half-dome illuminator, stacking and masking before photogrammetry. https://peerj.com/articles/11155
- [S] Li & Nguyen 2019: stacked images "violate perspective image formation"; fixed-lens capture with scale and shift calibration gave camera poses at least 3x less noisy. https://arxiv.org/abs/1912.03005
- [S-x] Sphaeroptica (PLOS ONE 2024): a sphere of oriented stacked images with two-view triangulation, so measurement works without a mesh (meshes lose setae); under 1 % disagreement with micro-CT. https://arodes.hes-so.ch/record/14932/files/Gressin_2024_Sphaeroptica.pdf
- [S] GIGAmacro Magnify2: 20 x 24 in stage, "Automated Batch Capture", options for backlight, cross-polarisation and diffuser, web viewer with annotation. No specifications published there. https://www.gigamacro.com/
- [S-x] BK Plus / Passport II: Cam-Lift, Canon 5DS, Mitutoyo objectives, Capture One plus Zerene, fibre-optic flash, trans-illuminator. https://mq.edu.au/research/research-centres-groups-and-facilities/innovative-technologies/facilities/faculty-of-science-and-engineering-microscopy-lab/bk-plus-lab-system-macro-and-micro-high-resolution-imaging-system
- [S-x] Levon Biss, Microsculpture: about 8,000 frames per image, each body segment lit separately, about three days of shooting plus a week of post. https://www.levonbiss.com/microsculpture-1

**Community findings on pixel shift and stitching**
- [S] Pixel shift plus stacking: users combine frames in PixelShift2DNG, call Imaging Edge "rubbish", and stack in Zerene with alignment off; a "fast as possible" interval can give "horizontal streaky banding". https://www.photomacrography.net/forum/viewtopic.php?t=48032
- [S-x] Stack-and-stitch fails on parallax: per-stack scale correction misaligns neighbouring tiles; telecentric optics are the usual fix. https://www.photomacrography.net/forum/viewtopic.php?t=45868
- [S] The Sony in-camera focus bracket cannot be combined with pixel shift (A7R V): "there is no provision for pixel shift captures in combination with focus bracketing for focus stacking". https://diglloyd.com/blog/2022/20221215_1400-SonyA7R_V-PixelShift-FocusStacking-goof.html

**Features to match or beat**

| Feature | Who has it | User complaint |
| --- | --- | --- |
| Retouch from source frames or outputs | Zerene, Helicon, Affinity | Hours per image; finding the right frame; no feathering or undo (Zerene) |
| Two complementary merges | Zerene PMax/DMap, Helicon A/B/C | Combined only by hand |
| Sub-stacks and slabs | Zerene, Helicon | Error-prone; no batch slabbing |
| Bristle halos, transparent foreground | Nobody solves it | Depth map cannot slew; pyramid shows strongest detail |
| Synthetic stereo and rocking | Zerene, Picolay | Shift set as a percentage by trial; external tools for anaglyph/GIF |
| Depth map and 3D export | Helicon, Zerene Pro, Picolay | Uncalibrated z; 2.5D only |
| Scale bar | Helicon | Manual; invalid if focus or position changes |
| RAW in, DNG out | Helicon | Zerene has no raw input |
| Preview while shooting | Zerene watch folder | Does not steer capture |
| Batch and command line | Both | No pause |
| Stack-and-stitch | Helicon, GIGAmacro | Parallax with non-telecentric lenses |

## 2. What the Sony camera can do under remote control

**Flash with Pixel Shift Multi Shooting: verified**
- [S] The ILCE-7CR help guide and Sony's 7CR pixel-shift page both say: "The flash-syncing speed is 1/8 second." The optical wireless flash cannot be used; the interval should allow for flash recharge; flash output must be consistent between shots; bulb is unavailable; RAW File Type is locked to Uncompressed; four or sixteen frames. The remote-shooting page suggests a one-image test shot for checking flash settings, so flash is expected to work under PC remote. https://helpguide.sony.net/ilc/2370/v1/en/contents/0414M_pixel_shift_shooting.html and https://support.d-imaging.sony.co.jp/support/ilc/psms/ilce7cr/en/index.html
- [S] The A7R IV guide gives the same 1/8 s and lists Silent Shooting as locked On in pixel shift. https://helpguide.sony.net/ilc/1930/v1/en/contents/TP0002726382.html
- [I] So pixel shift on the 7CR runs on the electronic shutter. The 7CR page does not say so itself.
- [S-x] A studio tester used strobes with A7R IV pixel shift at 1/8 s. https://zekefranco.substack.com/i/173636951/setup-and-workflow
- [S] Interval values are not listed anywhere I could read; Sony recommends "Shortest".

**Flash outside pixel shift**
- [S-x] Normal sync is 1/160 s full frame, 1/200 s APS-C. https://sony.com.my/electronics/interchangeable-lens-cameras/ilce-7cr/specifications
- [S-x] The 7CR has no mechanical first curtain: "mechanical" mode is an electronic first curtain plus a mechanical second curtain, to 1/4000 s; electronic goes to 1/8000 s. https://www.dpreview.com/reviews/4533554911
- [S] With Shutter Type set to Electronic, the 7CR manual lists flash, long-exposure NR, bulb and anti-flicker as unavailable. Pixel shift is therefore the one electronic-shutter mode where Sony fires the flash. https://www.manualslib.com/manual/3228430/Sony-A7cr.html?page=306

**Electronic readout time**
- [S-x] A7R IV, measured by Kasson: about 1/10 s for a full-frame single shot; about 1/20 s with compressed raw in continuous mode; about 1/15 s in APS-C crop. https://blog.kasson.com/a7riv/how-fast-is-the-sony-a7riv-silent-shutter (the page returned 403; figures from the search extract)
- [S-x] A7R V: 1/10 s, and 7CR: 1/20 s with compressed raw; both are forum claims. https://www.fredmiranda.com/forum/topic/1823943/1
- [I] A readout near 0.1 s explains the 1/8 s sync: it is the shortest exposure with all rows open at once.
- [I] With short LED-lit exposures the rows are sampled over about 0.1 s, a quarter of a 2.6 Hz cycle, so sway becomes a row-dependent shift inside each frame rather than a uniform blur. A flash inside the all-rows-open window has neither.

**Dual conversion gain: verified for the sensor family, not for the 7CR itself**
- [S-x] Kasson, A7R IV: read noise drops between ISO 250 and ISO 320, where the camera switches to high conversion gain, and is essentially ISO-less above. https://blog.kasson.com/?p=28263 (403; search extract)
- [S] DxOMark: the A7R V and A7R IV "start high conversion gain between their ISO 200-400 settings". https://www.dxomark.com/sony-a7r-v-sensor-test/
- [U] No 7CR measurement retrieved; the photonstophotos charts are interactive and could not be read. Expect ISO 320, and confirm with the rig's own noise calibration.

**Pixel shift accuracy and the sixteen-shot mode**
- [S-x] Kasson, A7R IV: sixteen-shot MTF is "virtually identical" to a single-shot model at twice the pixel density; it "buys us no resolution at all" in cycles/mm and mainly reduces aliasing. https://blog.kasson.com/?p=28482
- [S-x] A commenter attributes checkerboard artifacts to camera motion or imprecision in the sensor movement. No published actuator accuracy figure was found. https://blog.kasson.com/?p=28513
- [S-x] Sony's Viewer fills motion areas from a single frame, at twice the noise. https://diglloyd.com/blog/2022/20221229_1322-SonyA7R_V-PixelShift-FrameAveraging.html

**Remote control surface**
- [S] The Camera Remote SDK lists the ILCE-7CR and runs on Linux ARMv8 and ARMv7. "Focus Position Setting" (read and move to an absolute focus position) was added for the 7CR in SDK 1.10. After a camera firmware update to 2.00 or later, the focus position values must be re-measured. https://support.d-imaging.sony.co.jp/app/sdk/en/index.html
- [S] **Risk flag.** Sony's PTP reference, version 2.02.00 (10 June 2026): "Camera Control PTP 2 commands may become unusable on some models from 2027, so their use is not recommended." Which models and commands is in the README, which I could not read. https://support.d-imaging.sony.co.jp/app/cameraremotecommand/en/index.html
- [S] In-camera Focus Bracket: step width 1-10 (relative), 2-299 shots, with interval and exposure smoothing settings. https://helpguide.sony.net/ilc/2370/v1/en/contents/211h_focus_bracket.html
- [S-x] Bright Monitoring exists on the 7CR as a custom-key function and works only in manual focus. Whether it is reachable over remote is [U]. https://www.manualslib.com/manual/3228430/Sony-A7cr.html?page=348
- [S] Live view magnifier steps are 1x, 3.1x, 4.7x, 6.1x, 9.4x; USB is 3.2. https://mhohner.de/sony-minolta/onebody/ilce-7cr
- [U] Remote live-view resolution and frame rate, remote aperture control and the lossless-compressed options are documented only in the SDK's API reference, which is not public. Aperture is a standard remote property on Sony bodies, from memory.
- [S-x] Sony's manual says to turn SteadyShot off on a tripod. https://www.manualslib.com/manual/3228430/Sony-A7cr.html?page=333
- [S-x] Kasson: an electronic first curtain leaves only second-curtain vibration; the electronic shutter has none. https://blog.kasson.com/a7riv/sony-a7riii-and-a7riv-shutter-shock

**The newer body, as an upgrade fact**
- [S] The A7R VI help guide gives a pixel-shift flash sync of 1/50 s (1/45 s at 0.5 EV steps), locks pixel-shift RAW to Lossless Compressed, and says Mechanical Shutter cannot be selected in the mode. https://helpguide.sony.net/ilc/2620/v1/en/contents/0414M_pixel_shift_shooting.html
- [S-x] 66.8 MP stacked sensor, readout about 19-20 ms (unofficial), a dual-gain readout mode, USD 4,499.99, shipped June 2026. https://petapixel.com/2026/05/13/sony-a7r-vi-has-a-stacked-66-8mp-sensor-and-captures-30-fps-bursts/

## 3. Lighting

**Flash**
- [S] Godox V1, t0.1 by Sekonic L-858D: full power 2.4 ms; 1/4 351 µs; 1/16 124-128 µs; 1/64 58 µs; 1/128 42-47 µs. Repeats agree within about 3 %. https://metebalci.com/blog/flash-duration-godox-v1
- [S] Stackers run several units at low power (four YN560III at 1/128, about 1/35000 s); studio heads are slow and often quoted as t.5. https://www.photomacrography.net/forum/viewtopic.php?t=44540
- [S] Output varies at 1/64 and more at 1/128; it scales with capacitor voltage squared. https://photomacrography.net/forum/viewtopic.php?t=40999&start=15
- [S] Dropped frames are the main practical failure; Allan Walls uses more units at lower power and about a 5 s cycle. https://allanwallsphotography.squarespace.com/blog/flash
- [S] Speedlights at full or half power for 300-600 frames overheat. https://www.photomacrography.net/forum/viewtopic.php?t=26604
- [S] Butterfly scales "twitch" under flash; the consensus cause is sudden heating and air turbulence. https://www.photomacrography.net/forum/viewtopic.php?t=45896
- [S-x] Colour shift across power was about ±225 K on an old Nikon SB-28, much smaller on a Canon 430EX II. https://www.photigy.com/school/color-temperature-shift-across-speedlites-power-levels-and-light-modifiers/
- [I] A 0.5 px rms sway at 2.6 Hz peaks at 11.6 px/s. Smear is 0.0014 px in 124 µs and 0.39 px at 1/30 s. Any speedlight setting freezes the sway inside a frame; what remains is frame-to-frame displacement, which is measurable.

**Continuous LED**
- [S] At 5x, ISO 64: an IKEA lamp (220 lm) gave 1/8 s; a Godox SL150W at 50 % and 170 mm gave 1/250 s, about 5 stops more. Lux at 1 m: Godox 10,000, IKEA about 120. https://photomacrography.net/forum/viewtopic.php?p=264820
- [S] High-CRI emitters in use: Bridgelux Thrive (5000 K, R9 95), Yuji CRI 98, Nichia 219B. Jansjö lamps measure about 70 lm. https://www.photomacrography.net/forum/viewtopic.php?t=43026
- [S] A pulsed-LED design needed about 400 lm·s at 2:1 and ISO 200, so 33-80 ms pulses from four high-power LEDs; it was abandoned. https://photomacrography.net/forum/viewtopic.php?t=40999
- [I] For 0.4 px rms sway, an exposure of a full sway period (0.385 s) or longer sees the whole oscillation, and 1/4 s sees most of it, so shortening from 1.3 s to 0.4 s gains almost nothing. About 1/15 s cuts the blur roughly 3x and 1/60 s roughly 13x.

**Polarisation**
- [S] Crossed polarisers remove glare well on biological subjects, render metallic ones almost black, and are light-hungry. https://www.photomacrography.net/forum/viewtopic.php?t=35599
- [S] Light must be polarised after diffusion; with a cylindrical diffuser only some reflections cancel. http://www.photomacrography.net/forum/viewtopic.php?t=9022
- [S] A museum drawer imager already automates this: a motorised wheel with two orthogonal polarisers and a UV-pass filter, plus UV/white/740/940 nm LED banks, seven images in about 2 minutes, about USD 4,500 (Chan et al. 2022). https://pmc.ncbi.nlm.nih.gov/articles/PMC9715708/
- [S-x] Ma et al. 2007 separate specular and diffuse normals with polarised gradient light; specular normals carry the finest detail. https://vgl.ict.usc.edu/Research/FaceScanning/
- [S-x] Transparent wings show stable thin-film "wing interference patterns", visible against black and invisible against white (Shevtsova et al., PNAS 2011). https://pmc.ncbi.nlm.nih.gov/articles/PMC3021046
- [I] Those colours are specular reflections, so crossing removes them with the glare. For a dragonfly wing the useful product is the pair: cross shows veins and pigment; parallel minus cross shows glare plus interference colour. The 2-3 stop cost is an estimate.

**Diffusion, back light, direction, UV, ptychography**
- [S-x] What matters is how much of the sphere around the subject the diffuser covers. http://extreme-macro.co.uk/macro-diffusion/
- [S-x] On wing stacks, a slight shift of subject or light changes the interference colours completely. https://petapixel.com/2026/05/23/the-hidden-world-of-insect-wings-revealed-by-photographer/
- [S-x] A museum report found RTI enhances relief but gives no 3D data, and judged focus stacking more appropriate for insects. https://collections.naturalsciences.be/projects/synthesys-3/Report%20Synthesys%203%20JRA1%20Objective%201%20task%203.pdf
- [S-x] Photometric stereo with focal stacking gives normals at far higher resolution than depth from focus; near lights cause "cupping". https://www.eecs.yorku.ca/~mbrown/pdf/ijcv2012.pdf
- [I] No published system combining photometric stereo with insect focus stacks was found.
- [S] UV fluorescence (Brecko et al., PLoS ONE 2016): four 9 W 365 nm bulbs and a yellow filter, 1/10-0.6 s exposures; UV showed wing veins that flash did not. Fading and operator safety are not discussed. https://pmc.ncbi.nlm.nih.gov/articles/PMC4990233/
- [S-x] Fourier ptychography (Zheng, Horstmeyer, Yang 2013) works on thin slides; reflective versions are capped unless illumination NA exceeds imaging NA, and diffuse reflection from thick samples may prevent reconstruction. https://www.doi.org/10.1038/NPHOTON.2013.187 and https://arxiv.org/pdf/2008.10308
- [I] Not realistic for a rough, thick insect at NA 0.1. The incoherent uses of a programmable array (dark-field sectors, direction channels) are.

## 4. Computational techniques

Fit verdicts are [I], for a reflected-light stack at NA about 0.1, non-telecentric, 61 MP Bayer, four-shot available.

- **Depth from focus.** Nayar & Nakagawa, "Shape from Focus" (PAMI 1994): a modified-Laplacian focus measure with interpolation around the peak for sub-step depth. https://www.ri.cmu.edu/publications/shape-from-focus Moeller et al., "Variational Depth from Focus Reconstruction" (TIP 2015): a regulariser makes the depth noise-robust. https://arxiv.org/pdf/1408.0173 Suwajanakorn et al. (CVPR 2015) handle an uncalibrated stack with parallax. https://openaccess.thecvf.com/content_cvpr_2015/html/Suwajanakorn_Depth_From_Focus_2015_CVPR_paper.html *Fit:* good; this is exactly the setting, and a known noise model weights the data term. It fails on textureless membrane and speculars, so confidence must be an output. Learned versions (DDFF 2018, DFV 2022) train on ten or fewer small slices: poor fit.
- **Joint all-in-focus plus depth.** Aguet, Van De Ville, Unser, "Model-Based 2.5-D Deconvolution for Extended Depth of Field in Brightfield Microscopy" (TIP 2008): the specimen is a textured surface convolved with the 3-D PSF; texture and topography are updated alternately. https://bigwww.epfl.ch/publications/aguet0802.html *Fit:* closest published model for an opaque subject; assumes one surface per pixel, so use it on tiles, not wings.
- **Deconvolution.** No paper on reflected-light macro stacks was found. Diffraction MTF: cutoff 1/(λN). https://www.imatest.com/docs/diffraction-and-optimum-aperture/ *Fit:* full 3-D deconvolution suits fluorescence volumes. The useful form is a 2-D Wiener inverse with a measured per-channel PSF and the known noise.
- **Occlusion and halos.** Liu, Narasimhan, Dubrawski, "Matting and Depth Recovery of Thin Structures using a Focal Stack" (CVPR 2017): a formation model for occlusion by thin structures recovers matte and depth; fails when occluder and background colours match or the depth gap is small. https://ri.cmu.edu/?p=120309 Also Jacobs, Baek, Levoy, "Focal Stack Compositing" (2012). https://graphics.stanford.edu/papers/focalstack/ Hasinoff & Kutulakos, "Light-Efficient Photography" (PAMI 2011). https://people.csail.mit.edu/hasinoff/lightefficient/ *Fit:* the most valuable family for bristles. NA 0.1 is a ±5.7° cone, so only thin occluders can be seen around.
- **Two surfaces at one pixel.** Schechner, Kiryati, Basri, "Separation of Transparent Layers using Focus" (IJCV 2000): finds the focus setting of each superimposed layer, then removes the other layer's blurred contribution. https://doi.org/10.1023/A:1008166017466 *Fit:* direct for a wing over veins or background. Ill-conditioned when the gap is under about one depth of field (λ/NA², about 55 µm).
- **Multi-frame super-resolution.** Wronski et al., "Handheld Multi-Frame Super-Resolution" (SIGGRAPH 2019): builds RGB from raw bursts using sub-pixel offsets, by kernel regression with a robustness mask; it depends on aliasing. https://arxiv.org/abs/1905.03277v2 *Limits here:* sensor Nyquist is 133 cy/mm. The green diffraction cutoff is 140-152 cy/mm at N = 13-12, that is 0.53-0.57 cy/px, with MTF 42 % at 0.25 cy/px, 14 % at 0.4 and 1.3 % at Nyquist. Four-shot is a real gain (red and blue Nyquist rise from 0.25 to 0.5 cy/px). Sixteen-shot samples a band the lens does not pass. Sway blur over a full cycle multiplies MTF at 0.4 cy/px by 0.88, 0.55 and 0.15 for 0.2, 0.4 and 0.6 px rms, so sway costs more than any super-resolution adds. The transferable part is the merge on measured sample positions.
- **Lucky imaging.** Law, Mackay, Baldwin (A&A 2006): frame selection gives near-diffraction-limited images. https://arxiv.org/abs/astro-ph/0507299 *Fit:* good for quasi-periodic sway; needs repeats and a blur score independent of content.
- **Deblurring with a measured path.** Joshi et al., "Image Deblurring using Inertial Measurement Sensors" (SIGGRAPH 2010). https://microsoft.com/en-us/research/wp-content/uploads/2016/02/imu_deblurring.pdf Ben-Ezra & Nayar, "Motion Deblurring Using Hybrid Imaging" (CVPR 2003): a second fast camera measures the motion. https://www1.cs.columbia.edu/CAVE/projects/motion_deblur/motion_deblur.php Raskar et al., "Coded Exposure Photography" (SIGGRAPH 2006). https://web.media.mit.edu/~raskar/deblur/ *Fit:* live view or a sensor can play the second camera; the code can be applied by fluttering the LED.
- **Burst denoising.** HDR+ (Hasinoff et al., 2016): pairwise Wiener merge on Bayer raw. https://research.google/pubs/burst-photography-for-high-dynamic-range-and-low-light-imaging-on-mobile-cameras/ *Fit:* the classical form with a known variance suits repeats and highlight groups.
- **Flat-field self-calibration.** Kuhn, Lin, Loranz (PASP 1991): gains solved from displaced images of the same scene. https://scilit.com/publications/353c3d86de6be983306077bd6c36f559 BaSiC (Peng et al., 2017): low-rank shading from about 10 images. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5472168/ *Fit:* strong. One-pixel shifts constrain only fine-scale gain; tile overlaps constrain shading.
- **Learned fusion, 2023-2026.** ZMFF (2023, zero-shot). https://dblp.org/rec/journals/inffus/HuJLM23 StackMFF (2025, 3-D CNN on synthetic stacks). https://sciety.org/articles/activity/10.21203/rs.3.rs-5315538/v1 "Generative Multi-Focus Image Fusion" (Dec 2025, adds latent diffusion that reconstructs missing content). https://arxiv.org/abs/2512.21495 Criticism, MFFW (2020): on real pairs "most state-of-the-art methods… cannot robustly generate satisfactory fusion images". https://arxiv.org/abs/2002.04780 *Fit:* none demonstrated at 61 MP, on linear RAW, or on 100+ planes; generative repair invents detail. Comparator only; licences unchecked.
- **3-D from stacks.** DISC3D (Ströbel et al., 2018). https://pmc.ncbi.nlm.nih.gov/articles/PMC5968080 "Practical High-Fidelity Novel-View Synthesis of Mounted Lepidoptera" (Overdulve, Jorissen, Michiels; WACV 2027): hand-held stacking, a first-surface mirror for the underside, mirror-aware Gaussian splatting. https://arxiv.org/abs/2606.31679 MicroSplat (Mineyev et al., Sept 2026): a controlled focus sweep per view beats blur-aware splatting; arm poses warm-start the fit. https://arxiv.org/abs/2610.23899 *Fit:* stack first, then splat; needs a rotation axis; iridescence and transparency break consistency.
- **View synthesis from one stack.** Levin & Durand, "Linear view synthesis using a dimensionality gap light field prior" (CVPR 2010): new viewpoints from a focal stack without depth estimation. https://webee.technion.ac.il/people/anat.levin/papers/dimgap/LevinDurand2010-dimgap.pdf *Fit:* feasible within ±5.7°, enough for stereo or wiggle.
- **Axial colour from the stack.** No academic paper found; two patents cover per-channel sharpest-slice selection. https://patents.google.com/patent/US8953058B2/en *Fit:* straightforward; check the claims first.
- **Perspective.** MaCal (Weng et al., 3DV 2021): a rail-moved stack "removes the perspective effects and creates a parallel projection". https://www.geomar.de/fileadmin/content/forschen/fb2/mg/omv/macrocalibration.pdf *Fit:* a lens-focused stack is the opposite case: perspective about the entrance pupil, so scale varies with depth and one scale bar is right at one depth only.
- **Tile stitching.** MIST (Chalfoun et al., 2017): a stage model from pairwise translations, then a constrained search. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5504007/ ASHLAR (2022, MIT licence). https://pmc.ncbi.nlm.nih.gov/articles/PMC9525007 *Fit:* good with a commanded stage; flat-field first; parallax in overlaps needs depth-aware seams.

## 5. Motion hardware and vibration

- [S-x] WeMacro: 0.3125 µm per pulse; a reviewer measured about 190 µm for 200 nominal 1 µm steps. https://www.wemacro.com/?p=337
- [S] Littlefield drove a microscope fine focus with a StackShot controller: mean step 0.0625 µm over 132 moves, measured with the stacker's own alignment; about 300 µm of free play unless always driven against gravity. https://www.photomacrography.net/forum/viewtopic.php?p=71799
- [S-x] THK KR repeatability by grade: ±0.01, ±0.005, ±0.003 mm; the KR20 has a 1 mm lead. https://www.orientalmotor.com/linear-actuators/thk-linear-slides.html
- [S-x] Zaber X-LSM025A: 0.0476 µm microstep, under 3 µm repeatability, under 12 µm backlash; with a linear encoder under 2.5 µm and 5 µm. https://www.zaber.com/products/linear-stages/X-LRM-DE/specs
- [S-x] Piezo objective scanners: 100-800 µm travel, 19-35 ms settle, 20 nm repeatability. https://www.pi-usa.us/en/products/microscope-stages-bio-imaging-life-sciences/p-725xdd-pifoc-high-dynamics-piezo-scanner-200370/
- [S-x] Repeatability is often up to ten times a vendor's quoted resolution. https://alioindustries.com/whitepapers/minimum-step-size/
- [I] At NA 0.1 the depth of field is about 55 µm, so micron-class open-loop repeatability is enough for Z and piezo travel is too short. For tiling, ±3-10 µm is 2-7 px at 2.8x: the stage guarantees overlap and images close the loop.
- [S] A forum member doing sixteen-shot pixel shift: sorbothane gave a 3-4 Hz resonance, bungee suspension crept, an air and spring frame was worse than nothing. Advice: couple camera and subject rigidly on a heavy base, wait 5-10 s, test with the stacker's logged offsets. https://www.photomacrography.net/forum/viewtopic.php?t=49711
- [S] Tap each part while watching live view at 200 %; air movement is often the worst cause; move the subject, not the camera. https://www.photomacrography.net/forum/viewtopic.php?t=44540
- [I] Isolators resonating at 3-4 Hz sit beside a 2.6 Hz sway and would not attenuate it. A common rigid frame is the right cure.
- [S-x] ADXL355 noise density 22.5 µg/√Hz; ADXL345 290 µg/√Hz. https://www.analog.com/ADXL355
- [I] Acceleration is (2πf)²x. At 2.6 Hz, 0.5 µm is 13.6 µg. The ADXL355 floor equals 0.83 µm/√Hz there: 2.6 µm rms in a 10 Hz band, useless per exposure; 0.26 µm in a 0.1 Hz band, a steady line after tens of seconds. Cheaper parts cannot see it. It also measures one body, while blur is camera minus subject.
- [S-x] SM-24 geophone: 28.8 V/(m/s), 10 Hz natural frequency. https://www.sparkfun.com/geophone-sm-24-with-insulating-disc.html
- [I] 0.5 µm at 2.6 Hz would give about 16 µV, well above amplifier noise: a better cheap sentinel, still absolute. The camera's own registration is the only sensor of the quantity that matters.
- [S-x] Rotation: scAnt uses a two-axis stepper gimbal with axes through the dome centre. https://peerj.com/articles/11155

## 6. Outputs and uses

- [S-x] IIIF has a Physical Dimensions service (`physicalScale`, `physicalUnits`) so a viewer can draw a ruler. https://iiif.io/api/annex/services
- [S-x] NIST publishes an OpenSeadragon scale-bar plugin. https://pages.nist.gov/OpenSeadragonScalebar
- [S] Morphometrics: 2-D scans of dragonfly forewings read 0.47 mm short on about 29 mm (1.6 %) because a "two dimensional image does not allow compensation for wing curvature or the angle". https://pmc.ncbi.nlm.nih.gov/articles/PMC3677344/
- [S] Audiovisual Core has terms for capture device, creation technique, subject part and orientation, specimen reference, derivation and regions of interest. No physical pixel-size term was found in the part read. https://ac.tdwg.org/termlist/
- [S-x] Zerene now writes contributing source images and registration values into its output description. https://www.zerenesystems.com/cms/stacker/docs/modificationhistory
- [S-x] HDR stills: ISO 21496-1 gain maps are adopted by Google and Apple. https://developer.android.com/media/platform/hdr-image-format
- [S-x] One photographer's guide calls gain-map JPEG the only HDR format safe in all browsers. https://gregbenzphotography.com/other/which-file-formats-to-use-for-photography/
- [S-x] Sketchfab hosts macro-photogrammetry insects built from stacked views. No product exporting GLB was found. https://sketchfab.com/3d-models/experiment-makro-photogrammetry-485182f177b2485189fa91cee153dce6
- Stereo, wiggle and focus-through outputs are covered under Zerene, Picolay and Helicon in area 1. No source for large-print dimensions was found.

## Ideas this suggests for Strehl

**Where I would start** [I]: ideas 1, 6 and 12 together attack the measured sway and are documented by Sony as possible; 14-17 address wing glare; 25 and 26 are the problem no competitor solves; 22 and 23 remove the competitors' largest time sink.

Each idea: what; *why here*; *risk*; *test*.

**Freezing motion and using light better**
1. **Flash-lit pixel-shift groups.** Fire a speedlight at 1/16-1/64 power in each of the four frames at Sony's 1/8 s sync, LED off. *Why here:* the Pi already switches the light and the engine can register the four frames. *Risk:* output variation at low power, highlight groups need flash power control, membranes may twitch, heat over thousands of pops. *Test:* one group on the calibration slide, flash against LED; compare per-frame sharpness.
2. **Light pulse as a global shutter.** In a dark enclosure, pulse a flash or LED from the Pi inside the window when all rows integrate, in any drive mode. *Why here:* needs light and camera on one clock. *Risk:* timing jitter between Pi and camera; the 7CR readout time is unmeasured. *Test:* 1 ms pulses at stepped delays; partial-frame illumination maps the window.
3. **Exposure-gated high-power COB.** A 100-150 W high-CRI COB lit only during the exposure, for 1/50-1/250 s frames. *Why here:* shutter timing is known, so heat and glare stay low. *Risk:* row-dependent shift from the rolling readout needs a row-wise registration model; air currents on a wing. *Test:* exposure ladder from 1/4 s to 1/250 s on the slide.
4. **Vibration budget ladder.** An automatic run that shortens the shutter while raising light, fits sharpness against exposure time, and reports the rig's usable ceiling. *Why here:* joint control of light and shutter. *Risk:* light power linearity. *Test:* automate the ladder in idea 3.
5. **Exposure planner around the gain step.** Choose shutter and ISO per subject from the noise model and the measured sway, using ISO 320 for short frames and the highlight group for the lost headroom. *Why here:* only this system knows both its noise and its blur. *Risk:* the 7CR gain step is unverified; less headroom means more highlight work. *Test:* ISO 100 at T against ISO 320 at T/3.2, compare detail SNR at 0.25-0.5 cy/px.
6. **Sway-aware pixel-shift merge.** Register each of the four frames and resample at measured positions instead of assuming exact one-pixel shifts. *Why here:* the engine holds the raw frames. *Risk:* offsets under 0.1 px may be below registration noise. *Test:* nominal against measured-offset merge on a fine target; look at checker residue.
7. **Lucky frames per plane.** Take a few short repeats, score blur, keep or weight the best; extend retakes from "bad plane" to "blur percentile". *Why here:* capture, scoring and retake share one loop. *Risk:* capture time; a score biased by content. *Test:* 20 groups at one plane, best 5 against all 20, with a flat-area control.
8. **Phase-gated pulses.** Track sway phase and light only near turning points: a 50 ms window there smears about 0.06 px against 0.56 px at the zero crossing. *Why here:* needs a motion estimate and the light together. *Risk:* phase prediction; amplitude is not stationary. *Test:* predict the gain offline from recorded live-view tracks.
9. **Coded-light exposure.** Flutter the LED with a pseudo-random code so the blur is invertible, with the path from live view. *Why here:* no shutter hardware needed. *Risk:* path accuracy at sub-pixel scale; half the light. *Test:* coded against continuous 1 s exposures with a known injected motion.
10. **Measured settle gate.** Replace fixed delays with "expose when tracked sway is below threshold". *Why here:* rail controllers use blind timers. *Risk:* live view may be unavailable between frames. *Test:* replay existing tracks to see the time saved.
11. **Geophone sentinel.** Flag footsteps and doors, and retake those planes. *Why here:* retake logic exists. *Risk:* absolute, not relative, motion. *Test:* SM-24 on the table against registration residuals for one stack.
12. **Per-frame light normalisation.** Log a photodiode or reference patch per frame and correct before fusion. *Why here:* flash variation otherwise appears as checker or banding. *Risk:* small. *Test:* frame-to-frame spread over 100 flashes.
13. **Sixteen-shot advisor.** Compute optical cutoff against sampling and advise against sixteen-shot below about 0.6 cy/px; spend the frames on averaging. *Why here:* the app knows magnification and effective aperture. *Risk:* blue channel and low-magnification cases. *Test:* one sixteen-shot against four averaged four-shot groups.

**Light as a controlled variable**
14. **Switched polarisation banks.** Two LED banks behind orthogonal film and a fixed analyser; the Pi picks cross or parallel with no moving part. *Why here:* other tools cannot change polarisation per frame. *Risk:* 2-3 stops lost; bank geometry must match. *Test:* two film-covered lamps on one plane.
15. **Specular and diffuse layers in Develop.** Shoot cross and parallel per plane, fuse with one index map, and expose "glare" and "interference colour" as controls. *Why here:* one registered capture. *Risk:* metallic cuticle goes black; capture time doubles. *Test:* subtract on one wing region.
16. **Cross-polarised group as highlight recovery.** It recovers the colour under a specular instead of only unclipping it. *Why here:* highlight groups already exist. *Risk:* loses interference colour in that layer. *Test:* both methods on the same clipped vein.
17. **Wing mode.** Black background with specular-angle light for interference patterns, plus a switchable transmitted or dark-field back light, each a channel per plane. *Why here:* channels stay registered. *Risk:* colours shift with any movement. *Test:* black card against white card.
18. **Direction channels.** Four to eight switched sectors (an addressable ring) fused with the main depth index, giving normals and a raking-light view. *Why here:* photometric stereo on stacks is unpublished for insects. *Risk:* capture time times N; near-light cupping. *Test:* four lamps on a beetle elytron.
19. **Chrome-ball light probe.** Shoot a bearing ball to record each channel's direction and extent in the rig profile. *Why here:* makes lighting presets repeatable. *Risk:* small. *Test:* one frame per channel.
20. **UV fluorescence channel.** A switched 365 nm source and blocking filter. *Why here:* a registered extra channel. *Risk:* eye safety needs an interlock; fading unstudied. *Test:* one stack with a 365 nm torch.

**Merge quality**
21. **Depth-addressed retouch brush.** The brush picks the source plane from the depth under the cursor; the wheel walks depth. *Why here:* aligned planes and depth are already on the GPU. *Risk:* smoothness at 61 MP. *Test:* latency on a 400 px tile.
22. **Automatic slabs.** Render overlapping slabs as cached retouch sources. *Why here:* a fast engine and known focus positions replace a hand workflow. *Risk:* cache size. *Test:* count artifacts fixable from a slab against a single plane.
23. **Transparent-foreground detector.** Flag pixels where the chosen plane lies far behind a neighbouring foreground structure. *Why here:* step size and aperture give the expected see-around radius. *Risk:* false alarms on real membrane. *Test:* compare with a hand-marked bristly stack.
24. **Layered matte at bristle crossings.** Solve foreground alpha and background from frames focused behind the bristle. *Why here:* full RAW stack and known defocus growth per plane. *Risk:* ill-posed when colours match. *Test:* a hair above printed texture at measured gaps.
25. **Two-layer output for membranes.** Detect bimodal focus profiles, emit front and back layers, and add planes where bimodality appears. *Why here:* capture can respond to the detection. *Risk:* gaps under about 55 µm; glare makes false peaks. *Test:* two printed transparencies at known separations.
26. **Automatic blend of two merges.** Blend a pyramid and a depth-map merge by noise-gated confidence. *Why here:* the noise model says where the pyramid amplified noise. *Risk:* seams. *Test:* blind comparison on three stacks.
27. **Stopped-down guide stack.** A coarse stack at a smaller aperture supplies occlusion order and low frequencies. *Why here:* remote aperture control lets it interleave. *Risk:* focus shift with aperture; more exposure. Its use as a manual community technique is from memory [U]. *Test:* compare the foreground mask from wide-open and stopped-down stacks on one bristly region.
28. **Noise-aware deconvolution.** A per-channel Wiener inverse from a measured PSF. *Why here:* aperture, magnification and noise are known; pixel shift removes demosaic blur. *Risk:* amplifies seams and residual sway. *Test:* slanted-edge MTF before and after, flat control first.
29. **Per-channel focus offset.** Measure red, green and blue best-focus offsets across the field and merge each channel at its own. *Why here:* fully sampled channels and known steps. *Risk:* varies with field and magnification; patents. *Test:* per-channel peak index at centre and corners.
30. **Self-calibrated gain map.** Solve pixel gain from the four shifted frames, and shading across tiles. *Why here:* shifts are commanded. *Risk:* low frequencies are unconstrained by one-pixel shifts. *Test:* compare with a conventional flat.
31. **Robust temporal merge.** Pairwise Wiener shrinkage with the known variance for repeats and highlight groups. *Why here:* a calibrated model replaces a tuned constant. *Risk:* sway reads as mismatch. *Test:* temporal sigma against the model on a flat area.
32. **Depth map with confidence.** Peak-fit focus curves and regularise, weighted by the noise model. *Why here:* focus positions are known, not guessed. *Risk:* confident-wrong peaks on speculars. *Test:* a tilted textured target of known slope.
33. **Model-based refinement on ambiguous tiles.** Joint texture and topography with a measured PSF. *Why here:* known step and PSF. *Risk:* compute; one-surface assumption. *Test:* one 512 px tile.
34. **Learned fusion as a second opinion.** Flag pixels where a public stack-fusion model's focus map disagrees with the engine. *Why here:* cheap review aid. *Risk:* sRGB training gap; licences. *Test:* ten bristle-crossing crops.
35. **Retouch-triggered re-capture.** Mark a region and re-shoot only the planes at that depth, with different exposure or light. *Why here:* no separate tool can ask for new data. *Risk:* drift between sessions. *Test:* re-shoot five planes a day later and measure the residual.
36. **Coverage-driven capture.** Use the live merge to find regions with no sharp plane and the end of the subject. *Why here:* controllers and in-camera bracketing are blind. *Risk:* false gaps on featureless areas. *Test:* remove every third plane from a stack and check the map.
37. **Fast scout pass.** A coarse single-shot or in-camera-bracket pass maps depth extent before the full capture. *Why here:* the plan then sets planes and exposure. *Risk:* whether the bracket drive starts over remote; its relative step units. *Test:* time one 50-frame bracket.

**Geometry, stage and 3-D**
38. **Scale-per-step calibration and projection choice.** Fit magnification against focus position; render pinhole or orthographic. *Why here:* focus steps are logged and repeatable. *Risk:* pupil shift, hysteresis. *Test:* stage micrometer across the focus range.
39. **Automatic scale bar.** Write µm per pixel to metadata and draw a non-destructive bar that states its depth. *Why here:* Helicon needs manual recalibration. *Risk:* scale varies with depth. *Test:* predicted against measured at three focus positions.
40. **Depth-corrected measurement.** 3-D distances from the depth map. *Why here:* calibrated z; answers the 1.6 % wing error. *Risk:* depth noise on membrane. *Test:* a micrometer slide at a known tilt.
41. **Stage metrology by image.** Calibrate step, backlash and repeatability of any rail with the camera. *Why here:* works for a by-hand rail too. *Risk:* thermal drift. *Test:* 100 moves on the slide.
42. **Stage-model tile stitching.** Commanded grid, overlap correlation, global solve, depth maps stitched alongside. *Why here:* the grid is known. *Risk:* parallax in overlaps. *Test:* a 2 x 2 hand-shifted grid on a flat target.
43. **Calibrated stereo, anaglyph and wiggle.** Set shifts in degrees from real geometry, capped near the aperture half-angle. *Why here:* no percentage guessing or external tools. *Risk:* occlusion-edge artifacts. *Test:* a ±2° pair from an existing stack.
44. **Rotation axis.** Real stereo pairs, then stack-then-splat 3-D with stage poses as a warm start. *Why here:* poses are known. *Risk:* mounting; iridescence breaks consistency. *Test:* 24 hand-rotated views in an off-the-shelf pipeline.

**Outputs and workflow**
45. **Focus-through and stack-build video.** *Why here:* planes are already aligned. *Risk:* flicker. *Test:* export one clip.
46. **Scaled relief export (GLB/OBJ) with a confidence mask.** *Why here:* z is physical. *Risk:* 2.5-D only; setae lost. *Test:* stack a known step object.
47. **Deep-zoom publishing.** IIIF tiles, a viewer bundle, a ruler from the physical-dimensions service, optionally a focus slider from slabs. *Why here:* scale and slabs exist. *Risk:* hosting size. *Test:* publish one image.
48. **Specimen metadata sidecar.** Audiovisual Core and Darwin Core fields filled from the capture recipe. *Why here:* only an integrated system knows the recipe. *Risk:* few artists care. *Test:* have a collections person review one record.
49. **HDR output.** Gain-map JPEG and HDR AVIF. *Why here:* fused highlight groups hold real specular headroom. *Risk:* patchy viewer support. *Test:* one wing image in Chrome and on a phone.
50. **Honest print sizing.** Recommend a maximum print size from measured sharpness, not pixel count. *Why here:* the system measures its own resolution. *Risk:* taste. *Test:* a slanted edge in a stack, then a test strip.
51. **Queue with pause and yield.** *Why here:* a long-standing Zerene request. *Risk:* low. *Test:* UI frame times while a queue runs.
52. **Body upgrade as an option.** The A7R VI syncs flash at 1/50 s in pixel shift, reads out about five times faster and allows lossless pixel-shift RAW. *Why here:* removes the rolling-readout problem in idea 3. *Risk:* cost; remote support for it is new. *Test:* none cheap; rent one.

## Not verified

- **Sony flash with pixel shift:** verified in Sony's own 7CR documents (1/8 s). Not verified: that the 7CR runs pixel shift on the electronic shutter (stated for the A7R IV and VI only), the interval values, and behaviour with radio triggers.
- **Dual gain:** ISO 320 is sourced for the A7R IV and A7R V only; no 7CR measurement.
- **7CR electronic readout time:** only a forum claim; the 0.1 s figure is the A7R IV's.
- **SDK details:** live-view size and rate, remote aperture, remote Bright Monitoring, lossless options, and which commands the 2027 PTP warning covers.
- **Failed fetches:** Kasson's blog (403), the scAnt paper (403), a Sony article on flash with the electronic shutter (403). Their content above comes from search extracts.
- **Area 1:** "Dun Inc" (sources name Visionary Digital), Macropod and GIGAmacro specifications, Stonemaster (nothing found), Focus Projects artifact handling, current Helicon Remote support for Sony bodies, ALICE throughput.
- **Areas 3 and 5:** the light cost of crossed polarisers, MPU-6050 noise density, and THK figures (from a reseller page).
- **Area 4:** Fried 1978 not retrieved; the IFCNN, U2Fusion and SwinFusion citations came from secondary lists; licences of learned-fusion and stitching code unchecked.
- **Area 6:** JPEG XL and AVIF gain-map browser support in late 2026; GLB export by any competitor.
