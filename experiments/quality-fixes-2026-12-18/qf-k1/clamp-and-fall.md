# The clamp and the fall. Two findings on the engine, and no build

> Written for whoever may take it up. No engine code was changed or tried. The code was read at main
> 35ba1cd56 (VERIFIED where it says so). The figures are of two places on one animal, 5274, 3954 and
> 3981, 3614, from [results.md](results.md), MEASURED by the author. What is worked out from them is
> marked DERIVED.

**They are two things.** The last clamp decides what colour is left where the merge's sum has run out of
the range of its planes. Why the sum runs out, and in green, is another question, and that one is at the
source. An answer to the first is no cure of the second.

## What stands there today

- VERIFIED: `BandMerge::clamp_hull` in `crates/strehl-core/src/pyramid.rs` holds each of the twelve site
  planes (four sites, three colours) between the least and the greatest of all planes, each by itself.
  Its twins on the graphics card are `clamp_hull` in `crates/strehl-gpu/src/fold.wgsl` and `rule_clamp`
  in `rule.wgsl`. The second read has its own, `PitRead::clamp` in `pyramid-pit-floors.rs`, called by
  `PitRead::finish`. `STREHL_HULL` chooses among today's clamp, one for each size, and none.
- The reason for it, in the code: a value that no plane has is not borne out by the data. True for each
  colour. **It says nothing of the three together** (ARGUED). At row 1 green ends at the least of all
  planes, 151, while red stands at three times its own least, 132 for 44.

| DN, middle | Row 1: red | green | blue | Second spot: red | green | blue |
| --- | --- | --- | --- | --- | --- | --- |
| The first read's sum, no clamp | 65 | -155 | 21 | 176 | -67 | 63 |
| The least of all planes | 44 | 151 | 47 | 52 | 240 | 81 |
| Arm 2, with the second read, clamped | 132 | 152 | 91 | 234 | 242 | 128 |
| The sharp pair | 234 | 443 | 162 | 490 | 1,002 | 396 |

## A. What the clamp could do for the colour, where it must act

A switch, off by default, that acts only where at least one colour of a site was moved by the clamp. The
forms, worked out on the middles above (DERIVED, not run on px):

| Form | Row 1 in arm 2 would be | What it costs |
| --- | --- | --- |
| 1. Keep the ratio of the sum without the clamp | no such colour: green is under 0 in arm 1. Where it is over 0 but low, the place gets pinker than today | **out.** The sum's own colour is the fault |
| 2. Hold all three at their least | 44 151 47, the grey-green blot | **out.** It trades one blot for the other |
| 3. Leave the held colour, and lay the free ones to the ratio of the sharp plane | 80 151 55: the right hue, at a third of the pair's light | takes away the red and blue that the second read brought back |
| 4. Raise the held colour to what the free ones say by that ratio | 132 250 91: the right hue, at 56 in 100 of the pair's light. Red and blue both say 250 | the green is reckoned and not read. Where two are held it rests on the third alone |

At the second spot form 4 gives 234 478 128 by red and 324 by blue, so there the two do not agree.
In arm 1 at row 1 red says 123, under the least, so form 4 changes nothing and only form 3 could help.

- **Forms 3 and 4 need a colour that the engine does not keep:** that of the sharp plane. It would be a
  selector, if only for a colour (rule 4), and at glints the bench's own `sharpest` names wrong planes.
  A site quad needs three colours and a key, some 240 MB for a whole picture of this camera (DERIVED).
  The merge's own colour in a larger size is no way out, for the fall lies in those sizes too.
- **Where it would stand:** after the clamp, once all three colours of a site are there. With the site
  lift on, `BandMerge` has them together. `PitRead::finish` makes one colour at a time and would have to
  hold three. The clamped green that the second read steers by must stay as it is. The graphics card
  needs the same step with the same px.
- **It can be tried without an engine:** `replay(w, ..., last=f)` of the bench gives `f` the sum and the
  two bounds. That is arm 1 only: `replay` does not know the second read. For arm 2 forms 3 and 4
  can be laid over the kept merge, since they need no sum.

**Rule 57 asks** for the fault or the gain, at full size, in a finished picture, at the owner's settings
and export size, both sides shown alike.

| Asked | Have I it? |
| --- | --- |
| The pink blot seen | yes: by blind readers in the second-read file, and by one on a card of a fold through the finish. But the second read is off by default |
| The grey-green blot of today's merge seen | in part: called olive-brown and "something else" in the chosen picture. Whether it troubles anybody was not asked |
| The gain seen | **no.** No form has been laid on a picture |
| That nothing else gets worse | **no** |
| That it is worth an engine | **no.** Two spots are known on one animal |

**What must still be shown, in this order. Each can end it.**

1. *How many such places a picture has.* Count the px where exactly one or two colours stand at the
   least, are lit, and are off the hue of the sharp pair by over a tenth; and count the pieces of 20 px
   or more. On the beetle's kept window and the scarab's three. **Must be found:** both spots here.
   **Must stay near none:** a sharp shot put in the merge's place, counted alike. The same at the
   greatest of all planes is told beside it. The bars are for a reader to fix before the count.
2. *The gain,* forms 3 and 4 against today's on cards, by the lanes' rules, on this photograph alone.
3. *The harm:* dark ground must stay black, and places by lot must not change.
4. *The cost,* by rule 51, only before it is on by default or in the desktop.

## B. What must be found out about the fall

**In the words of the reader:**

> Why a sum falls under every plane is known in the main, on beetles and on a dragonfly. Beside a bright
> thing at another depth the large sizes come from planes far out of focus, and what they add is dark.
> `qf-haze` showed it by forcing the choice (a beetle), `qf-lostdrawing` by leaving the far planes out
> (the dragonfly), `qf-pitfloor` 14 size by size. Three things are open: whether that is the cause here,
> with the haze rule on; why the rule leaves these places; and why green falls most.

What was measured here:

| The first sum less the sharp pair, DN by size | 2 px | 4 | 8 | 16 | 32 | 64 | 128 | broader |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Row 1, red | -17 | -41 | -27 | -47 | -34 | -12 | -3 | -4 |
| Row 1, green | -34 | -87 | -34 | **-204** | **-170** | -60 | -12 | -23 |
| Row 1, blue | -10 | -24 | -12 | -51 | -41 | -14 | -1 | -8 |
| Second spot, green | -273 | -215 | -257 | -178 | -89 | -59 | -21 | -63 |

- Three quarters of the green that is missing at row 1 is broad, from 16 px on, and some two fifths is
  over 16. At the second spot it is a third and a fifth. At the dark places of part 2 it was 75 to 85 in
  100 over 16 px at (ii), and 48 to 57 at *lost*. At (ii) that hangs on the way it is split: 65 to 88.
- **That is the width of the patch and not the size at which the merge made the fault.** Split by the
  merge's own sizes the green at row 1 is lost at 2, 4 and 8 px: 150, 302 and 84 DN, and nothing at 16
  and over (part 4). The second read makes those sizes anew. *Withdrawn, by the reader:* this page said
  that the second read does not make what is missing over 16 px, as if that light were out of its reach.
  That does not follow, for a fault made at 4 px leaves a patch, and a patch splits as broad light
  (DERIVED).
- VERIFIED: the first read, like the second, gives a plane one weight for all its colours. So the weight
  alone cannot take green down and spare red. The planes that carry it must have that colour in their
  own differences.
- **A lead, ARGUED, seen after the fact at two places.** The light that is missing has the colour of the
  brightest plane there and not that of the place. Red and blue for each 100 of green:

| | Missing | The greatest of all planes | The sharp pair |
| --- | --- | --- | --- |
| Row 1 | 28, 24 | 22, 24 | 53, 37 |
| Second spot | 29, 31 | 19, 23 | 49, 40 |

  A green glint, sharp in other planes, may hand this place the dark rim of its own difference.
- The colour of what is missing at the second spot hangs on which px are taken: .29 and .31 on its
  21 px, .17 and .25 on a disc of 6 px (the reader's).
- **What would settle it stood here, in four points, and is overtaken.** Part 4 asked this and could not
  tell; the last look then closed it for the picture ([results.md](results.md)). The split by the
  merge's own sizes and planes is in `step1.py`.
- **Rule 57 asks nothing yet, for this proposes nothing.** If a cause is found and a cure drawn from it,
  the cure needs all of the table in part A. It would come before anything at the clamp, for where the
  sum does not fall the clamp does not act.
