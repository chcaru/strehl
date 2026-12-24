# Lens H: other situations

For the final author; read against the final text at 509dc0272 (`L` = its line). **In short:**

1. **The calls hold. Five hidden *ones* do not:** one capture, one ground, one surface at a place, one
   kind of person, one picture at a time. Of 33 situations 6 are served, 23 by half, 4 break (my count).
2. **Strehl already joins several captures** (tiles, lamps, exposures, repeats). The text never says so.
3. **Two statements are out of date:** main has a scale and a scale bar, and it can say which way is up.
4. **Black is a choice.** In the published dragonfly 41 % of the glass wings is exactly 0 (MEASURED).
5. **Nobody can say "nothing drawn here", and no call reads the history.** Each is one word.

## 1. What the text and the code say

| # | Finding | Label, and where |
| --- | --- | --- |
| F1 | `strehl session` takes several captures of one subject, in eight ways. `layers` gives a master for each lamp or polariser on one shared canvas, which L451 to 454 plan to build; `mosaic` joins tiles. Limits: experimental, only in a build with the feature `multi-stack`, on the processor. It refuses the haze switch, and none of its files names four-shot planes | VERIFIED, `docs/multi-stack.md`; `session-cmd.rs` 161. Not run |
| F2 | "A true scale bar" is wish 49, to come "from M1, M2", and the brief says that no record holds a scale. Main has both: micrometres a pixel for each subject, *measured* on a slide or *entered*, and a bar burnt into the export. Missing are a value on these stacks and a call that reads it | VERIFIED, `strehl-ui/src/catalog-subjects.rs` 89, `strehl-edit/src/scale-bar.rs` |
| F3 | "Which way is up? Nothing on main can say (VERIFIED)" (L193). Develop's Plate tool keeps quarter turns and an angle for each photograph, and one click on the head sets them. True is only that no *stack* carries it before that click. And "one word mends it for ever" is unsafe: masks and steps placed under the wrong turn would then point elsewhere | VERIFIED, `strehl-edit/src/plate.rs`; `qf-plate.md`. The last: DERIVED |
| F4 | Only `.arw` files and Strehl's own archive are read, and only an RGGB sensor. Two bodies have a measured noise model; for any other it is guessed. A spec for measuring another camera, by rig or by hand, exists and is not named | VERIFIED, `strehl-raw/src/lib.rs` 68, 697; `ARCHITECTURE.md` 1294; `2026-11-setup-page-spec.md` |
| F5 | The engine's black ground looks for the largest *dark, flat* region. On a white or lively ground it finds none, so the plain picture there is not the one the text means | VERIFIED, `strehl-cli/src/tone-subject.rs` 365. Not run |
| F6 | The restoration refuses a one-shot stack unless it is given its cutoffs. One-shot stacks come in S6, last in the list (L693), and no test before it holds one | VERIFIED, `ARCHITECTURE.md` 502 |
| F7 | No call reads the history. Yet L471 promises "so the next agent sees what was tried and refused" | VERIFIED, `words.md` |
| F8 | Numbers that belong to one lens, step and sensor: "within 4 planes" (L320), `placebo=24` (L109), blocks of 32 px (L105), an edge of 8 px (L184) | DERIVED |
| F9 | *Subject* stands 0 times in the main text, *animal* 41, *black* 23. The owner's Library says *subject* | MEASURED, a count |

**What held, against my guess.** The page's `skin` function did no harm on a butterfly or on glass wings
(seen at a tenth of full size). The butterfly's black marks lie three to five stops above its ground
(MEASURED, six places), so a cut by light spares them.

## 2. Two animals that are not beetles, from their masters

![Six places at full size](situations/not-beetles.jpg)

**The dragonfly: two wings of glass, one over the other.**
- **One address, two surfaces (1).** The veins of both wings cross at the same pixels. `lost` has *two*
  sharpest shots there, `winner` and `depth` hold one number, and a mask catches both wings.
- **The ground shows through (2, 3).** In the torn hole the ground reads 1.50 thousandths of white, the
  clear panes of the right wing 1.73 (MEASURED). Most of that pane's light is the ground's. Cut only
  what is *off* the animal, and the panes stay grey on black. Cut by light, and the wing goes: 41 % of
  it, in the published file. The outline must say *how much ground shows through*: round three's
  *matte*, since dropped.
- **Dust, scratch, scale and vein look alike,** hundreds of them. A list with a row a place (10 to 56 on
  the beetles) is the wrong form. Its person says first: dirt, or history? And **there is no up.**

**The butterfly: a picture without an outside.**
- **It fills 89 % of the frame and is cut on all four sides** (MEASURED), and was published so. To M1,
  four faults.
- **Every scale is a bright thing in a row (4).** A test tuned on lone glints, crumbs and strikes meets
  thousands of regular ones. `parts` would call the rows *grain*, and less grain is less wing (ARGUED).
- **Fur has no line for an edge (5).** Dragging the points of an outline (P3) is the wrong hand; a brush
  that says "hair here" is the right one. And `twin` has no other side: only half the animal is there.
- **Its name is a folder's word.** Animals of this look are often day-flying moths (UNVERIFIED, and not
  mine to say). A plate would have printed "butterfly". A name needs a *who said so*.

## 3. The matrix

**S** served, **H** by half, **B** breaks. Last column: the change in section 5. All ARGUED.

| # | Situation | | Its calls, and the sentence that does not fit | |
| --- | --- | --- | --- | --- |
| 1 | *Subject:* a white moth on white | B | `use('ground')`: "off the animal, exactly black" (L113). `p.dark_ends` finds black on black only. F5 | C2 |
| 2 | A hairy bee on moss, its ground wanted | H | `layer(S, use('ground'))` stands on the first page as a habit. "Leave this one" keeps its pollen | C2 |
| 3 | Transparent wings, one over the other | B | `lost`, `winner`, `depth`, `inside=`: one surface a place | C2, C3 |
| 4 | A flower that wilts during the stack | H | `placement` is one move a plane; a bend only through `planes=` (S3, S4) | C3 |
| 5 | A specimen in liquid, in amber, under glass | H | `fold(S, planes=range(...))` drops the reflection; a bubble before it needs a depth | C3 |
| 6 | A mineral with light inside | H | No outline, no up, no twin. Strehl has merged a garnet (README) | C5 |
| 7 | A coin: 12 planes, a mirror field | H | `placebo=24` cannot run. Its relief is the angle of the lamp: several lamps | C1, C4 |
| 8 | A tiny wasp at ten times | H | "Within 4 planes", 32 px. 300 planes take the slow door from 56 GB to about 130 (DERIVED) | C4 |
| 9 | A subject that fills the frame; a fossil in its rock | H | `p.once` measures "the whole animal": without an outline, what is that? | C5 |
| 10 | Something alive that moved | S | `fold(S, planes=[...])`; two masters and a mask | |
| 11 | *Set-up:* no rig, a hand on the focus ring | H | Uneven steps: a plane's number is no depth. `peek('new beetle')` never says who shoots | C4, C10 |
| 12 | A rail with no motor; a microscope objective | H | Moving the camera changes the view, and "rail capture is deferred" (`ARCHITECTURE.md`). No lens record: no colour fit, no stored cutoff | C9 |
| 13 | One shot a plane | H | F6 | C9 |
| 14 | Another maker's camera, or one without colours | B | F4: refused before the first call | C9 |
| 15 | No shots: an old master, a TIFF from elsewhere | H | `stack(name)` wants planes, yet all of section 8 would work | C8 |
| 16 | Tiles from a stage that moves sideways | H | F1. "A place is in the upright master": whose? | C1 |
| 17 | Flash | S | Light that changes from shot to shot is evened by default (`merge_cmd.rs` 290, VERIFIED) | C10 |
| 18 | Two lights; light from behind; a second aperture | H | `onto=S` for one pair, by hand (L452); `layers` does it for many | C1 |
| 19 | *Output:* a print a metre wide | H | 9,504 px are 241 to the inch (DERIVED). `develop(out=)` takes no size and no paper | C8 |
| 20 | HDR | S | As the text says: nobody has looked | |
| 21 | A scientific figure, lettered, with a bar | H | The bar exists (F2). Letters belong to the composition | C6, C12 |
| 22 | A stereo pair; a walk through focus | H | Two masters, or 150 single planes, in one tone: `develop` takes only `S` | C8 |
| 23 | Five hundred specimens in one night | H | Section 4 | C11 |
| 24 | Male and female side by side | H | `p.once` measures each alone, and evens the very difference that matters | C11, C12 |
| 25 | One specimen before cleaning and after | H | `onto=S`, `look(b, beside=S)`; no word for "the same subject, later" | C1 |
| 26 | *Person:* a taxonomist who allows no drawn pixel | H | "A mark stops nothing" (L529). Leaving them out takes a hand for each step | C6 |
| 27 | An artist who wants anything | S | Wishes 39 to 41 | |
| 28 | A beginner with no agent | H | M4 is eleventh of fifteen; till then `lost`, `renders` and the shelf have no button | C10 |
| 29 | A second agent takes over half-done work | B | F7 | C7 |
| 30 | Two agents on one photograph | H | `undo(S, author='agent')` (L476) takes back both | C7 |
| 31 | Two people sharing a shelf; a stranger's tool | S | Own folder first; two tools for one thing may both stand. Guard 5 | |
| 32 | A beetle's tool, tried on a moth | H | The card says which animal, and not which ground, shots, camera or scale | C5 |
| 33 | A rare animal whose place must stay secret | S | Guard 2 shows "pixels and words". Add: what the file says about itself | C6 |

## 4. The night of five hundred, and wishes nobody has had yet

At 5.65 s a four-shot plane (MEASURED, `docs/a7cr-status.md`) 150 planes for each of 500 take 118 hours.
In ten hours each gets 72 s, about 12 such planes: the camera forbids it before the design does. So that
night is one-shot and shallow, and F6 is its first wall. Then: 500 masters are 360 GB; at "about 25 GB"
for each photograph in work it would be 12.5 TB, and question 5's 80 GB hold three (all DERIVED). Nobody
answers 500 offers: the person wants *the eleven that went wrong*, on one sheet. **Wishes:**
- "How many scales has this wing lost, and where?" `use('things-tree')`, handed back as a count. Served.
- "Follow this hair from root to tip. How long is it?" A path of `(x, y, plane)` and a scale: C3, C12.
- "Where was the merge unsure?" `field(S, 'weights')`: how even they are, laid over the picture. S1.
- "As a bird sees it", or "let a visitor turn the lamp": one more pass, C1.
- "Make the scar the picture." Nothing to build: a page on the shelf that says *do not mend by habit*.

## 5. The exact changes

**C1. Several captures of one subject** (section 4; L451 to 454 shrink to two lines). *The one I would
fight for.* S4, "there already": "`strehl session`: aligned layers, an experimental mosaic". Its test:
"Two passes under two lamps lie on one canvas, and no hair is doubled at four times".
> A *pass* is one walk through focus. A *stack* is one pass, or several of one subject, as in
> `stack(['left', 'right'])`. `S.passes` lists them, and `fold(S, how='mosaic')` says how they become
> one: `repeat`, `hdr`, `layers` (a master for each lamp, on one canvas), `mosaic` and others. Strehl
> has these ways already, in an experimental build (`docs/multi-stack.md`) that refuses the haze switch
> and does not know four-shot planes. A place is in the joined master; `S.where(pass, u, v)` turns a
> place of one pass into it.

**C2. The ground is a choice.** L113, comment: "this person likes the ground exactly black". L269: "how
much of the ground each place hides". L399: "The ground you name; soft hairs and clear wings kept".
L440: `p.lost_ends`, "parts that melt into the ground, black on black or white on white". Section 8:
> `ground` takes the ground you name: `to='black'`, `'as shot'`, a colour, a picture. Black is this
> owner's taste, not a rule. The `outline` says for each place *how much of the ground is hidden*, from
> 0 to 1: a shell hides all of it, a hair some, a glass wing little. So a wing goes onto black, paper or
> moss without a grey film.

**C3. A place may have a depth, and it keeps its place** (section 4). L193: "**Which way is up?**
Develop's Plate tool keeps the turn, by one click on the head. Without it the first look says 'upright:
guessed'. A wing, a coin or a tile has no up: any will do." Then:
> `at=(x, y)` is enough on a shell. Where one thing lies before another, a wing over a wing, a petal
> over a petal, say which: `(x, y, 86)`, or `planes=range(60, 90)` for a mask. `lost` names every depth
> at which the place is sharp. *Strehl keeps each place in the file's own frame and shows it upright. So
> turning the picture moves no place, no mask and no step.*

**C4. Sizes that travel** (sections 7, 12).
> Say a size in what it means. `S.sharp_for` is the number of planes for which a point stays sharp,
> measured on the stack; `h.sharp` is the same in a rule. `placebo=True` picks a plane far enough off,
> and says so when the stack is too shallow for one. A tool's handle names its unit: planes, pixels,
> micrometres, stops, a share.

**C5. *Subject* in every definition, *animal* in the stories** (L166 to 175, L271, L386; `words.md` 45).
"**Without an outline the subject is the whole frame,** and the call says so." A card's rows get four
words that Strehl fills in: `ground`, `shots`, `camera`, `um_per_px`. A search then says "ran only on
dark shells".

**C6. A person's limit** (section 11, after "A mark stops nothing"). Guard 2 adds: "and what the file
says about itself: place, time, names".
> **You may set a limit,** for a photograph or for all. `only='toned'` allows everything up to toning
> and sharpening, and nothing moved, added or drawn: `keep(S, only='toned')`. It blocks no work. `offer`
> and `develop(out=)` then also give the version in which every step beyond it is off. A step that never
> declared itself counts as beyond. One recipe then serves the taxonomist and the wall.

**C7. Taking over** (section 10, `words.md`, P2). `history(S)`: "who did what and why, what was tried
and refused, what was asked and answered". And: "Each agent has its own name in it, so two can work on
one photograph and each undo only its own." P2's test: "From `history(S)` alone an agent names the last
three tries, and why they were dropped."

**C8. Any light through one Develop; a picture without shots** (sections 4, 8).
> `develop(what, like=S)` takes any light, a plane, a second view, a tile, through S's own settings and
> layers. So a stereo pair or a walk through focus keeps one tone. `size='1000 mm', paper='name.icc'`
> make a print. `stack('old.tiff')` opens a finished picture: the picture is open, stage and stack say
> why they are shut.

**C9. The first test is no beetle, and not four shots** (section 15). S1: "a second and a third subject,
**one of them no beetle, one with one shot a plane**". M1: "names the cut sides **and asks which are
meant**". P1: "equals the exported file, **also on a ground that is not black**". A new mark on a step:
*camera not measured*. M3, "there already": "the Setup page (`2026-11-setup-page-spec.md`), a spec for
other cameras, by rig or by hand".

**C10. By a rig, or by hand** (section 9, first paragraph).
> Every call here has two ways. With a rig, `peek` fires. Without one it prints a short list of shots,
> takes the folder you drop, and reads them the same. Lamp, polariser and stage are optional; a missing
> one is no error.

**C11. Many at once** (section 13).
> `run(S, keep='recipe')` keeps the recipe and the file, and lets windows and layers go. `offer(many,
> ask=)` is a sheet, a cell a subject, the doubtful first. A failure is a row, not a stop. `p.once(name,
> f, over=many)` measures one number for a series, so a pale one stays pale beside a dark one.

**C12. The scale** (section 4; wishes 49, 53): "`S.scale` is micrometres a pixel, and whether it was
*measured* or *typed*. Develop and Export draw the bar already." A label's fact is *measured* too, or
*said by* a name.

**To lift whole, at the end of section 14:**
> **What this design assumes.** A subject and a camera that hold still, and a light that keeps its
> place. It was tried on one rig, one sensor, three beetles on black, and one person's eye. The words do
> not depend on that; the numbers and the first tools do. Strehl reads one maker's files today; it
> guesses the noise of a camera it has not measured, and must say so. A place shows one surface, unless
> a depth is named. A subject without an outline is the whole frame. Black is a choice, up is a choice,
> and a cut edge may be meant. What was not captured cannot be known, only drawn. Where one of these
> fails, the call says which.

**To make room:** cut L331 to 334 (the figures stand in `evidence.md`); shorten L222 to 232.

## 6. Doubts

- **C1 may promise too much.** A session is not today's four-shot merge, and its mosaic is unfinished.
  At least take the noun *pass*.
- **`only=` is as honest as the marks are.** Paint declared as *toned* slips through.
- **Two animals, one framing each.** White on white, liquid, a coin and ten times are reasoning only.
- `h.sharp` for the "4" of L320 is a guess: nobody has compared the two at the pits.
