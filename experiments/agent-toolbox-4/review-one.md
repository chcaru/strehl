# Review R4: is it one design?

By the author of lens D, of `docs/proposals/2026-12-agent-toolbox-4.md` at 1b35b42c7 ("F") and its five side
files. F:130 is a line of it. VERIFIED here means read in the text or, where a file is named, in the code.

## Verdict: FIT AFTER THE CHANGES LISTED

It is one design: one principle, one address, one ladder, one history. The sixteen calls agree between the
text and `words.md`. It has 8,607 words where the third round had 15,199 (MEASURED), and it is no longer about
process. What is left: words that do two jobs, a few places where the text disagrees with itself, and one
promise, the owner's own check, whose build step does not test it.

## The findings, the heaviest first

**1. The owner's check is promised in section 10 and hardly tested in section 15.** VERIFIED. "The check is
that everything is revisible by the human." P2 is done when one step of twelve comes out after a restart
(F:651). Nothing tests that the person's undo leaves the agent's step alone, or that a step of the merge comes
back. Three smaller holes:
- *Taking back an undo* is not mentioned. Strehl has it today (`edit-workspace.rs`, 1263, `can_redo`).
- *Hold a place*, a key of round two, is gone, and `carried-over.md` does not say so.
- Strehl's own Relief moves half the picture for one healed dot (F:340). `p.once` cures that for an agent's
  layers and not for Relief. Then "the three places that moved most" (F:450) shows noise (DERIVED).

**2. "The same for you, without an agent" has no build step.** VERIFIED. F:471 to 475 promises a click that
opens a place's planes as "the first thing it gets". No row of section 15 holds it, nor the shelf inside the
desktop. `wishes.md` 48 points at "S2 to S4, P3", where no row mentions a hand.

**3. The shelf breaks its own rule on its first day.** VERIFIED. A tool that makes pixels "needs a fast form
before it goes to other people" (F:604; `tool-card.md`, 46). M2 opens the shelf "full" (F:656). Of the twenty
tools listed as first stock at least seven are Python that makes pixels: `parts`, `pure`, `roll-off`,
`light-map`, `mend`, `peel-glow`, `dust-list`. And the ladder's rung 3 asks for "a card" and no more (F:578).

**4. Five words still have two meanings.** VERIFIED.

| Word | One meaning | The other |
| --- | --- | --- |
| **`at=`** | a place, always (`words.md`, 4) | a position in Develop: `layer(..., at='light')` (F:331) |
| **mixed** | light taken from several places (F:485) | a tool that helped some and harmed others (F:543) |
| **rule** | the agent's lines inside the merge (F:156) | "the haze rule", a switch of the engine (F:291); "the colour rule", a layer (F:564) |
| **switch** | "a setting of the engine" (F:157) | the on and off of every step (F:23, 98, 334, 373, 435) |
| **light** | linear light, never a measurement (`words.md`, 73) | `peek().light`, in stops (F:390); `p.light` in a layer that stands after the curve |

"A rule and the haze rule exclude each other" (F:291) is the sentence where the reader falls.

**5. `draw` is defined against its own use.** VERIFIED. "Lays in what no shot shows" (F:148), but its first
source is "another plane" (F:375), which a shot does show. That light is *chosen*, not *drawn*.

**6. When does a try become a step?** The text never says it. `fold(w, ...)` is a try. `fold(S, ...)` seems to
be a step ("once you like it", F:93), but section 7 calls both the same thing.

**7. The recipe cannot hold the order of its steps.** VERIFIED. It is "the list of its steps" (F:453). In TOML
`[[layer]]` and `[[draw]]` are two lists, so which came first is lost, and step 7 has no number. The example
also has no line for a changed engine, which F:314 promises.

**8. An agent cannot find the switches.** VERIFIED. Page one types `haze='relative-contrast'`. No call lists
the switches or says what each is for. The register counts 246 (`evidence.md`, 54).

**9. `inside=` wants a mask, and "mask" is never explained.** `legs`, `mirrors`, `claw` come from nowhere.

**10. The table under "What to type tonight" is broken.** VERIFIED: the empty line at F:130 ends the table, so
its last two rows show as raw text with bars. `check.py` does not see it, since it restarts at an empty line.

**11. One wish slips past the owner's decision:** an untimed switch is for one photograph, "never a default".
`wishes.md` 60 has the agent put its unfinished rule "into each new recipe". A line in every new recipe is a
default by habit. Section 13 keeps the decision word for word.

**12. A whole photograph handed to somebody else** ("sharing per stack", his third note) has no paragraph, and
`carried-over.md` does not say why. Only single tools are shared.

## What I had listed as lost

| Restored | Restored by half | Not there |
| --- | --- | --- |
| the principle, word for word; an undo for each author; tries and refusals kept; versions with two parents; "it went wrong here"; limits at the rig; look before the long capture; `why`; compiled code; an engine of one's own; a drawing model; a real Develop section; a window that outlives an engine build (F:690) | `hunt`, on the shelf with its weakness told: right. A measured number written down: layers yes, Relief no | hold a place; what leaves with a shared stack |

Left behind with a reason: score, stake, jury, quotas, kept planes. Seven guards where I had five: the two
added ones ask nobody. But `words.md`, 79 calls a guard "the only thing that asks".

## As the owner reads it, on a phone

- **He will read** sections 1, 2, 10 and 16, and enjoy them.
- **He will skip** the table of section 13, the paragraph on how well the search works (F:559), "Where it
  sticks" (F:587), section 15 after "One list" and the rule 51 and 52 paragraph (F:688).
- **Words that stop him:** "the last clamp" (F:208) before anyone said what a clamp is; "bar", for the plain
  picture; "sensor steps"; "register"; "the project" as the one who says yes (F:579), since he is the project.
- **Timid:** nothing that matters. **Process:** nearly gone; F:625 ("before the calls are frozen") may stay.

**Is page one enough to begin from?** For the way of working, yes. As a thing to type, no: it does not say
that its calls do not exist yet, it uses `bar`, `skin_a`, `skin_b` and `deeper` without making them, and it
promises that all can be switched off without showing `keep` or `undo`.

## Exact changes (twenty)

1. **F:130.** Delete the empty line inside the table.
2. **F:82, before the code.** Add: "*None of these calls is on main yet. What to type instead stands below.*"
3. **F:87.** "look(S, at='whole')  # the plain picture. First write down what it does well" becomes two lines:
   "plain = develop(S, layers=False)  # Strehl's own picture: what you have to beat" and "look(plain,
   at='whole') # first write down what it does well". In F:177 `bar` becomes `plain` too.
4. **F:98 to 100.** After `layer(...)` add "keep(S, 'deep')  # a name for this version", then "undo(S)  # take
   my last step back; the person's stand". The last line becomes "offer([plain, 'deep', 'light'], ask='Which
   would you keep?')", and `words.md`, 26 allows a kept name.
5. **F:157, the nouns.** "a *switch* a setting of the engine" becomes "an *engine switch* a setting of
   Strehl's merge. Every step can be switched on and off. A *mask* says where: an array from 0 to 1, or a line
   of points, from your code, from a brush in Develop or from the shelf. The *plain picture* is Strehl's own,
   with no step of yours".
6. **F:331, 336, 337; `words.md`, 19; `wishes.md`, 43.** `at='light'` becomes `before='curve'`, and
   `at='picture'` becomes `after='curve'`. The later wish then needs no new word: `before='grain'`. Add:
   "after the curve `p.picture` stands in place of `p.light`".
7. **F:390; `words.md`, 21.** `p.light` of a peek becomes `p.exposure`. `words.md` also gets the four things
   it does not list: a layer's `p.light`, `p.whole`, `p.once`, and `S.where`.
8. **F:539, 543; `tool-card.md`, 26, 67, 71, 74.** The tool's state "mixed" becomes "**helps some** (harmed
   others, named)".
9. **F:219, 291, 292, 481, 645 and the side files.** "the haze rule" becomes "the haze switch". F:291: "**The
   first thing to mend: your rule and the engine's haze switch exclude each other today.**" F:564: "The colour
   rule" becomes "The colour tool".
10. **F:208.** "so the last clamp wrote" becomes "so the last clamp, a floor at the darkest plane, wrote".
11. **F:275.** Add at the front: "**On a window `fold` is a try. On `S` it is a step of the photograph**, with
    a switch like any other; `S` looks from then on as merged last."
12. **F:148; `words.md`, 20.** "Lays in what no shot shows, and marks it" becomes "Covers or completes a
    place: from another plane, a twin, near by, or a model. It marks which: *chosen*, *moved* or *drawn*".
13. **F:456 to 464.** One list in place of two: "[[step]]  n = 6  kind = 'layer' ..." and "[[step]]  n = 7
    kind = 'draw' ...", and a line "[engine]  from = '42ced7a0f'  change = '43 lines, a1c4...'  built =
    'be80...'". F:454, add: "A step keeps its number for life."
14. **F:438, end of the bullet.** Add: "An undo is a line as well, so it can be taken back. *Hold* a place,
    and no later step touches it until you let go."
15. **F:651, done when.** "You and an agent each make six steps, one of them in the merge. After a restart you
    take back your last, and then the agent's merge. Its other steps stand, and the picture is the same as if
    the two had never been. With Relief on, one covered crumb moves only the pixels round it." The half about
    the merge may wait for S2.
16. **Section 15, a row after M3.** "**M4** | **By hand:** click a place and walk its planes; paint a plane or
    a gain; the shelf in the desktop | The depth brush | weeks | You mend one pit with no agent". In the list
    for one builder it follows S4. `wishes.md` 48 points at it.
17. **F:578, rung 3; F:656; `tool-card.md`, 56.** Rung 3 needs "A card. For other people also a fast form, if
    it makes pixels". M2: "The switches, the pages and the tools that only look open the shelf in the
    repository. Slow tools that make pixels open on your own shelf, and move when they are fast."
18. **F:524 and 526.** "loaded now; its name and hash go into the recipe" becomes "loaded now, nothing changed
    yet". Add the line "layer(S, t, inside=mirrors)  # now it is a step, and the recipe names it". After F:527
    add: "**Every engine switch has its line on the shelf too**, so `shelf('veil on dark skin')` finds it."
19. **F:501 and 579; `words.md`, 79.** Guard 4: "A default or a control: the checks, then one yes. Code on
    main that is off: another agent's review". Rung 4, who says yes: "another agent". "The only thing that
    asks" becomes "a stop where undo ends". `wishes.md` 60: "the agent tries it on each new stack at one
    place, and puts it into that recipe if it helped there".
20. **F:570, a paragraph after it; `carried-over.md`, 16.** "**A whole photograph can go too:** its recipe,
    tools, masks and pictures, with the shots or without. You see the list before *Send*. Who opens it sees
    the picture at once, and nothing of yours runs until they trust you." In the side file "Decided in round
    two" becomes "Recommended in round two; question 2": round two only recommended it (line 59).

## What I could not check

The figures (R5's work); whether a fresh agent can begin (R6's); what a rename costs the two prototypes.

## Second look, at 555de9426

"G:200" is a line of the revised text. Read only; `check.py` passes. **FIT FOR THE OWNER, once the eight small
changes below are in.** None needs another review.

**The twenty changes.** Made: 1 to 9, 11 to 16, 18 to 20. Met in other words: 10 (the clamp stands among the
"six words of the engine", which is better) and 17 (two doors in place of my own shelf only; section 12, rung 3,
M2a and the card agree, so the contradiction is gone). Not met: none. One "haze rule" is left, `evidence.md`, 134.

**Still one design?** Yes. The seventeen calls agree between the text and `words.md`, and the five double words
have one meaning each. Of the additions only `range` doubles: Python's own `range` stands twelve lines above it.
Three sentences now break the new rule "on `S`, `fold` is a step" or the word "plain" (1 to 3 below).

**P2's test and working by hand.** Both are there. P2 tests two authors, a merge step after a restart, an undo
taken back, a held place and Relief. M4 is a row, with a person who mends a pit and takes it back.

**On a phone.** The text grew from 8,607 to 9,484 words (MEASURED), and section 1 kept its plainness. Section 3 is
now a session for an agent, and the owner will pass over its code; it says at the top whom it speaks to. The six
words are the best addition for him. What I would move is `placebo`: section 7 explains it, page one only drops it.

**The eight changes.**

1. **G:200.** "look(fold(S), beside=S)" compares the photograph with itself, since `fold(S)` is already a step.
   Make it "look(S, beside='plain')".
2. **G:109 and 119.** 'even' grows from 'plain', which was kept before the pit rule, so it loses the mended pits
   without a word. After G:109 add "keep(S, 'mended')"; G:119 becomes "T = stack('cyphogastra',
   version='mended')  # begin again from there".
3. **G:167; `words.md`, 19.** "The *plain picture* is Strehl's own, with no step of yours" gets: "in the merge or
   after it". `layers=False` "for the plain picture" becomes "without layers; the steps in the merge stay, so
   keep the plain picture before the first of them".
4. **G:107 and 108.** Move the `placebo=24` line into the code of section 7; G:108 becomes "look([a, c], ...)".
5. **G:314, 321, 322, 674; `words.md`, 82; `carried-over.md`.** The rule's function `range` becomes `bounds`.
6. **G:260.** `sum`, In: "S4" becomes "S3, whole S4", as S3 says (G:674).
7. **G:620; `evidence.md`, 134.** "card and processor agree" becomes "graphics card and processor agree", since
   a card is a tool's page one row above. "The haze rule" becomes "the haze switch".
8. **G:38.** Delete "No tool ever returns less than the array." `renders`, `lost` and a page on the shelf do.

## Third look: pass A

At 5a20b403d. **Fit once fourteen changes are in; 1 to 4 are structural.** It is still one design: one address,
one history, one ladder. "T:487" is a line of the main text.

**`compose` earns its place.** `layer` changes the photograph, `look` shows and forgets, `offer` asks. None of
them holds a page that a hand rearranges and code draws again. Plate and separation are one list of panes, as the
owner guessed, and the free pen keeps the category open.

| Could be confused | Kept apart? |
| --- | --- |
| layer, pane | By T:487, but not for a pane that *is* a step: T:484 brings the photograph into the pile (change 1) |
| pane, a wing's clear cell | No. T:415, T:747 and two side files say "pane" of glass (7) |
| part, mask; part, `parts` | No. T:205 needs joints, but a label hangs on a part without any (5). `parts` is also a tool (6) |
| pass, stack; field, part | Yes, T:185; yes, T:205. But a plane's number does not say which pass, and mixing has no call (4) |
| mark, source | Yes: light and steps carry marks, words carry sources, T:488. But *moved* is a mark and an answer of `lost` (8) |
| `draw`, the pen, *drawn* | No. T:429 has `draw` move a leg, "not drawn"; T:439 takes a plane, "not drawn at all"; and outlines are drawn with the pen (2) |
| step, `S.steps` | No. T:164 lists clamps and gates; the photograph's steps come from `S.panes()` (3) |

**The changes.**

1. **T:479, new sentence, and `compositions.md`, "What a pane has".** Nobody says what switching off a *step* in a
   separation does to the photograph. Add: "Switch off or take out a step there, and the page shows the picture
   without it. The photograph stays as it is, until you press *take it over*: then it is an undo like any other."
2. **The call `draw` becomes `retouch`**, everywhere; the mark *drawn* stays. The owner says "drawing" for
   outlines and "touchups" for this. T:177: "Covers, completes or moves a part, and marks how". T:486: "`retouch`
   makes a layer that covers or moves". The part's heading becomes "Retouch".
3. **`S.panes(show=)` becomes `S.steps(show=)`**: T:471, 481, 750; `compositions.md`; `words.md`. T:163:
   "`S.switches` prints every switch that `fold` takes, and what `without=` can take out".
4. **Passes, T:514 to 523.** After "`S.passes` lists them" add: "Planes are counted through, so plane 131 may be
   the first of the second pass." Add the call: "`fold(H, mix={'harsh': calm, 'crossed': 1 - calm})`: each pass is
   merged, then mixed by these masks". In `words.md` it replaces `how=`, which nothing explains. T:522: "New shots
   join a stack as a pass with a name". Three doors for one thing become one.
5. **T:205; `words.md`, "part".** "A part is a mask with joints" becomes "**A part is a mask with a name. It may
   have joints**".
6. **The tool `parts` becomes `split`:** T:387, 390, 391, 412; `tool-card.md`; `carried-over.md`, 44.
7. **T:415** "a pane of glass" becomes "clear glass"; **T:747** "Clear panes" becomes "The clear cells". The same
   in `assumptions.md`, 15 and 68, and `tool-card.md`, 74.
8. **T:171, 256; `words.md`, `lost`.** The answer "it moved" becomes "*not still*: near shots differ".
9. **`parts.md`, 18.** `on=foot` becomes `on='beetle', at=foot`. `on=` is always a pane, `at=` a place or a part.
   `compositions.md`, "Where", says the same. A beetle may lie on one page twice.
10. **T:13.** "Do to it whatever you can write" becomes "Do to it, and lay over it, whatever you can write".
11. **Section 8, 112 lines, about 17 fewer.** T:407 to 419 go to `tool-card.md`, which has the same nine rows.
    Keep their names in one sentence, and one more: "The ground's own light comes off everywhere first; then an
    outline cuts." T:446 to 453 become: "Tried at full size: one torn foot completed, six legs in one pose, 0.8 %
    drawn, 15 % moved. *Even the pose, never the pattern.* An eye judges it that is not told which is which." The
    rest is in `parts.md` already.
12. **T:741, S4's test.** `lost(at='grid')` "names no place where the mix shows less" cannot pass (DERIVED): a mix
    leaves out glare on purpose. Make it: "On the first mix it names the hairs and pits that you missed; on the
    mended one it does not."
13. **Tests that beetles alone would pass.** T:748, P4: "ten blind pairs" gets "from two subjects, one no beetle".
    T:743, S6 claims one shot a plane and does not test it: add "a stack of one shot a plane keeps more grain
    restored than not, and its black ground is not lifted". T:749, P5 tests only plates: add "With the pen alone
    an agent makes a drawing that is neither plate nor separation, and a hand changes it". P6 can fail as written.
14. **T:533 and T:556.** A page has its own file and its own undo, and the return screen does not know it. Add "A
    page has a history of its own, and the photograph's names it", and in the line: "one plate changed".

**Doubts.** The picture the owner likes best came from two passes, and passes are S4, twelfth of seventeen for a
lone builder. One master laid on another as a layer needs only P2; say so there. Whether a label can follow a
moved part is untried, and P5 comes before parts have joints: its first pointers hang on places.

## Last look

**Fit for the owner once the eight small changes below are in.** At 22fcce914. "T:213" is a line of the main text.
Read only; `check.py` passes. Nothing structural is left.

**The fourteen:** all made. The four structural ones are as I meant them. The separation is a page, with *take it
over* as one step (T:487). `retouch` stands everywhere, and no `draw(` is left. `S.steps()` holds the photograph's
steps, and what `without=` removes is a *link*. Planes are counted through the passes. The mix has two ways that
do not compete: a layer in the picture (P2), and `mix=` in the merge (S4), by one mask.

**The new words.** `along=` always takes a line, `plant=` and a painted answer fit where they stand, and *hunt* is
a use of `look`, no new call. Three collide: `mirror` (1), *frame* (5), and `on=` in the body (4).

**One design?** Yes. No call was added, each addition lives in a call that was there, and "lay over it" lets the
top sentence cover plates and pages. **The order** holds: the owner's favourite mix comes fourth, at P2. The new
tests of S7, P3, P5 and P6 can fail. One of P1 cannot (7).

**The eight changes.**

1. **The field `mirror` becomes `shine`:** T:307, 540, 764; `words.md`; `inventions.md`, 86; `carried-over.md`,
   92. T:389 makes a *mask* with `field(S, 'mirrors', ...)`, one letter away, and `parts.md`, 51 has a function
   `mirror()`. T:541 already says "the shine alone".
2. **T:213.** "The master's, or the posed picture's, once a part was moved; it says which." Two typed numbers
   cannot say which. Make it: "**Always the master's when you type it.** After a move `S.where(picture, x, y)`
   turns a place read off the posed picture into one."
3. **T:204.** After "the map of all parts" add: "Each part you name is in it; `field(S, 'body', {...})` names many
   at once". Else there are two ways to make a part, and nobody says that they meet.
4. **`parts.md`, 34 to 36.** `on='shield'` becomes `hangs_on='shield'`. On a page `on=` is always a pane, and the
   recipe says `hangs_on` already.
5. ***Frame* is now the turn and crop, and "one shot" is ruled out.** T:225: "It is sharp in this shot." T:245:
   "about thirty views", and "beside each view". T:604: "runs again at the old addresses".
6. **`tool-card.md`, 100.** The row `hunt` is a second way to say `look(S, at='all', plant=24)`. Its state becomes
   "gone up: now an argument of `look`". `wishes.md`, 6 names the call.
7. **T:762, P1.** "Is told what it missed" passes with nothing found. Add: "An empty list scores 0 of 24, and the
   exported file holds none of the planted faults." T:769, M1: "a mask at the right place" becomes "the mask that
   was painted, to 0.02".
8. **T:754, 762, 765.** Three additions have no build step. S1 gets "`look(w.planes, along=)`", P1 gets
   "`S.frame`", and P4 becomes "`retouch`, parts with joints, and the *body*".
