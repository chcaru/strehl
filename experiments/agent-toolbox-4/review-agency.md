# Review R1, agency: can I, now?

Of `docs/proposals/2026-12-agent-toolbox-4.md` at 1b35b42c7, by the author of lens A. `L245` is a line of it; `words`,
`wishes`, `evidence` are its side files. Read only: nothing was rendered, built or timed.

**Verdict: FIT AFTER THE CHANGES LISTED.** The locks are gone. Four promises do not hold as printed: the open door after
the merge, the slow door, the free undo, and the person's own hand. Each can be mended with a sentence and a line of the
build order.

## The sixty wishes again

Verdicts ARGUED, against the text and the code, as in the first count. **Now 46 served, 14 by half, 0 not at all**
(before: 18, 30, 12). *Served* means that the text gives a way that holds. Hardly any of it is built.

| Served | Where | Calls |
| --- | --- | --- |
| 1, 2, 3, 4, 9, 13 | section 5, `window`, `w.why`; section 7, `fold` | 1 to 3 after the window |
| 5, 10, 11, 16, 26 | section 6, `field`, `fold(planes=, weights=, stop=)` | 1 or 2; 11 and 26 a loop |
| 6, 44, 53 | `stacks()` and a loop (`words`, 34) | a loop |
| 7, 8 | section 5, `renders`, `look` | 1 |
| 14, 15, 17, 18, 19, 22, 29 | section 7, `planes=`, `rule=`, `inside=`; 19 section 6 | 1 |
| 28 | section 7, `engine=` | 1 after the build |
| 30, 32, 33, 34, 35, 40, 41, 42, 43 | section 8, `layer` | 1 or 2 and own code |
| 36, 37, 38, 39 | section 8, tools and `draw` | 1 or 2 |
| 45, 46 | section 10 | 1 |
| 49, 51, 52, 54 | own code over fields | 2 or 3; 51 two renders |
| 55, 58, 59 | sections 9 and 12 | 1 |

| Half | What is missing | Does the text say so? |
| --- | --- | --- |
| 12 paper, HDR | no proof for paper in the first stock; no agent sees HDR | yes |
| 20 a bend | handing back 131 planes of the whole picture has no form | partly |
| 21 own clamp; 24 restore *my* picture; 27 own merge | the restoration needs two halves (finding 1). 24 also has no strength | **no** |
| 23 glint layer in one part | S6 says "obeys a rule", not `inside=` | yes, late |
| 25 two captures | nothing lays the second stack on the first; `move(onto=)` of round three is gone | **no** |
| 31 a wing without the other | ghosts | yes |
| 47 "Darker, here" | L441 has the sentence; no call and no build step | **no** |
| 48 all of it by hand | L475 promises a click; no build step has it, nor a brush for the merge | **no** |
| 50 a print of 600 mm | "a shelf tool" that is not in the stock | **no** |
| 56 new shots where the dust was | "New shots join a stack" (L444): no call, no step | **no** |
| 57 another lamp for some planes | later | yes |
| 60 my rule on every new stack | "on purpose, no tool enters by itself" (`wishes`, 112) | yes, and it is a limit |

## Findings

1. **The door after the merge is printed open and is shut.** The restoration does not work from the merged picture
   alone. It learns its strength from two half-merges, of the odd and the even planes, and cannot run without them: "the
   fold kept no half-stacks" (VERIFIED, `optical-restore.rs`, `restore`). Main refuses today's repair for this very
   reason: it "rewrites the full stack but not its halves" (VERIFIED, 1336). So L256, "restoration and Develop go on
   from it", cannot run, and L245 cannot either. The text never says *halves*. My note had it for `inside` and missed it
   here. The cure is small: hand in a *function*, and Strehl runs it three times.
2. **"The slow door is always there" (L248) is false until S4**, ninth of thirteen steps for one builder. It is the
   floor on which "Code is the floor" (L35) stands. It needs no port. A window already is that door for a rectangle: the
   whole picture is a row of rectangles, some twenty of 2,000 px, each with a render (DERIVED). If one render may keep
   any place asked for, it follows S1 at once (ARGUED; the prototype keeps one place a render).
3. **The rule in the text does not do what its comment says** (L281 to 285). "Only planes near the true depth": a vote
   of nothing takes a plane out of the detail, and not out of the mean, the base and the last clamp. L296 says so
   itself, twelve lines later. No call can yet say "out" place by place.
4. **Taking a layer back is not free.** L435 lets the later steps run again on what is left; L443 says it "costs
   nothing". A whole grade took 13 to 42 s (`evidence`, 21). Only the last layer is free. And kept layers weigh as much
   as a master, about 0.7 GB as plain floats: twelve are 8 GB a photograph (DERIVED). Question 5 counts windows and
   masters, and not these.
5. **"Revisable" is now a build step, P2, and its test is half a test.** It does not ask for the two faults that section
   10 names: the agent's 65th change, and an undo that takes back the other hand's step. Nor that merge, rule and
   changed engine stand in the same list: those come from S2 and S5, on the other track, and no step joins them to P2's
   history.
6. **The way up is real, and one question stands in it.** I wrote that the desktop renders with its own program only.
   That was wrong: `--engine` at start names another (VERIFIED, `main.rs:714`, `app.rs:424`). By command it works
   tonight, but the page "What to type tonight" does not say so. L30 promises that the agent does not ask to change "a
   line of Strehl's own code for this photograph"; question 1 asks exactly that, and S5 waits for it. The owner's third
   note: "for a user's own agent, making local changes, everything is available". L303 says "any line of Strehl" and
   L319 takes Develop out again. A changed Develop can make its picture, and that is a layer.
7. **For a person without an agent nothing is planned.** The click that "is the first thing it gets" (L475) has no row
   in section 15. `wishes` 48 names S2 to S4 and P3; none of them has a click, a walk through planes, or a brush.
   `offer`, `stacks()`, pointing at a fault, and new shots joining a stack have no row either.
8. **The arrays have no units.** VERIFIED in the prototype: `w.planes` are the camera's own colours in counts above
   black; a one-shot stack gives a mosaic without a third axis. `words`, 73, says light is "1.0 is the sensor's
   reference white". L255 mixes the two worlds without a word.

## The guards

All seven protect what undo does not give back, or what leaves the house. Keep each. The project's rules bind only at
rungs 4 and 5; the referee and the debt are gone as gates. Four sentences still slow or forbid what can be undone:

- Question 1, and "S5 on question 1" (L660, L674). See finding 6.
- "On purpose, no tool enters a photograph by itself" (`wishes`, 112). For the owner's own stacks it can be undone.
- Question 4 (L680). His note already says "marked as such", and publishing is guard 2.
- "Where both touch one thing yours wins" (L439) is right. But there is no way to say "leave this eye as it is".

Open both ways, stage by stage. *Holds as printed:* `placement`, `master`, `outline`, `picture`, and on a window
`planes`, `noise`, `weights`. *Only out:* `shots`, `depth`, `winner`, though the table gives them a way in; no step
builds it. *Promised and broken by finding 1:* `sum`, `merged`. *No name at all:* the two halves, the glint layer and
the restored picture, so one cannot stop between the last two.

## Exact changes

1. **L245**: `field(S, 'sum', my_floor(field(S, 'sum')))  # my last step in place of Strehl's; the rest goes on` →
   `field(S, 'sum', my_floor)     # a function: my last step in place of Strehl's; the rest goes on`
2. **L252 to 257**: put the loop into a function, `def brightest(planes):`, that ends in `return top`. Last line:
   `field(S, 'merged', brightest)    # glint layer, restoration and Develop go on from it`
3. **After L250, add:** "Hand in a function rather than an array for `sum` and `merged`. Strehl runs it three times: on
   all planes, on the odd ones and on the even ones. The restoration learns from the two halves how much of the detail
   is real. With a bare array it cannot, so it is left out, and the look says so."
4. **L248**, "**The slow door is always there.**" → "**The slow door comes first.** It needs no port, and it is built
   with the window (S1)."
5. **L643, S1**, what is done, add: "`field(S, 'planes')` gives the whole picture tile after tile, and a place cut from
   it equals that window's planes". **L646, S4**: delete "the slow door,".
6. **L284**, the comment "on the legs, only planes near the true depth" → "on the legs, detail only from planes near the
   true depth". **After L285, add:** "The other planes still take part in the broad light and in the last clamp. To have
   them out altogether, use `planes=` with `inside=`. A rule that can say *out* place by place is part of S3."
7. **L297**, after "a soft edge before the restoration", add: ", in the whole and in both halves".
8. **After L240, add:** "Every array says what it holds: `.colours` (the camera's or the picture's), `.white`, `.shape`,
   `.margin`. Before `master` it is the camera's own colours, in counts above black. What you hand back is read the same
   way, unless you say otherwise."
9. **The table at L230**, two rows: "`glints` | the glint layer's own share | stronger in one mirror, none in the eyes"
   and "`restored` | after the restoration, before the tone | half of it, on the legs only".
10. **L319**, "It reaches the merge and the restoration. For Develop, use a layer." → "A changed merge gives a new
    master. A changed Develop gives its picture, and that comes in as a layer."
11. **After L128, a row:** "`fold(S, engine=...)` | A copy of the source of your own, your change, then `cargo build
    --locked --release -p strehl-cli --bin strehl`; run the row above with that program. Keep the change as a patch".
12. **Questions 1 and 4 (L674, L680)**: move both to "Read from your notes, and not asked" (L685): "an engine that your
    agent changed may render that one photograph, marked; a drawn part may stand in any version, marked". **L660**:
    delete "and question 1"; L689 and the numbers follow. Three questions are left.
13. **L443**, "To take a layer or a drawn place back costs nothing." → "The newest layer goes at once. An older one
    makes the layers above it run again: seconds to a minute." **L682**: "kept windows and masters" → "kept windows,
    masters and layers".
14. **L651, P2**, what is done, add: "After seventy changes by the agent your undo takes back your own last one. Among
    the twelve stand a switch of the merge, a rule and a changed engine."
15. **A row under BETWEEN THEM:** "**M4** | **The same by hand:** a click opens a place and its planes; a brush says
    *this plane here*; point at a fault and say a word; `offer` keeps the answer | The depth brush; a prototype of point
    and say | weeks | A person without an agent mends one flat pit, and takes it back".
16. **After L441, add:** "**A place that you like you can settle:** `keep(S, place=left_eye)`, or a press on it. New
    steps leave it out. The agent may offer another version of it, and does not change it in yours."
17. **L444**, "New shots join a stack and replace none." → "New shots join a stack as a named set, `field(S, 'shots',
    folder, name='second try')`, and replace none. The old planes keep their addresses."
18. **After L410, add:** "`field(S, 'placement', onto=other)` lays one capture on another. One set of weights may then
    serve both: `fold(b, weights=fold(a).weights)`. Without that, two merges choose different planes and leave seams."
19. **`wishes`, 112**, the last sentence → "You or your agent may keep a *starting recipe* for your own stacks. Its
    lines stand in each new recipe, marked. What nobody has timed or cleared comes in a second version beside the plain
    one."
20. **L632**, "none is refused, and [each has its way]" → "none is refused. By that lens's own count 46 are served and
    14 by half, and [each has its way, and what is missing]".

## What could not be checked

- Whether a clamp or merge of one's own, run three times, gives the restoration a fair measure. UNTRIED by anybody.
- The time and disk of the slow door by tiles, and of a whole engine build. No figure exists.
- Whether a rule can take a plane *out* at a place without halos (change 6): each size of detail reaches beyond it.

## Second look, at 555de9426

`L` now counts the lines of the revised text. Read only, as before.

**The twenty changes.** Made: 1, 2, 3, 4, 5, 7, 8, 9, 10, 11 (in `tonight`, 31), 13, 15, 16, 17, 18, 20. Met in other
words: 6 (another rule, `range`, now stands there, and L336 says what a vote of nothing does); 14 in part (see below); 12
for the drawn claw. Not made, by the root's ruling: 12 for the changed engine, 19. I accept both. R5's shared cache is a
harm to other pictures that undo would not show, and I had not seen it.

**The sixty: 52 served, 8 by half, 0 not at all** (ARGUED, by the same judge). Of the eight gaps that were not admitted,
all are admitted now, in a table of their own. 21 (`range`), 47 and 48 (M4) and 56 (S4) are served; 24, 25, 27 and 50 stay
half. Of the other halves, 20 and 23 are served as well, by the doors at `planes` and `glints`. Still half: 12, 24, 25,
27, 31, 50, 57, 60. 25 has its call (L448) and no build step.

**The doors.** Honest now. The table at L254 says for each name from which step it opens, out and in, and L286 to 290 say
what it costs, that an array breaks the restoration, and that the cure is untried. One gap is left: the slow door opens
at S1, but what it makes goes in at `merged` only at S4. The text beside the example does not say so.

**P2's test** covers two of the three faults that section 10 names: the lost step after many changes, and the lost list
after a restart. It does not cover the third, the agent's undo that takes back *your* step. And the revision dropped the
best line of the old test: one step out of twelve taken back, and the picture as if it had never been.

**What the revision tightened.** Little. A judge that "refuses to score" (L294) is a new *no* where a mark would do. "It
renders this photograph and nothing else" (L353) would keep a changed engine from a second beetle whose own recipe names
it. M4 waits as a whole for S4 (L692), though only its brush needs it.

**Still to change, seven sentences:**

1. **L680, P2**, add: "The agent's undo never takes back your step. Step 7 of 12 is taken out, and the picture is the same
   as if it had never been."
2. **L294**, "and refuses to score what it helped to choose" → "and says so beside the score when it judges what it helped
   to choose".
3. **After L280, add:** "Until S4 such a merge goes back in as a `master`, which works today, without glint layer and
   restoration."
4. **L692**, "M4 on S4" → "in M4 the click and the walk on S1, the pointing on P2, and only the brush on S4".
5. **L353**, "It renders this photograph and nothing else." → "It renders only a photograph whose recipe names it."
6. **L675, S4**, "new shots in" → "new shots in, a second capture laid on the first (`onto=`)".
7. **L662**, "46 are served and 14 by half" → "53 are served and 7 by half" (52 and 8 if change 6 is not made).

**Verdict: FIT FOR THE OWNER once these stand.** Only 1 and 2 touch his own words; none needs another review.

## Third look: pass A, at 5a20b403d

**Verdict: fit once nine sentences change:** the seven listed below, and 77 and 89 of the table. The table's other words
are offers. Nothing structural is wrong. Read only; verdicts ARGUED, none tried. `c`, `p`, `a`, `w` are the lines of
`compositions`, `parts`, `assumptions`, `words`; `L` those of the main text. A star: named by nobody in the notes I read.

**Thirty new wishes: 13 served, 14 by half, 3 not at all.** With the sixty: 66, 21 and 3 of ninety.

**Served.** *Composition:* 61 words that pass behind the beetle's legs (`inside=outline`, `z=`); 62* the beetle as an
old ink engraving, half and half with the photograph (a pane with a pen); 63 a detail taken from the sharpest shot and
not from the merge (a pane of `develop(plane, like=S)`); 64* one page as poster, journal column and phone (a loop over
`page=`). *Synthetic:* 71 the animal set walking (`joints=`, six times); 72 the pin and its shadow gone; 73* the scarab as
its copper form, and the plate says so; 74 the scarab's head on the Cyphogastra (`other`); 75 a leg taken away, and what
another plane saw behind it (`plane(n)`). *Others:* 81* a hundred-year-old label in the frame as the *record* of a name;
82* a reviewer follows one hair from the page to the raw shot (`c.where`, `w.why`); 83 one person wants nothing drawn, the
other a whole animal (`only=`, two versions); 84 the glow under ultraviolet laid over white light (two passes).

| # | Wish | | Fewest words that would serve it, and where |
| --- | --- | --- | --- |
| 65* | My page, as he arranged it by hand, for the next seventy animals | half | c48: "`put(c, 'my plate')` makes the page a tool, the hand's places too; names meet parts" |
| 66* | Names in three languages, one key each; a name, its line and its detail dragged as one | half | c43: "Panes can share a group, `group='Latin'`, with one switch and one handle" |
| 67 | He draws a loose ring and an arrow himself, and I make them fine | half | L479: "By hand: *draw a line, a ring or a stroke*, drag a pane ..." |
| 68* | A line from the claw of one beetle to the claw of another | half | c45: "`c.at(pane, x, y)` gives the millimetres, so a line can join two panes" |
| 69 | Send a friend the pile, to turn at home | half | w19: "`out=` ends in `.pdf`, `.html`, `.psd` or `.tiff`" |
| 70 | A film that flies to the claw while its name appears | half, admitted | c46 stays a guess; w19 needs `.mp4` |
| 76 | Open the wing cases and show the folded wings | half, admitted | p107: "`tilt=` turns a part out of the page by its depth; what comes into view is a hole for `draw`" |
| 77* | Only half as even: a slider from *as it lay* to *posed* | half | L436: "**The strength of a move is how far the joints go**, never two legs shown at once" |
| 78* | The straightened antenna passes over the eye and under the leg | half | L437: "Its depth says what it passes over; `over=` and `under=` overrule it" |
| 79 | Scale rows back on a bald patch of a butterfly | half, admitted | a65 stays open |
| 80 | Push the shell with a finger; the head three in a hundred wider | half | L436: "`joints=` also takes a field of shifts, two numbers a pixel, and everything follows it in the same way" |
| 85 | Forty beetles in one drawer, each with its own light | half | L399: "With `inside=` it measures that part" |
| 86* | A flower opening, thirty stacks in thirty days | half | L515: "`S.passes[2]` opens as a stack of its own, on the shared canvas". `how=` (w18) is explained nowhere |
| 87* | Stop the capture when the claw is sharp in three planes | half | L506: "`peek` also reads a capture that is still running" |
| 88* | Answer an `offer` from my phone | no | w27: "`out='page.html'` makes a page to open and answer anywhere; sending it is guard 2" |
| 89 | Planes from a microscope, a phone, a scanner, or drawn by a program | no | L514: "**`stack('moss', planes=mine)` takes any arrays**, with their noise if you know it. No RAW file is needed" |
| 90* | Take one try, or one name, off the disk for good | no | L533: "never cut *by a program*. You can cut a line for good, and are told what goes with it" |

**89 is the floor at the front door.** Every step is open both ways, but only behind a stack that Strehl itself decoded
(a41, a42). One argument opens the merge to every camera there is. It needs a step: S4, or a line in S3 for a window.

**What gets in the way that did not before.** The marks and the limit are sound: a limit is a person's own word, tries
stay free, and *undeclared* is mended by declaring. These sentences are taste, a source or a check that reads as law:

1. **L442**, "A cover adds or removes no vein, joint or hair." → "Unless you mean it to, a cover adds or removes no vein,
   joint or hair."
2. **L448**, "*Even the pose, never the pattern:*" → "*Advice: even the pose before the pattern.*" He wrote "make it more
   symetrical", and may want the pattern too.
3. **L488**, after "until you fill it", add: "A title, a poem or an ornament states nothing and needs no source."
4. **L706**, "A drawn part needs a blind eye." → "For a drawn part a blind eye is the best judge. Nothing waits for it."
5. **c105**, "and a person overrules any" → "and a person or an agent may break any".
6. **L533**, "on disk, never cut" → as at 90. It protects the person from programs, and now also binds the person.
7. **L727**, after the sixty, add: "Thirty more, from composition to other people's cameras: 13 served, 14 by half, 3 not
   at all", with the new count if words above are taken.

**Doubts.** 77, 78 and 80 rest on parts that nobody has moved in Strehl. 89 may meet a merge that wants the sensor's own
pattern: for the engine's reviewer. The wishes and the verdicts are again by one hand.
