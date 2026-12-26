# The second beetle, read blind: which merge should a finished picture be made from?

**Harsh light: make it from `cure`. Crossed light: make it from `cure`.** `cure` is the chosen recipe
with the second read of the pits. In both captures it is nearer to the single shots than the chosen
recipe, and at no place that was looked at blind is it farther. Its prices are small and are named
below.

- **The second read holds on this fresh subject**, in both captures (MEASURED, blind).
- **The guard does not hold.** Against the chosen recipe it is nearer at 0 of the 10 places that
  change most and farther at 5. On top of `cure` it is nearer at 1 and farther at 5. It does good on
  the steep side of the wing, at three places that were seen with the sides known.
- **`untied` is neither.** It is nearer at 2 of the 10 largest places and farther at none; the rule
  asks for 3. It lifts the ground at the animal's edge by up to 0.23 DN, over the bench's line of 0.1.

The change is small. As shown, 1 pixel of the animal in 20 parts by more than 5 of 255 (harsh 4.96 %,
crossed 3.96 %), and 0.28 % and 0.21 % by more than 20. On a whole screen it will hardly be seen.
UNVERIFIED: whether the owner sees it, and prefers it.

The sheet for him is `qf-second/second-beetle-new-merge.jpg`.

## What was compared

Nine whole renders of one photograph, made by the root with one program. The reviewer built none of
them.

| arm | switches on top of the chosen recipe | seconds | peak memory, GB |
| --- | --- | --- | --- |
| harsh `unset` | none: the chosen recipe | 100 | 30.9 |
| harsh `cure` | `PYRAMID_PITS=two-reads`, `COARSE_EVIDENCE_FINEST=1` | 134 | 36.3 |
| harsh `cure3` | `cure` and `GLINT_LAYER_CONSERVE=3` | 129 | 36.7 |
| harsh `guard` | `GLINT_LAYER_SPARE=vouched` | 92 | 31.0 |
| harsh `cure-guard` | both | 131 | 37.2 |
| harsh `untied` | `PYRAMID_ONE_EXPOSURE=untied` | 92 | 31.0 |
| crossed `unset` | none | 77 | 23.8 |
| crossed `cure` | as above | 105 | 29.4 |
| crossed `cure3` | as above | 106 | 29.4 |

All ended with exit code 0. Each time is one run on a loaded PC. They are not timings under rule 51.
`cure` asks for about 5.5 GB more memory than the chosen recipe.

- The two `unset` renders have the same pixels as the masters that were chosen (MEASURED, by hash).
- `cure3` has the same bytes as `cure` in both captures. The limit that it changes refused no sample
  here. This subject says nothing about it, for or against.

## The rule came first

`rule.txt` was committed before any picture was opened (9f130e040). Three changes to it, also made
before any picture, are in `rule-change.txt`. The places were drawn by numbers and by lot (49f6dcc5e).
The answers were committed (62a3fbab6) before the key was opened.

To win, an arm had to be nearer at 3 more of the 10 largest places than it is farther. It had to be
farther at no more than 1 place by lot, keep grain and ground inside their lines, and add no clear
false thing at more than one place.

"As shown" is the recipe of the bar that the chosen picture was held against (exposure +3), without
the hand work that the chosen picture had. Every arm was shown with the black and white numbers of
`unset`, so that the tone of the whole picture could not give a side away.

## Flat controls (MEASURED, before the pictures)

| | cure | guard | cure-guard | untied | crossed cure |
| --- | --- | --- | --- | --- | --- |
| grain in dark cells, arm over unset, middle | 0.984 | 1.000 | 0.984 | 1.000 | 0.985 |
| cells over 1.25 | 0 of 41 | 0 of 41 | 0 of 41 | 0 of 41 | 2 of 227 |
| ground 40 px or more outside, greatest change, DN | 0.001 | 0 | 0.001 | 0.037 | 0.001 |

All are inside the lines. The must-fails failed: 25 % more grain reads 1.24 and 1.25, and 0.2 DN laid
into the ground reads 0.2. No cell of this animal is truly flat, so the grain line is a weak control.

## The blind look (MEASURED)

129 cells: the sharp shot, A and B, at his exposure and 2 stops brighter. All 16 hidden checks were
passed: 4 of 4 blurred sides, 4 of 4 planted lights, 4 of 4 of one picture twice, 4 of 4 repeats. "By
numbers" are places where the two differ by no more than 3 of 255. They were not shown.

| pair | places | nearer | alike | farther | alike by numbers |
| --- | --- | --- | --- | --- | --- |
| harsh, cure against unset | largest | 6 | 4 | 0 | 0 |
| | by lot | 2 | 8 | 0 | 0 |
| | flat dark | 0 | 4 | 0 | 0 |
| harsh, guard against unset | largest | 0 | 5 | 5 | 0 |
| | by lot | 0 | 7 | 0 | 3 |
| harsh, cure-guard against unset | largest | 6 | 3 | 1 | 0 |
| | by lot | 4 | 6 | 0 | 0 |
| harsh, untied against unset | largest | 2 | 8 | 0 | 0 |
| | by lot | 0 | 4 | 0 | 6 |
| harsh, cure-guard against cure | largest | 1 | 4 | 5 | 0 |
| | by lot | 0 | 4 | 0 | 6 |
| crossed, cure against unset | largest | 8 | 2 | 0 | 0 |
| | by lot | 1 | 9 | 0 | 0 |
| | flat dark | 0 | 4 | 0 | 0 |

`cure` and `cure-guard` both pass in the harsh light. The straight pair decides, and it says `cure`.

What was seen: the chosen recipe turns some dark places into a flat patch, teal, olive or red. `cure`
has the grain and the small points of the shot there. The best places are the strip beside the seam
(3180, 6500 and 6820), a pit (2620, 5660) and, crossed, the scar at the seam (3300, 5180).

One reader looked. He could often guess the kind of an arm from the kind of its change, though not its
name. The counts are small and other lots would give other counts.

## Every cell by numbers

This check is not in the rule. It was added after the key was opened, to look for harm that 20 places
could miss. For each cell of 40 px with real drawing: how far does an arm stand from the mean of its
two sharpest shots, in green, less how far `unset` stands? The unit is the noise of one shot.

| arm | cells | nearer by over 0.25 | farther by over 0.25 | nearer by over 1 | farther by over 1 |
| --- | --- | --- | --- | --- | --- |
| cure | 8,748 | 2,284 | 3 | 776 | 1 |
| guard | 8,748 | 6 | 143 | 0 | 40 |
| cure-guard | 8,748 | 2,196 | 89 | 756 | 33 |
| untied | 8,748 | 486 | 19 | 269 | 0 |
| crossed cure | 8,746 | 422 | 0 | 24 | 0 |
| must fail, unset blurred, harsh | 8,748 | 22 | 8,155 | 1 | 4,043 |

It agrees with the blind look. It can flatter an arm that leans on fewer shots, for then the noise of
the sharp shot is in both. The grain in the dark cells speaks against that for `cure`, and does not
settle it.

## The hunt for false things

- **The bench's `drawing`.** Harsh: 13 cells had lost their drawing in `unset`. `cure` has all 13 back
  and loses none. `guard` and `untied` bring none back. Crossed: 4 lost, 1 back, none newly lost.
- **The bench's `price`.** `cure`: new light in 1 cell, false dark gone from 7, no glint dimmer by a
  tenth, no wider rim, ground inside the line. Crossed `cure`: nothing named. `guard`: 57 glints
  dimmer by over a tenth, the worst by 29 %, and 2 wider dark rims. `untied`: the ground next to the
  animal up by 0.23, 0.16 and 0.14 DN in green in the three windows. The windows overlap, so a glint
  may be counted twice.
- **Torn glints, whole pictures.** No arm loses half the light of any glint. The count of torn ones
  moves little: 85 in `unset`, 90 `cure`, 87 `guard`, 93 `cure-guard`, 111 `untied`; crossed 0 and 1.
  31 places that hold the newly torn harsh ones, near ones shown together, and the crossed one were
  looked at. No torn glint can be seen at any of them.
- **Outside the windows**, on legs and feelers, no shot was kept. The 8 places that change most in
  each capture were judged by form alone. No fault was seen. Green and olive patches turn into grain
  there.

### The prices of `cure`, by place

1. Harsh, 3580, 3900: a false blue patch beside a hair. The chosen recipe has it too, a little weaker.
   In `cure` it stands 11 DN over the brightest of the ten nearest shots (`price`). It can be seen at
   his exposure at full size.
2. Harsh, 2740, 3700: a faint green spot by a green light. The chosen recipe has one a little higher
   up. It is hard to see at his exposure.
3. Crossed, ground: at his exposure 11,000 of 40 million px are brighter by over 2 of 255. At 2 stops
   brighter it is 1.0 million. The light of the masters there is the same to about 0.2 DN or better.
   The ground key is seeded anew on each master, and its threshold moved from 0.000268 to 0.000262. It
   is a price of that key (DERIVED). The dim shapes in the crossed ground stand in both pictures.
4. Tone: `cure` measures its own white as 1.201 where `unset` has 1.246. A picture that is developed
   with that number is a little lighter all over. This was kept out of the comparison.
5. About a third more render time, and 5.5 GB more memory.

### What the other two arms are good for

- `guard`: on the steep side of the wing the chosen recipe melts small bright flakes into soft spots.
  `guard` keeps them sharp at 4364, 4256, at 4340, 4660 and at 4140, 6220. Elsewhere it fills the ring
  of a glint in a pit and drops small points. A guard that works on steep sides alone may be worth a
  try (ARGUED).
- `untied`: by numbers its gains lie in the bright skin, where `cure` does little. Both together were
  not rendered. Nothing is known of them together.

## Not checked

- No finished picture was made from `cure`. The hand work of the chosen picture was not laid over it.
- The mix of the harsh and the crossed picture was not made or judged.
- Print size and the small sizes for the web were not judged.
- One reader, one subject, one render of each arm. No timing under rule 51. Only the program's own
  path on this PC was run, so nothing is said of the fold without the card.

## Slips

- The harsh capture's folder name was printed once into the reviewer's own output, through a filter
  that missed one kind of slash. It is in no file and no commit.
- Six windows were filled before word came that the root would rather fill them. The root found no
  harm.
- Commit 7bdcf5bab says that it holds the places, and does not. 49f6dcc5e holds them.
- A first draft of the sheet said "none of the shots" where one shot had been looked at. It was
  mended.

## The toolbox, as it was used

What was reached for, and whether it did what its page says:

| call | did it? |
| --- | --- |
| `window` | Yes. The page says about 7 GB a place; at size 1600 with 181 shots it was about 16. |
| `render.held` | Yes. It took the ticket and the slot, and heeded the quiet flag. |
| `drawing` | Yes. |
| `price` | Yes, the most useful of all. It found a false patch that the blind look had missed. |
| `sheet` | Yes. A list for each column gave harsh and crossed rows on one sheet. |
| `noise_in` | Not usable here: it wants a merge that the bench folded. Its page is clear on that. |

`drawing` and `price` took 17 and 15 minutes for the three windows of a capture, on a shared disk.

What was written by hand, and should have been a call. The search for `nearer.py` was typed after the
script was written, the others before:

- **the places where two whole masters differ most, and places by lot.** Typed: "compare two whole
  masters and find the places where they differ most"; "draw places by lot over the animal". Named:
  `texture`, `look`, `lost`, `blind`, `price`; `blind`. Written instead: `places.py`, 32 lines.
- **the sharpest shot at many places, developed like the picture.** Typed: "the sharpest single shot
  at a place, developed like the photograph". Named: `lost`, `sheet`, `fold`, `drawing`. Written
  instead: `lay.py`, 37 lines.
- **a blind look over a whole picture: a shot beside each pair, many versions, hidden checks.** Typed:
  "blind pairs over a whole picture, many places, several versions". Named: `blind`, `sheet`, `look`,
  `offer`, `texture`. Written instead: `blind.py`, 47 lines.
- **torn glints in two whole masters.** Typed: "count torn glints in two whole masters". Named:
  `lost`, and a shelf tool that cannot run. Written instead: `counts.py`, 38 lines.
- **grain in flat dark places, before and after, on finished masters.** Typed: "flat dark places
  without drawing, grain before and after". Named: `window`, `fold`, `price`. Written instead:
  `flat.py`, 29 lines.
- **two masters developed with one tone.** Typed: "develop another master with the tone of the first".
  Named: `develop`. Written instead: `devsame.py`, 11 lines.
- **is each cell nearer to its sharp shot, or farther.** Typed: "which places of a whole picture are
  nearer to the sharp shot, and which are farther". Named: `texture`, `window`, `sheet`, `lost`,
  `look`. Written instead: `nearer.py`, 26 lines.
- **the colours of the camera turned into those of the master.** Typed: "colour matrix from camera
  colours to the master". Named: `lost`, `develop`, `finish`, `foreign`. Written instead: part of
  `shots.py`, 19 lines.
- **words at the head of a sheet.** Typed: none, its page was read. Named: `sheet` has a foot and no
  head. Written instead: part of `owner.py`, about 15 lines.

The largest gap is one thing: the bench judges one window, and a whole render needs a whole picture. A
call that takes two masters, draws the places, lays the sharp shot beside them and keeps the key would
have saved most of these scripts.

Where a page misled or was silent:

- `drawing` and `price` want camera colours. Finished masters are not in them. The pages do not say
  how to bring a master back, or that it is needed.
- Reading a plane checks its hash each time, about 4 times slower than a plain read. No page says so.
- `sheet` prints a line for every file it was given. With 14 rows of files that is three walls of
  text.
- `renders` can set two masters against each other. The first searches did not name it. A late one did:
  "where does the new merge do worse than the old one".

## Where things are

`qf-second/`: `rule.txt`, `rule-change.txt`, the scripts, `places-*.json`, `answers.json`, `key.json`,
`blind-tell.txt` (each answer beside its key), the printed numbers (`hunt-*.txt`, `nearer-*.txt`,
`counts-*.txt`, `outside-*.txt`) and the sheet.
