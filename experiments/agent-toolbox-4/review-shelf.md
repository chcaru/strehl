# Review R2 of toolbox 4: the shelf

Read: `docs/proposals/2026-12-agent-toolbox-4.md` at 1b35b42c7 ("text"), its five side files, the owner's
notes. **Bias:** section 12 is built from my own note, `shelf.md` ("note"). Where the note was wrong too, I
say so. Nothing was rendered or built. I ran the search over my 28 draft cards with the text's own queries,
and read the developing agents' programs.

## Verdict: FIT AFTER THE CHANGES LISTED

The shelf is a full station of the design, and the ladder has its middle rung. The bar to put a tool on your
own shelf is as low as asked: one sentence, nobody's leave. Four things would still keep the drawer shut, and
each is mended by a sentence or two: nothing outside the shelf points to it, nothing ever suggests `put`, its
first stock breaks its own entry rule, and its build step leans on two others that it does not name. The
search serves "might be applicable or aren't sure" in words, but the printed example is not what a search
gives. The bar for other people is stated, but "fast" has no number.

## Findings

1. **The pointer to the shelf stands on the shelf.** Text 554: "When a measure reads low, its answer ends
   with one line of the shelf." The measure is `referee`, and this design made `referee` a shelf tool (555 to
   557). So an agent sees the pointer only after it has opened the shelf. The pointer must come from calls
   that everybody makes: `w.why`, `look(beside=)`, `offer`. (VERIFIED.)
2. **Taking is prompted once, giving never.** By my count, tools are used when the page that starts the work
   names them (note, F1). Section 3 names `shelf` once, at line 92, after the first try. It never names `use`
   or `put`, and "When you hand over" (113) does not mention what the agent wrote. The owner's "big flywheel"
   is missing from the one page that a fresh agent reads. (VERIFIED.)
3. **The first stock breaks the shelf's own rule.** The shelf "lies in the repository" and "opens full" (518,
   555). But a Python tool that makes pixels needs "a fast form beside it" before it goes to everybody
   (`tool-card.md` 46). Eight of the 20 tools of the first stock are such tools: `parts`, `pure`, `roll-off`,
   `outline`, `dust-list`, `light-map`, `mend`, `peel-glow`. None has a fast form. Read strictly, the shelf
   opens without its best tools. The note has the same hole. **The way out:** the owner's two sentences speak
   of two doors. "In the repo, loaded on demand" is for tools that "aren't core engine features yet"; "at or
   nearly on par with the engine's standards" is for what other people get. So a tool enters the repository
   when its code has been read, marked *slow*, and enters the *installed* Strehl when it is fast. "Fast"
   needs a number. (DERIVED. The two doors are my reading of him; one word from him corrects it.)
4. **The search example is not a search result.** Text 536 to 541 prints "nearest three of 28": `flake-rank`,
   `glint-ring`, `pure`. My script on the 28 draft cards gives `flake-rank`, `things-tree`, `strike-reject`
   (MEASURED). The note printed the same invented answer without saying so. That fault is mine. "try: 0.2 s"
   was measured by nobody. Page one's "dust on a dark shell" (24) finds two pickers that took the eye and
   hairs of the scarab for dust, then the haze rule; the tool that covers dust comes fourth (MEASURED).
5. **A tool can come first because it did harm.** "mirrors turn pale like plaster" brings `fade-to-white`
   first, the very tool that turned rose mirrors to plaster; the cure comes second (MEASURED). The harms are
   searched on purpose, since that raised the hits from 14 to 16 of 21.  So the answer must say which half
   matched.
6. **`shelf(w)` can try about five of the 20.** `haze`, `strikes`, `parts`, `pure` and `roll-off` need no
   typed place, mask or whole render. The others need a seam, points, a list, another stack or an older
   engine, or do not change pixels (DERIVED from the cards).  The "surest search" (561) has a small reach,
   and must say what it could not try. It also needs a way in for a finished picture: eight tools work there,
   and `w` is a place in the merge.
7. **Five states of the first stock break the text's own words** (543 to 546). `outline` is "carried, in
   three different forms": three programs, each *new*. `roll-off` and `haze` list a harm on another animal
   and read *carried*, where the word is *mixed*. `plant` is "scripts" and `hunt` is "weak"; neither is a
   state. (VERIFIED, `tool-card.md` 59 to 80.) Also nothing says **where the file lies**, so tonight nobody
   can take one.
8. **The tools are not loose yet.** `parts`, `pure` and `roll-off` are stretches of one function of about 40
   lines, `pixel()` in the Cyphogastra's `grade.py`, with shared numbers. Its 173 lines are a copy of the
   black beetle's 174, with 19 lines changed (MEASURED by `diff`). So "28 draft cards" are 28 *descriptions*.
   M2 does not count the work of cutting them free.
9. **M2 does need something from somebody.** Text 659 says that M2 "needs nothing from anybody". Its test is
   that the "row writes itself". Rows come from recipes (S2) "when a picture is kept" (`keep`, P2), and a
   picture tool is put on by `layer` (P2, "the longest here"). In the list for one builder it stands sixth.
   The page, the search and `use` need none of that and take days. So M2 should be cut in two. (DERIVED.)
10. **Where a row is written is open.** Cards lie in the repository; agents work in many working copies, and
    other people in theirs. A row written into `shelf/pure/card.toml` makes a changed file in one copy and is
    seen in no other. Rows must lie in the person's own folder, by the tool's hash, and be joined to the card
    when it is shown. The note missed this too. (DERIVED.)
11. ***Carried* is the agent's word about itself.** A row is written when a picture is *kept*, and `keep` is
    the agent's own call. Text 67 says that what an agent measures as a gain "is a proposal, not a gain".
    `offer` holds the person's answer. The row should carry it. (ARGUED.)
12. **"Back to the shelf" saves a patch that will not fit.** Of 15 engine patches 7 went stale within six
    days (315). Yet a refused switch comes down as code on a card, and `flake-rank` already says CANNOT RUN
    HERE. The text has the cure in section 7, the built engine kept by its fingerprint, and does not use it
    here. One limit is missing in both places: a built Strehl holds a decoder under the LGPL, so the program
    alone may not be handed on (`AGENTS.md`, `docs/raw-decoder-notice.md`; VERIFIED). The change as text may.
13. **Harmful but precious tools fell off the list.** Toolbox 1 opened with the contrast floor: refused for
    all, right, in a replay, for the glint discs behind one dragonfly wing. It is the clearest case for this
    shelf, and no file of toolbox 4 names it (VERIFIED by search). The veil at a depth step, `even-planes`
    and `lantern` are gone too.

**Lost from the note, and needed:** `put` turns typed numbers into handles and leaves the animal's typed
places behind (without that a tool serves one animal); it shows the nearest cards first; the installed Strehl
carries the shelf; who makes the signature.

## Exact changes (lines are of the text unless a side file is named)

1. **92**, after it, add: `t = use('mend')   # take it, change it, or only read it` and move `shelf() # one
   page: what others have learned. Read it once` to directly after line 86.
2. **113 to 114**, add at the end: "What you wrote and would write again for another animal goes on the
   shelf: `put(skin, 'a dark shell that should look deeper')`. One sentence is enough."
3. **554**, replace by: "2. **The core calls point to it.** When `w.why` names a fault, or `look` finds a
   worst place, the answer ends with the nearest line of the shelf. When you `offer` a picture that holds
   code of your own, it ends with the `put` that would keep it."
4. **517 to 518**, replace "It lies in the repository, is loaded only when named, and is found by a search on
   this PC." by "It lies in the repository, and once it is fast in the installed Strehl too. It is loaded
   only when named, and is found by a search on this PC."
5. **527**, after the code block, add: "*Applied like your own:* `layer(S, t)` for a picture tool, `fold(w,
   rule=t)` for a rule, `fold(w, **t)` for a recipe's lines. A page is printed, to be read."
6. **523**, replace the comment by `# try here every tool that can run: one sheet`, add the line `shelf(bar,
   at=(3168, 6575))   # the same on a picture`, and in **561** replace "The surest search is to try." by "The
   surest search is to try. About five of the first 20 tools can be tried with no more help; the sheet names
   the others and what each lacks: a mask, a point, a whole render."
7. **536 to 541**, print what the search gave: `flake-rank` as it stands; then `things-tree  mixed. Every
   bright scale as a thing with a size. Finds nothing dark.` and `strikes      carried. Coloured dots from
   one shot. Another fault.` Drop both "try" times.
8. **543**, before "*Its states:*", add: "If your words match what a tool *harmed*, its line begins MADE THIS
   WORSE. 'Mirrors turn pale like plaster' finds first the tool that once did it."
9. **531 to 533**, after "on which engine it last ran.", add: "`put` turns typed numbers into handles, leaves
   the first animal's places behind, takes out paths and private names, and shows the nearest cards: a new
   tool, or a row on one of these?"
10. **549**, replace "were used by about twenty lanes each" by "are named in the records of about twenty
    lanes each". I counted names (21 and 18 lanes and reviews), not use.
11. **563**, after "read first.", add: "The rows lie in your own folder, by the tool's hash, and are joined
    to the card when you read it. They go out only with a tool that you send."
12. **566**, after "A no is kept.", add: "A yes makes a branch with the folder, its card, its small test and
    its licence, ready for the project's door. Your Strehl signs it with a key that it made for you."
13. **603 to 604**, replace "So a tool that makes pixels needs a fast form before it goes to other people.
    One that only looks may stay slow." by "So there are two doors. Into the repository goes any tool whose
    code has been read, and it says *slow* if it is. Into the Strehl that other people install goes a tool
    that makes pixels only when it is fast: under a twentieth more on a render, or a screenful in a tenth of
    a second (guesses, to be set by the first five tools). One that only looks may stay slow."
14. **581**, replace "Its harms, on its card, before the code leaves main" by "Its harms, on its card, before
    the code leaves main. Rewritten as a rule if it can be; else with the built engine that last ran it".
15. **314 to 316**, add at the end: "The built program stays in your house, because of the decoder's licence.
    What is sent is the change, as text."
16. **656**, replace by two steps. "**M2a** | The page, `shelf` by words, `use`, `put`; five tools cut loose;
    the line in `AGENTS.md` and in every brief | 28 draft cards, a search of one page | days | A fresh agent
    on a new animal, told nothing more, takes a tool and changes it. With none named, a render reads no file
    of the shelf and gives the same bytes." and "**M2b** | Rows from the recipes, `shelf(w)`, own folder and
    repository joined | S2, P2 | days | A row writes itself. If after five animals no tool was taken twice,
    the last agent's folder was enough."
17. **659 to 660**, put "M2a" for "M2", and add "M2b on S2 and P2". **662**: "P1, S1, M2a, P2, M1, S2, M2b,
    S3, P3, S4, P4, S5, M3, S6."
18. **`tool-card.md` 24 and 30 to 32:** give the row `chosen = true`, and add: "`chosen` comes from the
    person's answer to `offer`. *Carried* alone means only that an agent kept it."
19. **`tool-card.md` 45 to 46, 54 to 80:** the heading "Before it goes to everybody" becomes "Before the
    installed Strehl carries it". Add a column "File today". Mend the states: `outline` *new, three
    programs*; `roll-off` and `haze` *mixed*; `plant` and `hunt` *new*. Say once: "`parts`, `pure` and
    `roll-off` are still stretches of `pixel()` in `cyphogastra/code/grade.py`." Add four rows:
    `contrast-floor` (glint discs behind a wing; refused for everybody: harms the weevil and a scarab);
    `veil-seam`; `even-planes`; `lantern` (a warning: halo, red legs).
20. **`words.md` 27:** explain `took=name` or delete it. Nothing else in the six files uses it.

## What I could not check

- Whether a fresh agent opens the shelf. M2a's "done when" is the test.
- The search counts are mine alone: I wrote the cards, the answers and this check.
- Which tools `shelf(w)` can truly run was read from cards. The times of `strikes`, `parts` and `pure` on a
  window are known to nobody.
- Whether reading the code at the repository's door can be kept up. It is a person's time.

## Second look (head 555de9426, 720 lines)

**Verdict: FIT AFTER EIGHT SMALL SENTENCES.** None changes the design. Lines are of the new text.

**The twenty changes.** Made: 2, 3, 5, 6, 7, 8, 9, 11, 13, 15, 16, 18, 19, 20. Met in other words: 1 (another
tool in the example), 4 (the two doors say it), 10 (the claim is gone), 12, 14 (the built engine stands in
`tool-card.md` 55). Not made: the order in 17, by the root's ruling; its dependencies are in (692).

**Would it be opened, and added to?** Opened: yes, as far as my finding reaches. The first page now names
`shelf`, `use` and `put`, `shelf()` stands before the first look, and `w.why`, `look` and `offer` point to it.
Added to: likely, since `offer` ends with the `put`. But no build step owns those pointers, and no test asks for
a `put` (change 8).

**The printed search.** The first two lines are what the search returns. The third is a tie: `strikes` 2.55
against `fade-to-white` 2.52, and the other way round by a hair in `find.py` as committed (MEASURED). My review
named one of the two without saying so.

**What the revision broke.** The new rule "a tool whose harm fits comes last" was my suggestion taken one step
further. I tried it on the 21 complaints that have a fitting card (MEASURED, my own cards again):

| Rule | Right card in the first three | "mirrors turn pale like plaster" finds first |
| --- | --- | --- |
| harms searched, no demotion | 16 | the tool that did the harm |
| any match in the harm goes last | **6** | a tool that has nothing to do with it |
| last only if the harm fits *better* than the answer | **17** | the cure |

**Exact changes**

1. **578** and **`tool-card.md` 106:** "Such a tool comes last" becomes "When its harm fits your words better than
   its answer does, a tool comes last". In 106 the same condition in place of "whose *harm* fits the words".
2. **574:** `strikes      carried.` becomes `strikes      helps some.`, as its card says (`tool-card.md` 85).
3. **593** and **`tool-card.md` 109:** 246 switches do not go on a page of 60 lines. "Every engine switch that
   changes pixels is found by the search too; the page itself names only `S.switches`."
4. **120**, add the comment `# it asks for two points on the seam first`. The program turns on two typed points.
5. **`tool-card.md` 78:** the file is `D/cyphogastra/code/looks.py`; `light_map.py` only draws the map as a figure.
6. **`tool-card.md` 92:** `even-planes` is not "a patch taken from two far planes". It is "Scratches on a black
   shell, lost in the glare of a bright ridge beside them": each plane's own glare is evened before the merge.
7. **`tool-card.md` 70 to 97:** the printed search names `things-tree`; add its row (`material/tree.py`, round 3).
   `lantern` is "failed", which is no state: "new; helped no animal".
8. **685:** add to the step "the pointers in `look`, `w.why` and `offer`", and to its test "and puts one back".
