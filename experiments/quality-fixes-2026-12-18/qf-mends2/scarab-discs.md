# The green scarab's final without seven of its discs

2026-12-28. For this photograph only, not timed, not cleared. The review of the scarab's discs is in
`reviews/review-scarab-discs.md` on the reviewer's branch, 03a54d8d1. It found that 7 of the 27 discs that
can be judged are farther from the sharp shot than what they replaced. Five of them put a light there
that the shot does not have. The old rule asked whether an old light got lower, and never whether the
old light was true. It is the same rule at work as on the [black jewel beetle](README.md).

x, y are px of the upright merge. In the file x is 44 more and y is 181 less.

## The seven, and where each was laid

| Disc | px | Laid where |
| --- | --- | --- |
| 3792, 2660 | 7 | in the mask of the mends, before the finish's last row |
| 3183, 2134 | 4 | the same |
| 3943, 5329 | 4 | in the mask of the merge without the grid, before the last row |
| 2946, 3010 | 3 | the same |
| 4261, 4881 | 5 | in the finished picture |
| 3919, 5506 | 4 | in the finished picture |
| 4068, 5270 | 3 | in the finished picture |

So all is laid again in its old order from the kept files, with 61 discs for 68, and no patch is pasted. No
fold is made. The last row of the finish reads up to 48 px round a px that changes. So the first four can
move px up to 48 px outside their rim, and the last three only 4 px.

## Pass lines, written before the run

Set by the coordinator:

1. `both-4` differs from `both-3` only within the seven discs and the laying's own reach of them. The reach
   and the count of px are given. The cores of the four neighbours that must stay, 3909, 5512 and 3926,
   5507, 4063, 5279 and 4073, 5272, equal `both-3` to the px. Shape and bit depth are the same. No ground
   px is lit.
2. Dimmed lights from `both-3` to `both-4`, colour by colour, by rule C's measure and by the ring's beside
   it. Each light named gets a card.
3. A blind deck for a reader who has never seen the scarab. At each of the seven it shows the sharp shot
   through the finish and the two files without a name. The cards of line 2 are among them, and hidden
   checks as in the beetle's second deck. The key is sealed outside the folder. **`both-4` is farther at none
   of the seven, and nearer at five or more.**
4. One sheet of the seven places at 3 times, `both-3` beside `both-4`, one framing, under 8,000 px a side, and
   the usual files. The author places nothing.

Set by the author, before the run:

- **The way is proved first**: the same steps with all 68 discs must give `both-3` back to the px.
- A core is the disc of the px given in its list: 4 px at 3909, 5512, 3 at 3926, 5507, 6 at 4063, 5279 and 4 at
  4073, 5272.
- A light is named by the ring when it falls by over a fifth and the shot has four fifths of it. By C it is
  named when its own level lies under four fifths of the old and of the shot's. Where no shot is kept, a fall
  is named by the two files alone.
- The shots on the cards are the reviewer's, taken through the whole finish. Each was chosen by the ring
  round the disc alone, where the two files are the same.
- 16 checks: 4 cards with one file on both sides, 6 with a light wiped out on one side, 6 cards shown twice
  with the sides changed. One slip of each kind is forgiven.
- Added after lines 1 and 2 were counted and before a card was drawn: the two neighbours whose cores moved,
  4063, 5279 and 4073, 5272, get a card each. They are counted apart and not among the seven.

## What came out

`python -B scarab-discs.py merge`, `lay`, `look`, `deck`, `files`, `sheet`. All MEASURED. No fold was made, and nothing
ran on the card.

**The way is proved.** With all 68 discs the same steps give `both-3` back: 0 px differ. `both-3` is the placed
final byte for byte. The merge without the grid comes back bit for bit in the squares round its two
specks. Without them 178 of its px change.

| Line | Result | |
| --- | --- | --- |
| 1. Differs only within the discs and their reach | 7,416 px differ, 0 beyond the reach. 655 of them by over one step of 255, the farthest at 7.6 px from a disc's middle | PASSED |
| 1. Cores of the neighbours equal to the px | 3909, 5512: 0 of 49 differ. 3926, 5507: 0 of 29. **4063, 5279: 11 of 113, by 3.7 steps at most. 4073, 5272: 32 of 49, by 12.3 at most** | **FAILED at two of the four** |
| 1. Form and ground | 9143 x 6698 px in the file, 16 bits, as before. 0 px lit, 0 newly black | PASSED |
| 2. Dimmed lights | 4 fall by over a fifth over the ring. The shot has one of them: 4068, 5271 blue, 15 to 5 steps, the shot 19. C names one: 2946, 3010 blue, 76 to 31, the shot 45 | Listed. The first has a card of its own, the second is one of the seven |
| 3. The blind deck | 26 cards: the seven, one named light, the two neighbours, 16 checks. Nearer at 6 of the seven, **farther at 2946, 3010** | **FAILED** |
| 4. The sheet | seven places at 3 times, 1212 x 4934 px | made |

**The reach**, from a disc's middle: 53 to 56 px for the four laid before the last row, which reads up to 48 px,
and 5 to 8 px for the three laid in the finished picture. Beyond 8 px nothing moves by over one step.

**Why two cores moved.** 4068, 5270 lay in the finished picture, 3 px whole and soft up to 7 px. The middle of
4073, 5272 is 5 px away and that of 4063, 5279 is 10. So the disc that went lay over a part of both. To keep
those 43 px one would have to paste them from the old file, with the light that was to go. The author left
them. The lights themselves are whole: the middle px and the brightest px of both cores are the same.
The 43 px are a little nearer to the shot than before: 10.1 for 10.5 steps at 4063, 5279 and 18.0 for 18.9
at 4073, 5272, by the shot of each. The blind deck asks both.

**The seven, by the distance to the reviewer's shot**, over the px that moved by over one step:

| Disc | `both-3` | `both-4` |
| --- | --- | --- |
| 3792, 2660 | 11.4 | 3.3 |
| 3183, 2134 | 7.8 | 6.2 |
| 4261, 4881 | 10.1 | 3.2 |
| 3919, 5506 | 9.7 | 5.2 |
| 4068, 5270 | 14.2 | 6.7 |
| 3943, 5329 | 11.2 | 4.5 |
| 2946, 3010 | 12.6 | 6.7 |

This is the measure by which the seven were chosen, so it cannot judge them. The blind read does.

**What a person sees.** At 8 times the seven are plain. At 3 times one must look where the marks point. On a
whole screen there is nothing.

The files lie in `qf-mends/both-4` in the scratch, the TIFF with the sha b3bc92592100. The deck lies in
`qf-mends2/scarab-deck` and its key in `qf-mends2/scarab-deck-key`, sha 810bfca872ac. Tried before it was drawn, with
three made-up sets of answers: all nearer passes, one farther fails, and always "left" is not counted.
To count: `python -B scarab-discs.py count DECK KEYS ANSWERS.json`.

## What decides the placing

The coordinator's rule, written here before any answer of the reader existed.

**Line 1 failed as worded, and stays recorded as failed.** Two of the four cores are not equal to the px,
because the disc that goes lay partly over both, and the review forbade pasting. The blind read decides:

1. At none of the seven is `both-4` farther, and at five or more it is nearer.
2. Three cards hang on the disc at 4068, 5270: the neighbours 4063, 5279 and 4073, 5272, and the blue light at
   4068, 5271. If `both-4` is farther at any of the three, that disc goes back in. Then `both-5` is made
   without the other six only, by the same lines. The cards of the six stand as they were read. The three
   are read again only if a px of theirs differs from `both-3`.
3. The hidden checks as the count demands them.

So a file is placed only if every light that the change touched was judged nearer or alike by somebody
who did not know which side was which. That is what line 1 was for.

**Why rule C does not name the blue light at 4068, 5271, and the ring does.** The light is two px wide. Its
brightest px falls from 38 to 29, the shot has 43, and the ring's measure sees that: 15 to 5, the shot 19. C asks
the mean of 3 x 3 px, and that does not fall: 21.7 to 22.1, the shot 23.9. The same light is spread over more px.
So C is blind to a real light of one or two px that is smeared. That is why the ring's count stays beside it.

## What the blind reader said, and why `both-4` is not placed

A reader who had never seen the scarab read all 26 cards. The answers were sealed before the count and lie
here as they are: [scarab-deck-answers.json](scarab-deck-answers.json), sha
00c0ee0870469c2fda8fc3d5a34a4f68201aace8ac5d68aa902852679dda7766. The coordinator counted them. No slip in any check.

- The seven: nearer at 6, alike at 0, **farther at 1**, 2946, 3010. The line asked for none, so it FAILED. By the
  rule written before the read, `both-4` is not placed.
- The blue light at 4068, 5271 and the two neighbours 4063, 5279 and 4073, 5272: nearer, all three. So the disc
  at 4068, 5270 stays out.

**Two readers disagree at 2946, 3010.** The first saw a pale spot that the shot has not. The second, blind, saw
the shot's pale patch with the disc, "nearer in form, though greyer", and none without it, and was not sure.
Blue stands 76 steps high with the disc, 31 without it, and 45 in the shot. So neither is right, and the
disc stays, as in the placed final.

## `both-5`, without six: lines written before the run

Set by the coordinator. It leaves out 3919, 5506; 4068, 5270; 3792, 2660; 4261, 4881; 3183, 2134; 3943, 5329.

1. `both-5` equals `both-4` to the px everywhere outside the reach of the disc at 2946, 3010, and `both-3` to
   the px inside it. The reach and both counts are given. Then each place where it differs from the placed
   final has a blind card that was read as nearer. No new deck.
2. No ground px lit, shape and bit depth the same. The laying with all 68 discs still gives `both-3` back.
3. Dimmed lights from `both-3` to `both-5`, by the ring and by C, are listed. Each must be one that has a card
   read as nearer already, or it gets a card and waits.
4. The files as for `both-4`, and one sheet of the six places at 3 times.

### What came out

`python -B scarab-discs.py both-5 merge`, `lay`, `look`, `files`, `sheet`. All MEASURED. No fold, nothing on the card.

| Line | Result | |
| --- | --- | --- |
| 1. As `both-4` outside the reach of the disc at 2946, 3010, 53 px | 0 of 57,921,239 px differ | PASSED |
| 1. As `both-3` inside it | 0 of 8,809 px differ | PASSED |
| 2. The way, with all 68 discs | 0 px differ from `both-3` | PASSED |
| 2. Ground, shape, bit depth | 0 px lit, 0 newly black, 9143 x 6698 px in the file, 16 bits, as before | PASSED |
| 3. Lights that fall by over a fifth over the ring | 3, all at places with a card read as nearer, see below | PASSED |
| 3. By C | 0 | PASSED |
| 4. Files and sheet | the TIFF, sha dd0e1de181bd; the sheet of six places, 1212 x 4250 px | made |

`both-5` differs from the placed final in 6,722 px, 592 of them by over one step of 255. The three falls, height over
the ring in steps of 255:

| Light | `both-3` | `both-5` | Shot | Its card |
| --- | --- | --- | --- | --- |
| 4068, 5271 blue | 15 | 5 | 19 | its own, nearer. The only one of the three that is real |
| 4261, 4881 green | 31 | 24 | 21 | one of the six, nearer |
| 3943, 5329 red | 34 | 25 | 21 | one of the six, nearer |

**The first line of `both-4` stays failed**: the same 11 and 32 px of the two neighbours' cores differ here too. Both
were read as nearer.

The mask of the grid's merge, made again here, differs from the kept one by 1 of 255 at 1,443 px. That is this
script's rounding and does no harm: the merge itself came back bit for bit in the squares round both specks.
