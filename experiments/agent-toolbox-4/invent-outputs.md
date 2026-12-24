# Outputs: what a finished thing can be

**Summary.** Seventeen outputs are ranked below, and three were built on real masters in plain Python.
**The stack as lines:** every line is one position of the focus, filled with the photograph; stand back
and the lines are the photograph. **The light cut open:** 116 planes of one place sliced from the side,
so that each glint shows as the beam of light it is. **The picture that is answered with a finger:** one
file for a telephone holds two captured lights; a finger paints which light rules where, and the picture
gives back a short text that repaints the full-size file. The two plates of a fourth, a print whose
glints are real varnish, exist as pictures and not as a print. No search found any of the four whole;
for each, parts of it exist. **The change to fight for:** today an answer to `offer` is a name. Let it
also be a mask, painted by the person on the finished thing.

All of it is one agent's work on one day, unreviewed. Section numbers and calls are those of the final
text at 5a20b403d, which has `compose`. Pictures: [`invent-outputs/`](invent-outputs/), programs in
[`code/`](invent-outputs/code/). Large ones and the films: `G:\strehl-work\tb4-invent-outputs\`.

## 1. What was built

### The stack as lines

![Every line is one position of the focus, standing at its height](invent-outputs/stack-of-lines-standing.jpg)

*Also [flat, from above](invent-outputs/stack-of-lines.jpg), and a film: the planes arrive one by one
and the body turns ([frames](invent-outputs/stack-of-lines-frames.jpg)). On G: the film, 15 s, 5 MB, and
`stack-of-lines.svg`, 129 paths for a machine.*

The Cyphogastra. The depth file says which plane was the sharp one at each place. Wherever that number
is whole there is a line, so 129 of the 181 planes draw one line each, or several. The width of a line
carries the light of its place, and the finished picture ("C finished") shows inside it. Marks: *lines
computed, light from the finished picture (1.27 % drawn)*; in the standing view also *moved*.

| Check | Result |
| --- | --- |
| Seen small, is it still the photograph? | At 1/32 size the light agrees to 0.98 at the median place, correlation 0.97 (MEASURED, `still2.py`) |
| Are the lines the animal's, or noise? | The crossed capture is a second, separate stack. Its lines lie 0.39 planes away at the median, nine tenths within 1.5 (MEASURED, `chk.py`) |
| Can that check fail? | Yes: with the second map moved by 32, 64 and 128 px it reads 0.89, 1.62 and 2.88 (MEASURED, `chk2.py`) |
| How far did my smoothing move them? | 0.11 planes at the median on the body, 0.36 on the legs (MEASURED) |

**Weak:** the legs fall into bars, since one depth cell is 16 px and a leg is a few cells wide. The dark
walls under the leg joints are false: the smoothing bridges a step in depth. On flat skin a line wanders
with less than one plane of depth, so its small curls are not to be read as relief. The height of the
standing view was set by eye, since no scale was measured; the film's own caption does not say that it
is computed. The SVG opens in a browser (25 m of line on 300 mm); at the leg roots its lines run into
one, and no machine has cut it.

### The light cut open

![Above, the wing case in focus; below, its planes cut open along the line](invent-outputs/light-cut-open.jpg)

*On G: a film of 17 s, 5 MB, in which the line walks down the wing case and the beams change below it.*

The green scarab. A stacker throws the blurred planes away. Kept and sliced from the side, they show the
light itself: a glint is a beam that narrows, crosses at the skin and opens again. Marks: *captured
light, placed and toned; drawn: the line, the ticks and the words*. Source: the kept window of lane
`tb3-window`, copied once and only read.

- **The light is conserved** (MEASURED): over the 116 planes shown, the mean light of the whole window
  changes by 4.6 % in green. The beams spread; next to nothing is lost. One plane made 5 % too bright
  shows: 7.1 %.
- **The beams meet where the skin is sharp** (MEASURED, `chk3.py`): 161 glints cross 1 plane from where
  the texture round them is sharpest, half of them between -2 and 0. Against places taken by chance: 6,
  and -2 to 22.
- **It is an instrument too** (ARGUED). A veil over dark skin is seen here as the beam that causes it,
  with the glint it comes from. Some beams lean: that facet throws its light at one side of the lens.

**Weak:** the depth is drawn to fit the page, since the micrometres of a plane are unknown. Below the
crossing no light ever was: the lens followed the beam back into the animal. The left third is crowded.
One place of 2,000 px, one animal; the whole animal needs the slow door of section 6.

### The picture that is answered with a finger

![The page on a telephone's screen: as offered, painted, and its answer](invent-outputs/two-lights-page.jpg)

*`G:\strehl-work\tb4-invent-outputs\two-lights.html`: one file, 2.8 MB, needs no network.*

The owner wrote that "the mix looks best to me, mostly", and that hair and pits are lost in it. This
page opens at that mix. A ruler runs from harsh light to crossed light. A finger lays the chosen light
on hair, pit or mirror; two fingers enlarge; one button shows the mix as offered. **Answer** gives a
text such as `1.00 260: 2335,4350 2470,4377 ...`: the share of crossed light, the radius, and places in
the upright master.

- **The way back works** (MEASURED, `try2.py`): a scripted finger painted two strokes in a browser of
  telephone size. A Python reader rebuilt the page's mask from the text to 0.0005 on average and 0.014
  at worst, where the strokes had moved it by up to 0.77. `answer.py` then made the 6444 x 8412 file in
  13 s.
- **Weak:** nobody has touched it on a real telephone, and some telephones open such a file without
  running it (UNVERIFIED). It shows 2,400 px, so the finest hairs are judged small. It mixes two
  finished pictures and not two masters.

### Two plates for one print

![The body in ink, the shine in clear varnish](invent-outputs/two-plates.jpg)

Crossed light holds back most of the shine. Harsh light less crossed light is the shine alone. Print the
first in matt ink and the second in clear varnish, and the glints are no longer pictures of glints: they
flash when the sheet is turned. The matt yellow eyes are almost gone from the second plate. **Weak:**
that is partly by construction, since the ratio of the two exposures (0.39) was guessed from the least
shiny twentieth of the animal. Crossed light does not take all the metal's colour away. Varnish shines
white, and this beetle's shine is red, gold and green. No print was made.

## 2. The inventions, ranked

*No match*: the search in section 5 returned nothing whole. It never means that nobody has it.

| | What it is | What of Strehl makes it possible | Outside | Real tonight | How it could fail |
| --- | --- | --- | --- | --- | --- |
| 1 | **The picture answered with a finger.** The finished thing takes the person's paint and returns it as text that any step obeys | One address for ever; two lights of one animal | Proofing sites take scribbles and notes; editors take masks inside one program. No match for a picture that returns a mask [a] | Built | He would rather say it in words |
| 2 | **The light cut open** | Every plane, placed; short exposures, so that beams are not burnt | Slices from the side are daily work in microscopy, and papers draw the cones [b]. No match as a finished picture | Built | Seen once, understood, and never hung |
| 3 | **The stack as lines** | A depth file; tone and place exact | Medals were engraved by lines from relief in the 1830s; contour maps of specimens exist; swelling lines exist [c]. No match for lines that are the shots | Built | Legs; a hairy animal has no surface to draw |
| 4 | **Glints of varnish** | Two registered lights | Paintings are reproduced with printed gloss, measured by polarised light [d]. No match for a specimen | The plates | Gloss too coarse; white shine on coloured metal |
| 5 | **The edition that is the stack.** 129 numbered sheets of one beetle. On each a single line burns, its own plane; the rest is faint. Only all of them together are the animal | 3 | No match [e] | 3 has the lines; the sheets are a loop | Two neighbours look the same |
| 6 | **The hairline that is a sentence.** A plate's pointers and frame are, under a loupe, lines of type: the fact, its source, the whole recipe | The recipe as text; words with sources | Banknotes and certificates do it. No match on a plate [f] | A pen that sets type along a line | Type of 0.2 mm fills in, except on film or a fine press |
| 7 | **The animal at its own size.** The whole picture on film no larger than the beetle, looked at through a loupe, as the beetle was | 60 million clean pixels; a scale | Contact prints and microfilm. No match [g] | Pixels yes, scale no | Few places still write film so finely |
| 8 | **Glints lit from behind.** The body as a print; behind it a sheet that is black but for the glints; a lamp behind both | The shine alone (4), or the glint layer | Lit film with a second layer behind is a trade [h]. No match for glints alone | The second plate | The body turns grey when the lamp is on |
| 9 | **The day in the picture.** One picture for a wall screen: harsh light at noon, crossed light at night, every state between them captured or mixed | Two lights | The file type exists and is popular; its scenes are landscapes [i] | The two ends | A trick after a week |
| 10 | **The body from its planes.** The lines of 3 cut from thin sheets or set as points in a block of glass, each at its height | 3, and micrometres a plane | Portraits in glass and stacked sheets are sold. No match from a focus stack [j] | The SVG | Without the true height it is a wrong animal |
| 11 | **The caption that can be proved wrong.** The page carries the pixels its figures come from, and counts again when opened. A figure that no longer holds is struck out | Records for each fact | Figures that carry their data exist. No match that measures again [k] | One figure's worth of script | Few will care, outside a museum |
| 12 | **The touch that opens the beam.** 2 for a whole animal: touch a glint, see its beam | The slow door | As 2 | One place | Gigabytes; needs small copies of all planes |
| 13 | **Streets on the picture.** A thin frame of letters and numbers, as on a town map, so that a person says "K14 is flat" by voice or message | One address | Old, from maps. Nothing new but the use: UNVERIFIED | A few lines of `compose` | He finds the frame ugly; so it is a switch |
| 14 | **The stack as its own edge.** A strip along the print, one tick for each plane, its colour the plane's own, its length what that plane gave | `winner` for the whole picture | Films as strips of colour are known (UNVERIFIED) | Needs S1 | Decoration |
| 15 | **The sheet for fingertips.** 3 with every fifth line raised, for somebody who cannot see | 3 | Raised maps are standard; no match for insects [l] | The SVG, thinned | Only a blind reader can judge it |
| 16 | **The quilt.** Several versions on one page; the finger takes the head from one, the wings from another | 1, `offer` | Known inside editors | 1 with more pictures | Seams of taste |
| 17 | **The print and its answer.** A mark of light pencil on a paper print, photographed with a telephone, becomes the same strokes as 1 | One address, and finding the print in the photograph | Paper forms are read so (UNVERIFIED) | Not tried | Paper shine, a bent sheet |

**Already there.** The final text has labelled plates, details at the side, the separation, glints as a
star chart, films by moving numbers, HDR. Round three built a dive into the beetle, a turn, a focus
pull, a drawer at one scale, a sheet on paper, and named lenticular cards and stereo pairs. Refocusing
and relighting by the viewer are known from research, and are lens J's ground.

## 3. The best five and the design

Numbers of steps are those of section 15. *As written* means at 5a20b403d.

| | As written | Missing, in the fewest words | A trial that can fail |
| --- | --- | --- | --- |
| 1 | `offer(S, [a, b], ask=...)`, `layer(S, b, inside=mask)` | An argument, `paint=True`; the answer has `.mask` | The owner paints hair and pits on his own telephone. It fails if the page does not open there, if the full-size file differs from what he painted by more than 2 of 255, or if he prefers the mix he was sent |
| 2 | `w.planes[:, y]` gives the array | An argument of `look`: `along=` two points | A point is planted at plane 114. It fails if the beams cross more than 2 planes off, or if the mean light of the planes differs by more than a twentieth and nobody can say why |
| 3 | `field(S, 'depth')`, `compose` with a pen, `develop(c, out='plate.pdf')` | Nothing for the plate. For machines, `.svg` beside `.pdf`. For legs, a depth finer than 16 px | Two captures of one animal. It fails if their lines lie more than one plane apart at the median, or if a leg still falls into bars |
| 4 | `field(b, 'placement', onto=S)`; two pictures | `develop(c, out='print.pdf', plates={'varnish': shine})`: a further plate with a name, and the exposure of each capture in `.made_by` | One sheet of A5 from a print shop, turned at a window. It fails if the glints flash together as one film, or lie more than 0.2 mm off their places |
| 5 | `compose` in a loop over planes, `develop(c, out=...)` | Nothing | Prints 60, 61 and 90 side by side. It fails if a visitor cannot put them in order |

## 4. Exact changes for the final author

1. **Section 10, "Yours to take back",** and one line in `words.md` at `offer`. Add:

   > **You can answer with a finger.** `offer(S, ['harsh', 'crossed'], paint=True)` makes one file for a
   > telephone. It opens at the version offered. You choose a version on a ruler and lay it where you
   > want it. The answer is a short text, or, at the PC, the step itself: `layer(S, 'crossed',
   > inside=answer.mask)`, with *you* as its author. *Tried on the Cyphogastra's two lights: the text
   > gave the mask back to 0.014 at worst (MEASURED); not yet on a telephone.*

2. **Section 5, in the list under `look`.** Add:

   > **`along=` cuts the planes open.** `look(w.planes, along=[(x0, y0), (x1, y1)])` shows one line of
   > the picture with every plane under it. A glint is a beam that crosses where it is sharp; a veil is
   > a beam from somewhere else.

3. **`compositions.md`, "How it leaves",** two rows:

   > | lines for a machine, `.svg` | written once, 129 planes as paths; nothing cut |
   > | a further plate for a print shop, `plates={'varnish': shine}` | the plate exists as a picture; no print was made |

4. **P1, "done when":** add "An answer painted on a telephone comes back as a mask at the right place."
5. **Section 14, "Not known":** add "Micrometres a plane. Without it a standing view, a section, a cut
   and a glass block all have a height set by eye. One slide at five focus positions gives it." (Round
   three asked for this.)
6. **To make room:** in section 8, "Ten drawings that are neither took a few lines each" stands again in
   `compositions.md`.

## 5. Searches

Mostly one search each, read as summaries and not in full: so *no match* is weak evidence.

| | Words, shortened | Nearest thing returned |
| --- | --- | --- |
| a | proofing tool, paint, blend two exposures, mask back; brush strokes as text to an agent | [Galerly](https://galerly.com/online-photo-proofing), drawing on a picture; [PromptPaint](https://arxiv.org/pdf/2308.05184) |
| b | focus stack, side slice, cones, art; beetle cuticle side section | [Slice spectrum of a focal stack](https://arxiv.org/pdf/2101.09420); [side views of *Chrysina*](https://www.researchgate.net/publication/310381452_Multiwavelength_micromirrors_in_the_cuticle_of_scarab_beetle_Chrysina_gloriosa) |
| c | engraving, lines from depth of a focus stack; medal engraving machine; contour print of an insect | [Collas and the anaglyptograph](https://hartstamps.blogspot.com/2020/04/the-history-of-anaglyptograph.html); [swelling lines in a browser](https://oguzhanatalay.com/writing/engraving_images_live_in_the_browser/); [contour maps from focus stacks](https://www.researchgate.net/publication/269630893_Focus_stacking_Comparing_commercial_top-end_set-ups_with_a_semi-automatic_low_budget_approach_A_possible_solution_for_mass_digitization_of_type_specimens) |
| d | varnish layer from polarised separation; the same for insects | [Gloss, colour and topography of a painting](https://arxiv.org/pdf/1910.10836) |
| e | limited edition, each print another focus slice | nothing near |
| f | microprint in hairlines, art print, provenance | [Microtext on banknotes](https://www.euronotesouvenir.com/page/microtext) |
| g | life size on film, loupe, insect | [Contact print](https://en.wikipedia.org/wiki/Contact_print) |
| h | two-layer lit transparency, highlights only | [Lit film, printed twice](https://www.bigacrylic.com/backlit-duratrans-prints/) |
| i | wallpaper by time of day, one object, other light | [Pictures that follow the sun](https://reactivewallpaper.com/blog/dynamic-wallpaper-mac/) |
| j | laser in glass, or printed sheets, from a focus stack | [Multilayer models](https://studios.disneyresearch.com/wp-content/uploads/2019/03/Computing-and-Fabricating-Multilayer-Models-1.pdf) |
| k | figure that recomputes its own measures | [ReproFig](https://github.com/Jay2owe/ReproFig) |
| l | raised contour lines, insect, blind visitors | [Swell paper](https://tactilelibrary.com/) |

For a slider between crossed and open polarisers: only [microscope
tutorials](https://micro.magnet.fsu.edu/primer/virtual/polarizing/index.html).

## 6. Doubts

- Beauty here is one agent's word. The owner has seen none of it.
- 2 and 3 suit hard, shining animals; a moth would give wool. 3 leans on a depth file that was made for
  a guide and not for drawing. Its rims are poor.
- 1 is for taste. An agent could use it to hand back work that it should do itself.
- Paint on a mix of two captures hides that no lamp ever gave that light. Its line must say *mixed*.
- The cut is only as true as the placement in the kept window, which a prototype filled.
