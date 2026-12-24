# Review of agent toolbox 3, part two: the bench before Develop

**Verdict: FIT AFTER THE CHANGES LISTED.** The need is real, the main idea is right, and piece 1 can be
built. The three findings that matter most:

1. **Piece 1 is nearer than the text knows, and its exactness is not stated.** The engine already merges
   a rectangle of the full plane. But a window equals the whole render only if six things are carried
   over from it, and the text names one of them (F).
2. **The referee judges a picture by planes that are inside the picture.** That is why a copied plane
   wins. The cure exists in the engine: fold one half of the planes and judge it by the other half (D).
3. **The ladder has rule 57 one rung too late, and a switch may reach the desktop without rule 51** (E).

Reviewed at `7ed8b6579`: `docs/proposals/2026-12-agent-toolbox-3-part-two.md`; bare line numbers are its
lines. Nothing was rendered, built or timed here. Labels as in the proposal.

## A. The count

**Ten lanes again, by hand** (seed 20261224, `random.shuffle` over the sorted names): qf-cutoff,
qf-hazefloor, qf-fusion, qf-depthwin2, qf-javanicahunt, qf-huekeep, qf-depthwin, qf-closeupfinish,
qf-glintsquares, qf-c25. Six kinds a lane, 60 answers; **8 differ** (MEASURED, by reading the scripts).

| What the ten lanes say |
| --- |
| Counted and not there: qf-fusion and qf-glintsquares *raws*, qf-huekeep *inside* (it dumps HDR curves), qf-c25 *crops* (a profiler's words). |
| There and not counted: *differ* in qf-hazefloor (`measure.py`), qf-fusion (`controls.py`) and qf-glintsquares (`arms.py`); *raws* in qf-depthwin2 (`glarewit.py`). |
| So **a number for the difference of two pictures was needed by all ten, not by seven.** The word sort is not biased towards the five pieces. It understates the largest need and overstates "opened the merge". |
| **"Thirty lanes asked that" (100) is the word sort.** The author's own README, section 2, read by eye, names 13 lanes (VERIFIED). |

**Missing from the count.** 792 of 1,626 files have no kind. A text search over them and the rest finds,
in lanes of 51: handling placement maps 34, reading finished AVIF files 31, finders over the whole
picture 23, rule 51 timings 20, driving the desktop 17, laying two pictures on each other 16, reading
the depth map 14, **a stack with planes left out 14** (MEASURED as a word search, so sizes only).

## B. The primitives

| A question a lane asked | In the calls | Works? |
| --- | --- | --- |
| Light in sectors round a glint (qf-glintring) | numpy on `w.planes` | yes |
| 61 single spots, one by one (qf-specks, qf-c27) | `look(b, at=spots, beside=a)` | needs `at` to take a list |
| "No pixel outside the outlines changed" (qf-keyarea) | `look(new, beside=old, outside=mask)` | needs a mask for the number |
| Processor equal to card, with short exposures (qf-hazefloor's debt) | `fold(w, r, on='both')` | **no**: the join happens before the window's planes exist |
| A blind sheet of squares (review of qf-glintsquares) | `look(a, beside=b, at=places, blind=True)` | needs `blind` |
| Planes left out, or two halves (qf-closeupfinish, qf-sternocera) | `fold(w, r, planes=...)` | needs `planes` |

| What follows |
| --- |
| **No sixth call is needed; four arguments are.** `planes=` matters most: the referee needs it too (D). |
| `referee` and `made` are functions over a window. Honest wording: **three primitives (`window`, `fold`, `look`) and two instruments**. `made` could go without loss: a plant is an edit of `w.planes`. |
| **Process where a primitive would serve:** the three habits (328 to 330); "Keep it?" for each recipe line (243); the sheet of debts. His fourth note asks for primitives and less process. A sweep serves him better: `fold(w, [r1, r2, r3])` gives one sheet of arms, and the agent picks. |

## C. The claims

| Claim | Found |
| --- | --- |
| The desktop removes every inherited engine switch (205) | **True** (VERIFIED: `remove_experimental_overrides`, `crates/strehl-ui/src/jobs.rs`, called for a render; it then sets its own few) |
| "`took` exists only in replays" (124) | **False** (VERIFIED). `STREHL_PYRAMID_WEIGHT_DUMP`, `crates/strehl-core/src/pyramid.rs`, `dump_weights_to`: winner, its share, the number of planes that count and the gate's blend, for each scale. Processor's fold only. The author's README (line 56) names it |
| 13 % rms came from leaving out "the noise floor, the restoration and the glint layer" (334) | **Wrong in part.** `engine-ports.md` compares with a render *without* restoration |
| Strike rejection owes two things "and nothing else" (262) | **False.** `reviews/qf-specks.md` also wants an output file that says the switch was on |
| 59 of 59 real things kept (264) | True, and half the result: 11 of 83 false blocks stay (`qf-hazefloor.md`) |
| Ring, 375 to 16; four of eight miss a limit (266) | True. Its review adds: "16" is too low for soft squares |
| Three agents each met flat patches with straight edges (34) | Found in **two** records, Sternocera and Cyphogastra. The scarab's tells of holes and dim patches |
| "lanes have been wrong by 250 pixels" (88) | One agent, once, typing an outline (`cyphogastra/friction.md`) |
| Twelve places of twelve; "can be won back without a new capture" (35 to 37) | The first is true (`tables/kept.txt`), at places chosen for their faults. The second is ARGUED: no rule has done it yet |
| Story 1 shows "its own best merge" (25 to 32) | **It shows the opposite.** The best master of all three animals carries the same mix: a candidate for a default |
| Rerun table (219) | True. It leaves out that the Sternocera got five other hand changes in the same rerun |
| 666 of 1,106 minutes; the copy beats every judge; three old pictures | True (VERIFIED) |

## D. The referee, and how it can be fooled

What `qf-pitfloor`'s `referee.py` does: the grain (0.8 to 3 px) that the master shares with plane A,
over the grain that planes A and B share. Said in the text: sharpening, the copy, the need for *cannot
judge*.

| | Not said in the text |
| --- | --- |
| 1 | **Why the copy wins.** Plane A is in the master, so A's *noise* counts as animal. A pure copy reads about 1 over the correlation of A and B: about 1.7 where that is 0.59 (DERIVED). **Cure:** judge a fold of the even planes by the odd ones. The engine already keeps two halves for the restoration (`halves_wanted`, `merge_cmd.rs`). Add the check `lab.md` found: a misfit too small for the noise is "too good". |
| 2 | **Not only the animal.** "What both show is the animal" (142) is too strong. Dust and the sensor's fixed pattern are in both (ARGUED). |
| 3 | **It cannot see what was added.** A step of 30 % reads 1.00 to 1.02, and noise as strong as the grain 0.99 to 1.02 (its own table). Every false green patch could pass. |
| 4 | The mean of *all* planes reads 0.29 to 0.35, so 0.5 is a poor picture. The scale must be printed. |
| 5 | A slip of 1 px reads 0.80 to 0.83. It needs the master's own placement map. |
| 6 | Two depths in one window: the other depth's grain counts as lost. Near black the division explodes. |
| 7 | The spread is about 0.2: the real row with 0.61 has -0.22 for the moved control, not 0.02 (138). |
| 8 | The planes are not restored and a master is. Only masters of the same finish can be compared. |

`lab.md`, section 4, holds a panel of 14 pictures made to cheat. **The referee's entry test exists: that
panel.** Its section 5 holds a map that finds invented patches, which is the missing second number.

## E. The recipe and the ladder against the rules

| Rule | Finding |
| --- | --- |
| **Rule 57** | says "Before an item's code enters the engine" the gain is shown in a finished picture. The ladder asks for that at rung 4. It belongs to rung 3. (Part one, lines 646 to 650, has the same slip.) |
| **Rule 51** | counts "exposing it in the desktop" as shipping. A recipe that the desktop obeys (205) exposes every line in it. The text is silent. It is the owner's to allow: his third note says that on his own machine "everything is available". The way out: a recipe may carry an untimed switch, marked so. |
| **Rule 53** | (peak memory, both folds) is only half named. **Rule 52:** a kept window is a cache; its key must hold the program's hash. **Rule 50:** "hash and all" (310) must be decoded pixels; the TIFF names its build. |
| **"Beside the stack"** | (184) must not mean the capture folder, which is read-only. |
| **Beyond the rules but right:** | an unseen animal, and one whole picture before a default. |

**Where a window may stand in for the whole render:** the merge's arithmetic on given planes. **Where it
may not:** placement and lens colour, each plane's measured noise, the four-shot checks, the short
exposures, the depth measure, **the glint layer** (one version on the host, `glint_layer::add_cells`,
one on the card), the restoration, tone, memory and time. The text names only the short exposures (277).

## F. Can piece 1 be built as said?

**Yes, with the carried values written into the piece.** VERIFIED by reading; not run. In
`crates/strehl-cli/src/merge_cmd.rs` unless said.

| Part | What the engine holds today |
| --- | --- |
| **The rectangle exists.** | `PyramidDomain { full, rect }` (4844), used by `--cover crop`. Placement is computed on the full plane and only `rect` enters the pyramid. `BandWorker::try_gpu` (7126) hands the same rectangle to the card. A window is this domain with a chosen rectangle: no second path. |
| **The replay exists.** | `GpuFold::add_frame` and `finish_planes` (`crates/strehl-gpu/src/lib.rs`) take planes, variance and noise as arrays; `BandMerge` in `pyramid.rs` does the same on the processor. |
| **The partial fill exists too, and the text does not know it.** | `gather_restoration_references` (8325) prepares chosen rows *and columns* of chosen planes through `decode_rows` (6197) and `WarpScratch::columns`, and `STREHL_REFERENCE_CHECK=1` compares them bit for bit with the whole preparation. Limits: a file must have been decoded whole and verified once in the same process (`crates/strehl-raw/src/lib.rs`, `verified`), and its four shots measured. So the first window costs about a fold; later ones in one long-lived process need not. |
| **`took`:** | on the processor, today, by the weight dump. The card keeps no winner: a new buffer and kernel. |

**What the merge needs from the whole frame**, to be stored beside the planes:

| | Carried from the whole render |
| --- | --- |
| 1 | the placement map with its cover scale; |
| 2 | each plane's noise by scale (`gatefloor.rs`, `Probe`, is measured over the interior of the *domain*); |
| 3 | the averaging gate's thresholds or its blend (`NullWindow` in `pyramid.rs` sits in the domain's middle). With its own gate a window was off by up to 81 DN at single places (first toolbox); |
| 4 | a corner on a multiple of 256 finished px. Two off, and the *middle* is wrong by 21 DN (first toolbox). **The text drops this rule**; |
| 5 | all eight levels: a side of at least about 1,800 finished px (`level_sizes`; DERIVED); |
| 6 | the same pieces and halves as the whole fold, and the plans for the four shots and short exposures. |

**Exactness.** Card against processor on one window: the same bytes. Window against the whole render:
*not* bytes. At 384 to 512 finished px from the edge, 99 % of values lie within 1.3 DN (dragonfly), 0.03
(beetle), 0.14 (weevil), 5.1 (close-up) (MEASURED, first toolbox). "Within the borders" (309) must say
these numbers.

**Not possible in a window:** the glint layer as the render lays it, the restoration, the white and the
tone. **Memory:** 2,048 px square is about 50 MB a plane, 9 GB for 181 planes (DERIVED). **Size:** a
week is fair for a fill by one whole render, replay on both folds and `took` on the processor (ARGUED).
`took` on the card and the partial fill are a second week.

## G. As the owner reads it

| For the owner |
| --- |
| **Too narrow.** "Everything that comes before" includes the capture. The rig gets two words (180). |
| **Timid.** Every example turns switches; `program = "none"`. His fourth note asks to "extend, and enhance" what is inside Strehl. The text must show one rule an agent *writes* on the bench, and say how it becomes engine code. A recipe also has no line for one *part* of an animal, though the legs and the shell differ. |
| **Skipped on a phone:** section 2, the toml, the two bullets on running lanes. **Words that stop him:** photosites, rms, plants, hash, placed planes, lane names. |
| **Larger than its evidence:** story 1, "won back", "nothing else", "Thirty lanes", "holds for ever". |

## H. Part one

The author's five places are right: 22 (the merge weighs as much), 531 (the picture needs the recipe
too), 651 (a port now comes first), 656 (the rule may be on for one animal), 685 to 686 (a recipe holds
a switch for one photograph). **Six more:**

- 538 to 550: Part one climbs in **three** steps, Part two in **four** rungs. One ladder must remain.
- 408: `trust` is the depth file's second page there, the merge's certainty here; `took` is `winner`
  there.
- 697: a kept window is at most 1,536 px there. Here it must be about 2,000 (106).
- 689 to 691: Part one's fold program refuses the haze rule, the processor's fold and one-shot stacks.
  Here one recipe holds both (191, 195), and `on='both'` would refuse it.
- 646 to 650: the same slip on rule 57. 679: "today 13 % rms" lacks its cause.

## I. Wording and privacy

No em dash, "we", clock time, folder name or seller; one final newline (by script). Line 345 tells of
the owner's use of the PC: delete.

## The exact changes

| | Line | As it stands → as asked |
| --- | --- | --- |
| 1 | 25 | "each animal gets its own best merge, and finding it must be quick, honest and kept" → "**an animal may need its own best merge. Finding it must be quick, honest and kept, and what wins on every animal must become the engine's.**" |
| 2 | 28 | After "were tried on three beetles." add: "The best result on all three carries the same mix. So it is a candidate for everybody, and not three local minima." |
| 3 | 34 | "Three agents, developing three animals, each ran into flat patches with" → "Two of three agents, each developing an animal, ran into flat patches with" |
| 4 | 37 | "what is lost can be won back without a new capture" → "a better merge might win it back without a new capture (ARGUED; none has yet)" |
| 5 | 61 | "13 lanes and 12 reviews opened up the merge." → "About a dozen lanes opened up the merge." |
| 6 | 71 | "**Five words cover them.**" → "**Three primitives and two instruments cover them.**" (and "Three are new" stays true) |
| 7 | 78, 118, 124 | "`trust`" → "`sure`", and "`took`" → "`winner`", Part one's name. One meaning for each word. |
| 8 | 88 | "lanes have been wrong by 250 pixels" → "one agent typed an outline 250 pixels off" **100:** "Thirty lanes asked that." → "At least thirteen lanes asked that." |
| 9 | 106 | "It adds that border by itself." → "It adds that border by itself, and puts its corner on a multiple of 256 px, or even its middle is wrong." |
| 10 | 108 | "*The engine must give:* the hook for good, off unless asked for" → "*The engine must give:* its own cropped merge (`PyramidDomain`) with a chosen rectangle, and beside the planes the placement, each plane's noise and the gate of the whole render; off unless asked for" |
| 11 | 109 | "Later, a way to fill it without a whole render." → "Later, a fill without a whole render: the restoration already gathers chosen rows and columns that way, and a switch compares them bit for bit." |
| 12 | 116 | Add two lines: "`fold(w, recipe, planes='even') # planes left out, or one half`" and "`fold(w, [r1, r2, r3]) # many arms, one sheet`". |
| 13 | 124 | "`took` exists only in replays: at least six lanes" → "`took` exists on main as a dump of the processor's fold, for whole pictures only. At least six lanes" |
| 14 | 127 | "for a region of 1,024 px" → "for a region of 1,024 px, a quarter of what a true window needs". The same at **275**. |
| 15 | 132 | "near its border it is wrong" → "it is wrong near its border, and in its middle equal to about 1 to 5 DN and not to the byte" |
| 16 | 138 | "kept 0.61, moved 0.02, other depth 0.01, nothing false found" → "kept 0.61 (all planes averaged: 0.3), moved -0.22" |
| 17 | 142 | "What both show is the animal, and what only one shows is noise." → "What both show is mostly the animal; dust and the sensor's own pattern are in both too." |
| 18 | 146 | "*Three things it still lacks.*" → "*Four things it still lacks.*", and add: "(4) It judges a picture by planes that made it. So fold the even planes and judge them by the odd ones. It also does not see what was *added*: a false step and false noise both read 1.0. Its entry test is `lab.md`'s panel of cheats." |
| 19 | 168 | Add: "`at` takes a list of places, `outside=mask` limits the number, `blind=True` shuffles the sides." |
| 20 | 180 | "Also left out: breaking the code on purpose to test the tests, driving the desktop, the rig." → "Also left out: breaking the code on purpose, driving the desktop. **The rig is not left out.** When no plane holds the grain, no merge can: the agent then asks for frames at that place, by Part one's `ask`." |
| 21 | 184 | "**One file beside the stack that holds" → "**One file beside the photograph in the library, never in the capture folder, that holds" |
| 22 | 195 | `program = "none"` → `program = "none" # "legs.wgsl" would run; not yet with the haze rule`, and under the block: "An agent may write its own rule here, for the whole animal or inside a mask. A rule that climbs is written again as engine code, and must give the program's picture." |
| 23 | 207 | After "cannot reach your own desktop today." add: "A line whose cost was never timed may travel in your own recipe, marked *not timed*. (This bends rule 51: your word needed.)" |
| 24 | 211 | "An outline round a dark claw holds for ever." → "An outline round a dark claw holds while the placement is the same." |
| 25 | 243 | "This brings the hairs back. Keep it?" → "nothing beforehand; the finished picture, with this line on and off" |
| 26 | 244 | Before "Off gives the same bytes;" add: "The gain in a finished picture at your settings (rule 57);". **245:** delete "(rule 57)"; "time and memory on" → "time and peak memory, both folds, on". |
| 27 | 252 | "change your saved Develop or a published file" → "overwrite your saved Develop or a published file (it saves its own beside them)" |
| 28 | 262 | "owes its timings and the processor's check, and nothing else" → "owes its timings, the processor's check, and a file that says it was on" **264:** After "59 of 59 small real things kept their light." add: "11 of 83 false blocks stay." |
| 29 | 277 | "The short exposures are joined earlier, by separate code on card and processor, and need the same check on the same rows." → "The placement, each plane's noise, the four-shot checks, the short exposures and the glint layer have their own code on card and processor, and each needs its own check." |
| 30 | 309 | "within the borders that the first toolbox measured" → "to 1.3 DN on the dragonfly and 5.1 on the close-up, at 99 % of values, 384 px from the edge". Size: "a week" → "a week; `took` on the card and the fill without a render, a second one" **310:** "hash and all" → "every decoded pixel of master and picture" |
| 31 | 328 to 330 | Keep the last habit; delete the first two. |
| 32 | 334 | "It had left out the noise floor, the restoration and the glint layer." → "It had left out the noise floor and the glint layer, among other things." **345:** "Part of it was the PC kept free for its owner." → delete. |

## Second look, 2026-12-24

Read: `1cc190709` (line numbers are its lines). **FIT FOR THE OWNER after the five changes below.** They
are sentences; the shape is right.

**The 32 rows.** All 31 that were made meet their point, the reworded ones too. Row 23 is met by the
open question (315 to 327): it says plainly that such a recipe gets round rule 51, and the other side is
fair, with the rule's own case (46 s against 4, VERIFIED in the ledger). One gap: it speaks of time only
(change 5).

**A correction to section D of this review.** I promised too much for the halves. The lane's known
inputs show a copied plane at 1.00, and the plane *two further on* at 0.94 to 0.97 (MEASURED there, not
committed). So a copied even plane, judged by odd ones, still reads about 1 (DERIVED). The halves only
take away the marks for shared noise. My "about 1.7" is for a copy of the judging plane at one noisy
place, not the usual case. A copy must be caught by a second number. The lane's working form has one,
`alike`: how much of what the picture shows *is* the shared grain. It is thin so far: 1.00 to 1.01 for a
mean of eight planes, 0.99 to 1.00 for a copy.

**The author's five flags.** Cutting the table of needs is no loss; the README has it. The others:

- *Piece 1 no longer pays the haze rule's debt:* right. A window cannot check the join of the short
  exposures.
- *The sample line:* misleading as it stands. 0.61 and -0.22 are real readings of another form (change
  2).
- *The story now rests on `rank`:* true and honestly weighed. 19 of 23 places, 65 to 88 % and 97 to 109
  % are in the records (VERIFIED). But it shows a hole: `rank` is not on main, so the scarab's recipe
  could not name it (change 1).
- *The leg rule:* a fair example. Its form fits Part one's fold program, and "never run" stands beside
  it.

**New faults.** No em dash, no "we" outside the quote, nothing private. The two parts agree after the
eleven changes. The rest is in the table.

| | Line | As it stands → as asked |
| --- | --- | --- |
| 1 | 279 | "The switch is taken out, or the idea is refused" → "The switch is taken out, or the idea is refused as a default. If it was the best for one animal, its code stays within reach of that animal's recipe, as a program or a switch marked *refused for everybody*" |
| 2 | 151 | "# kept 0.61 (all averaged: 0.3), moved -0.22" → "# prints kept, moved, and what all planes averaged would read (about 0.3)" |
| 3 | 156 | "Otherwise a copied plane wins, because its own noise counts as grain." → "Otherwise noise it shares with its judge counts as grain. That alone does not stop a copy: a copied neighbour still reads about 1. The second number below must." And at **172**, (1): "how much of what the picture shows is the shared grain (the lane's working form prints it), and does any one plane show this light and this detail?" |
| 4 | 333 | "The three agents could only write the place down." → "The two agents who met one could only write the place down." |
| 5 | 322 | Add under *For no*: "These switches owe more than timings: the haze rule's processor check with short exposures is open too. So the picture must say *not cleared*, and not only *not timed*." |
