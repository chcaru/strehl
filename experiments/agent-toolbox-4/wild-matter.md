# Matter: colour as a measurement

**Summary.** The glints on the dragonfly's wings were read as thickness. A lamp mirrored in a thin film shows
a colour that turns as the film thickens, so the capture's own colour gives nanometres. In five cells of one
furrow the film is 166 nm in the middle and 188 nm beside the veins, or 332 and 373: **one picture in three
colours cannot say which, so every line on the map carries both numbers.** A third reading is ruled out. A made
film of known thickness came back to 8 or 15 nm in nine places of ten. **The great blue sheet that started this
idea is refused:** its colour ignores the cells, and is probably the light's and not the wing's (ARGUED). The
map speaks for 1.9 % of the wings and is silent on the rest. The smaller piece is a print file whose glints are silver under coloured
ink, with a simulated film of the sheet turned; no print was made. **The change to fight for:** a field may be a
measurement, with a unit, its other possible readings, and a mask of where it is silent.

One agent, one day, unreviewed. Sections and calls are those of the final text at 5574f4e9d. Programs and all
figures: [`code/`](wild-matter/code/), [`checks.txt`](wild-matter/checks.txt). Large files:
`G:\strehl-work\tb4-wild-matter\out\`.

## 1. Heights of a film

![One furrow of the right wing with lines of equal thickness](wild-matter/film-heights.jpg)

*Marks: photograph captured, toned, the ground's light taken off; lines, numbers and chart computed and drawn.*

**The physics.** Light from the front and the back of a film adds or cancels by colour. As the film thickens the
colour runs round white: gold, red, violet, blue, pale green, and round again, paler each time (Newton's series).
The *hue* says where on the turn a place is. It does not say which turn. White light laid over a film can only make
its colour paler. So a colour that is too pure for a turn rules that turn out, and a pale one rules out nothing.

**What the program knows.** The curves of a sister camera, measured by others and free to use (the owner's
model is not in that set). A halogen lamp as a glowing body at 2,940 K: its heat was set by the capture's own
white balance and fits it to 4 % (MEASURED). The index of butterfly chitin, about 1.55. No number was fitted to the wing.

| Test | Result |
| --- | --- |
| **Known answer.** A made film through *another* camera's curves and lamp heat, tilted 25 degrees, a quarter white light over it, with noise | 155 to 250 nm: median 6 nm too thin, nine in ten within 8. 320 to 430 nm: 11 too thin, nine in ten within 14 (MEASURED, `known.py`, [picture](wild-matter/known-film.jpg)) |
| Can the program tell the turn by itself? | In part. It never ruled out a true turn one or two, and ruled out a true turn three in 4 % of the pixels. A true turn-one film lost its turn two only when no white lay over it, in 73 % of the pixels (MEASURED, `known.py`) |
| Three cameras, lamps of 2,700 to 3,200 K, tilt to 45 degrees | the reading is 0 to 13 % too thin, nearly all of it tilt (MEASURED) |
| **Does it follow the wing?** Thickness against distance from the nearest vein, five cells | rank correlation -0.68. With the typed veins moved by 50 px it turns to +0.33 (MEASURED, `cells.py`) |
| Is it the merge's colour? | No. Three single RAW shots of the furrow give the master's reading to 0.2 nm at the median, nine places in ten within 5 (MEASURED, `same.py`) |
| Which turns are out, on the glints of both wings | 0.1 % of the pixels are too pure for turn one, 0.1 % for turn two, 52 % for turn three (MEASURED, `plate_wing.py`) |
| A membrane of 2.3 micrometres, as published for some dragonflies | would look white: purity 0.02 at most, against 0.16 at the median in the five cells (MEASURED, the first on a made one) |

![Both wings: tint where a glint shows a thickness, hatching where colour is refused](wild-matter/wing-map.jpg)

- **The two wings agree.** Beside the dull cell near the tip the right wing reads 231 or 395 nm and the left 223 or 390
  (MEASURED). On both it is the thickest place, and both thin out towards the hind edge.
- **Tilt does not fake the lines** (ARGUED). A mirror glint of one small lamp fixes the angle: all its glints
  have the same one. With two lamps, or a broad one, that is weaker.

**The blue sheet is refused, on four grounds.**

1. In one unmerged short shot its bright strip reads 392 to 404 nm over about ten cells while its light changes
   eightfold. The five cells above span 325 to 379 in the same reading (MEASURED, `sheetcells.py`).
2. Its lower edge runs as one smooth curve over furrows, cells and veins.
3. Its blue is too pure for turn one (91 % of the pixels), and half of the gold beside it too pure for
   turn two (47 %). So no smooth film gives both (MEASURED, `rainbow.py`).
4. The dust-fine grains on dark skin carry the same rainbow at the same line (by eye).

What it is instead is open. The flakes are not brighter above the line than below it (MEASURED, `flakes.py`),
which speaks against a plain edge of the lamp's beam. **One test settles it:** tip
the wing by ten degrees and take one frame. If the line stays on the same cells it is the wing's, and I was wrong.

**What the map cannot say.** (a) Whether the film is the whole membrane or a layer in it. Published membranes
of dragonflies are about 2.3 micrometres (s1), one thick layer with wax on both sides (s2). That is ten times my
numbers. A thin skin, a gap of air or a very thin wing would all fit. (b) Nanometres of
anything but chitin: what is measured is the detour of the light, about 3.1 times the number. (c) A film that
lies *on* something denser: then every reading moves by a quarter wave. (d) Places without a glint. (e) What the
polarisers did: whether they were on is in no record. (f) No scale, so no slope.

**Weak to look at.** The contours break at scratches and at the edge of each glint. Small rings round flakes and
in the top cell are noise. The veins were typed by hand. The whole map is a scatter of patches and not a landscape.

**Known before.** The colours of small wasps' and flies' wings were read as thickness against Newton's scale by
Shevtsova and others in 2011 (s3); thickness across a dragonfly's wing was measured by spectral camera
in 2018 (s1). Reading a film from three colours, with its doubt about the order, is routine in the study of
lubricants (s4). Not found in the searches of section 6: contours on a finished focus stack, a second reading
printed on every line, or a refusal.

## 2. Print the mirror with a mirror

![Six moments of the sheet turned: simulated](wild-matter/tilt-frames.jpg)

*`out\mirror-print-A4.pdf` (6 MB), `out\plate-foil-600ppi.png`, `out\tilt.mp4`. Marks: computed from two captures;
the film is simulated; nothing was printed.*

Lens I made a body plate and a plate of clear varnish, and named its fault: varnish shines white, and this beetle
shines red, gold and green. Here silver goes down **first** and transparent ink over it. The metal gives the flash
and the ink gives its colour. In the PDF the silver is a spot colour of its own, `SILVER_FOIL`, set to overprint.

- Metal lies on 8.6 % of the animal: the glints alone, from lens J's mirror light (MEASURED, `foil.py`).
- Foil is there or not there. So its shades are dots, none under 0.17 mm. A ladder of nine
  tones came through that screen exact to 0.001 (MEASURED). Printers' guides ask for 0.18 to 0.3 mm: ask first.
- Read back out of the PDF, the silver plate is the same bit for bit. The page opens in one PDF reader (MEASURED).
- The glint's colour is spread past the metal. With the plate 0.3 mm off, 0.1 % of the metal lies bare; at 0.7 mm,
  6 % (MEASURED).

**Weak.** Flat metal is one mirror: the glints flash in a broad band and not each at its own angle, as on the
animal. The matte plate still shows the rainbow, since crossed light does not take all of the metal away. Off the flash
the glints are duller than in a common print. How inks look on metal was guessed; a model exists (s5).

**Known before.** Colour pictures with metal patterns in them, and how to part the inks: Hersch, Collaud and Emmel,
2003 (s5). Not found in one search: the metal's place taken from a measured mirror light.

## 3. Ten that go further

| | Invention | What must be true | Outside |
| --- | --- | --- | --- |
| 1 | **The wing printed as a film.** A plate of titanium whose oxide is as thick, place by place, as the map says. It has no ink: its colour is made as the wing's is | A laser or a bath that sets oxide to 10 nm; a new table, since oxide on metal turns otherwise | Colour by oxide is an old craft; from a measured animal: no match, one search |
| 2 | **A second lamp angle settles the turn.** One frame with the lamp 60 degrees further round, the wing tipped to catch it | From 10 to 40 degrees of incidence a film of 165 nm falls to a reading of 150, one of 331 to 132 (DERIVED, `turnwing.py`). At 180 or 364 it settles nothing. Tipping the wing alone changes no angle | Several angles are routine in the laboratory |
| 3 | **Shape from iridescence.** On a jewel beetle hue shifts with angle, so hue is each facet's tilt | One even stack of layers; a second lamp to part tilt from layer | The shift is well measured (s6); turned into relief: not found |
| 4 | **The wing as a colour chart.** The outline of all its glints in colour is a known spiral, so the wing calibrates lamp and camera | Enough pure glints | UNVERIFIED |
| 5 | **Silver that knows the beetle's shape.** The foil is pressed with fine ridges that lean as the skin leans, so light runs over the body as the sheet turns | A die; relief better than today's depth file | Foil with leaning facets is patented (EP3814129, extract read); flakes set by magnets, 2017 |
| 6 | **A film on the film.** The wing swells by one nanometre a frame and the colours run | Only the map; marked *computed* | UNVERIFIED |
| 7 | **The wing weighed by its light.** Thickness times area times density | Scale, the turn, and a glint in every cell | UNVERIFIED |
| 8 | **The brown measured.** The wing on white and on black: what is lost is pigment, as a map | Two grounds, one pose | Done for damselflies with spectra (s7) |
| 9 | **The wing played.** Each cell is a drum: size and thickness give its note | A guess at tension; honest only as music | UNVERIFIED |
| 10 | **A lamp that walks.** Twenty short frames, the lamp moved between them: the glint sweeps every cell and the map loses its holes | A small lamp on a moving arm; the wing still | UNVERIFIED |

The first real step is number 10, with a wide enough walk to hold number 2: it could turn 1.9 % and two readings
into most of the wing and one (ARGUED).

## 4. What the design needs

No new call. In order of worth:

1. **Section 6, after the table:** "**A field may be a measurement.** `film = field(S, 'film', nm, unit='nm', mask=lit,
   other=nm2)`: the mask says where it speaks, and `other=` is a second reading that the same light allows. What draws
   it, prints both. Outside the mask it is silent, and nothing fills it in." Today a field is an array with no
   unit, so a plate can print a number that nobody measured there.
2. **Section 6, a row after `shine`, `matte`:** "| `film` | how thick a thin clear film is, where a glint shows its colour |
   the turn, once a second lamp angle has settled it | the shelf | the shelf |". Its harm, on the card: "It believes any
   coloured light. Look first whether the colour follows the animal."
3. **`compositions.md`, "The pen":** "`g.contours(film, every=10)` draws lines of equal value, each with its number,
   broken where the field is silent."
4. **`compositions.md`, "How it leaves",** in the row on two plates: "`plates={'silver': shine}, under=True`: metal goes
   down first and the ink over it colours it. *A PDF with a silver plate was written; nothing printed.*"
5. **Section 9, among the examples of `ask`:** "`ask('the wing tipped ten degrees; then the lamp sixty degrees
   round', buys='is the blue the wing or the lamp; which of two thicknesses is true')`".
6. **Section 14, "Not known":** "Which filters stood before lamp and lens. No capture records it."

## 5. Doubts

- The camera's own curves were not measured. Three sister models agree within half a nanometre in
  the five cells (MEASURED, `same.py`). That is no proof for a fourth.
- The black ground's light was taken off by the trial agent's smooth field. At the top one wing lies on the
  other; that part is left out.
- Purity could be raised by a true stack of layers, such as some damselflies have. Then no reading here holds.
- I expected the film to be thicker by the veins, since the picture looked so. The moved veins are the guard against me.
- The owner may find two numbers on every line fussy. They are the honest part.

## 6. Searches

One search each, read as extracts unless said. s1 dragonfly wing thickness, spectral camera:
[Brydegaard and others 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC6010746) (sentences on thickness read in the text).
s2 [Hooper and others 2006, *Aeshna cyanea*](https://ore.exeter.ac.uk/repository/handle/10036/47263) (abstract).
s3 [wing interference patterns](https://pmc.ncbi.nlm.nih.gov/articles/PMC3021046).
s4 [film thickness from colour, order doubt](https://link.springer.com/article/10.1007/s11249-024-01890-0).
s5 [metallic ink in colour pictures](https://infoscience.epfl.ch/record/99897).
s6 [jewel beetle, polarised iridescence](https://pmc.ncbi.nlm.nih.gov/articles/PMC3049007).
s7 [damselfly wing pigment](https://pmc.ncbi.nlm.nih.gov/articles/PMC3502265). Chitin's index: Leertouwer and others 2011, as cited in s1.
Camera curves: [rawtoaces-data](https://github.com/AcademySoftwareFoundation/rawtoaces-data), Apache-2.0, data only.
