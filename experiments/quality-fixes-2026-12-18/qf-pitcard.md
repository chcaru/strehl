# The second read for the pits, on the graphics card

Lane `qf-pitcard`, from main 6d9ba040a. Status: in work. Own checks are author-run.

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
been read, and the second read lives there. Only its scratch is new.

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

What has to be the same to the bit, and how: the weight times its share times its factor runs
in f64 in that order; its power of two is found from the exponents of the three f32 and one
comparison, because the shader has no bit cast of an f64; `2^k` is a product of exact powers.
The extremes are gathered in the second read and not in the first: the planes are the same.
