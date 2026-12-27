# Review of `tb-arms`: arms, drawing by size, and the wider price

Independent review of 4e6dffa0b (main 138e9c0be merged in). I wrote none of it. One round. Python
only: no build, no new place of a stack, no whole render, no timing. Program: main 6fb285dc6. The kept
windows were filled by older builds, so every fold is for a look. Windows: scarab-1, -2, -3, the
beetle, the dragonfly. Labels as in `AGENTS.md`. Probes lie beside this page, with their outputs in
`out/`.

## Verdict

**NOT AS IT STANDS.** Two faults bar it. Both are small, and the calls are sound otherwise.

1. **`price` counts nets over 1.25 % of the light. Its page says 1 %**, and the share that it says it
   finds of a planted net is taken at 1 %. A name is used twice in `price.py`. No test sees it.
2. **The page of a switch says of all switches of the merge "arms(w, {...}) shows it at a kept
   place".** That is untrue of 59 of 78. The refusal then blames the age of the program, and it is the
   newest.

Cure 1 is one line, with a test and new figures for the page. Cure 2 is one sentence in each of two
places. With both, and a look at them by somebody else, it may merge. It needs no second whole review.

## 1. The pages against the code

Untrue sentences, worst first. MEASURED unless marked.

| Where | The sentence | What is so |
| --- | --- | --- |
| `price.py` 616 | a net counts "over 1 % of the light" | 1.25 %. Line 15 imports `OVER` = 1 from `nets.py`, line 20 sets `OVER` = 1.25, line 319 uses that. Scarab-1: 553 squares told, 725 are over 1 % |
| `price.py` 510 | "Of one of 4 % ..., 37% is found" | Found at 1 %. At the threshold of the count it is 30 % |
| `price.py` 630 | "under 1 % of a net of 2 %, 45 % of one of 4 % and two thirds of one of 8 %" | Mixed from two settings. The call gives 1.6, 37 and 72 % on that window; the 1 and 67 % of the record are of three noises |
| `help.py` 315 | "It acts in the merge: arms(w, {...}) shows it at a kept place" | The program takes 15 of 78 such switches by themselves and 4 more beside another. It refuses 59, such as `STREHL_HOT_SITES` |
| `arms.py` 178 | "this program does not take it here: it may be older than this source" | Said of all 59 with the newest program |
| `arms.py` 278 | "one refusal names all that is wrong" | One fault for each set. Of two unknown switches in one set the second is not named |
| `arms.py` 176 | "add finished=True, if finish takes it" | Said also to who has `finished=True` already |
| `sheet.py` 357 | "A word for a column reads every plane once" | `'sharp'` reads them twice; `'sharp in the dark'` once |
| `price.py` 623 | "once less if drawing(w, ...) was asked before" | Only after its map. After `drawing` by sizes, as in the example of `arms`, nothing is saved: 3.7 readings either way, 2.7 after the map |
| `price.py` 136 | "`left`, the places after" | Only cells with 12 squares or more. With fewer the count is told and no place |
| `arms.py` 277 | "An arm that parts nowhere is named: its switch did nothing" | Green alone is asked. One that moves red or blue alone would be named so. VERIFIED in the code; no such switch is known |

Not untrue, but it misleads:

- `arms` with `'without': 'soup'` answers "window ended with 2; ...log.txt says:" and names a log that
  is gone. `fold` gives the six words that it takes.
- One exposure without a camera is refused with "as in --camera ILCE-7CR:100". The call has `camera=`.
- `finish(without='restoration', measured=file)`: the words of the picture no longer say that its
  numbers were handed in. With `measured=` alone they do.
- `.kept` of `drawing` holds figures of a size that is withheld. Its help does not say so.
- The pages of `STREHL_SITE_LIFT_DETAIL` and `STREHL_PYRAMID_PITS` do not say that they exclude each
  other.

In the record: "One noise ... finds more, and that is what the call takes: 914, 45" is untrue of the
call, for the same reason as row 1. Those are the counts over 1 % up to the cut edge.

All else that I held against the code is true: the rest of `arms`, `drawing`, `render`, `switches`,
`sheet` and `finish`, but for what stands above.

## 2. `arms`

MEASURED on kept windows (`refuse.py`, `refuse2.py`, `keep.py`, `done.py`).

- **Refused in words, before a merge, a turn or a file:** an unknown switch with the nearest name, a
  wrong, an empty and a capital value, `SITE_LIFT_DETAIL=whole` with the pit floors, the lift off with
  `whole`, the floors without the haze rule, a switch before and one after the merge, a plane that is
  not there, a missing `filled_by`. One bad set of three stops all three, as the page says.
- **Kept and used again:** seven arms were made. Asked again, none was made, no lock was taken, and
  the bytes were the same. The kept record names program, window, place, turn, recipe, planes and all
  else.
- **Not used again** for another value of a switch, for the program of 016109183, for the processor.
  Without `camera=`, or with a default said aloud, it makes a new one too, with the same light.
- **As `fold`:** the light of two arms equals `fold` to the bit. Finished arms equal `finish` to the
  bit, with the restoration off as well. Card and processor agree to the bit on scarab-1.
- **The lock:** each arm took a ticket and one slot by itself. Inside `render.held` it took no second.

## 3. `drawing`

**My own form** (`mine.py`, `mine2.py`): scipy's blur, light not bent, cells of 48 px off the grid,
the pair chosen on another band. Middle cell; finest, fine, middle, judge's:

| Merge | Mine | The call |
| --- | --- | --- |
| beetle, today | 1.02 .98 .95 .96 | 1.03 .98 .95 .97 |
| dragonfly, one exposure | .92 .94 .96 .95 | .94 .95 .97 .96 |
| scarab-3, today, no clipped light | .88 .92 .95 .93 | .91 .93 .96 .94 |
| scarab-3, one exposure, the same | .89 .92 .95 .93 | .92 .94 .96 .94 |
| scarab-3, today, clipped light | .07 .14 .31 .20 | .15 .26 .48 .34 |
| scarab-3, one exposure, the same | .72 .80 .86 .83 | .78 .87 .92 .89 |

They agree within .03 where no light is clipped. In clipped cells mine reads lower, for unbent light
weighs the glint's core more. The order and the size of the gain are the same. The first review had
.21 and .85 there for waves of 4.5 to 6.2 px; the call has .26 and .87.

**His headline figures** (a) came out again from his own script, to the last digit, on all five
windows. That shows that they repeat, no more.

**The five controls** (`fail.py`, `fail2.py`). Each was made to fail by an input, not by a broken
measure:

| Control | Input | Said |
| --- | --- | --- |
| flat grain | faint coarse drawing in much noise | "flat grain reads 0.61 and not 0" |
| known blur | waves of 60 px alone | "the blurred shots read 0.99, no less than the sharp" |
| grain added | as the first | "grain that was added reads as 1.61" |
| drawn 1.1 times | waves of 90 px alone | "... as strongly read 1.05" |
| the shots' own grain | coarse waves, noise 1 | "... their mean reads 4.32" |
| too few cells | 16 cells of drawing | "only 16 cells hold drawing that counts" |

Each time the figure was withheld, at the middle cell and all together, and the sentence was right.

**Clipped cells** are told apart. The controls run on all cells together and not for each group. I ran
flat, mean and blur for each group on three windows: all passed, the mean at 1.07 at most.

**The warning** speaks on the beetle (the pairs beside share .78) and is silent on scarab-2, scarab-3
and the dragonfly (.94, .94, .96). That is right, and fits what the first review found of its
reference.

## 4. `price`

**Each row was given its own fault** (`plant.py`, scarab-1). The row moved, and it named the place:
ground up by 0.15 DN; a veil; a hole; a glint at 0.8; a glint too red; a halo; grain of half a shot in
dark cells; a mesh; a blur. The same merge again gave "nothing over a line". MEASURED.

**The net** (`net.py`, `net2.py`):

| Input | Squares over 1 % |
| --- | --- |
| flat, bare and with noise | 0 |
| eight single shots, each against all others | 0 each |
| one shot drawn twice as strongly in its finest size | 11 |
| today's merge | 914 up to the cut edge, 725 where it is judged |
| `whole` | 45 and 15 |
| scarab-3: today, `whole`, where it is judged | 424 and 70; the call tells 289 and 42 |

So real fine texture is not called a net. One limit is not on the page: a merge that is drawn more
strongly has more net. With its finest size drawn 1.3 times as strongly today reads 1954. Do not count
nets in light that somebody sharpened.

Of 1, 2, 4 and 8 % planted the call finds .6, 1.6, 37 and 72 % at 1 %, and .4, .8, 30 and 69 % at 1.25
%.

## 5. The tests

38 lines were changed in a copy of the tree (`kill.py`). Four do not count: the first is the cure of
fault 1, one was on the author's list, two change nothing that a test could see. **Of the other 34 the
plain tests see 11 and miss 23.** One of the 23 is seen with the program (`eng.py`). MEASURED. The
misses that matter:

- `drawing`: the figures of the groups and those with rims are not withheld; cells near a cut edge
  count; cells under the noise count; cells whose two shots are unlike count; the check of the
  exposure of a master.
- `price`: the threshold of the net (1 or 1.25 %); nets near a cut edge; grain in lit cells; the
  finest detail in cells that are unsure or under the noise; places near a cut edge.
- `arms`: the window, `on=`, `without` and the file of `measured=` in the key; the warning of another
  build when an arm was kept.
- The page of a switch: "Not cleared" and what is owed.

So "61 taken out, each seen" is true of those 61, and says less than it seems. This does not bar.

## 6. The newcomer

One fresh agent, on scarab-2, with the pages alone and nothing beside the task. **It passed.** It used
`arms`, `drawing`, `price` and `sheet`. It found that the pair of switches is refused and split it,
that one exposure gains in glints (.20 to .79) and not on skin, that `whole` takes the net, and that
nobody can say that none is left. Its sheet shows the net, and it is right. Unasked, it named fault 2:
it read the page of `STREHL_HOT_SITES`, asked for it, was refused, and wrote "It does not". It also
missed the places of a small net.

## 7. Finding the calls

My twelve queries (`words.py`): **10 of 12** lead to the call. "Does the new flag change anything
here" does not name `arms`, and "is the picture softer than the frames it was made from" does not name
`drawing`. The name of a switch gives its page only when it stands alone and in capitals.

`shelf.py --check` fails, with the line that mends it, when one word of the engine's list or one
switch differs. It is quiet, with exit 0, in a checkout without `crates`. MEASURED in a copy.

## 8. The rest

MEASURED. First screen 45 lines, 43 with the program named. `test-help.py Pages` passes. All 14 sets
and the lane's own (52 tests) pass; so do the checks of shelf, studies and finishes. The lane's test
with the program passes. The check of the design passes once `experiments/agent-develop-2026-12-24`
and `experiments/agent-toolbox-5` are in the checkout. `AGENTS.md`, `docs`, `shelf` and `crates` are
untouched.

## What is left

- **Bars:** faults 1 and 2.
- **Asked for, no bar:** the other untrue sentences, and tests for the misses of part 5.
- **Not verified:** the author's folds of the glint net are gone, so his table (b) was not made again
  whole. My own folds of that window give its rows for glints, rims, ground, new light, new dark and
  lost drawing. No eye and no blind read judged an arm. No time was taken.

# The look at the cures

Head b623b9109, against 4e6dffa0b. The two bars, the changed sentences, a sample of the removals and
the two new things. Nothing else was read again. Python only, no new place of a stack.

**Verdict: MAY MERGE.** Both bars are cured, and each cure is held by a test. Four sentences and one
test are asked for; none of them bars.

## The two bars

| | The cure taken out | An input of mine |
| --- | --- | --- |
| 1. The net is counted over 1 % | The count put back to 1.25 %: `test_a_net_is_counted_from_the_same_share...` fails. Put back: passes | The shipped call on the wide places: scarab-1 725 to 15, scarab-3 424 to 70. Those are the author's figures, and mine of round one |
| 2. Pages and refusals follow the engine's lists | Page, refusal and both lists changed one at a time: four of four fail. Put back: pass | Every switch of the register asked of the newest program at two kept windows, in both forms |

MEASURED for bar 2 (`stages.py`): the program takes no switch that the lists lack. The four that it
turned away of those on the lists want a camera's name or a second switch beside them, and it says so.
"Older" was said of none, where round one had it of 59. A program that does lack
`STREHL_SITE_LIFT_DETAIL` is told as "may be older", which is right (`older.py`). The sentences about
which switches do not go together are true (`beside.py`).

## The removals

31 changes in a copy (`cures.py`). The first changes nothing, five are the bars above, two are the
breadth rule below. The other 23 are removals of round one, **17 of them among the 23 that were
missed. The tests see 23 of 23.**

## The breadth rule of the net

`price` counts every square and names a place only where 12 squares stand two by two. It was made to
fail both ways, with the shipped code on two real places (`breadth.py`, `breadth2.py`, `line.py`).

**It hides the place of a real net.** A strip of mesh 4 px wide, of 16 or 30 % of the light, counts
102 to 147 squares in 5 to 8 cells, and no place is named. So does one 8 px wide of 8 %: 89 to 116
squares. From 10 px and 8 % on, upright strips are named. In today's merge three cells of scarab-1 and
two of scarab-3 with 12 squares or more are not named. In one of those, 25 squares, the stripes are
plain to the eye. Its neighbour, 40 px off, is named.

**It names a hard edge that is no mesh.** 312 bars, squares, discs and rings with hard edges were laid
in. 49 got a name, 43 of them bars. One of 5 px, at .1 of the light, counts 227
squares and is named three times. A dark hole of 60 or 80 px is never named. So "a few squares, in one
line" is true of a large hole and not of a thin bar.

**It is sound enough to merge**, for the count is never touched: line and table still tell a thin net.
But where a count comes with no place, nothing says why. And no test holds that a real mesh is named:
with the rule so strict that it names nothing, 9 by 9, the sets of `arms` and `gaps` both pass.

## The 59 other merge switches

The page and the refusal say that `window(stack, switches={...})` "fills a new one under it". **These
words go further than what was shown, and for 24 of the 59 the source says otherwise.** DERIVED from
the source; no window was filled.

- `STREHL_FUSION` and its three helpers, `STREHL_TEMPORAL_ENERGY` and `STREHL_MERGE=estimator`: the
  engine refuses to keep a window under them. For the first it does so after it began on the stack.
- 15 switches of the estimator: a window is only kept by the other merge, which does not read them.
  The window would be filled and show nothing.
- `STREHL_WEIGHT_MATH`: the fill obeys it, and each later fold of that window drops it.
- Two of a build of several stacks: that is another command.

Four more work only in a build of their own, which the register says. The rest act on the frames
before they are kept, and nothing in the source speaks against the page. `render.fold` as the second
way holds. It costs a wasted fill, not a wrong picture, so it does not bar.

## The sentences

| Sentence | Against the code |
| --- | --- |
| Shares of a planted net: 1 to 4 %, some 40, some 75 | True: my .6 to 1.6, 37 and 41, 72 and 76. "1 to 4 %" is wider than my two places gave |
| 725 became 1,346 with the finest size 1.3 times as strong | Holds: 1,377 with the finest detail as `price` cuts it (`louder.py`) |
| `price` reads four times, once less after the map, nothing less after the table | True: 3.68, 2.68, 3.68 |
| `'sharp'` reads twice, `'sharp in the dark'` once | True: 2.01, 1.01 |
| `.kept` of a withheld size says nothing; `.left`; every switch and every value in one refusal; 19 of the merge | True. A set with three faults named all three |
| Queries | 12 of 12 of mine, and a switch in small letters, without its head or inside a sentence. Of six fresh wordings four lead there; "did toggling the option do something" and "is this switch without effect here" do not |

## The rest

- `scripts/test-help.py` and `scripts/test-shelf.py` did not change in this round. Against main they
  only add: one list goes on where it ended, and one test is new.
- `crates` and `third-party` do not differ from main. `AGENTS.md` is untouched.
- First screen: 45 lines.
- The lane's set passes, 73 tests, and its test with the program. So do the other 14 sets, `Pages`, and
  the checks of shelf, studies, finishes and design. MEASURED (`pysets.sh`).

## What is left

- **Asked for, no bar.** On the page of `price`: that no place is named for a thin line of squares, so
  a count without a place can be a thin net; and that a thin bar with hard edges can be named. On the
  page of a switch and in the refusal: that a window cannot be filled under fusion, and that the
  estimator's switches show nothing in one. A test that a mesh with breadth is named.
- **Not verified:** no window was filled under any of the 59. No eye but mine looked at the net.

# The last look

Head c4f89c143, against b623b9109: the naming rule of the net and the 24 switches. Python only; one
merge of a kept window was made on each of two places, no window was filled.

**Verdict: MAY MERGE.** Three things stay open, and none bars.

**A figure of mine was wrong.** The section above said that 25 of 312 hard shapes were named, all of
them bars. I had read the list before the probe had ended. It is 49 of 312, and six of the 49 are
squares, discs and rings made eight times as bright. The section is mended.

**The rule** (`last.py`). The merge with the net cured is the ground, as last time.

| Laid in | Scarab-1 | Scarab-3 |
| --- | --- | --- |
| Mesh, strips of last time, 4 to 10 px, with 12 squares in a cell: named | 10 of 10 | 10 of 10 |
| New: an arc, a lying strip, a mesh in red alone: named | 6 of 6 | 6 of 6 |
| The 312 hard shapes of last time: named, wrongly | 9 (49 by the first rule) | 12 |
| New hard shapes, twin bars, combs, zigzags, crosses: named, wrongly | 21 of 72 | 21 of 72 |

- The strip 4 px wide of 16 and of 30 % is named now. At 8 % it still counts nothing.
- The hard shapes of last time that are still named were all made four times as bright or more. The page
  says so.
- **The new ones are named far more often, dark ones too:** two bars of 3 px side by side, and a comb of
  3 px on and 3 px off. The page's "2 in 100" is of single shapes.
- In today's own merge of scarab-1 all 17 cells with 12 squares are a mesh by the rule now, the one with
  stripes plain to the eye too. The list names eight at most, and no two side by side.
- **The count is untouched.** Over all inputs of two runs it is the plain count of squares over 1 %.

**Taken out** in a copy (`lastcut.sh`): every square names; nothing names; the rule cuts the count too;
one pair of pixels is enough; the planes' own mesh stays in; one of the 24 gone; the page without the
24. Seven of seven fail.

**What the page says of the rest.** The hard shapes still named: yes, in plain words, with their share
and what they are. The meshes still missed: yes in words, "or a net too weak to be told from one", and
without a figure.

**The 24.** 20 were held against the source here, across the four kinds. `STREHL_FUSION`, its three
helpers and `STREHL_TEMPORAL_ENERGY`: the engine refuses to keep a window. `STREHL_MERGE`: a stated
`--merge` wins. 11 of the 15 of the estimator: they are read in its own pass. `STREHL_WEIGHT_MATH`: no
fold of a window takes it. The two of lighting: only the session command reads them. Not followed to
the caller: `EDGE_CONF`, `EDGE_FEATHER`, `ROBUST_ELECTION`, `SOFT_GATE`. No sentence on the pages was
found untrue. One is a little wide: `STREHL_WINDOW_RADIUS` is also read by the map of focus evidence,
which changes no picture. The recipe that asks for the estimator was not run here.

**The rest.** `crates` and `third-party` do not differ from main, `AGENTS.md` is untouched, the first
screen has 45 lines. The sets `arms` (78), `gaps` (75), `finish` and `Pages` pass. MEASURED.

**Open:** a word on the page of `price` that fine hard lines side by side are taken for a net; the
figure of the meshes that are missed; no window was filled under any of the 59.
