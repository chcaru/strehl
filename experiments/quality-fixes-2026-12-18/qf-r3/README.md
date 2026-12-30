# qf-r3: small things in one finished picture, followed through its steps

2026-12-30. The green scarab, `green-scarab-a2-no-grid-mended-r2.tif`, sha256 dd0e1de181bd. For this
photograph only. The lines, their bars and what each run gave stand in [pass-lines.md](pass-lines.md).
A reader who is not the author ruled on them four times; his paper is `reviews/lines-read.md` on
`impl/qf-lines-E-read`, last at 768d6e400. No conclusion here has had a review of its own.

## The answer

**The lane names no step.** At which step the specks are lost, and at which step the olive marks come
in, is **not known**. No blind reader saw a card: the made cards, which must show whether a hand can be
trusted, failed twice. No fold was spent. Nothing is proposed for the engine.

| Question | Word | Why |
| --- | --- | --- |
| 1. Where are the small specks lost? | not known | no deck. Hand's work is out at 15 of 18 asked places px for px, and at 2 more to one level of 16 bits |
| 2. Where do the olive marks come in? | not known | no deck, so the folds that were to follow it were not run. Hand's work is out at places 1 and 2 and at 4463,4194 |
| 3. Hard or straight sides from hand's work | not known by these means | both measures missed the inputs that must fail |
| 4. The violet patch at 4022,4638 | step not known; no hand's work | *file* and *restored* are the same px for px there |
| 4. The straight sides at 2139,3067 | step not known; no hand's work | the same to .004 steps along both sides |
| 5. What should change upstream | nothing is proposed | a proposal needs a step that is named |

## What does stand

- **MEASURED, `right.py`.** The states used here are the right ones: the last is the finished file, 0
  px off, at all 12 squares asked. The two inputs that must fail do.
- **MEASURED, `agree.py`.** The kept bare merge, put through the glint layer and the restoration, is
  the whole render to within 1 step at places 1, 2, 3, 4 and 6, the patch, the straight side and
  4463,4194. It is not at place 5. Without the glint layer it is off at every one of them.
- **MEASURED, `same.py`.** Where the restored merge and the file are one picture, no fill, grid piece,
  mend or disc has a part. That holds px for px at 18 of 23 asked places, and to one level of 16 bits
  at 3 more (place 2, lot 8, lot 9). At place 3 (29 steps) and place 4 (2.8 steps) a mend's light lies
  in the box, so this says nothing there. Place 5, which has a mend, differs as it must.
- **MEASURED, `specks.py quiet`.** The blur in the finish's last row hides few specks. Of 6,260 specks
  22 and 20 in the two shots and 26 in the restored merge stand a quarter higher without it.
- **SEEN by the reader of the lines, not blind.** At 2211,3076 and 4405,4192 both shots have a small
  light of its own, and the file has nothing there.

So for most asked places, if a thing was lost or came in there at all, what is left is the bare merge,
or the glint layer with the restoration (DERIVED).
An older lane (`qf-scarabfine`) found that on this animal fine drawing is lost in the merge. Nothing
here speaks against that, and nothing here confirms it for these places.

## What missed, and what it teaches

1. **The finder of specks is no eye.** It found 36 of 60 laid specks (bar 48). It invents few from
   grain: 0 against 646 true ones on planes 30 off the pair. But it calls the rim of a large glint
   a speck. That showed only when the made cards were looked at.
2. **The first made cards were not plain**: 9 of 14 at best (bar 11), and two looked set in (bar one).
3. **The second draw ran dry.** 4 of 1,822 held specks stand alone on their skin. None of the twelve
   asked does, nor the specks of places 4 and 6. On this animal small lights stand among others. So a
   card with a lone speck would not have been like the asked ones either.
4. **The count by number was not told** (line 1.2): shots blurred by 2 px lost .70 and not .8.
5. **The ruler for straight sides** called 7 of 16 made sides right (bar 14) and 11 of 40 true ones
   straight (bar 4). Its rule was the reader's, the program the author's.
6. **`new_edges` between two merges** named all of the first 10 rims laid where no hand had worked (bar
   2 of 30). The run was stopped there. The list of 241 works was made, and no work was asked.
7. **The violet number** was beaten by one of twenty calm places.

**What a next round would need** (ARGUED): made cards that are not picked by a finder, but by an eye
that has no part in the count, from lights that stand among others as the true ones do. Without that no
deck can tell one step from the next here.

## Departures

- The rules for laying skin over a speck and for bare skin were changed before the first look, by
  number alone. It is told in the page.
- The control of line 1.4 was mended twice after misses. The stricter form is the one told.
- The author has seen the heights of the twelve asked specks by state in a log. They are told nowhere
  here and are no evidence.
- The second draw read "no other light in both shots" strictly: a light in either shot refused it.

## Prior work

Read before anything was run: `qf-scarabfine` and `qf-scarabfaults` (fine drawing lost in the merge; 19
flat fills and 9 square edges put down to it), `qf-glintsquares`, `qf-glintshape` and `qf-joinblack`
(square outlines and joins at glints), `qf-colourplanes`, `qf-lostdrawing`, `qf-strayplanes`. The two
search scripts gave the reports ORCH-veiling, BUILD-TRIAGE, BUILD-HULL, V-bestframe, M95, V-DILUTE,
BUILD-ELECT, BUILD-BLEND, M111 and M120. Refused before: a depth window in the fold (Q59), a noise floor
for each band (facts 1809 and 1963), a raw choice of the best plane (rule 4).

## The programs, and what the bench lacked

1,552 lines by hand against 2 bench calls of its own (`finish`, `new_edges`), besides `window` and the
kept finish through the closed lane's programs. First result that a reviewer could repeat: `right.py`,
some 20 minutes in. Each program needs this lane's launcher settings and the closed lane `qf-n7`.

| Program | Lines | What it does | What its call should be named, and give |
| --- | ---: | --- | --- |
| `states.py` | 89 | one square at each step of a kept finish | `walk(finish, at=)`: the pictures by name, each through the last row |
| `right.py`, `same.py` | 72 | are two states one picture, px for px | `same(a, b, at=)`: px off, the most, and where |
| `agree.py` | 79 | does a kept window's merge speak for the whole render | `agrees(w, light, master, at=)`: yes or no for each place |
| `specks.py` | 323 | small lights in both sharp shots, and their height in any picture | `specks(w, into=)`: places, heights, and which run into other drawing |
| `works.py` | 268 | every piece of hand's work in a file, and `new_edges` at each | `works(finish)`: kind, place, mask, the state before it |
| `deck.py` | 328 | cards by lot, made cards, pages, sealed key | the coming `deck`: it should also try the made cards on their maker first |
| `count.py` | 162 | which hand counts and which step it names | `deck.count(answers)` with its false hands |
| `ruler.py`, `violet.py` | 231 | the two measures that missed | none |

`deck` would have stood in for `deck.py` and `count.py`. `sharpest(wider=)` would have served for the
pair of a tile, and a cut master for `states.py`. "Colours led to a master's" had no use here.
