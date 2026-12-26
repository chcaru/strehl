# Fine drawing that the shots hold and the picture lacks: the review

**Verdict: the diagnosis holds, and it is enough to start an engine round on. The record may merge
after five mends of words and figures (section 7).** The last clamp does wipe the drawing, on the
engine's own folds. It is the pit lanes' second cause, met in a new place. `two-reads` with the haze
switch is better than today at 29 of 36 places in a blind look, alike at 6, worse at 1. The scarab's
ground stays black. Its true price is small smooth patches of light that no shot has, on the beetle
**and on the dragonfly**. The arm that the engine refuses takes them away on the beetle, in a copy, at
no loss.

2026-12-26, of `impl/qf-lostdrawing` at `af6534efe`. MEASURED by the script named, unless marked.
Scripts, logs and pictures: [`qf-lostdrawing/`](qf-lostdrawing/). My own measures; the rules of
extent, price, nearness, blind look and controls were written before their first run. The lane's folds
were read as arrays. No whole
render, no engine code, no timing. The kept windows were filled by an older build, so every fold is a
look.

## 1. The mechanism (A): right

`wing.py`, `engine.py near`: two copies of the kept window with some planes only, folded by the ENGINE.
35 cells of 40 px round the wing hold drawing that planes 102 and 103 share and that near planes alone
can hold (cut to these after a first run on 60; the bright band's own edge had passed as drawing).
*Kept*: the slope on what the two planes share.

| Engine fold | Wing 2960,3570, kept | px at the least of all 151 planes | 35 cells: under half | at 0.8 or more |
| --- | --- | --- | --- | --- |
| today, 151 planes | 0.10 | 100 % | 26 | 6 |
| planes 60 to 150 | 0.44 | 92 % | 11 | 21 |
| planes 90 to 115 | 0.97 | 28 % | 0 | 35 |
| today, clamp taken out | 0.96, at -1,889 DN | | 4 | 30 |
| haze | 0.73 | 40 % | 8 | 22 |
| two-reads with haze | 0.90 | 0 % | 3 | 29 |

So the sum holds the drawing at a light far below black, and the clamp writes the least value over it.
Far planes do it: without them nothing is lost.

**Nothing new, and that is good news.** [My review of the pit floors](qf-pitfloor.md) already had it: in
276 of 553 lost cells the sum held the grain and the fold held it in 31. New here are the setting (no
pit and no step in depth, a bright band 140 px away) and the width. The form was made for this cause.

## 2. The measure (B): it does not take grain or blur for drawing

`controls.py`, today's lost cells of the dragonfly and the beetle, the rule "0.8 kept and alike 0.8":

| Put in | Back |
| --- | --- |
| today with one shot's grain added, or twice that | 0 %, 0 % |
| the plane 12 or 20 before or behind, in place of the picture | 0 % |
| the two sharp planes' mean; one of them alone | 100 % |

The sharp pair blurred by 1.5 px keeps 0.53 to 0.56, by 3 px 0.18 to 0.21; the next cell's picture 0.00.

**The beetle's dark flats that gain 1.33 times are drawing.** Of the 98 flattest dark cells two-reads
lifts the spread by 1.22 (middle), to 0.95 of a single shot. 50 gain over 1.2 times; in 47 the added
part is like both sharp planes, in none like one only. By eye they are scratches and dots which the
shot shows too (3705,3393; 4865,3553). The lane's line "nothing new on dark flats" was the wrong line
for this subject, not a fault of the cure.

## 3. The extent (D): right for two windows, not a figure for the scarab

`extent.py`: other cells, another band, another rule for "real".

| Real cells that are | Dragonfly, 2,722 | Beetle, 1,554 | Scarab, 342 |
| --- | --- | --- | --- |
| under a quarter (lane) | 4.3 % (5.4) | 5.9 % (6.0) | 28.1 % (4.4) |
| under half (lane) | 8.5 % (9.6) | 13.3 % (14.4) | 41.5 % (12.5) |
| of the lost: at the least of all planes in 0.9 of the cell | 83 % | 87 % | **5 %** |
| under half with two-reads; of the lost, back | 1.3 %; 68 % | 0.3 %; 90 % | 28.1 %; 13 % |
| newly lost with two-reads | 0 | 0 | 0 |

- **Where.** Dragonfly: on both sides of the bright blue band, within about 250 px of it, and thinly by
  the bright scales lower down. Beetle: round each glint and below the violet ridge. Scarab: beside
  glints. Maps: `where-*.jpg`, red lost today, yellow still lost with the cure.
- **The scarab's share hangs on the selection.** My cells take in the glints; there the loss is another
  fault (another exposure, other planes at fine sizes), and the clamp has little part in it. The lane's
  own table says so (29 % by the clamp). One sentence for three subjects says too much.
- These are shares of three windows that were cut where something was wrong. They are not shares of an
  animal or of a whole picture. My selection is the looser one: with the sharp planes taken out it
  still passes 21.5, 7.9 and 19.0 % of all cells, against the lane's 0.4 to 3.2 %.

## 4. The price in finished previews (C)

**Blind look** (`blind.py`, [answers](qf-lostdrawing/answers.json) written before the key): twelve
places a subject, drawn by a rule fixed first (three lost, two with new smooth light, three where the
arms differ most, two glints, one not lost, one dark), one sharp shot beside each pair.

| Better is | Dragonfly | Beetle | Scarab | All |
| --- | --- | --- | --- | --- |
| the cure | 9 | 9 | 11 | 29 |
| alike | 3 | 2 | 1 | 6 |
| today | 0 | 1 | 0 | 1 |

Three pairs of equal pictures were called alike, three pairs shown twice got the same answer. The one
loss is beetle 4288,4104: a smooth veil by the ridge is a little brighter.

- **The scarab's ground: not visible.** After Develop its mean stays 0.02 of 255, also at 2 stops
  brighter 0.09 to 0.10, and no px changes by more than 1 (`ground8.py`, 4763,5299). The 0.15 DN may be
  let go. The beetle's dark skin at 5198,3032 gains 0.3 of 255 as developed, 1 at 2 stops brighter.
- **New smooth light** that no plane near the sharp one has (`cost.py`), in cells new / gone: dragonfly
  18 / 33, beetle 8 / 35, scarab 0 / 5. Must-fail 80 to 91 % of all cells. The lane's table gives only
  the balance, so it hides that new patches come where old ones go.
  - Dragonfly 2869,3489: a green patch at the edge of the band grows, plain to see as developed. The
    haze switch alone does not make it. 2849,3009: a black notch and green patches; today is as wrong.
    2329,5289: the vein is back, but a dark hole and a grey haze lie round an old false patch.
  - Beetle 4208,3504 and 4336,3152: green clouds. As developed they are all but black; at 2 stops
    brighter they show.
- **Nearer to the two sharp planes, or farther** (`nearer.py`, every strong cell): dragonfly 1,037
  nearer and 54 farther of 3,075; beetle 816 and 16 of 1,578; scarab 262 and 10 of 447. One shot's
  noise moves none.
- **Hairs and glints.** I found none that gets worse. Torn glints on the scarab become whole. The 3 to
  4 % of the finest detail that my earlier review of the form measured is still its price; it does not
  show here.

## 5. The arm that the engine refuses (E)

**Why refused (READ).** `PitRead::refusal` asks for exactly `RelativeEvidence::with_floor()`, the haze
rule from size 2. This is not caution only. The second read works out the haze share at sizes 2 to 4
(`KEYS`) and nowhere else. With the rule from size 1 its size 1 would go without the share that the
first read gave it, and the chain that carries the evidence down would start a size too early and never
be stepped. So lifting the refusal alone would be wrong. The pit lane wrote the same: about twenty
lines, and the replay on that rule first.

**The replay, done for the beetle** (`fine1.py`, `form1.py`; a COPY, not an engine result). My form of
the page, unchanged, on a first read whose haze begins at size 1. That first read agrees with the
engine's own fold within 0.0003 DN at 99 % of px.

| Beetle | today | two-reads | two-reads, haze from size 1 (copy) |
| --- | --- | --- | --- |
| smooth green at 4208,3504, DN (planes 80 to 111: 39 to 45) | 29.8 | 54.1 | 38.5 |
| the same at 4336,3152 (38 to 52) | 29.8 | 50.6 | 39.3 |
| lost under half; back | 13.3 % | 0.3 %; 90 % | 0.3 %; 90 % |
| cells with new smooth light / gone | | 8 / 35 | 1 / 42 |
| nearer / farther, cells | | 816 / 16 | 854 / 14 |

By eye the clouds are gone and the dots stay ([crop](qf-lostdrawing/beetle-size-1.png)). So there is no
reason in the picture against lifting it, on this window. Two reasons for care. On the **dragonfly**
the haze rule from size 1 makes slightly more new light than from size 2 (12 cells against 9), so it
may do nothing for the green patch there; the copy is too large for that window and was not run. And
the rule from size 1 let a little more foreign light through on all four windows it was not tuned on
([qf-hazefine](qf-hazefine.md)), surely so on one, the close weevil (0.064 to 0.150 %). It also asks
for one more size of slots, about 1.4 GB for each merge at full size (DERIVED).

## 6. The sheets for the owner (F)

[dragonfly](qf-lostdrawing/dragonfly-for-the-owner.png),
[beetle](qf-lostdrawing/beetle-for-the-owner.png),
[scarab](qf-lostdrawing/scarab-for-the-owner.png). 1,224 px wide; one sharp shot, today, the cure;
finished previews through Develop; the last places are those where the cure costs most or fails, then
the same at full size. I chose these places by eye after the blind look, good ones first, so the sheets
show what the change looks like and not how often it occurs. Section 4 holds the count. The single
shots went through the same finish by the engine, without the glint layer.

## 7. Mends, each with its probe

1. **The status line on the ground.** Say that 0.15 DN does not show after Develop. Probe:
   `ground8.py`; at 2 stops brighter no px of 4763,5299 may change by more than 1 of 255.
2. **"5 to 6 % on three subjects."** Say: two subjects, in windows cut at a fault; the scarab's loss is
   mostly another cause. Probe: `extent.py scarab`, the line "at the least of all planes".
3. **New light on the dragonfly is not named.** Add 2869,3489 and 2329,5289, and give new and gone
   apart in the "too light" columns. Probe: `cost.py dragonfly`, 18 new cells for two-reads.
4. **"Brings the wing back whole"** should be "nearly whole": 29 of 35 cells at 0.8, three still under
   half. Probe: `wing.py`.
5. **Section 6 asks why size 1 is refused.** Put the answer of section 5 there. Probe: with the refusal
   taken out and nothing else changed, the engine must differ from the copy at 4208,3504 or stop.

**For the engine round** (its own gates, none of them a mend): new and gone smooth light counted apart,
not more new cells than 18, 8 and 0; the arm from size 1 first on the dragonfly at 2869,3489, where I
expect least; the copy's 38.5 and 39.3 DN at the two clouds as the engine's check; the lost cells of
section 3 with none newly lost; and the ground judged in 8 bits after Develop beside the 0.1 DN line.

## 8. Limits

Three windows, one of a kind each. The blind look is one viewer, on 100 px pictures drawn larger; the
cure often shows more drawing, so the pairs are not blind to a trained eye. "The planes near the sharp
one" is no truth where two surfaces share a cell. The scarab has few cells. The form's cost in time was
not looked at. A few times I ran a small program while another of mine waited for the card, and once
both worked at the same time, against the rule of one job.
