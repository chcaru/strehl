# Diary of practitioner 2: where the dragonfly's picture loses most

The task, in its owner's words: "Show me where the dragonfly's picture loses most against its single
shots, and why, at three places. Do I have to shoot any of it again?"

## Log

- 0: read the PC's rules, the brief, the first screen (`python scripts/bench`), `guards`.
- 0: search "show where a picture loses most against its single shots, and why": `lost` first, then
  `texture`, `window`, `look`, `ask`. Right names at once. Search "do I have to shoot again": `ask`,
  `lost`.
- 0: pages `lost`, `texture`, `stack`, `stacks`, `window`, `renders`, `ask`, `why`, `written_by`.
- 1: search "open a window that is kept already, without the capture": `made_stack`, `shelf`, `window`.
  None says how. Page `look`. `stack('dragonfly')` printed one master and no settings.
- 1: read the bench's README (whole). Opened the SOURCE (`__init__.py`, `lost.py`) for one question: how
  to open a kept window whose folder is at hand. Answer: `bench.Window(folder, program=, store=)`.
- 2: pages `fold`, `finish`, `by_size`, `foreign`, `seam`, `refused`, `offer`, `along`, `develop`.
- 2: opened the kept window and drew it and the master small. The window is 1500 x 3400 of 6336 x 9504
  pixels: both wings where they overlap, with one very bright blue band in the middle.
- 1: an empty `diary.md` landed in the repository's folder, because `env.sh` ends with a `cd` there and
  a relative path followed. Seen in `git status`, removed at once. Own fault.
- 2: `texture(w, w.whole, cell=48)` over the whole window, as a search for places: 141 s, no card.
  "1770 of 2170 cells judged: strength 0.95, alike 0.99 at the median. 105 are weak." So most of the
  merge is good, and about one cell in twenty is not.
- 5: began the same on the finished master, cut to the window. One note to all on this PC's memory
  arrived: own scan ended (its process number and command line checked first) and begun again with fewer
  threads. Some 2 minutes lost; that is the PC, not the toolbox.
- 8: `texture` on the master too: 115 weak cells of 1770. Own ranking (the plane's detail that is
  missing, over the root of its light), 30 lines: the losses lie in one halo round the blue band.
- 15: drew twelve candidates by hand, five columns each: 4 planes before, sharp plane, 4 after, merge,
  master. Of these 15 minutes some 5 were waiting for a free Python place on this PC. In 4 of the 12
  the plane that `texture` named was a blurred glint and the picture was right; all 4 said `sure False`,
  as its page warns. **First right result: minute 16**: three places where a plane plainly holds detail
  that merge and master have not.
- 16: put five folds of the whole window into one hold of the card: today, without clamp, without gate,
  without lift, with the haze switch. Page `why` says it needs a processor fold and some 13 GB for a
  smaller window than this: left out for that.
- 17: began the folds again twice, both times own doing: once to let `lost` run in the same Python while
  the ticket waits (one Python each is allowed), once because the guard on own memory had been set
  to 3.2 GB where the brief says 2.5. It ran so for under a minute, holding far less. Put back.
- 19: a hard limit of 2.5 GB for each Python was set by the squad. The run began before it: begun again.
- 24: one more note (two jobs of the card at once now): begun again. The waits are the PC's.
- 20 to 30: `lost(w, at, size=96, shots=False)` at the three places, one to two minutes a call beside
  other people's jobs. All three: "IN BOTH ... Most of the detail was caught, and the master has it."
  The eye and `texture` say no. See Misled. Tried 40 px on one bare patch of wing skin: "IN BOTH"
  again, reckoned from plane 93, where the skin is sharp in 105 and 106.
- 38: the five folds were done, after some 15 minutes in the queue. Read each place in all planes and
  arms by hand (23 lines): light, share of the plane's detail, share of pixels at the darkest plane.
- 43: drew the result. `field(S, 'depth')` for the whole picture: sharp planes lie from 41 to 130 of 0
  to 150 (99 % of the lit part), none at either end of the stack.
- 47: `texture` and `foreign` on two folds, today and the haze switch: 105 and 27 weak cells, none newly
  weak; light that no near plane holds 0.69 and 0.82 % of the pixels.

## First right result

Minute 16, about 5 of them waiting for a free Python place. The cause: minute 39, of which some 15 only
waiting for the card (the `lost` calls ran in that time).

## Misled

- `lost` at 2830,5148: "IN BOTH ... The detail was caught, and the master has it. What you miss was not
  in the light: a new light, or the curve." At 3114,3472 and 2874,5104: "IN BOTH. Most of the detail was
  caught, and the master has it." True: whole patches of wing skin there are one flat tone in merge and
  master, and grained in the shots. Known from the drawing, from two planes in a row that agree at 0.98
  and more, and from the share kept in a bare patch, 0.2. The answer speaks of the strongest detail, a
  glint or a vein. Its page says so ("a large place can read 'in both' and still hold one"), so the page
  was right; but the printed headline is what an owner would be told, and it sends him to a new light.
- `lost`, `.holes`: "look round 2874, 5104: the master has 0.00 of the detail of plane 34". Plane 34 is
  a blurred disc of the glint, sharp in 68. Nearly all first-named holes were of that sort (planes 34,
  43, 52, 61, 63, 69, 71). The page warns of it in one clause; three such lines on top hide the true
  ones.
- `lost` at 40 px on bare skin, 3144,3436: reckoned from plane 93, "IN BOTH", while its own second line
  says that the master has 0.08 of plane 106. Only the fourth try, 3130,3520, said "IN THE SHOTS ONLY".
- `texture`: 4 of the 12 worst places by own ranking were blurred glints taken for the sharp plane. All
  four read `sure False`. The page says to look. Own fault for ranking them in.

## Silent

- How to open a window that lies on disk already, when its shots may not be read. Looked at `window`,
  `stack`, `help window`, a search, the README. Only the source showed `bench.Window(folder, ...)`. The
  page `lost` praises `shots=False` "where the shots are not at hand", and no page says how to come by
  the window then.
- Where to look first. `lost` says of a list for the whole picture: "not built: call it for each place
  that you doubt". It does not say that `texture(w, w.whole, cell=48)` is such a list, in one call. The
  page of `texture` does not say either that it can search, nor that `.weak` with `.where` gives places.
- That a master needs scaling before `texture` can take it: "in sensor steps". How a master gets there
  is not said. By hand: cut, turned, and its brightness laid on that of the merge.
- What a shot looks like beside the master in one colour. Planes are in the camera's colours and the
  master is not. No page gives the step between them. A 3 x 3 fit by hand did.
- The memory of `by_size`, `replay` and `why` for a window larger than size 800. Their pages speak of
  131 planes at 800. For this window the sum in the source comes to some 7 GB, so all three were left
  out. A smaller place inside a kept window cannot be asked for: they always take all that was kept.
- What it means when the merge equals the darkest plane over a whole patch. `written_by` warns that half
  of good skin has it too. The sign that told the cause was the sum before the clamp, UNDER zero light
  (minus 53 sensor steps): `fold(w, without='clamp')` shows it, and no page says to look for it.

## By hand

- Ranking of cells, 24 lines. No call; `texture` with `.weak` and `.where` is half of it.
- Master cut to the window and laid on its brightness, 12 lines. No call. `lost` does it inside.
- Row of planes, merge and master in one display, 16 lines; again for the result, 14 lines. `lost` with
  `.save` draws nearly this, but its plane cannot be chosen, and `look` shows no planes.
- Kept share, light and darkest plane for one named plane and small patches, 23 lines. `texture(w, a,
  plane=105, cell=40)` gives the first; the rest is `why`, too large here.
- Two dozen lines to open the window, watch the memory and put folds in one hold.

## Errors

- None from the bench. Three folds began again because the PC's rules changed on the way.
- "for a look only: another build filled this window" at each fold: clear, and the page had said how.

## Good

- The search named `lost` and `texture` at once for the owner's own words.
- `fold(w, without=...)` and a switch, five times in one hold: seconds each, and the cause was plain.
- `texture`: one call, whole window, 141 s, and the halo round the band stood in its map.
- `fold(...)` agrees with `w.whole` at every place judged: the parts left out are what changed.

## Result

**Where.** In the part that could be looked at, about a twelfth of the picture where the two wings
overlap, the losses lie mostly in one halo round the bright blue band, and small ones beside glints.

| Place | What is lost | The shot has it | Kept by the merge | With the haze rule |
| --- | --- | --- | --- | --- |
| A 3114,3472, front wing by the band | veins, hairs, grain: flat grey | plane 105 | 0.22 | 0.95 |
| B 2634,2752, the blue band's left end | ripples flat, ends cut square | plane 82 | 0.77 | 0.90 |
| C 2874,5104, a glint, hind wing | rim a flat grey disc, skin smooth | plane 68 | 0.82 | 0.90 |

The share is that of one bare patch inside each place (A 3130,3520; B 2660,2760; C 2866,5066).

**Why.** One cause at all three. Beside something very bright the merge takes the broad light from other
planes than the fine detail. The sum falls too low, at A and C under zero. The last clamp then lifts it
to the darkest plane's value, and a patch filled with that is flat: 96, 80 and 100 % of the patch's
pixels stand on that value, against 41 % at a good place (2900,4300), which keeps 0.95. Without the
clamp the detail is there (0.96, 0.89, 1.01) and the light is wrong, so the clamp is where it shows and
not where it begins. The gate and the lift have no part in it. The finished master brings back some of
the glints' light and not the skin.

**Shoot again? No, not for these three.** Two planes in a row hold the same detail at each. The whole
picture's depth map has nothing sharp at either end of the stack: no sign of missing depth. What helps
is another merge of the same shots with the haze rule on: 105 weak cells become 27, none newly weak. Its
price: slightly more stray light (0.69 to 0.82 % of pixels), and the engine lists the rule as not
cleared. In row B some of the square ends stay.

**How sure.** Where and why at A, B and C: MEASURED by the author alone, in placed planes of one window,
with a control place. Not known: the other eleven twelfths, whether these are the worst of the whole
picture, what was lost before the planes were laid on each other, and how a whole render with the haze
rule looks: its column is a merge before the glint layer and the restoration. A share kept can be fooled
by a wrong plane; planes were chosen by eye and `texture` together.

Picture: `out\result.jpg`. Columns: the single shot, the picture today, the merge today, the merge with
the haze rule. 160 pixels a side, drawn twice as large, one brightness for each row.

One step of the cause is DERIVED, not measured: that the broad light comes from other planes than the
detail. It follows from the sum under zero and from the haze rule mending it. `by_size` would have shown
it, and was too large for this window. Today's folds lie within 0.35 sensor steps of the whole render's
merge at 99 % of values, 5.4 at most.
