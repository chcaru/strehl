# qf-hotguard: two repairs to the hot-site correction

Ledger row `quality-fixes-qf-hotguard-2026-12-23`, branch `impl/qf-hotguard`, base 935b93629. Switch
`STREHL_HOT_SITES=stack`, off by default. Reviewed: fit to merge behind its switch, not yet a default
([review](reviews/qf-hotguard.md)). Section 8 is what was done after it. Labels: MEASURED, VERIFIED (read in code or logs),
DERIVED, ARGUED, UNVERIFIED. The review's second look (its section 6) finds it fit to join main behind its switch.

**What changed in the picture.** On the Sternocera's pass B the magenta mark the correction drew on the pale ridge is
gone, and so is the dotted line the hot pair draws there with the switch off ([mark.png](qf-hotguard/crops/mark.png)).
Nothing else in that frame changes by 5 % of its level. The false sites are gone from both passes, 19 of 19 and 3 of 3,
and no real one is lost, 85 of 85 and 42 of 42. **Off is unchanged**, to the byte, on three stacks.

**The known limit: coloured light.** A spot of copper, red, blue or violet light that rests on the sensor shows too little
on the green photosites beside it, and can still be mapped: of the review's made ones 88 of 388 are (section 8.1). White,
green and gold ones are refused. Of strong light seen in single groups, 6 % (Sternocera) to 25 % (night 11) reads that
way. It must also rest through five of eight groups. **None was found in eight captures**, the dragonfly and the
butterfly among them (section 2; the butterfly was searched, not rendered).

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

- Coloured light that rests, copper, red, blue or violet, can still be mapped at a red or blue site (section 8.1).
- A real hot site inside a patch that is clipped in every group is not mapped (section 2). Of plants over 3,000 DN of
  light 8 in 28 were refused so.
- A site that comes on too late to stand out in five of eight groups is not mapped, as before.
- A weak lower state beside strong structure stays in the sample (section 3).
- A site with fewer than four plain neighbours is not repaired (section 8.2).
- Of three hot sites that touch, the middle one is refused as light (the review).
- The frame's common factor still counts sites that are quiet in that frame. It is a median over at least eight, and
  hardly moves.
- Highlight frames are not corrected. The site at (7777, 2328) leaves up to 8 % there.

**Owed before a default** (the review's section 6.6).

1. **Coloured reflections.** A capture with copper or violet reflections amid green, and a dark set after it. On that a
   higher floor at red and blue sites, or another second look, is to be chosen. An open choice, not built: a floor of two
   at red and blue sites, the lamp's own at green ones (section 8.1).
2. **Timings (rule 51), not run by this lane.** Both render passes on a typical stack (pass B) and on one with many sites
   (Cyphogastra pass 1 with 2,108, night 11 with 6,216), on the device fold and on the CPU fold, with
   `STREHL_FOLD_TRACE=1`: switch off, today's program on, the new one on. To watch: the search, which now reads sixteen
   more photosites at every place that stands out, and the repair on the decoder threads.
3. **The owner's look at a finished picture** (rule 57).

Two things to know with them. Both folds take the same repaired samples from the decoder, so their pixels agree by
construction, but no whole render on the CPU fold has shown it: the timings will. And the desktop has no control for the
switch and does not set it.

## 7. Files

`patches.py` cuts the samples, `tell.py` judges sites by a dark set, `light.py` and `limit.py` try design 1,
`pointshare.py` gives the geometry, `plants.py` the opposite error, `onset.py` tries design 2, `remains.py` reads the
highlight frames, `render.py` and `locked.py` run under the lock, `maps.py`, `changes.py` and `crops.py` compare the
arms. Crops: [captions.txt](qf-hotguard/crops/captions.txt). The masters are not kept in the repository.

## 8. After the review

The review is `reviews/qf-hotguard.md` on its own branch. Main at 6db5aa103 was merged first (ec3f38955). The merged
tree builds, and its tests pass as before the merge: `strehl-core` 972, `strehl-raw` 57, `strehl-cli` 766 with the known
13 failed.

### 8.1 The lamp's own colour

**The fault.** What the photosites beside a site show was brought to its colour by the ratio of the two surroundings.
That is right for light of the ground's colour. A white glint on green skin is far redder than its ground, so at a red
site its neighbours' share read too small, and the glint was mapped.

**The cure.** The ratio is now no less than the lamp's own, from the frame's as-shot white balance: one over the gains,
red 0.56, green 1, blue 0.39. (Read from the logs of both Sternocera passes, the Cyphogastra, the dragonfly and the
green-gold scarab. Taken for the same on the other three in the table of section 2.) A reflection of the lamp's colour,
of the ground's, or of one between them is then read right or too large (ARGUED). And a hot site's share stays zero
whatever it is multiplied by.

| Made input: white glints at rest on seven skins, at a red, a green and a blue site, three heights, three widths | Mapped |
| --- | --- |
| Before (test `a_white_glint_that_rests_on_coloured_skin_is_not_a_hot_site` fails) | 24 of 174 that stood out |
| With the lamp's colour | **0 of 174** |
| White balance wrong by a factor of two, either way | 0 |
| Wrong so that red and blue are held to 0.4 of what is right | 12 |
| Wrong by 0.3 | 24, as before |
| **No white balance**: the lamp taken for one that all three colours answer to alike, and the log says so | 0 |

**What the floor does not cover: a reflection with a colour of its own.** Not every reflection lies between the lamp and
the ground. The shell of a metallic beetle makes its colour by structure, and a small patch can throw back copper, red,
blue or violet amid green. That light is redder or bluer than the ground and than the lamp, so its neighbours' share
still reads too small. MEASURED by the reviewer on made glints, seven colours on five skins (the review's section 6.1,
`attacks2.txt`):

| Colour of the glint | Mapped with the floor | Without it |
| --- | --- | --- |
| White, green, gold | **0 of 348** | 19 |
| Copper, red, blue, violet | **88 of 388** | 90 |

All 88 are at a red or a blue site, 70 of them on green skin. The floor hardly helps there, and does no harm: it only
ever refuses more. None of the three captures that a dark set can judge has a false site left.

*An open choice, not built:* a floor of two at red and blue sites, with the lamp's own at green ones. On the same made
glints 0 of all 736 are then mapped. The price on the eight captures is five recurring sites more that are refused, four
of them under 20 DN and one blue one of 80 DN on the butterfly, which has no dark set to say whether it is real.

**A wrong balance.** The ratio never falls below the one used before, so no wrong value maps more than before. **A balance
far too strong leaves real sites in the picture.** MEASURED by the reviewer on the kept samples (`balance.txt`), sites of
20 DN or more that are mapped without a floor and lost with it:

| Gains given | Night 11, of 1,050 | The other seven captures, of 175 |
| --- | --- | --- |
| As shot; all alike; a half; a quarter | 0 | 0 |
| Candle light, 1.0 and 5.0 | 21 | 1 |
| Deep shade, 3.2 and 1.2 | 1 | 0 |
| Twice | **36** | 1 |
| Four times | **344** | 9 |

Nearly all are green sites. They stay as they are with the switch off. No setting of a camera gives four times. The
balance these captures carry is a fixed one, and wrong by 15 % in red and 18 % in blue for white paper under this lamp.

**Real sites on the eight captures** (MEASURED, `light.py`, [limit-lamp.txt](qf-hotguard/limit-lamp.txt)): none is lost on
seven. On night 11 nine of 6,225 are refused inside the frame in place of five, all under 20 DN. The least margin of the witnesses over noise is 1.55
times, so none is left unread by it. Of strong light in one group a little more reads as light: 93.4 to 95.5 % on pass
B, 74.9 to 78.7 % on night 11.

### 8.2 No guess without plain neighbours

With five of its eight ring sites also in the map a site has too few plain neighbours to tell its excess from light. The
whole of the mapped excess was then taken, and a quiet shot on lit ground of 600 DN got a hole of 393 DN. **Such a sample
now keeps what it reads** (test `without_plain_neighbours_no_hole_is_made`, which failed before), on dark ground too: a
tight cluster stays as it is with the switch off. No site of the sixteen maps kept from eight captures is in that case. The
fewest plain neighbours of any is seven.

### 8.3 The tests

The review broke the code in nineteen ways and eight passed. Its second look broke the floor and the hole in eleven more
and four passed. With thirteen new tests **all 26 breakages tried here are caught**
([breakages.txt](qf-hotguard/breakages.txt), `mutate.py`): the first nineteen, the least of the groups, the lamp's colour left out, the four that passed, and five plain
neighbours asked for. One of the nineteen, about the branch without a ring, is now "the map is taken where there is no
ring". The unbroken program passes all 39.

- The quarter from both sides: 0.22 is mapped, 0.30 is not. The highest share of a real site is 0.23, but for the nine
  weak ones of night 11.
- The median of the groups, against the largest and the least.
- The middle two of the four neighbours, with one hot and with one dead photosite beside the site.
- A green site on red skin, read against red and blue apart.
- A quiet site in a dark gap between bright sides: the only thing that saves it is that it reads less than the excess.
- After the second look:
  - A white glint at a green site on violet skin: 6 of 6 are mapped without a floor, none with it. It catches the floor
    upside down and the floor missing at green sites.
  - A place of 55 DN on the same skin, for the noise. Its neighbours could speak for it without the floor and cannot with
    it, so it is left alone. One of 300 DN is mapped.
  - A site with four plain neighbours, and one with five, are repaired.
- On the command line, `the_frame_s_white_balance_reaches_the_search`: the same four frames with gains and without. Light
  beside a red and a blue site then counts a half and a quarter of what it counts with no balance. Four breakages of that
  way, the balance not handed on among them, are caught ([breakages-cli.txt](qf-hotguard/breakages-cli.txt),
  `mutate-cli.py`). For it the reading of one group was put into a function of its own, `search`. It does what it did.

### 8.4 The proof again

The release build of c8100c7f6, device fold, the same alignment map as before.

| Check | Result |
| --- | --- |
| Pass B, off | `166ad79d59dcb3c4`: today's bytes |
| Pass B, on, against the warm dark set | **85 real, 0 false**, 19 refused. Map and master are byte for byte those of section 5 (`4e344b80a1a600c8`) |
| `strehl-core`, `strehl-raw` | 982 and 57 passed, 0 failed |
| `strehl-cli` | 766 passed, the known 13 failed, name for name |
| `rustfmt`, clippy | clean; nothing in the changed files |

After the second look only tests were added, and that one function. On the final tree: `strehl-core` 985 passed and 0
failed, `strehl-raw` 57 and 0, `strehl-cli` 767 passed and the known 13 failed, name for name. `rustfmt` is clean, and
clippy names nothing in the changed files. Nothing was rendered again.

The other stacks were not rendered again by this lane. The reviewer rendered three more captures with a build of the same
code (MEASURED, its section 6.2). A ten-plane test and Cyphogastra pass 1 give the same map files as before the floor.
Night 11 has 6,216 sites for 6,220: the four lost are green, of 16 to 18 DN, and none of 20 DN or more is lost.
