# The outline, the crumbs and the cover

Lane 5 of the toolbox's plan of record. Three calls of the bench that a finished picture needs:
`outline` (the animal with its legs, feelers and hairs, no place typed), `crumbs` (what lies on the
ground and is not the animal) and `cover` (a named fault is covered under a mask, and marked). The
lines to reach are in [done-lines.md](done-lines.md), committed first; the butterfly's list is in
[butterfly-list.md](butterfly-list.md), committed before the outline had run on that animal.

**In one line: the cover reached its line, and the crumbs theirs only where they lie 45 px or more from
the animal. The outline did not reach line 1 on either beetle, by far.** It missed line 2 too, by the
end of one faint hair in a list of 75.

## What was read

| Picture | Used for | First figures of its sha256 |
| --- | --- | --- |
| The green scarab, the merge | line 1, the real arm | 83008e04 |
| The green scarab, finished | line 1, control; line 4 | 807a6c89f324c15a |
| The black jewel beetle, the merge | line 1, the real arm | 2880e8cc |
| The black jewel beetle, finished | line 1, control; line 4 | b8ac250fd52e9ae4 |
| The butterfly, finished on a soft black floor | lines 2, 3 and 4 | c009b18112e90bbc |

The two beetles' merges come from `strehl 0.1.0-alpha.6 (d496e64911e1)`, sha256 be80bd6730c1, not
dirty, and the program is kept (VERIFIED: it was found, and it says its version). The butterfly's
master names the packaged desktop build `desktop-6daa4aee588b7990`, not dirty; whether that program is
still kept was not found out (UNVERIFIED). Nothing here compares two programs, so no result rests on
it.

## The results

All MEASURED by the lane's own runs of [measure.py](measure.py), but for the two readings, which are a
fresh reader's (VERIFIED by one agent that knew nothing of the work). The commands stand at each
heading, from this folder.

### Line 1, the two finished animals: FAILED

`python measure.py outline scarab|beetle master|finished`

| Animal, arm | Pieces beyond | Pieces missing | Not named by the call | Places named | May name |
| --- | ---: | ---: | ---: | ---: | ---: |
| Green scarab, the merge | 96 | 59 | 58 | 71 | 15 |
| Green scarab, finished | 2 | 3 | 5 | 8 | 15 |
| Black jewel beetle, the merge | 133 | 72 | 107 | 61 | 25 |
| Black jewel beetle, finished | 35 | 5 | 19 | 29 | 25 |

A piece is 60 px or more, over 2 px from the chosen outline. The line asks for none that is not named,
and for no more places named than the last column.

- The surface agrees: 30.52 % of the picture against the chosen 30.77 % on the scarab's merge, and
  68.00 % against 68.14 % on the beetle's. The edge does not: 53.7 % and 38.5 % of the chosen edge lies
  within 2 px of the call's, 83.1 % and 68.0 % within 5 px.
- What the pieces are, seen by eye on the largest: the ground between two claws or two hairs that stand
  close; blurred scraps beside the animal, which the finish dropped by a person's word; the glow along
  bright rims; and on the beetle black skin that shows only as specks, where the chosen line is itself
  a curve that somebody typed.
- Turning the call's constants (nine of them, each over a range) moved pieces from "beyond" to
  "missing" and back, and did not bring the sum near the line. The numbers in the call were settled on
  these two animals; that they carry to others rests on the butterfly alone.
- The chosen outline is no truth: it is one that was accepted. Some pieces are places where the call
  lies closer to the hair. They were not counted apart, and the line stays failed.

### Line 2, the butterfly, no place typed: FAILED

`python measure.py list` draws the outline and says which listed places lie outside it: no. 59 only, by
4 px.

The fresh reader looked at all 75 entries: **74 inside, 0 missed whole, 1 missed in part.** No. 59 is a
very faint hair: the outline stops at 5887,5778, and about 42 px of its outer end lie outside. One miss
fails the line.

Outside the list the reader named what else is not held:

- one whole thin hair of about 40 px, at 3763,613 to 3761,652, and the bend of another, about 20 px, at
  6234,4303;
- tips of six fine hairs, about 5 to 18 px each, and tips of the fringe at the lower left wing, 3 to 9
  px each;
- a very faint split line at 5400,390 to 5550,290, **likely a hair of the animal, some 340 px long,
  whose root is lost in the dark. `outline` leaves it out, and `crumbs` then names it as fibres.** A
  person who covers every fibre unseen would delete it.

What the outline takes in and should not: about 45 closed pockets of black ground between hairs, some
15,000 px in all, the largest 100 by 74 px; and a rim of dim glow of 5 to 12 px. The reader did not
look at the 258 weakest of 338 lit lines that a program of its own found outside the mask.

### Line 3, planted crumbs and glints: PASSED for crumbs 45 px or more from the animal, FAILED nearer

`python measure.py plant 1`, `plant made`. The lots are written beside the results, and a seed gives
the same lot again.

| Picture, lot | Crumbs found | Named by their kind | Glints taken | New finds where nothing was planted |
| --- | ---: | ---: | ---: | ---: |
| Butterfly, 1 | 24 of 24 | 22 | 0 of 24 | 0 |
| Butterfly, 2 | 24 of 24 | 19 | 0 of 24 | 0 |
| Butterfly, 3 | 24 of 24 | 21 | 0 of 24 | 0 |
| The made picture | 24 of 24 | 22 | 0 of 24 | 0 |
| Butterfly, 4, crumbs as near as 8 px | **22 of 24** | 19 | 0 of 24 | 0 |

**A condition that the done-lines do not name:** the lots of the first four rows keep every crumb 45 px
or more from the animal. The fifth row (`plant 4 8`) lets them come to 8 px, and a speck and a clump
were missed. That one fails. Nearer than about 40 px a crumb is taken for a piece of the animal, and
the page says so for a fibre. A plant is a shape of one even colour with a soft edge; real dirt has
more in it.

Before any plant the call named four real things on the butterfly's ground: three faint free lines,
which the reader of line 2 takes for a hair of the animal, and a blurred spot.

### Line 4, the cover: PASSED

`python measure.py covers 5` (after `list`, `plant 1` and `outline NAME finished`).

- 12 covers, 6 on the ground and 6 on skin, on three pictures. **0 px differ outside a mask**, counted
  over each whole picture. The test plants one px that differs, and the call then refuses and writes
  nothing.
- The reader saw 24 crops of 380 px, 12 with a cover and 12 without, and was asked what looks wrong. It
  named 74 places. **None lies at a cover.** The nearest is 15 px from a mask, a bright scale that
  stands the same in the picture before.
- Lit px of the ground, before and after every step: butterfly 262,996, 262,027, 261,870, 261,355,
  260,132, 259,163, 258,269, and the same after its two covers on skin; scarab 256,221 throughout;
  beetle 90,367 throughout. "Lit" is any px over 0 outside the call's own outline: the soft glow round
  hairs is in it.
- Weak in this test: the six covers on the ground cut planted crumbs from a black ground, which is easy
  to hide. The six on skin lie at places by lot, of 7 to 18 px radius, that had no fault. A real fault
  on skin was not covered here.

### What the reader saw besides

In the crops without a cover too, the reader was sure of regular stripes, grids and a "maze" in the
yellow bumps of the finished green scarab, and of a chequered pattern in some hairs of the butterfly.
No cover made them, for they lie outside every mask. Where they come from was not looked into
(UNVERIFIED).

## The tests

`python scripts/test-bench-outline.py`: 15 tests, no engine needed. They hold the shell and its loose
hair, a hair hardly lighter than the ground, black skin told by its specks (and not without them),
crumbs and glints, both kinds of cover, a changed px that stops the cover, and what each call refuses.

Counts, all OK: `test-help.py Pages` 27, `test-help.py Examples` 6 (32 of its examples are skipped, for
no engine was given), `test-bench-remake.py` 40, `test-bench-env.py` 18, `test-shelf.py` 66,
`test-bench-guards.py` 64. The other sets of the bench were not run.

## What was written by hand, because no call existed

- A comparison of two outlines that counts, sizes and places the pieces in which they differ. The rows
  of a remake do this inside; no call hands it out.
- A sheet of those pieces, largest first, with both outlines drawn over the picture. `look(over=)`
  draws the lines, but the places have to be handed to it one by one.
- A map of how rough the ground is, and of light over the ground in steps of the sensor.
- Planting by lot of crumbs and glints with a key. `look(plant=)` plants other faults, and gives no
  file.
- Crops in a mixed order from several pictures, with a key kept apart. `judge` and `look(blind=True)`
  mix the sides of one place, and not places of several pictures.
- A count of px that differ between two whole files, outside a mask.
- A count of lit px of the ground.
- A viewer for the reader: some places of a file, brighter, with a mask's edge under each.
- A way to pick the best, the typical and the worst place of a mask against another.
- Small pictures with a line drawn in, because `sheet` takes no `over=`; it then says of them that
  Strehl developed them, which is not so.
- `python scripts/bench pieces` has no page, although `pieces` is named where one searches.

Counted: 833 lines are the three calls, 262 their tests, 288 the measuring program, and 662 the
programs of the workshop, some of them drafts of the outline. Against that, the bench's own calls ran
nine times: `look` three times, `sheet` six times. (The three new calls are not counted.)

## What is weak

- The outline is a first draft for a person or a finish to correct, not one to cut a ground with
  unseen. Its list of unsure places does not hold all of them: on the scarab's merge it missed 58 of
  155 pieces.
- On a finished picture the outline stands about 4 to 6 px outside a hair, on its soft glow.
- It needs up to about 2.8 GB of memory for 60 million pixels.
- The order of trust: a fibre that `crumbs` names is looked at before it is covered.
- A blurred scrap beside the animal and a blurred hair of the animal look the same to it.
- The cover takes its patch from within 150 px. Where skin has a pattern of lines, look at it
  afterwards.

## What is kept

In the lane's scratch folder: the owner's three sheets, the five outlines with the lots and the numbers
of every line, the 24 crops with the covers' masks and records, what the reader was given, and the
workshop's programs. The planted copies were deleted: the seed makes them again. The bench's store and
the temporary folders of the tests still lie there: their removal was refused by a safety check and was
not tried again.
