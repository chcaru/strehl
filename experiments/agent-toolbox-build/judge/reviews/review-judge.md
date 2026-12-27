NOT AS IT STANDS. The blind read by eye is sound and I would use it today; the figure "by numbers" and what is said about grain can call a harm a gain. Two mends are needed, both small.

# Review of the call `judge`, branch head 3b471ae50

Labels: MEASURED, VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED. My scripts lie beside this file (p1 to p9, mk, decks, file, mut, tm), my four decks in `d`. Nothing in the branch was changed.
Small counts are counts. Each deck had one fresh reader, an agent with the deck's own words and the cards only.

## What must be mended before it reaches main

**1. "By numbers" calls a slight blur nearer, and its own check passes.** (MEASURED)
The new picture is the old one blurred by 0.7 px, and nothing else. Cells nearer / farther:

| Window | Old picture | Nearer | Farther | Its check (1.5 px) |
| --- | --- | --- | --- | --- |
| beetle, 3,680 cells | beetle-unset | 902 | 249 | 71 %, passes |
| beetle | beetle-cure | 935 | 276 | 76 %, passes |
| dragonfly, 6,443 cells | dragonfly-unset | 590 | 100 | 73 %, passes |
| dragonfly | dragonfly-cure | 361 | 168 | 80 %, passes |
| scarab, 1,592 cells | scarab-unset | 83 | 792 | 88 %, passes |

So it points the wrong way on two of the three kept specimens, and the right way on the scarab, the only one the author tried.
In my deck k2 the fresh reader called the blurred beetle nearer at 2 of 24 places with a shot and farther at 22; the same print says "nearer at 904, farther at 249".
The page names a part of it ("where the drawing is faint a smoother picture stands nearer"). It is not the faint cells: on beetle-cure, blurred, the nearer cells are 0, 91, 428 and 416 in the four quarters from least to most drawing.
Mend: a second control. The first picture blurred by 0.7 px must come out farther more often than nearer, or no figure is told. By the table the scarab keeps its figure and the other two lose theirs. The figure of my own review of the second beetle (`nearer.py`) had no such control either and should not be leaned on.

**2. Added grain reads as nearer, and nothing says so where it matters.** (MEASURED)
- By eye, deck k4: the new picture is scarab-cure3 with grain of its own, half the noise of one shot. The reader passed 15 of 16 checks and said nearer 11, alike 13, farther 0 of 24 (by lot 3, 7, 0; largest 5, 5, 0; flat dark 3, 1, 0). It wrote to me that the texture "may be only grain". One reader.
- By numbers, grain of its own is not seen at all: 0 nearer and 0 farther up to half the noise of one shot. The page says such grain goes towards farther; at these strengths it does not.
- Grain of the very shots is counted as gain. A picture that leans 0.2 on the two shots: nearer at 1,208 of 1,592 cells, farther at 7 (scarab); 1,620 and 5 of 3,680 (beetle). A merge that chooses few planes does just this, so part of a cure's lead may be grain. I cannot say how large a part.
- The grain figure that should stand beside it needs 20 empty dark cells. The three specimens have 1, 1 and 3. It was told on none.
- The sentence "some of what is nearer may be grain" is printed only when the grain figure IS told. When it is missing, the print says only that it is not told.
- The owner's sheet for k4 reads: nearer at 3 by lot, at 5 of the largest, farther at none, the reader passed. It says neither that a coin does as well in 25 % of cases nor anything of grain. That is a sheet that flatters.
Mend: where grain is not told, say in the counts AND on the sheet that a grainier picture reads as nearer, by eye and by numbers, and that it was not measured here. Put the line about chance on the sheet. I tried one other grain figure (what of the fine drawing neither shot explains). It gave 1.02 to 1.06 for the added grain, so it is no use.

## Small, may follow

- **A true window is refused with a false reason.** With `beetle-cure` first, the kept beetle window is "not of this photograph, or lies turned: 11 % off". It is of this photograph. With `beetle-unset` first it stands 7.8 % off and passes. The limit is 10 %. The words must name the third cause: the finish or the cure changed the light. Put the old picture first.
- **A copy of the deck opens the key without a mark.** I copied the folder, read the copy with "alike" throughout, took `.key`, and filed perfect answers in the real one: passed, not LATE. The key file put back after `give_up()` also leaves no mark, and a record can be written over with a new hash. The page is honest that it is no lock, but it says that who looks is marked LATE for good. Say "not who works on a copy", and that a record proves only what its writer kept.
- **How many decks were read is told nowhere.** Somebody whose reader fails can make a new deck until one passes. A sentence on the page: say how many were read.
- **What a reader does when both sides are wrong alike, or when a crisper side has rings the shot has not.** Three of my four readers asked this.
- **Four planted faults pass all tests** (below).

## The eight points

**1. The sides cannot be known from the deck.** (MEASURED) PNG files hold pixels only; the page holds no name, place or check kind; file times follow the card number; the new one stood as A at 16 of 28 and 14 of 27; spoilt sides 5 A and 3 B, then 4 and 4. The author's two decks were made with the older spacing of the squares, my four with the present one. Answers taken away and filed again are LATE, changed ones are refused.

**2. The checks prove looking.** (MEASURED on the author's two decks) Refused: always "alike", the sharper side, the brighter side, the smoother side. The sharper side fails on the false lights, 0 of 4 each time. A program that takes the side nearer to the shot passes 16 of 16; that is reading by numbers, and no check stops it. All four of my honest readers passed. A refused deck gives no counts through the deck; `count(d.key, answers)` gives them, for whoever goes round on purpose. All four readers knew the checks at once and knew the repeats, as the author says.

**3. Known harm and known nothing.** (MEASURED)

| Deck | Nearer, alike, farther of 24 with a shot | Outside, by form | By numbers |
| --- | --- | --- | --- |
| k1 scarab-cure3 blurred 0.7 px | 0, 0, 24 | 4 worse | 214 nearer, 3,402 farther: right |
| k2 beetle-unset blurred 0.7 px | 2, 0, 22 | 4 worse | 904 nearer, 249 farther: WRONG |
| k3 same grain on both | 0, 24, 0 | 4 alike | 0 and 0: right |
| k4 grain on one side | 11, 13, 0 | 4 alike | 0 and 0: blind |

By numbers only, no reader: 60 false lights are farther at 54 to 56 of the 56 to 59 cells counted; 60 cells copied from the next place at 54 to 58; sharpening and a shift of one pixel are farther on all three; the sides turned give the mirrored counts. Light 3 % brighter is called nearer on the beetle (543 to 81) and the dragonfly (1,378 to 505).
The author's mend (two shots alike to 0.9) hides nothing here: it drops 0 of 1,592 cells on one scarab window and 37 of 3,717 on the beetle, of which 6 were nearer and none farther. I did not count the dragonfly's. No stack of coarse steps was at hand.

**4. The places.** (MEASURED on k1, k3, k4) By lot 10 of 10 on the animal, ground 0 of 3. By lot, largest and picked are counted apart, and the sheet says PICKED (a fault that takes it off is caught). The 52 % (15 % on the beetle) is said in the counts and on the sheet.

**5. One display.** Held for two masters and named, with what the second measured for itself. The fault "each under its own white" is caught. Two finished files are not held alike, and the print says so.

**6. My own review again.** All 14 rows and 16 checks come out as I published them (MEASURED, `recount.py`). Of my 220 lines I would still have written about 40: the grain in flat dark places (`flat.py`, 29 lines), which this call could not have told, and a loop over the pairs (ARGUED). The price: six decks in place of one, so some 260 cards in place of 129, because each pair brings its own 16 checks. A deck takes 1 to 2 minutes of this PC. I did not time my first review, so I give no hours saved.
Without a kept window, by form is worth something: it found the blur at 8 of 8 places and nothing at 8 of 8. It cannot tell false drawing from true (ARGUED). The page says that all places are then judged by form; it does not say that this cannot clear a cure which invents drawing. One sentence.

**7. Memory and the record.** Peak with two masters of 60 million pixels and three windows: 2.18 GB working set, 1.01 GB commit (MEASURED under a guard of 5 GB). **No record, answer file, deck note or page of six decks holds a folder name, a path, a day or a clock time**; the scan finds a name that is planted. Labels that hold a capture's own folder name are refused at the door.
The tests that ran out: no leak. The commit falls back after each test (0.26 to 0.37 GB over the set). `made_stack()` alone takes some 2 GB, because it draws all its shots at once as 64-bit whole numbers. The two of `m1` reach 3.39 GB, the judge's own two with real masters 2.59 GB: at 2.5 GB they ran out twice and ran twice, at 5 GB they passed. The two of the help pages I did not run. Too large a set, and not this lane's fault.

**8. Pages and tests.** First screen 43 lines, `AGENTS.md` untouched, sheets 1,224 wide and 7,681 and 7,375 high with a head. All 47 tests pass with room for memory. I planted 16 faults, eight of the author's kind and eight of mine: 12 are caught. These pass all tests:
- the glint cells counted instead of left out in "without glints" (also with the real masters);
- the single shots shown 1.2 times too bright, which is the one display of point 5;
- every spoilt side made from the new picture only;
- the coin's chance counted over all kinds of places instead of those by lot.

## Not done
No person read a deck. No second reader for any deck. Two finished files, `picked=` and `seen=` were not tried by hand. Only the planted faults 4, 7 and 8 were run with the real masters; the other 13 with the made animal alone.

## Mine
My first scan of a card cut the squares 2 px wrong, and said that twins differ; mended and run again. My first check of the record had no folder name to find; it was made anew with a planted one.

# Second read, branch head f1edf2d13

MAY MERGE. Both mends do what they say, on cases their author had not seen. Three sentences are owed and may follow (below). For the fidelity of a merge every picture lane may judge with this call and no other; not for a change of sharpness, contrast or finish.

Same labels, same rules. Three new decks (`d/n1`, `d/n2`, `d/n3`), each with a fresh reader who had the deck's words and the cards only, each a new lot. New scripts: q1 to q3, deckb, deckc, fileb, mut4.

## (a) Mend 1

**It holds.** (MEASURED) I took the cure's light on five windows (the scarab's three each by itself, the beetle, the dragonfly), drew everything finer than 6 px 0.9 to 1.2 times as strongly, and blurred it by 0.4, 0.7 and 1.0 px: 135 cases, today's picture and the cure as they are among them.
- The blur read as nearer in 50 cases. In 49 the figure is withheld. The one that is given is no verdict: beetle drawn 0.9, blur 0.4 px, 38 nearer and 34 farther of 3,680.
- The figure is given in 69 cases; in the other 68 the blur reads as farther.
- It is withheld in 17 cases where it would have pointed right. That is the safe side.
- Each scarab window by itself gets its figure.

**Is it dead?** No, but it is the figure of one subject of three. The scarab keeps it until it is drawn some 1.09 times as strongly as its shots. The beetle and the dragonfly have none as they are finished today, and get one only when drawn 0.9 times as strongly.

**The cause is the true one.** (MEASURED, another way) From the power that the picture shares with each of the two shots, over the power that the two shots share with each other, their noise falls out. In the finest band the beetle is drawn 1.08 (today) and 1.10 (cure) times as strongly as its shots, the dragonfly 1.04 and 1.04, the scarab 0.91 to 0.95. The part of the beetle's drawing that goes with no shot is only 1 %. So it is strength, not invented drawing. Drawn 0.9 times, the beetle's figure turns the right way: 170 nearer, 866 farther.
Strength is not the whole of it: at 1.05 the scarab still points right (104 to 747) and the dragonfly wrong (348 to 174). So the trial on each deck is right, and a limit on strength would not have been.

**Does it bend the eye?** (MEASURED, one reader a deck)
- Deck n2: beetle-unset against itself drawn 1.10 times as strongly (1.06 becomes 1.15). Largest: 0 nearer, 0 alike, 10 farther. By lot: 0, 4, 1, and 5 alike by numbers. The reasons are black borders and patches beside bright parts, which the shot has not. So yes: a reader calls a merge farther only because it is drawn more strongly.
- Deck k2 of the first read: the same beetle blurred by 0.7 px, which brings its strength from 1.06 to 1.03 and nearer to the shot by numbers. The reader still said farther at 22 of 24. So no: softer did not read as nearer.
- The eye dislikes both. By numbers likes the softer one.

**What it means for any deck.** The single shot is the referee, and it is itself a little soft. A deck says which picture is truer to the shot, not which is the better picture. Where both have the same finish and the same strength, that is the question we want: the pit cure is such a case (0.98 and 0.99 on the scarab, 1.06 and 1.07 on the beetle). Where a change is one of sharpening, restoration or contrast, the deck will call the stronger one farther, and that is no verdict on the change.

## (b) Mend 2, and the owner's question

**Is part of the pit cure's gain only grain that a reader takes for drawing? Hardly. The gain is form, not grain.** Three things say so, on the green scarab, `scarab-unset` against `scarab-cure3`:

| Deck | Grain cards: grain side nearer / alike / farther | By lot | Largest | Flat dark |
| --- | --- | --- | --- | --- |
| n1, the whole animal | 0 / 4 / 0 of 4 | 5, 5, 0 (one alike by numbers) | 10, 0, 0 | 3, 1, 0 |
| n3, only where the animal is dark and plain | 2 / 9 / 1 of 12 | 7, 3, 0 | none drawn | none drawn |

1. **The reader.** In dark plain places added grain won 2 of 12 and lost 1. The cure won 7 of 10 and lost none. If grain did it, so large a difference would come in about 2 of 100 such pairs of decks (one-sided exact test, DERIVED). And the card's grain is that of a whole single shot.
2. **The picture.** (MEASURED) In 935 dark plain cells of the three windows the cure has no more of the finest texture (under 1 px) than today's picture: 0.97 to 0.98 times. In the worst tenth of one window it has 1.42 times, in the other two 1.02 and 1.04.
3. **The places.** (MEASURED) Grain has 3 % of its power in what is wider than 2 px. At the 18 places of n1 that the reader called nearer, that share of the difference is 38 to 82 %. Two of the places by lot do differ as grain does (6 and 14 %), and the reader called both alike. Its reasons are rings, blotches, square frames, flat patches and haze.

What this does not say: in dark plain places one or two of ten may still be grain. With 2 of 12, the true share of cards on which this reader errs may be anywhere from 2 to 48 %. These are two readers and one animal; the beetle and the dragonfly were not tried.
**How many grain cards are needed:** a reader who errs at 11 of 24 shows none among 4 cards in 1 deck of 12, among 12 cards in 1 deck of 1,600. 12 can carry the question; `checks=12` with `animal=` gives them, at 68 cards.

**Would the words have warned an owner rightly?** Yes. n1's sheet says that grain is not told, that a grainier picture can read as nearer, that none of 4 is too few to clear anybody, and that a coin does as well in 6 % of cases. It is careful, not wrong. n3's counts say "2 of 12: read nearer with that". My k4 would now carry the warning.

## (c) The small items

Checked against the code and by use:
- Either order of the beetle's two renders gives the same colours to the last bit. A window of another animal is refused as such (alike to -0.12, 0.05 and 0.01 of 1), one whose light was changed is refused for that.
- "none", "1" and "2 or more" are read from the page; "some" is refused.
- The two old records still count, and say that they are older than the check.
- My second beetle: all 14 rows and 16 checks as published.
- No folder name and no path in the three new records.
- My four faults that passed are caught now, and seven new ones in the new parts too: 11 of 11. All 60 tests pass with room for memory (peak 2.62 GB commit). First screen under 45 lines, `AGENTS.md` untouched, sheets 1,224 wide, 7,707 and 7,663 high.

## Owed, may follow the merge
1. The page: a deck judges truth to the shot; do not use it to choose a sharpening, a restoration or a contrast. A stronger picture reads as farther, by eye too.
2. The counts should always say how strongly BOTH are drawn. The number is in the record and is printed only when the figure is withheld. Where the two part by some 0.03 or more, the verdict may be one on strength.
3. With `animal=` a mask of a part, counts and sheet say "for the 98 % of the animal". It must say "of the part that was named".

## Not done
No person read a deck, one reader a deck. The author's three decks in `out2` were not opened. I did not run the suites other than `test-bench-judge.py`.
