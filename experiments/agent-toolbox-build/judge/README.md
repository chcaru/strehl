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

- **By lot is drawn first, and one of the largest may stand 60 px from a place by lot** (the rule said
  120 px between any two). On the made animal a single changed patch had gone to the lot, and the
  largest places then stayed away from the only place that had changed.
- **Of the two planes that share most drawing the one with more drawing of its own is shown.** The rule,
  as the review of the second beetle had it, always took the first of the two. On the made window, whose
  planes stand far apart, that was the blurred neighbour at half of the places, and a reader of pixels
  then called the sharper picture the farther one at 5 of 10. On a real stack two such planes are nearly
  alike, so no result of the reviews is in doubt for it (ARGUED).
- **The false light goes on the darkest spot near the middle,** or a glint hides it.
- **The spoilt sides are A and B equally often.** In the first trial deck all four blurred sides were B.
- **Largest places need a difference.** Where nothing differs, none is drawn. In a picture smaller than
  3,000 px they stand 120 px apart, not 300.
- **A blur that does not show is made stronger.** A side is blurred by 2 px, by 3 or by 5, the first that
  parts from the other by 4 of 255 (rms) at one of up to twelve places. Else a deck of two soft pictures
  would fail a reader for a blur that nobody can see.
- **By numbers a cell counts only where its two shots are alike to 0.9** (the rule had no such condition).
  On the made stack, whose 16 planes stand far apart, the mean of two shots is itself soft: the sharper
  master was nearer at 53 cells and farther at 67, while the figure's own check, the blurred picture,
  passed. With the condition 37 and 4. On the green scarab, with its fine steps, 1,695 of 1,696 cells of
  one window stay (MEASURED). `test_the_sharper_master_is_nearer` holds it.

## What is built

`judge(out, {'today': a, 'the cure': b}, shots=windows)` makes the deck, `d.read(answers, by=...)` files
the answers and gives the counts, `d.sheet(...)` writes the picture for the owner, and `judge(folder)` or
`judge('record.json')` opens a deck or counts it again. Beside it: `sheet` has a head (`head=`), and the
pages of `drawing` and `price` say that they want the camera's own colours. The page of `judge` is the
manual; what follows is only what does not stand there.

- **The matrix from the camera's colours to the master's** is a fit of the windows' own merges to the
  first master, one for all windows, with the glints masked and the light blurred by 12 px, so that a
  softer merge does not change the colours. Fitted one by one, the three windows of the green scarab give
  the three large entries alike to 0.4, 2.5 and 1.0 %, and the fit is off by 0.3 to 2.6 % at the middle
  (MEASURED). A window that is off by 10 % or more is refused as one of another photograph.
- **Only the green of a plane is read** in the pass that looks for the sharp shot: a third of the file,
  its hash looked at as always. Three windows of 182 planes and four whole develops took under two
  minutes in all (one run, no timing in the sense of rule 51).

## The lines

| | Result |
| --- | --- |
| a | Held. The deck's twins are the only cards with two equal sides; one code changed is found |
| b | Held for four failing readers: always "alike", always "A", the spoilt side taken for the nearer, sides seen in twins. No table, no sheet, and the record counts to nothing either |
| c | Held. The order on disk is hash, answers, key. The search of the deck's files finds no name, place or kind before, and all of them in the record afterwards. A key opened first is told for good, in the deck, the record and on the sheet; changed answers give no counts. **It is no lock:** the program's text shows the way in, and the page says so |
| d | Held for the second beetle: all 14 published rows and all 16 checks from its key and answers. For the scarab's third cure too (24, 4, 0 of 28; 16, 12, 0 of 28), but **its key is not committed**, so its sides cannot be checked: the recount starts from the names in `blind-tell.txt`, and the committed answers hold the same words. `recount.py` prints it |
| e | Held |
| f | Held over 300 decks of 10 places: nearer at half of them, and refused each time. Without the twins such a reader would pass where all spoilt sides are B |
