# qf-hotguard: two repairs to the hot-site correction

Ledger row `quality-fixes-qf-hotguard-2026-12-23`, branch `impl/qf-hotguard`, base 935b93629. Switch
`STREHL_HOT_SITES=stack`, off by default. Not reviewed. Labels: MEASURED, VERIFIED (read in code or logs),
DERIVED, ARGUED, UNVERIFIED.

## 1. The two faults, with a failing input for each

| Fault | Made input (`hot-sites-tests.rs`) | Today's code |
| --- | --- | --- |
| Light that stays in place | `light_that_rests_on_the_sensor_is_not_a_hot_site`: a spot on a mirror, 25 % brighter, that rests | maps a site of 649 to 957 DN |
| A site that switches on | `a_site_that_switches_on_part_way_is_left_alone_before`: quiet in two of eight groups, then 450 DN | takes 333 DN from a quiet frame that held 150 |

MEASURED, [failing-tests-before.txt](qf-hotguard/failing-tests-before.txt), commit b63f841bc.

**The real ones, on the Sternocera** (MEASURED, `patches.py`, `tell.py`, `onset.py`):

- **Pass B: 104 sites, 85 real, 19 false.** Pass A: 45, 42 real, 3 false. The review's counts hold.
- **All 22 false sites are red or blue, and every green photosite round them is clipped**, in every group that
  shows them. The reviewer and the capture lane had not seen that.
- **The mark:** site (7777, 2328) shows 0 DN in planes 0 to 34 and 340 to 540 DN from plane 35. In 139 shots
  today's repair leaves it up to 315 DN under its surroundings of 67 DN.
- **The same fault in small:** sites with two levels. (8336, 2846) goes between 10 and 32 DN from shot to shot, and
  (4982, 1513) between 12 and 43. In their lower state too much is taken. Pass A has 129 such holes, pass B 154.

## 2. Design 1: light is seen by the photosites beside it

**Rule.** A place that stands out is light when the photosites that touch it show it too. It is a hot site when
they do not. Where they are clipped they say nothing, and a group that says nothing is no witness.

**Why this and not brightness.**

- In a four-shot group the sensor moves by one photosite between shots. A site then reads four places of the
  picture in a square. **Each of the four photosites that touch it reads two of the same four places.** So about half
  of any light on the site must show on them, whatever the lens. By diffraction alone a white point leaves 0.54
  (red), 0.60 (green), 0.64 (blue) at the Sternocera's cutoffs, and 0.41 at the least on a lens twice as sharp
  (DERIVED, `pointshare.py`). A hot site is one photosite: nothing.
- A limit in DN has no physics in it. It would drop a real 300 DN site on skin of 2,000 DN, whose line shows.
- It needs no order of the shots, and nothing about where the picture went.

**The measure.** Means over the four shots. For each of the four photosites that touch the site: its excess over the
median of its colour two and three px away, times the ratio of the two surroundings. The middle two of the four are
averaged, so that one hot neighbour does not count (the pair at (7777, 2328) and (7777, 2329) needs that). The share
is this over the site's own excess.

| Share, single groups (MEASURED, `light.py`) | 5 % | Median | 95 % |
| --- | --- | --- | --- |
| Light over 60 DN seen in one group, pass B: green, then red and blue | 0.32, 0.18 | 0.84, 0.61 | 1.84, 1.29 |
| Hot sites of pass B, by strength | -0.10 | 0.00 to 0.02 | 0.17 |

**The limit is a quarter**, half of what geometry gives, for the median over the groups that can be read. At least two
such groups are needed, and five of eight must show the site, as today.

| Whole maps (MEASURED, `limit.py`, `limit.txt`) | Sites | Cannot be read | Over 0.25 | Largest share |
| --- | --- | --- | --- | --- |
| Pass B | 104 | **19, the false ones** | 0 | 0.19 |
| Pass A | 45 | **3, the false ones** | 0 | 0.06 |
| Cyphogastra, pass 1 | 2,108 | 0 | 1, at the frame's edge | 0.24 inside |
| Night 11 | 6,225 | 0 | 6, weak | 0.32 |

**What "bright" is measured against** is therefore the clip point, and only to say that a photosite cannot testify:
0.95 of the range, the limit the group check uses. The noise model still decides what stands out.

**The opposite error** (MEASURED, `plants.py`: an excess put on 3,000 random places of each pass). As light the test
refuses none of the plants, at any level up to 14,000 DN.

**What it misses.** Light of one colour. Of strong light in single groups 6 % (Sternocera) to 25 % (night 11) reads
under a quarter, nearly all of it red or blue. Such light would have to rest on one site through five groups. None
was seen in four passes.

## 3. Design 2: a shot that rules the excess out is left alone

**Rule.** Each shot is judged by itself, by its own samples and the injected noise. `low` and `high` are the map's
range for the site times the frame's factor, `ring` the median of its plain neighbours.

1. **Ruled out** when the site stands over its ring by less than `low` minus three sigma. Sigma is the noise model's at
   the ring plus `high`, and it grows with the ring's own scatter beyond noise. Or when the whole sample is smaller than
   `low` less three sigma: a site cannot hold more excess than it reads.
2. Ruled out and within three sigma of the ring: **the sample is not touched**.
3. Ruled out, but clearly over the ring: what it shows is taken, no more. This is the lower state of a site with two
   levels, or a change within one exposure.
4. Not ruled out: today's repair, bit for bit. On strong detail nothing can be ruled out, and there the map is trusted
   as before.

**A site that flickers** is repaired in the shots that show it and left in the others. No state is carried from shot
to shot, so nothing has to be known about when it switched.

**Tried on the samples of three passes** (MEASURED, `onset.py`, a second writing of the engine's arithmetic):

| | Holes today | Holes with it | Samples that change | Excess left behind, today and with it |
| --- | --- | --- | --- | --- |
| Pass B | 154 | 0 | 468 of 70,304 | 4, 4 |
| Pass A | 129 | 0 | 564 of 23,760 | 0, 0 |
| Cyphogastra, pass 1 | 17 | 0 | 348 of 900,512 | 22, 22 |
