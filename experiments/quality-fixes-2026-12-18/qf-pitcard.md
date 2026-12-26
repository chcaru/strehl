# The second read for the pits, on the graphics card

Lane `qf-pitcard`, from main 6d9ba040a. Status: lines 1 and 2 passed; for the others see
section 4. Own checks are author-run.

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
missing there. No timings.

**The cost of the second read.** Every shot is read, decoded and placed twice. MEASURED by the
device's own count (`every_plane_takes_as_many_dispatches`, base at 256 px): 480 dispatches a plane
in the first read, 313 in the second, the same for every plane, 61 of them of the new kernels. In
`strehl stack` one more a plane in each read, for its number. Nothing is listed, sorted or uploaded
by site. No new card memory. DERIVED: on the processor about 3.5 GB between the reads and 4.6 GB at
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
| Dragonfly | The form | The wing's share 0.38 to 1.05; 68 % of the lost cells; 33 patches of false light gone | 18 new patches; the false red at 2797,3015; its dark place at 3330,5000 +2.6 DN |
| Dragonfly, from 1 | Not chosen | 71 % of the lost cells, the rest the same | 20 new patches, two over the line; dark place +3.3 DN |
| Beetle | From 1 | 90 % of the lost cells; 42 patches gone; both green veils gone | 1 new patch; dark skin at 5198,3032 +4.8 DN, 2 of 255 after Develop |
| Beetle, the form | Not chosen | 90 %; 35 gone | 8 new patches, the two veils among them |
| Scarab | The form | Violet and hair clean; 75 dark cells gone; 13 % of the lost cells | 2 new dark cells; the glint's rim +13.8 % |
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
