# Review of `qf-glintnet`: the net of 2 px beside glints

Independent review of f42172b7e (from main dbb84c150). I wrote none of it. One round. No whole render,
no timing, no new place of a stack. Subjects are the green scarab (windows `a`, `b`, `c`), the beetle
and the dragonfly. "Whole" is `STREHL_SITE_LIFT_DETAIL=whole`; "today" is the default.

## Verdict

**MAY MERGE**, as a switch that is off by default and untimed. It is no default and no control.

- The cause that the author names is right. The cure takes the net away and I found no harm.
- A recipe for the green scarab may name it only after a whole render has been looked at. The last part
  of this page says what to look for.
- Asked for, but no reason to wait: in single-shot stacks, and with `STREHL_HULL=per-level`, the switch
  does nothing and does not say so. One printed line would mend it.

## The blind read

| Lot | Nearer to the shots | Alike | Farther |
| --- | --- | --- | --- |
| by lot | 2 | 7 (and 1 by numbers) | 0 |
| largest change | 5 | 5 | 0 |
| flat dark | 0 | 3 (and 1 by numbers) | 0 |
| ground | 0 | 2 (and 1 by numbers) | 0 |
| picked by the author | 3 | 1 | 0 |

MEASURED, my own answers for "whole", saved before I opened the record. My hidden checks passed: twins,
blurred, planted light and repeats 4 of 4 each. I took grain for drawing at 1 of 4.

- **I was not quite blind.** The brief had told me that the matter was a mesh. So I looked for one.
- **By lot it proves nothing:** a coin does as well in half of all cases. It shows no harm.
- **The second reader is void.** It failed the repeats, 1 of 4 right, and the call refused it. The brief
  allows one reader, so there is no second count.

## 1. The measure of the net

The author borrowed the hunt's measure and says that it misses about half. I made one that works in
another way (`held.py`): the pattern between neighbouring sites, averaged over 16 px, that NO plane of
the stack holds, less three times the noise, and present in all four quarters of its square.

| Input to mine | Found |
| --- | --- |
| flat field with noise | nothing |
| columns planted at 0.5, 1, 2, 4 % of the light, flat field | 1, 49, 86, 98 % of the squares |
| sharp single planes against the others, and their finest 2 % | at most 2 squares |

| Squares with a net over 1 % of the light | Today | Whole |
| --- | --- | --- |
| `a` | 289 | 95 |
| `b` | 478 | 35 |
| `c` | 277 | 80 |
| beetle | 27 | 21 |
| dragonfly | 10 | 3 |

MEASURED. The largest single piece falls from 37 to 7 squares, 130 to 2, 19 to 7, 10 to 4 and 53 to 1.
So the author's direction holds by a measure that shares no step with his. His figures near zero after
the cure are too kind: mine still finds a little, and on the beetle it finds nets where his finds none.

**How weak a net is missed, and does the eye see it?** I planted a mesh round five real glints of `b`
(`see.py`, `see.png`), and looked at it 4 times enlarged, 2 stops up.

| Planted, % of the local light | Mine finds | The hunt's finds | My eye |
| --- | --- | --- | --- |
| 1 | 0.1 % of the squares | 3.5 % | nothing |
| 2 | 3.5 % | 12 % | only on the flat yellow |
| 4 | 35 % | 37 % | yes |
| 8 | 62 % | 87 % | plain |

MEASURED; the last column is one pair of eyes that knew. Round glints both measures miss nets that the
eye just sees at 2 stops up. So "zero" from either means "no strong net", and crops must be looked at.
My first form was fooled by hard edges of hairs and rims that the last clamp had cut; it is not used.

## 2. The mechanism

The formula is right (DERIVED by me from `PlaneCache::ensure` and the fold). A difference split into
sizes comes back whole only if each plane has one share at all sizes.

My kill test (`kill.py`) is another one than the author's. He stops the splitting. I keep the splitting
and give all sizes of the differences one vote. If the splitting as such made the net, it would stay.
The placebo gives the one vote to the mean only. Squares over 1 %, without the last clamp:

| Place in `b` | Today | One vote for the differences | Placebo | Whole |
| --- | --- | --- | --- | --- |
| 4290,5313 | 1355 | 78 | 595 | 14 |
| 4544,4906 | 725 | 43 | 218 | 14 |
| 4103,4602 | 1838 | 282 | 820 | 12 |

MEASURED. The numpy merge was within 0.3, 0.02 and 2.9 DN of the program there. With the clamp on the
counts are 190, 1, 485, 1; 44, 4, 161, 3; and 79, 3, 617, 5. Three more places, two of them in `a`, lay
too near a cut edge for numpy to follow the program, and prove little. So the net is written by the
votes that differ from size to size. The clamp hides most of it. The placebo leaves a net each time.

**A second cause?** In the few places that keep a part I looked for one. Counting any mesh, whether a
plane holds it or not, `b` goes from 0.496 to 0.186 % of the squares. Sharp single planes hold 0.056 to
0.122 % themselves. So most of what stays comes from the shots, not from the merge. MEASURED for the
shares, ARGUED for the cause. Faint upright lines stay in `b` left of 4441,4602 and right of 3738,4789.

**A thing for the root to know.** Main has a switch that also moves this net,
`STREHL_PYRAMID_ONE_EXPOSURE`. The author did not try the two together. Squares over 1 %:

| | Today | Whole | One exposure | Both |
| --- | --- | --- | --- | --- |
| `a` | 289 | 95 | **727** | 103 |
| `b` | 478 | 35 | 7 | 7 |
| `c` | 277 | 80 | 89 | 66 |

MEASURED (`one.py`; `on` and `untied` give the same counts to 1 square, "both" is `untied`). Alone,
that switch makes the net in `a` more than twice as large. With "whole" beside it that harm is gone. A
recipe that names the one should name both.

## 3. The cure as code

My own release build of f42172b7e. MEASURED unless marked.

- **Off is main.** On all five windows on the card, and on `b`, beetle and dragonfly on the processor,
  my build gives the bytes of main's program. They are the author's hashes too.
- **On, card = processor** on `b` (`612d89b02de2c777`), beetle (`2d390cd3ba9b98f0`) and dragonfly
  (`d33faeb75eff0663`). Also with the haze rule and with one exposure, on `b`.
- **The tests fail with the cure taken out.** Core cure out: 117 pass, 2 fail, and they are the two new
  ones. Card cure out: all five card tests I ran fail, each in its `lift Whole` arm. With the cure in,
  119 and 5 pass.
- **Rule 51, by reading only (ARGUED):** off, one test a plane of a value that is read once. On, nine
  pyramids a plane fewer to build, nothing more on the thread that feeds the card. No time was taken.
- It merges into main without a conflict. Main has had no change to the engine since.

| Beside "whole" | What happens |
| --- | --- |
| the lift off | refused in words |
| a wrong or an empty word | refused in words |
| pit floors, `two-reads` | refused in words |
| one exposure, haze rule, ensemble gate off | runs |
| the glint layer off (`c`, finished) | runs; it acts later, on the finished merge |
| `STREHL_HULL=per-level` | **no effect**: same bytes as without; "whole" is not named |
| a single-shot stack | **no effect, no word** (ARGUED from `site_lift_decision`; not run) |

The author writes that it acts on four-shot stacks only. The program should say it too. A single-shot
stack lifts its green pair in the same way, by sizes. So it may hold the same net, uncured. UNVERIFIED.

## 4. The price

`bench.price` on my own folds, five windows. MEASURED:

- No glint has a top a tenth lower or higher, of 4899. No rim is wider. No drawing is newly lost.
- The light and the colour of the glint tops stay within 0.03 % and 0.0001.
- The black ground moves by 0.00 DN. In the finished `a` and `c` its mean light is the same, 0.00083
  and 0.00076; 0 and 18 px there move by over one code of 255.

**Fine drawing**, by a figure of my own (`fine.py`): likeness to what two neighbouring planes share, in
cells of 16 px. Within 48 px of a glint it goes up in all five windows, by 0.0001 to 0.0028. Farther
off it moves by at most 0.0003. In the glints themselves it falls by 0.0008 in `a` and rises elsewhere.
Cells that fell by over 0.1 / rose by over 0.1: `a` 24 / 48, `b` 17 / 34, `c` 19 / 31, beetle 2 / 1,
dragonfly 3 / 2.

**By eye**, what the author had not looked at. I looked at the cells that fell most and at the largest
moves of light, in `a` (4008,2920; 3736,2568; 3703,2058; 2745,3098), `b` (4104,5268; 4456,4740;
4273,5318) and `c` (2520,2696; 1992,3656; 2154,3780; 2083,3012; 2427,4300):

- The net is weaker or gone. Hairs, rims and scale dots are the same.
- The cells that got less like the sharp plane show no harm that I can see. I did not look at all 122.
- At his three cells of "new dark" I see no dark either.
- In `c` 2154,3780 one px in a glint's core turns red. It is the only new fault that I found.
- The steps, rings and toothed rims beside glints stay. This cure does not touch them.
- Light averaged over 4 px falls more often than it rises, about 6 to 1 in `a`. Those places held net,
  and the clamp cuts a net on one side more than on the other (ARGUED).

In the finished `a` and `c` the net is plain before and gone after (`fin-a.png`, `fin-c.png`). `b`
cannot be finished: it was kept without the numbers of the whole picture. So the worst window has not
been seen finished by anybody.

## 5. The failing tests

MEASURED, both on main dbb84c150 and on the lane:

- **The doc test** `Command::Stack`, `lib.rs` line 345, fails on main too, with the same words.
- **The 25 clippy errors** stand on main: same 25 places, moved only by the lines that were added.
  Without `-D warnings` the whole list, tests included, is the same on both.

I did not run the full suites again, nor `cargo fmt` or `check-defaults.py`.

## 6. The list written by hand

| His row | Was a call there? |
| --- | --- |
| measure of the net, and its places | No. `foreign`, the nearest, is blind to it: 1.796 to 1.797 % |
| a smaller place for `replay` | **Yes:** `replay(Window(folder, place=[x, y, w, h]), filled_by=...)` |
| differences apart, in `replay` and `by_size` | No |
| a plane's light replaced in `replay` | None found |
| arms kept with hashes | No; three lines round `fold` |
| crops beside the shot sharp in the dark | No choice of that kind; `look` and `sheet` lay out |
| likeness near and far from glints | In part: `texture`; not the split by a mask |
| `finish` that cuts by itself | No; `Window(place=...)` and a cut by hand |
| one turn on the card for a test program | **Yes:** `render.held`; I ran the card tests under it |
| the builders' queue | No |

MEASURED for the two "yes" rows: the smaller `replay` is within 0.0001 DN of the program, without the
author's 35 lines. My own by hand: a measure of the net, one vote for all sizes in `replay`, likeness
to two neighbouring planes, crops, the builders' queue. The first two are the calls worth building.

## 7. Before a recipe names it

One whole render of the green scarab with "whole", beside one without. Look at 100 % and 2 stops up:

- the places above: is the net gone, and are only faint upright lines left;
- hairs and scale rims within 50 px of glints;
- glint cores, for single red or dark px as at `c` 2154,3780;
- the ground, pure black, and no new band;
- window `b`'s part of the animal, which has never been seen finished.

## Not verified

- No time, no memory, no whole render, no owner's look.
- No single-shot stack was run.
- Processor against card for `a` and `c`.
- One reader only, who knew the matter. The second is void.

## My own faults

- For a while two tickets of mine stood in the builders' queue, against the rule of one. I stopped my
  own second script and ran one chain.
- My first runs of clippy and of the core tests failed because my checkout lacked files that tests
  read. They were run again with the files there. Only the later runs count.

## Files beside this page

The folds, build folders and noise ranges are deleted; `arms.py` and `held.py` make them again.

`held.py` measure, `kill.py` kill test, `one.py` two switches, `combos.py` refusals, `fine.py` and
`myprice.py` price, `see.py` planted nets, `arms.py` folds, `cardtests.py` card tests, with their
`.txt` where one was kept; `crop-*.png`, `fin-*.png`, `see.png`; `my-answers.json`, `count-mine.txt`,
`count-r2.txt`. Crops: today, whole, single shot; 80 px a side, 6 times enlarged, one display
transform.
