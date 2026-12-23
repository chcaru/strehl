# qf-hotguard: two repairs to the hot-site correction

Ledger row `quality-fixes-qf-hotguard-2026-12-23`, branch `impl/qf-hotguard`, base 935b93629. Switch
`STREHL_HOT_SITES=stack`, off by default. Not reviewed. Labels: MEASURED, VERIFIED (read in code or logs),
DERIVED, ARGUED, UNVERIFIED.

**What changed in the picture.** On the Sternocera's pass B the magenta mark the correction drew on the pale ridge is
gone, and so is the dotted line the hot pair draws there with the switch off ([mark.png](qf-hotguard/crops/mark.png)).
Nothing else in that frame changes by 5 % of its level. The false sites are gone from both passes, 19 of 19 and 3 of 3,
and no real one is lost, 85 of 85 and 42 of 42. **Off is unchanged**, to the byte, on three stacks.

**The known limit: light of one colour.** A spot of red or blue light that rests on the sensor does not show on the
green photosites beside it, and would still be mapped. Of strong light seen in single groups, 6 % (Sternocera) to 25 %
(night 11) reads that way. It must also rest through five of eight groups. **None was found in eight captures**, the
dragonfly and the butterfly among them (section 2; the butterfly was searched, not rendered).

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

| Dragonfly | 25 | 2 | 0 | 0.03 |
| Butterfly | 11 | 0 | 0 | 0.04 |
| Green-gold scarab | 51 | 0 | 0 | 0.14 |
| Green scarab | 44 | 0 | 0 | 0.04 |

The last four have no dark set ([limit2.txt](qf-hotguard/limit2.txt)). Other captures by the same sensor stand in for
one: 22 of the dragonfly's 25 and 10 of the butterfly's 11 recur at the same photosite in at least one of seven other
captures. **The dragonfly's two that cannot be read, (5944, 2802) and (5970, 2782), recur in none**, on 7,000 to
13,000 DN of light: the same false find on a second subject. (The program samples other groups there than the script. It
refuses (5970, 2782) and (5964, 2788), on the same bright patch.)

**No interference colour was taken for a hot site.** On the butterfly 162,172 places over 60 DN stood out in one group,
and 12 % of those that can be read showed under a quarter beside them. None of that light rested: the one mapped place
that no other capture has, (7646, 3238), keeps 63 to 85 DN while the light under it goes from 106 to 261.

**No witness** (test `a_place_among_clipped_photosites_is_left_alone`). With fewer than two groups that can be read the
place is not mapped and **no sample there changes**. It is counted in the log line. The same holds where the photosites
beside a place are so dark that a quarter of the excess would not show over the injected noise. No real site of the
eight captures is lost by that second rule (MEASURED on the four of section 1: least margin 1.64 times).

**What is then left in the picture** (MEASURED, `remains.py`, [remains.txt](qf-hotguard/remains.txt), pass B's real sites):

| Frames | Used from | Excess of the median site | Second strongest | Strongest, (7777, 2328) |
| --- | --- | --- | --- | --- |
| Base, 2.5 s | | 12.5 DN | 96 DN | 374 DN |
| Highlight, 1/3 s | 1,881 DN, where the base clips | 1.5 DN, 0.08 % of the light | 22 DN, 1.2 % | **152 DN, 8 %** |
| Highlight, 1/30 s | 1,409 DN, where 1/3 s clips | 0 DN | 2 DN, 0.1 % | 43 DN, 3 % |

So inside a clipped patch a hot site leaves about 1 % or less of the light there, and up to 8 % at one site. That site
does not follow the exposure time: an eighth of the time leaves it two fifths of its excess. The correction has never
touched highlight frames, with or without this lane.

**What "bright" is measured against** is therefore the clip point, and only to say that a photosite cannot testify:
0.95 of the range, the limit the group check uses. The noise model still decides what stands out.

**No four-shot group** (tests `a_stack_of_single_shots_gets_no_map`,
`light_that_rests_on_the_sensor_is_not_a_hot_site` with three slipped groups):

| Stack | What the switch does |
| --- | --- |
| Single shots | Nothing is mapped, nothing changes, and the log says why. As before |
| Fewer than four whole groups | The same |
| A group with a shot missing | Never searched. Its frames are repaired from the other groups' map |
| A group the check refuses, or rebuilds | Searched and repaired as decoded, before the check. See below |

A refused group's shots can lie at the wrong places. If two of the four fall together the share of a white point is
still 0.43 at the least at the Sternocera's cutoffs; with no step at all it is 0.22 ([pointshare.txt](qf-hotguard/pointshare.txt)).
The median over the groups decides, so more than half of the readable groups would have to fail that way at once. A
slipped group cannot make a hot site look like light: its excess is on one photosite wherever the sensor stands.

**The opposite error** (MEASURED, `plants.py`, [plants.txt](qf-hotguard/plants.txt): an excess put on 3,000 random places
of each pass, 300 to 1,000 DN of it on the brightest skin). As light the test refuses none of the plants, at any level up
to 14,000 DN. As unread it refuses 8 of the 28 it would have found over 3,000 DN, and none below.

## 3. Design 2: a shot that rules the excess out is left alone

**Rule.** Each shot is judged by itself, by its own samples and the injected noise. `low` and `high` are the map's
range for the site times the frame's factor, `ring` the median of its plain neighbours.

1. **Ruled out** when the site stands over its ring by less than `low` minus three sigma. The noise in sigma is the
   injected model's alone, at the ring plus `high`. Added to it is an **allowance for structure**: what the ring's
   samples differ by beyond that noise, because the picture has an edge there. It is no noise estimate. Or when the whole sample is smaller than
   `low` less three sigma: a site cannot hold more excess than it reads.
2. Ruled out and within three sigma of the ring: **the sample is not touched**.
3. Ruled out, but clearly over the ring: what it shows is taken, no more. This is the lower state of a site with two
   levels, or a change within one exposure.
4. Not ruled out: today's repair, bit for bit. On strong detail nothing can be ruled out, and there the map is trusted
   as before.

**The allowance, both ways** (test `structure_in_the_ring_is_allowed_for_at_a_price`):

| Input | Without the allowance | With it |
| --- | --- | --- |
| No excess in this shot; the site is the corner of a bright shape, 300 DN over its ring | the corner is taken for a lower state and wiped out | kept, unchanged |
| 400 DN of excess in a dark gap between bright sides | ruled out, and the hot site stays | taken |
| **The price:** a lower state of 90 DN beside an edge of 300 DN | taken | **stays in the sample** |

**A site that flickers** is repaired in the shots that show it and left in the others. No state is carried from shot
to shot, so nothing has to be known about when it switched.

**Tried on the samples of three passes** (MEASURED, `onset.py`, a second writing of the engine's arithmetic):

| | Holes today | Holes with it | Samples that change | Excess left behind, today and with it |
| --- | --- | --- | --- | --- |
| Pass B | 154 | 0 | 468 of 70,304 | 4, 4 |
| Pass A | 129 | 0 | 564 of 23,760 | 0, 0 |
| Cyphogastra, pass 1 | 17 | 0 | 348 of 900,512 | 22, 22 |

## 4. The build

Commits cab03f4d2 (both repairs) and 1c0308476 (one more test). `hot-sites.rs` in `strehl-core` holds both; the command
line only prints the new counts. The finder's log line now says how many places were left alone and why.

- **Nothing on the fold's critical path** (rule 51, VERIFIED in code). Design 1 runs once a stack, in the search over
  eight groups, and only at places that already stand out. Design 2 adds a comparison to each repaired sample, on the
  decoder threads. Nothing is listed, sorted or uploaded per frame.
- **Kept results** (rule 52, VERIFIED in code). The map is filed under the program's hash. Every key of a measurement
  from repaired samples carries the map's hash and the program's. Neither needed a change.

| Check | Result |
| --- | --- |
| `cargo test --locked -p strehl-core --lib` | 972 passed, 0 failed, 13 ignored |
| `cargo test --locked -p strehl-raw --lib` | 57 passed, 0 failed |
| `cargo test --locked -p strehl-cli --lib` | 765 passed, 13 failed: the known 13, name for name |
| `rustfmt` on the changed files | clean |
| `cargo clippy -D warnings` | nothing in the changed files; 25 (core) and 33 (cli) old findings elsewhere |

One old test changed its words. `hot_sites_are_repaired_before_the_speck_test_reads_the_samples` expected a hole of 150 DN
from the reversed order. The second repair no longer leaves that hole. The strike that stays in the reversed order,
over 900 DN, is still its failing input.

## 5. The proof

The new program is the release build of cab03f4d2. "Today" is candidate 25's command line with the same switch. Device
fold, one alignment map for every arm of a stack. MEASURED, `render.py`, `maps.py`, `changes.py`.

**Off gives today's bytes.** The whole master file is the same: pass B `166ad79d59dcb3c4`, Cyphogastra pass 1
`d8cc0d6c4dcadf16`, dragonfly `754588422a1482eb`.

**The maps against the dark sets.**

| | Pass B, warm dark set | Pass A, cold dark set |
| --- | --- | --- |
| Sites found today: real, false | 85, 19 | 42, 3 |
| **Sites found now: real, false** | **85, 0** | **42, 0** |
| Real sites lost | 0 | 0 |
| Dark sites over 20 DN at 2.5 s that the map misses, today and now | 3 of 30, 3 of 30 | 0 of 2, 0 of 2 |

The three missed on pass B stand out in none, one and four of the eight groups. They are off for most of the pass, or
lie under light. They were missed before too.

21 of pass B's 85 ranges and 23 of pass A's 42 move a little. The false sites had a vote in how warm each sampled group
was, and have none now.

**The finished pictures, now against today.** Over the whole frame, changes over 0.0005 of the range:

| Stack | Pixels over 1 % of their level | Over 5 % | Places over 5 % |
| --- | --- | --- | --- |
| Pass B | 96 | 81 | **1: the mark** |
| Pass A | 45 | 0 | 0 |
| Cyphogastra, pass 1 | 0 | 0 | 0 |
| Dragonfly | 6 | 0 | 0 |
| Green-gold scarab | 0 | 0 | 0 |

- **On black ground**, under 0.0005 of the range, 29 pixels of pass A change by over 20 % of their level, 2 on the
  dragonfly and none elsewhere. At the one place looked at on each side, raised by 9.5 stops, one speck of the ground's
  noise is a pixel larger than today, as it is with the switch off, and one hole is closed. Neither shows among the
  hundreds of others there.
- Most pixels differ in their last digits. The restoration and the gains are measured from the frames, and shift with
  any change to them.
- **The opposite error was looked for in the picture.** Against "off" the new program changes 41 places by 5 % on pass
  B, 38 on pass A, 2,226 on the Cyphogastra and 17 on the dragonfly. Since it and today's differ nowhere by 5 % but at
  the mark, those are today's repairs, kept (DERIVED). No hot site that was taken before shows now.
- The other false sites had made no change that shows. Their places lie on skin of 7,000 to 13,000 DN.

**One cache, several programs and switches** (rule 52, Cyphogastra): today's program on, the new one off, on, and off
again, in one cache folder. Off is `d8cc0d6c4dcadf16` both times, and on is
`3a4831f33a3ee7cd`, the same as in a clean cache. No arm took another's kept result.

## 6. Limits, and what is owed before a default

**Limits.**

- Light of one colour that rests is still mapped (first screen).
- A real hot site inside a patch that is clipped in every group is not mapped (section 2). Of plants over 3,000 DN of
  light 8 in 28 were refused so.
- A site that comes on too late to stand out in five of eight groups is not mapped, as before.
- A weak lower state beside strong structure stays in the sample (section 3).
- The frame's common factor still counts sites that are quiet in that frame. It is a median over at least eight, and
  hardly moves.
- Highlight frames are not corrected. The site at (7777, 2328) leaves up to 8 % there.

**Owed.**

1. An independent review.
2. **Timings (rule 51), not run by this lane.** Both render passes on a typical stack (pass B) and on one with many sites
   (Cyphogastra pass 1 with 2,108, night 11 with 6,225), on the device fold and on the CPU fold, with
   `STREHL_FOLD_TRACE=1`: switch off, today's program on, the new one on. To watch: the search, which now reads sixteen
   more photosites at every place that stands out, and the repair on the decoder threads.
3. **A whole render on the CPU fold.** Both folds take the same repaired samples from the decoder, so the pixels agree by
   construction (ARGUED). No whole-stack render has shown it.
4. The desktop has no control for the switch and does not set it.

## 7. Files

`patches.py` cuts the samples, `tell.py` judges sites by a dark set, `light.py` and `limit.py` try design 1,
`pointshare.py` gives the geometry, `plants.py` the opposite error, `onset.py` tries design 2, `remains.py` reads the
highlight frames, `render.py` and `locked.py` run under the lock, `maps.py`, `changes.py` and `crops.py` compare the
arms. Crops: [captions.txt](qf-hotguard/crops/captions.txt). The masters are not kept in the repository.
