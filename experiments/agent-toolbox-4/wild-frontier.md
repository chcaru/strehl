# The far frontier: twenty-five inventions, and one tried

**Summary.** The one tried is an object. **A beetle cut in light:** 9,000 fine grooves in a black sheet. Each
groove shines at one point only, and that point moves with the eye, so each eye gets its own glints and the
beetle hangs behind the sheet at its captured depth, with no glasses, no screen and no power. The craft is old
(scratch holograms). A captured animal in it was not found. The cutting file exists. Two computed eyes that
know only that file find each glint 0.2 mm from its planned depth at the median; dealt-out depths fail as they
should. **No sheet has been cut:** every picture here is computed. A sheet of A4 lets a hand with a compass try
it in an evening. The list ranks 25 inventions with prior art and prices. First after the beetle: the handed
light that no eye sees, for the price of cinema glasses, and a lamp that moves with the focus. The design needs
one sentence: an `offer` may show pictures that do not exist yet.

Pictures: [the sheet](wild-frontier/cut-in-light-2400.jpg), [for crossed
eyes](wild-frontier/cut-in-light-crossed-eyes.jpg), [frames of the film](wild-frontier/cut-in-light-frames.jpg),
[the evening's A4](wild-frontier/compass-a4.pdf). Film, `grooves.svg` (10 MB): `G:\strehl-work\tb4-wild-frontier\`.
Programs and figures: [`code/`](wild-frontier/code/), [`test.txt`](wild-frontier/test.txt).

## 1. The one tried: a beetle cut in light

![The computed sheet](wild-frontier/cut-in-light-2400.jpg)

**How it works.** A groove is a tiny bent mirror. It sends the lamp to your eye only where it runs square to the
line midway between lamp and eye. Move your head, and that place slides along the groove. Bend the groove
rightly, and it slides as a point behind the sheet would. The deeper the point, the longer the groove.

**From the capture.** The depth file of the harsh Cyphogastra, cleaned as lens I cleaned it, gives each point its
depth. The mended mix and the mirror light of lens J say where 9,000 points stand, close where the animal is
bright. Each groove is then solved for a lamp 45 degrees up at 1.2 m and an eye at 60 cm. The sheet is 200 x 270 mm,
the grooves 118 m together, 4 to 27 mm long (MEASURED, `sim.py`).

**The test with a known answer.** `test.py` reads the finished cutting file back. It is told neither points nor
depths. It looks for the place on each line that shines for a left and a right eye, and crosses the two lines
of sight.

| MEASURED on the file, by computation | Depth found against depth planned |
| --- | --- |
| Two eyes in front | median error 0.21 mm of 6 to 42, 95th 0.68, slope 0.99 |
| Two eyes 12 degrees to the side | 0.23 mm, 95th 0.75, slope 0.99; the beetle sinks by 0.5 mm |
| Two eyes 15 degrees to the side | only 3 % still seen by both: it goes out like a lamp |
| Lamp at 30 degrees, at 60 | slope 1.80, 0.72: the relief grows or shrinks |
| Lamp 10 degrees aside, 20 aside | sideways by 3.6 mm and still whole; at 20 it is dark |
| **Control:** depths dealt out by chance | slope 0.01, median error 8.4 mm |
| The A4 for a compass, 173 circles | median 1.15 mm of 8 to 32, 95th 2.4; much the same with the needle 0.3 mm off |

The same law of reflection made the lines and read them, so this proves the geometry and not the material.

**Where it is weak.**
- **Too many cuts in the two bright bands.** A line 0.1 mm wide would cut 44 % of the sheet at the median place in the
  drawing and 98 % at the worst; one of 0.05 mm, 18 and 68 % (MEASURED). There the black may turn grey, and the
  owner prizes the black. Fewer grooves or a finer point; only a real cut can say.
- **One lamp, one height, a dark room.** Two lamps give two beetles. A broad lamp smears it.
- **Black acrylic shines white.** The colours in the picture need a clear printed film on top. The film lies at
  the sheet and the glints do not, so at the side the colours run over the edges by up to a centimetre.
- **The height of the beetle was set by eye** (36 mm from back to foot), as micrometres a plane are unknown.
- The points follow the picture's light. They are not its real glints one by one. The left front foot ends as the
  specimen's does. Three strengths of cut are drawn, and nobody knows if a tool can give them (UNVERIFIED).

**To make it real.** *To the owner:* "May I send you one A4 page? With a compass that has two steel points, a square of
black acrylic (about 10 dollars) and one bare lamp, you would see in an evening whether the beetle floats." If
it does: a diamond drag point (about 40 dollars) in anybody's plotter or router cuts the 9,000. A laser is said
to cut grooves too rough for this [1].

**What is old:** Beaty's compass, Brand's specular holograms, Duke's hand-cut ones; Regg and others (2010) made them from
computer models on an engraving machine, and hold a patent, US 9588489, *to be read before one is sold* [1].
**What I did not find:** one made from a focus stack, or of an insect (three searches, first pages). A stack
is the natural source, since it knows both things that a groove needs: where the light is, and how deep.

## 2. Twenty-five, ranked

*Not found* means not on the first page of the one search named. Prices are single listings that the searches
returned, not offers. The ranking is mine (ARGUED): his glints first, then cost, then how likely it is to work.

| | Invention | What must be true | Prior art | Needs, and price | Smallest trial |
| --- | --- | --- | --- | --- | --- |
| 1 | **A beetle cut in light** | Section 1 | [1] | Acrylic 10, point 40 dollars | The A4 |
| 2 | **The hidden hand.** The light turning left less the light turning right, as a picture no eye has seen: which plates of this beetle twist light, and how much | Many scarabs have a twisted shell; jewel beetles have layers, so the Cyphogastra should stay dark (ARGUED), which is the control | Polarimetry of scarabs since Michelson, whole museum drawers through turning filters [2]. As a layer of a full-resolution stack: not found | Cinema 3D glasses of the circular kind, a few dollars (UNVERIFIED); later a filter for the lens | *Ask:* "Wear cinema glasses and look at the green scarab under a lamp with no filter. Shut one eye, then the other: does it go dark in one?" |
| 3 | **The lamp follows the focus.** Each plane has its own lamp: the head lit from the left, the back from behind, the feet from below, in one pass and with no extra shot | A place is decided by its few sharp planes. But broad light in the merge comes from many planes, so lamps mix at their borders | Guides say to keep the light fixed; one patent picks one direction for skin [3]. Not found | Three small lamps the rig can switch, about 60 dollars (UNVERIFIED) | 30 planes of one wing case; the lamp changes at plane 15 |
| 4 | **The beetle in its own physics.** Number 1 cut into titanium and then coloured by voltage: an oxide film of some tens to 200 nm (UNVERIFIED) makes the hue by interference, as the shell does. No pigment anywhere | The grooves keep their shine under the film (UNVERIFIED) | Titanium coloured by voltage or laser, photographs too, is known [4]. With such grooves: not found | A 200 mm sheet, 11 to 35 dollars; below 30 V for safety, so not every hue | One strip, 20 grooves, pulled slowly out of the bath: does a rainbow walk? |
| 5 | **The inner light.** A second pass lit only from behind: legs, antennae and wing edges glow amber from within, as a layer with a handle | Those parts let light through; the shell does not and becomes an outline for free | Backlight and stacks are both daily work; the pair, registered: not found [5] | A white card and a lamp behind | *Ask:* "One lamp behind it instead of in front, same pose, please" |
| 6 | **Choose before the shutter.** Few planes under each of six lights; the agent develops each as a sketch, he taps one, and only that one is shot in full | A sketch must predict his choice | Lamp advice for portraits, 2019 [6]. Not found | Nothing | The next beetle: does he keep his tap when he sees the full picture? |
| 7 | **Show me with a torch.** He waves a lamp and stops where he likes it. The agent reads from the glints in live view where the lamp stood, and asks for that light or sets it | A round shiny thing in the frame; a small steel ball will do | Light direction from a ball is standard for relighting [7]. As a way to *say* a light: not found | A steel ball, about a dollar (UNVERIFIED) | Torch at a measured place; is the answer within 5 degrees? |
| 8 | **The room as the beetle saw it.** Every pit is a tiny bent mirror with a picture of the lamp in it. Lay hundreds together, and the beetle hands back a photograph of the studio | A dent of 100 µm radius shows a lamp 20 cm wide at 30 cm as 33 µm, about 9 pixels at life size (DERIVED); pits differ in form | A scene from glitter: MIT 2014 [8]. From an animal: not found | Black tape | *Ask:* "Stick a cross of tape on the lamp." The cross must come out of the pits |
| 9 | **The understudy.** A small model that has seen only this animal, fitted to its own planes and lights, and made to guess planes and lights kept from it. It may speak only where it was right | Enough lights: two are too few, about ten may do | A 2026 paper fits splats to nine mounted butterflies with stacks and a mirror [9] | Lamps of 3 | On a kept window hide every tenth plane; beat the mean of its neighbours |
| 10 | **The ember.** What the animal gives off under ultraviolet, laid under its daylight picture as a slow glow | Dry specimens still glow after years | Stacks under UV, museum study of 2016: more detail was seen [10]. As a layer over a registered pair: not found | A 365 nm torch, 22 dollars or more; a filter that stops UV at the lens; eyes protected | One long shot in the dark: does it glow at all? |
| 11 | **The breath.** Humid air changes some beetles' colour for minutes. The rig films it, plane held, colour measured | Pores in the shell that take up water | *Hoplia*, *Dynastes*, *Tmesisternus*: well studied [11] | A wet sponge in a box | On a common beetle, never a rare one: damp loosens joints and brings mould |
| 12 | **Its own normal.** The animal teaches a program what its skin looks like; whatever the skin cannot explain is dirt, damage or a fault of the merge | Skin that repeats | Faults from one picture alone: papers of 2024 and 2025 [12] | Nothing | The 24 hidden faults of lens K: does it find the light patches the eye missed? |
| 13 | **Colour as the lamp climbs.** Each pixel holds its hue at ten lamp heights; drag the lamp and the rainbow slides over the wing case | Lamps at known angles; ten stacks, or 3 | The Met did it for beetle wings in a painting [13] | An arc for one lamp | Five heights, 20 planes |
| 14 | **The picture that knows your lamp.** On a screen its glints stand where the real lamp of the room would put them, at noon and at night | 13, and a small camera in the frame | Shown by Nayar and others in 2004 [14] | A tablet | Two lights, one tablet, a hand that carries a lamp |
| 15 | **The true ghost.** No computing: a laser hologram of the beetle itself, hung in the drawer beside the pin | It must stay still to a fraction of a wave for the whole exposure | Home kits exist; for a beetle: not found, surely done [15] | Film 70 dollars for ten small sheets; kit about 130 (2018) | One common beetle, one night |
| 16 | **The loupe over the drawer.** Hold a telephone over the pinned beetle, and the full picture lies on it at its exact place; come closer, and the pits open | The telephone finds the outline; pose as captured | Museum apps lay models over cards and drawers [16]. A picture on its own specimen: not found | A telephone | A still of the drawer, the picture laid on by 8 points |
| 17 | **His eye, signed.** Two pictures, one tap, thirty times. The answers become a tool on the shelf with his name, a score for how often it is right, and the word "unsure" | His taste repeats: ask three pairs twice | Pairwise taste models, 2023 to 2026 [17]. A signed one with an open score: not found | Nothing | Hide six of his past choices; four or five right proves nothing, six is a start |
| 18 | **The night as a score.** Focus, lamps, polariser and shutter on staves, like music. Person and agent write on one sheet; the rig plays it and marks what it missed | Limits for the rig first (section 9) | Light cues have been likened to scores for long [18]. With focus as a voice: not found | Nothing | Draw last week's capture as a score: does he see what it did? |
| 19 | **The model that asks.** Where 9 is unsure it names the one light and the ten planes that would teach it most | 9 | Next-best-light for relighting, 2021 [19] | 9 | Its request against ten chosen by chance |
| 20 | **The beetle on the wall.** A polished plate, its waves too low to see; hold it in the sun and the beetle appears on the wall | Milling to a few micrometres | Computed caustics; a firm sells them [20]. Not new but for the subject | A workshop, price unknown | A small one from their published method, computed only |
| 21 | **The drawer without glasses.** His depth and his real glints from both sides of the lens on a display that needs none | Views from lane W3 | Sold: such displays take a picture with depth [21]. Not new | 149 to 229 dollars | A test file seen in a shop |
| 22 | **The sibling.** A beetle of this kind that never lived: other pits, another band, grown from one animal, and marked *drawn* on its face | One animal cannot say how its kind varies, so it is fiction | Beetles made from many pictures, 2020 [22]. From one: not found | A graphics card | One wing case; he picks the real one of four |
| 23 | **Inside and out.** An X-ray volume under the picture on one address: press, and the shell turns to glass | The same pose in both; no metal pin beside the animal | X-ray and colour joined in a 2026 paper [23] | About 250 dollars a scan | One beetle that is hard to replace is the wrong one to post |
| 24 | **Only the plane is lit.** A blade of light as thick as the sharp plane, so no blurred light exists to veil dark skin | Light from the side reaches the place; pits and undersides stay dark | Side-lit photographs with a thin sheet, McLachlan 1964 [24]. Old | A slit and a lens, 30 dollars (UNVERIFIED) | Ten planes over one mirror beside a dark pit |
| 25 | **A lens wider than the lens.** Many shots, each through another part of the aperture or under another lamp, joined for detail that no single shot holds | Light that keeps its phase, or known shifts of the lens; stillness for hours | Fourier ptychography, also for far, rough things [25] | A laser or a stage | Paper only. It is last because his tiles at higher scale give more for less |

**Discarded:** a lenticular card and a raised print (sold, and named before), a voice for the beetle, a lampshade of
holes, colour turned into sound.

## 3. What the design needs

1. **Numbers 6, 7 and 17: section 9,** after "An `offer` can be answered from a telephone":
   > **An offer may show pictures that do not exist yet.** `offer(S, [a, b], shoot=True)`: sketches from a few
   > planes, each marked *predicted*. The one you tap becomes the `ask`, and only that one is shot in full.
2. **Numbers 3 and 18: section 9,** after "A pass can be a lamp": "So can a plane: `S.planes[k].lamp` says which one lit it."
3. **Number 1: `compositions.md`, "How it leaves",** a row: "| grooves for a sheet that shows depth, `out='grooves.svg'` |
   computed and tested on the file; nothing cut |". The rest is a tool on the shelf, `use('grooves')`. It takes a depth,
   a picture, a lamp and an eye.
4. **Section 14, "Not known":** micrometres a plane. This is the third lens that had to set a height by eye.

## 4. Doubts

- The object may disappoint. In the film the glints are clean, equal and bright. A scratch in plastic is none of these.
- The film moves the eye. Turning the sheet in the hand under a fixed lamp gives more swing, about 1.7 times
  (DERIVED for a lamp at 45 degrees), so the beetle looks deeper than it is.
- The ranking is one agent's. Numbers 2, 8 and 10 may come back empty, and an evening tells.
- Each search was read as a summary and not in full. Patents near number 3 (US 9100581, named by lens J) and
  number 1 need a competent reader before anything is sold.

## 5. Searches

Words, shortened, and what came back. [1] scratch hologram, highlight holography, depth map, insect, engraver:
[Regg 2010](https://cfg.mit.edu/publications/computational-highlight-holography),
[patent](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9588489), [Brand](https://zintaglio.com/faq.html), [arXiv
1101.0301](https://arxiv.org/pdf/1101.0301), [a maker on lasers](https://itch.io/post/877262). [2] scarab, circular
polariser, museum: [drawers](https://pmc.ncbi.nlm.nih.gov/articles/PMC6283984), [polarimetry of
scarabs](https://arago.elte.hu/sites/default/files/ScarabCircPol_VR-paper-with-bw-figs.pdf). [3] light for each focus step:
[skin patent](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/9338379). [4] titanium, picture, voltage: [teachers'
note](https://edu.rsc.org/download?ac=13813), [picture by laser](https://doaj.org/article/4aaaa22ed70d45f1af791cce247526a8). [5] transmitted and
reflected, stack: [white paper behind](https://www.scientificamerican.com/blog/compound-eye/a-simple-backlighting-trick-for-microscope-photography/).
[6] preview light, then capture: [Stanford](https://graphics.stanford.edu/projects/portraitlighting). [7] torch, highlight, ball:
[H-RTI](https://www.crs4.it/vic/data/papers/cviu2017-hrti.pdf). [8] sparkle: [SparkleVision](https://arxiv.org/pdf/1412.7884). [9] splats, insect,
macro: [mounted butterflies](https://gamedev.net/news/4221-practical-high-fidelity-novel-view-synthesis-of-mounted-lepidoptera/). [10] UV, stack, insects: [Brecko
2016](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC4990233/). [11] humidity, colour: [Dynastes](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7803976/),
[Hoplia](https://www.nature.com/articles/srep19322). [12] anomaly, single image: [SSDnet](https://arxiv.org/pdf/2509.18354). [13] relighting, beetle:
[Met](https://www.metmuseum.org/en/perspectives/painted-with-beetles). [14] display senses light: [Nayar](https://www1.cs.columbia.edu/CAVE/projects/lsd/lsd.php).
[15] hologram kit: [prices](https://litiholo.com/blog/?p=789). [16] drawer, telephone: [cards and
drawers](https://esa.confex.com/esa/2014/webprogram/Paper86386.html). [17] pairwise taste: [PrefGen](https://arxiv.org/pdf/2304.00185.pdf), [poster
2026](https://cvpr.thecvf.com/virtual/2026/poster/38681). [18] cue, score: [cueing](https://www.oreilly.com/library/view/a-practical-guide/9780240811413/chapter-70.html).
[19] next best light: [Luxman](https://zenodo.org/record/4783029). [20] caustic: [EPFL](https://www.epfl.ch/labs/gcm/?p=46). [21] light-field display:
[maker](https://lookingglassfactory.com/shop). [22] imaginary beetles: [from public pictures](https://hackaday.com/2020/01/12/generating-beetles-from-public-domain-images).
[23] X-ray and colour: [X-Splat](https://arxiv.org/pdf/2610.23237), [a price](https://www.mcgill.ca/iqbi/equipmentnavigation/xraymicroscopy/xradia/fee-structure).
[24] sheet of light: [history](https://pmc.ncbi.nlm.nih.gov/articles/PMC3201139). [25] Fourier ptychography, large things: [arXiv
2008.00388](https://pdf.arxiv.org/pdf/2008.00388).
