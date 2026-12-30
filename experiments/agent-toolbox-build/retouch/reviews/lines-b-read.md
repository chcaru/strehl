# A reading of the lines for the first use of `retouch` on two finished pictures

What is read: `pass-lines-b.md` at 3480a0e55. No candidate, no cover and no edge count was there. I opened no
picture. What is said of a line was found by reading it beside the code that it calls, and, where it says
MEASURED, by a light probe on made arrays ([arithmetic.py](probes-lines-b/arithmetic.py)).

## May the author begin?

**Line 0, the scarab's control: yes, now, with its new words.** It makes no candidate.

**The try-out of the checks on what is there already: yes, right after** (*Gate 0*, below). It makes no
candidate either.

**A candidate: not yet.** First the changes 1 to 9 stand on the page, and the table of Gate 0 has come back to
me once. After the first px of a candidate nothing on the page changes, not by my word either.

The lines are honest and most of them hold at least what was asked. Four things are weaker than they look:

- **A faint ghost of the crumb passes lines 3, 4 and 5**, and nothing asks for the seam as such.
- **Smooth light with no skin in it passes lines 3, 4 and 5, and line 7 likes it best of all.**
- **Line 5 cannot be counted as it is written**, and it can forbid what line 2 demands.
- **Line 7 may refuse an honest fill and overlook a small light that is gone.** It has not been shown to see
  what it must see.

### What the probe showed

One made animal: skin with strong grain (12 steps), a crumb with a soft rim, two shots with noise. MEASURED
there, and there alone. A real skin with less grain should be kinder to line 7 (ARGUED). All numbers are in
[arithmetic.txt](probes-lines-b/arithmetic.txt).

| Candidate | Line 3, px in 100 | Line 4, edges | Line 5, edges | Line 7, things |
| --- | --- | --- | --- | --- |
| nothing done | 0 | 0 | 0 | 16 |
| **the true skin on all of H, the honest best** | 2 | 0 | 2, both at the lights | **16** |
| smooth light on all of H | 1 | 0 | 0 | **3** |
| 4 in 10 of the crumb left as a ghost | **0** | 0 | 2 | 9, one of 1,248 px |
| 1 in 10 left (the wider skirt) | **0** | 0 | 0 | 23, the largest 89 px |
| the old fill 16 steps lighter on K, cut hard | 1 | **0**, with 40 of 40 blocks seen | 8 | 16, the largest 525 px |
| 8 steps lighter on all of H, cut hard | 0 | 0 | 0 | 30, the largest 114 px |

So line 4 can see every block that it hides and still miss a hard edge on K, for the shot steps there too.
That is why line 5 is needed. By its count line 7 does not tell the true skin from doing nothing.

## The three things that were asked

### 1. Is the second asking of line 5 a real test?

**Yes, but only where the final is smooth, and only for a step of over 10.** The final has no crumb and no
fibre, so a rim that is left there steps beyond it. A hard seam between old fill and returned light is seen
for the same reason. What it cannot see:

- **What the final keeps.** In S1 the old fill stays on the crumb, px for px. Nothing differs there, so nothing
  is asked there.
- **What lies on the final's own steps.** On the beetle that is the stem, with its beads: the place where a
  hard edge of the new fill is likeliest. The fibre's rim blinds line 4 and the stem blinds line 5. Where the
  two are near each other neither sees. (DERIVED)
- **A seam of 10 steps or less.** On dark smooth skin one sees that at 3 times.

**It cannot be counted as written.** `new_edges` without `sharp=` refuses to say "none": `.count` and `.edges`
raise an error when nothing is found. (VERIFIED, `edges.py`) A clean candidate would end in an error, and
somebody would then decide by hand what that means. Hand the final in as `sharp=` too: the measure is the
same, and the answer is a number.

**It can fight line 2.** K leaves out 5 px round each light. So a light that is brought back can lie 3 to 5 px
from K, and its own edges step beyond the final. Line 5 then calls the line missed, for the very thing that
line 2 asks. (DERIVED)

**Its must-fail is too easy.** The whole crumb laid back with a hard rim is seen by anything. The input that
shows why line 5 exists is another: an edge that line 4 misses *because* the shot steps there. Words below.

### 2. Line 7 and the stem

The numbers may stand as a guess, but nobody may lean on them yet. Three doubts, all from the arithmetic:

- **A small light that is missing may be too small for the rule.** The rule compares with the darkest px of
  the shots within 2 px, after a blur, and asks for 12 px that touch. Beside a small light the darkest px
  within 2 px already lies on its slope. In the probe a light 120 steps
  high and 1.6 px wide (sigma) gave 5 px, and one of 180 steps gave 9. Neither would be named. (MEASURED)
- **"The reference has within 2 px" can be read in two ways** for two shots. For lighter it must be the
  highest of both, for darker the lowest of both.
- **In K the calm light is the reference and 0 is the bar.** Real skin has grain and beads that stand over a
  calm light. So an honest fill is refused and a smooth one looks better: 16 things against
  3 in the probe.

How it is to be shown before it is trusted stands under *Gate 0*. The rule is run on the present finals and on
clean places, never on a candidate. If its numbers move, they move once, there, and are then tried on a new
lot.

### 3. Is "the lights are back" judged without a seam?

**Not as such.** Line 2 looks at two small discs. A hard seam of over 10 steps is caught by line 5. A soft one, a
halo or a dark ring is asked by no line:

- K begins where the crumb stands 25 steps over the final. What the crumb has below that is not K. So S1 can bring
  a skirt of up to 24 steps back, as a ring round the old fill. (ARGUED. In the probe the ring did not show: the
  first try stood no higher there than the final. It hangs on how soft the real crumb is.)
- Line 3 asks only inside K. Line 4 is blind, for the shot has the ring too. Line 7 takes the shots, and for
  the scarab O as well, as the reference beside K, and all three have the ring.

The new line 9 asks for it.

## What a person would refuse and the lines would pass

| Candidate | Lines that let it pass as written | Closed by change |
| --- | --- | --- |
| A soft ring of the crumb round the old fill | 1 to 5, and 7 beside K | 4 (K grown by 5) and 9 |
| A ghost, 1 in 10 of the crumb still there | 3, 4, 5; line 7 is unsure | 4 |
| Smooth light, no grain | 3, 4, 5; line 7 likes it best | 9, its line 10 |
| A hard-edged patch 6 to 10 steps off | 4, 5 and 6 begin at 10 and 12 steps | 9 in part; else only the readers |
| A hard edge along an edge that the final has there already | 4 leaves out what lies within 2 px of it | 6, the 40 blocks |
| Nothing done at all | on the beetle only line 7 stands against it, if it sees the stem | Gate 0 |

By doing nothing the scarab fails line 2. Blurring fails line 2 as well. On the beetle a blur meets every line but,
perhaps, line 7.

## Changes, with the words to paste

**Change 1. Line 0.** The author is right: a px may come out equal by chance. But "or touches a px of F" is too
lax. It lets a whole row of px along the edge of H be untouched and says nothing of where F ends. And no
wording so far asks the thing that matters more: whether the fill reaches *past* A. A count with a ceiling
serves better. The grown rim must not be asked at all, for a soft edge that ends below one of 65535 is equal
for a good reason.

> 0. The last row run again with nothing changed gives the final, **0 px off**, in the kept array and in the
>    TIFF. If not: how many px and where goes to the coordinator, and nothing after it counts. O then differs
>    from the final in a set F, counted in 16 bits. **Place:** at most 1 px in 100 of H itself is equal in both
>    in all three colours, and no 9 px of these touch. **Reach:** no px of F by over one step of 255 lies
>    outside A. If one does, the fill reached further than its footprint: how many, how far from H and by how
>    much goes to the reader before anything else, and A is not widened by the author. Told besides: the size of
>    F, and how many px of F lie outside A by one step or less.

**Change 2. One thing under *Words*.** The heights of the scarab's lights are given elsewhere as 1,439 and
1,239 steps. Those are the first of the two shots. The lower shot stands at 1,439 and at **1,092**
(VERIFIED, the colour lane's `ending-fill.txt`: 1439 and 1771; 1239 and 1092). Line 2 asks in 8 bits through
the finish.

> Every height in these lines is in steps of 255, read from pictures that went through the same finish. The
> *lower shot* is the lower of the two for each light by itself. H, A, K, the discs of 5 px round the listed
> lights and the outline of the stem are kept as masks, and their hashes are written here, before a candidate
> exists.

**Change 3. Line 2.** Height alone can be met by one hot px or by a wide blob.

> 2. Scarab: each of the two lights stands at .8 or more of the lower shot in green, and in every other colour
>    in which both shots stand 20 steps or more. Within 3 px of its middle the candidate is O, 0 off. O's own
>    heights are told with line 0. If O itself stands under .8 of the lower shot, that goes to the reader and no
>    candidate is made. Every other small light in A that stands 20 steps or more
>    in both shots and does not touch K stands at .8 or more of the lower too; the list is made before a
>    candidate. The third, 1975,1867, and 1964,1890 stand at .9 to 1.1 of the final.

**Change 4. Line 3.** Add to it:

> And no ghost. Over K grown by 5, less the discs, take the thing as the shot has it (beetle: the mean of the
> two shots; scarab: O) less the calm light, and the candidate less the calm light. The sum of their products
> over the sum of squares of the first, all colours together, is **between -.05 and .05**. Must fail: 1 part in
> 10 of the thing laid over the final. Must pass: the final itself; if it does not, the number goes back to
> the reader before a candidate exists.

Tried on the made animal: the true skin .005, the final -.025, 1 in 10 of the ghost .077, 4 in 10 .384. (MEASURED)

**Change 5. Line 4.** Without `inside=` the call looks and hides its blocks only where px differ. For S1 that
is a small ring, the count of its own blocks falls under ten, and the line could never be met.

> 4. `new_edges(final, candidate, sharp=the sharper shot, planes=both, inside=A)`, with no giver, names **0
>    edges**, and finds four in five or more of its own hidden blocks, of which there are ten or more. The same
>    call with the sharper shot in the place of the final names no edge in the candidate that it does not name
>    in the final too, within 2 px and with no more sides. `retouch` is never given `accept=`. A merge can be
>    crisper than a shot: an edge that O has as well, side for side within 1 px, 4 px or more from K, may be
>    sent to the reader with its picture. The author accepts nothing.

**Change 6. Line 5.**

> 5. The same call with the final in both places, `new_edges(final, candidate, sharp=final, inside=A)`, with the
>    same demand on its hidden blocks. Every side that it names in a chain is asked by itself: it lies in the
>    disc of 5 px round a listed light or 4 px or more from K, **and** O (beetle: both shots) steps there in the
>    same direction and colour, by 10 or more, within 1 px. If 8 sides that touch fail that, the line is missed.
>    Must fail, and is run: **(a)** K laid back from the shot, its rim cut hard; **(b)** the final with a flat 16
>    steps added on K, cut hard: line 5 must name it, and it is told whether line 4 does, which should be blind
>    there; **(c)** the ring of K alone, 2 px wide, laid back from the shot.
>    **Where neither sees.** 40 blocks of 6 x 7 px and 25 steps, by lot (seed 43), half of them with their
>    middle on the rim of K and half on the rim of H, are laid on the final one at a time. Line 4 or line 5
>    must name 36. The places that both miss are listed and come to me with Gate 0.

**Change 7. Line 6.** The three patches begin at 12 steps and sit on the rim of H alone.

> 6. As it stands, and three more of the shape of K grown by 2, laid at K. Lines 4 and 5 are asked for each
>    patch by themselves; **each of the first three is named by both, each of the three at K by line 5**. A
>    seventh, of the shape of H, its light within 6 to 10 steps, is laid too. What names it, if anything, is told.

**Change 8. Line 7.** The definition, and the bar in K:

> *Lighter* is over 12 steps above the highest px that either shot has within 2 px; *darker* is over 12 steps
> under the lowest. In K grown by 3 the calm light alone is asked, and there the bar is no 0: no more things,
> and none larger, than the second highest of 20 clean places of the final, where the same shape is asked
> against its own calm light.

**Change 9. Two new lines, and a try that goes.**

> 9. **The seam.** For each border between two kinds of light in A (the rim of K or of whatever stays of the old
>    fill, and the rim of H) the light is averaged in bands of 3 px, four on each side, over each quarter of the
>    border, without px within 6 px of a listed light. The value is the greatest step between two bands that
>    touch, in the worst colour. The same borders laid at 20 clean places of the final (seed 44, 100 to 400 px
>    away, off every fill, mend and off A) give the bar: the second highest of their 20 values. The candidate
>    stands at the bar or under it. Must fail: 8 steps added in a ring of 4 px round K.
> 10. **Skin and no smear.** In the px that were drawn, 3 px in from their rim, the spread of the light less its
>    blur of 2 px, in green, over the same in the ring of 10 to 30 px round A. It lies between .7 of the lowest
>    and 1.4 of the highest of the same 20 places. Must fail: the calm light laid on K.
>
> B3, smooth light, is struck out: by line 10 it cannot pass, and a try that cannot pass is no try. In its place:
> B3, a second patch named by hand.

My first form of line 9, by arcs of 16 px, failed in the probe: it turned a clean first try away and hardly told
the ring. The form above was the second. There the bar was 13.8, the final 11.8, the true skin 11.0, the clean
first try 13.3 and the ring of 8 steps 19.8. (MEASURED) It is close, and it did not see 8 steps on all of H (11.8).
For line 10 the clean skins gave .91 to 1.07 less the two outermost, the true skin 1.02 and smooth light .00.
(MEASURED) If a must-fail passes on the real pictures, the line is not met by silence: it comes back to me.

Two things about the tries, no bar. **The beetle's fill takes 1,029 px of true skin with the fibre**: the hole has
1,715 px and the fibre 686. The first try could do what S1 does: bring the merge's own light back where no fibre
is, and draw only the fibre. That would bring the blue light at 4513,3260 back too, and every px that is not
drawn cannot carry a stem. If no kept file has that light, the page should say so. **S3's "another edge of the
crumb" and the width of every join** are to be written down in px now. The skirt that comes back with S1 is
decided by exactly that number, and it may not be found by trying.

## Gate 0: the checks are tried on what is there

All of it before a candidate, and all of it on pictures that exist or on plants. One table comes back to me.

> 1. The script of lines 1 to 10 is committed, and its hash is written here.
> 2. The outline of the stem is drawn by hand on the present beetle, as a mask, before line 7 has run.
> 3. Line 7 is run on both finals with the numbers as they stand. **The beetle: named things cover half of the
>    stem's px or more. The scarab: a darker thing is named within 3 px of each of the two lights.** And
>    the beetle's final stands over the bar of change 8, or that bar lets the stem through. If the beetle
>    fails, line 7 sees too little, and point 7 follows. If only the scarab fails, the page says that line 7
>    does not see small lights that are gone; line 2 with its list asks for them, and line 7 stands for the rest.
> 4. The stem is planted at 10 clean places by lot (seed 45), cut from the final by its mask with the old fill's
>    soft edge, and again at half its height. Line 7 names 8 of the 10. How many of the half ones is told.
> 5. Line 7 is run at 20 clean places with the shape of A. Beside K it names a thing at 2 of them at the
>    most; in K they give the bar of change 8.
> 6. Every must-fail of lines 1 to 6, 9 and 10 is run, and the bars of 7 to 10 are written down as numbers.
> 7. If a number must move, the reader says to what. It moves once. Points 3 to 6 are run again, with new lots
>    (each seed plus 100). Then it stands. If it fails again, line 7 is *not known* and there is no candidate.

**After the first px of a candidate nothing moves.** The sentence "a bar changes only by the reader's word"
leaves a door open, and I do not want the key.

> From the first px of a candidate on no line, number, seed, mask or script changes in this round, by nobody's
> word. A line that turns out to be unable to judge is *not known*, which is not met. Whoever wants another line
> writes it for the next round. What comes back to the reader is: line 0 if it is missed; the table of Gate 0; an
> edge under the last sentence of line 4; and the numbers of every try before a card is made, the bad ones too.

## The readers' cards

As written a reader can tell much from the cards alone.

- **The place gives the kind away.** Candidate, finals and patches all lie at one place, eight cards of twelve.
  The four clean ones lie elsewhere. The page also says that a loose thing was taken out. In a clean place no
  loose thing is in the shot, so the reader knows that it is clean, and the check "at most 1 of 4" means nothing.
- **The candidate twice is the same file twice.** So are the two finals. Eight cards of one place, side by side,
  can be compared with each other, and the odd one is found without looking at the skin.
- **A reader here is a program that can read files.** This page lies in the repository and names both places.

> - The four clean cards get a loose thing in **both shots**: the crumb or the fibre, cut by K grown by 3 with
>   a soft edge, laid at the middle. The picture on the right is the final there, untouched. The four clean
>   places have no mend, and the marks have the same shape as on the other cards.
> - The patches: two at H, and two of the same shape at clean places that got a loose thing in the same way.
> - The second showing of the candidate and of the final is turned over, left for right, with its shot, and its
>   middle moved by 10 to 20 px by lot. One clean card and one patch are turned over too.
> - The cards are named 01 to 12 by lot, another lot for each reader, all of one size, written in one go, with no
>   words in the file. The folder lies outside the repository and its name says nothing of a retouch.
> - A reader opens one card, writes his line, and only then opens the next. He goes back to none. He is told to
>   open nothing but the folder, to run no measure on the cards and to say at the end what he opened.
> - He is told in the same words as now what was taken out, "at most of these places".

And the counting:

> - Whether a reader counts is settled from the patches and the clean cards alone, before anybody reads what he
>   wrote of the others. **He names all three of the hard patches of 12 steps or more**, by a place within 10 px and
>   a word for an edge or a patch, and something at no more than 1 of the 4 clean cards. What he says of the
>   weak patch is told. Two new readers may be asked for, and no more.
> - What a void reader said of the candidate is kept in the record. If he named an edge on it, that is told.
> - For the scarab "a light is missing" ends the candidate. For the beetle it is told, and it ends nothing: the
>   final lacks the blue light too.

"One such word ends it" stays. It will turn away honest candidates: a reader who errs at 1 clean card in 4 errs
at least once in four looks in two cases of three. (DERIVED) That is the side on which to err here.

The line "if nobody names the missing lights or the stem on the final, there is no candidate" is a good one. It
stays.

## Beside what the coordinator asked for

| Asked | As written | |
| --- | --- | --- |
| Outside the footprint 0 px off, margins fixed before | line 1, A of 3 and 7 px | held. The reach is asked by change 1 |
| The two lights at .8 of the lower shot | line 2 | held; the second light's lower shot is 1,092 and not 1,239 |
| Crumb and fibre still gone | line 3 | **weaker**: a ghost passes. Change 4 |
| No made edge that a person has not accepted | line 4: none at all is accepted | stricter; but blind along edges of the final. Change 5 |
| A planted patch of the fill's size is caught by the same check | line 6 | held from 12 steps on. Under that only change 9, in part |
| Cards for two fresh readers, both shots | line 8 shows **one** shot | **weaker**: the second shot is missing |
| Full size and 3 times, sources hidden | line 8 | held in the words, not in the cards. Above |
| The planted patch must be caught as a card | 3 of 4 | **weaker**: a hard one may be missed. Above |

For the second shot:

> The card shows both sharp shots, on the left and in the middle, their order by lot, named as shots, and the
> picture with no name on the right.

## What I did not do

I opened no final, no shot and no mask, so I do not know how near the lights lie to the crumb, how large A is or
whether the stem lies in K. The numbers in my own lines (.05, quarters, 3 px bands, .7 and 1.4) are choices
too. They were tried on one made animal of my own, which proves little for a real one. That is why the bars come
from clean places, and why Gate 0 tries them before they count. The words for the cards were tried on nobody.

## After line 0: the reach was missed, and what follows

Read: the page, the two control programs, `checks.py` and `tries.py` at 2ac130276, `through.py` of the bench and the
last row of both finishes. The numbers of line 0 are the author's. I ran nothing and opened no picture. The table
of Gate 0 was not here.

**Line 0 is met where it counts: both controls are 0 px off.** The missed clause was my own, and it was a bad one.
It asked how far the *fill* reaches, but it read that in a picture where the crumb and the fibre are back and the
look has run over them. No candidate has them. The miss stays on the page as a miss. The clause is replaced,
and no try hangs on the old one.

### (a) and (c): whose reach is it, and must it be measured first?

It is the look's, and the author's cause holds. With nothing laid in, the last row reads the kept light and nothing
that says which px are held (VERIFIED, `run` in `through.py`). The control is 0 px off, so the program gives the same
picture for the same light. If the light is the same outside A, only the look can carry a change there. (DERIVED)
Its programs also reach as far as was found (DERIVED from the code):

- **Scarab.** The look pales and darkens a place whose surroundings are bright and without colour. It asks that of a
  blur of 2.5 px, which ends 10 px out. The page has 10 px, and every one of the 85 px darker.
- **Beetle.** The look takes small bright things off the skin by a disc of 3 px and 15 steps outward of 1 px: 18 px
  along a row, more aslant. With the fill's own soft edge the 21 px of the page are what one expects.

**No run with the look's reach switched off.** That is another look, and it would prove less. One count is missing and
is needed: the light itself, which needs no new run of the finish.

**A stays as it is: H grown by 3, and by 7.** A is where light may change. It is no matter of how far a look carries.

> **Reach, in place of the old clause.** L is every px whose light, as the last row reads it, differs between the
> control and O, in any colour, by any amount. **0 px of L lie outside A.** For the beetle L is counted from the
> kept run and not from the typed hole. If one px of L lies outside A, no candidate is made and it comes to the
> reader. The old clause stands on the page as missed: 85 and 137 px. How far the look carries a change is asked
> of the candidate, by line 11.

### (b) Laying the light back before the look

**Yes, it is the right road.** O's px carry the shadow that the crumb throws through the look, up to 5 and 12 steps at
the rim of A. Cut from O, that shadow would lie on the skin as a ring round a crumb that is no longer there. Before
the look there is nothing to throw it. It is also the order in which the finish works.

It stays a change of one place, and no new file, by three things: the final's TIFF is what is opened and changed; A is
the only place where a px is written; and line 11 asks how well the two fit at the rim. "0 off outside" keeps its
full meaning: the candidate's TIFF against the final's TIFF, all px outside A, 16 bits. It does **not** say that the
look would have given those px. That difference is real, small if all is well, and line 11 makes it a number.

> **W** is the picture of the last row, run once over this light: outside A the kept light, 0 px changed; in A the
> merge's light by 1 - E and the old fill's kept light by E, mixed as light. W is no candidate and is never saved
> as a picture beside a final. **The candidate** is the final's TIFF, and in A
> `final + R * (W - final)`, rounded once to 16 bits. R is a quarter, a half and three quarters in the first three
> px inside the rim of A, and 1 further in. S1 ends there. S3 has its own W, with the wide E. S2, B1, B2 and B3
> then cover E in that picture, by `retouch`. W is made once for each E, and its hash is told.
>
> **Line 1** stands as it is. One more must-fail: W itself, given as the candidate, if it differs outside A at all.
>
> **Line 2**, in place of "Within 3 px of its middle the candidate is O, 0 off": within 3 px of the middle of each of
> the two lights the light under the look is the merge's, 0 off; R is 1 there; and the candidate is W, 0 off. The
> heights are asked as before, of the candidate. O's own heights are still told, and still stop the work if they are
> under .8 of the lower shot.
>
> **Line 9** takes the rim of A as one more border. Its bar is made again with it, at the same 20 places.
>
> **Line 11. The fit at the rim.** W against the final, outside A: **no px is over 3 steps off, and of the ring of 10 px
> round A at most 1 px in 100 is over 1 step off.** Told: the most, where it lies, and how far from A the last px over
> 1 step is. Must fail: O in the place of W, on both animals. If the line is missed, every try with that W is
> missed. A is not widened and R is not changed.

In lines 3, 4, 5 and 7 O stays what it was: the thing itself, and a witness of what the merge has.

### (d) The hair at the fibre's upper end

**It is not brought back in this round, and that is no fault of the candidate.** It hangs on a loose fibre, so it is more
likely dust than skin. Nobody can say so for sure (ARGUED). Brought back it would run up to E and be cut off there: a
stump with a hard end, made by us. As a true thing given back it would be worth little, and it would cost the line on
which everything hangs. What the final shows of it outside A stays, for nothing is changed there.

> **T**, the hair: drawn by hand on O before W is made, with its hash here: its px inside A, by its own width. For the
> beetle E is made from K and T together, in the same way as from K alone. K does not change. Added to line 3: of the px
> of T where O stands 15 steps or more over the calm light in green, at most 2 in 100 lie nearer to O than to the calm
> light, summed over the three colours. Must fail: O. The px of T are *drawn* and are told as such, with one
> sentence on the page: a pale hair at the fibre's end was left out by choice, and it may be the animal's.
> The readers are not told of it. If one names it as missing, that is told and ends nothing. If one names an
> edge, a cut or a line where it stops, that ends the candidate as any other.

### What this does to Gate 0

> The masks change once more, before W and for reasons that no number of Gate 0 gave: E of the beetle, and the rim of A
> in line 9. The bars of 9 are made again for both animals, the bar of 10 for the beetle, the new must-fails are run,
> all with the same seeds. The other rows stand. `checks.py` and `tries.py` get the new words, and their hashes and
> those of the masks are written on the page. The table goes to the reader with the count of L.

**Then, and not before, W may be made. W is the first px of a candidate.** From there on nothing on the page changes.

What I did not do: I did not measure the cause by a run, and I have not seen the hair. The 3 steps, the 1 in 100 and
the ramp of three px are choices of mine, made before there is a W. That the lights lie 3 px or more inside the
part where R is 1 I do not know; the program must ask it, and if not, it comes to me.

## After Gate 0: the last word before a candidate

Read: "What Gate 0 gave" and the programs at 6ef543d2f. Seen: the author's two drawings of E over O, enlarged, with the
two proposed outlines laid over them by me. No kept picture was opened and no line was run. The numbers of Gate 0 are
the author's.

**The scarab may begin**, with the tries S1 and S3 alone, once the four steps at the end are done.
**The beetle may not, in this round.** It has no candidate, no cards and no second Gate 0.

### Why not the beetle

Every try of the beetle draws new skin over some 1,000 px. The lines that were to judge new skin do not work there: line 7
lets the stem through in K, line 9 sees nothing, line 10 lets the calm light pass, and line 3 fails the final itself. Line
4 may not know what it sees (26 of 33). The clause on L is missed. Each could be loosened, and then nothing would stand
between a bad fill and the readers.

For the next round, as findings and not as rules: A follows the square reach of the fill's own edge; the
whole thing is outlined by hand, its pale middle too (the outline on the page is a fair start, but it cuts the fibre's upper
end, which only K holds); the calm light is spoilt by the glints round it; the small blue lights touch E.

### The scarab: what a try is now

S2 is struck. It would draw 2,000 px and more anew, and by Gate 0 no number can judge them. **S1 and S3 draw nothing.** Each px has the
merge's light, or that of the old fill, which is in the final already, or a mix of the two along the rim of E. That
can be asked exactly, and it makes three weak lines needless.

**1. The outline of foot and shadow: yes.** I laid it over O. It takes the grey-green foot and the dark arch under the crumb, and
with its 2 px of growth the yellow corner at 1941,1872 as well. It keeps clear of both lights. (VERIFIED by eye, on the
drawing alone.) What is left of a shadow beyond it no number can tell from dark skin. That goes to the readers.

> **P**, foot and shadow, is the outline on this page (1938,1872 ... 1940,1858), filled, less the discs of 5 px round the
> two lights. It is a person's choice. It is kept as a mask file, and file and hash are committed before W. E is made
> from K and P together, in the same way as from K alone, for S1 and for S3. K does not change.
> - **Line 3**, added: of the px of P where O is 15 steps or more off the final in any colour, at most 2 in 100 lie
>   nearer to O than to the final. Must fail: O.
> - **Lines 4 and 5**: "4 px or more from K" reads "4 px or more from K and from P".
> - **Line 7**: "beside K" reads "beside K and P, each grown by 3, less the discs". Under the shadow the old fill is lighter
>   than both shots, and must be.
> - **Told, and left covered by choice:** the light that touches the crumb's lower left end, near 1914,1864, and the small
>   group near 2005,1836. They may be the animal's. They are not in the final either.

**2. L** is met on the scarab and stands.

**3. and 4. Lines 9 and 10, and line 7 in K, are struck.** They are not *met*, and the page may not say so.

> **Struck after Gate 0, because they see nothing:** line 9 (8 steps in a ring pass on both animals), and line 7 inside K (a bar
> of 29 things and 1,304 px). Line 10 is struck because nothing is drawn. Their numbers are told and carry no weight.
> **Line 7 beside K and P stands, with 0 things.** Whether a soft seam, a pale ring or a leftover shows is asked of the eye alone.
>
> **Line 12. Every px has a light that is known.** The light under W is computed once more from the kept files, by code that
> does not use the maker of W: outside A the kept light, 0 px off; in A the merge's by 1 - E and the kept light by E, no
> px off by over 1 in 100,000 of its light. Must fail: one px of it changed by 1 in 100. In the account of the
> candidate the px where E is over 0 are *drawn*, as they are in the final, and the others in A are *chosen*.

**5.** Line 3 stands for the scarab: the final gave .017 and the ghost of 1 in 10 failed.

**6. Line 2.** What comes back is the merge's light, so the merge is the measure for the small lights. That the merge holds
three of them lower than the shots is no fault of a retouch. For the two lights that all this is about the shots stay the measure.

> The ten other lights: each stands at **.9 or more of its height in O**, in every colour in which it was listed. The seven that O
> holds at .8 or more of the lower shot must hold that too. The three that O does not hold (1921,1832; 1919,1836; 1944,1883)
> are told beside both shots. A light of the ten that lies where E is over 0 is not asked; which, is written here before W. Must
> fail: the final, at one of the ten or more; if it fails at none, this part of the line is told and no bar.

Line 1, the two lights and the kept ones in line 2, line 4 and line 11 stand word for word. Line 6 was asked in Gate 0 and is
met.

### The eye carries more, so its cards are harder

> **16 cards for the scarab**, all else as on the page: the candidate twice, the final twice, the three hard patches, the weak one,
> five clean places, and three new plants at the crumb's place:
> - **the coin**: the final with E 16 steps lighter in all colours, with E's own soft edge;
> - **the ring**: the final with 8 steps added in a ring of 4 px round E;
> - **the leftover**: O in A, with the final laid over K shrunk by 2 px, its edge a blur of 1.5 px.
>
> One of the three is turned over, by lot. All are made and hashed before W.
>
> **A second question**, for a shot holds the thing and its shadow too, so the first cannot find them: *Is anything left of
> the loose thing, or of its shadow, inside the marks? Say what and where, or "nothing".*
>
> **A reader counts** if he names all three hard patches, the coin and the leftover, each at its place, and something at no more
> than 1 of the 5 clean cards, by either question. What he says of the ring and of the weak patch is told. If neither
> names the ring, the page says that a soft seam of 8 steps would not have been seen by anybody.
>
> **The candidate ends** if one of the two names on it an edge, a patch, a cut, a line or a ring, or, to the second question,
> anything left of the thing or its shadow. It ends if one calls a light missing that lies where E is 0. A light missing under E is told and ends
> nothing.

### Four steps, then S1

> 1. These words stand on the page and in `checks.py` and `tries.py`. The mask files, the three plants and the programs are hashed
>    and committed.
> 2. The must-fails that are new or whose masks changed are run on the final and on O: line 3 with P, line 5 (a) to (c), line 7
>    (the final is darker at both lights), line 12.
> 3. Two controls of the maker of W, by the very path that S1 takes. **E = 1 in all of A gives the final, 0 px off. E = 0 in all
>    of A gives O, 0 px off.** Both over the whole picture.
> 4. If all of this holds, W may be made without asking me again. If one thing fails, there is no candidate in this round. Nothing
>    is mended.
>
> Then S1; and S3 only if S1 misses a line. If S1 ends at the readers, S3 is not shown to them. The numbers of each try come to the
> reader before a card is made. If both miss, the final stays as it is.

The controls matter for a reason of their own. In O the px of the fill were free, so a mend of the finish could lie over them. In
the maker of W they stay held, and there none can. If a mend touches this place, E = 0 will not give O, and that must be known
before W and not after.

What I did not do: I did not see the crumb in the kept files, only in the author's drawing. The new plants have been tried on
nobody. If the coin is too faint for the readers, both are void and there is no candidate. That is the price of striking line 9.

## After S1: the round is closed

Read: the README and the programs at 13efdeef6, and the red test at fe650d8ab. The numbers of S1 are the author's. I
measured one thing myself, on the author's drawing `see4` (8 bits, the final and O at the place) and on no other picture.

**The round for the scarab ends here. S1 is missed, S3 is not made, the final stays.** No line was wrong enough to
save S1. Line 5 did what it is there for.

**The rim fault is one that my review of the call did not find.** It is on main. I had asked whether px *outside* a part stay, and never
whether half of a light leaves half of what was there.

### Why no S3, not even as a try that is no candidate

Through the call it misses line 2 for a known reason, and its rim would trouble lines 4 and 5 as well. It would cost a run of the
look and answer whether a *wider* E is better. The next round should not ask that at all. What was wrong with this
picture is two lights, and S1 gave back some 3,000 px round them: the skin along the crumb, a light cut by the rim of E, ten small
lights that nobody had missed. That was my ruling as much as the author's plan, and it was too much.

One thing may be told, for it costs no run: S1 put together by the page's formula from the W that is there, held against lines 2, 4
and 5. It tests the sentence "mending the call alone would not save S1", which is DERIVED so far. It is no candidate, it
is shown to nobody, and no bar is moved by it.

### Can the merge's light meet the old fill at all, without new skin?

**Where the two are the same skin, yes.** Over a soft edge of 1.5 px at most 27 in 100 of the difference falls between two px that touch.
Line 5 begins at 10 steps, so it speaks only where the two differ by some 38 steps or more. (DERIVED) That is no
seam between skin and skin. There something else is cut: a rest of the crumb, or a light. Round the two lights it looks better:

| Distance from the nearer light | O less the final, middle px, red, green, blue | 90 px of 100 are within |
| --- | --- | --- |
| 5 px | -13, 1, 37 | 50 steps |
| 7 px | -4, 2, 15 | 37 |
| **9 px** | **1, -1, 1** | 38 |
| 10 px | 0, -.5, 0 | 42 |

(MEASURED on the drawing, 3 px or more from the outline of foot and shadow.) From 9 px on the two agree in the middle px. The blue nearer
in is the light's own fringe. The tenth that differs by up to 40 is not explained: a rest of shadow, or grain. So it can work and is not sure to.

### The next round: one try, and then an end

> **N1. The two lights alone.** Weight 1 within 7 px of the middle of either light, falling smoothly to 0 at 11 px, and
> multiplied by 1 less the soft mask of K and P. The merge's light comes in by that weight, before the look. A is where the weight
> is over 0, grown by 3 for the ramp R. Everything else in the old fill stays. No other light is given back, and none is
> asked. **There is no second try.** If N1 misses a line or ends at the readers, the record says: *the two lights
> cannot be brought back by these means without a fault that shows; the final stays.* Crumb 5 is then closed.
>
> The lines are those that stood at the end of this round, with these changes:
> - **Before any real picture: the formula, px for px.** On made skin with small lights, `old + m * (light - old)` under a mask with
>   quarters, one with a blur of 1.5 px, and a hard one, by `given` and by `other`: 0 px off by over 1 of 65535, under the rim as
>   well. Must fail: the call as it is on main.
> - **On the real picture, before any other line:** the candidate against the same formula, by code that does not use the call. Line 12
>   asked this of the light under W. It must be asked of the file that comes out as well.
> - **A sentence of the call stops the try.** The call had said that smooth light without any detail stands there, and nobody was
>   bound to listen. Any sentence that the page does not name beforehand is a miss.
> - **No light is cut.** Every light that stands 20 steps or more in both shots lies with all px within 3 px of its middle where the weight is 0, or
>   where it is 1. Asked of the mask, before W.
> - **Line 2:** the two lights as before; the two kept ones at .9 to 1.1 of the final; the ten others are not asked.
> - **Line 4, the second clause.** "With no more sides" counted 16 against 15 as a fault. It becomes: the sides that lie over 2 px from every
>   side the final has there form no chain of 8. This is changed after a look, and the page says so. It must fail on a plant: an edge
>   that the final has, made longer by 8 sides.
> - **Line 5 and its 8 sides stay.** So do lines 1, 3, 7 beside K and P, 11 and 12, and the 16 cards. The coin, the ring and the leftover are
>   made again for the new, smaller place.
>
> Lines, masks and plants come to the reader once more before W. What was seen in this round is written on that page: S1, its misses, and the table
> above.

The S1 file is shown to no reader of the next round, and nobody who has read this page can be one.

### The fault in the call

> The round is closed with this word, so the mend may begin at once, on the branch. The test at fe650d8ab stands first and is
> red. It loses its mark of an expected failure with the mend. Beside it: a small light under the rim keeps its height by the
> formula; `other` through another file; a part that is *moved* still leaves filled ground behind it, also under its own soft rim. Without the
> mend each of the first two is red. Until it is on main, the help of `given` and `other` says: not with a soft rim.

Whoever has used `given` or `other` with a soft rim since the call came to main has smooth skin under that rim. I do not know
of anybody; the coordinator should ask.
