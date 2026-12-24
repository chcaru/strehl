# What only an agent makes possible

**Summary.** Two things were built on finished pictures, in plain Python, with one agent's eyes. **The
hunt:** 24 faults were hidden in a copy of a chosen picture. The agent found 8 at telephone size and 18
at full size. The hunt and a blind trial after it showed **five real faults that the picture's own
record does not list**: two by the merge, two by the outline, one by a cover. It is blind to one kind: a
patch a little too light, 0 of 3, then 0 of 6. **The animal taken apart:** one map of 48 parts with
their joints made a still, a film and a measured tray. Put back, the parts are the picture, bit for bit.
A small third: eleven pictures found inside one. **What the design lacks:** a look that covers *every*
pixel and says how blind it was. `at='grid'` samples places, and nobody had looked at the rest. The
change to fight for is one argument pair: `look(S, at='all', plant=24)`. 18 inventions are ranked below.
No search found any of the best five whole; for each, parts of it exist.

Pictures: [the hunt](invent-agent/hunt.jpg), [taken apart](invent-agent/taken-apart.jpg), [frames of the
film](invent-agent/film-frames.jpg), [laid out](invent-agent/laid-out.jpg), [eleven
rooms](invent-agent/eleven-rooms.jpg). Large ones and the film: `G:\strehl-work\tb4-invent-agent\`.

## 1. What was measured

**The hunt** (Cyphogastra, "C finished", 6444 x 8412). Eight kinds of fault, three strengths, places
drawn by chance, key not opened before the calls were written down.

| | Found | Calls | Label and file |
| --- | --- | --- | --- |
| Whole picture at 2,400 px | 8 of 24 | 8 | MEASURED, `found-phone.csv`, `key-hunt.json` |
| 30 frames at full size | 18 of 24 | 39 | MEASURED, `found-full.csv`, `code/score.py` |
| Second hunt: 12 weak or middle faults of the kinds missed, in a view with the slow light taken out | 0 of 12 | 2 | MEASURED, `key-hunt-2.json`, `code/plant2.py` |
| The same 12, asked of arithmetic: the picture's ratio to its master, 60 worst places | 1 of 12, at rank 54, perhaps by chance | 60 | MEASURED, `code/ratio.py` |

- Missed at full size: all three steps in light, even the strong one (1.4 times), and the weak false
  hue, weak repeated repair and weak crumb. The special view for the second hunt was made to help, and
  did not. It was looked at in two thirds of full size only, so it does not show that a plain look at
  full size would have failed too.
- 21 of the 39 calls were not planted. **Six were followed through three masters under harsh light and
  two under crossed light** (`trace.jpg`). Four are faults, two are the animal: a dark disc on a foot,
  and facets of an eye that end at a line. The other fifteen were not followed; most look like crumbs,
  flakes and scratches.

| Real fault, x, y in the finished file | Made by | How it is known |
| --- | --- | --- |
| Small flat square, 3485, 3300, about 40 px | the merge | in all three harsh masters; the crossed ones show grain there |
| Flat strip beside the seam, 3067, y 5800 to 6250 | the merge | wide in two masters, narrower under the haze switch; grain in the crossed ones |
| Bite out of the right front knee, 4480, 1815 | the outline | the master has skin there |
| Torn grey hem, x 1900 to 2100, y 4940 to 6000 | the outline | the master has a smooth haze there. The arithmetic's thirteen worst places lie along this edge |
| The seam jumps aside, 3160, 3610 | a cover | the master has a crumb beside a straight seam. Found in the blind trial below |

All five are VERIFIED by eye on those crops. All are small, and none shows on a telephone. None stands
in the picture's README or among the 24 faults of `evidence.md`; the square is kin to its "block edges
in pits".

**Can the agent tell a covered place from an untouched one?** 24 crops of 160 px, half of them covered,
mixed: 18 right (MEASURED, `blind.jpg`, `key-blind.json`; by guessing, 18 or more comes up in 2 of 100
trials; `calls-blind.txt`). Of the four it was sure of, three were right. So the covers are good and not
perfect, and the agent's eye can find the bad ones.

**Taken apart** (green scarab, "A2"). 48 outlines, typed by the agent from enlarged views. Put back: 0
values differ. In the still and in the tray no two parts overlap (MEASURED, `code/apart.py`,
`code/tray.py`). The same map gave lengths from joint to joint: right hind shin 10 % longer than its
twin, middle shin 9 % shorter, three joints of the hind foot within 4 % (`measures.json`). *A part that
leans measures short, so this is pose or animal, and nothing here can say which.*

**Where the demonstrations are weak.** *Hunt:* the finder wrote the hiding program, so it knew the eight
kinds. One picture, one finder. *Apart:* a strip of abdomen seen between the wing cases becomes a spear;
cut faces are flat where another part lay on top; joints 1 to 3 of the front foot are one piece; a green
sliver of wing case stays on the abdomen; the names are unchecked. *Tray:* the number of the right
middle shin stands close to the front one. *Rooms:* chosen by the one who offers them.

## 2. Eighteen inventions, ranked

"No match" means: not in the first page of the one search named, which is no proof. Searches are listed
in part 5.

| | What it is | What of Strehl makes it possible | Prior art | Real tonight | How it could fail |
| --- | --- | --- | --- | --- | --- |
| 1 | **The hunt that knows its own blindness.** Every pixel is seen at full size, with faults hidden among them. The answer has a miss rate for each kind | Layers whose place is known; a master to compare with | Planted targets test airport screeners [a]; models are trained on made faults [b]. No match for an agent that is tested so on the very picture it judges | Built | The planted faults are easier, or stranger, than the real ones |
| 2 | **The animal as a body.** One map of named parts with joints, from which film, tray, measures, labels, looks and merges are all made | Pure ground, every hair resolved, places that stay valid | Exploded views from pictures with the user's hand [c]; beetles cut into 5 or 9 parts by a network [d]; jointed puppets from sprites. No match for a jointed animal from one photograph used this way | Built | Parts that lie under others; outlines typed on a hairy animal |
| 3 | **The second light as a witness.** A flat patch in one light and grain in the other: the merge did it. Flat in both: the animal | Two captures of one animal, one placement | No match | Done by hand, six places | Fine glare vanishes in crossed light, and the grain with it |
| 4 | **The book of faults.** Each fault that was found and explained stays as a small window with its true answer. Every later rule, tool or engine is run over the book of all animals | Windows that fold again in seconds; a history with places | Golden crops and regression tests are common [e]. No match for a book that agents fill while they make pictures | The five above are its first page; the fold needs S1 | It fills with trifles, or everybody tunes to it |
| 5 | **Pictures inside the picture.** The agent walks the whole animal at full size and brings back rooms worth a wall | 54 to 61 million clean pixels of one animal | Finding a good crop is an old field [f]. No match at this scale | Built: eleven | They are pretty, and nobody wants them |
| 6 | **The witness shot.** The least capture that settles one question: four planes under the other light, and not a stack | The rig, and a window that says which planes matter | Automatic stacking rigs repeat a plan. No match for a shot chosen to decide between two causes | Can be written as an `ask` | The animal has moved since |
| 7 | **The library heals backwards.** A cure found on one animal is tried at night on every other, and only where the fault shows, with a picture for each | Recipes that run again; the shelf | Agents tune one tool to a data set [g]. No match for a photographer's library | Not before S2 | A hundred small changes that nobody asked for |
| 8 | **A sight card for each agent.** What it can and cannot see, by kind and size, kept from hunts. A blind kind goes to another finder | 1, repeated | Screeners are scored and sent back to training [a]. No match for agents in photography | One row: 24 faults | It goes stale with each new model |
| 9 | **Drawn or not? The agent judges itself blind,** and mends each cover it can point out | Every cover is a row with a mask | Detectors of made pictures exist in number. No match for an editor that tests its own covers | Built, 18 of 24 | It repairs what only it can see |
| 10 | **A merge for each part.** Eye, hair, mirror and pit each get the rule that won a blind trial there | 2, with `inside=` | One known series of insect portraits lights about 30 sections one by one [h]. No match in a merge | Two masters and a mask | Joins between parts |
| 11 | **Left against right.** Each part laid on its mirrored twin; what differs is dirt, damage, light or the animal | 2, and a seam | Unevenness of twins is measured in biology by landmarks (UNVERIFIED here) | Lengths only | A lean looks like a difference |
| 12 | **The sealed guess.** Before an offer the agent writes down which version will be chosen, and why. Its score says when its taste may be trusted | The file of choices | Models that guess one person's choice reach 59 to 74 % in two papers [i]. No match for a sealed guess in an editor | A line of text | Three choices are too few to score |
| 13 | **The film of a fault.** From the finished pit back through each step to the shot that had it, made from the history | Every step opens both ways | No search made: UNVERIFIED | By hand, one pit | Only a builder cares |
| 14 | **The census.** Every pit, spark and hair as a row: place, size, hue. Then "sort them", "hide all but the green ones", "set them as a sky" | Things a few pixels wide, all in focus | No match for pits of a wing case | A tool for bright scales is on the shelf | Dark things are not found |
| 15 | **The opponent.** A second agent must make the best case against the version on offer, in one crop | `offer`, full size | Critic loops are common in editing agents [j] | Two agents and a brief | It always finds something |
| 16 | **Words that carry their proof.** Each sentence on a plate names the place or the book that bears it; without one it falls off | One address for ever | No match for plates with sources | A list by hand | A true source for the wrong species |
| 17 | **Where nobody has looked.** The parts of the picture that no eye has seen at full size, as a grey map | `look` knows what it showed | Known for slides in pathology: a patent shades what was viewed [k]. Not new | Built for one hunt | Seen is not noticed |
| 18 | **The drawer.** All beetles of a library in one pose, laid out from their own parts | 2, on every animal | No search made: UNVERIFIED. The lens on synthetic work has posing | One tray | A turned part keeps its old light |

**Where this goes past round three and what the text has.** Round three's gallery made new pictures from
planes, and its `hunt` proposed places. Neither said what it had missed; the shelf's card for `hunt`
calls it "weak: strong faults in good places only". `plant` asks whether a *merge* would keep a hair.
Here the plant asks whether the *finder* would see it. `peek`, `ask`, the blind side of `look` and the
file of choices are in the final text; 6, 9 and 12 use them and add no call.

## 3. The best five against the seventeen calls

| | Gives it as written | Missing | A trial that can fail |
| --- | --- | --- | --- |
| 1 | `look(S, at='grid')` shows 700 places of many | `at='all'`, `plant=`, and a way to score | Another agent hides 24 faults of kinds that it does not name, in two animals. It fails if fewer than half of the middle ones are found, or if more than half of the followed calls are the animal |
| 2 | `field(S, 'claw', points)`, one mask at a time | Many at once, their order, and a parent for each | A fresh agent does the dragonfly. It fails if the parts put back are not the picture, or if over a tenth of the joints must be drawn again |
| 3 | `look([S, b], at=place)` after `field(b, 'placement', onto=S)` | Nothing but the sentence | Twenty flat places, ten put in by a faulty fold, judged with and without the second light. It fails if the witness does not raise the score |
| 4 | `stacks()`, `fold`, history | A mark that a step's place is a known fault | Run the refused contrast floor and `flake-rank` over the book. It fails if the harms that refused them do not show |
| 5 | `look`, `offer` | A frame for one file: `develop(S, frame=)` | The eleven rooms mixed with eleven frames cut by chance on lit skin, order hidden. It fails if the owner keeps as many of the second kind |

## 4. Exact changes for the final author

1. **Section 5**, new bullet after "`at='grid'` is the default" (4 lines):
   > - **`look(S, at='all', plant=24)` goes over every pixel at full size**, about thirty frames, with
   >   24 faults hidden in a copy. Hand your list to `sheet.score(calls)`: it says what you missed, by
   >   kind. In one trial an agent found 18 of 24, and four real faults that the picture's record did
   >   not list. It saw no step in light at all (MEASURED).
2. **Section 5**, after "*in neither* to a new shot." (2 lines):
   > **A second light is a witness.** Flat in one capture and grain in the other: the merge did it. Flat
   > in both: it may be the animal. Four of six suspects were faults (MEASURED, one animal).
3. **Section 4**, end of "A mask says where" (3 lines). *Not* `parts`: that word is a tool for light.
   > `body = field(S, 'body', {...})` takes many at once, each with the part it hangs on. The later lies
   > on top, and each lit pixel belongs to exactly one. Then `body['left claw']` is a mask, with its
   > joint and its length.
4. **Section 3**, "When you hand over", add: "Say how much of the picture you saw at full size, and what
   you missed in a hunt."
5. **Section 2**, "24 faults are still in the three pictures" becomes "24 known faults", and add: "A
   later hunt and a blind trial over one of them found five more." The shares by station are of the 24.
6. **Section 12**, after "How a tool comes to be used" (2 lines):
   > **A fault that was explained stays.** `keep(S, 'flat strip', fault=mask)` puts it in the book, and
   > a new rule or engine is run over the book of every animal before it goes up a rung.
7. **Section 8**, one line: "`develop(S, frame=(x, y, w, h))` writes a picture out of the picture."
8. **`words.md`**, row `look`: add `at='all'`, `plant=`, `.score(calls)`. Row `field`: a dict of parts.
   Row `keep`: `fault=mask`. Row `develop`: `frame=`. **`tool-card.md`**: the planter of `code/plant.py`
   joins `hunt`.
9. **Section 15**, P1, "done when", add: "A fresh agent hunts one finished picture and is told what it
   missed."

About 16 lines more. **To cut:** in section 5 the sentence on five places picked by hand can shrink to
"Five places picked by hand flattered; a grid did not"; in section 14 "A test pit held the bright rim
..." can go to `evidence.md`.

## 5. Searches and what they gave

One search each, first page, read as summaries and not as whole papers. So every "no match" is weak.

- [a] "threat image projection planted targets ...": [how realistic it
  is](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8952858/), [scoring a
  screener](https://doi.org/10.2495/SAFE050411). Nothing on agents. Also "vision language models needle
  in haystack ... reports own miss rate": nothing of the kind.
- [b] "vision language model detect image retouching artifacts ...": [a set of 27,000 blemished
  pictures](https://arxiv.org/pdf/2601.02046v3); [models that explain artefacts are
  weak](https://arxiv.org/pdf/2606.12671).
- [c] "automatic exploded view from a single photograph ...": [from pictures, by
  hand](https://grail.cs.washington.edu/projects/exview/pubs/wilmotli04exview.pdf), [from 3D
  models](https://grail.cs.washington.edu/projects/exview3D/exview3D-SIG08.pdf). By hand with a real
  animal: [a
  grasshopper](https://www.scientificamerican.com/blog/compound-eye/thrifty-thursday-grasshopper-disassembled/).
- [d] "beetle specimen image body part segmentation ...":
  [BeetleFlow](https://arxiv.org/html/2511.00255v2), [one labelled picture a
  species](https://arxiv.org/html/2501.06749v1). "single image puppet ... insect legs": [parts from
  sprites](https://ar5iv.labs.arxiv.org/html/2206.02015).
- [e] "camera image pipeline regression testing golden crops ...": [one pipeline's
  practice](https://arxiv.org/pdf/2104.07665).
- [f] "automatic discovery of aesthetic crops within gigapixel image ...": [crops by
  score](https://arxiv.org/pdf/1911.10492), [by a language model](https://arxiv.org/pdf/2605.12545).
- [g] "agent modifies source code of scientific imaging pipeline per dataset ...": [simple agents beat
  experts](https://arxiv.org/html/2512.06006v1). **So an agent that rewrites a pipeline for its data is
  not new.**
- [h] "each body section own light composite insect portrait ...":
  [Microsculpture](https://www.smithsonianmag.com/science-nature/eek-each-these-insect-portraits-made-from-more-than-8000-images-180959134/?no-ist).
- [i] "AI predicts which design variant a person will choose ...": [59 to 65
  %](https://arxiv.org/pdf/2405.07193), [74 %](https://arxiv.org/pdf/2603.29317). "personalized image
  aesthetics ...": [style from pairs of choices](https://cvpr.thecvf.com/virtual/2026/poster/38681).
- [j] "LLM agent photo retouching ...": [JarvisArt](https://arxiv.org/abs/2506.17612),
  [MonetGPT](https://arxiv.org/html/2505.06176v1), [PhotoArtAgent](https://arxiv.org/html/2505.23130v1).
  **An agent that retouches and criticises itself is not new.** "agent writes and saves reusable image
  editing tools ...": [a shelf that agents tidy, in 3D](https://arxiv.org/pdf/2612.10959).
- [k] "digital pathology ... coverage map ...": [the
  patent](https://patents.google.com/patent/US10878025).
- For 3 "focus stacking artifacts detection ... cross polarized reference", for 6 "vision agent directs
  photographer ... focus stacking", for 14 "count every puncture ... elytra", for 16 "automatic
  scientific plate generation ...": no match. "per-pixel provenance image editing ...": [regions can be
  declared](https://c2pa.org/wp-content/uploads/sites/33/2026/07/Use-of-Content-Credentials-to-Identify-Synthetic-and-Non-Synthetic-Content.pdf).

## 6. Doubts, and the one change

- One agent, one picture, one hunt. Another finder may do far better or worse. The number 18 is no
  figure for "agents".
- The planted kinds came from the finder's own idea of faults. The real five were a square, a strip, a
  bite, a hem and a jump: three of them were not among the kinds planted. A planter should grow its
  kinds from the book (4).
- A hunt costs thirty looks at full size. Before each version that is too much; before a hand-over it is
  not.
- A miss rate can lend false comfort. It speaks of planted faults only, so the line must read "of the
  hidden ones".
- Do the five faults matter? None shows on a telephone. On paper at full size the strip and the hem
  would (ARGUED).
- The body map could stay a tool on the shelf. It earns a place in `field` only if outlines, looks and
  merges use it.

**The one change to fight for: `look(S, at='all', plant=24)`.** The design trusts eyes at every turn:
"seeing was the work". Yet it offers places picked by hand or by a grid, and nothing says what was never
looked at, or what an eye cannot see. A chosen, finished picture held five faults that its record did
not list. One pass over it found four.
