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
