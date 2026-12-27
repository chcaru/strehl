# One shared judge

Lane `tb-judge`, ledger row `agent-toolbox-judge-2026-12-26`. Labels: MEASURED, VERIFIED (read in the
code), DERIVED, ARGUED, UNVERIFIED. Python only: no code of the engine is changed.

## The fault

Every review of the last days wrote its own blind read by hand: `blind.py` of the
[second beetle](../../quality-fixes-2026-12-18/qf-second.md), `blind3.py` of the
[scarab's third cure](../../quality-fixes-2026-12-18/reviews/qf-pitcard/scarab3/rules.md),
`blindlook.py` of the [pit planes](../../quality-fixes-2026-12-18/qf-pitplanes.md), `blind5.py` of the
black joins and the decks of the glint lines. They differ in how places are drawn, in what "largest"
means, in the display, in the hidden checks and in who may see the key. So no two results can be laid
side by side, and the bench's own `blind` knows one window and no single shot.

## The rule, fixed before any code was written

The call is `judge`. These are its parts and what it will do:

- **Two pictures by name**, the first the old one. Both are masters, or finished pictures, or folds of
  one kept window. The first one's black, white, ground key and colour limit serve for both, and for the
  single shots: the second one's light is laid into a copy of the first one's file before Develop.
- **Places** stand on a grid of cells of 40 px, and all are drawn from what is SHOWN, as it is and 2
  stops brighter, the larger of the two. LARGEST: 10, by turns from the mean distance after a blur of
  4 px and from the fine distance (blur 0.8 less 2.5 px), 300 px apart. BY LOT: 10 cells of the animal,
  120 px from every other place. FLAT DARK: 4 by lot from the darker third of the animal's cells, the
  flattest quarter of those. GROUND: 3 by lot, 40 px or more outside the animal. With kept windows all
  of these lie where a window holds the shots, and OUTSIDE are 4 more by lot from the animal beyond
  them, judged by form. PICKED: what the maker names, and marked so everywhere.
- **The single shot** of a place is the plane whose fine green drawing shares most with the next plane's
  in the 48 px round it. A second one is chosen by the ring 24 to 38 px off, and shown where it is more
  than 3 planes away.
- **Alike by numbers:** a place where the two differ by no more than 3 of 255 in both displays is not
  shown. It is counted apart.
- **Hidden checks,** 4 of each: one picture twice; one side blurred by 2 px, at a place with drawing;
  one side with a false light (round, 6 px sigma, 40 of 255), at a calm place that is not bright; and 4
  places a second time with the sides changed.
- **To pass:** the picture shown twice is alike at all but one; the blurred and the planted sides are
  called farther at all but one of the eight; of the repeats no more than one turns round, from one side
  to the other. If not, there are no counts, for any part of the deck.
- **The key** is sealed. The hash of the answers is written, then the answers, then the key is opened.
  Whoever opens it before leaves a mark inside the sealed file, and the deck says so for good.
- **By numbers,** over every cell of the animal in the windows that holds drawing: the distance of each
  picture from the mean of the two shots that share most there, in noises, after a blur of 1.2 px. Told
  with it: the first picture blurred by 1.5 px more, which must come out farther at most cells or the
  numbers are not told; the cells whose difference lies mostly in glints; the grain in flat dark cells.
  (The review below showed that this check is not enough. See "After the independent review".)

## The lines, each with what must fail it

| | The line | What must fail it |
| --- | --- | --- |
| a | A twin pair is the same pixels on both sides | A twin with one code changed is found by the same test |
| b | A deck whose reader fails a hidden check gives no counts, on the page, in the sheet or in the record | A reader who always says "alike"; one who takes the blurred side for the nearer |
| c | The key cannot be read before the hash of the answers exists, and a late answer is marked for good | A key opened first, then answered; answers changed after they were filed; a search of the deck's files for the names, the places and the kinds before the answers |
| d | From the committed answers and keys of the scarab's third cure and of the second beetle the same counting gives their published counts | A key with two sides changed gives other counts |
| e | Places by lot stand on the animal; the same lot number gives the same deck | Another number gives another deck; a mask moved aside moves the places |
| f | A reader who always says "A" is nearer as often as farther over many decks, and is refused by the checks | The same reader on a deck whose checks are taken out would pass |
| g | A fresh agent with the page alone reads a live deck of the green scarab, `scarab-unset` against `scarab-cure3`, and its counts point as the reviewer's do (24 nearer, 4 alike, 0 farther of 28) | Its counts by lot point the other way, or the deck is refused |
| h | The pages are true to the code, the first screen has 45 lines or fewer, `AGENTS.md` is as it was | A reader who did not write them finds a sentence that the code does not do |

## What was changed in the rule after the code ran, and why

- **By lot is drawn first, and one of the largest may stand 60 px from a place by lot** (the rule
  said 120 px between any two). On the made animal a single changed patch had gone to the lot, and
  the largest places then stayed away from the only place that had changed.
- **Of the two planes that share most drawing the one with more drawing of its own is shown.** The
  rule, as the review of the second beetle had it, always took the first of the two. On the made
  window, whose planes stand far apart, that was the blurred neighbour at half of the places, and a
  reader of pixels then called the sharper picture the farther one at 5 of 10. On a real stack two
  such planes are nearly alike, so no result of the reviews is in doubt for it (ARGUED).
- **The false light goes on the darkest spot near the middle,** or a glint hides it.
- **The spoilt sides are A and B equally often.** In the first trial deck all four blurred sides
  were B.
- **Largest places need a difference.** Where nothing differs, none is drawn. In a picture smaller
  than 3,000 px they stand 120 px apart, not 300.
- **A blur that does not show is made stronger.** A side is blurred by 2 px, by 3 or by 5, the first
  that parts from the other by 4 of 255 (rms) at one of up to twelve places. Else a deck of two soft
  pictures would fail a reader for a blur that nobody can see.
- **By numbers a cell counts only where its two shots are alike to 0.9** (the rule had no such
  condition). On the made stack, whose 16 planes stand far apart, the mean of two shots is itself
  soft: the sharper master was nearer at 53 cells and farther at 67, while the figure's own check,
  the blurred picture, passed. With the condition 37 and 4. On the green scarab, with its fine
  steps, 1,695 of 1,696 cells of one window stay (MEASURED). `test_the_sharper_master_is_nearer`
  holds it.

## What is built

`judge(out, {'today': a, 'the cure': b}, shots=windows)` makes the deck, `d.read(answers, by=...)`
files the answers and gives the counts, `d.sheet(...)` writes the picture for the owner, and
`judge(folder)` or `judge('record.json')` opens a deck or counts it again. Beside it: `sheet` has a
head (`head=`), and the pages of `drawing` and `price` say that they want the camera's own colours.
The page of `judge` is the manual; what follows is only what does not stand there.

- **The matrix from the camera's colours to the master's** is a fit of the windows' own merges to
  the master that they follow better, whichever stands first. It is one for all windows, with the
  glints masked and the light blurred by 12 px, so that a softer merge does not change the colours.
  Fitted one by one, the three windows of the green scarab give the three large entries alike to
  0.4, 2.5 and 1.0 %, and the fit is off by 0.3 to 2.6 % at the middle (MEASURED). A window whose
  light and dark lie elsewhere is refused as one of another photograph; one that has the same form
  and is off by 10 % or more, as one whose light was changed.
- **Only the green of a plane is read** in the pass that looks for the sharp shot: a third of the
  file, its hash looked at as always. Three windows of 182 planes and four whole develops took under
  two minutes in all (one run, no timing in the sense of rule 51).

## The lines

| | Result |
| --- | --- |
| a | Held. The deck's twins are the only cards with two equal sides; one code changed is found |
| b | Held for four failing readers: always "alike", always "A", the spoilt side taken for the nearer, sides seen in twins. No table, no sheet, and the record counts to nothing either |
| c | Held. The order on disk is hash, answers, key. The search of the deck's files finds no name, place or kind before, and all of them in the record afterwards. A key opened first is told for good, in the deck, the record and on the sheet; changed answers give no counts. **It is no lock:** the program's text shows the way in, and the page says so |
| d | Held for the second beetle: all 14 published rows and all 16 checks from its key and answers. For the scarab's third cure too (24, 4, 0 of 28; 16, 12, 0 of 28), but **its key is not committed**, so its sides cannot be checked: the recount starts from the names in `blind-tell.txt`, and the committed answers hold the same words. `recount.py` prints it |
| e | Held |
| f | Held over 300 decks of 10 places: nearer at half of them, and refused each time. Without the twins such a reader would pass where all spoilt sides are B |
| g | Held, twice. See below |
| h | The author's own page was read against the code twice by a reviewer who had not written it, and used twice by agents who had only the page. The first screen has 45 lines, and `AGENTS.md` is as it was |

### Line g: two fresh readers of the green scarab

Both read `scarab-unset` against `scarab-cure3`, single shots from three kept windows, with nothing
but the page. The first made its own deck with the first form of the call; the second opened a deck
that had been made for it with the mended one, by another lot. Both passed all 16 checks (MEASURED).

| Nearer, alike, farther | First reader | Second reader | The reviewer before them |
| --- | --- | --- | --- |
| By lot | 7, 3, 0 | 6, 4, 0 | |
| Largest | 10, 0, 0 | 10, 0, 0 | |
| Flat dark | 4, 0, 0 | 2, 2, 0 | |
| All places with a single shot | 21, 3, 0 of 24 | 18, 6, 0 of 24 | 24, 4, 0 of 28 |
| The ground | 3 alike by numbers | 3 alike by numbers | |
| Outside the windows, by form | 2 better, 2 alike | 3 alike, 1 alike by numbers | |
| By numbers, cells | 3,350 nearer, 97 farther of 5,817 | 3,386 nearer, 92 farther of 5,815 | |

They point the same way as the reviewer's. The numbers differ because the places do. The reviewer
had 8 largest, 12 by lot (10 nearer) and 8 more by lot where the picture is lit (6 nearer). Here the
places by lot come from all of the animal inside the windows, dark or not, and in the dark the two
are often alike. The second reader is the stricter one: it looked again at six cards before it
filed, and two went from "alike" to a slight side. With the one of these that was by lot left at
"alike", the line by lot would be 5, 5, 0. **The windows hold 52 % of the animal**, and the places
by lot say nothing of the rest.

Both decks can be counted again from their records: `judge('reader-1.json')` and
`judge('reader-2.json')`, in this folder.

By hand the first reader wrote three short scripts, the second two: the answers and the sheet.
Neither had to work round the call.

## What the readers and the reviewer found, and what was done

The reviewer had 15 findings in the first round and seven in the second, the readers some twenty.
All of the reviewer's are mended but for what stands under "What is open". The gravest:

- **A second shot could stand in the first one's column** in a deck of two merges, where its plane
  has the lower number.
- **Answers could be taken away, and others filed after the key was open,** without a mark. Now the
  sealed key remembers the first hash: the deck is LATE for good, and its record is written anew.
- **The colours of the windows hung on how sharp the first master was**, by up to 15 % on a made
  case. The fit is now blind to it, to 0.7 % (the reviewer's figures).
- **"Only this speaks for the whole picture" was false.** The counts and the sheet now say which
  part of the animal the places by lot stand for. The first mend was wrong for two merges, where the
  rest of the animal is not seen, and claimed all of it: there it now says that this is not known.
- **The figure over all cells pointed the wrong way** on a stack of coarse steps. See `SAME` above.
  A test that the review asked for found this, not the review.
- **The sheet quoted "A" and "B"**, which nobody who sees only the sheet can know. It says now who
  they were. It also says how many places of each kind it shows, and never leaves out what became
  worse while something did.
- **A twin was no twin on the telephone:** the JPEG of the page made the two sides differ by up to
  32 of 255. The squares now stand a multiple of 8 px apart, and both sides are equal there too.
- **Nine faults that the reviewer put in on purpose passed all tests**, and three more in the second
  round. Each has a test now that fails on it (MEASURED: 21 such faults, one at a time, all caught).

The last mends, after the second round, were checked by their author only.

## After the independent review

The reviewer of the second beetle, who had asked for this call, read it at 3b471ae50: "not as it
stands". The blind read by eye was found sound. Two things were not, and each could call a harm a gain.
The mends below were checked by their author only; the same reviewer reads them next.

### 1. By numbers called a slight blur nearer

The old picture blurred by 0.7 px, and the figure of this call for it, over the cells of one window
(MEASURED; the reviewer's own figures differ by one cell):

| | Farther (right) | Nearer (wrong) | Drawn, against its shots | The figure now |
| --- | --- | --- | --- | --- |
| The scarab, today's picture | 3,188 | 229 | 0.98 times | given: 3,386 nearer, 92 farther |
| The scarab, the cure | 3,496 | 211 | 0.99 times | |
| The beetle, today's picture | 249 | 903 | 1.06 times | **withheld** |
| The beetle, the cure | 276 | 936 | 1.07 times | |
| The dragonfly, today's picture | 100 | 590 | 1.05 times | **withheld** |
| The dragonfly, the cure | 168 | 361 | 1.05 times | |

The scarab's row is of three windows, 5,815 cells; the others of one, 3,680 and 6,443. The check of
the first form, a blur of 1.5 px, passed on all of them (71 to 91 %). In this record "by numbers" had
been shown on the scarab alone.

**Why.** The measure is the mean of two single shots, and those are soft. "Drawn" is by how much the
picture's fine drawing must be weakened to fit the shots best. The finish draws the beetle and the
dragonfly 5 to 7 % more strongly than their shots, so a little blur brings them back to the measure.
The scarab is not so drawn. On the made animal, where the truth is known, the same happens as soon as
the old picture is drawn more strongly than its shots: at 1.12 times a harm reads as nearer at 347 of
371 cells and farther at none, while the old check passes at 99 %. Two other measures were tried on the
three subjects and are no cure: the sharper shot in place of the mean, and likeness of form in place
of distance. On the beetle neither called the harm one at more than about twice as many cells as a gain.

**The mend.** Each deck tries it: either picture blurred by 0.7 px must read farther at a fifth of the
cells or more, and at four times as many as nearer. Else the counts say "No figure by numbers on this
deck", with these cells and the cause. The two limits were set after the table was seen. The nearest
right case stands at 14 to 1 and the nearest wrong one at 1 to 2, so they do not decide any of the six.
The made stack's sharper master, drawn 1.03 times as strongly, gets no figure any more either.

### 2. Added grain reads as nearer

A fresh reader of the reviewer's took added grain for drawing at 11 of 24 places, and by numbers the
grain of the very shots counts as gain. Neither the counts nor the sheet said so.

- **The counts and the sheet always say what is known of grain.** On all three subjects that is "not
  told: too few flat cells" (1, 1 and 3 of 20), with the warning that a grainier picture can read as
  nearer. Three figures that need no empty cells were tried on the calm quarter of the cells. For a
  picture that leans 0.2 on one shot they moved by less than 5 %, one of them the wrong way, so none is
  told (MEASURED).
- **The sheet's head carries chance's share.**
- **Cards with grain:** up to 4 places where one side, A as often as B, has the grain of a single shot
  added. Its strength and softness are those of kept planes of the three subjects, from two neighbouring
  planes: 0.8, 0.6 and 0.75 of the noise model in red, green and blue. It goes through the picture's
  own settings. It voids nothing: the counts say "this reader took added grain for drawing at n of m".
  The reviewer's idea was built as it stood; no better one was found. Four such cards are few: a reader
  who errs as often as the reviewer's (11 of 24) would still come out with none in 1 deck of 12
  (DERIVED). On a dark subject fewer than 4 may show; the beetle's deck had 3.

### 3. The small ones

- The page says that a copy opens the key and this deck shows no mark, and that a record proves only
  what its writer kept. The page for the telephone asks last how many decks of these two were read
  before, `read` takes `before=`, and the counts say it, or that nobody said.
- The page and the counts say what the checks prove: that something compared the sides with the shot. A
  program passes them.
- The two renders may stand in either order: `beetle-cure` first makes a deck now, and by numbers is the
  mirror of the other order. The refusal names its true reason.
- The reviewer's four planted faults are caught, and 13 more in the new parts (17 of 17, one at a time).
- `made_stack()` draws six planes side by side and takes some 2 GB. It is left as it is, for its bytes
  are what other tests know; the head of `test-bench-judge.py` says how to run a set beside a limit.

### The second read, and three things added

The reviewer read the mends at f1edf2d13: "may merge". A blur read as nearer in 50 of 135 made
cases, and the figure is withheld in 49; the last is a tie, 38 to 34 of 3,680 cells. It is withheld
without need in 17. The cause was confirmed by a measure in which the shots' own noise falls out.
Three sentences were owed, and are in:

- **What a deck does not judge.** It judges truth to the single shots, not beauty. The beetle drawn
  1.10 times as strongly was farther at 10 of the 10 largest places for one reader, while the softer
  one had not read as nearer. The first lines of the page and the head of the sheet say so.
- **The counts always say how strongly both are drawn** against the shots, or why that is not told.
  Where they part by 0.03 or more, counts and sheet say that the verdict speaks about strength too.
- **With `animal=` the share is "of the part named",** not "of the animal": nobody knows what a mask
  names.

Two fresh readers read decks with grain cards: 0 of 4 and 2 of 12 taken for drawing, while the cure
won 7 of 10 places by lot in the deck of 12 (MEASURED by the reviewer; one animal, a reader a deck).
Four cards cannot carry the question, and the page now names `checks=12` with dark plain places for
it.

## What was run

On the branch with main 016109183 in it and that head's programs: `test-bench-judge.py` (47 tests, two
of them with real masters), and the sets of the help pages, the gaps, compose, finish, guards, lost, m1,
measure, p1, replay, rule, shelf, studies, history and the history's file, all without a failure of the
code. Four tests ended for want of memory under the lane's own limit of 2.5 GB a process, two of m1 and
two of the help pages. They passed when run by themselves, the help's two with the made stack drawn one
shot at a time. `shelf.py --check`, `studies.py --check` and the design's own check are sound.

After the mends of the independent review, with main f215d6da5 in it: `test-bench-judge.py` (60 tests,
two with real masters), and the sets of the help pages, gaps, guards, shelf, studies, compose and
finish. One test of the help pages, the bytes of the made stack, ended for want of memory under 2.5 GB
and passed with the shots drawn one at a time. The other sets were not run again: only `judge.py`, its
tests and words were changed. `recount.py` still gives all as published, both readers' records still
count, and the first screen has 45 lines. The programs were those of main 016109183.

After the second read, with main aafd18397 (whole-stack jobs) in it, and the same programs: the judge
set (61 tests, the two with real masters in a process of their own), guards, gaps, p1 and the help
pages, all sound but for the same want of memory in the bytes of the made stack. The judge set makes no
job that main counts as one of a whole stack, and main's own test of that passes.

## What is open

- **The checks are coarse.** Both readers knew the blurred and the lit sides at once, and knew
  places that came twice. The checks prove that somebody looked, not that the eye is fine enough for
  a slight change. A blur near the size of the real change, and repeats cut a little aside, would
  say more (ARGUED).
- **Cards are not independent.** After ten cards a reader can tell "the same one again" by its
  faults. No form of the deck prevents that where the old picture has faults of its own.
- **No measure of grain on any of the three subjects,** and no figure by numbers on two of them.
- **Sharpening always reads as farther by numbers,** also a true one (the reviewer's finding).
- **Grain cards were read on the scarab only,** by one reader a deck.
- **Two finished files** are not held under one light: only masters are developed here.
- **The scarab's half of line d** is a count of names, for its key was never committed.
- `sheet` begins at the very edge of the picture, and a deep place shows only its first shot there.
- The deck has been read by agents only. **No person has answered one on a telephone yet**
  (UNVERIFIED).
