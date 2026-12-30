# Part 3, a second set of measures

> **Written after line 0 of [part 3](pass-lines-3.md) dropped all three measures, and so with that
> knowledge,** and changed once by a reader's words before anything was run (`reviews/k1-3b-read.md` at
> ab4172f7a, sections 1 to 5; the quoted parts are his). It takes the place of "The measures" and "Line
> 0" there. All else on that page stays: the table of line 1, the causes, the settings, what is gone, the
> gain, nothing new, the eyes. This is a set made after a failure on the same faults, and that is told
> with whatever it gives. **There is no third set.**

**Why the first set failed** (ARGUED, no figure yet): it asked whether a slope or a hue is beyond that
of ten planes. This skin is drawn everywhere, and ten noisy planes have steep slopes and wide hues of
their own. A faint piece, a sixth off, hides under them.

**What is asked instead: does the merge part from the sharp shots, place by place, by more than the two
shots part from each other?** That drawing cancels then is a supposition: a right merge has less grain
and more contrast than a shot, and its px come from many planes. The three changed pairs below test it.

## The measure, `apart`

- The logarithm of the picture over the pair, each blurred by 2 px, with 4 DN added (12 steps in
  finished px), colour by colour. The *pair* is the mean of the two sharp shots. In finished px the two
  finished shots.
- A px counts if in green, or in the hue (green less the mean of red and blue), this lies beyond both
  shots by a tenth or more. That is the limit of the first set, unchanged.
- *Piece:* 60 joined px or more. *With an edge:* on a quarter or more of its rim that figure changes by
  a tenth within 6 px. A piece without one is a veil, and is told apart.
- *Kind:* lighter, darker, pink, greenish. A piece is held only against pieces of its own kind.

**What it cannot tell.** Where both shots are wrong at a place, at a depth step or a ringed cell (the
two rules of `places.py`), it calls the merge wrong. A piece with half or more of its px there is told
and stands in no bar. And the shots are no two independent witnesses: one depth map pieced both, so
where it is wrong they agree. The null cannot see that. In the finished files it also names dust that
was taken out. The chosen file is a control here and never the yardstick of a hue.

## The rows

> Each row has its box and its kinds, fixed now from the readers' words. A row is *found* if one piece
> with an edge covers half of the box or more, is at most four times the box, and is of the kind that is
> named.
>
> | Row | Box, px | Kind | In the chosen file it must be |
> | --- | --- | --- | --- |
> | 1 | 14 x 20 | pink | not found as pink |
> | 3 | 24 x 24 | lighter | not found: over four times the box, or no edge |
> | 5 | 16 x 60 | lighter, or less green | not found: no edge |
> | 6 | 70 x 60 | lighter, or less green | not found: no edge |
>
> A row that is found in the chosen file as well is not seen: the row is blind. Darker and greenish
> pieces find no row.
>
> **By chance.** For each row, its box is asked at 100 places by lot (seed 316) with its light within a
> third and its distance from a glint within 20 px, 60 px or more from any named place, in the finished
> second-read file. If a piece of its kinds is "found" at more than 5, the row is blind.

Boxes are wide by high, with the named place in the middle. "Less green" is the kind called pink. Rows
1 and 3 were found by the first set, so only rows 5 and 6 and the plants are a new test.

**In a fold,** and only there, one question more:

> For a row or a new piece in a fold: the picture is held against each plane from 10 before to 10 after
> the sharp one, one at a time. If in one of them the piece is away over half of its px, the word is
> "another depth has it", and it is no fault in any bar. Told for every piece within the box of a row.

## Line 0, once more, and once

**The null, first of all:** the first shot against the pair made of the second and the next plane, in
the merge's light. At most 2 pieces with an edge in every 1,000 lit cells of 40 px (a lit cell has a
median green of 4 DN or more). If it names more, two sharp shots part from each other as the faults do,
and there is no measure. Then nothing below is run, and the measures' road ends with "cannot tell".

> **Plants.** The four shapes, and a fifth: a halo, which is the ground beside a glint raised from the
> glint's border out to a round edge 30 px away. Seed 313. Laid in arm 1 for the merge's own light and in
> the finished second-read file for finished px, for the rows are looked for in both. 20 of each, 18 to
> be found, by a piece that covers half of the plant, has its sign and has an edge, and is not there
> without the plant. Places where a piece stands before the plant are left out and counted. If they are
> over a quarter of those drawn, there is no measure. At half strength: told.
>
> **Must not be named, at most 2 of 20 or 2 new pieces in the part:**
>
> - the same five shapes with a border of 16 px in the stead of 1.5: a veil, and never a piece with an
>   edge;
> - the pair moved by half a px; the pair blurred by 1 px; the pair with its finest drawing (blur .8 less
>   blur 3) half as strong again. Each is right light with other drawing;
> - the pair darker by .15 over 60 px with a soft border: it is told as darker, and has no edge.
>
> **By lot.** At the ten new places (seed 314), lighter, pink and greenish are counted: 2 at most. Darker
> ones are told apart and have no bar, since the merge is known to be darker than the shots at some
> places. At the eight of `clean-places.json`, looked at by eye before: 1 at most, of any kind. They were
> chosen by agreement with these shots, so to pass there is needed and proves little.

Also silent, as on the first page: arm 1 with a third of one shot's grain, at most 2 new pieces. The
mean of the pair is dropped as a control: against itself it is nought everywhere and cannot fail.

**How the program reads these words.** By lot and at the clean places a piece with an edge is counted
if it comes within 60 px, as in the first set. The light of a place is green blurred by 6 px. A glint
is a px over 3 tenths of full light in arm 1. The halo is the ground in a disc of 30 px round a px of a
glint's border. Plants stand where the light is that of the four rows, within a third, half of them
within 60 px of a glint; round pieces and rings are half lighter, half darker; none stands on guarded
px. Places are drawn until 20 are free. "A piece stands before" if one with an edge and the plant's
sign touches the plant's px. A soft plant is "named" if such a piece, not there before, touches it at
all.

## What is said, and what follows

> | 3b | What is said | What may follow |
> | --- | --- | --- |
> | all four rows, plants and controls | "The measure sees these four faults." | part 3 as it stands |
> | rows 1 and 3, not 5 and 6 | "It sees the two that are seen at full size. Of the halos it says nothing." | the settings may be folded. **No setting "does it".** The best word is "in part": gone at rows 1 and 3, not asked at 5 and 6. The eyes of line 4 judge the halos before anything is called worth a render |
> | one of rows 1 and 3 | the same, for that row | the same, and the other row is asked of eyes as well |
> | rows 5 and 6 alone | "It sees the halos and neither of the two that are seen at full size." | no setting is judged by it |
> | the rows, but not the plants or the controls | "It names these places and cannot be trusted elsewhere." | "nothing new comes" cannot be said, so no setting can be cleared |
> | the null fails | "cannot tell" | stop |
>
> A blind row is never counted as gone. It is named in the first sentence of every result about a
> setting.

Where eye and measure differ, the eye rules on the stop: [pass-lines-3c.md](pass-lines-3c.md).
