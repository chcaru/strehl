# Review of qf-hotsites: the switch that removes hot sensor sites at long exposures

**Status: verdict FIT to merge at `970a6e4e9`, with the switch off.** It is not cleared to be on by
default; what is owed is below. The review first read `7848e09e8`. There, with the switch on, a first
render and a second render of one stack were not the same file. The lane mended that the same day, and
the mended program was built and checked here (section 8).

- **The dashed lines are gone on a stack the lane did not tune on.** On pass 2 of the jewel beetle, 25
  of 91 strong sites stand out along their path with the switch off and 2 with it on. Detail beside the
  lines is unchanged.
- **Almost no real light was lost where two other passes of the same animal can judge it**: none of
  279,867 repairs by the rule fixed beforehand. Real light on a mapped site is rare: 16 such cases were
  found, all kept. One weaker case, found by the lane, was lost. The planted tests in section 2 show
  what can happen.
- **The map held no false site** in three passes and three shallow stacks.
- **One side effect is for the owner to judge.** The cleaner ground lowers the ground key's threshold by
  22 %. Less of the dark body is held to black, and a few single dots on the ground come up brighter.
- **Switched off it changes nothing**: the same masters as candidate 23's.

**What stays in with the switch on**

| Left in | How much |
| --- | --- |
| The red pair (9166, 1202) and (9168, 1202) in the linear master | about 4 % of the step; black in the finished picture |
| Weak sites | of 9,669 sites with 15 to 20 DN in the 8 s dark frames, pass 1's map takes 1,370 |
| A site that blinks | not in the map; the lane's record names one |
| A stack in which nothing moves | nearly all its hot sites: only 15 of 2,108 pass the isolation test alone |
| Single-shot stacks, stacks without an alignment, fewer than 4 groups | the switch prints NOT APPLIED |
| Single ground dots that are in no map | a few; some are brighter in the finished file with the switch on |

**Wanted before it is on by default**

1. The timing of rule 51 on the GPU and the CPU fold: a first render, a second render, a render after an
   off render, and a render after `strehl follow`. Sections 7 and 8 say why each matters.
2. A CPU-fold render of a stack with the switch on.
3. A render with this switch and the speck switch on together.
4. The owner's yes to the side effect of the ground key, or a rule for its threshold (section 5).
5. Two corrections in the lane's record: the "third of 351" (section 2) and the blacker ground (section
   5). Both were made the same day, in `c0b8120bd`.

Reviewed: branch `impl/qf-hotsites` at `7848e09e8`, and its fix at `970a6e4e9`. Sections 1 to 7 are
measured on `7848e09e8`, section 8 on the fix. Reviewer's branch `impl/qf-review-hotsites`. The lane's
record is [qf-hotsites.md](../qf-hotsites.md). Levels are DN over black at ISO 100; white is 14,848.
"Dark excess" is a site's mean excess in the 8 s dark frames. Every number is MEASURED unless marked
otherwise. No timing was taken and no stack was rendered on the CPU fold; the root schedules those.

## Inputs, program, settings

| What | Identity |
| --- | --- |
| Reviewer's build of `7848e09e8` | `strehl.exe`, sha256 `98cf0722824ce216...`, `cargo build --release --locked --jobs 6` |
| Reviewer's build of `970a6e4e9` | `strehl.exe`, sha256 `ff0b1f8c03b29004...`, the same command |
| Candidate 23's program | `strehl-cli.exe`, sha256 `54092a1e55f27006...` |
| Passes 1, 2, 3 | jewel beetle, 107 planes of 4 shots at 6 s each (pass 3: 108), one night |
| Held-out stack | pass 2, `stack-1797942814101-651` |
| Short exposure | the lane's 0.5 s stack of 6 December |
| Dark frames | the lane's 8 s set, taken four days before |

Renders: `strehl stack <capture> --merge pyramid --srgb --out .. --linear-master ..`, GPU fold, with
`STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=2048`, `STREHL_PYRAMID_WORKERS=2`, isolated caches and
maps, and the desktop's settings; the full list is in `scripts/lane.py`. Every capture folder had the
same names, sizes and times before and after each render. Other lanes used the machine between the runs.

| Render | Switch | Sites | Master, sha256 |
| --- | --- | --- | --- |
| Pass 1 | off | | `d8cc0d6c4dcadf16...` |
| Pass 1 | on | 2,108 | `6260edcbb72eca68...` |
| Pass 2, candidate 23 | none | | `66d7ee0917e0b69e...` |
| Pass 2 | off | | `66d7ee0917e0b69e...` |
| Pass 2 | on | 3,782 | `855daa58cddafc77...` |
| Pass 3 | off | | `560a594202d58a1f...` |
| Pass 3 | on | 4,079 | `bce3d1581c76db1f...` |
| Pass 2, second render in the same cache | off | | `66d7ee0917e0b69e...` |
| Pass 2, second render in the same cache | on | 3,782, kept | `a85d912f7000a1d2...` |
| Pass 2, third render in the same cache | on | 3,782, kept | `a85d912f7000a1d2...` |
| Pass 2, the same cache, only the preview made to run again | on | 3,782, kept | `855daa58cddafc77...` |
| 0.5 s | off | | `7bd39895946e8033...` |
| 0.5 s | on | 4 | `fff48c84ec88b805...` |

## 1. Off is off

PASS. Pass 1's off master is the known one. Pass 2's equals candidate 23's, which does not hold the
switch; both were rendered for this review. `stak`, `on`, `1` and `Stack` each stop with exit code 1
before a frame is read. The alignment maps are the same with the switch off and on.

Read in the code (VERIFIED): unset, the new code reads the variable, adds an empty suffix to two cache
keys and makes one atomic load a decode. A comment calls that a relaxed load; the code uses Acquire. No
effect.

## 2. Does it take real light

**Passes 2 and 3 as witnesses** (`scripts/light.py`, `lighteval.py`,
[light.txt](qf-hotsites/tables/light.txt)). They show the same animal with every detail on other
photosites. The rule for "lost" was committed before the data existed (`78c9290d4`). 36 planes of pass
1, 144 shots. The null is the same test at unmapped sites.

| Surroundings | Repairs | Real light on the site | Lost | Mark left | Error, 50 / 90 / 99 % | Null error |
| --- | --- | --- | --- | --- | --- | --- |
| Dark, under 30 DN | 274,892 | 1 | 0 | 0 | 1.0 / 2.2 / 4.2 DN | 1.5 / 3.5 / 6.5 |
| Lit | 4,975 | 6 | 0 | 1 | 2.5 / 7.2 / 17.2 DN | 4.2 / 11.5 / 25.0 |

**How the 7 were counted.** The sample's spot is read in the group of pass 2 and the group of pass 3
that are nearest in focus, on another photosite of the same colour at most 0.75 px away. Real light
means that **both** passes show it over their surroundings by 10 DN, 4 sigma and a tenth of the level,
whichever is most. Only every third plane was read. What would fool this: light too fine or too weak for
one of the two passes. It counts as absent.

**The lane counts 23 such cases and 4 losses**, by both neighbouring planes of pass 1, over all 107
planes. The two counts agree in size: a third of 23 is about 8. The 16 planes that hold its 23 cases
were then read in passes 2 and 3 ([lane-23-cases.txt](qf-hotsites/tables/lane-23-cases.txt)). With them
the review has 16 distinct cases of real light and still 0 losses by its rule. The lane's four losses,
read there:

| Loss | Passes 2 and 3 over their surroundings | Verdict |
| --- | --- | --- |
| (7547, 725), plane 56 | 4 and 4 DN | no light there; not a loss |
| (7547, 725), plane 84 | -1 and 2 DN | no light there; not a loss |
| (8350, 4396), plane 1, shot 2 | 21 and 8 DN; the repair keeps 37 | not a loss |
| (3056, 1168), plane 64, shot 3 | 13 and 10 DN; the repair keeps -5 | **a real loss**, too weak for the rule here |

So one loss is added: about 15 DN by the passes, about 32 by the planes beside, in one shot of one
plane. It does not change the verdict. It is the case that the plants below describe.

**Plants** (known excess added to good sites, repaired by the engine's own code, true value known).

| Place | Usual site, 13 DN: error rms | Strong site, 64 DN: error rms | Unrepaired |
| --- | --- | --- | --- |
| Any place, dark | 2.4 DN | 2.5 DN | 18 and 105 |
| Any place, lit | 6.7 DN | 7.9 DN | 19 and 105 |
| A spot of light one site wide, on dark | 12.3 DN | 14.0 DN | 19 and 105 |
| A spot of light one site wide, on lit | 14.9 DN | 25.2 DN | 19 and 105 |

**This is what the repair can do to real light.** A spot one site wide that falls on a mapped site on
dark ground is largely erased: the median loses all but 4 % of about 13 DN. Under a strong site on lit
surroundings 22 % of such spots lose more than the threshold, and the worst 1 % lose 77 DN or more. It
happens in one shot of one plane, and only on a mapped site, which is 1 in 28,000. Many of the "spots on
dark" are weak unmapped hot sites themselves, so that row overstates the harm (ARGUED).

**The lane's "a third of 351 lost light" is a false alarm of its witness** (`third.py`, `third-join.py`,
[third.txt](qf-hotsites/tables/third.txt)). 307 of the 351 rest on one witness only, the other green
shot, which is always the same neighbouring photosite. 115 of the 351 lie in the 36 planes above. In 112
of them neither other pass shows light. In the cases listed, the planes before and after show none
either. The second green site there reads high now and then, 12 to 19 DN, with no steady dark excess: a
noisy photosite. That explains the listed cases; it was not shown for each of the 307.

## 3. Is the map sound

The finder was run from a separate program over the engine's library. It gives the engine's own maps for
passes 1 and 2, row for row ([finder.txt](qf-hotsites/tables/finder.txt)).

| Test | Result |
| --- | --- |
| Mapped sites of passes 1, 2, 3 that are hot neither in the dark frames nor in another pass's map | 0, 0, 0 |
| Eight neighbouring planes in place of eight spread ones, three times | 2,158, 2,194, 2,184 sites; false 0, 0, 0 |
| One group given eight times, five planes | 0 mapped; all 2,705 to 6,855 candidates left alone |
| Light held in place on eight different groups | 3, 3, 6 places come back; 0 mapped |
| In passes 1 and 2, 1 and 3, 2 and 3, and in all three maps | 1,999, 2,025, 3,183, 1,949 |

- **How little movement is enough.** In the shallow stacks the least travel is 0.7 to 0.9 px and 1.5 %
  of the frame moves less than 3 px, including the centre. There the isolation test decides, and it left
  3, 4 and 11 sites alone. In the spread groups of a whole pass the least travel is 12 px, so that test
  never decides.
- **What the dark frames prove.** They prove that the mapped sites are hot. They do not prove that the
  map is complete, and two strong sites of each pass are not in them. Those two are in all three passes.
- **What is missed**, by dark excess:

| Dark excess, DN | Sites | In pass 1's map | In any map |
| --- | --- | --- | --- |
| 8 to 11 | 15,932 | 0 | 68 |
| 11 to 15 | 14,150 | 249 | 1,591 |
| 15 to 20 | 9,669 | 1,370 | 2,377 |
| 20 to 30 | 1,746 | 454 | 628 |
| 30 to 60 | 16 | 7 | 9 |
| Over 60 | 32 | 24 | 26 |

  The rule asks for 3 sigma in each of four shots, and at 6 s a site has about three quarters of its 8 s
  excess. A miss leaves the picture as it is today.
- The two sites of the 0.5 s stack that the lane found quiet later behaved as hot sites. The excess of
  (6717, 3007) rises from about 65 to 110 DN over the stack while the light round it stays level. This
  supports the lane's reading; it does not prove it.

## 4. The held-out stack

**Linear master** (`pict.py`, [pict-p2.txt](qf-hotsites/tables/pict-p2.txt)). For each site, the step of
its path over both sides is held against 24 paths moved to the side. Real detail along a path fools it,
which is why the decoys are there.

| Pass 2 | Off | On | Chance |
| --- | --- | --- | --- |
| 91 strong sites: over 4 sigma | 25 | 2 | |
| 91 strong sites: beat all 24 decoys | 29 | 9 | 4 |
| 3,691 weak sites: over 4 sigma | 361 | 29 | |
| 3,691 weak sites: beat all 24 decoys | 665 | 199 | 148 |
| Dark marks along all paths | 187 | 192 | 224 |

The two strong ones left are the red pair: 5.7 and 7.1 thousandths of white fall to 0.25. Off every path
5,222 pixels change. The 22 largest patches that hold light were held against passes 1 and 3, whose
lines lie elsewhere: both passes side with the repaired picture in all 22
([off-path-patches.txt](qf-hotsites/tables/off-path-patches.txt)). Pass 1 itself: 12 of 35 strong sites
over 4 sigma with the switch off, 2 with it on, the red pair again
([pict-p1.txt](qf-hotsites/tables/pict-p1.txt)).

**Finished picture.** Pass 2 was exported with the finish lane's recipe at both sizes. Twelve full-size
pairs were judged blind, the answers written down before the key was opened.

| Pairs | Judged |
| --- | --- |
| 5 with a line that can be seen | 5 right |
| 2 where less of the body is held down | 2 right |
| 2 with nothing to see | no answer |
| 3 on open ground without a visible line | **3 wrong** |

In the three wrong ones a single dot on the ground is brighter with the switch on, or shows only then.
See the next section. At Web size the red pair's line is faint with the switch off and gone with it on.

Pairs, off on the left: [green line at full size](qf-hotsites/crops/p2-hdr-green-1299-4986.png), [the
same, light times four](qf-hotsites/crops/p2-hdr-green-1299-4986-x4.png), [red
pair](qf-hotsites/crops/p2-hdr-red-9202-1189.png), [strongest site, light times
four](qf-hotsites/crops/p2-hdr-g2632-2500-1200-x4.png), [Web size](qf-hotsites/crops/p2-web-red.png).

## 5. Side effects

**The ground key.** Develop's threshold on pass 2 falls from 0.000480 to 0.000373. The key sets it one
stop over the background's 99.9th percentile, so a cleaner ground gives a lower one by design (VERIFIED
in the code). What that does to the finished full-size file:

| Pass 2, full size | Off | On | On, threshold held at the off value |
| --- | --- | --- | --- |
| Open ground away from the lines, 10.6 megapixels: pixels not black | 2,184 | 3,586 | 1,466 |
| The same, over 0.5 nits | 71 | 82 | 56 |
| Body pixels that are exactly black | 732,741 | 583,522 | 734,815 |
| Body pixels under 0.05 nits | 919,285 | 722,476 | 920,920 |

- **It is the threshold, and nothing else.** A third export of the same switched-on master, with the key
  held at the off value, gives the ground both gains: no dot is brighter and none is new.
- **Single dots** ([dots.txt](qf-hotsites/tables/dots.txt)). Away from the lines pass 2 has 10 dots.
  Three are gone or under half, three show only with the switch on, and two over 0.5 nits are brighter:
  (8378, 5312) from 3.4 to 9.9 nits ([off, on, on with the threshold
  held](qf-hotsites/crops/p2-hdr-dot-8378-5312.png)) and (9125, 468) from 1.1 to 3.4. In pass 1 four are
  brighter, the largest from 3.1 to 6.9 nits. In all six the linear master is the same within 2 %.
- **The lane's "blacker ground" is the lines.** Its count of 14,616 to 5,702 holds the pixels on the
  lines. Away from them pass 1 goes from 3,679 to 3,490, no real change, and pass 2 gets worse.
- **The body.** Less of it is held down ([pair, light times
  four](qf-hotsites/crops/p2-hdr-body-3263-4472-x4.png)). More of the real surface shows. The lane's
  record says the same of its 195 patches.
- **Is the lower threshold right?** By the key's own rule, yes. For the ground it is a loss, for the
  dark body a gain in real surface. A rule that keeps the threshold where it was gives the ground the
  most; the owner chooses.

**The offset windows, planes 7 and 91.** Two of ten windows are replaced in each. The offsets move by at
most 0.0011 photosite against a stated error of 0.0014 to 0.003, the levels by at most 0.1 %, and no
plane's verdict changes. A whole-frame level check on plane 91 lies about 0.05 % nearer to the old
windows for two of the shots, with an error of about 0.03 %. In plane 7 the two methods differ by up to
0.2 % in both arms. So the new choice is not shown to be better or worse; the change is below the
method's own error.

## 6. Where it must do nothing

- **0.5 s stack**: 4 sites are repaired, 1,592 samples. 29 pixels of the master change by over 1 %, 28
  of them on the paths of the sites; no path stands out with the switch off or on.
- **Single-shot stack** (`stack-1794785495615-11226`, `STREHL_PIXEL_SHIFT=off`): the same master off and
  on, `54643ad75f743b3f...`. The log says NOT APPLIED and why.
- **Highlight groups**: their files are not in the list that the repair reads (VERIFIED by reading).
- **A stack that does not move**: 0 mapped (section 3).

## 7. Engineering rules

- **Rule 52, FAILED with the switch on at `7848e09e8`; mended in `970a6e4e9`** (section 8). Pass 2 gives
  `855daa58...` on a first render, from an empty cache or from the cache of an off run. A second render
  in the same cache gives `a85d912f...`. With the switch off both are equal, so the defect is the
  switch's own.
  - **Size** (`again.py`): the largest difference is 0.00015 of white, on a place of 0.094. 13,230
    pixels of 60 million differ by more than a millionth of white, 9 by more than a ten-thousandth, none
    by a thousandth. It cannot be seen.
  - **Where**: 75 % of the changed cells, and all of the largest, are in focus within two planes of 0,
    56, 88 and 96, where 13 % of the picture is. Those four are the refused groups that the
    lateral-colour preview also rebuilds. Nearly all of it is at plane 96.
  - **Cause**: `measured_fields()` in `pixel-shift-cmd.rs` keeps the placement fields of refused groups
    in memory under their file names only. The preview decodes without the repair. The fold of a first
    render then takes the preview's fields; a second render has no preview and measures them on repaired
    samples. The second render is the better one, but not wholly right either: see section 8.
  - **The test of the cause**: a third render equals the second. When the preview alone was made to run
    again, with every other stored measurement kept, the first master came back, bit for bit. So the
    preview's state in memory is the cause (MEASURED). That `measured_fields()` carries it is by reading
    and by the place of the difference. `measured_extras()` has the same kind of key and should be
    looked at too.
  - The map's hash is in the keys of the stored group measurements and of the member-1 plan. Off again
    after on in one cache gives the off master. The map file is keyed on the running program's hash.
  - One more small gap (by reading): the highlight "shift" records of the preview's planes are measured
    against unrepaired base samples, and their key does not name the map. This turned out to matter:
    section 8.
- **Rule 51, by reading.** The repair runs at the end of the decode, on the decoder threads. Nothing per
  site is listed, sorted or uploaded a frame on the thread that feeds the device.
- **The cost claim of 2 to 5 s left something out.** Counted in the logs, not timed:

| Render of pass 2, switch on | Group measurements reused | Measured |
| --- | --- | --- |
| First, empty cache: the preview, then the fold | 0, 0 | 42, 267 |
| First after an off render | 42, 0 | 0, 267 |
| Second | 267 | 1; the map is kept and no preview runs |

  An off render measures 42 and 226. So the cost falls on the first render with the switch on. By
  reading it falls on a render after `strehl follow` too, because `follow` measures before any map
  exists. The lane puts it at 4 to 8 s for the 41 extra groups and 27 to 53 s for all 267 (DERIVED by
  the lane, not timed). The lane proposes two ways to share the measurements, neither tested here: leave
  the map's hash out of the keys of highlight groups, which are never repaired; and measure base groups
  before the repair, so that off, on and `follow` share one record.
- Storage is u16, arithmetic f32, the noise model is the injected one, and only the active area is read
  (VERIFIED by reading).

## 8. The fix at `970a6e4e9`

The fix puts the map's hash into the key of everything that is remembered of a group's decoded samples:
the placement fields of refused groups, the fits of incomplete groups, and the highlight groups' shifts
and ratios, in memory and in the plan journal. It was built here from `git archive 970a6e4e9`:
`strehl.exe`, sha256 `ff0b1f8c03b29004...`. That build carries no commit name, because the export is not
a repository.

| Render with the fix | Cache | Switch | Master, sha256 |
| --- | --- | --- | --- |
| Pass 1 | empty | off | `d8cc0d6c4dcadf16...`, as before |
| Pass 2 | empty | off | `66d7ee0917e0b69e...`, as before |
| Pass 2, first | empty | on | `b3b9a48303f172d9...` |
| Pass 2, second | the same | on | `b3b9a48303f172d9...` |
| Pass 2, after an off render | kept from it | on | `b3b9a48303f172d9...` |

- **PASS: every render with the switch on gives one master now**, and with the switch off nothing moved.
- **The diff** (VERIFIED by reading). Unset, the suffix is empty, so every key is the text it was. The
  keys in memory of the refused and incomplete groups gain an empty second part. No measurement or
  arithmetic is touched.
- **The plan journal**. A record made with the switch off cannot reach a fold with it on, nor the other
  way round, for two reasons: the journal's fingerprint holds every `STREHL_*` setting but nine that
  cannot change a measurement, and this switch is not among the nine; and the key now names the map. The
  second also parts the preview's records from the fold's inside one render, which the fingerprint could
  not. The ladder's "rung" records read highlight files only, which are never repaired, and rightly
  carry no map.
- **Nothing else of the kind was found** in the maps that the program keeps for a whole run (read:
  `highlight-fusion.rs`, `pixel-shift-cmd.rs`, `pixel-shift-exact.rs`, `demoted-noise.rs`,
  `optical-restore.rs`).
- **Why `b3b9a483` and not `a85d912f`.** The lane says that the highlight groups' shifts are the whole
  difference. Tested here with `STREHL_HIGHLIGHT_FUSION=off` on both programs: the old one gives
  `6a9d63c9...` on a first render and `8b9c5513...` on a second; the fixed one gives `8b9c5513...` on a
  first. So without highlight groups the old second render and the fixed one are the same file, and the
  lane is right. The reports of the two renders differ in 17 planes, the shifts by at most 0.0000134
  photosite and the ratios by at most 0.0000013 (`hlreport.py`). Those of the first and second render of
  the old program do not differ at all. The masters differ by at most 0.00016 of white, 1 pixel by more
  than a ten-thousandth, and none by as much as 1 % of its own light. The changed places do not gather
  at the 17 planes in the depth map (26 % of them, where 27 % of the picture is), so their place alone
  would not have shown the cause.
- **A correction.** The first version of this record said that the highlight records had no effect. They
  had this one.
- **Do sections 1 to 6 need a second run?** No (DERIVED). The finder, the map and the repair are
  untouched, so sections 2 and 3 stand as they are. From the master used in sections 4 and 5
  (`855daa58...`) to the fixed one, no pixel moves by more than about 0.0003 of white and all but about
  14,000 of 60 million by less than a millionth. Those sections count steps over whole paths, thousands
  of ground pixels and nits that such changes cannot shift. The finished files were not exported again.
- **Tests.** Library tests of `strehl-cli`, release build, 8 threads. The fix: 725 passed, 13 failed, 37
  ignored. `7848e09e8`, the state before the fix: 722 passed, 14 failed. The same 13 fail in both: 2
  `gatefloor`, 5 `m194f` and 6 `m194g`. The 14th,
  `m194d_independent_consumer_tests::independent_candidate_layout_and_source_power`, failed once in the
  full run and passed 3 of 3 times alone with the same program. So it depends on what runs beside it,
  and the fix does not touch it. The new test of the fix is among the 725.
- **Clippy.** `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings` on
  `7848e09e8` ends with exit code 101 and 33 errors too. None of their places is a line that the branch
  wrote since `7707a158f`. So they are older than this work.
- **Cost.** A first render measures again what its preview measured. That belongs in the timing of rule
  51.

## Not checked

The CPU fold, timings, a render after `strehl follow`, both new switches together, a stack from another
camera body, and a stack taken after the camera's own pixel mapping. That mapping can change which sites
are hot, which is one more reason to take the map from the stack itself.
