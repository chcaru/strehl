# External systems and practice: what others automate, and what Strehl could take

Date: 2026-12-05. Web research only; nothing here was measured on the rig.

This continues the outside-research appendix of the first survey
([external-research.md](../../improvement-opportunities-2026-11-28/reviews/external-research.md),
conclusions in [the November proposal](../../../docs/proposals/2026-11-improvement-opportunities.md),
sections 6, 9 and 10). Topics that survey already holds are not repeated: flash with pixel
shift, switched polarisation banks, direction channels as a bare idea, UV fluorescence, XY
tiling by the MIST/ASHLAR method, a rotation axis and Gaussian splats, depth map / stereo /
IIIF / gain-map outputs, and the Zerene/Helicon retouching complaints. Where an item below
touches one of its items, the November identifier is given (R7, O5, W6, U36 and so on).

## How this was done, and its limits

- Five parallel research passes (digital microscopes; museum rigs and standards; stacking
  software; practitioners; hardware) plus my own pass on automated macro systems. I relay
  their citations.
- **Labels.** [S] = a page opened in this round says it. [S+] = I re-opened the page myself
  and confirmed the statement. [S-x] = seen only in a search-result extract. [I] = inference
  or arithmetic, not in a source. [U] = unverified or from memory. "Vendor claim" marks
  marketing copy nobody could check independently.
- **Re-opened and confirmed by me [S+]:** the Keyence roughness-enhancement patent (formula,
  four ring regions, a stack per direction, colour from an all-on frame); PICOLAY's 2026
  change list; the Helicon Focus 9 beta page; Nikon's Z8 pixel-shift-with-focus-shift guide;
  Littlefield's glare thread and his telecentric-converter post; Zerene's depth-of-field
  table page; the closeuphotography 10x test; the hung-spring isolation article; the
  ARCoptix rotator page; the Cologne RTI dome design page; Brehm 2025 (through the journal's
  XML); the Bridgelux Thrive sheet (read as a PDF); GIGAmacro, Macroscopic Solutions,
  Cognisys, MJKZZ, Stonemaster, WeMacro and Novoflex product pages.
- **Limits.** The web-search allowance shared by the passes ran out about two thirds of the
  way through each; later facts come from direct fetches of known addresses. Not reached at
  all: Reusens, Hallmén, Ruperez, Shahan, Bertner; r/macro, r/focusstacking, DPReview;
  Nikon ShuttlePix beyond one extract; Leica M205; Dun Inc. (its site refused connections).
  Section 7 lists every gap.
- **Licences.** No source code of a GPL project was opened. scAnt (MIT), focus-stack (MIT),
  OpenFocus (Apache-2.0) and InSelect (modified BSD) were read at README level only.

## 1. Commercial digital microscopes and automated macro systems

### 1.1 What they do that a camera and a stacker do not

| Capability | Who ships it | How it works (where known) | Strehl / November survey |
| --- | --- | --- | --- |
| Lighting kept with the picture and changed afterwards | Keyence "Multi-lighting" | Five frames per target (ring plus four directions); display is a blend of the nearest three | Direction channels exist as an idea (R7); storing them with the photograph and a light control in Develop do not |
| Relief from opposite lights | Keyence "Optical Shadow Effect"; Evident "shaded relief" (mechanism undisclosed) | Per pixel (A - B)/(A + B) of two depth-composited stacks lit from opposite sides | Not in the survey |
| The machine proposes the lighting | Keyence "Search Lighting"; Zeiss and Evident "Best Image"; Hirox "AI selects settings" | Cycle light states in live view, score a region; or show a gallery and let the user pick | Not in the survey |
| Glare removed by merging differently lit frames | Keyence, Tagarno (free firmware, 2023) | Rule unpublished | R7(b) already proposes per-pixel minimum across directions |
| Live all-in-focus picture | Keyence, Hirox, Leica, Zeiss Visioner 1 | Fast sweep fused on the fly; Zeiss uses a micro-mirror lens | W7 (draft stack) and N1 (proof picture) are slower relatives |
| Mosaic with depth, built while the stage moves | Keyence (to 100,000 x 100,000 px), Hirox, GIGAmacro | Stage model plus overlap | R14 (deferred) |
| Height prediction between fields | Keyence VHX-X1 "focus tracking"; Evident continuous AF | Uses stage motion and known 3D shape | Not in the survey |
| Tilt about the focused point; oblique views without touching the specimen | Keyence free-angle stage, Leica DVM6 (+/-60 degrees), Zeiss (+/-45 degrees), Hirox rotary mirror head | Eucentric mechanics; Hirox rotates a mirror set around the optical axis | W6 gives tilt advice only |
| Every setting saved in the image and replayed | Keyence, Leica, Zeiss | Metadata plus "replay" | O9 has provenance; replay is not there |
| Overview and side cameras | Zeiss (whole-stage snapshot), Keyence ("Focus View" side camera, overlay capture) | Second small camera | Not in the survey |
| One-click observation methods (bright field, dark field, mixed, oblique, polarised, DIC, coaxial) | Evident DSX2000 (seven), Leica, Keyence | Switched light paths | R5, R8 cover polarised and transmitted light; coaxial light is new |
| Reference overlay and difference highlight | Leica Emspira 3, Keyence VHX-X1 | Overlay with tolerances; brightness and hue difference in colour | U20 (ghost) exists; a difference view does not |
| Form removal and 3D comparison | Keyence | Subtract slope, sphere or cylinder from the height map | Not in the survey |

What they do worse than this rig: sensors of 5 to 12 MP, 8-bit display pipelines, no RAW
access, no noise model, and "pixel shift" by moving the stage (Keyence) or at 12 MP
(Evident). None publishes how its fusion handles bristles.

### 1.2 Keyence VHX-7000 and VHX-X1

Sources: VHX-7000 catalogue (K7C)
https://nanolabs.stanford.edu/sites/g/files/sbiybj15676/files/media/file/as_129709_vhx-7000_c_611s37_ka_us_2122_6.pdf ;
VHX-X1 catalogue, reseller copy (KXC)
https://haiphongtech.vn/wp-content/uploads/2026/06/VHX-X1-series-Keyence.pdf ;
VHX-7000 datasheet (K7D)
https://boisestate.edu/coen-imfl/wp-content/uploads/sites/690/2023/12/VHX-7000_Datasheet.pdf ;
an EPFL user manual (EPFL)
https://www.epfl.ch/research/facilities/cmi/wp-content/uploads/2026/08/Keyence_manual.pdf ;
three Keyence patents: roughness enhancement (P-OSE) https://patents.google.com/patent/US10890747B2/en ,
virtual light direction (P-ML) https://patents.google.com/patent/US10422986 ,
direction search (P-SL) https://patents.google.com/patent/US12282148 .
The patents and the EPFL manual are the only non-marketing sources. That each patent is the
shipped feature is an inference from matching hardware and interface; Keyence never says so.

- **Baseline.** 1/1.7-inch 12.22 MP CMOS, 30 fps; capture modes to 4000 x 3000; the 12,000 x
  9,000 "high accuracy" mode is made "by means of the motorized stage shift" (K7D) [S]. No
  prices are published anywhere. "Depth of field 20 times greater than conventional optical
  microscopes" (K7C) is a vendor claim with no baseline.
- **Optical Shadow Effect Mode.** Catalogue: a "multi-directional lighting variation method";
  colour "can be overlaid" on the result (K7C pp. 10-11) [S]. Patent mechanism [S+]: the ring
  light has four regions; a focus stack is shot under each of two opposite directions and
  each is depth-composited; per pixel Ixy = (i1 - i2)/(i1 + i2); colour comes from a
  separate frame with all four regions lit and is mapped onto the enhancement image. The
  difference carries slope; dividing by the sum cancels reflectance and colour [I].
  Optional in the patent: HDR sub-exposures per direction for metal, integrating the result
  into a height image [S]. VHX-X1 adds a "Dynamic" variant: "lighting direction can be
  changed as desired across 360 degrees, even after imaging" (KXC p. 7) [S]; two orthogonal
  pairs would allow that [I]. "Rivals an SEM" is a vendor claim.
- **Multi-lighting.** One button captures "omnidirectional lighting data"; "the lighting data
  is retained with the saved image. The lighting can be changed by using the mouse to move
  the lighting icon", later and on another PC (K7C p. 16) [S]. Patent mechanism (P-ML) [S]:
  five frames, ring then four regions at 45, 135, 225, 315 degrees; switching by a mask
  between the lamp and the fibre bundle or by separate LEDs; the ring is about four times
  brighter than one region, so directional exposures are four times longer; the user drags
  an icon and the display is a weighted sum of the nearest three captured frames, weights by
  inverse distance. It blends real frames; there is no surface model. With depth
  composition, the per-pixel focus choice is built from the ring-lit stack and reused for
  the directional stacks.
- **Search Lighting (VHX-X1).** Catalogue: lighting chosen for a user-selected area by a
  "Contrast Detect algorithm" (KXC p. 24) [S]. Patent (P-SL) [S]: the ring blocks are lit one
  after another during live view; a buffer holds one cycle of frames tagged with direction;
  for a drawn region a feature (variance or contrast) is computed per direction and the best
  is held; a "frame skipper" updates the display only when the focus measure improves.
- **Glare and ring-reflection removal.** "By capturing multiple images with different
  lighting, an image free of glare can be obtained" (K7C p. 17) [S]. The compositing rule is
  not published.
- **Depth composition and 3D.** Click a spot on the navigation image; the stage moves there
  and composition runs until the area is in focus (K7C p. 18) [S]. The glossary quotes 50 fps
  capture at UXGA, an older head
  (https://keyence.com/ss/products/microscope/glossary/cat4/depth_composition/index.jsp) [S].
  Height is "estimated based on subtle variations in texture", with "areas of poor texture
  being treated as noise" (KXC p. 31) [S]. Z stage resolution 0.1 µm, XY 1 µm (K7C) [S].
  The EPFL manual warns that the "Anti-Vibration" button "may create artefacts on fine
  structures, especially in darkfield mode" (EPFL p. 4) [S].
- **Focus tracking (VHX-X1).** "Uses the movement of the XY stage and the 3D shape of the
  target to predict the observation point and its height" (KXC p. 26) [S].
- **Stitching.** To 50,000 x 50,000 px (K7D) and 100,000 x 100,000 px on the VHX-X1
  (https://www.keyence.com/products/microscope/digital-microscope/vhx-x1/models/vhx-x1/) [S];
  frames captured while the stage moves, depth and mosaic built together, brightness
  corrected across tiles (K7C p. 19) [S]. No speed figure anywhere.
- **Stage and record.** Eucentric free-angle stage keeps the target centred when the lens
  tilts (K7C p. 28) [S]. A side camera ("Focus View") shows lens and target together (K7C
  p. 15) [S]. "Overlay image capturing" stores the overview with the magnified picture (KXC
  p. 33) [S]. Capture settings are saved in each image and "Quick replay" restores them (KXC
  p. 12) [S].
- **Analysis.** "Highlight Difference" compares a capture with a reference by brightness and
  hue (KXC p. 25) [S]. The function table lists 3D shape correction (slope, sphere,
  cylinder) and 3D comparison (K7C p. 38) [S; row mapping read from a scrambled table]. No
  AI imaging feature was found in the VHX-X1 catalogue.

### 1.3 Hirox, Leica, Zeiss, Evident and smaller makers

- **Hirox HRX-01.** 5 MP, 50 fps
  (https://hirox-europe.com/products/3d-digital-microscope/hrx-01-new-3d-digital-microscope/) [S].
  Its distinctive part is the rotary head: a motorised mirror set turns 360 degrees around
  the optical axis and gives oblique views at 25 to 55 degrees without moving the specimen
  (https://hirox-europe.com/de/products/3d-digital-microscope/lenses/hr-5040e/) [S]. "Live
  Multi Focus", live HDR and "AI automatically selects the optimal observation settings" are
  vendor claims without figures. Lighting adapters are magnetic and auto-recognised
  (variable-angle, dark field, diffuse, polariser, dome, UV) [S].
- **Leica Emspira 3.** An 8:1 coded zoom with eight click stops "for repetitive tasks", 12 MP
  stills, measurement accuracy +/-1 % at 0.75x and +/-0.5 % at 6x
  (https://www.leica-microsystems.com/products/digital-microscopes/p/emspira-3/specification/) [S].
  One click overlays a reference image with tolerances [S].
- **Leica DVM6.** Tilt of +/-60 degrees about the focus point, encoded; ring light with four
  software-switched segments plus coaxial light; "all systems settings are saved with the
  image data and can be recalled"; XY 70 x 50 mm at 1 µm, Z 60 mm at 0.25 µm
  (https://www.leica-microsystems.com/products/digital-microscopes/p/leica-dvm6/specification) [S].
- **Leica LAS X Live Image Builder.** Sold as live XY stitching, live Z and live XYZ
  (https://www.mikroskop-center.de/media/wysiwyg/Leica%20LAS%20X/Leica_LAS_X_Flyer_ID_EN.pdf) [S].
  Leica's captions say the software "automatically detects XY movement of the sample" and,
  when focus is changed by hand, "detects and adds the parts that are in focus" [S-x]. The
  user is the motor; the software registers and fuses live frames.
- **Zeiss Visioner 1 (2021).** A MEMS array of 100 x 100 µm mirrors forms "virtual lenses" of
  differing curvature fast enough for an all-in-focus live image with no stack; claims "100
  times greater extended depth of field" and up to 69 mm in focus
  (https://www.zeiss.com/metrology/en/about-us/newsroom/2021/zeiss-visioner-1.html) [S; vendor
  claim, baseline undefined; a brochure extract says "up to 50 x"]. Zeiss publishes no sweep
  rate, resolution or frame rate. The underlying micro-mirror lens patent states a focal
  change at "approximately 10 kHz" and calls the device "a type of reflective Fresnel lens"
  (https://patents.google.com/patent/US7215882) [S]. A segmented Fresnel reflector costs
  contrast and suits low NA and modest sensors [I]: a live-inspection device.
- **Zeiss Smartzoom 5.** "Best Image": one click shows the same field under several
  lightings and processings (HDR, noise filter, sharpening) and the user picks; segmentable
  ring light plus coaxial; an overview camera takes "a single snapshot of the entire stage
  area"; workflows are recorded and replayed
  (https://www.zeiss.com/metrology/en/systems/industrial-microscopy/light-and-digital-microscopes/smartzoom-5.html) [S].
- **Evident DSX2000 (21 January 2025).** Seven one-click methods including a new "shaded
  relief" that "reveals ultra-fine defects in real time"; "Best image function identifies the
  best imaging mode ... with one click"; telecentric optics with guaranteed XY accuracy
  +/-3 %, Z repeatability 1 µm; 12.37 MP global-shutter sensor at 60 fps with a pixel-shift
  "Ultra" mode of 8192 x 6000; "Live AI" trained in about five minutes
  (https://evidentscientific.com/en/products/digital/dsx2000) [S]. The DSX1000's dark-field
  ring is "divided into four divisions"
  (https://evidentscientific.com/en/products/digital/dsx1000) [S], so shaded relief is
  probably a live segment difference [I].
- **Tagarno.** Glare removal (27 June 2023, free firmware): one key makes the microscope
  "capture and merge a series of individually lit images"
  (https://iconnect007.com/article/136852/tagarno-introduces-glare-removal-feature-for-enhanced-microscopy-imaging/136855/pcb) [S].
- **Dino-Lite.** Quadrant LED switching with six levels even on handheld microscopes
  (https://www.dino-lite.com/features_detail.php?index_id=2) [S].
- **Raytrix light field.** Lateral resolution at most about a quarter of the sensor
  (https://raytrix.de/technology-2/) [S]: a poor trade for 61 MP stills.
- **Nikon ShuttlePix.** An old handheld design with a motorised focusing stand; nothing novel
  found [S-x].

### 1.4 Automated macro systems (my own pass)

- **GIGAmacro Magnify2** (https://www.gigamacro.com/gigapixel-macro-imaging-system/) [S+].
  Standard system USD 49,500; camera bodies are listed as add-ons (USD 1,250 to 4,500). Imaging volume 635 x 534 x 254 mm; positioning
  accuracy 16 µm in XY and 3 µm in Z; speed 76 mm/s XY. Lenses listed with on-subject
  sampling for a Canon T8i: 100 mm macro (17.2 to 4.28 µm/px), MP-E 65 (4.28 to 0.85), and
  "Nikon Toolmakers Telecentric Objectives" at 1x, 3x, 5x, 10x (to 0.42 µm/px). Light is a
  Canon MT-26EX twin flash, with optional back light, cross-polarisation and diffuser. The
  software it bundles is Zerene Stacker, PTGui Professional and Krpano. So its automation is
  motion, batch templates and bookkeeping; fusion and stitching are other people's
  programs. Capture rate, autofocus and surface following are not stated.
- **Macroscopic Solutions Macropod PRO 3D + Micro Kit**
  (https://www.macroscopicsolutions.com/product/macropod-pro-3d) [S+]. Planning price USD
  46,910 with a Canon body. Motion is a Cognisys StackShot 3X; optics are Mitutoyo Plan Apo
  2x to 100x on a Canon RF 70-200 used at 200 mm as the tube lens, plus RF 100 macro and
  MP-E 65; Zerene and Agisoft Metashape do the processing. Travel, step and repeatability are
  not listed.
- **Macroscopic Solutions software suite, announced 2026** [S+]. *Image Remote*
  (https://macroscopicsolutions.com/product/imageremote/ ; USD 249 to 1,049) plans stacks,
  tiled scans and rotation views, shows the plan before any motion, and can start a saved
  Metashape recipe afterwards. Three details are worth copying: "Export Capture Methods"
  writes manuscript text, a Markdown reproducibility report, JSON acquisition records and
  BibTeX citations; a saved scale profile follows the crop so the scale bar keeps the right
  pixel length; and it warns that "the reference used to set scale is not an independent
  validation of accuracy". *Image Splat* (https://macroscopicsolutions.com/product/imagesplat/ ;
  in development) reconstructs Gaussian models from focus-stacked views (a demo used 145
  stacked images and 499,344 Gaussians), proposes foreground masks for review, offers
  "pin-removal proposals" on the mesh, and states that "a convincing view does not guarantee
  a physically accurate surface". The Universal Stage is USD 399 (USD 599 with dome and flash
  arms; https://macroscopicsolutions.com/product/universalstage/); its degrees of freedom are
  not described.
- **Cognisys StackShot 3X.** Firmware has not changed since Rev 1.0.05 of 13 April 2022; the
  last functional addition was "Stack-Rotate-Rotate for photogrametry applications" on 17
  March 2020 (https://cognisys-inc.com/downloads/stackshot3x/StackShot3X_ReleaseNotes.pdf,
  read as a PDF) [S+]. The Virtual Object Creation Kit (controller, rail, rotary table) is
  "as low as $1,399.00" (https://cognisys-inc.com/stackshot3x-vobj-kit.html) [S+]. The
  controller has an external trigger input with selectable edge, and nothing that looks at a
  picture.
- **MJKZZ** (https://www.mjkzz.de/) [S+]. Rails from EUR 149 (belt) to EUR 829 (Xtreme Pro);
  a "fully automated motorized stack and stitch system" at EUR 1,590; an "OGGLAB Synchro
  Light 3" (EUR 89) that syncs LED lamps to the stack controller "to prevent overheating";
  resold Mitutoyo 5x and 10x M Plan Apo at EUR 849 and EUR 999. Product pages returned
  HTTP 429, so the stack-and-stitch method is unknown.
- **Stonemaster** (https://www.stonemaster-onlineshop.de/) [S+]. Rails "StackMaster" from EUR
  408.80; Controller-S1 (EUR 283.60) has two modes: step-and-count from a start point with a
  manual stop, or stored start and end with a return to start. Its interesting product is
  the **"SuperNova" LED segment light**: eight segments, 5000 K, CRI (Ra) 98.5 to 99.3, 500
  lm per LED, 4 W per channel, each segment swivelling from -45 to +100 degrees, on an
  analogue eight-channel dimmer, EUR 1,359 complete. No computer control is mentioned.
- **WeMacro** (https://www.wemacro.com/) [S+]. 100 mm travel, 1 µm minimum step, Bluetooth
  control from a phone or computer; the app gained a depth-of-field calculator. No vertical
  stand specifications on the page.
- **Novoflex STACKPRO 1** (https://novoflex.de/en/Stacking-Camera/STACKPRO-1-System/) [S+]. A
  bellows-based system "covering the range from 1:1 to infinity" for product work; examples
  use 8 to 18 frames. Not a high-magnification tool.
- **Dun Inc. (Passport II, BK PLUS Lab).** The company site refused connections. The only
  facts are those in the first survey plus one museum page: the BK PLUS Lab covers
  specimens from 60 cm to 60 µm with a P-51 Cam-Lift and fibre-optic flash [S-x].

The pattern across all of them: motion, triggering and bookkeeping are automated; the
picture is never consulted. None chooses a step from the measured depth of field, none
adapts exposure or light to the subject, none decides when the subject ends, and all hand
fusion to Zerene or Helicon. The first survey reached the same conclusion for rail
controllers; it holds for the USD 47,000 to 50,000 systems as well.

## 2. Museum and research digitisation of insects

### 2.1 Rigs and throughput

- **ALICE (NHM London).** Single shots, no stacking: dorsal f/20, 1/80 s, ISO 400; four label
  cameras f/20 (https://dissco.github.io/PinnedInsect/ALICE.html) [S]. Published rate 800
  specimens a day (https://biss.pensoft.net/article/112742/download/xml/) [S]; measured in a
  real project, about 350 per person per day with rehousing and barcoding
  (https://www.frontiersin.org/journals/ecology-and-evolution/articles/10.3389/fevo.2024.1305931/full) [S].
  Labels are read on the pin: Mask R-CNN finds each label in four angled views, the views
  are warped to a flat label and merged (https://github.com/NaturalHistoryMuseum/ALICE) [S].
  A calibration square is imaged first.
- **Picturae conveyor (Smithsonian NMNH).** 239,706 specimens, 709,209 images, 47.67 TiB of
  TIFF (https://osprey.si.edu/dashboard/nmnh_mdpp_ento_pollinators/) [S]: about three images
  per specimen and about 74 MB each [I]. "Up to 1,500 pinned pollinators a day" [S-x]. The
  specimen is imaged with stacking and a laser pointer shows the operator where to return
  it (https://entomology.umd.edu/news-events/news/seminar-blog-mass-digitization-insect-collection-national-museum-natural-history) [S].
  Berlin's "up to 5,000 insects per day" is a press claim that the arithmetic does not
  support (650,000 in two years is about 1,400 a day) [S-x, I].
- **LightningBug ONE.** Twelve 8 MP cameras; peak 1,400 specimens an hour in a test that
  recirculated 15 specimens (https://silo18.github.io/LightningBugONE) [S]: a mechanism test.
- **Entomoscope** (IEEE Access, January 2024;
  https://publikationen.bibliothek.kit.edu/1000167850/152771194) [S]. A Raspberry Pi 4 with
  the 12.3 MP HQ camera on C-mount telecentric lenses (0.3x, 0.5x, 1x), a stepper on a 45 mm
  linear stage with a TMC2209 driver, LEDs around a Petri dish; about USD 1,100 without
  lens. The Pi can fuse only five full-quality frames in 8 GB. Image quality was judged by
  eye only.
- **KIT acoustic levitation rig** (2026;
  https://publikationen.bibliothek.kit.edu/1000195204/185009645) [S]. 87 transducers at 40 kHz
  hold and rotate an unpinned insect of up to 25 mm in 5 degree steps; a 40-frame bracket per
  view in 3 s, 72 views in under 10 minutes, at 1/1600 s to freeze the oscillation; Helicon,
  Grounded SAM masks, COLMAP poses, Instant-NGP. No accuracy figure.
- **Photogrammetry without stacking** (PLOS ONE, December 2025;
  https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0336893) [S]. 114 pictures
  at f/22, about 25 minutes capture, mean mesh distance to micro-CT 0.124 mm; "bristles,
  antennae and legs are poorly resolved".
- **scAnt and DISC3D since the first survey.** scAnt is at v1.3.0 with no version 2; its
  masking is still a random forest (https://github.com/evo-biomech/scAnt) [S]. DISC3D's
  follow-up is a completed project to link each 3D model to its source 2D images in one
  viewer (https://www.ulb.tu-darmstadt.de/forschen_publizieren/forschen/DISC3D.en.jsp) [S].
- **Drawer pipelines.** DrawerDissect (2025 preprint;
  https://github.com/EGPostema/DrawerDissect) masks bodies and pins, writes transparent and
  white-ground crops plus length, width and area, and transcribes labels with a vision
  language model; one drawer of 316 specimens takes 174 to 233 s [S]. InSelect is the older
  drawer cropper (https://github.com/NaturalHistoryMuseum/inselect) [S].

### 2.2 Standards: mostly absent

- NHM: "there are no current standards developed for imaging natural history objects"
  [S-x]. FADGI (third edition, 2023) covers flat materials
  (https://www.digitizationguidelines.gov/guidelines/digitize-technical.html) [S]. DiSSCo's
  quality page lists checks without thresholds
  (https://dissco.github.io/DataManagement/QCRecs.html) [S].
- **Light quality (Brehm, Nota Lepidopterologica 48: 145-164, 2025;
  https://nl.pensoft.net/article/145444/)** [S+]. Measured CIE Re: daylight above 98; new
  daylight LEDs 97 to 98; a xenon arc lamp 87; LEDs already in museum rigs "between 45 and
  82" (82 Berlin mass digitisation, 66 Leica Z16, 45 a quartz scanner); mercury-vapour
  devices 64 to 84. Target uniformity: irradiance deviation under 5 % over the field. His
  scale is a chessboard pattern that "can be recognized very well automatically" and carries
  "a 95% standard and a 10% standard". Grounds: paper with optical brighteners and PVC film
  go dark under UV; polyethylene and aluminium stay near neutral. Throughput of his light
  cylinder: "around 20-25 specimens per hour". His advice is to document the light once per
  setup, not to put a colour chart in every frame [S, read as PDF by the research pass].
- **Targets that fit a macro field.** ColorGauge Pico is 0.375 x 0.4375 inch with 1/16 inch
  patches, USD 360 to 790 (https://www.imatest.com/product/colorgauge/) [S]; matte patches at
  high magnification "can be interpreted as noise" [S]. Rez Checker's slanted edges are
  reliable to 3000 dpi (https://www.imatest.com/product/rez-checker/) [S], which is 8.5 µm
  per pixel: too coarse for this rig [I]. For calibrated colour work, reflectance standards
  of 2 to 10 % suit very dark subjects and two standards correct glare
  (https://www.empiricalimaging.com/knowledge-base/grey-standard/) [S].
- **Audiovisual Core, field by field** (https://ac.tdwg.org/termlist/) [S, read in chunks by a
  summariser]. `ac:resourceCreationTechnique` is free text; `ac:captureDevice` is free text;
  `ac:derivedFrom` "can be repeated if a montage of images"; `ac:subjectOrientation` takes
  IRIs from a 14-value list (dorsal `http://rs.tdwg.org/acorient/values/r0006`, lateral
  `r0003`, anterior `r0001`, ventral `r0007`; https://ac.tdwg.org/orient/); each file variant
  carries pixel dimensions and a hash. No term for pixel scale, magnification or number of
  source frames was found.
- **AntWeb.** About four montage images per worker (head, profile, dorsal, labels) with a
  metric scale bar on every image [S-x].
- **Label transcription.** ELIE reports detection F1 above 90 % and character error under
  5 % "on quality images"
  (https://entomological-label-information-extraction.readthedocs.io/en/latest/) [S,
  self-reported].

### 2.3 Handling and what science needs from an image

- USDA identification imaging: 18 % grey card stage, "Use neutral grey background whenever
  possible"; clean with a brush, a blower and diluted ethanol, "Don't nit-pick over tiny
  dust"; loose soft specimens settled on glycerin gel under 30 to 70 % ethanol
  (https://www.idtools.org/webinars/Diagnostic_Entomology_Imaging.pdf) [S].
- A pin manipulator with two translations and two rotations built from LEGO costs GBP 7 to
  15 (https://pmc.ncbi.nlm.nih.gov/articles/PMC4319104) [S].
- Wing landmarking tools work at about 3,000 px; ITHILDIN reports 4.5 px mean error against
  4.7 px for humans (https://sciety.org/articles/activity/10.64898/2026.04.17.719146) [S,
  preprint]. A public mosquito wing set of 18,104 images records neither pixel scale nor
  lighting (https://pmc.ncbi.nlm.nih.gov/articles/PMC12041405/) [S].
- No paper was found on automatic view planning, automatic exposure or a "good stack"
  metric for insects.
- What a rig must write to be useful downstream [I]: µm per pixel, an orientation tag,
  linear data tied to a reflectance standard under a documented light, a specimen mask, the
  label, and the capture record. Public data sets usually lack the last four.

## 3. Stacking software, 2024-2026

### 3.1 Products

- **Nothing new in fusion from the two leaders.** Helicon 8.3.x and Zerene's 2024-2026
  builds are maintenance.
- **Helicon Focus.** 8.3.11 is current (16 February 2026); 8.3.6 (2 August 2025) added
  ".NEFX format support", so Nikon's merged pixel-shift files are a direct input
  (https://www.heliconsoft.com/helicon-focus-history-of-changes-win/) [S]. The **version 9
  beta** (https://www.heliconsoft.com/?p=10261) [S+] is workflow: a substack chosen in the
  preview; a **depth map histogram** that "visualizes the distribution of focus data" along
  the stack; a "Render substacks" dialog (size and overlap); "the stacking output can be used
  as a retouching source"; "the B&W contrast map, visible while rendering, can now be
  saved". No mention of AI, pixel shift or a DNG change. Folder monitor and batch splitting by
  exposure or focus are in the manual
  (https://www.heliconsoft.com/focus/help9/english/HeliconFocus.html) [S]. Helicon Remote
  4.6.0 (5 October 2026) added the Sony A7 V, A7R VI, A1 II and A9 III; no A7CR entry
  (https://www.heliconsoft.com/helicon-remote-history/) [S].
- **Helicon's own benchmark** (100 frames of 5616 x 3744, 16-bit, method B, labelled version
  7, undated): 987 MP/s on an RTX 3090, 1,956 MP/s on an RX 6800 XT, 356 MP/s on a Ryzen 9
  5900X alone (https://www.heliconsoft.com/helicon_focus_benchmark/benchmark/) [S, vendor
  figure]. That is about 16 frames a second at 61 MP for fusion only [I].
- **Zerene Stacker** (https://zerenesystems.com/cms/stacker/docs/modificationhistory) [S].
  Production build T2026-05-04. Betas: retouching on shifted (stereo) outputs and colour
  management at all licence levels (March 2024); Windows-on-ARM (June 2025); faster "Align
  All Frames" (December 2025); Java 25 and a universal Mac build (2026). Nothing on GPU, RAW
  or a new method. Memory need is still "at least 100 MB for each 1 megapixel"
  (https://www.zerenesystems.com/cms/stacker/docs/faqlist) [S]: about 6 GB at 61 MP and 24 GB
  for a sixteen-shot composite [I].
- **PICOLAY** (freeware; http://www.picolay.de/whatsnew.htm) [S+] is the most active.
  2026-03-18: "Pixels > min. score" replaces the weighted average; it admits pixels below
  the maximum score but above a noise floor, the result depends on image order (a top or a
  bottom view), and it suits "multi-layered or semi-transparent" specimens. 2026-04-20:
  stack every 2nd to 10th image for a quick overview. 2026-11-07: a new stacking algorithm
  and export of all sharp pixels as a PLY point cloud. 2026-11-23: "weakly supported
  'forward' pixels in the depth map are now suppressed" to reduce halos (when smoothing is
  on). 2026-12-02: a point-selection editor for its interactive 3D view. A September 2026
  beta document describes a "Test region of interest" that runs nine parameter combinations
  on up to 32 images and shows results and depth maps as mosaics
  (https://www.picolay.de/forum/newPICOLAY_En.pdf) [S, read by the research pass only].
- **OpenFocus** (Apache-2.0, version 2.1.3 of 3 December 2026;
  https://github.com/Xinzhe99/OpenFocus) [S]. Eleven fusion methods including learned ones;
  per-frame masks before fusion; an "auto background" that takes the ground from one real
  frame and marks areas no frame captured sharply; calibrated physical Z with line profiles
  and step heights to CSV; a headless command line and a token-protected local control
  channel for agents. Its tiled learned model took 2,296.9 s for 500 frames of 33.2 MP on a
  laptop RTX 4060; its classical method A took 32.0 s for 100 such frames
  (https://github.com/Xinzhe99/OpenFocus/blob/main/docs/PERFORMANCE.md) [S, self-reported].
  Bundled StackMFF V1/V2 weights need written permission for redistribution.
- **focus-stack (MIT)** has `--halo-radius`, a `--consistency` neighbour filter, a depth map
  with a contrast threshold, and `--wait-images` to start before capture ends
  (https://github.com/PetteriAimonen/focus-stack) [S].
- **Others.** Photoshop's Auto-Blend shows no change (a May 2026 request calls it unimproved
  since 2008) [S-x]. Capture One staff call native stacking "unlikely ... in the foreseeable
  future" [S-x]. Zoner Studio added stacking in June 2026 [S]. Affinity's free version keeps
  its one method [S-x]. A "Macro Studio 2026" appears on one listing site only and may not
  exist [S-x].

### 3.2 Camera makers

- **Nikon is first to shoot pixel shift at every focus step in the camera** (Z8 firmware
  3.00, announced 11 June 2025; https://www.nikonusa.com/press-room/z-8-firmware-3-point-0)
  [S]. The technical guide
  (https://onlinemanual.nikonimglib.com/technicalguide/z8/pixelshift/en/focus_pixel_shift_combination_16.html)
  [S+] recommends step width 1, f/4 to f/5.6, and finding the frame count with a 50-shot
  test run (its example ends at shot 37); it also suggests extracting one shot from each
  sequence for an ordinary stack. NX Studio merges each sequence to .nefx; it does not
  stack. So the capture exists elsewhere now; nobody fuses pixel shift and focus jointly.
- **Sony Imaging Edge Desktop** has no focus-stack handling in any 2024-2026 release; 4.1.00
  (14 May 2026) added A7R VI pixel-shift synthesis
  (http://support.d-imaging.sony.co.jp/app/imagingedge/en/) [S].
- **Step chosen by the camera.** Hasselblad defines step size as a blur cutoff in multiples
  of pixel pitch (1x to 6x of 3.76 µm on the X2D 100C), recalculated before each exposure
  from focus position, focal length and aperture; a reviewer objects that it ignores
  diffraction
  (https://diglloyd.com/blog/2024/20240311_1236-HasselbladX2D-FocusBracketing-StepSize.html)
  [S]. Fujifilm's AUTO mode computes frames and step from a near and a far point [S-x].
  Phase One fills the shot count from near and far points, aperture and pixel size
  (https://www.captureintegration.com/phase-one-xf-feature-focus-stack-tool/) [S].
- **Canon DPP Depth Compositing** keeps a source folder so a composite can be re-edited, and
  its retouch tool copies from a chosen source frame
  (https://cam.start.canon/en/S002/manual/html/UG-05_Synthetic_0040.html) [S].

### 3.3 Research code and papers

- **RAW-domain learned stacking.** Araujo, Ponce and Mairal, "Towards Real-World Focus
  Stacking with Deep Learning" (https://ar5iv.labs.arxiv.org/html/2311.17846) [S]: 94 bursts
  of 30 Bayer frames at 5184 x 3888, trained on Helicon's pyramid output as pseudo ground
  truth with injected noise; claims more noise tolerance, shown qualitatively; documents
  Helicon failures (foreground over background, sharp/blurred confusion in saturated
  regions). Data at https://github.com/araujoalexandre/FocusStackingDataset, licence not
  stated.
- **Occlusion edges.** Liu et al., "Focus Stacking with High Fidelity and Superior Visual
  Effects" (AAAI 2024; https://mlanthology.org/aaai/2024/liu2024aaai-focus/) [S, abstract
  only]: models the defocused foreground spreading into the transition region and removes
  it. Sharma, Perry and Cheng (Sensors 2023;
  https://pmc.ncbi.nlm.nih.gov/articles/PMC9965901/) [S] fill disocclusions from the
  background-focused slice minus an estimated foreground blur and admit residual tint. Both
  belong with the first survey's idea 24.
- **Test data with ground truth.** VAEEDOF introduces MattingMFIF, synthetic 4K stacks made by
  matting real photographs so the true all-in-focus image is known
  (https://arxiv.org/abs/2510.19581) [S].
- **Depth from focus.** DualFocus constrains the focus response along the focal axis to be
  unimodal and uses gradients across focus levels to tell depth edges from texture
  (https://arxiv.org/abs/2509.21992) [S, abstract]. FOSSA trains a stack-attention
  transformer on synthetic stacks (https://arxiv.org/abs/2603.26658) [S]. HybridDepth takes
  metric scale from the focal stack and structure from a single-image prior
  (https://arxiv.org/abs/2407.18443) [S]. None is shown at tens of megapixels, on linear RAW,
  or on 100 planes.
- **RAWPrism** (25 November 2026; https://arxiv.org/abs/2611.34359) [S, abstract]: one small
  network for exposure, focus and infrared fusion in RAW.
- No 2023-2026 paper specific to bristles or to transparent insect wings was found.

### 3.4 Who has what

| Capability | State in late 2026 |
| --- | --- |
| RAW in, DNG out | Helicon only, through Adobe's converter |
| Pixel-shift input | Helicon reads Nikon's merged file; no stacker takes the members per plane |
| Exposure with focus | Helicon splits batches by exposure; no joint fusion |
| Halo control | PICOLAY forward-pixel suppression; focus-stack halo radius; Helicon radius and smoothing |
| Translucent subjects | PICOLAY minimum-score mode with top and bottom views |
| Depth and evidence maps | Zerene (TIFF, Pro), Helicon (depth and contrast map), OpenFocus (32-bit float), PICOLAY (PLY) |
| Calibrated Z measurement | OpenFocus |
| Subject masks by a learned model inside a stacker | None verified |

## 4. What expert practitioners do and struggle with

Source keys: PMN t=N or p=N is https://www.photomacrography.net/forum/viewtopic.php?t=N (or
?p=N). EM /slug/ is http://extreme-macro.co.uk/slug/ (one author). VHM is the USGS "Very
Handy Manual 2.0", July 2024, https://zenodo.org/records/12812755/files/beemanual.pdf . BIML
is the USGS lab's photography guide,
https://upload.wikimedia.org/wikipedia/commons/a/a0/How_to_Take_Macro_Photographs_of_Insects_USGS_BIML_Lab2.pdf .

### 4.1 Specimen preparation: where most of the picture is decided

- **Wash and dry (USGS).** Warm water and dish liquid, shaken "very vigorously" about 60 s,
  rinsed until no suds; dried with compressed air (under 1 minute for short hair) or a hair
  dryer 1 inch away for 1.5 to 3 minutes. "The best looking bees are those that are cleaned
  within 24 hours of capture" (VHM pp. 28-30) [S].
- **Old dry specimens (USGS).** Rehydrate overnight; shake on the pin in very hot water with
  detergent for 1 to 2 minutes; dip in acetone for a few seconds ("alcohol IS NOT as
  effective"); blow dry at once. Wing tips shred if air passes straight over them (VHM
  pp. 40-41) [S].
- **Matted hair is unsolved.** "Nobody seems to have a solution to hair matting" (EM
  /mounting-insects/) [S]. One user's 42 kHz ultrasonic bath cleaned a blowfly but "left the
  fine hairs and the antennae matted" and stripped legs from another specimen (PMN t=19172)
  [S, anecdote]. A stepper motor reversing a tea-ball in hot soapy water, run from a stacking
  controller, is a gentler agitator (PMN t=25298) [S].
- **Dust on the specimen is the named time sink.** "We spend a lot of time at a very fine
  level to rubberstamp or healing brush out the dust and fibers... concentrating, in
  particular, on the eyes"; pin removal and moving hairs over the pin hole are routine
  (BIML) [S]. Removal tools: a tiny piece of de-tacked tape on a pin (BIML) [S]; a hand
  blower, since canned air is too fast to control (EM /cleaning-insects/) [S].
- **Eyes.** After thawing, "after about 2 or so hours deterioration starts to be visible in
  the eyes" (EM /freezing-insects/) [S, one author]. Dried eyes show a net pattern from
  tissue separation (PMN t=43785) [S]. Decon 90 at 20 % restored one wasp eye in 2 hours and
  a 12 hour soak indented it (EM /restoring-insects/) [S, single test]. Do not brush
  compound eyes: "it will scratch them"
  (https://allanwallsphotography.squarespace.com/blog/drybug) [S].
- **Dragonfly colour.** Acetone for 16 to 24 hours preserves it; after freezing and thawing
  "colors are invariably lost"
  (https://www.pugetsound.edu/insects/dragonflies/collecting-preserving-specimens) [S].
- **Mounting.** Unglued pinned insects can "spin" on the needle under vibration (PMN
  t=49661) [S]. Black pins are used because they retouch out easily (BIML) [S]. Wet
  specimens are sandwiched between coverslips under ethanol to kill reflections (PMN
  t=46843) [S].

### 4.2 Lighting by subject

- **Why a shiny beetle washes out, and the hard limit** (Rik Littlefield, PMN t=36812) [S+].
  Glare is the reflection of the light and of the lens opening; every other part looks
  washed out "because they are a mix of the colored subsurface reflection that you want to
  see" and white surface reflection. His statement of the limit: "you cannot simultaneously
  illuminate your whole subject and get rid of all the glare by any manipulation of the
  diffusers." His fixes: shoot two stacks with the lights in different positions and
  retouch glare areas of one from the other; a reflecting enclosure with the flashes hidden
  (the USGS styrofoam box, BIML); or crossed polarisers.
- **Keeping shape.** A uniformly bright surround hides form; the dark parts of the surround
  are what show it (PMN p=225873) [S]. A full dome "removes lustre" (PMN t=48809) [S, one
  expert]. Krebs lit an iridescent beetle in a dome, added a diffused back-top light to
  separate its upper edge from black, and used a flocked cone as the ground: "Absolutely
  dead black!" (PMN t=29587) [S].
- **The lens "black hole".** A mirror-like surface always shows the dark lens opening; a
  beam splitter in front must be a pellicle because "anything thicker than a pellicle cannot
  be shot through without degrading the image" (PMN p=220216) [S]. A lit ring around the lens
  front (12 mm hole, 32 mm ring, about 18 mm ahead of the filter thread) partly fills it
  (PMN t=47435) [S, coins].
- **The light must be wider than the lens cone**, or detail "squirms" with focus; "small
  subjects generally act more like mirrors" (PMN t=46962) [S]. At NA 0.1 the cone is about
  11.5 degrees [I].
- **Metallic cuticle under crossed polarisers.** "Made the whole wasp go black!"; the cuticle
  "acts more like blue metal" and keeps the source polarisation (PMN p=70919) [S]. Scarab
  cuticle is a special case: the rose chafer "reflects almost exclusively left-circularly
  polarized light", and Michelson found the same preference in a golden scarab in 1911
  (https://en.wikipedia.org/wiki/Circular_polarization) [S+].
- **Compound eyes.** Diffuse light shows the facets; a hard source shows the surface dimples
  (PMN t=43785) [S].
- **Coatings to kill glare** (soot, smoke, gold): nothing worked; "lighting is easier" (PMN
  t=49876) [S].

### 4.3 Levon Biss's sectional method, and whether a studio could do it by itself

What the sources say:

- Optics: "36-megapixel camera that has a 10x microscope objective attached to it via a
  200mm prime lens", insect "on an adapted microscope stage"
  (https://www.levonbiss.com/microsculpture-1) [S].
- Sections: "approximately 30" (same page); "20 to 25" in his talk
  (https://nntrn.github.io/read-tedx/transcripts/levon_biss_mind_blowing_magnified_portraits_of_insects.html,
  an unofficial transcript) [S].
- Lighting: "Each section is lit differently with strobe lights"; for an eye "a light source
  that is large and soft and diffuse", for a hairy leg the setup "will change completely"
  [S]. One antenna is lit and shot alone (https://microsculpture.net/about-microsculpture)
  [S]. No source states how many strobes or which modifiers.
- Step: the rail moves "10 microns between each shot" [S]. Frames: about 8,000, or 8,000 to
  10,000 [S]; that is about 270 to 330 frames and about 3 mm of depth per section, with a
  field of about 3.6 x 2.4 mm at 10x [I].
- Assembly: each section is flattened by stacking, then "once I have 30 fully focused
  sections I bring them together in Photoshop" [S].
- Time per picture: between "over two weeks" and "about four weeks" depending on the source
  [S]. He rejected more than 99 % of candidate specimens
  (https://www.thisiscolossal.com/2016/04/levon-biss-miscrosculpture-insects/) [S].
- Output: files of about 4 GB; prints up to 3 m; printed by direct-to-media UV on Dibond
  (https://3acompositesusa.com/blog/miscrosculptures-printed-on-dibond-captures-beautiful-tiny-insects/)
  [S]. He removes "one and a half gigabytes" so the printer's computers can process the file
  (https://www.capturemag.com.au/projects/larger-than-life) [S].
- Later work: "over 10,000 individual photographs and takes three weeks"
  (https://mymodernmet.com/levon-biss-extinct-endangered/) [S].

Reading it as an engineering problem [I]:

- His sections do two jobs at once: they are tiles (the field at 10x is 3.6 mm) and they are
  lighting regions (each body part gets its own light). The two can be separated.
- A studio with switchable lights and a fixed camera can shoot every lighting recipe on one
  geometry. Then the regions share registration, the hair-alignment problem between
  sections disappears, and compositing is a mask per body part with the seam on an
  anatomical boundary. Per-region exposure already exists here as highlight groups.
- What breaks: cast shadows and reflections differ between recipes, so a blend can carry
  contradictory light directions; one continuous glossy surface must take its highlight from
  one recipe; structural colour changes hue with light angle, so a seam on iridescent cuticle
  shows as a hue step; capture time multiplies by the number of recipes and runs into
  specimen drift.
- The workable form: keep one key direction for the whole subject and let recipes vary
  only softness, fill, rim and exposure per region. Idea 12 in section 8 states it.

### 4.4 Stillness, step size, post work

- **Diagnosis practitioners use.** Shoot a fixed point many times and read the offsets from
  the stacker's log, with and without the suspected source running (PMN t=49711) [S]. The
  same registration can "measure linear displacements in the 10's of nanometers" (PMN
  t=46907) [S].
- **Sources of movement they report.** Room fans that "jostle the bellows" (PMN t=49711);
  "room air movement, operator breathing, floor stability... and heat from lights moving the
  specimen" (PMN p=183030); weight above the camera (moving a flash off the hot shoe was one
  user's biggest gain, PMN p=124495); the first frames of a stack shaking before the rig
  settles (PMN p=260140) [S].
- **Rail errors.** Lateral wobble, a "toe" where the first steps fall short, and a step error
  repeating every 16 microsteps (PMN t=46907) [S]. These matter for a subject Z axis, less
  for the lens motor.
- **Step size.** Zerene's table (https://zerenesystems.com/cms/stacker/docs/tables/macromicrodof)
  [S+]: step limit 0.0022 N² / m² mm with effective aperture, or 0.00055 / NA² mm, for "no
  more than 26% reduction of MTF at any spatial frequency"; "many people like to use about
  0.7 times the values". At effective f/13 that is about 93 µm at 2x and 41 µm at 3x before
  the 0.7 factor [I]. The same page gives the empirical test: shoot much finer than needed,
  stack every Nth frame, keep the largest N without focus banding. Littlefield himself uses
  "calculated wave optics DOF, rounded down" (PMN p=286829) [S]. Regular structures such as
  fly eyes may need a smaller step (EM /shooting-focus-stacks/) [S].
- **Ends.** Surplus end frames "can make detectable differences in scale, noise, and overall
  brightness/contrast" (PMN t=47288) [S].
- **LED dimming.** No banding at full output; unacceptable at 900 to 1,500 Hz PWM at 50 % or
  below
  (https://www.buildings.com/specialty-ssl/article/14299599/video-lighting-iso-settings-and-led-dimming-impact-video-quality)
  [S, video test].
- **Learned tools on scales and hairs.** Topaz Sharpen invented "totally 'made up' features"
  on butterfly scales, and object selection failed at hair edges (PMN t=48134) [S].
- **Black ground.** Felt "a short distance away. If the felt is too close, then its surface
  appears in the picture" (BIML) [S]. Dark grounds show the most noise "especially round
  specimen borders" (EM /focus-stack-post-processing/) [S].
- **Print.** A 600 dpi printer resamples anyway, so test who does it better (PMN t=48926)
  [S].
- **Storage.** One 576 MP coin picture from six sixteen-shot tiles took 1,920 raw files and
  384 GB (PMN t=48900) [S].
- **Wishes.** A pause button; an automatic merge of the two methods, of which Zerene's
  author says "an automated merge might be a welcome improvement despite still being flawed"
  (PMN t=47085) [S]. Both are already in the first survey.

## 5. Hardware a Raspberry Pi could drive

Three figures frame this section [I]:

- **Light needed.** E = 250 N² / (t S). For 1/50 s at effective f/13 and ISO 100, about
  21,000 lx on a mid-grey subject. Today's 0.6 to 2.5 s correspond to roughly 170 to 700
  lx. The target is 30 to 125 times more light before any polariser.
- **Sway scales with magnification.** 0.2 to 0.6 px rms at about 2 µm per pixel is 0.4 to
  1.2 µm; at 10x (0.376 µm per pixel) the same motion is 1 to 3 px rms.
- **Planes scale with NA squared.** With depth of field 0.55 µm / NA² and a step of 0.7 of
  it: NA 0.10 needs about 130 planes for 5 mm of depth, NA 0.14 about 255, NA 0.21 about
  573, NA 0.28 about 1,020.

### 5.1 Programmable light: domes, segments, drivers

- **Open dome designs.** Cologne's RTI dome (https://cceh.github.io/rti/design.html) [S+]:
  Osram Duris S8 emitters of 395 lm at 200 mA and 19.8 V, about EUR 0.91 each; one LM317
  constant-current source; BD140 transistors switch each LED, which is lit only during its
  exposure; the camera runs in continuous mode and its flash-sync output tells the driver
  to turn on the next LED. A hobby dome: 12 inch with 48 LEDs or 18 inch with 64, under about
  USD 600 (https://hackaday.io/project/11951-affordable-reflectance-transformation-imaging-dome)
  [S]. KU Leuven's multispectral dome: 228 LEDs in five bands (365, 460, 523, 623, 850 nm)
  with a 28 MP monochrome sensor (https://digitalmeetsculture.net/?p=42057) [S].
- **Sizing.** Object no larger than about half the dome radius
  (https://artid.readthedocs.io/en/latest/sections/00b_Parts_and_Tools.html) [S-x]: a 30 mm
  beetle needs a dome of 120 mm diameter or more [I].
- **Can one emitter reach 1/50 s?** A Lambertian emitter of F lumens at radius r gives F /
  (π r²) lux [I]. A Bridgelux V8 Thrive at 5000 K: 777 lm at 350 mA and 6.0 W, typical CRI
  98; the V18C: 5,232 lm at 40.2 W (vendor sheet, pulsed measurement at 25 °C;
  https://www.bridgelux.com/sites/default/files/2023-10/product_sell_sheet_-_bridgelux_thrive_cob_20200515_rev_b.pdf)
  [S+]. One V8 at 100 mm gives about 24,700 lx, enough for 1/50 s bare; a diffuser costs one
  to two stops [I]. One V18C at 150 mm gives about 74,000 lx [I].
- **Addressable strips are the wrong part.** No vendor publishes a CRI for SK6812 white
  variants [S-x]; their PWM rate is fixed by the chip (WS2812B about 400 Hz, SK6812 about 1.2
  kHz; https://support.enttec.com/pixel/pixel-general-knowledge/why-do-leds-flicker-on-camera)
  [S-x].
- **PWM against an electronic shutter.** The PCA9685 tops out at 1,526 Hz
  (https://nxp.com/docs/en/data-sheet/PCA9685.pdf) [S-x]. Frame-to-frame error is up to about
  1 / (f t): about 3 % at 1/50 s and about 30 % at 1/500 s (highlight groups), against 0.1 %
  at 0.6 s [I]; with a readout of 0.05 to 0.1 s the same ripple becomes row bands. Four-shot
  fusion wants well under 1 %. A DC-dimmed driver avoids it: SparkFun PicoBuck, USD 17.50,
  three channels at 330/660 mA with an analogue input
  (https://www.sparkfun.com/picobuck-led-driver.html) [S].
- **Over-driving LEDs is a poor trade.** Cree's note: XP-E efficacy falls from about 63 lm/W
  at 1 A to about 38 lm/W at 2.5 A, "little gain in light output"
  (https://www.mouser.lt/pdfDocs/XLampPulsedCurrent.pdf) [S]. Run a larger emitter at rated
  current and gate it to the exposure.
- **Bought segment lights.** Stonemaster SuperNova (section 1.4): eight segments, CRI 98.5 to
  99.3, EUR 1,359, analogue dimmer [S+]. Schott VisiLED MC 1500 controller: quarter-circle
  modes with stepping rotation, RS-232 and a trigger connector, about GBP 595
  (https://www.schott.com/en-us/products/visiled-microscopy-illumination) [S-x]; ring CRI not
  found.
- **Fibre sources.** Schott KL 2500 LED: 1,100 lm, USD 1,530, electronic shutter
  (https://www.edmundoptics.com/p/schott-kl-2500-led-light-source/55173/) [S-x]; CRI and
  remote interface not found. A closed-loop halogen source reaches 0.05 % stability only
  after a 45 minute warm-up (https://www.thorlabs.com/catalogpages/obsolete/2016/SLSC2.pdf)
  [S-x], which bears on H34 and H35.
- **Polarisation without two banks.** ARCoptix twisted-nematic rotator
  (https://arcoptix.com/polarization_rotator.htm) [S+]: rotates linear polarisation 90
  degrees unpowered and not at all when driven; 10 or 20 mm aperture; 350 to 1700 nm; about
  85 % transmission; modulation below 10 Hz; EUR 890 for 10 mm, USB driver EUR 790, or a 1.6
  kHz square wave from any generator. Too small for the lens; it fits a fibre light-guide
  tip [I].
- **Spectral sensors.** AS7343, 14 channels, I2C, USD 21.95
  (https://www.sparkfun.com/sparkfun-spectral-sensor-as7343-qwiic.html) [S-x].
- **Multispectral precedent on a Pi.** PiMICS: 15 to 25 channels for "as little as $100",
  used on nanostructured insect wings (https://arxiv.org/abs/2412.04679) [S].
- **Programmable transmitted light.** A cheap LCD in the illumination path gives bright
  field, dark field and phase-gradient images from half-circle patterns
  (https://www.laserfocusworld.com/detectors-imaging/article/16551633/illumination-controlcomputational-imaging-multimodal-microscopy-using-a-lowcost-liquid-crystal-display)
  [S, on microscopes].

### 5.2 Orienting the specimen

- **Motorised goniometers.** Zaber X-GSM: from USD 2,049, +/-10 degrees, repeatability under
  0.005 degrees, two sizes that stack with a common pivot
  (https://www.zaber.com/products/goniometer-stages) [S]. A PDV PJ110-10 on eBay: USD 312,
  +/-10 degrees, 65 x 65 mm platform, pivot 75 mm above the stage (https://ebay.com/itm/155619177842)
  [S-x]. OptoSigma 40 x 40 mm +/-5 degrees: USD 1,757 [S-x].
- **What levelling buys** [I]. Planes = (relief + field width x tan tilt) / step. A 20 mm
  wing with 0.3 mm of relief tilted 3 degrees at a 38 µm step needs about 35 planes; level,
  about 8. The first survey's own case (W6) is 212 planes tilted against about 60 level.
  The specimen must sit at the pivot height or it translates when tilted, and the stage adds
  compliance exactly where sway is measured.

### 5.3 Optics: objectives, telecentric converters, tunable lenses

- **Mitutoyo M Plan Apo 10x/0.28** was the best of four 10x objectives on a Thorlabs ITL200
  and an APS-C Sony: working distance 33.5 mm, USD 880 new and about USD 400 to 500 used in
  October 2018; pushed to about 6x with a shorter tube lens it gave "a nice, clean sharp
  image at 6x" with slightly weaker corners (https://www.closeuphotography.com/10x-lens-test)
  [S+]. Full-frame coverage at 6x is untested there. MJKZZ lists the 10x new at EUR 999
  (section 1.4).
- **Tube lens.** A Raynox DCR-150 (208 mm) was the best 200 mm-class tube lens on an A7R IV
  (https://www.closeuphotography.com/200mm-tube-lens-test) [S].
- **Mitutoyo 5x/0.14.** Working distance 34 mm, rated image circle 30 mm, covers full frame
  with weaker corners (https://www.closeuphotography.com/mitutoyo-5x-m-plan-apo-objective)
  [S]. Only 1.2 to 1.4 times the present NA [I]: not worth the change, which matches the
  project's own close-tile conclusion.
- **Mitutoyo HR 5x/0.21.** Working distance 25.5 mm, USD 4,750 list, very good full-frame
  corners (https://closeuphotography.com/apo-hr-5x) [S].
- **Laowa Aurogon 10-50x.** USD 1,500, 20 mm working distance, NA "adjustable 0.15 to 0.5"
  (https://www.newsshooter.com/2023/09/26/laowa-aurogon-full-frame-10-50x-magnification-lens/)
  [S, vendor claim; no independent test found].
- **Resolution arithmetic** [I]. Rayleigh 0.61 λ / NA at 550 nm: 2.8 µm at NA 0.12, 1.2 µm
  at NA 0.28. The 10x field on full frame is 3.6 x 2.4 mm; one tile of a 5 mm deep subject is
  about 1,020 planes: 1.2 to 3.7 hours between the camera's 4.3 s floor and the present 11 to 13 s
  per plane (November section 6.1).
- **A telecentric converter for the lens already owned** (Littlefield, PMN p=117175) [S+]. A
  close-up lens placed "exactly its own focal length in front of the entrance pupil" makes
  the combination telecentric. With a Raynox DCR-250 on a Canon 100 mm macro: "roughly 1.69X"
  with a high-quality centre of about 10 x 6.6 mm at f/11; 0.8x and sharp to the corners with
  about 44 mm of extension. He called it "a useful combo for stack-and-stitch" and had not
  tested that use. The pupil moves when the lens refocuses, so telecentricity holds at one
  focus setting.
- **Ready-made.** Opto Engineering TC16M036-Q: 1.00x, 43.3 mm image circle, USD 4,609
  (https://machinevisionstore.com/Catalog/Details/1331) [S-x]; NA not found.
- **Tunable lens.** Optotune EL-16-40-TC: 16 mm aperture, -2 to +3 dioptres, 25 ms settling,
  wavefront error under 0.15 λ rms at best and about 0.5 λ of gravity coma with the axis
  horizontal
  (https://1stvision.com/lens/Optotune/dataman/Optotune%20EL-16-40-TC.pdf) [S]; about GBP
  1,563 [S-x]. A 16 mm aperture vignettes and stops down the 100 mm macro [I]; it fits only
  behind an objective, and 0.15 λ rms is a Strehl ratio near 0.4 [I]. Scout quality only.
- **Focal sweep in one exposure** (Nagahara et al. 2008;
  https://web.stanford.edu/class/ee367/reading/EDOF_Eccv08.pdf) [S]: sweeping focus during
  the exposure makes the blur nearly depth-invariant so one deconvolution recovers depth of
  field. Across some 90 depths of field each point is sharp about 1 % of the time [I]:
  thumbnail quality at best.

### 5.4 Subject Z axis and step verification

- **OpenFlexure Delta Stage:** about 9 x 12 x 5 mm of travel from printed flexures and hobby
  steppers, Pi-native (https://arxiv.org/pdf/2112.05804) [S-x]. The Block Stage is 2 x 2 x 2
  mm with 1.6 µm drift in 16 hours (https://openflexure.org/projects/blockstage/) [S].
- **PI V-308 voice-coil focus drive:** 7 mm travel, 10 nm steps, price by quote [S-x].
- **Thorlabs VCFL35** is a 3.5 mm scanner for 12.7 mm optics, not a specimen stage [S-x].
- **Checking steps:** Mitutoyo ID-C 0.001 mm indicator, USD 481 to 501, readable on GPIO
  through its Digimatic output (https://github.com/vifino/CircuitPython-mitutoyo) [S-x]; an
  AS5311 magnetic encoder resolves about 0.5 µm for an USD 11 chip [S-x]. These apply to a
  stage; the lens's internal focus has nothing to touch.
- **Stepper control without real-time code on the Pi:** Pololu Tic USB controllers, as scAnt
  uses [S].

### 5.5 Dust and environment

- **Static.** Zerostat 3: USD 62 to 150 [S-x]. Benchtop ionising blower (Simco-Ion minION2):
  USD 618 to 726 [S-x]. Polonium brush: USD 223.50 with a yearly USD 150 refill
  (https://www.emsdiasum.com/staticmaster-brushes) [S-x].
- **Clean air.** A 2 x 2 ft HEPA fan-filter unit: USD 835 new, about USD 630 used [S-x].
  Moving air moves antennae, so it can run only between stacks [I].
- **Humidity.** Collections are kept at 20 °C and 50 +/- 5 % RH
  (https://nms.ac.uk/our-impact/national-work/training-and-guidance-for-museums/caring-for-entomology-collections/preservation-and-storage-methods)
  [S-x]; high humidity makes dry specimens movable within hours [S-x]. No measurement of a
  dried specimen moving during a stack was found. An SHT45 or BME280 on I2C costs under USD
  15 [U].
- **Thermal.** Aluminium moves 23 µm per metre per kelvin: 6.9 µm per kelvin over a 300 mm
  camera-to-subject path [I].

### 5.6 Sensing and isolating low-frequency motion

- **Pi Global Shutter Camera.** 1.58 MP (1456 x 1088) at 60 fps, exposures down to 30 µs,
  external trigger input
  (https://www.raspberrypi.com/documentation/accessories/global-shutter-camera.html) [S];
  USD 50 at launch [S-x].
- **Raspberry Shake RS1D.** USD 295 and up, vertical axis only [S]; the sway is probably
  horizontal [I].
- **Isolators at 2.6 Hz** [I]. Natural frequency is (1/2π) sqrt(g / static deflection).
  Undamped transmission at 2.6 Hz: 1.45 for a 2.0 Hz isolator (it amplifies), 0.50 at 1.5
  Hz, 0.17 at 1.0 Hz, 0.04 at 0.5 Hz. Pneumatic tables resonate at 1.5 to 3 Hz
  (https://www.newport.com/n/compliance-and-transmissibility-curves) [S-x]. A Minus K BM-10 is
  0.5 Hz vertically but 1.5 Hz horizontally [S-x].
- **A hung-spring platform** (Laser Focus World, 1 October 2019;
  https://www.laserfocusworld.com/software-accessories/positioning-support-accessories/article/14039768/low-frequency-vibration-isolation-setup-challenges-commercial-options)
  [S+]. An optical table hung from the ceiling on steel springs, designed for 0.5 Hz, with
  steel spheres in silicone-oil baths as dampers; about EUR 300 of parts without the table.
  The authors report it outperformed a Minus K (about EUR 5,000) and an Accurion (about EUR
  9,000) from 1 to 10 Hz vertically and 1 to 100 Hz horizontally.
- **Order of work** [I]: the rigid frame (R11), then shorter exposures, then a hung platform
  only if a residual remains. Floor slabs resonate nearer 8 to 11 Hz [S-x], so 2.6 Hz is
  more likely the tripod than the floor.

## 6. Considered and set aside

- **Micro-mirror or tunable lens as hardware.** Live-inspection quality only; a 16 mm
  tunable lens cannot serve the 100 mm macro (sections 1.3, 5.3).
- **Light-field cameras.** At most a quarter of sensor resolution.
- **Focal sweep in one exposure.** Thumbnail quality at 90 depths of field.
- **Over-driving LEDs.** About 1.6 times the light for 2.5 times the current.
- **Addressable LED strips.** No CRI data, fixed low-frequency PWM.
- **The 5x/0.14 objective.** Too small a gain over the present lens.
- **Sixteen-shot as a resolution upgrade.** One research pass argued for it from a 2 µm
  pixel and NA 0.12 together. Those two do not occur together: NA 0.12 belongs to the
  closest setting, where the pixel is about 1.33 µm, and at effective f/13 the sensor
  already samples to within about 5 % of the optical cutoff (the November arithmetic). At
  lower magnification, where the effective aperture is faster, the advisor of November idea
  13 should be evaluated per setting [I].
- **Acoustic levitation.** Needs 1/1600 s exposures, which excludes pixel shift.
- **Robot arms near USD 800.** Repeatability about +/-0.5 mm: enough to move a light, not a
  specimen.
- **Ultrasonic cleaning of hairy specimens; coatings to kill glare.** Practitioners report
  damage and no success.
- **Learned fusion and generative repair.** Unchanged from the first survey: nothing shown at
  this size or on linear RAW, and sharpening tools invent scale detail.

## 7. Not verified, and not covered

- **Prices.** No digital-microscope maker publishes one. Costs marked [U] are estimates.
- **Keyence.** That the three patents are the shipped features; the glare-removal rule;
  stitching speed. **Evident:** how shaded relief works. **Zeiss:** sweep rate, resolution
  and the 50x against 100x claim. **Hirox:** anti-halation. **Leica:** how Live Image Builder
  registers frames (captions only).
- **Automated macro systems.** Dun Inc. (site unreachable); MJKZZ stack-and-stitch (HTTP
  429); WeMacro vertical stand; StackShot 3X operating modes (the manual would not extract).
- **Museum.** eMesozoic, Ortery, bulk-sample imaging, MorphoSource fields, stage micrometer
  guidance; the Berlin 5,000 a day and Smithsonian 1,500 a day figures; AntWeb's standard
  itself (403). The JoVE protocol "Focus stacking protocol for high-resolution insect
  photography" exists (https://www.jove.com/t/70583/) and returned no text.
- **Software.** Zerene speed figures; Sony A7R VI focus-bracket behaviour; whether "Macro
  Studio 2026" exists; licences of the Araujo data set and FOSSA; the PICOLAY "test region"
  document was not re-opened by me.
- **Practitioners.** Reusens, Hallmén, Ruperez, Shahan, Bertner and the Reddit and DPReview
  forums were not reached. Biss's strobe count, modifiers and stacking program are
  unconfirmed. No source was found for Lepidoptera scale colour against light direction,
  for heat curling wings, or for LED spectrum effects on structural colour.
- **Hardware.** Current Thorlabs prices; Schott KL LED rendering and remote interface; Pi
  Global Shutter cropped frame rates; Laowa Aurogon independent tests; whether the A7CR
  closes its sync contact in pixel shift with no flash set (item 16); humidity-driven
  specimen motion during a stack (no measurement exists that I could find).
- **Circular polarisation (item 13).** Verified at encyclopaedia level only; the primary
  paper could not be opened, and the owner's scarab species is not confirmed.

## 8. Ideas for Strehl that the first survey does not have

Each item: the idea; *Source*; *Why here*; *Needs*; *Sure* (how sure I am the source claim
is right, not that the idea will work). Costs are rough. Where an item extends a November
item, its identifier is given.

### Light as recorded data

1. **Lighting kept with the photograph, and a light control in Develop.** Capture an all-on
   set plus four to eight directional sets as registered channels of one picture; Develop
   gets a draggable light whose position blends the nearest three channels by inverse
   distance. The focus decision is made once and replayed on every channel. *Source:* Keyence
   Multi-lighting, https://patents.google.com/patent/US10422986 . *Why here:* the look of an
   elytron is chosen after the specimen is put away; R7 has the channels but not the stored
   model or the control. *Needs:* switched directions (items 15 to 18); directional channels
   could be plain four-shot or single-shot. *Sure:* high (patent text).
2. **Relief plate by normalised opposite-light difference.** Per pixel (A - B)/(A + B) of two
   fused stacks lit from opposite sides, coloured from the all-on plate. *Source:*
   https://patents.google.com/patent/US10890747B2/en . *Why here:* pigment and structural
   colour cancel and slope remains, so punctures, striae and wing corrugation read as if
   coated for an electron microscope. Glints break the ratio, so feed it highlight-fused or
   cross-polarised channels. *Needs:* software plus two opposed lights. *Sure:* high on the
   formula; medium that it is the shipped mode.
3. **Relief relit through 360 degrees.** Two orthogonal pairs give two slope components;
   shade from any azimuth afterwards. *Source:* VHX-X1 catalogue p. 7,
   https://haiphongtech.vn/wp-content/uploads/2026/06/VHX-X1-series-Keyence.pdf ; mechanism
   inferred. *Why here:* one capture, any raking direction, no cast shadows. *Needs:* software
   on top of item 2. *Sure:* medium.
4. **Lighting scout before the long capture.** At one mid plane, cycle every light state in
   live view, score a drawn region per state (contrast, clipped fraction, shadow fraction)
   and propose the best. *Source:* https://patents.google.com/patent/US12282148 . *Why here:*
   lighting is the costliest thing to get wrong on a capture of many minutes. *Needs:*
   software plus switchable lights. *Sure:* high.
5. **Contact sheet of looks; the pick becomes the recipe.** Show six to nine renderings of
   the scout plane (each light state, polarised, highlight-fused, two tone treatments).
   *Source:* Zeiss "Best Image",
   https://www.zeiss.com/metrology/en/systems/industrial-microscopy/light-and-digital-microscopes/smartzoom-5.html ;
   Evident, https://evidentscientific.com/en/products/digital/dsx2000 . *Why here:* choosing
   among pictures is faster than setting parameters, and fits the one-button-then-review
   flow. *Needs:* software only. *Sure:* high that the feature exists; internals unpublished.
6. **Replay a capture from any saved photograph.** Every export carries the full rig state
   (focus ends and step, aperture, exposure ladder, light pattern, scale); "open and replay"
   restores it for the next specimen. *Source:* Keyence "Quick replay" (same catalogue,
   p. 12); Leica DVM6, https://www.leica-microsystems.com/products/digital-microscopes/p/leica-dvm6/ .
   *Why here:* series of related specimens shot identically; extends O9 from record to
   action. *Needs:* software only. *Sure:* high.
7. **Coaxial light as a switched channel.** A 45 degree beam splitter in front of the lens
   feeds light along the optical axis; the Pi mixes it with ring and directional light.
   *Source:* Evident's seven methods (URL above); Leica coaxial "for flat, reflective
   samples". *Why here:* wings are flat and thin; axial light fills the dark lens reflection
   on mirror-like cuticle and eyes. Practitioners insist the splitter be a pellicle (PMN
   p=220216, https://www.photomacrography.net/forum/viewtopic.php?p=220216). *Needs:* a
   pellicle (about USD 200 [U]) or a thin plate to try, one switched light. *Sure:* high on
   the vendor features; untested with this lens.
8. **Fill the lens "black hole" with a lit ring at the lens front.** *Source:*
   https://www.photomacrography.net/forum/viewtopic.php?t=47435 (12 mm hole, 32 mm ring, about
   18 mm ahead of the filter thread). *Why here:* removes the dark blot from elytra and eyes
   more cheaply than item 7. *Needs:* a printed ring diffuser and one switched emitter, USD
   20 to 60. *Sure:* medium (shown on coins).
9. **Light-cone check.** From the light probe frame (November idea 19), measure the angle
   each source subtends and warn when it is below the lens cone, about 11.5 degrees at NA
   0.1. *Source:* https://www.photomacrography.net/forum/viewtopic.php?t=46962 . *Why here:* a
   fibre tip is a narrow source; too narrow and fine detail shifts with focus, which reads as
   misregistration. *Needs:* software only. *Sure:* high.
10. **Programmable dark gaps.** With a segmented surround, switch segments off to restore
    form, and use the physical rule that colour is clean where the mirror direction is
    dark. *Source:* https://www.photomacrography.net/forum/viewtopic.php?p=225873 ;
    https://www.photomacrography.net/forum/viewtopic.php?t=36812 . *Why here:* a dome alone
    gives the flat, lustreless look; the green scarab needs dark where its speculars point.
    *Needs:* the hardware of item 15 or 18. *Sure:* medium (expert consensus, unmeasured).
11. **Rim-light channel fused only at the silhouette.** A diffused back-top light as a
    separate channel, admitted near the subject outline. *Source:*
    https://www.photomacrography.net/forum/viewtopic.php?t=29587 . *Why here:* dark setae and
    edges vanish into a pure black ground. *Needs:* one switched light, USD 20 to 100.
    *Sure:* medium (one expert).
12. **Region recipes: sectional lighting without moving anything.** Segment eye, elytra,
    legs, antennae; shoot each lighting recipe on one geometry; composite by region with
    seams on anatomical boundaries; hold one key direction and vary only softness, fill, rim
    and exposure. *Source:* https://www.levonbiss.com/microsculpture-1 and section 4.3. *Why
    here:* this is the look that made the best-known pictures in the field, and the part of
    his three weeks that is lighting could be minutes. *Needs:* software plus switchable
    lights; capture time multiplies by recipes. *Sure:* high on his method; the automation is
    unproven and section 4.3 lists what breaks.
13. **Circular-polarisation pair for scarabs.** Shoot through a left-circular and a
    right-circular analyser. Scarab cuticle reflects left-circular light almost exclusively,
    so one handedness shows the metallic green and the other removes it and shows what lies
    beneath. *Source:* https://en.wikipedia.org/wiki/Circular_polarization . *Why here:* a
    glare control specific to the green scarab that linear crossing cannot give (linear
    crossing "made the whole wasp go black", PMN p=70919). *Needs:* two circular polariser
    films of opposite handedness, about USD 30 to 100; the two lenses of cinema 3D glasses
    are a first test [U]. *Sure:* high on the physics at encyclopaedia level; photographic
    value untested, and the owner's species is not confirmed as one of these.
14. **Polarisation switched at the fibre tip, and an analyser sweep.** A twisted-nematic
    rotator on the light guide gives crossed and parallel frames with no second bank and
    nothing moving; a motorised analyser swept in 5 degree steps finds the angle where
    metallic cuticle keeps its colour. *Source:* https://arcoptix.com/polarization_rotator.htm
    (EUR 890 at 10 mm). *Why here:* R5 needs two matched banks; this needs one light. *Needs:*
    EUR 890 plus a square-wave driver; or a stepper-turned polariser at USD 80 to 250 [U].
    *Sure:* medium: residual ellipticity may limit extinction.

### Lighting hardware

15. **Direct current, switched per emitter; no PWM.** One constant-current source and a
    transistor per emitter, intensity set by exposure time. *Source:*
    https://cceh.github.io/rti/design.html ; PWM limits at
    https://nxp.com/docs/en/data-sheet/PCA9685.pdf . *Why here:* with an electronic shutter
    PWM at 1.5 kHz gives about 3 % frame-to-frame error at 1/50 s and about 30 % at 1/500 s,
    and row bands; four-shot members must match far better. *Needs:* discrete high-CRI
    emitters, transistors, an I2C expander; under USD 150 [U]. *Sure:* high.
16. **The camera's flash-sync contact as the exposure clock.** Read the hot-shoe centre
    contact on a Pi input and advance the light state on each exposure, as the Cologne dome
    does. *Source:* https://cceh.github.io/rti/design.html . *Why here:* it gives R2 its
    missing shared clock and lets light states change between pixel-shift members without
    guessing camera timing. *Needs:* a hot-shoe adapter and an opto-isolator, about USD 20.
    Whether the A7CR closes the contact in pixel shift with no flash configured is [U]; the
    November survey verified only that a flash fires. *Sure:* high for the design it copies.
17. **Emitters chosen by measured rendering, with an acceptance test.** Use daylight emitters
    of typical CRI 98 (Bridgelux V8 Thrive: 777 lm, 6 W) and refuse any LED that does not
    measure CIE Re of 95 or more. *Source:* Bridgelux sheet (URL in 5.1); Brehm 2025,
    https://nl.pensoft.net/article/145444/ , where LEDs already in museum rigs measured 45 to
    82. *Why here:* R3 proposes replacing the halogen; an ordinary white LED would make
    colour worse than the incandescent lamp it replaces [I]. *Needs:* USD 10 to 40 per
    emitter [U]; one spectral measurement. *Sure:* high.
18. **Buy the segment light instead of building it.** An eight-segment CRI 98.5 to 99.3
    light on an analogue dimmer (Stonemaster SuperNova, EUR 1,359,
    https://www.stonemaster-onlineshop.de/) driven by the Pi through a DAC, or a Schott
    VisiLED controller over RS-232 (about GBP 595). *Why here:* gets direction channels in a
    week. *Needs:* as priced; analogue dimming speed and repeatability are unknown. *Sure:*
    high on the listing; the Pi control is my inference.
19. **Narrow-band channels with pixel shift: a reflectance cube.** Four to eight narrow LED
    bands, each recorded at every pixel in the colour planes it reaches. *Source:* KU Leuven
    dome, https://digitalmeetsculture.net/?p=42057 ; PiMICS, https://arxiv.org/abs/2412.04679 .
    *Why here:* pixel shift gives a true sample of each band at each pixel; structural colour
    becomes a measured spectrum per pixel and a better colour rendering. The camera's filter
    limits it to about 420 to 680 nm [I]. *Needs:* narrow-band emitters on the item 15 driver,
    about USD 100 [U]. *Sure:* high that such domes exist; no accuracy data read.
20. **A display panel under a wing as programmable transmitted light.** Bright field, dark
    field and two half-plane patterns whose difference shows membrane relief. *Source:*
    https://www.laserfocusworld.com/detectors-imaging/article/16551633/illumination-controlcomputational-imaging-multimodal-microscopy-using-a-lowcost-liquid-crystal-display .
    *Why here:* extends R8 from a switch to a pattern. *Needs:* a small LCD or OLED on HDMI or
    DSI, USD 15 to 60; a panel's own PWM and pixel grid must be checked. *Sure:* medium (shown
    on microscopes).
21. **Log the lamp's spectrum, not only its level.** A 14-channel sensor read per stack, and a
    one-page light record per setup. *Source:*
    https://www.sparkfun.com/sparkfun-spectral-sensor-as7343-qwiic.html (USD 21.95); Brehm
    2025. *Why here:* halogen colour shifts with warm-up and voltage; R4 logs level only.
    *Needs:* USD 22, I2C. *Sure:* high.

### Capture planning and operation

22. **A fused preview from a live-view focus sweep.** Sweep the focus motor for a few seconds
    in live view and update a pixel only when its focus measure improves; use the result for
    ends, framing and a coarse depth map. *Source:* Keyence live depth composition,
    https://keyence.com/ss/products/microscope/glossary/cat4/depth_composition/index.jsp , and
    the frame skipper in https://patents.google.com/patent/US12282148 . *Why here:* a third,
    faster route beside the proof picture (N1) and the draft stack (W7), at live-view
    resolution. *Needs:* software; H6's faster live view helps. *Sure:* high.
23. **Hand-moved overview mosaic.** Register live-view frames into a growing map while the
    owner slides the specimen. *Source:* Leica Live Image Builder,
    https://www.mikroskop-center.de/media/wysiwyg/Leica%20LAS%20X/Leica_LAS_X_Flyer_ID_EN.pdf .
    *Why here:* a navigation picture and tile picker with no stage: the by-hand path for
    R14. *Needs:* software only. *Sure:* medium (captions only).
24. **Overview and side cameras kept with the record.** One small camera for a whole-specimen
    picture stored with every stack, one side-on to show lens-to-specimen clearance.
    *Source:* Keyence "Focus View" and overlay capture; Zeiss overview camera (URLs in 1.2
    and 1.3). *Why here:* context for the Library and protection for pinned specimens.
    *Needs:* two Pi cameras, USD 25 to 50 each. *Sure:* high.
25. **Act on the tilt advice: a motorised two-axis goniometer.** Fit a plane to best focus in
    a scout and level the subject automatically. *Source:*
    https://www.zaber.com/products/goniometer-stages (from USD 2,049 per axis);
    https://ebay.com/itm/155619177842 (USD 312 per axis). *Why here:* W6 predicts 212 planes
    falling to about 60 and stays advice. *Needs:* USD 600 to 4,100; the specimen at the
    pivot height; a check that the stage does not add sway. *Sure:* specifications high; the
    saving is arithmetic.
26. **Predict each tile's focus range from its neighbours.** *Source:* VHX-X1 "focus
    tracking" (catalogue p. 26). *Why here:* when R14 comes, a sloping body needs a fraction
    of the planes per tile. *Needs:* software. *Sure:* medium (one sentence of vendor text).
27. **Settle the open step decision by decimation.** Shoot one over-dense stack per
    magnification, render every Nth plane, and keep the largest N without focus banding.
    *Source:* https://zerenesystems.com/cms/stacker/docs/tables/macromicrodof . *Why here:*
    section 14.1 of the November proposal leaves "width/7 or width/5" to the owner; this is
    the published test that answers it, and the engine can score banding itself. *Needs:*
    software only. *Sure:* high.
28. **A watch for parts that move.** Re-shoot the first plane every N planes and at the end;
    compare against the original to find an antenna or leg that relaxed, as distinct from
    camera sway. *Source:* https://www.photomacrography.net/forum/viewtopic.php?p=183030 ; EM
    /freezing-insects/. *Why here:* long captures on specimens that dry under the lamp; the
    engine cannot register a part that moved alone. *Needs:* software; a few extra frames.
    *Sure:* medium.
29. **Per-plane exclusion masks before fusion.** Mark a pin, a mote or a flare in the planes
    where it appears and keep it out of the merge. *Source:* OpenFocus,
    https://github.com/Xinzhe99/OpenFocus . *Why here:* cheaper than retouching the result.
    *Needs:* software only. *Sure:* high.
30. **Pin and mount removal as a proposal.** Detect the pin (straight, uniform, present at
    every depth), mask it, and propose the fill. *Source:* DrawerDissect pin masks,
    https://github.com/EGPostema/DrawerDissect ; Macroscopic Solutions "pin-removal
    proposals", https://macroscopicsolutions.com/product/imagesplat/ ; routine by hand at
    USGS (BIML). *Why here:* every pinned subject needs it; U36 covers dust only. *Needs:*
    software only. *Sure:* high that others do it.

### Merge and engine

31. **Suppress weakly supported nearer picks, in units of noise.** A pixel whose winning
    plane is in front of its surroundings but has little focus support is the halo
    signature; test the support against the injected noise sigma. *Source:* PICOLAY
    2026-11-23, http://www.picolay.de/whatsnew.htm . *Why here:* bristle and leg edges over
    the black ground. It is the mirror image of November idea 23. *Needs:* software only.
    *Sure:* medium (a release note, no measurement).
32. **Front-priority and back-priority renders as a cheap first step to two layers.** Admit
    every plane above a noise floor and let order decide which surface wins; a unimodality
    test along the focus axis routes pixels to it. *Source:* PICOLAY 2026-03-18 (same URL);
    DualFocus, https://arxiv.org/abs/2509.21992 . *Why here:* O5 is a full layer separation;
    this gives two usable pictures of a wing over a body sooner. *Needs:* software only.
    *Sure:* high that the mode exists; quality unmeasured.
33. **Merge settings by contact sheet on a region.** Run a handful of setting combinations on
    a chosen crop and show merged and depth tiles side by side; click to adopt. *Source:*
    https://www.picolay.de/forum/newPICOLAY_En.pdf . *Why here:* the quality switches of
    section 4 of the November proposal become visible choices (U27). *Needs:* software only.
    *Sure:* medium (the document was read by one research pass, not by me).
34. **Form removal on the depth map.** Fit and subtract a plane, sphere or cylinder so the
    residual shows only fine relief. *Source:* Keyence 3D shape correction (VHX-7000
    catalogue p. 38, URL in 1.2). *Why here:* an elytron is roughly a cylinder; its
    microsculpture is the interest. *Needs:* software on O1. *Sure:* medium.
35. **Difference view between two registered plates.** Align two pictures (left and right
    wing mirrored, before and after cleaning) and show brightness and hue difference in
    colour. *Source:* VHX-X1 "Highlight Difference" (catalogue p. 25). *Why here:* asymmetry
    and damage at a glance; extends U24. *Needs:* software only. *Sure:* high.
36. **Halo test stacks with ground truth.** Composite real sharp photographs with matting-based
    defocus so the true all-in-focus picture is known, and score bristle edges against it.
    *Source:* https://arxiv.org/abs/2510.19581 . *Why here:* the engine's hardest defect has
    no reference today. The plant must carry this lens's measured blur, by the project's own
    rule for synthetic plants. *Needs:* software only. *Sure:* medium.
37. **An outside RAW corpus and a public speed yardstick.** 94 bursts of 30 Bayer frames with
    documented Helicon failures (https://github.com/araujoalexandre/FocusStackingDataset;
    licence not stated, so ask first); report fusion throughput in megapixels per second on a
    fixed in-memory stack beside Helicon's 987 MP/s on an RTX 3090
    (https://www.heliconsoft.com/helicon_focus_benchmark/benchmark/). *Why here:* independent
    inputs and a figure outsiders recognise. *Needs:* software only. *Sure:* numbers are
    self-reported.

### Colour and scientific outputs

38. **Two reflectance standards and a chessboard scale in one calibration frame per
    session.** Normalise the linear data to reflectance; use a dark standard (2 to 10 %) for
    dark beetles. *Source:* Brehm 2025, https://nl.pensoft.net/article/145444/ ;
    https://www.empiricalimaging.com/knowledge-base/grey-standard/ . *Why here:* the engine is
    already linear from RAW; one frame makes colour defensible and keeps charts out of the
    black ground. *Needs:* two small diffuse standards and a 10 mm scale, USD 50 to 400 [U].
    *Sure:* high.
39. **A uniformity figure per magnification.** Report irradiance deviation across the field
    against the 5 % target, from the flat field. *Source:* Brehm 2025. *Why here:* a pass or
    fail number collections recognise. *Needs:* software plus a diffuse target. *Sure:* high.
40. **Check resolution with a target fine enough.** Report MTF in cycles per millimetre on
    the subject from a chrome-on-glass edge. *Source:* https://www.imatest.com/product/rez-checker/
    (paper edges are reliable only to 8.5 µm per pixel). *Why here:* the usual museum targets
    cannot test a rig at 1.3 to 2 µm per pixel. *Needs:* the calibration slide already owned,
    or an edge target at USD 30 to 500 [U]. *Sure:* high.
41. **The exact Audiovisual Core mapping, and its gap.** Orientation as an IRI
    (`http://rs.tdwg.org/acorient/values/r0006` for dorsal), technique as free text, one
    `ac:derivedFrom` per source, a hash per variant; add a custom field for µm per pixel
    because the standard has none. *Source:* https://ac.tdwg.org/termlist/ ;
    https://ac.tdwg.org/orient/ . *Why here:* makes U45 concrete. *Needs:* software only.
    *Sure:* high on what exists; the absence was read by a summariser.
42. **Masks and measurements as standard outputs.** Body mask, pin mask, a transparent-ground
    variant, and length, width and area in micrometres. *Source:*
    https://github.com/EGPostema/DrawerDissect . *Why here:* a black ground and a depth map
    make the mask nearly free, and these are what trait pipelines consume. *Needs:* software
    only. *Sure:* high.
43. **Labels read on the pin and transcribed.** A low-magnification camera takes angled views;
    labels are found, warped flat and merged; a language model transcribes to Darwin Core
    for a human to check. *Source:* https://github.com/NaturalHistoryMuseum/ALICE ;
    https://entomological-label-information-extraction.readthedocs.io/en/latest/ . *Why
    here:* fills U51's specimen block without typing or unpinning. *Needs:* a Pi camera (USD
    50), a calibration square, software. *Sure:* medium (accuracy self-reported).
44. **A code in the frame binds stack to record.** A 5 x 6 mm Datamatrix read by the overview
    camera names the subject. *Source:*
    https://dissco.github.io/MicroscopeSlides/MicroscopeSlideMassDig.html (error rate 0.006).
    *Why here:* removes naming mistakes across views and sessions. *Needs:* a label printer;
    software. *Sure:* high.
45. **Export the methods.** A manuscript paragraph, a Markdown reproducibility report, JSON
    records and BibTeX from the capture and render records. *Source:*
    https://macroscopicsolutions.com/product/imageremote/ . *Why here:* a USD 47,000
    competitor now advertises this; Strehl records far more. *Needs:* software only. *Sure:*
    high.
46. **A wing export built for landmark tools.** A flat, scale-tagged derivative at about 3,000
    px with lighting recorded. *Source:*
    https://sciety.org/articles/activity/10.64898/2026.04.17.719146 ;
    https://pmc.ncbi.nlm.nih.gov/articles/PMC12041405/ . *Why here:* public wing data lacks
    scale and lighting records. *Needs:* software only. *Sure:* medium (preprint).

### Specimen preparation and environment

47. **Preparation cards and timers in Capture, and a wash station on the Pi.** The USGS
    wash, acetone dip and blow-dry sequence; acetone for dragonfly colour; a freshness timer
    for thawed specimens; a stepper agitator with timed baths. *Source:*
    https://zenodo.org/records/12812755/files/beemanual.pdf (pp. 28-30, 40-41);
    https://www.photomacrography.net/forum/viewtopic.php?t=25298 . *Why here:* dust and
    matted hair are the practitioners' named time sink, and no software removes what washing
    prevents. *Needs:* text in the app; an agitator at USD 0 to 60. *Sure:* medium to high
    (one laboratory's protocol, widely used).
48. **Log temperature and humidity per stack; let the specimen equilibrate.** *Source:*
    https://nms.ac.uk/our-impact/national-work/training-and-guidance-for-museums/caring-for-entomology-collections/preservation-and-storage-methods .
    *Why here:* would explain unexplained slips and thermal walk (6.9 µm per kelvin over 300
    mm of aluminium). *Needs:* a sensor under USD 15. *Sure:* low to medium: the mechanism is
    plausible and no direct measurement was found.
49. **Static and clean air between stacks.** An ionising gun or blower before staging and a
    filtered-air flush switched by the Pi between captures. *Source:* prices in section 5.5.
    *Why here:* dust that lands during a capture cannot be blown off mid-stack. *Needs:* USD
    62 to 150 for a gun; USD 630 to 835 for a filter unit. *Sure:* high on prices; the benefit
    is unmeasured.
50. **A flocked light trap for the ground, and a measured ground level.** A flocked cone or
    box well behind the subject; report the ground level with no subject in place. *Source:*
    https://www.photomacrography.net/forum/viewtopic.php?t=29587 ; BIML. *Why here:* the
    ground must render pure black, and dark grounds show the most noise at the outline.
    *Needs:* USD 15 to 40 of flock; software for the reading. *Sure:* high.
51. **An immersed mode for wet or loose specimens.** Coverslip sandwich under ethanol, or
    glycerin gel under ethanol. *Source:*
    https://www.photomacrography.net/forum/viewtopic.php?t=46843 ;
    https://www.idtools.org/webinars/Diagnostic_Entomology_Imaging.pdf . *Why here:* removes
    surface glints on wet material and holds unpinned specimens; interference colours on
    wings will not survive it [I]. *Needs:* glassware, about USD 20. *Sure:* high on the
    method.

### Optics and motion

52. **Detail tiles with a 10x/0.28 objective on a tube lens.** *Source:*
    https://www.closeuphotography.com/10x-lens-test ;
    https://www.closeuphotography.com/200mm-tube-lens-test . *Why here:* 2.3 times the linear
    resolution of the present lens with 33.5 mm of room for light; it agrees with the
    project's close-tile conclusion that objectives pay only from 10x. *Needs:* USD 500 to
    1,100 for objective and tube lens; a subject Z axis with steps of 2 to 5 µm (section
    5.4; H39 anticipates it); about 1,020 planes per 5 mm; sway under about 0.1 µm, so after
    R11. *Sure:* high for the tests (2018 prices, APS-C).
53. **A telecentric converter in front of the lens already owned.** *Source:*
    https://www.photomacrography.net/forum/viewtopic.php?p=117175 . *Why here:* removes scale
    change through the stack and parallax between tiles, the known failure of R14. *Needs:* a
    close-up lens (about USD 80 [U]) and a spacer; telecentricity holds at one focus setting,
    so it wants a subject Z axis or a check of how far the lens motor disturbs it. *Sure:*
    medium to high (the author had not tried stack-and-stitch; untested on this lens).
54. **Oblique views by a rotating mirror, not by moving the specimen.** *Source:*
    https://hirox-europe.com/de/products/3d-digital-microscope/lenses/hr-5040e/ . *Why here:*
    fragile pinned specimens stay still. *Needs:* a first-surface mirror and a small rotary
    stage; the mirror uses working distance. *Sure:* high for Hirox; speculative here.
55. **A short symmetric bracket around a detected plane.** *Source:*
    https://diglloyd.com/blog/2024/20240311_1236-HasselbladX2D-FocusBracketing-StepSize.html .
    *Why here:* a levelled wing needs a few planes centred on best focus, not a near-to-far
    sweep. *Needs:* software only. *Sure:* high.

### Stillness

56. **A global-shutter camera as an independent sway meter.** Mounted on the camera side and
    watching a fiducial on the subject carrier at 60 fps or more, triggered by the Pi.
    *Source:* https://www.raspberrypi.com/documentation/accessories/global-shutter-camera.html .
    *Why here:* it measures camera minus subject without the Sony's live view, which the
    settle gate of R13 is waiting on, and can gate exposures on quiet moments. *Needs:* about
    USD 50 to 65 plus a lens. *Sure:* high for the specifications.
57. **If isolation is ever needed, hang it; never buy a 1.5 to 3 Hz isolator.** *Source:* the
    hung-spring article (URL in 5.6);
    https://www.newport.com/n/compliance-and-transmissibility-curves . *Why here:* pneumatic
    and most bench isolators amplify at 2.6 Hz; a hung platform at 0.5 Hz transmits about 4
    % [I]. *Needs:* about EUR 300 of springs and dampers, a ceiling fixing. *Sure:* medium (one
    article, a heavy payload).
