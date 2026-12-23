# Independent review of qf-hotguard: the two repairs to the hot-site correction

Under review: branch `impl/qf-hotguard` at c44aeb010 (base 935b93629), `STREHL_HOT_SITES=stack`, off by
default. Ledger row: `quality-fixes-qf-review-hotguard-2026-12-23`. Scripts, tables and the crop:
`qf-hotguard/`. The program rendered with is the lane's own build of cab03f4d2
(sha256 f78377870de5968e). The two later commits change one comment and one test, no code that runs.

## Verdict

**FIT TO MERGE BEHIND ITS SWITCH AS IT STANDS.** It removes every false site of both passes and of
a third capture that the lane had not tried, loses no real one, and is the better program in each case
tried. It is not fit to be a default yet. One made input gets through (white light on coloured skin,
section 1.3), the cure is one line, and the tests do not hold the new limit in place (section 2).

## 1. Real, false, missed, left

### 1.1 The matching (MEASURED, `match.py`, `match.txt`)

The dark truth is my own: every photosite's excess over its four nearest of a colour, the median over
the groups of a dark set, over 5 sigma at 6 s or at 25 s.

| pass | program | sites | real | false |
| --- | --- | ---: | ---: | ---: |
| B | today's | 104 | 85 | 19 |
| B | new | 85 | **85** | **0** |
| A | today's | 45 | 42 | 3 |
| A | new | 42 | **42** | **0** |

Every site the new map drops is a false one. Placebo (the map moved by 10, 6): 0 real in all four. The
author's counts hold.

### 1.2 What is missed, and does it show

Pass B, photosites the later dark set puts over a given excess at the capture's exposure (MEASURED):

| excess | places | in the new map |
| --- | ---: | ---: |
| over 10 DN | 68 | 38 |
| over 20 DN | 30 | 27 |
| over 40 DN | 14 | 13 |
| over 80 DN | 1 | 1 |

- The three over 20 DN that are missed lie on lit or textured skin, where they do not stand 3 sigma
  over their ring (`missed.py`). Neither new rule refused them, and today's map misses them too.
- `left.py` lays each site's line of dots out in the finished picture and reads it against 40 lines
  moved aside. 64 of the 68 have a line inside the frame. Of the 29 unmapped ones, 3 read over 3 in the
  picture with the switch off, and the same 3 with it on. Two are picture detail (glints that read the
  same in both). The third, (9185,1329), is a real 10 DN site and reads 7e-5 of white. I could not see
  it in a crop lifted by seven stops.
- Of the 35 mapped ones, 11 read over 3 with the switch off and 2 with it on. Both of those are glints
  under the line.
- In these two passes no real hot site is left because its neighbours clip. The 19 and 3 places
  refused as "neighbours clipped" are all false (section 1.1).
- The magenta mark at (7777,2328) and the dotted line of the off picture are both gone:
  `b-marks.png`, crop 160 px from (7700,2250), two times, +4 stops, off / today's / new.
- The largest change the new map makes anywhere in pass B is one pixel of a small glint at (3037,1147),
  red 0.036 to 0.021. A real 64 DN site lies near it. The three pictures look the same there.

### 1.3 Is the quarter physics or this beetle?

**Physics, and the gap is there in eight captures.** Over a four-shot group a touching photosite reads
two of the site's four places, so light leaves about half there and a hot site leaves nothing (DERIVED).
I read the author's samples of every place that stood out, with my own arithmetic (MEASURED,
`ratio.py`, `ratio.txt`):

| capture | recurring sites, highest median share | light in one group, half of it reads over | light under a quarter: red / blue / green |
| --- | ---: | ---: | ---: |
| pass B | 0.19 | 0.68 | 15.5 / 2.4 / 2.5 % |
| pass A | 0.06 | 0.70 | 14.0 / 2.9 / 2.4 % |
| Cyphogastra pass 1 | 0.19 | 0.52 | 25.6 / 7.7 / 2.2 % |
| N11 | 0.31 (5 of 6,214 over a quarter) | 0.45 | 40.2 / 17.9 / 8.0 % |
| dragonfly | 0.03 | 0.64 | 13.9 / 2.6 / 2.5 % |
| green scarab GGS | 0.14 | 0.52 | 18.3 / 10.9 / 13.8 % |
| GS | 0.04 | 0.64 | 2.1 / 12.7 / 2.7 % |
| butterfly BFLY | 0.04 | 0.56 | 14.9 / 10.8 / 5.1 % |

Two limits on that:

- **In every full stack the share rule has yet to refuse one false site.** The 24 false places in the
  logs of the new program (19, 3 and 2, the last two on the dragonfly by the lane's word) went because
  their neighbours clip. The one capture where it acts is the ten-plane test below. The quarter rests on
  geometry, on light seen in one group, on made inputs and on that test.
- **Red light gets through far more often than green.** The rule brings what the neighbours show to the
  site's colour by the ratio of the two surroundings. That is right for light of the ground's colour.
  A white glint on green skin is far redder than its ground, so the neighbours' share is read too small.

**A capture the lane had not tried, where light does rest (MEASURED, `t1.py`, `t1.txt`).** The ten-plane
test of the same beetle hardly travels. Judged by both dark sets, today's program maps 66 sites, 54 real
and **12 false**. The new one maps **54, all real**. It says that it refused 10 for clipped neighbours and
2 as light. This is the one real capture where the share rule acts. Going by their low excess, the two are
(7021,2921) and (5836,4534) (DERIVED). At the first, today's map changes the finished picture by 0.056 of
white, but I see no difference in the crop. A further 26 places were left by the older rule for pictures
that do not move, in both programs.

**Light that passes as hot (MEASURED, made input, `attacks.rs.txt`, `attacks.txt`).** A white glint at
rest, unclipped, at a red site, 300 to 4,000 DN high and 0.9 to 1.6 px wide:

| ground | mapped as hot |
| --- | ---: |
| grey | 0 of 9 |
| dark green | 1 of 9 |
| green, red a fifth of green | 6 of 9 |
| green, red a tenth of green | 7 of 9 |
| blue-green | 7 of 9 |

The harm would be a dark dot in a resting glint. It needs light at rest on one photosite in five of
eight groups, as on a mirror patch or in a stack that hardly travels. Today's program does the same, so
this is no step back. No false site is left in the three captures that the dark sets can judge.

**The cure tried:** hold the ratio at no less than the lamp's own colour (R 0.49, G 1, B 0.35). Then 0 of
the 45 are mapped, and every one of the lane's tests still passes (MEASURED). On the eight captures no
recurring site is lost, except on N11, where 11 of 6,214 are refused in place of 5, all
under 20 DN. Light in one group under a quarter falls only a little (red 15.5 to 10.7 % on pass
B), so the cure closes this hole and is no second proof. The program should take the colour from the
frame's own white balance, not from these constants (ARGUED, not built).

**Light that is refused, as it should be:** lines along the rows, the columns and the diagonal never
stand out. The end of a line along the rows or columns does, and is refused as light. Gratings of 2 to 4 px period never stand
out. Highlight groups are neither searched nor repaired (VERIFIED by reading), so they can add no false
site and a hot site's excess stays there, as the record says.

**A hot site that passes as light:** three hot sites that touch. The middle one is refused, and the other
two are mapped. Two that touch are both mapped, and a strong one with two weak neighbours is mapped. In
seven of the eight captures no recurring site is refused as light; N11 has five, all weak, which I did not
look into. A hot site of 60 to 300 DN beside a line or an edge that rests is not
mapped, because it does not stand out over its ring. That is so today as well.

## 2. Breaking it

Nineteen breakages, each compiled and run against the 83 site tests (MEASURED, `mutate.py`,
`breakages.txt`). **Eleven are caught, eight are not:**

| not caught | what it means |
| --- | --- |
| the limit at 0.45, and at 0.05 | no test holds the quarter; only "off" is noticed |
| the mean, or the least, of the four neighbours in place of the middle two | the reason given in the comment is untested |
| the largest group's share in place of the median | untested |
| a green site compared with red and blue together | untested |
| `holds` always true, and `holds` ignored where the ring is unknown | the second matters, below |

- **The ring-less branch leaves a hole (MEASURED, made input).** With five of the eight ring sites also in
  the map there is no ring. On ground of 600 DN a quiet shot then reads 393 DN too low, since on lit
  ground "the sample holds the excess" is always true. Leaving such a sample alone, or using the plain
  neighbours that remain, would be better. It needs five mapped sites in one ring: rare.
- **The ordinary repair is sound.** Over 399 seeds and five excesses on ground of 5, 100, 1,000 and
  5,000 DN, what is left is -6 to 4, -22 to 26, -67 to 38 and -150 to 64 DN, about 3 sigma of each level.
- **The speck order test: the change was right.** The old line asked for a hole that the new repair no
  longer makes. The test still fails if the order is turned round, by the strike left at the second
  place (over 900 DN). The first place no longer tells the orders apart, which the new comment says.
- **Not four-shot:** ten single shots, one from each plane of the ten-plane test, rendered as an ordinary
  stack. The log says "NOT APPLIED" with the reason, and the master with the switch on is the one with it
  off, byte for byte (7a74204b6b871eab, MEASURED).
- **A rebuilt member:** Cyphogastra pass 1 has 13 of 107 groups that the gate refused and that were
  rebuilt from measured positions. They are repaired at the decode like all others, before the rebuild, and that
  render is whole (VERIFIED from its log). With one shot of one group
  taken away, the ten-plane test renders: that group is rebuilt from three shots, the search takes eight
  of the nine whole groups, and 53 sites are mapped, all real (MEASURED).

## 3. Off, kept results, the critical path

- **Off is today's bytes.** My own renders of the ten-plane test of this beetle
  (`stack-1798029270938-651`) by candidate 25 and by the new program, switch off, are one file
  (d1c71d839451472175b883f226107a4e4ee5231bae40d7f75c04c4347c5fac22). With the switch on it differs, as it
  must. The author's off render of pass B and another lane's render of
  the same stack by candidate 25 are also one file (166ad79d59dcb3c4, hashed by me).
- **Rule 52 holds (VERIFIED by reading).** The kept map's name carries the running program's hash and a key
  of the noise model, the sampled files' archive hashes and the placements. Every other kept result made
  from repaired samples (highlight identities, member plan, group check) takes the map's hash and the
  program's hash, and with no program hash nothing is kept. Off adds nothing to any key.
- **Rule 51 holds (VERIFIED by reading; no timing taken).** The search runs once a stack, before the fold,
  over eight groups. The repair runs inside the decode on the thread that decodes, from one list, with
  nothing per site sent to the device. Off costs one atomic load a decode.

## 4. The folds

**Reading settles it, so no CPU-fold render was made (VERIFIED by reading).** `decode_with` is the one
place through which every decode of `strehl-raw` passes: whole, serial, partial rows, into a buffer,
linked. The repair is there, before any consumer has the samples. No render code reaches the decoder
below it (searched for in the command line, core and graphics crates). Both folds therefore get the
same repaired samples. A partial decode asks for two rows more on each side, which is what the new
repair reads, and uses the factor of the whole decode.

## 5. Owed before the switch could be a default

1. The colour floor of section 1.3, from the frame's own white balance, with the white glint on green
   skin as its failing test.
2. Tests that hold the quarter from both sides, the middle two of the four, the median over the groups,
   and the green site's own colours.
3. The branch without a ring: no full subtraction on lit ground.
4. The share rule has refused two real places of light so far. One more low-travel capture of another
   mirror-like beetle, green or blue, with a dark set after it, would show that the limit is not this one's.
5. Rule 51's before and after timings on both folds, and the owner's look at a finished picture
   (rule 57). Neither was asked for here.
