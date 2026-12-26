# The second read for the pits, on the graphics card

Lane `qf-pitcard`, from main 6d9ba040a. Status: lines 1 and 2 passed; for the others see
section 4. Own checks are author-run. Reviewed ([the review](reviews/qf-pitcard.md)): may merge, off by
default. What is open before anybody gets it: section 12.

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
been read, and the second read lives there, its scratch too. It asks for no new card memory of its
own; the haze rule from size 1, which arm "from 1" adds, does (section 9).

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

All own checks are author-run. The windows are the three kept ones: 32.3 (dragonfly), 20.2 (beetle)
and 10.8 (scarab) million values. "The form" is `two-reads` with the haze rule from size 2, as
reviewed; "from 1" is the same with the rule from size 1.

**Line 1, card = processor.** MEASURED (`mine.py same`, `strehl window --on both`):

| | The form | From 1 |
| --- | --- | --- |
| Beetle | 0 values of the light, 0 of the mask, 0 notes differ | the same |
| Scarab | 0, 0, 0 | the same |
| Dragonfly | 0, 0, 0 | the same |

- Whole made stacks through `strehl stack`, plain, with a short exposure and far too bright, haze
  from 2 and from 1: the card's files are the processor's (`the_cards_two_reads_are_the_processors`,
  passed). A short exposure that goes between the card's two reads is named (passed).
- **The strict test of the second read's sums failed on its first run**
  (`the_cards_second_read_is_the_processors`): 226 of 1,886,373 numbers. All sums and their powers
  of two were equal. Only the greatest factor of a place differed, 166 times at 1 px and 60 at 2 px.
- MEASURED, the cause: the shader's `max` flushes a number under 1.2e-38, a subnormal, to zero. The
  test was built once more with the shader as it was. The processor holds a subnormal at exactly 166
  and 60 places; at all 226 the card had 0. The first is 0x14237 (1.2e-40) against 0. The shader now
  takes the greater by its bits, and all numbers agree.
- **It never changed a pixel, and could not.** The greatest factor is read in one place only
  (`todays_share`). At 1e-12 or less today's level stays whole, bit for bit, whether the number is a
  subnormal or 0. A subnormal lies 26 powers of ten under that. The plane's own factor, which does
  weigh, goes into the sums in f64, and the sums were equal before the mend.
- Comparing bits is right because a factor is never negative and never NaN: for such numbers the
  order of the bits is the order of the values. The sign bit is left out, so -0 counts as 0.
- After the mend the strict test passes whole: four made cases (planes far too bright or not, haze
  from 2 and from 1, the sums in one binding or in two), 0 of 1,886,373 numbers in each.
- The comparison can fail, in every case where it is asked: one key a millionth off gives 8,537 to
  11,916 numbers, one bit of one plane 1,016 to 1,141. At first the plant was the lowest bit of a
  plane with little weight; in the bright stack that was rounded away and gave 0. It is now the
  eleventh bit of the sharpest plane at a lit place.
- The table is of the mended shader. The beetle and the scarab had been folded before the mend too:
  the same bytes. The beetle's two haze arms, which run no kernel of this lane, were not folded again.
- The whole made stacks passed again with the mended shader. After that only two loops of the host
  code were written otherwise, for clippy; the strict test ran on that form, the windows did not.

**Line 2, off = main's program.** MEASURED, card and processor, the same bytes: the three
windows without the haze rule, with it, and with it from size 1.

**Line 3, the wing at 2960,3570**, share and likeness after the finish: today 0.38 and 0.62, the form
1.05 and 0.92, from 1 1.05 and 0.92. Met by both. **This share is no measure of drawing kept**: it is
taken after the finish, which sharpens, and it counts all fine structure, grain and false drawing too.
For the owner the review's one table stands in its place. It counts only the true drawing, what two
neighbouring sharp planes share (MEASURED by the reviewer, `reconcile.py`):

| The wing | Today | The form |
| --- | --- | --- |
| Drawing kept at 2960,3570, in the merge | 0.10 | 0.90 |
| The same, after the finish | 0.11 | 1.04 |
| Of the wing's 35 cells with drawing, kept at 0.8 or more, in the merge | 6 | 29 |

In one line: today's picture keeps a tenth of the wing's fine drawing, the cure nine tenths.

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

**Suites**, the counts as they are:

| Suite | Passed | Failed | |
| --- | --- | --- | --- |
| strehl-core, whole | 1,234 | 0 | 13 ignored |
| strehl-gpu with the card | 46 | 0 | without the timings, the probes, the census of every input and the test that fills the card |
| strehl-cli library | 840 | 13 | 39 ignored; the 13 are those known on main |

- One library test wavers: `a_desktop_choice_keeps_its_cutoff_unless_a_recipe_is_in_force` failed in
  one of five whole runs and passed alone five times. This lane does not touch its file. ARGUED: it
  shares a pretended switch with a test that runs beside it.
- A library test still said that the card must be refused. It now says what is refused there: the
  two checks that only the processor has.
- Clippy has no warning on a line of this lane, and none in strehl-gpu. An example of strehl-cli,
  `native-cfa-develop`, does not compile; it is not this lane's.

**Not done.** The scarab's 3950,3940 and 3889,5698 and the dragonfly's 1824,3471: they need folds of
the whole windows (`wholes.py`), and the card's queue did not reach them. The first lies 24 px from the
window's edge, too near for the measure; the last 288 px from it, so that light from beyond is
missing there. No timings. All three were judged since, on the whole renders: section 9.

**The cost of the second read.** Every shot is read, decoded and placed twice. MEASURED by the
device's own count (`every_plane_takes_as_many_dispatches`, base at 256 px): 480 dispatches a plane
in the first read, 313 in the second, the same for every plane, 61 of them of the new kernels. In
`strehl stack` one more a plane in each read, for its number. Nothing is listed, sorted or uploaded
by site. The second read takes no new card memory; the haze rule from size 1 does, 2.67 GB for a whole
picture (section 9). DERIVED: on the processor about 3.5 GB between the reads and 4.6 GB at
the finish for a whole picture. Nine kernels more are built when the program starts, form or not.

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

## 6. Whose the missed lines are

`two-reads` cannot run without the haze rule: it takes that rule's greatest evidence as its keys and
refuses a merge without it. So the haze rule's own figures decide. MEASURED with the same scripts:

| Line | Today | Haze alone | The form | Haze alone, from 1 | From 1 | Whose |
| --- | --- | --- | --- | --- | --- | --- |
| 5, beetle, worst ring, DN | 0 | 0.70 | 0.71 | 0.74 | 0.75 | the haze rule's |
| 5, its dark skin 5198,3032, DN | 0 | 4.53 | 4.56 | 4.79 | 4.83 | the haze rule's |
| 5, scarab, blue at 4798,5299, DN | 0 | 0.24 | 0.24 | | | the haze rule's |
| 6, beetle, fine structure over today's | 1 | 1.31 | 1.33 | 1.36 | 1.45 | the haze rule's, a little of from 1's own |
| 7, scarab, glint 4320,4863, bright rim, % | 0 | +27.6 | +13.8 | +20.7 | +12.3 | the haze rule's; the second read halves it |
| 7, scarab, mean of the four, % | 0 | +7.9/-5.2 | +3.9/-1.4 | +5.7/-1.6 | +3.4/-1.6 | the same |
| 7, dragonfly, glint 3089,4084, % | 0 | +1.8 | +1.8 | +1.9 | +2.0 | the haze rule's |

None of the three lines is missed by the second read's own doing. By the mean of a
subject's four rims it is as good as the haze rule alone or better on all three. One glint is worse
with it from size 1: the scarab's 4454,4786, +0.1 % with haze alone, +1.3 % with the second read.
The missed lines belong to the haze rule's lane.

## 7. Which arm for which subject

Neither is a default. Both have to be asked for.

| Subject | Arm | What it brings over today | What it costs there |
| --- | --- | --- | --- |
| Dragonfly | The form | The wing keeps 0.90 of its drawing, today's 0.10; 68 % of 231 lost cells | False light moves and does not shrink: 33 patches gone, 18 new in the merge, 40 and 34 in the finished picture (section 9); the false red at 2797,3015; its dark place at 3330,5000 +2.6 DN |
| Dragonfly, from 1 | Not chosen | 71 % of the lost cells, the rest the same | 20 new patches, two over the line; dark place +3.3 DN |
| Beetle | From 1 | 90 % of 207 lost cells; 42 patches gone; both green veils gone | 1 new patch; dark skin at 5198,3032 +4.8 DN, 2 of 255 after Develop |
| Beetle, the form | Not chosen | 90 %; 35 gone | 8 new patches, the two veils among them |
| Scarab | The form | Violet and hair clean; 75 dark cells gone; 13 % of 142 lost cells | 2 new dark cells; the glint's rim +13.8 % |
| Scarab, from 1 | Even, not chosen | 15 % of the lost cells; 71 dark cells gone; rim +12.3 % | 5 new dark cells; 4276,4444 weaker by 0.054 |

Both cost a second reading of every shot.

## 8. What stays in both arms, for the next round

What each plane shows at the place itself (`nexts.py`, green unless said; "detail" is that of 1 to 4 px
over the plane's noise, over 9 px). What the planes show is MEASURED, why it stays is ARGUED.

- **Ball, dragonfly 2212,4552.** The floor is 111 DN and dark in planes 52 to 68, with detail of 2.4.
  A glint's disc covers it in planes 16 to 28, 3,000 to 5,300 DN, and the disc's own edge has detail
  of 7 to 12. The disc looks sharper than the floor, so it is let in: 530 DN.
- **Ball, dragonfly 3163,5371.** The same: a floor of 150 DN in planes 56 to 76 with detail of 2, a
  disc of up to 4,900 DN in planes 20 to 32 with detail of 4 to 10. The form gives 670 DN, from 1 1,175.
- **False red, dragonfly 2797,3015.** At the sharp plane red is 131 and green 300 DN. Planes 36 to 68
  bring red of 510 to 700, planes 120 on as much and more. Green ends at the least of all planes,
  where the last clamp holds it. Red ends at 256, inside its range, where no clamp reaches. So the
  two colours part and the place turns red. The haze rule alone gives 388.
- **Fog, beetle 3759,3168.** The dark floor, 11 to 24 DN, stands in planes 84 to 108; planes 0 to 40 lie
  at 150 to 430 DN. Where the cloud is brightest, 3790,3136, no plane has detail over 1: there is
  nothing to choose by, and the merge gives 84 DN. At the place itself plane 100 has detail of 2.2
  and from 1 halves the fog there, 35 to 17 DN.

## 9. The six whole renders

One pair a subject, both by this lane's program on the card, started by the root's waiter. The first
picture of a pair is not the same thing for every subject, and the figures of sections 4, 6 and 7 are
over today's default WITHOUT the haze rule. They do not describe the beetle's and the scarab's pair.

| Subject | First picture (`unset`) | The cure | So the pair shows |
| --- | --- | --- | --- |
| Dragonfly | Today's default | Haze rule and second read | The whole step from today |
| Beetle | The chosen recipe, haze rule on | The same, second read, haze from size 1 | The second read, and haze at 4 px |
| Scarab | The chosen recipe, haze rule on | The same, second read | The second read alone |

**The program without the switch makes the chosen masters again.** MEASURED on three whole real
stacks, 512 MB of read-ahead and four decoders. Program `3b821beb8b277fcd`, SHA-256 of `master.tiff`:

| Subject | Chosen master and `unset`, equal in every byte | The cure |
| --- | --- | --- |
| Dragonfly | `754588422a1482eb` | `5753f45916978f94` |
| Beetle | `2880e8cc607410f4` | `ddae31f69ef85a83` |
| Scarab | `83008e04edfc50a1` | `ba9d51898e0de5ca` |

In each cure the engine's own check says that every plane of the second read came out as in the first
(182, 131 and 151 planes).

**Memory.** MEASURED by the waiter, one run each. The seconds are NOT timings by rule 51: the PC was
loaded to 54 to 84 %.

| Subject | Seconds, unset / cure | Greatest private memory, GB | Working set, GB | Card, MB |
| --- | --- | --- | --- | --- |
| Dragonfly | 120.6 / 208.4 | 30.14 / 35.23 | 13.65 / 18.49 | 8,734 / 9,624 |
| Beetle | 91.4 / 206.4 | 31.22 / 39.79 | 15.30 / 20.48 | 9,624 / 12,294 |
| Scarab | 103.8 / 138.4 | 31.20 / 34.84 | 13.07 / 18.08 | 9,624 / 9,624 |

- The second read holds 5.11 GB on the host at its end, by the engine's own count, and the working set
  rises by about 5 GB on all three. The earlier 4.6 GB was too low.
- The beetle's cure took 8.57 GB more than its first picture, the scarab's 3.64. Of the 4.9 GB between
  them **2.67 GB is card memory**: the haze rule from size 1 keeps 1,762 MB of evidence for each of
  two accumulators, not 441 (VERIFIED in the logs). Card memory counts in the PC's commit as well.
- The other 2.3 GB is host memory. The beetle's working set lies 2.2 to 2.4 GB over the scarab's in
  both arms. ARGUED: it is the beetle's two short exposures a plane, decoded ahead. In the first
  picture they do not show, because the greatest commit falls at another moment there.
- The dragonfly's cure holds 0.87 GB more on the card than its first picture: the haze rule again. The
  scarab's pair, where both have that rule from size 2, holds the same: the second read itself adds
  none.
- **The beetle's cure needs a start line of 42 GB of commit room, not 38.** The derived 33 to 36 GB
  was wrong.

**Counted between the two pictures of a pair**, on the finished light of the whole masters, by the
shots of the kept window (`whole-counts.py`; the rules of the review's `extent.py` and `cost.py`).
MEASURED:

| Subject | Real cells | Lost in the first picture | Back | Newly lost | Too light, new / gone | Too dark, new / gone |
| --- | --- | --- | --- | --- | --- | --- |
| Dragonfly | 2,722 | 177 | 139 | 0 | 34 / 40 | 0 / 152 |
| Beetle | 1,554 | 19 | 15 | 0 | 0 / 16 | 1 / 24 |
| Scarab | 342 | 8 | 4 | 2 | 0 / 0 | 0 / 7 |

The finished windows give the same within one cell for the dragonfly. Section 4 counted on the merge
before the restoration: there 18 new and 33 gone. **On the finished light the dragonfly's false light
is no real gain, 40 gone against 34 new**; its gain is drawing and dark places. The beetle's 15 of 19
and the scarab's 4 of 8 show a direction and are too few for a percentage. The scarab's two newly lost
cells, 4257,5309 and 4297,5309, look better in the cure to the eye.

**The whole picture, without the shots.** Cells of 40 px over 20 DN; "light added" is over a quarter
more. A cell that changed is not yet a gain, so the last column says what the shots say of those in
the window.

| Subject | Lit cells | Light added / taken | Drawing back / gone | In the window, by the shots |
| --- | --- | --- | --- | --- |
| Dragonfly | 25,605 | 1,837 / 699 | 1,094 / 10 | Of 429 with light added 25 are new false light, 142 were too dark. Of 172 back, 149 are real |
| Beetle | 19,733 | 216 / 54 | 155 / 0 | Of 42 none is false, 18 were too dark. Of 28 back, 18 are real |
| Scarab | 11,337 | 520 / 26 | 222 / 14 | Of 41 none is false, 7 were too dark. Of 4 back, 4 are real; the one gone is real |

Controls: a picture against itself gives none (dragonfly 15 of 4,239, from colours under 0); the
picture with light added gives nearly all.

**A new price, on the scarab, outside the window: glints that break up.** `glint-light.py` and
`torn-glints.py`, MEASURED:

| Subject | Glints | Lose over half their light | Win over twice | Torn px, new / mended |
| --- | --- | --- | --- | --- |
| Dragonfly | 2,453 | 2, one of them a ball that is rightly gone | 72 | 551 / 2,205 |
| Beetle | 4,091 | 0 | 2 | 354 / 286 |
| Scarab | 7,279 | 8 | 2 | 393 / 551 |

At 3177,1989 a clean glint falls from 95,147 to 8,054 DN at its peak and keeps 36 % of its light (in
the picture's own colours, the table below in the camera's), in yellow pieces with black specks.
3737,2189, 3497,2269 and 2737,1869 are the same. Others mend: 2849,5785, 3434,3265. **Why, MEASURED**
on the kept window `faults-1`, which holds these glints (`whole-glint-cause.py`; green, DN):

| Glint | Light in the bare merge, haze / second read | Peak in the bare merge | Peak in the whole, first picture / cure |
| --- | --- | --- | --- |
| 3171,1985 | 1,324 / 978 | 4,785 / 4,356 | 67,823 / 6,261 |
| 3210,2121 | 2,516 / 2,152 | 10,688 / 9,468 | 85,901 / 25,967 |
| 3512,2251 | 986 / 739 | 6,594 / 6,717 | 77,818 / 16,303 |
| 4259,2941 | 3,664 / 3,415 | 37,168 / 35,531 | 92,339 / 35,914 |

The bare merge is dull at such a glint in both; the glint layer, which comes after it, puts the light
in. The second read makes the bare glint 7 to 26 % weaker. The layer refuses a sample where it is over
twice as bright as the merge ("by light conservation"), and so more samples are refused, in part of a
glint: it tears. The logs count 703 refused core samples against 421 on the scarab, 60 against 11 on
the beetle, 133 against 537 on the dragonfly. That this refusal is what tears them is DERIVED from
these figures, and since MEASURED in section 11: with another limit they are whole.
`qf-pitcard/whole-glints.png` shows the four, first picture left.

The review counted again with a narrower rule, the light of the glint's own patch and not of a box
(`reviews/qf-pitcard/glints.py`): **23 of the scarab's 7,699 glints lose over half their light** in
the cure, 3 of the dragonfly's 1,783, none of the beetle's 3,294. That is the figure to quote; the
four named here are among the 23.

**The three places that were left open, and the rim** (`whole-places.py`, first picture / cure,
MEASURED):

- Scarab 3950,3940: strength 1.17 / 1.24, likeness 0.94 / 0.97. Holds.
- Scarab 3889,5698: 0.90 / 0.91, likeness 0.97 / 0.98. Holds.
- Dragonfly 1824,3471: 95 % of the place too light in today's, 14 % in the cure. Mended.
- Scarab glint 4320,4863: a bright rim of 0.1 % / 0.3 % on the finished light. The +27.6 % and +13.8 %
  of section 6 are of the bare merge. ARGUED: the glint layer covers the rim. That line of the table
  is no price in the finished picture. The mean over four glints measured here is +0.6 / +0.8 %.
- Scarab 4500,4720, beside a glint: strength 0.43 / 0.24, likeness 0.98 / 0.88. Worse in the cure.
- Dragonfly 2797,3015: too light 4 % / 20 %, too dark 59 % / 24 %. The false light is a price in the
  whole picture too, blue and red.
- Beetle 3759,3168: too light 59 % / 52 %. The fog stays. Its dark skin at 5198,3032 does not change
  in this pair: 12 and 13 DN of green.

The look of each pair is one Develop recipe on both masters (`whole/develop-pair.py`), without the
hand work of the chosen pictures. By eye at native px, author-run and in review: the dragonfly gains
most, whole veins and skin that are grey film today; the beetle gains in many small places and loses
in none that was found; the scarab gains little and pays with its glints.

**What this changes in section 7.** Dragonfly and beetle stay as proposed. For the scarab the cure is
not proposed as it stands: 4 cells back and 222 by the loose count, against 8 glints. Section 11 mends
the glints and changes that.

## 10. Postscript: two more windows of the scarab

Two windows of 182 planes each, both of the same scarab, filled by main's program: `ground`, round
1700,2960, and `faults-1`, round 3913,1840. Lines 5 to 7 by the same scripts and rules, bare merges on
the card. "Haze" and the two arms are over today's default. MEASURED:

| Line | `ground`: haze / the form / from 1 | `faults-1`: haze / the form / from 1 | |
| --- | --- | --- | --- |
| 5, bare ground under 8 DN, worst ring | -0.041 / -0.045 / -0.045 DN | none in it | Passes |
| 5, darkest flat light under 16 DN, worst ring | +0.196 / +0.243 / +0.215 DN | -0.030 / -0.031 / -0.058 DN | `ground` misses 0.1 by the haze rule; the second read adds 0.047 |
| 6, flat dark places, over today's | 1.00 / 1.01 / 1.01 | 1.00 / 1.00 / 1.00 | Passes; no square over 1.2 |
| 7, mean of the four, bright rim, today +1.6 and +2.4 % | +2.0 / +0.5 / +0.5 % | +2.4 / +2.2 / +2.1 % | Passes; better than today |
| 7, dark rim, today -3.9 and -3.5 % | -0.6 / -0.3 / -0.3 % | -1.7 / -0.8 / -0.8 % | Passes; better than today |
| Lost squares of 32 px back | 12 / 51 / 53 % of 110 | 3 / 37 / 44 % of 62 | Newly lost: 1 and 0 |

The controls failed as they must: +0.200 DN in the ring, 40 of 40 squares called grain, +12.7/-50.5
and +19.6/-46.0 % for the sharpening by hand. No single glint or edge is worse than today by over 0.5
% with either arm.

So the scarab gains more here than in its first window, where 13 % of the lost cells came back. The
rims do not show the broken glints of section 9: they are drawn on the bare merge, and three by lot do
not meet eight in 7,279.

## 11. The torn glints: the glint layer's limit

`glint-limit.py`, on the kept window `faults-1`, which holds four of the eight glints. The merge is
folded anew on the card and finished with that window's own numbers. The arms and the arm that is
asked, a limit of 3, were fixed before the first fold. Another build filled the window, so this is a
look, not that render's pixels; but at the glints its light is the whole masters' own: a peak of
67,823 and 6,261 DN at 3171,1985 in both.

**The limit is the cause.** Light of each glint (green, 15 x 15 px) against the brightest single shot,
and its peak in DN, MEASURED:

| Glint | Chosen recipe | The cure | The cure, limit 3 | The shot's peak |
| --- | --- | --- | --- | --- |
| 3171,1985 | 100 %, 67,823 | 36 %, 6,261 | 100 %, 67,823 | 71,382 |
| 3210,2121 | 98 %, 85,902 | 47 %, 25,967 | 101 %, 91,775 | 101,914 |
| 3512,2251 | 100 %, 77,818 | 42 %, 16,303 | 99 %, 77,818 | 82,484 |
| 4259,2941 | 69 %, 92,317 | 35 %, 35,914 | 101 %, 167,131 | 194,535 |

| Over the window | Chosen recipe | The cure | The cure, limit 3 |
| --- | --- | --- | --- |
| Core samples refused | 338 | 539 | 25 |
| Of 473 glints 448 px inside, under half of the brightest shot | 23 | 26 | 13 |
| Under 0.8 of the chosen recipe's light | | 11 | 0 |
| Torn px, new / mended, against the chosen recipe | | 66 / 43 | 25 / 94 |

A limit of 4 and none at all differ from 3 by 12 glints under half, not 13, and 2 torn px more. By eye
the limit of 3 gives the shot's own glint at all four; at 3210,2121 and 4259,2941 the chosen recipe
has a double, smeared glint too, and that mends as well (`qf-pitcard/glint-limit.png`).

**What it costs in this window: nothing that was found.** The limit is there so that the layer adds no
light that the merge does not hold.

- No glint lies over 1.25 of the brightest shot, in any arm. This is a weak test: the layer is a mean
  of shots and could hardly fail it.
- So every place was asked that the limit of 3 changes: 42 of 8 px or more, 0.75 % of the px. Against
  the sharp shot there **31 are nearer than in the cure, 11 even, none farther**. Against the chosen
  recipe 27 are nearer, 15 even, none farther. The cure at the old limit is farther than the chosen
  recipe at 20 and nearer at 6. With the light doubled 39 of 42 are farther, as they must be. The
  sharp shot is chosen by fine detail, and the layer weighs shots by it too, so the test leans a
  little to the layer; the eye agrees.

**Not known.** 164 of the whole cure's 703 refused samples lie outside this window, and four of the
eight glints outside its folds (2991,3499, 2181,3221, 2756,1855, 4275,5312). The case the limit was
built against was not met here: where it is right to refuse is not measured. Beetle and dragonfly were
not asked here; the review asked them (section 12).

**The proposal for the scarab changes**: the cure WITH `STREHL_GLINT_LAYER_CONSERVE=3`, in place of
"not until mended". It wants one whole render first, looked at by the same counts, at the four other
glints and wherever the limit changes a px. As a default for everybody the limit is not proposed; by
these 27 places today's 2 is too low for this scarab even without the second read, and that is a
finding for the glint lane.

## 12. After the review

**The limit of 3 is for the scarab alone.** The review confirms the cause by the code and asked where
the limit was built against ghosts. On the scarab's dark ground nothing comes back. On the dragonfly
it lets in a false bright cyan wedge at 2837,3011, which 2 rightly refuses: **never 3 there**. The
beetle stays at 2, 3 changes nothing that can be seen. A better remedy, ARGUED by both: ask the limit
of the first read's merge, or once for a whole glint.

**The floor of time was derived before the renders.** At 0.20 s a plane, the main fold's own time by
another lane, a second read needs at least the first column. The logs of one loaded run each are no
timings:

| | Floor, s | Second read in the log, s |
| --- | --- | --- |
| Beetle, from 1 | 26 | 32 |
| Dragonfly, the form | 30 | 42 |
| Scarab, the form | 36 | 38 |

**Open, before the form ships or reaches the desktop:**

1. Rule 51 asks that a pure result is computed once a run. It is NOT met: every shot is read, decoded
   and placed twice. The owner accepts that by name, or the shots are kept.
2. The beetle's `from 1` is timed on a quiet PC. Its FIRST read took 138 s against 55 s in the unset
   arm, by the PC's load or by the haze rule from size 1; one run cannot say which.
3. The strict test runs on another maker's card before the form is offered there: a card that flushes
   subnormal numbers could get a wrong power of two (`pit_exponent`).

## 13. The scarab whole, with the limit at 3

One more whole render: the cure with `STREHL_GLINT_LAYER_CONSERVE=3`, counted as the pair was (section
9). MEASURED, author-run; each against the chosen recipe with the haze rule on.

| | The cure | The cure, limit 3 |
| --- | --- | --- |
| Lost cells back, of 8 | 4 | 6 |
| Cells newly lost | 2 | 0 |
| Too light, new and gone | 0 and 0 | 0 and 0 |
| Too dark, new and gone | 0 and 7 | 0 and 9 |
| Glints that lose over half their light, by section 9's rule | 8 of 7,279 | 0 of 7,279 |
| The same by the review's rule | 23 of 7,699 | 5 of 7,699 |
| Torn px, new and mended | 393 and 551 | 346 and 623 |
| Samples refused in a glint's core | 703 | 25 |

Counts of eight cells show a direction and no share.

- **The proposal stands: the scarab takes the cure with the limit at 3.** The glints that the review
  named at 2991,3499, 2181,3221, 2756,1855 and 4275,5312 are whole again. Those at 4137,4517 and
  2154,3779 were torn in the chosen recipe too, and are whole
  ([picture](qf-pitcard/whole-glints-three.png): chosen recipe, cure, cure with limit 3; 36 px, each
  shown 8 x 8).
- The five that the review's rule still counts were looked at: 3162,3633, 3560,5666, 3786,2437,
  2658,3344 and 3512,3254. Each is a piece of a false edge beside a glint, and it rightly goes.
- No ghost was seen beside the legs or on black. Where the green, blurred by 12 px, is under 16 DN,
  the limit moves no px by over 2 DN (41.2 million px; `whole/limit-on-dark.py`). Above y 1500 and
  below y 6700, the legs, it changes no place of 8 px or more.
- What stays: small glints at 3337,4389 are a little torn in all three pictures.
- The new torn pixels of the count lie on the bright skin of the legs, near 1885,7856 and 2257,8394.
  By eye nothing is torn there, and the cure shows the same with either limit.
- The review supports the limit at 3 from windows. It has not seen this whole render.

## 14. The landing on main 47a538a85

MEASURED on the merged tree, author-run. Main moved twice more while this was tested; the figures are of
the last merge.

- **One fault of the merge, found by reading and mended.** The join of exposures gave the weights'
  kernel a fourth number: what the weights are measured from. The second read calls the same kernel
  and left that number at 0. No text conflicted and it would have compiled; it would have divided by
  nothing. The second read now hands over the same number as the first.
- **The cure is the reviewed one, byte for byte.** The review's own program (built from 7d682b68a,
  before the merges) and the merged one, card and processor, every pair the same: linear master,
  photograph, mask and the clamp's notes of a made stack with short exposures (the form, from 1, from 1
  with the glint limit at 3, and the form without the other switches of the recipe); light, mask,
  notes of the dragonfly's kept window round the wing, and the same window finished (the form, from 1).
  The 126 entries of the window's `fold.json` were compared one by one for the form, on the merge before
  the last: only the program's name and the seconds differ.
- The strict tests pass: 0 numbers apart between card and processor in every case. The review's own
  test (`crates/strehl-gpu/tests/pit-review.rs`) passes too: 0 sums, 0 light, mask and notes apart.
- **Off = main's bytes.** One made stack with short exposures, whole renders by this program and by
  one built from 47a538a85, card and processor: the linear master is the same file, and the photograph
  has the same pixels. That holds with nothing set, with the two recipes, with the haze rule, with the
  glint guard (it spares nothing on this stack), and with the join at `on` and at `untied`. The
  photograph's file differs in one tag alone, the program's own name.
- **The second read and the join's rule, both asked for: refused, as before, at `on` and at
  `untied`.** Nothing is rendered. `strehl stack` says "STREHL_PYRAMID_ONE_EXPOSURE is not possible
  here: the second read of STREHL_PYRAMID_PITS weighs with every plane's own noise". `strehl window`
  says the same from the other side. The words are main's and stay: the form was never tried on the
  join's weights.
- **The second read and a rule for one window (`--rule`), both asked for: refused.** A rule's
  `bounds` moves the last clamp of one merge. The second read takes the first one's range of all planes
  and clamps by itself, so the rule would move the first clamp and the second would undo it (DERIVED).
  Main refused it already, with a reason that is no longer true (that the form runs on the processor
  only). Now `strehl window` says "--rule is not possible here: the second read of
  STREHL_PYRAMID_PITS=two-reads clamps to the range of all planes, and a rule was never tried beside
  it", and the fold on the card refuses it by itself. A test for each.
- The second read beside the glint guard: card and processor make the same file.
- The suites, all without a failure: `strehl-cli`'s library 873 tests, `pits-whole` 13 and its 3 on the
  card, `strehl-core` 1,236, `strehl-gpu` on the card 73 and the 5 of the second read,
  `scripts/test-bench-rule.py` 9. Not run: the probes, the timings, the screen census and the test for a
  card without room. Clippy names no line of this lane.
