# Review: the glint layer spares what one shot vouches for

Read: `c4f9c1e30` on `impl/qf-glintlines`, its code against `701af5dcf`. Switch:
`STREHL_GLINT_LAYER_SPARE=vouched`, off by default. My scripts are in `qf-glintlines/scripts/`. "Ring
8" is `STREHL_GLINT_LAYER_RING=layer` with `STREHL_GLINT_LAYER_RADIUS=8`. "Layer off" is the merge
without a glint layer. All pictures are finishes of kept windows: previews of a place, never a whole
render's bits. I built the program myself. All 17 finished arrays that I made equal the author's,
value for value (MEASURED, `arms.py`).

## Verdict

1. **Merge behind the off switch: yes, after mend 1 (a test, not the engine).** Off is the base build
   to the bit.
2. **One photograph's recipe: yes for today's layer + guard, marked, with the places looked at.** It
   cures every named harm of today's layer except one haze, which misses by a hair. Not for ring 8.
3. **Default: not yet.** The least set: the faults it brings back, cut to one of twelve on every
   window by a blind read; one whole stack with its time; one subject the constants never saw.
4. **Next round:** compare all three colours and compare them where the guard grows. The author's own
   next step, a witness in focus, does not separate faults from lines in my measure.

## A. What the rule is

Each site keeps two numbers over all shots: the most that any shot shows of a thin lit thing there,
and that shot's green light. Thin means lost by a 5 x 5 opening. It must stand above half the light
and above five noises of the injected model. At the write, the merge is kept where it holds that light
within 12 % and shows the thing better than the layer does. So it **is** a pick of the single best
shot per site. But the pick only vouches. No pixel of the picture comes from it, and ramps lower the
mask. VERIFIED by reading. That is within rule 4 as I read it.

**Controls with nothing to vouch for** (MEASURED, `control.py`, `flat.py`, `dark.py`). My made stacks,
two noises, 12 planes:

| Ground | Layer drew | Guard changed | Noise there, without and with |
| --- | --- | --- | --- |
| lit, smooth glints, no line | 32,936 px | 0 | no change |
| dark, the same glints | 25,494 px | 470 | see below |
| ring 8: lit | 162,414 px | 0 | no change |
| ring 8: dark | 84,200 px | 583 | see below |

On dark ground 464 of the 470 px lie on and round two small glints (radius 3.0 and 3.7 px), which are
thin lit things. Under the other noise 196 px change, 188 of them at the same place. So the glints
drive it, not the noise. More than 6 px from a glint 185 px remain. Their noise is 20.5 DN against
17.5 (ring 8: 278 px, 10.4 against 9.1). There the merge's own noise is back.

**Does noise win the pick?** On ground under about 10 DN, at 4 % of sites over 151 shots. It then
vouches at 0.11 % of sites at most, because the merge must hold the same light (DERIVED,
`noisepick.py`, the guard's arithmetic on pure noise). From 30 DN it hardly ever wins.

In the same made stack, lines beside a glint: 41 of 54 fell under 0.80 with today's layer, 0 of 54
with the guard. Under ring 8: 53 of 54, and 10 of 54 with the guard. Those ten are the limit the
author names: the glint's haze over the line.

## B. My own search

Spots where a picture has under 0.4 of the fine structure that both the layer-off picture and the
sharpest shots have, 300 px inside the cut edges (MEASURED, `harms2.py`):

| Window | today | + guard | ring 8 | + guard |
| --- | --- | --- | --- | --- |
| dragonfly | 3 | 0 | 16 | 5 |
| scarab | 12 | 10 | 6 | 5 |
| beetle | 0 | 0 | 0 | 0 |

I looked at two of the scarab's ten (4264,4703 and 4615,5217) and at seven of my fresh places there.
All are glints that the merge breaks and the layer heals. The guard is right to leave them.

**New spots that the guard makes.** Fine structure that no shot has: none under today's layer, one
under ring 8 (dragonfly 2731,3630). Light brought back by more than a quarter: 32, 9 and 10 spots
today (dragonfly, scarab, beetle), 68, 13 and 20 under ring 8. The worst six of each by my measure are
in `worst-today.jpg` and `worst-ring8.jpg`. Five of today's six I would not notice. The sixth is the
knob at dragonfly 2398,4743.

## C. The lines H, H2 and G, and fresh places

Share of the layer-off picture's fine structure within 7 px (MEASURED, `named.py`):

| Line and place | today | + guard | ring 8 | + guard | Verdict |
| --- | --- | --- | --- | --- | --- |
| H hair 1820,5552 | 0.57 | 1.00 | 0.47 | 1.00 | met |
| H ridge 3155,4707 | 0.12 | 1.00 | 0.02 | 1.00 | met |
| H beetle 5294,3247 | 0.66 | 0.92 | 0.62 | 0.86 | met |
| H2 glint 4869,4976 | 0.09 | 1.00 | 0.04 | 1.01 | met |
| H2 glint 3274,3108 | 0.10 | 1.00 | 0.08 | 1.00 | met |
| H2 fold 2794,3190 | 1.03 | 1.01 | 0.28 | 0.60 | met today, not met under ring 8 |
| H2 haze 2836,2718 | 0.75 | 0.79 | 0.21 | 0.62 | not met, by 0.01 today |

At the beetle's line the sharpest shot is nearer to today's layer (0.85) than to the guard (0.67). H
is worded against the layer-off picture, so it is met; the gain there is doubtful.

**G: met.** At the ten scarab places no arm moves by more than 0.01 with the guard.

**Fresh places** (`fresh.py`; rule fixed before looking; 100 px and more from every place of H, H2 and
G, though some lie on the author's lists for S): 33 places. At 12 of them today's layer loses
something that the sharpest shot backs. With the guard 5 are met. Under ring 8 it is 18, and 7 are
met. This split by "the shot backs it" was made after the figures. By eye several of the rest are
broken glints that should stay covered (scarab 4393,4991 and 4201,5141, dragonfly 2249,5254, beetle
4521,2917).

* Cured, and plainly real: a small gold glint at dragonfly 3332,4087 (0.22 to 1.00) and a lit edge at
  beetle 4671,3003 (0.53 to 1.00). No sheet had listed either.
* **Not cured: a bright blue line at beetle 4925,3714 (0.19, with the guard 0.20).** The shot shows
  one clean line. Today's layer draws it double with a violet edge. A shot vouches for it at 97 % of
  its sites, and the merge holds that light as often as at the cured places (`blue.py`, MEASURED).
  What is left is the test "the layer shows it too": a doubled line is also thin and lit (DERIVED).

## D. Line S, blind

Twelve largest changes per window and arm by the author's list, 256 px inside the cut edges, shuffled.
A fresh judge saw two shots and A and B, and knew no arm (`sblind.py`, `unblind.py`, MEASURED). A
fault returned is clear at 3x and at least one step less without the guard. Line S allows one of
twelve.

| Window | today: returned | nearer to the shots: with, without, same | ring 8: returned | nearer |
| --- | --- | --- | --- | --- |
| dragonfly | **2** | 3, 2, 7 | **5** | 3, 5, 4 |
| scarab | 1 | 4, 2, 6 | 1 | 5, 3, 4 |
| beetle | 0 | 5, 2, 5 | **3** | 3, 6, 3 |
| all | 3 of 36 | 12, 6, 18 | 9 of 36 | 11, 14, 11 |

So S is **not met** on the dragonfly under today's layer, and not met on the dragonfly and the beetle
under ring 8. Some places overlap between the two arms. The judge gave little weight to the faint
ones.

## E. The price in plain words

* **Today + guard.** At dragonfly 2398,4743 a second pale yellow blob, about 12 px, stands under a
  white glint and covers a row of small beads. I would see it at 3x. At 100 % it reads as a longer
  glint. At 2778,3551 there is a white and pink speck of about 3 px. The scarab's 4343,5208 has a
  squarer edge.
* **Ring 8 + guard.** Dark scribbles on the edge of a smooth glint (dragonfly 2784,3198), a lost round
  glint (2852,2713), hard dark gaps between scales (beetle 4595,4636 and 4347,4102). See
  `returned.png`.

**Net.** Today + guard is the better picture at these windows: it returns a wiped-out glint on two
subjects, a hair, a ridge and a lit edge, for three small faults. Ring 8 + guard is better than ring 8
where it cures harms, but at the twelve largest changes the judge was more often nearer without it.

## F. Claim 9, the witness in focus

**It does not hold in my measure** (`witness.py`, MEASURED). Sharpness of the vouching shot over the
sharpest shot there, median over the changed sites:

| | places | range of the medians | kept when a witness needs 0.9 |
| --- | --- | --- | --- |
| real lines and glints | 10 | 0.73 to 0.97 | 0.49 to 0.93 of the sites |
| faults, the judge's and the author's | 14 | 0.63 to 1.00 | 0.17 to 1.00 of the sites |

On the scarab the faults are indeed vouched for by blurred shots (0.63 to 0.77). On the dragonfly and
the beetle most are vouched for by a shot in focus. A bar at 0.9 would keep the speck at 2778,3551
whole and drop nearly half of the hair and of the lost glint 3274,3108. A real line never quite sharp
is safe only while the bar is relative to the best shot at that place. Beside a brighter glint that
best shot is often the glint's, which is why real lines score low. My sharpness is not the author's,
so his figures may differ.

**A better reading.** The guard checks green alone, at the site alone. It then grows by two sites and
keeps all the merge has there, red and blue too, checked against nothing (VERIFIED in `guard` and
`strength`). Two of the judge's faults are red or pink specks (2778,3551 and beetle 3957,3594). I made
it fail (`red.sh`, MEASURED). In the author's made stack the merge holds the line's green but three
times its red. The line is 2,979 in both colours. Without the guard the layer writes a red of 456;
with it the false 8,936 comes through whole.

## G. Lines O and T

* **O holds.** My made stack, 3072 x 2560, against my build of the base: switch unset and `off`, card
  and processor, today's layer and ring 8. Master and depth map are the same bytes, no pixel of the
  photograph differs. Switched on, card and processor write the same files. With the switch on 361,419
  values of the master differ, so the comparison can fail (`offbytes.py`, MEASURED).
* **T holds.** 0.12, 0.03 and 0.002 without the guard; 1.00, 1.00 and 0.002 with it. With a guard that
  does nothing the test fails with "the line is lost" (`mutants.sh`, MEASURED).

## H. The shape against rule 51

Nothing is listed, sorted or uploaded per site. On the card there are five more passes a frame and no
read back until the end. On the processor the filter runs on the preparation threads; the update of
the two numbers runs on the folding thread, in parallel over the pixels. The memory is two values a
site: about 120 MB on the card at 15 million sites, and the same again on the host after the read
back. It grows with the picture, not with the stack. The processor fold also holds one more plane per
prepared frame in flight, about 60 MB each. The write holds a few more planes for a moment. All
DERIVED from the code.

A timing must show: the fold on the card and on the processor, both passes, a typical stack and one
full of glints; the time at the write; and the peak of both memories.

If the two numbers are missing at the write although the switch is on, the guard is skipped without a
word (`glint-layer.rs`, line 1271, VERIFIED). I found no path that gets there.

## I. Build and tests

* `cargo fmt --check` and clippy name no line of this lane. Both name older ones.
* `pits-whole`: 11 and, with the card, 3 of 3. `test-shelf.py` and `shelf.py --check`: sound. The
  switch is listed as not cleared and not timed, and its text is true.
* `strehl-gpu` with the card: every test program but `timing` was run and passed. A test that is
  itself a timing was left out.
* **Library tests: not only the 13 known failures.** My first run had 15. Eight more runs, with a
  build going on beside them, had 24 to 29 each (`race.py`, MEASURED). The author's run had 13. The
  new test puts its own layer of 96 x 96 into a static that every render in the same process reads.
  One message says it: "12 planes of 96 x 96 for 4 of 48 x 36". Run alone, each test passes. The
  static and one such test were there before; the new test makes the window longer. I did not count
  the base. The engine is not at fault: a render has its process to itself.

## The claims

| No. | Result |
| --- | --- |
| 1 cause | holds (VERIFIED in the code; the cured places agree, MEASURED) |
| 2 guard | holds with these words: "that shot's **green** light, at the site itself" |
| 3 H | holds (MEASURED); at the beetle's line the shot itself does not back the gain |
| 4 H2 | holds, as "partly" (MEASURED) |
| 5 G | holds (MEASURED) |
| 6 S | does not hold: dragonfly 2 of 12 today; ring 8: 5, 1 and 3 (MEASURED, blind) |
| 7 O | holds (MEASURED) |
| 8 T | holds (MEASURED) |
| 9 witness in focus | does not hold outside the scarab (MEASURED, by my own sharpness) |
| 10 cost | holds (DERIVED); the host's second 120 MB belongs with it |
| 11 limits | holds; add the doubled line at beetle 4925,3714 |

## Mends, each with a probe that fails today

1. **Before the merge: the new test must not leak its layer.** Let tests that render take the same
   turn, or give the test a process of its own. Probe: `race.py 8`; no failure beyond the thirteen.
2. **Check red and blue too.** Keep the witness's three colours or limit what is kept to its colour.
   Probe: `red.sh`, the merge's false red on a vouched line must not come through whole.
3. **Check the grown sites.** Hold the merge to a shot's light there as well. Probe: dragonfly
   2398,4743; the blob must go while the hair and the ridge stay at 0.80.
4. **A doubled line is not the line.** Compare the layer with the witness's light, not with "is it
   thin". Probe: beetle 4925,3714 must reach 0.80; today 0.20.
5. **Say it when the guard was asked for and has nothing to go on.** Probe: a layer with the switch on
   and no numbers kept; today it is silent.

Mends 2 to 4 are for the next round and need a new blind read. I have not built them; that they cure
the faults is ARGUED. The places named here are now used up as tests. A default needs new ones.

## The two sheets for the owner

The author's columns are what they say and the display is the same along a row. The price is hidden:
no place shows a returned fault. The scarab's sheet also lacks "today, with the guard". Mine, in the
same layout, show it: `dragonfly-for-a-phone.png` and `scarab-for-a-phone.png`.

## Limits of this read

Three windows, no whole render, no timing. The guard was judged on the subjects its constants came
from. A ticket of mine stood dead in the card queue for about three minutes; I removed it. The search
uses the layer-off picture as its measure, which carries faults of its own. My blind judge was one
agent.
