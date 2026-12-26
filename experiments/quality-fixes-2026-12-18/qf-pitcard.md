# The second read for the pits, on the graphics card

Lane `qf-pitcard`, from main 6d9ba040a. Status: line 1 not yet passed. Own checks are author-run.

`STREHL_PYRAMID_PITS=two-reads` reads the stack twice and merges its fine sizes again by how
well a plane fits the picture of the first read ([its record](qf-pitfit.md), [the whole
route](qf-pitfit-whole.md), [round 4](qf-pitdiscs.md)). The lane `qf-lostdrawing` found that
the same form brings back fine drawing that the last clamp wipes. It ran on the processor
only, and it refused the haze rule from size 1. This lane brings it to the card and tries
that rule.

## 1. The lines, fixed before any picture was looked at

| | Line | What has to fail it |
| --- | --- | --- |
| 1 | Card = processor in every value of the light, the mask and the clamp's notes: three windows, and made stacks with a short exposure and planes far too bright | one number of one key changed; one bit of one plane |
| 2 | Off = main's program, byte for byte, card and processor, with and without the haze rule | the form's own light |
| 3 | The dragonfly's wing at 2960,3570: share and likeness 0.8 or more | today's merge; the sharp plane blurred by 2 px |
| 4 | None of the twelve places of round 4 worse than the reviewed form by 0.05 | today's merge |
| 5 | Black ground: the worst ring within 0.1 DN of today, the beetle and the scarab | the clamp to each size's range |
| 6 | Flat dark places: fine structure 1.1 times today's or less; what is added stands in two planes running | a plane's own grain |
| 7 | Rims at three glints and one hard edge a subject: today + 0.5 % or less, bright or dark | a made fault |
| 8 | The beetle's green veils at 4336,3152 and 4208,3504 gone, by number and by eye | the form as it stood |

## 2. Why it refused the haze rule from size 1

VERIFIED in the record: only because nobody had tried. `qf-pitfit.md` section 1 says that
`..._FINEST=1` was "never tried with the form", and the plan of `qf-pitfit-whole.md` that "its
weights and its page stand on the rule from size 2 on". No harm is on record. The keys ask for
levels 2 to 4, which the rule reads the same way from either size. Two things change: today's
level 1, and the weight a plane has at 4 px before its factor.

So the refusal is lifted. The first read hands over the greatest evidence at level 1 as well,
and the second read weighs a plane at level 1 with the rule's share, as the first did. The
floor of the contrast rule is still asked for.

## 3. How the card does it: notes to build from

The first read is the card's fold as it is. Its accumulators are free once their sums have
been read, and the second read lives there, its scratch too. It asks for no new card memory.

After the first read, the halves joined:

1. The card resolves today's levels (`resolve`, `rel_resolve`) and the host reads them, with
   the plain sums (the mean), the range and the greatest evidence at the rule's levels.
2. The host makes today's green picture by size (`now`, `now_above`) and sends it up.

For each plane of the second read, in place of the fold's sums: the same gather, noise, lift
and pyramids; the same weights at levels 0 to 3; then

- `pit_seen`: the darkest and the brightest plane of a place and their noise over the model's;
- `pit_key`: what the haze rule holds of the plane over the greatest (levels 2 to 4), and the
  share of its weight that it keeps (from the rule's finest level to 3);
- `pit_misfit`: the plane's green against today's (levels 1 to 5);
- `pit_up_h`, `pit_up_v`: `expand`, written and not added;
- `pit_judge`: the factor (levels 0 to 3);
- `pit_take`: the factor's greatest, and the sums over a power of two of their own.

After the last plane the host reads the sums and finishes as before (`PitRead::finish`).

Where things lie in the accumulator:

| Of the first read | Holds in the second |
| --- | --- |
| `num[k][c]`, `den[k]`, k 0 to 3 | the sums |
| `zmax[k]`, `zsum[k]`, k 0 to 3 | the power of two, and the best factor |
| `lo[0]`, `lo[1]`, `hi[0]`, `hi[1]` | the least luma, its noise, the greatest, its noise |
| `usum[k][0]`, k 1 to 5 | today's green by size |
| `usum[k][1]`, k 0 and 1 | the same, brought from the next size |
| `lo[2..5]`, `lo[6..9]`, `lo[10]` | of the plane in hand: weight, share kept, factor |
| `hi[2..4]`, `hi[5..9]`, `hi[10]`, `hi[11]` | its keys, its misfits, its green at 0 and 1 |

What has to be the same to the bit, and how: the weight times its share times its factor runs
in f64 in that order; its power of two is found from the exponents of the three f32 and one
comparison, because the shader has no bit cast of an f64; `2^k` is a product of exact powers.
The extremes are gathered in the second read and not in the first: the planes are the same.

## 4. Where it stands

All own checks are author-run. The windows are the three kept ones, 20.2, 20.2 and 10.8 million
values. "The form" is `two-reads` with the haze rule from size 2, as reviewed; "from 1" is the
same with the rule from size 1.

**Line 1, card = processor.** MEASURED (`mine.py same`, `strehl window --on both`):

| | The form | From 1 |
| --- | --- | --- |
| Beetle | 0 values of the light, 0 of the mask, 0 notes differ | the same |
| Scarab | 0, 0, 0 | the same |
| Dragonfly | not run | not run |

- Whole made stacks through `strehl stack`, plain, with a short exposure and far too bright, haze
  from 2 and from 1: the card's files are the processor's (`the_cards_two_reads_are_the_processors`,
  passed). A short exposure that goes between the card's two reads is named (passed).
- **The strict test of the second read's sums failed on its first run**
  (`the_cards_second_read_is_the_processors`): 226 of 1,886,373 numbers. All sums and their powers
  of two were equal. Only the greatest factor of a place differed, at sizes 0 and 1. ARGUED: the
  shader's `max` flushes a factor under 1.2e-38 to zero. The picture asks only whether that number
  is over a far greater floor, which is why no file and no window showed it. The shader now
  compares the bits; the processor is untouched. **The mended shader has been
  built, and no test of it has run: the card's queue was long.** All the windows and made stacks here
  were folded with the shader before it.
- The comparison can fail: one key a millionth off gives 8,763 numbers, one bit of one plane 227
  (against those 226).

**Line 2, off = main's program.** MEASURED, card and processor, the same bytes: the beetle and the
scarab without the haze rule, with it, and with it from size 1. Dragonfly: not run.

**Line 3, the wing at 2960,3570**, share and likeness after the finish: today 0.38 and 0.62, the
form 1.05 and 0.92, from 1 1.05 and 0.92. Met by both.

**Line 4, the twelve places.** Ten lie in the arrays that exist; 3950,3940 and 3889,5698 were not
judged. From 1 against the form: nine within 0.03, one worse. That is 4276,4444, strength 0.97 to
0.92 (0.054), likeness the same. **Missed by from 1, by a hair.**

**Line 5, black ground.** After Develop in 8 bits the bare ground does not move: greatest change
0 of 255 on both subjects, also at 2 stops brighter. In DN, by the worst ring of the darkest
pieces, **missed by both**: beetle 0.71 (the form) and 0.75 (from 1), nearly all of it dark skin
at 5198,3032, and the bare ground there 0.04; scarab 0.17 and 0.18, innermost 0.15 in blue
(section 5). The dragonfly's window has no black ground. Its dark place at 3330,5000 rises by 2.6
and 3.3 DN in green, 6 and 7 of 255 at most.

**Line 6, flat dark places**, fine structure over today's in the middle: dragonfly 1.00 and 1.00,
scarab 1.00 and 1.00, beetle **1.33 and 1.45, missed by both**. Of the beetle's squares over 1.2,
16 and 19 are drawing that stands in two planes, 8 and 10 are mixed, none is grain. The haze rule
alone gives 1.31.

**Line 7, rims**, mean of three glints and an edge, bright and dark: beetle 0.0/-0.5 for both,
dragonfly +0.5/-0.4 and +0.5/-0.3, scarab **+3.9/-1.4 and +3.4/-1.6, missed by both**, from the
glint at 4320,4863 (+13.8 and +12.3 %). One dragonfly glint, 3089,4084, is over as well (+1.8 and
+2.0 %).

**Line 8, the beetle's veils.** From 1 clears both, by number and by eye: too light over 19.1 % of
the place at 4208,3504 and 9.6 % at 4336,3152 with the form, 0.0 % at both from 1. The light there
is 42.9 and 50.6 DN, the sharp plane's 43.9 and 49.7.

![The beetle's veils](qf-pitcard/beetle-veils.png)

*4208,3504 above, 4336,3152 below, 96 px, shown 3 times. The sharp plane, today, haze, haze from 1,
the form, from 1.*

**The review's lines**, smooth light in cells of the window, against today:

| | New, form | New, from 1 | Most allowed | Gone, form | Gone, from 1 | Newly lost, from 1 |
| --- | --- | --- | --- | --- | --- | --- |
| Dragonfly | 18 | **20** | 18 | 33 | 33 | 0 |
| Beetle | 8 | 1 | 8 | 35 | 42 | 0 |
| Scarab | 0 | 0 | 0 | 5 | 5 | 0 |

Too dark, new: 1, 0 and 2 cells with the form, 1, 0 and 5 from 1. Lost cells that come back:
dragonfly 68 and 71 %, beetle 90 and 90 %, scarab 13 and 15 %.

**The hunt's places**, too light % / too dark % of a place:

| | Today | Form | From 1 |
| --- | --- | --- | --- |
| Dragonfly 2628,2984 | 37.5/7.2 | 9.3/2.8 | 5.7/3.6 |
| 2843,3018 | 0/80.9 | 2.5/29.3 | 3.2/29.1 |
| 2828,3200 | 1.4/85.5 | 10.2/59.0 | 10.5/59.2 |
| 2778,3037 | 0.4/61.0 | 15.8/11.6 | 17.6/11.8 |
| Fails: 2212,4552 | 14.2/21.2 | 4.2/0.9 | 5.0/1.0 |
| Fails: 3163,5371 | 23.9/6.4 | 5.1/0.2 | 5.4/0.0 |
| Fails: 2797,3015 | 1.8/36.7 | 17.0/8.1 | 19.0/8.2 |
| Green 2869,3489 | 0/94.6 | 3.1/64.8 | 3.1/66.2 |
| Hole 2329,5289 | 1.0/88.9 | 7.8/50.3 | 7.9/51.8 |
| 3130,3520 | 0/28.8 | 1.0/0 | 1.3/0 |
| Beetle red 3603,3811 | 0.9/35.3 | 0/5.5 | 0/6.4 |
| Beetle fog 3759,3168 | 92.4/0 | 58.4/0 | 51.1/0 |
| Beetle 4288,4104 | 0/7.2 | 0/0.1 | 0/0 |
| Scarab violet 5025,5356 | 37.6/33.5 | 0/0 | 0/0 |
| Scarab hair 4989,5615 | 0/13.7 | 0/0 | 0/0 |
| Scarab 4137,4517 | 6.3/19.2 | 3.0/7.0 | 3.1/7.9 |

- By eye the balls at 2212,4552 and 3163,5371 stay in every arm. From 1 makes the one at 3163,5371
  a little brighter than the form does. The false red patch at 2797,3015 and 2778,3037 comes with
  the haze rule, and the form makes it smaller.
- At 2874,3578 the sharp plane is the wrong one for the rule. By eye both arms bring back the vein
  and its red points, which today and the haze rule lack.
- The beetle's fog at 3759,3168 stays: a green cloud that the sharp plane does not have.
- The hole at 2329,5289 is there in every arm. The form makes it smaller.
- 1824,3471 lies too near the cut edge of these folds and was not judged.

**What that says of the haze rule from size 1.** It clears the beetle's two veils and most of its
new light. It costs nothing in the rims or the wing. On the dragonfly it gives two cells of new
light more than the form, so it misses that line, and it misses line 4 at one place. By the lines
as they stand it is not passed. It stays an arm that has to be asked for.

**The review's warning about the bare lifted refusal** was met before it came: the first read keeps
the greatest evidence at size 1, the second weighs a plane there with the rule's share, and the
chain of evidence starts and steps from size 1. `letting_everybody_in_gives_todays_levels` holds it
to within 0.02 DN of that merge's own levels, and shows that without the share at size 1 the levels
lie over 1 DN apart. MEASURED (`same40.py`):
the card's fold of the beetle from 1 is the reviewer's own copy of that form to 0.066 DN at worst
and 0.004 DN for 99.9 % of its 4.3 million px. His copy was written apart from this code.

**Not done.** **The dragonfly's lines 1 and 2, and the strict test after the mend.** So line 1 is not
passed, and the switch register, the shelf and `check-defaults.py` say "on the processor only" as they
did; the texts for the card stand in b3f3e3e76. Of the suites only the core's
pit tests ran: 16 passed, 0 failed. The rest of strehl-core, strehl-gpu and strehl-cli, and clippy,
have not run to an end. The 62 dispatches a plane were not counted by a run. No timings.

The cost of the second read, DERIVED: every shot is read, decoded and placed twice. About 62
more dispatches a plane in the second read, and one a plane in both reads of a stack for its
number. No new card memory. On the processor about 3.5 GB between the reads and 4.6 GB at the
finish for a whole picture. Nine kernels more are built when the program starts, form or not.

## 5. The blue of the scarab's ground

MEASURED on the diagnosis lane's folds (`blue.py`) and by a numpy merge of a piece round the
ground (`byplane.py`), one place, 4798,5299.

| | red | green | blue |
| --- | --- | --- | --- |
| Today, DN | 1.72 | 10.31 | 5.70 |
| Today without the last clamp, DN | -3.54 | -6.92 | 5.63 |
| Pixels that the clamp holds at the least of all planes | 98 % | 100 % | 5 % |
| The haze rule's change, DN | +0.010 | 0.000 | +0.242 |
| The reviewed form's change, DN | +0.009 | 0.000 | +0.241 |

- The change is the haze rule's and not the second read's: both give the same.
- In the piece it comes from the two coarsest sizes only: blue -0.32 DN at 128 px and +0.43 DN
  at the base, 256 px. Finer sizes give 0.000.
- There the rule raises planes 112 to 114 from 3 to 5 % of the weight each to 9 to 12 %. Their
  blue at the base is 0.6 to 1.0 DN over the mean of all planes.
- Red and green move in the sum as well (red -0.54, green -1.40 DN), but the clamp holds both
  at the least, so nothing shows. Blue is the only colour that is free there.
- **The next arm, ARGUED and not built: a haze rule that leaves the base alone.** The base has
  no detail to choose by, so its choice of planes 112 to 114 buys no drawing. With the base as
  today's, blue would move by about -0.3 DN here instead of +0.1 in this piece, so 128 px has to
  be looked at with it. It wants its own lines: the haze over pits must stay gone.
