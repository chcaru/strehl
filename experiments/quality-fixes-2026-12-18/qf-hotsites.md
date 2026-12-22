# qf-hotsites: hot sensor sites drawn as dashed lines at long exposures

> **Reviewed, 2026-12-22** ([reviews/qf-hotsites.md](reviews/qf-hotsites.md)): fit to merge at 970a6e4e9 with
> the switch off; not fit to be on by default. The code of this lane is not on main; it is on the branch
> `impl/qf-hotsites` at `970a6e4e9`.

> **Status, 2026-12-22: built behind a switch that is off by default (`STREHL_HOT_SITES=off|stack`).** The
> dashed lines are gone from the jewel beetle's finished picture. An independent review of 7848e09e8 found it fit to merge
> with the switch off, and not yet fit to be on by default. Corrected the same day after that review:
> the real-light figure (section 5), the ground (sections 4 and 6) and the cost (section 2). A first and
> a second render differed with the switch on; that is fixed (section 3). Every picture and number of
> sections 4 to 6 comes from the program before that fix. Owed: section 9.

Ledger row `quality-fixes-qf-hotsites-2026-12-22`, main 7707a158f. Branch `impl/qf-hotsites`. Evidence
in [qf-hotsites/](qf-hotsites/).

## 1. The class, measured

**What it is.** A hot photosite reads high by an amount that grows with the exposure. It stays at its
place on the sensor while the alignment moves the picture, so the fold draws it once a plane. That gives
a dashed straight line, one dash a plane.

**The four known sites come out unprompted.** The brief's red pair (9166, 1202) and (9168, 1202), the
green site (1459, 4894) and the review's green site (9257, 5476) are all in the map, found from eight
groups of pass 1 with no place given.

**How many.** The rule finds 2,108 sites in 60 million. 35 are at 20 DN or more: 10 red, 17 green, 8
blue. 12 are at 80 or more (MEASURED; the engine's log and `rule.py` agree on 2,108). The strongest is
green (2632, 1291) at 277 DN. The list is [hot-sites-p1.txt](qf-hotsites/tables/hot-sites-p1.txt).
Section 6 has the test for false finds.

**The same sites in other captures of the same sensor** (MEASURED, `witness.py`, output
[witness-strong.csv](qf-hotsites/tables/witness-strong.csv)). "Found" is the rule's 3 sigma in all four
shots in at least five eighths of the groups read. The level is the site's excess over its level in pass
1, the median of the 35 strong sites.

| Capture | Exposure | Found, of 35 strong | Level: median (10 to 90 %) | Of the 2,073 weak |
| --- | --- | --- | --- | --- |
| Pass 1 (the map's own) | 6 s | 35 | 1.00 | 2,073 |
| Pass 2, same night | 6 s | 33 | 1.15 (1.04 to 1.27) | 1,966 |
| Pass 3, same night | 6 s | 34 | 1.16 (1.06 to 1.31) | 1,981 |
| Pass 1's short groups | 0.6 s | 13 | 0.10 (0.07 to 0.29) | 0 |
| Night 11, four days before | 8 s | 20 | 1.28 (0.26 to 1.56) | 1,361 |
| Dark frames, four days before | 8 s | 33 | 1.36 (1.11 to 1.62) | 2,073 |
| Dark frames | 2.5 s | 30 | 0.51 (0.38 to 0.81) | 19 |
| Dark frames | 1 s | 26 | 0.24 (0.13 to 0.50) | 3 |

The placebo, the same count at places (6, 10) px away, finds 0 to 4 of 2,108.

- **They are sensor sites, not light.** All 2,073 weak and 33 of 35 strong ones stand out in dark frames
  taken with no light at all. On night 11 some lie under bright skin, where the test cannot see them.
- **The excess grows with exposure**: a tenth at 0.6 s.
- **Two of the three strongest are new.** Green (1459, 4894), 274 DN, and red (1398, 1486), 260 DN, read
  0 DN in the dark frames of four days before. A stored map from that day would have missed the brief's
  green line. This is the best reason to take the map from the stack itself.

**Do the sites grow in number or strength?** Two captures four days apart cannot give a pace. What they
show (MEASURED from the two maps and the dark frames):

- Existing sites did not grow. The 1,381 sites in both maps read 0.70 of night 11's level in pass 1 (10
  to 90 %: 0.63 to 0.78). The exposures, 6 s against 8 s, alone predict 0.75.
- All 2,073 weak sites were there four days before. Night 11's map is longer (6,225 sites) at a longer
  exposure.
- Of the 35 strong sites two are new, the two named above.
- Sites also go quiet. Two of the four sites found at 0.5 s on 6 December, blue (6717, 3007) at 74 DN
  and red (9044, 5900) at 35 DN, read 0 to 1 DN in the dark frames twelve days later and in passes 1 and
  3 ([witness-s05.json](qf-hotsites/tables/witness-s05.json)). Night 11's green (7836, 3613), 78 DN, is
  not in pass 1's map; it was not checked for bright surroundings there. That the first two were hot
  sites and not still light is ARGUED from the finder's null.
- What causes a new site was not looked at. The camera's automatic pixel mapping is on (the owner's
  word). It could be why some sites went quiet (ARGUED).
- **Pixel mapping was run by hand on 2026-12-22, after every capture used here** (the owner's word).
  Dark frames taken after it will show whether these sites are gone from new RAW files. If they are,
  this switch matters for the older captures only.

**How the level moves with warmth, over three passes of one night** (MEASURED, `series.py` and `warm.py`
on every base frame; 21 sites over 50 DN, each over its own median in pass 1;
[warmth.txt](qf-hotsites/tables/warmth.txt)).

| Minutes into the pass | 0 | 1.1 | 2.7 | 4.3 | 6.4 | 8.5 | 16 | 32 | 57 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pass 1 | 1.16 | 1.09 | 1.01 | 0.99 | 0.97 | 0.95 | 0.96 | 1.00 | 1.01 |
| Pass 2 | 1.68 | 1.58 | 1.48 | 1.41 | 1.30 | 1.24 | 1.20 | 1.13 | 1.09 |
| Pass 3 | 1.73 | 1.61 | 1.55 | 1.38 | 1.33 | 1.29 | 1.18 | 1.17 | 1.10 |

- The sensor starts a pass warm and settles over about ten minutes. Passes 2 and 3 start 70 % over pass
  1's level and end 10 % over it. That live view before a pass warms it would fit; it is not shown.
- The light of passes 2 and 3 differs from pass 1's by only 3.4 and 5.7 %, and the excess is not light,
  so this is warmth.
- With one common factor taken out, a site's level in pass 2 or 3 is still 8 and 10 % rms off pass 1's.
- **How long a map stays good.** As a list of places: for the night (33 and 34 of 35). As levels: not
  even for a pass without a factor for each frame. Over four days: no, two of the three strongest sites
  were new.

## 2. Design

Written before the build. One thing changed after the first pictures and is written in below: the
preview pass no longer uses the map. A floor on a site's strength was added, measured and taken out
again (section 6).

**Where the map comes from: the stack itself.** Eight four-shot groups, spread evenly over the stack,
are decoded once. A site is a candidate in a group when it stands over its second highest same-colour
neighbour by 3 sigma of the injected noise model in all four shots. It enters the map when it is a
candidate in at least five of the eight groups, and when the alignment moved the picture over it by at
least 3 px between those groups.

- One group alone is not enough. The brief's argument (a hot site stays, light moves) does not separate
  the two inside a group: a glint about 2 px wide fills the same site in all four shots and leaves the
  next site of that colour dark. On pass 1 8,781 sites do so at 20 DN or more in exactly one of the
  eight groups (MEASURED, `rule.py`). Recurrence separates them: 28 sites do so in two groups, 7 in
  three, 6 in four, and 33 in five or more. Counted by each site's median excess instead, 40 recurring
  sites are at 20 DN or more; that is the count used from here on.
- **There is no floor on a site's strength** beyond the 3 sigma. Sites too weak to show as a line are
  most of what a hot-site rule can do for the black ground (section 6).
- The neighbours are the eight nearest of the same colour: 1.4 and 2 px away for green, 2 and 2.8 px for
  red and blue.
- The second highest neighbour, not the highest: hot sites come in pairs two sites apart (the red line
  is such a pair), and each would hide the other.
- The 3 px rule guards the centre of the scaling, where a glint may never leave a site. There the lens
  decides: a hot site's excess sits on one site alone, a glint's light also falls on the ring of
  same-colour neighbours. A still site enters the map only when its ring's spread is at most 10 % of its
  excess, and at most half of what 99 % of the stack's own glints show (places seen in one group only,
  200 at least). Otherwise it is left alone and counted.

**The isolation test in numbers.**

- Light through this lens puts at least 0.34 (red), 0.40 (green), 0.15 (blue) of the peak's excess on
  the ring, for a point source in best focus at the worst position (DERIVED, `share.py`, from the
  cutoffs 0.360 / 0.404 / 0.465 cycles a px that the restoration fitted on pass 1).
- The 7,977 places at 40 DN or more seen in one group only show 0.28 at the first percentile and 0.17 at
  the least (MEASURED; second highest neighbour over the ring's median, the largest of the four shots).
  The 24 recurring sites at 40 DN or more show 0.06 in the median and 0.15 at the most.
- **The limit comes from the stack because the rule is the lens's, not a law.** With cutoffs 20 % higher
  the blue share falls to 0.05 (DERIVED). A wide aperture at low magnification can put a real glint on
  one site, and there the test must not decide.
- On pass 1 the test has nothing to rescue: none of the 40 strong sites lies where the 3 px rule fails.
  The least movement over any of them, between the groups that show it, is 61 px (MEASURED).
- The test misses a still hot site within about 6 px of a bright glint, whose skirt lights the ring as
  much as the site (seen in the unit tests, 130 DN beside a 900 DN glint).
- A still site would be the worst case in a picture. A line spreads the excess along its length, one
  plane a place; a still site puts all planes on one place, a dot 2 px wide at up to its full excess
  (ARGUED; pass 1 has no such site to show).

**What the correction is.** The excess is taken out of the sample, frame by frame, in u16 storage.

- Where the neighbours are quiet, the excess the frame itself shows over their median is taken. On dark
  ground the site then reads as its surroundings, whatever the sensor's temperature.
- Where the neighbours carry detail, the excess mapped from the stack is taken, times one factor for the
  frame, so light that falls on the site is kept. The factor is the median, over the frame's quiet
  mapped sites, of the excess shown over the excess mapped (one if fewer than eight are quiet). The
  weight between the two is continuous: the mapped excess's own uncertainty against the neighbours'
  scatter beyond the noise model.
- Never more is taken than the stack's own samples of that site allow (their range, widened by 15 % and
  3 sigma). Neighbours that are hot sites too are not read. A clipped sample is left alone.

**Where it runs.** At the end of `strehl_raw`'s one decode function, on the decoder threads, before any
warp. Every reader of a base frame (group check, four-shot assembly, the restoration's partial reads,
the fold on either device) then sees the same samples. The map is made once per process, after the
alignment, so alignment maps and their caches do not depend on the switch. The preview pass that
measures lateral colour runs without it, so that measurement does not depend on the switch either.
Nothing per site reaches the fold. The caches of what is measured from decoded samples (group journal,
member-1 plan) carry the map's hash.

| Case | What happens |
| --- | --- |
| Switch off (default) | No frame is read, no key changes; one atomic load per decode. |
| Highlight groups | Not touched. They are used where the 6 s frames are near clipping; there 9 DN at 0.6 s, scaled tenfold, is about 1 % of the level (DERIVED from the brief's readings). |
| Single-shot stacks, fewer than 4 groups, no alignment, mixed exposures | Not applied, said in the log. |
| The speck switch (`STREHL_SITE_HITS`, `impl/qf-specks`) | Hot sites first, at the decode; specks after, on whole groups. The speck test then no longer meets the steady sites. |
| Dark frames | Not needed. A map from darks at the working exposure could stand in for the stack's own where the picture does not move or the stack is single-shot. Not built. |

**The drift.** On the strong sites with quiet surroundings the eight groups' common factors are 1.13,
0.97, 0.94, 0.97, 1.00, 1.02, 1.02, 1.00 (MEASURED, `rule.py` output). The factor does not remove all of
it, because the sites do not warm alike: in the first plane red sites read 0.97 to 1.41 of their median.

| Scatter of a site's excess about its map | Without the factor | With it |
| --- | --- | --- |
| First sampled plane, rms | 19.5 % | 12.0 % |
| All eight sampled planes, rms | 10.3 % | 8.2 % |

So on detail about 8 % of the excess is left, some 20 DN for the strongest site. On quiet surroundings
the frame's own reading is used and the drift leaves nothing. The later passes start much warmer
(section 1). A stack joined from several passes in order of focus leans on the factor most: neighbouring
planes then come from different passes and differ in warmth.

**Cost.** Off: nothing. On:

- The map reads eight groups, 32 files. The render decodes all 32 anyway, but later, so these are 32
  extra decodes and no file that would otherwise stay unread. Four files are decoded side by side on the
  shared thread pool, before the fold starts; the search runs on the same pool.
- **The map itself: likely 2 to 5 s on a first render** of the beetle, which takes about 88 s (ARGUED:
  94 ms of CPU a file, some 2 GB of reads, and the search itself; no timing was run). The log of one
  render gave 0.9 s for the map with the files in the system's file cache, on a busy machine; that is a
  log line, not a timing.
- The map is kept in the cache folder, under the SHA-256 of the running binary, the 32 archives' hashes,
  their placements and the noise model (rule 52). A second render of the same capture and alignment by
  the same program does no extra decode.
- **Correction, 2026-12-22: the 2 to 5 s left out a larger cost.** A stored group measurement carries
  the map's hash in its key. One made without the map is never used with it.
  - First render, empty cache (MEASURED, the renders' logs of pass 1): the preview's 42 measurements are
    made without the map, so the fold measures 267 groups instead of 226. Night 11: 182 instead of 160.
  - Cache filled without the switch: nothing is reused. The review measured pass 2 so: 0 reused, 267
    measured.
  - After `strehl follow`: the same (VERIFIED by reading). It measures during the capture, when no map
    exists.
  - A second render with the same map does reuse them (MEASURED, pass 2 with the fix: 267 reused, 1
    measured).
  - The engine's own note gives 0.1 to 0.2 s of the whole machine a group. That makes 4 to 8 s for the
    41 extra ones and 27 to 53 s for all 267 (DERIVED from that note; no timing was run).
- Per frame, on the decoder threads: the mapped sites only, about 2,100 samples of 60 million on the
  beetle.

**The existing defect map.** Its hot arm (`defect_map.rs`, `Correction::hot`) is not used, for these
reasons (VERIFIED by reading):

- It cannot run on today's path: `merge_cmd.rs` refuses the four-shot assembly with a defect correction,
  and GPU preparation too.
- It needs at least six dark groups, and subtracts a fixed number per site.
- Its census is of another body, an ILCE-7CM2 (7028 x 4688) at 1/100 s. None of its coordinates can be
  compared with this sensor's.
- What still holds: the null result at 1/100 s (M22, M48c, M101 P6), M101's order (a planted site wins
  the selection from 100 to 250 DN on; the beetle's are 130 to 350), and M22's own warning that a map
  must come from the working exposure. M101 P7 (a fixed offset, not dark current) does not carry over:
  here the excess grows with exposure.

**Rejected.**

- Fixed subtraction with no factor: the first plane is up to 41 % off, 30 to 60 DN on the strongest
  sites.
- Plain replacement by the neighbours: it erases light under a real glint.
- Marking the sample missing: red and blue have one sample a place in a four-shot group, so the hole
  would need filling anyway, and every reader would need to know about it.
- A test inside one group: see above.
- A repair after the warp: by then the site is smeared over its neighbours.

## 3. The build and its checks

`STREHL_HOT_SITES=off|stack`, default off. Finder and repair in `strehl-core/src/hot-sites.rs`, the hook
at the end of the decode in `strehl-raw/src/hot-sites.rs`, the map and its cache in
`strehl-cli/src/hot-sites.rs`. The run's log says how many sites were found, how many samples were
repaired and the range of the frames' factors. The map is written beside the picture as
`<out>.hot-sites.txt`.

| Check | Result |
| --- | --- |
| Switch unset, pass 1, build 1 (1427a4243) | master `d8cc0d6c4dcadf16`, the known one |
| Switch unset, pass 1, final build | master `d8cc0d6c4dcadf16`, the same |
| Switch unset, night 11, final build | master `cc01f466981193a7`, the known one |
| Input folder after the renders | listing and times unchanged |
| `STREHL_HOT_SITES=stak` | exit 1 before a frame is read |
| Switch on, pass 1, final build (3c5205875) | master `6260edcbb72eca68`; 2,108 sites; 947,089 samples repaired in 620 decodes; frame factors 0.92 to 1.18; no clipped sample met |
| `cargo test --locked -p strehl-core --lib` | 917 passed, 0 failed, 13 ignored (build 2, with the floor); the final build's 16 filtered by `hot_sites` passed |
| `cargo test --locked -p strehl-raw --lib` | 57 passed, 0 failed, 2 ignored |
| `cargo test --locked -p strehl-cli --lib`, filters `hot_sites pixel_shift member_plan highlight merge_cmd::tests` | 143 passed, 0 failed, 15 ignored; the rest of the crate's tests was not run |
| `cargo clippy --locked --no-deps`, the three crates | no finding in the new files; the warnings of other files were there before |
| `rustfmt --check`, the new files | clean; the base itself is not clean |
| `scripts/check-defaults.py` | the new switch is declared; exit 1, as on main, for one other switch |

Sixteen of the core tests are this feature's own. They cover: planted hot sites and a pair two apart; a
moving glint; a still glint; a still hot site with and without glints to judge the lens by; a weak site;
noise alone; the number of groups a site needs; light kept under a hot site on detail; the common
factor; the text form.

Renders: GPU fold, `STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=2048`, `STREHL_PYRAMID_WORKERS=2`,
each with a cache of its own, on a PC other lanes were using. Programs, sha256: build 1
`80c98ecc485af917` (no floor, the preview used the map), build 2 `0918a483962e2b8f` (3885b37d1, floor of
20 DN), final build `e073c87df7a3bd74`.

**A defect found by the review and fixed the same day: with the switch on, the second render was not the
first.** On pass 2 the first render gave master `855daa58cddafc77` and every later one
`a85d912f7000a1d2`. With the switch off the two are equal (MEASURED, all by the review).

- **Cause** (MEASURED by the review: with the preview alone made to run again, the first master came
  back; shown here by a test that failed). A first render measures lateral colour in a preview pass, on
  samples as they are. What it measured of a refused group's placement stayed in memory under the files'
  names alone, and the fold took it for its repaired samples. A second render skips the preview, so its
  fold measured for itself. The size, by the review: at most 0.00015 of white; 9 pixels of 60 million
  differ by more than 0.0001, none by 0.001. Nearly all of it is at plane 96, the rest near the refused
  groups of planes 0, 56 and 88.
- **Fix.** Whatever is remembered of a group's decoded samples is kept under the map's hash too: the
  refused groups' placement fields, the fits of incomplete groups, and the shift and exposure ratio of a
  highlight group against its base group, in memory and in the plan journal. Without a map no key
  changes.
- **Cost.** In a first render the fold measures again what the preview measured for its 14 planes: on
  pass 2 the fields of 4 refused groups and the shifts of the preview's highlight groups. Not timed. A
  second render reads them from the journals, except the fields of a group placed from its windows,
  which no journal keeps (VERIFIED by reading).

| Check of the fix (program `510dc032f23406e0`) | Result |
| --- | --- |
| Switch unset, pass 1 | master `d8cc0d6c4dcadf16`, the same |
| Switch on, pass 2, first render, empty cache | master `b3b9a48303f172d9` |
| Switch on, pass 2, second render, that cache | master `b3b9a48303f172d9`, the same as the first |
| `n11_fields_of_unrepaired_samples_never_reach_a_fold_with_a_hot_site_map` | failed before the fix, passes with it |
| `cargo test --locked -p strehl-cli --lib` | 725 passed, 13 failed, 37 ignored. The 13 (2 `gatefloor`, 5 `m194f`, 6 `m194g`) need private files or variables, and are the base's known set by the integration record; not run on the base here |
| `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` | exit 101: 33 errors, all in lines older than this branch, none in the three changed files |
| `rustfmt --check`, the three changed files | clean |

- **Why neither old master.** `a85d912f` was still not all measured on repaired samples: the highlight
  groups' shifts came from the preview, through the plan journal. In the two old renders' reports they
  are equal in all 107 planes. The fixed program measures them again: 17 planes differ, the shifts by at
  most 0.000014 photosite and the ratios by at most 0.0000013 (MEASURED, the renders'
  `highlight-report.jsonl`). Shown by a render (MEASURED): a throwaway build with the placement and fit
  records keyed, but not the highlight ones, gives `a85d912f7000a1d2` on a first render from an empty
  cache. So the highlight keys are the whole difference between that master and `b3b9a483`.

## 4. What the picture shows

Pass 1 of the jewel beetle, switch unset against `stack`, both exported by candidate 23's program with
the owner's recipe and the owner's HDR and Web presets (`dev.py`; the unset arm's files are the finish
lane's). Every pair is a 400 px native crop, both sides through one display transform (`pairs.py`).

| Pair | What it shows |
| --- | --- |
| [red line, full size](qf-hotsites/crops/hdr-red.png) | the dashes on the black ground are gone, nothing is left |
| [red line, Web size](qf-hotsites/crops/web-red.png) | the same; the leg beside it is unchanged |
| [green line on the wing case](qf-hotsites/crops/hdr-green.png) | gone; the glints it ran between are unchanged |
| [third line, light times eight](qf-hotsites/crops/hdr-third-x8.png) | gone |
| [a fifth line, green (2632, 1291)](qf-hotsites/crops/hdr-g2632.png) | gone; nobody had reported it |

**Measured along each site's path** (MEASURED, `lines.py`; the 60 strongest sites in
[lines-p1.json](qf-hotsites/tables/lines-p1.json)). The light over the surroundings at the 90th
percentile of the planes, in nits. "Beats" counts the 24 decoys, the same path moved 10 to 24 px aside.

| Site | Excess in the raws | Full size, unset | beats | Full size, on | beats | Web, unset | Web, on |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Red (9168, 1202) | 136 DN | 9.1 | 24 | 0.0 | 0 | 3.0 | 0.0 |
| Red (9166, 1202) | 128 DN | 9.1 | 24 | 0.0 | 0 | 3.4 | 0.0 |
| Green (1459, 4894) | 269 DN | 12.1 | 23 | 0.9 | 1 | does not stand out | |
| Green (9257, 5476) | 107 DN | 2.1 | 23 | 0.0 | 0 | 0.7 | 0.0 |
| Green (2632, 1291) | 280 DN | 19.5 | 24 | 3.8 | 10 | does not stand out | |
| Green (420, 3209) | 105 DN | 5.8 | 24 | 1.9 | 9 | does not stand out | |
| Green (421, 5088) | 76 DN | 3.8 | 24 | 0.2 | 19 | 0.5 (18) | 0.3 (7) |

- With the switch on none of these seven beats all its decoys. What is left along a path on the animal
  is what lies beside it too.
- Red (1398, 1486), 257 DN, runs over bright skin and shows in neither arm.
- The blue site of 98 DN on the ground does not show: the ground key makes it black.
- **What can be seen** (`seen.py`: beats all 24 decoys, by 0.1 nits or more). Of the 2,073 sites under
  20 DN two do so at full size and one at Web size, by the same amount with the switch on. With about
  2,000 sites and 24 decoys each that is real light on the path or chance, not the site. The weakest
  true line belongs to a site of 76 DN.
- **The ground: the lines are gone from it. It is not blacker otherwise** (`black.py`). On pass 1's 9.6
  megapixels of open ground 14,616 pixels are not exactly black with the switch off, 5,702 with it on;
  over 0.05 nits 7,214 and 2,510.
  - **Correction, 2026-12-22.** The record said "the ground of the finished file is blacker". That holds
    for the lines only. Repairing the strong sites alone leaves 5,248 and 2,060. The full map leaves 454
    and 450 pixels more than that.
  - The review measured it on pass 2, away from the lines: such pixels rise from 2,184 to 3,586, and a
    few single dots get brighter, one from 3.4 to 9.9 nits.
  - The cause is Develop's key threshold, which falls with a cleaner ground: by 15 % on pass 1, by 22 %
    on pass 2 (the review). DERIVED by the review: those dots are equal in both linear masters.

**Two other captures** (MEASURED, `masters.py`, `lines.py`, `truth.py`, `harm.py`; masters only, nothing
was exported).

| | 0.5 s, 6 December | Night 11, 8 s |
| --- | --- | --- |
| Sites found; at 20 DN or more; at 80 or more | 4; 4; 1 | 6,225; 882; 12 |
| Paths that beat all 24 decoys, unset | 0 of 4 | 1,213 of 6,225 |
| The same, switch on; chance alone gives | 0; 0 | 198; about 250 |
| Pixels over 40 px from any path that change by over 1 % | 1 of 60.2 million | 813 of 37.4 million |
| Repairs on detail that took real light | not run | 0 of 8,617; the null 0.04 % |

- **At 0.5 s the switch does next to nothing**, as it should: no line shows with it off.
- **Night 11 had the same lines.** Red (9168, 1202) stood 15.9 thousandths of white over its
  surroundings and is at 0.7. That is 96 % gone, not all: it and (9166, 1202) still beat 23 and 24 of
  their 24 decoys. Green (9257, 5476) goes from 4.1 to 0.04.

## 5. What else changed

**In the raws: about 2,100 samples a frame, and they are right.** Every repair in the 428 base frames of
pass 1 was held against another site that saw the same spot (MEASURED, `truth.py`, `harm.py`): for
greens the other green shot of the same group, for the rest the planes before and after. The null is the
same comparison at an unmapped site (6, 10) px away. The table holds the greens.

| Sample less witness, DN | n | Median | Half within | 90 % within | 99 % within |
| --- | --- | --- | --- | --- | --- |
| Dark surroundings, before the repair | 337,301 | 12.0 | 12.0 | 18.0 | 26.0 |
| After the repair | 337,301 | 0.0 | 1.0 | 3.0 | 6.0 |
| Null | 337,301 | 0.0 | 2.0 | 4.0 | 7.0 |
| On the animal, before the repair | 8,416 | 25.0 | 25.0 | 106.0 | 295.0 |
| After the repair | 8,416 | 0.0 | 4.0 | 11.0 | 21.0 |
| Null | 8,416 | 0.0 | 5.0 | 13.0 | 28.0 |

- **How many repairs took real light.** On the animal (surroundings of 30 DN and more) 5 of 15,620 with
  a witness: 0.03 %, 95 % interval 0.01 to 0.06 % (whole sites resampled, 210 sites). The null gives
  0.02 %, 0.01 to 0.05 %. A repair counts when it ends 4 sigma, a tenth and 10 DN under its witness.
- No repair on the animal left excess by the same measure.
- ~~Where real light lay on a mapped site on dark surroundings, a third of the repairs lost it: 118 of
  351.~~ **Withdrawn, 2026-12-22: a false alarm of the witness, found by the review and confirmed on
  this lane's own readings** (MEASURED, `reallight.py`,
  [real-light.txt](qf-hotsites/tables/real-light.txt); its recount gives 119, not 118).
  - 307 of the 351 cases, and 112 of the 119 losses, rest on the twin green alone. In 301 of the 307 the
    planes beside can be read too. They show the light in none: 0.2 DN over the surroundings in the
    median, where the twin shows 12.
  - The twin flickers. 239 of the 307 cases are on twins that also swing as far below their
    surroundings. Light cannot do that.
  - What is left on dark surroundings is 44 cases judged by the planes beside, 7 of them losses. In 10
    cases both planes agree; 2 of those are losses, both at one site, (7547, 725), of 13 to 16 DN.
- **The true limit: real light on one photosite, exactly under a mapped site, can be largely erased.**
  The review shows it with planted spots. In this lane's readings such light is rare: on the animal 13
  cases at 5 sites where both planes agree, 2 of them losses by the test above. The largest: red (3056,
  1168), plane 64, left at 51 DN where the planes beside it show 83 and 89.
- The review followed this lane's four losses, two on dark and two on lit surroundings, into passes 2
  and 3. Three are not losses. One is real: (3056, 1168), plane 64, one shot, about 15 to 32 DN.
- The review rendered and judged passes 2 and 3 too: 0 of 274,892 repairs on dark surroundings and 0 of
  4,975 on lit ones lost real light.
- 26,252 of the 902,224 samples have no usable witness: outside the frame, or another mapped site.
- The repair in `truth.py` is a second writing of the engine's arithmetic, not the engine's own output.
  It gives the same range of frame factors, 0.92 to 1.18.

**In the exported picture: about a million small places, and nearly all are the image coder's.** In the
full-size HDR file 979,062 places on the animal differ by more than 2 of 1023 code values. A sample of
100 in each class of size, seed 20261222, was held against the two linear masters (MEASURED,
`changed.py`, `classify.py`, [classify.json](qf-hotsites/tables/classify.json)). The last column is the
build with the floor, which maps 37 sites instead of 2,108.

| Largest change in the file | Places | On a site's path, of 100 | Off a path: master differs by over 0.1 % | by over 1 % | Places, build with the floor |
| --- | --- | --- | --- | --- | --- |
| 3 to 5 codes | 973,032 | 0 | 6 of 100 | 1 | 1,031,246 |
| 6 to 10 codes | 4,607 | 2 | 20 of 98 | 5 | 4,487 |
| over 10 codes | 1,423 | 10 | 25 of 90 | 6 | 417 |

- **3 to 5 codes, 99.4 % of the places.** 94 of 100 differ by under 0.1 % in the linear master, 23 not
  at all (95 % interval for a master change over 0.1 %: 2 to 13 %). Their number does not follow the
  number of mapped sites. That the lossy coder answers a tiny change with other choices of its own is
  ARGUED.
- **On a path, 12 of the 300 drawn: the repair.** The excess over the surroundings went from 8 to
  264 DN, 14 in the median, to 0.
- **Over 10 codes, off every path, with the same master: 65 of the 90 drawn.** These include the largest
  patches, dark parts of the wing cases.
- **This is an effect of the switch through the ground key, well away from any hot site** (MEASURED,
  `patches.py`, [patches-p1.json](qf-hotsites/tables/patches-p1.json)). With the full map the key's
  threshold falls by 15 % (section 6), so less of the dark body is held down. All 195 such patches of
  500 px or more, 345,901 px together, get lighter: 0.28 nits in the median with the switch off, 0.44
  with it on. The largest has 17,197 px; 9.6 % of it was fully black and none is now. Most of the other
  pixels were dimmed, not black. The linear master there is the same (median change 0, 99th percentile
  0.04 %, both over the median patch). The control is the build with the floor, which repairs the strong
  sites and keeps the old threshold: the same pixels change by 0.002 nits in the mean there, against
  0.10. The pair: [as exported](qf-hotsites/crops/hdr-wing.png), where it is hard to see, and [light
  times eight on both sides](qf-hotsites/crops/hdr-wing-x8.png). Over the whole file 201,059 fewer
  pixels are fully black. Whether the lighter patches look better is for the owner's eye.
- **Over 10 codes, off every path, with a changed master: the shots' offsets.** In planes 7 and 91 a hot
  site in a measuring window had decided which ten windows measure the four shots' offsets and levels
  (VERIFIED in the groups' records). Without it two other windows are used in each. The offsets move by
  at most 0.0011 photosite, about half of their own stated error, and the levels by at most 0.1 %. In
  the build with the floor two thirds of the 372 such places lie where plane 91 or one within three
  planes of it is in focus. The change there is 0.16 nits in the median and 7.1 at the most, on a
  glint's edge ([pair](qf-hotsites/crops/side-edge.png)). That plane 91 accounts for them is DERIVED
  from where they lie; no render isolates it.
- The preview's lateral-colour fit is the same in both arms.

## 6. The black ground: why there is no floor

A site too weak to show as a line still puts a dot on the ground in every plane. Dots break the ground's
flatness and raise the ground key's threshold, and a higher threshold holds down more of the dark wing
cases. The full map is kept for that threshold and for fewer dots in the master. **It costs something on
the ground itself:** with the lower threshold more single dots that are no hot sites stay visible in the
finished file (section 4). "Fewer dots" below is the linear master. Both maps were rendered on pass 1
(MEASURED, `dots.py`, develop's and the engine's logs).

| Pass 1 | Switch off | Map with a floor of 20 DN | Full map |
| --- | --- | --- | --- |
| Sites mapped | none | 37 | 2,108 |
| Dots on open ground (9.6 megapixels, over 151e-6 of white) | 16,839 | 16,485 | 11,036 |
| Develop's seeded key threshold | 0.000393 | 0.000392 | 0.000336 |
| The engine's own key threshold | 0.000345 | 0.000345 | 0.000313 |
| Largest flat dark region, the rule needs 4 % | 8.07 % | 8.12 % | 8.24 % |
| Blocks of open ground that are flat | 68.3 % | 68.5 % | 69.6 % |

**Where the dots of the switched-off master lie.** 1.1 % on tracks of the 37 strong sites (chance
0.3 %), 36.8 % on tracks of the others (chance 15.2 %), 62.1 % on neither. With the full map the share
on tracks falls to chance (13.5 against 13.1 %).

**What the full map risks on the animal.** The floor was there for two reasons: only what can be seen
was to be mapped, and the first build changed a million small places in the export. The second turned
out to be the image coder's doing (section 5). Against witnesses the full map does no measurable harm
(`truth.py`, `harm.py`):

| Weak sites only (mapped under 20 DN), light round the site | Repairs | Error before, rms | After | Null, unmapped sites |
| --- | --- | --- | --- | --- |
| Under 30 DN | 851,910 | 12.8 DN | 1.7 | 2.2 |
| 30 to 100 DN | 8,772 | 15.4 DN | 4.4 | 5.7 |
| 100 to 300 DN | 1,369 | 18.7 DN | 8.4 | 10.4 |

A middle course (the full map on quiet ground, the floor on detail) would guard against a cost that does
not show. One rule is simpler.

**Is the map itself clean at the weak end?**

- The null: every group's list of candidates is moved off its place by its own even number of px, which
  keeps the noise, the glints and their density and breaks only the fixed position (`null.py`, 200 draws
  each of near and far moves). The rule then reports 0 sites, in every draw. Unmoved it reports 2,108.
  At three of eight groups the null still gives at most 2.
- All 2,073 sites under 20 DN also stand out in dark frames taken four days earlier with no light.

**What the finder misses.** The census over every shot of pass 1 holds 3,473 unmapped sites with a mean
excess of 8 DN or more on dark surroundings. The rule asks for 3 sigma in each of four shots, and at 8
to 13 DN a single shot passes only one to two times in three. Judging the mean of the four shots would
find weaker sites. That is the next step; it is not built, and needs the null above again.

**What is left on the ground** (`strikes.py`, `weak.py`: 9,478 dots off every track with the full map;
1,500 of them and 1,500 places without a dot followed through all 428 shots).

| Of the 16,839 dots with the switch off | Share | Label |
| --- | --- | --- |
| Taken out by this switch | 34 % | MEASURED |
| On sites of 3 DN and more that the finder misses; the most a better hot-site rule could add | about 11 % | MEASURED, chance taken off |
| Behind them one shot of over 40 DN, a strike | 0.4 % of those left, 0.2 % of all | MEASURED on 1,500 |
| Tied to no site and no strong single shot | about 55 % | the remainder |

- **Strikes are not the other half of the black ground.** Even over 30 DN only 1.3 % of the dots have
  one, against 0.5 % of places without a dot. The speck switch takes the few bright dots, not the many
  faint ones.
- Of the 9,478 dots left off every track, the missed sites explain 11.5 % from 8 DN up and 20.2 % from
  3 DN up.
- That the remainder is noise the fold picks out is ARGUED. Lane `qf-unionnoise` has it as a lead.

**A stack joined from three passes** (321 planes; all numbers MEASURED by the finish lane with build 1,
which has the same rule; its record holds them).

- The planes lie in order of focus, so the passes take turns. The eight sampled groups are two of pass
  1, four of pass 2 and two of pass 3, and neighbouring planes differ in warmth. This case leans on the
  factor for each frame, which ran from 0.82 to 1.54.
- Without the switch the ground key could not be seeded: largest flat region 1.82 %. With it 4.58 %,
  just over the 4 % it needs, threshold 0.000534. That is the gain expected from a third fewer dots; it
  is no cure.
- The lines on the animal are gone. One line on the ground stays, near (9200, 4650). It is a pair of
  touching green sites, (8941, 4534) and (8942, 4535), of 8 to 13 DN in all three passes, whose tracks
  run one pixel apart. They neither blink nor came on in the night. They pass in 2 and 3 of the eight
  groups, because one of four shots usually fails the 3 sigma, and in the last two groups the animal's
  light lies on them too (MEASURED here, from the pass folders).

## 7. The speck review's two leads

- **Green (2632, 1291) is in the final map**: 226 to 328 DN, seen in 8 of 8 groups. It is the strongest
  site of all. Its line stood 19.5 nits over dark skin in the full-size picture and is gone.
- **Green (2547, 6206) blinks, and neither switch takes it. It is a class left in.** (MEASURED,
  `blink.py`, every shot in [blinker-2547-6206.txt](qf-hotsites/tables/blinker-2547-6206.txt).) It has
  two states, 0 DN and about 211 DN, and changes from shot to shot, sometimes within one, which gives
  values between.

  | Pass | Shots with quiet neighbours | Lit in | Level lit | Level unlit |
  | --- | --- | --- | --- | --- |
  | 1 | 384 of 428 | 33 % | 211 DN | 2 DN |
  | 2 | 379 of 428 | 32 % | 242 DN | 0 DN |
  | 3 | 378 of 432 | 37 % | 244 DN | 4 DN |

  - With this switch on: unchanged. It stood out in all four shots of none of the eight sampled groups,
    so it is not in the map.
  - With the speck switch on: unchanged. That lane's review render of the same pass (`javon`) lists
    every shot it repaired and this site is not among them (VERIFIED in its log). Its test sees the site
    lit in other shots and takes it for light. The review's own list judged one of its shots, plane 58,
    a strike and three others real.
  - With both on: not rendered (section 8). Nothing in either rule would take it (ARGUED).
  - Its path does not stand out in the picture (MEASURED, `lines.py`): at full size 6.9 nits at the 90th
    percentile of the 50 planes in the frame, against 9.1 for the decoys; it beats 11 of 24, the same
    with the switch off and on.
  - It is what sensors call a telegraph site (ARGUED from the two levels). A test by sensor site across
    planes could find it: lit in about a third of all shots, at a place the picture has left. The rule
    here was not widened for one site.
- **How many such sites.** A search of pass 1's 428 shots for unmapped sites that stand out in 10 to
  60 % of them, where the picture moves by 60 px or more, gave the 120 strongest by mean excess. Among
  them this is the only one that jumps between two states over 50 DN apart. The next jump is under 30 DN
  (`blinkers.py`, `series.py`). Sites lit in fewer than 10 % of the shots were not looked for.
- Three mapped sites switch too, between smaller levels: blue (7207, 5173) reads 0 instead of 36 DN in
  6 % of the shots, and (7243, 5623) and (7239, 5625) drop by 10 and 20 DN in a fifth of them.

## 8. Both switches on: owed at candidate 24's integration

No render has both `STREHL_HOT_SITES=stack` and `STREHL_SITE_HITS=reject`; the two live on two branches.
What to look at when they meet in one program:

- **Render** pass 1 (`stack-1797937805213-651`) with both on, and with the speck switch alone.
- **The site to look at:** green (1459, 4894), whose line crosses the wing case at (1316, 4969) in the
  full-size picture. The speck review found that its test for other shots spares this site, with (9257,
  5476) and (2632, 1291) among 75 points on this stack that are hot sites.
- **A pass looks like this:** the crop there equals [this lane's right
  side](qf-hotsites/crops/hdr-green.png); the log still says 2,108 hot sites and 947,089 samples; the
  speck log names none of the mapped sites; and the specks it does repair are those it repairs alone.
- **The order.** Hot sites must go first. The repair here is at the end of the decode, so in one program
  every later reader, the speck test too, already sees repaired samples (VERIFIED by reading on this
  branch; not shown in a render).

## 9. Not done, and owed

**Before it can be on by default:**

- **Rule 51 timings**, switch on against off, on the GPU fold and the CPU fold. Four cells each: a first
  render, a second render, a render with a cache filled without the switch, and a render after `strehl
  follow`. None was run.
- **A CPU-fold render** (`STREHL_GPU_FOLD=off`), to show the same pixels. The repair is at the decode,
  before either fold (VERIFIED by reading).
- **A render with the speck switch on too** (section 8).
- **The owner's yes to the side effect through the ground key**: lighter dark parts of the wing cases
  (section 5) and a few brighter dots on the ground (section 4). Or a rule that keeps the threshold
  where it was.
- **Reuse of the stored group measurements.** Not built. How it could be done safely:
  - Highlight groups are never repaired, yet their keys carry the map's hash. Their keys can drop it:
    same files, same samples, same result.
  - Base groups can be measured on the samples as decoded, before the repair, always, under the key
    without the map. Then renders with the switch on or off and `strehl follow` share one record. It
    would also end the change of windows in planes 7 and 91 (section 5). A render must show the lines
    still gone.
  - Everything made of repaired samples, the member-1 plan among them, keeps the hash. Not safe: reusing
    a record because no mapped site lies in its windows. The samples themselves choose the windows.

**Also open:**

- A finder that judges the mean of a group's four shots (section 6), with its own null.
- The desktop was not started. The switch is an environment variable only.
- A subject that hardly moves between planes, where the isolation test decides, was tested in unit tests
  only.
- Highlight (short) groups are not repaired. The strongest sites read a tenth there.
- Whether pixel mapping removes these sites from new captures (section 1).

## 10. For the next lane: where things are

- **The dark frames.** `C:\strehl-scratch\impl\rig\caps\night11\D\stack-1797593953729-115392`: 8
  four-shot groups at 8 s, ISO 100. Beside it `stack-1797594247842-115392` (2.5 s) and
  `stack-1797594454489-115392` (1 s), 4 groups each. Read only.
- **How they were read.** `scripts/hs.py`: `groups(folder)` takes the groups from `events.jsonl`,
  `frames(folder, names)` restores each `.straw` archive into scratch and decodes it with LibRaw, and
  gives the active area as int16 DN over black 512. `scripts/witness.py` reads the mapped sites in them:
  excess over the median of the eight nearest same-colour neighbours, mean of four shots, median of the
  groups. Its call is in `C:\strehl-scratch\impl\qf-hotsites\work\an2.sh`, its output, all 2,108 sites
  in all eight captures, in `work\witness.json` there.
- **The ground's dots and their tracks.** `scripts/dots.py` counts them and ties them to tracks;
  `scripts/paths.py` puts a sensor site into the picture. `scripts/strikes.py` follows dots into every
  shot; `scripts/weak.py` ties the rest to weaker sites. The dots' places are in
  `C:\strehl-scratch\impl\qf-hotsites\work\dots3.npz` (`off_xy`, `full_xy`, `full_on`, `ground`), the
  traces in `strikes3.npz`. The calls are in `an10.sh` and `an13.sh`.
- **The 2,108 sites with their levels:** [hot-sites-p1.txt](qf-hotsites/tables/hot-sites-p1.txt), x and
  y in the active area, the least and most excess in DN at 6 s, and in how many of the eight groups each
  was seen.
- **The mean excess of every sensor site over pass 1's 428 shots:** `work\p1-6s.npz` there (`sum_ex`,
  `sum_med`, `n_top`, `frames`), made by `scripts/scan.py`.
