# Review of agent toolbox 4 by a cold reader

Read once: the final design, its five side files, `AGENTS.md`. Line numbers are those of
`docs/proposals/2026-12-agent-toolbox-4.md` at 1b35b42c7; `W`, `E`, `T`, `X` are its side files `words`,
`evidence`, `tool-card`, `wishes`. Nothing was rendered, built or timed.

## Verdict: FIT AFTER THE CHANGES LISTED

The idea was clear after one reading, and section 3 made me want to begin. I could begin to *look* and
to *try*. I could not *finish* either session. Both stopped at the same small, ordinary things: how to
mark a part of the animal, how to go back to a kept version, how to get a file out. No new idea is
needed, only a few lines.

## Session (a): the claw that is crisp in one frame and soft in the stack

*Told*: the text says how. *Guess*: I had to supply something. *No*: I found no way. The place is a real
one, the right middle claw of the Cyphogastra, which I found on its master. The fault is assumed.

| # | What I would type | What I expect back | |
| --- | --- | --- | --- |
| 1 | `S = stack('cyphogastra')`, `renders(S)` | the renders, and whether one of them has the claw sharp | Told. Guess: the name (`stacks()` stands only in W 34) |
| 2 | `look(S, at='whole')`, `look(S, at=(5950, 5600), stops=3)` | the claw, soft | Told. Guess: how to get `x, y`. I multiplied by hand; no grid or cursor is mentioned |
| 3 | `w = window(S, at=(5950, 5600), size=800)` | the place, after one whole render | Told, cost too |
| 4 | the crisp *frame* is a file: which *plane* is it? | a plane's number | **No.** Shots a plane, guide frames, counting from 0 or 1: nothing |
| 5 | `look(w.planes, at=w.at, over=fold(w).winner)` | all planes, the winner marked | Guess, from X 17. Line 108 warns against sheets of small pictures |
| 6 | `look([w.shots, w.planes[86], fold(w)], at=w.at, stops=3)` | crisp shot, soft plane: the placement. Crisp plane, soft fold: the merge | Told for planes (89). Guess: that shots and planes together part these two causes |
| 7 | `w.why(5950, 5600)` | the step that lost it | Told, and honestly called a goal |
| 8 | `fold(w, planes=[86])`, `fold(w, planes=range(83, 91))`, `fold(w, without='clamp')` | which step does it | Told. Guess: the names that `without=` takes; only `'clamp'` is ever shown |
| 9 | `look([field(S, 'merged'), field(S, 'master')], at=w.at)` | whether it is lost after the merge | Guess. Pieced together from 187, 237 and 238; a window cannot show it |
| 10 | if the plane is misplaced: `field(S, 'placement', mine)` | a new placement | Guess: what the array holds. The text file is "64-bit patterns" (W 43) |
| 11 | `claw = ?` | a mask of the claw | **No.** Every `inside=` needs a mask; none is ever made (finding 1) |
| 12 | `fold(S, planes=range(83, 91), inside=claw)` | a new master, a line in the recipe | Told (X 33) |
| 13 | or a rule that votes for those planes | the same, softer | Told, and **not today**: the best master carries the haze rule, and the two exclude each other (291) |
| 14 | `look(new, beside=old)` | what else moved | Told, and the best check in the text |
| 15 | `ask('planes 83 to 90 again, at half the step', to='rig', test='the claw at four times', ...)` | a yes, or new shots | Told. **No:** how new shots join a stack (444 says that they do) |
| 16 | `keep(S, 'claw')`, `offer([old, new], ask='Is the claw right?')` | an answer | Told |

**What I would hand over:** the claw before and after at full size, the whole beside the old one, one
sentence on the cause, "nothing drawn, planes 83 to 90 in the claw only", and the request for a finer
pass while the animal stands. Lines 113 and 401 told me that well.

**Tonight** I could do only step 2. No line says where a stack, a master or a `strehl` lies, how a shot
is laid on the master, or how the depth brush (the one mend there is, X 36) is reached.

## Session (b): the green scarab, gold net, black ground, three versions

| # | What I would type | What I expect back | |
| --- | --- | --- | --- |
| 1 | `S = stack('green-scarab')`, `renders(S)` | the best of its masters | Told, with a good reason (193). Four really lay in the folder, told apart by a README |
| 2 | `look(S, at='whole')`, and write down what it does well | the plain picture | Told, and I would have skipped it |
| 3 | `shelf('black lacquer, living mirrors')`, `use('look-b-deep')` | another agent's look | Guess: what `use` does with a *page*. I would read it. Section 3 never mentions a look |
| 4 | `bar = develop(S)` | the picture to beat | Guess. `bar` is used in 100 and 177 and made nowhere; 344 says `'bar.json'`, but not whose |
| 5 | the look's settings on this animal | much too dark, probably | Told as a warning: 67, and 49 to 53, where captured light won |
| 6 | the ground black | even black, soft hairs kept | **No.** Not one sentence (finding 3). Guess: a layer of nothing outside an outline |
| 7 | `parts = use('parts')`; a layer that rolls the level off and keeps `shapes` | gold with relief | Guess: 328 calls `parts` without `use`. The warning of the 868 pits (110) steered me well |
| 8 | `look([S, net], at=[(3000, 3700), 'whole'])` | the same code, near and far | Told. The best line in the text |
| 9 | `layer(S, net, name='net', inside=wing_cases, handles={'relief': 1.2})` | a row in Develop | Told. **No:** how `net` reads its handle; the example at 327 never does |
| 10 | `keep(S, 'net')`, then the second version *from the bar* | two kept states | **No.** Nothing goes back to a kept version. Guess: `undo(S, since=...)`, which goes back only |
| 11 | `offer([bar, a, b, c], ask='Which would you keep?')` | an answer | Told. Guess: that it takes the names of kept versions. Lines 26 and 113 count the plain one differently |
| 12 | the chosen picture as a file | a TIFF or a JPEG | **No.** No call writes one |
| 13 | `put(net, 'gold that goes flat when it is lifted')` | on my shelf | Told |

**Tonight:** steps 1 and 2 by hand. `strehl develop` I could not try: no `strehl` is on the PATH, the
installed one is not mine to use, and the text does not say which program to take.

## What I tried of "what to type tonight" (MEASURED, own copies, busy PC)

| Line | Result |
| --- | --- |
| 123, the master | Works. Three masters: 6336 rows, 9504 columns; `np.rot90` stands them upright; values from -4.2 to 30.9 |
| 124, the depth file | Opens; two pages of 396 x 594. **It does not say what the second page is.** From its picture: how sure the depth is, 0 to 50, bright on the animal and dark on the ground (DERIVED, one animal). It lies on its side too |
| 126, `see.py`, `whole` | Works on two finished JPEGs |
| 126, `see.py`, `crop` with its own place, on a 2400 px JPEG | **A black square, and exit code 0.** The place is clamped into the corner without a word. The record's finished pictures are 2400 px, so a fresh agent meets this first |
| 127, `look.py` | Works at once, 1.6 s. The text does not say to stand the master up before it is saved; saved as it lies, every address is wrong |
| 125, 128, 129, 131 | Not tried: no program named, or not allowed here |

## Findings, the worst first

1. **No call makes a mask of a part, and seven calls or arguments need one** (VERIFIED: `inside=`,
   `over=`, `outside=`, `draw`, `twin`, `p.at`, a layer's array). Only `outline` makes one, for the
   whole animal. `legs`, `mirrors`, `claw`, `crumb`, `eye` appear out of the air. Array or place? Whose
   shape? Is the edge softened for me? Both my sessions stopped here.
2. **A version can be kept and not reopened, and no picture can be saved as a file** (VERIFIED in all of
   W). Three versions are the usual hand-over, and the calls describe only one line of steps.
3. **The black ground is not in the text** (VERIFIED by search: two environment names, one option, one
   row of the stock). All three chosen pictures stand on one (71). On the scarab's master the ground is
   blue, not black: median 0.0003, 0.0007, 0.0015 in one corner, about 5 codes of 255 in blue before any
   lift, plain to see at five stops (MEASURED).
4. **The one example of a rule contradicts section 3** (VERIFIED). Line 283 trusts the depth *on the
   legs*; line 124 calls it "rubbish off the animal and along the legs". In one depth file the rims of
   all six legs jump to wrong planes, though the claw itself reads evenly, 81 to 88 (MEASURED).
5. **Section 3 cannot be run as it stands even when all is built.** `deeper`, `bar`, `skin_a`, `skin_b`,
   and later `mine`, `deep`, `join`, `hold`, `purest`, are nowhere defined; `parts` is a shelf tool (353)
   called without `use`. I could not tell what comes with `bench` from a placeholder.
6. **The names between word and engine are missing.** Line 128 says "with switches in the environment"
   and does not say that `haze='relative-contrast'` is `STREHL_PYRAMID_COARSE_EVIDENCE`. I found it in a
   README beside a master. Nor is there a list of what `fold` and `without=` accept.
7. **`AGENTS.md` forbids what this text invites**, and a fresh agent reads it first: "never materialize
   an aligned-frame volume", no sharpest-plane merge. The sentence that frees me stands last in section
   16, inside a paragraph for the owner. I would have obeyed the ban in session (a).
8. **"You" changes its person.** In sections 3 and 6 it is the agent; in 1, 8, 10, 11 and 16 the owner.

**Calls whose meaning I had to work out:** `p.once('usual', median)` (a median of what?), `share`,
`field` in a rule with its two `0u`, `handles`, whether `fold(w, ...)` writes into the recipe (I think
only `fold(S, ...)` does), what `S` is after `fold(S, ...)`, `use` of a page, `develop(S)` alone.

**Words the main text never explains:** haze rule, glint layer, restoration, clamp, strikes, the gate,
Relief, four shots a plane, *cleared* and *processor check*, sensor steps, lane, `Here`. **Words with
two meanings,** against line 154: *card* (a tool's page; the graphics card; a white card on the stage),
*rule* (my lines; "the haze rule", which is a switch), *look* (a call; a style, 530), *recipe*
(`--recipe` takes what W 76 calls settings), *field* (a call; a function inside a rule).

**Paragraphs I would cut or move out:** 548 to 551, 559 to 561, 587 to 588, 605 to 608, and section 15
(847 words) into a file for builders. Section 3, 706 of 8,607 words, could then stand alone.

**Good, and not to be touched:** line 12; the first four lines of section 3; "Which way?" (103); "What
has fooled others" (107), which changed my plan twice; one address for everything; the same code at a
place and on the whole; `look(new, beside=old)`; "a mark stops nothing".

**After one reading, could I begin?** With the calls built: yes, up to the first mask. Tonight: I could
look at a master that somebody had shown me, and no more.

## Exact changes

*Author to confirm* marks a fact of the engine that I guessed.

1. **81**, "An array is `[y, x]`." becomes: "Every array is handed out upright too, so `a[y, x]` is the
   place `x, y`. Planes count from 0 (author to confirm). *In this section "you" is the agent; elsewhere
   it is the animal's owner.*" In 230, "You could hand back" becomes "An agent could hand back".
2. **79 to 80**, after "The seven guards are in section 11." add: "Bans in `AGENTS.md` such as 'never
   materialize an aligned-frame volume' or 'no sharpest-plane merge' bind the engine's code, not your
   photograph." Delete the last sentence of section 16 (691 to 692).
3. **95 to 96** become lines that run:
   ```python
   def skin(p):                       # darker below the usual, bright light kept
       usual = p.once('usual', lambda whole: numpy.median(whole.light))
       return p.light * numpy.clip(p.light / usual, 0.5, 1) ** 0.3
   ```
4. **100** becomes two lines:
   ```python
   bar = develop(S, layers=False)     # the plain picture: Strehl's own settings
   offer([bar, 'deep', 'light'], ask='Which would you keep?')     # pictures, or names you kept
   ```
5. **After 298** add: "**A mask** is what every `inside=` takes: an array from 0 to 1 in the master's
   shape, or a list of points `[(x, y), ...]` round the part, which Strehl closes and gives a soft edge
   of 8 px. `outline` from the shelf makes one for the whole animal. Lay it over the picture first:
   `look(S, at=..., over=claw)`."
6. **After 433** and in W 34 add: "`S = stack('cyphogastra', version='deep')` opens a kept version, and
   the next step grows from there. Three versions are three names, each begun where you choose."
7. **344**, after "makes the picture to beat." add: "`develop(S, out='claw.tiff')` writes it as a file:
   8 or 16 bits, or HDR, under a new name." The same argument in W 18.
8. **283 and 285** become `    return w * step(abs(f32(h.plane) - 86.0), 4.0);` and "`}   // inside the
   claw, only planes 82 to 90`". It needs no depth, which is wrong at the rims of the legs.
9. **281, before the code** add: "`h` is the place: its plane, `x`, `y` and size of detail. `w` is the
   weight that Strehl would give. `detail` is how strong the detail is there. `field(NAME, ...)` reads a
   field at a place." (Author to confirm, and to explain the two `0u`.)
10. **After 277** add: "`S.steps` prints every name that `without=` takes, `S.switches` every switch of
    `fold`: its values, a sentence, its name in the environment."
11. **After 159** add a paragraph (author to confirm each): "*Seven words of the engine.* Four *shots* a
    plane: the sensor moves by one point between them, so every point sees every colour. The *haze
    rule*, a switch: blurred light from other planes no longer veils dark skin. *Strikes*: lone bright
    dots that no plane repeats. The *clamp*: no place may end darker or brighter than all its planes.
    The *glint layer*: the brightest sparkles, laid in again after the merge. The *restoration*: the
    lens's own blur, taken back after that. *Cleared*: the project has checked it on the graphics card
    and on the processor."
12. **279**, "on the card" becomes "on the graphics card"; likewise in 214, 504, 579, 598 and W 64.
    *Card* alone is then always a tool's page. Add the row to the table in W 70.
13. **327 to 329** become the lines below; after the code: "Each handle comes in as an argument."
    ```python
    def pure(p, ceiling):            # parts, join, hold and purest come with bench (or say from where)
        level, shapes, grain = parts(p.light)
        return join(hold(level, purest(p.light), ceiling), shapes, grain)
    ```
14. **351, a row before `parts`** (author to confirm): "| `ground` | The ground pure black, soft hairs
    kept, no halo. What it cuts is counted as *cut to black* | all three |". The same row in T 61.
15. **124**, "one cell for 16 x 16 px" becomes "one cell for 16 x 16 px, on its side like the master:
    the first page is the plane's number, the second how sure it is, 0 to 50".
16. **125**, before "It never writes": "The option says recipe; the file is what this text calls
    *settings*, here the Cyphogastra's. `--seed-ground-key` asks for the black ground (author to
    confirm). No `strehl` is on the PATH: build one, or ask which program is yours to use."
17. **126**, at its end: "Its places are pixels of the file it is given. On a 2400 px picture the
    master's addresses give a black corner and no error." **127**: "save the master there as
    `master.npy`, **stood up with `np.rot90`**".
18. **128**, after "with switches in the environment" add: "(`haze=` is
    `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`, `strikes=` is `STREHL_SITE_HITS=reject`, the
    glint ring is `STREHL_GLINT_LAYER_RING=layer`)". New first row of the table, for `stack(name)`: "Ask
    where the masters, captures and lock lie. Beside each master stands what it was made with".
19. **W 53, a new paragraph after it**: "**From a file to a plane and back.** A person says 'it is sharp
    in this frame'. `S.plane(file)` gives the number of its plane, `S.files(86)` that plane's shots.
    `stack(name, add=folder)` lets new shots join."
20. **113**, "two or three versions in one frame, the plain one among them" becomes "the plain picture
    and two or three versions beside it, in one frame, each also as a file". Delete **559 to 561**, and
    put "**How a tool comes to be used.**" in place of **548 to 551**.

## What I could not check

Whether any call behaves as I expected, since none is built; whether a rule inside a part may stand
beside the haze rule outside it (291 and 295 leave it open); `strehl develop`, `strehl stack` and the
prototype; whether change 18 has the recipe's own names (VERIFIED only in the notes beside the scarab's
masters); the pages behind the links into the practitioners' records, which I was told not to open.

## Second look

At 555de9426, 720 lines, with `tonight.md` (`N`). **Both sessions can now be finished on paper. Fit for
the owner once the eight changes below are made;** 1 to 3 are wrong as printed.

**(a) The claw.** `S.plane(file)`, `lost`, `window`, `S.steps`, a mask by points, `planes=` with
`inside=`, new shots by `field(S, 'shots', ...)`: every "no" is gone, and `lost` would have saved me
from a false cause. Still guessed: how to tell a wrong placement from a wrong merge, and what the
`placement` array holds. **(b) The scarab.** `ground`, `parts`, a handle as an argument,
`stack(version=)`, `offer` by names, `out=`: no "no" left. `calm` (370) is nearly the layer I wanted for
the net. Still guessed: how a settings file becomes part of a version. *Four shots a plane* (80) is not
explained.

**My twenty changes:** made: 1, 2, 5, 6, 7, 9, 10, 14, 15, 16, 17, 18, 20. Met in other words: 3, 4, 8,
13, 19. Met in part: 11 (four shots), 12 (539 and 620 still say *card*). Not met: none.

**Harder now?** Section 1 is still one page, and better. Section 3 went from 17 lines of code to 38, but
reads as one true session; only 104 to 107 ask for more than a first reading gives. **Tonight again**
(MEASURED): `see.py crop` at the master's address on a 2,400 px picture still gives a black square and
exit code 0. `N` now warns of it; a place inside the file works.

**Exact changes**

1. **179**, the claw's points cut the claw: drawn on the master they leave out the whole lower hook
   (MEASURED). Use `[(5860, 5440), (6110, 5440), (6110, 5740), (5860, 5740)]`.
2. **369**, the mirrors' points cross the seam onto the other wing case (MEASURED). Use `[(2300, 5200),
   (3150, 5120), (3150, 6950), (2500, 7000)]`.
3. **119** begins again from `'plain'`, kept *before* the pits were mended and the ground made black. So
   "even" is offered without either. Move 116 to stand after 109, add `keep(S, 'base')      # every
   version grows from here`, and in 119 write `version='base'`.
4. **105**, `[4]` is not explained, and `median_filter(..., 65)` over a full-size array would take over
   half an hour (DERIVED from 24 s for 800 x 800, busy PC). Use `a.winner[4]` with the comment `# the
   fifth size of detail, at this place`, and say at 109 how long the whole picture's array takes.
5. **200**, `look(fold(S), beside=S)` makes a new step (156) and compares it with itself. Use `look(S,
   beside='plain')`.
6. **After 236** add (author to confirm): "Sharp in `w.shots` and soft in `w.planes`: the placement.
   Sharp in `w.planes` and soft in `fold(w)`: the merge. Sharp there and soft in the master: what comes
   after it."
7. **W 19**, add: "`develop(S, settings)` is a look; with `name=` the settings become a step of `S`."
8. **`evidence.md`, sources:** ten links lead to files not on this branch (VERIFIED). Merge them first.
