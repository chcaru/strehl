# Arms, drawing and price

Lane `tb-arms`, ledger row `agent-toolbox-arms-2026-12-27`. Labels: MEASURED, VERIFIED (read in the
code), DERIVED, ARGUED, UNVERIFIED. Python only: no code of the engine is changed. An independent reader
looked at 4e6dffa0b and found two bars; what was done is under [After the review](#after-the-review).

## What was wanting

Two picture lanes, [the scarab's fine drawing](../../quality-fixes-2026-12-18/qf-scarabfine.md) and
[the glint net](../../quality-fixes-2026-12-18/qf-glintnet.md), wrote some 900 lines by hand. The same
three things led both lists: one place under many sets of switches, how strongly a picture draws
against its own shots, and what an arm costs. Some of it the bench had already, and they missed it.

## What there is now

| Call | One line of use |
| --- | --- |
| `arms` | `a = arms(w, {'today': {}, 'one exposure': {'STREHL_PYRAMID_ONE_EXPOSURE': 'untied'}})` |
| `drawing`, by size | `print(drawing(w, a))`; `glints=False` leaves the glints out |
| `price`, a table | `print(price(w, a['today'], a))` |
| `sheet`, the sharp shot | `sheet(file, {'one shot': 'sharp', **a}, rows, w=w)`; or `'sharp in the dark'` |
| `finish`, unsharpened | `finish(w, without='restoration')`, and the same word in a set of `arms` |

No second `price` was built, and no second way to leave planes out. A set of `arms` takes `planes=` and
`without=` as `fold` does. `python scripts/bench render` is a new page, for `render.fold`.

## (a) The headline figures again

    python strength.py <store of kept windows> <folder of whole renders>

At the middle cell, with the rims that the lane counted; the difference to the lane in brackets.

| Window | finest | fine | middle | judge's |
| --- | --- | --- | --- | --- |
| scarab 1 | .868 (-.002) | .923 (+.003) | .945 (+.005) | .934 (+.004) |
| scarab 2 | .847 (+.007) | .921 (+.011) | .955 (+.005) | .938 (+.008) |
| scarab 3 | .857 (+.007) | .924 (+.004) | .961 (+.001) | .940 (+.010) |
| beetle | 1.211 (+.001) | 1.111 (+.001) | 1.052 (+.002) | 1.087 (-.003) |
| dragonfly | 1.050 (.000) | 1.047 (-.003) | 1.036 (-.004) | 1.043 (+.003) |

MEASURED. None is off by 0.02. What there is comes from the colours: the call leads a master back to
the camera's green by the render's own numbers, and the lane used a fit whose green is 1.6 to 1.8 % low.

The call goes on without the rims of blurred light. The finest figure is then .882, .857 and .874 on the
scarab and 1.214 on the beetle.

**What the sizes weigh.** They are blurs, not waves. MEASURED on a pure wave, the filters weigh most at
2.0, 5.2, 10.5 and 6.9 px. On these windows half of the weight lay over 4.3, 7.4, 12.6 and 8.9 px. The
table prints it for each place. So "a wave of about 10 px" was one of 6.9.

**The two shots.** The weaker draws .99, .95 and .99 of the stronger (scarab, beetle, dragonfly). The
pairs beside them share .93, .78 and .96 of what they share. For the beetle the call warns: its focus
steps are coarse, so 1.09 may flatter the picture. Do not set it against the scarab's .93.

**Clipped light.** Cells with and without it are told apart. In scarab 3 the finest figure is .81 with
and .96 without.

## (b) The price table again

    python price.py <store of kept windows> <folder of the lane's folds>

| | The lane | The call |
| --- | --- | --- |
| glints; tops lower, higher; wider rims | 290; 0, 0; 0, 0 | the same |
| newly lost; ground; new light, new dark | 0; 0.00; 0, 0 | the same |
| finest detail beside white | .850 to .855 in 1668 cells, 24 worse, 66 better | .853 to .857 in 1681, 24, 65 |
| further off | .946 to .946 in 515, 1 and 1 | .946 to .946 in 501, 1 and 1 |

MEASURED. The largest difference is .003. The lane took 15360 for the sensor's white; it is 14848 above
black, so 13 more cells lie beside it. The table itself leaves out what is within 500 px of a cut edge.

The cure needs a switch that the program did not have when this was run. So the lane's own two folds are
read.

## (c) Each check, and what makes it fail

`scripts/test-bench-arms.py`, on made pictures. Without the calls every test fails. 61 checks were
taken out, one at a time, and a test failed for each. MEASURED. I chose those 61, so the count says less
than it seems: of 34 that the reviewer chose, the tests of that day missed 23.

It asks for these, among others: drawing too coarse, so that the known blur does not show; drawing under
the noise; too few cells; a measure that takes grain for drawing; one that bends strength; an array of
another size; a developed picture; a kept arm whose file was changed; an arm that did nothing.

**Before anything is merged** `arms` looks at every set and gives one refusal for all. It asks the
program itself: with `--out` naming a file that stands, the program checks all but that, reads no
plane and takes no turn on the card. MEASURED: under a second. Five refusals come from the program
only after it has read, two of them as a crash. Those are written into the call (`_together`), as seen
on the made stack.

The real pair that the root named, `STREHL_SITE_LIFT_DETAIL=whole` beside the pit floors, is refused in
the program's own words before anything runs. MEASURED with the program built from main 6fb285dc6, on
the made stack and on a kept window. So are the lift off, a wrong word and an empty one.

## The net

The glint net's review asked for it: `price` has a row for a mesh of one pixel on and one off that no
plane holds. It is the reviewer's own measure (`reviews/qf-glintnet/held.py`), rewritten. MEASURED, on
his window `b`, with his three noises: 478 squares today and 35 after the cure, his figures to the
square.

One noise in place of three finds more, and that is what the call takes. MEASURED on the whole of two
kept windows, over 1 % of the light, where the call judges:

| | scarab 1 | scarab 3 |
| --- | --- | --- |
| squares today, after the cure | 725, 15 | 424, 70 |
| found of a net of 1 % put in at some 20 glints | .6 % | .1 % |
| of 2 % | 1.6 % | 1.4 % |
| of 4 %; three noises find 33 | 37 % | 41 % |
| of 8 % | 71 % | 76 % |

Within 500 px of a cut edge there are more, 914 and 45 in all on scarab 1. At the smaller places that
the two windows were kept for, 47 % of a net of 4 % is found. An eye sees 4 %. So the call puts such a
net in at each asking, says how much it found, and tells no figure where that is under a tenth.

Squares in single planes, each against all others, on three planes: 0, 1 and 2.

**Sharpening raises the count.** With its finest size drawn 1.3 times as strongly, scarab 1 reads 1,346
today and not 725. The page says so.

**A hard edge is no mesh.** At 1 % a hole laid in with a hard edge counts some 15 squares, all in one
line beside that edge. `test-bench-gaps.py` caught it. They stay in the count, and the page says so,
but no place is named for them. The first rule for that asked for squares with breadth, two by two, and
was wrong both ways: see "The last round".

## (d) A newcomer

One agent that had never seen the bench got the pages, a task of five questions and no word on how the
calls work. The task and what must come out were written first: the green scarab, a square of 800 px,
and four proposed changes, of which one was in force already (A), one was a switch that its program
lacked (C), and one was good (`STREHL_PYRAMID_ONE_EXPOSURE=untied`, D). The file with the answers lay
beside the task by my mistake. The agent named it, unasked, and said that it did not open it.

**It passed**, MEASURED against the figures written before. It used `arms`, `drawing`, `price` and
`sheet`, and no loop or measure of its own for what they give. It found that:

- the weakness is in cells with clipped light: .13 there in the finest size, .87 elsewhere;
- D lifts those to .77, brings back 93 of 174 lost cells and loses 1. It tints 19 glints;
- A changes nothing; the merge of some 40 planes loses all that is sharp outside them;
- no eye, no blind read and no finished picture stood behind this.

What it wrote by hand, or was misled by, and what was done:

| | Now |
| --- | --- |
| C was refused as "acts before the merge", which is false | It says that the program may be older than the source |
| One refusal stopped every other arm | On purpose. The refusal says: take it out, and the others run |
| Tops were held against today only; it compared them with the shot itself | A row of the table |
| A "worst tinted glint" of D is nearer to the shot in form | The page says: of colour alone, look at it |
| The full name of a switch did not find the switch | It has a page of its own |
| B's loss split by the plane that is sharp | Not built: `.planes` and `.kept` of `drawing` have it |
| Figures at the middle cell and all together took several readings | Not mended |

## (e) and (f) Pages and tests

MEASURED, in this worktree, on the last code. The first screen has 45 lines without the program named
and 43 with it. `test-help.py Pages` passes, with 14 queries of this lane added. All 14 test sets of
the sprint pass, and this lane's own, 73 tests; so do the checks of the shelf, the studies and the
finishes. The check of the design passes once two more folders are in this sparse checkout. The
examples of `arms`, `price`, `drawing`, `sheet` and `finish` were run with the program. Lines of a
page have at most 104 characters, but for three lines of code.

## (g) Why the calls were not found

MEASURED, by typing what a picture lane would type, on main as it was:

- **"Arm" was no word of the bench.** "What does an arm cost" and "price of the arm" gave "Nothing here
  fits". Every lane calls its variants arms.
- **The first screen gave bare names.** `price`, `drawing`, `judge`, `sheet` and `noise_in` stood in one
  line under "More pages", without a word of what they do. Who does not know the name does not ask.
- `fold(planes=)`, `sheet(w=)` and `noise_in` were found by most plain words. Their lane did not search
  for them. So the screen has to say it.
- "Render a whole stack with a switch" named `finish` and `fold`, and no page told of `render.fold`.
- `render.held` was found under "card", in a page whose title did not name it. `replay` did not say that
  a smaller place is a window like any other.

23 of 38 such lines led to the call on main; now all 38 do, and a test holds them. The first screen says
in a few words what each weighing call is for.

**A thing from a third lane.** It added a switch to the engine and did not learn that the shelf keeps
a copy of the list, so six tests failed on main. `shelf.py --check` had said that the shelf is sound.
Now it compares the two, and there is a page: `python scripts/bench switches`. The best place for one
more line is the head of `crates/strehl-cli/src/switches.toml`, where such a lane begins; this lane
changes nothing under `crates`.

**What was there already:** `price` (55 lines of the scarab's lane), `fold(planes=)` (40), `sheet(w=)`
(40), a smaller window for `replay` (35), `render.held` (10). `noise_in` only in part: it takes a
merge that `replay` made and refuses all others (VERIFIED). It could not have read that lane's arms.
`price` now tells grain in plain dark cells of any merge.

**What the calls now replace:** strength by size (185), glints left out (65), the runner of arms (120
and 25), the restoration off (5), likeness near and far from glints (25), the net and its places (55),
crops beside the shot sharp in the dark (20).

**What they do not replace:** the restoration's gain and other kernels, shifts between planes, the
better of two arms by cell, differences apart in `replay` and `by_size`, one plane's light replaced in
`replay`, a finish that cuts by itself, and the builders' queue.

## After the review

**The two bars.** Each test failed on the code that was reviewed, and passes now. MEASURED.

| | Cure | Test |
| --- | --- | --- |
| `price` counted nets over 1.25 % of the light, and its page says 1 % | A second `OVER` in the file hid the one that was brought in. The count now asks `nets.OVER` | `test_a_net_is_counted_from_the_same_share_...`: a weak mesh with squares between the two |
| A switch's page said of every merge switch that `arms` shows it; the refusal called 59 of them "older" | The bench holds the three lists of the engine's source: 19 that a window is folded under, 17 that `finish` takes, 5 with `alone=True`. Page and refusal go by them. "Older" is said only of a switch of those lists that the program lacks | Three: every page of the register; seven refusals; the lists against the source in `crates` and against the program |

**The sentences.** "Code" means that the code now does what the page said.

| Sentence | Chosen |
| --- | --- |
| How much of a net of 2, 4 and 8 % is found | Page: 1 to 4, some 40 and some 75 % |
| Sharpened light has more net | Page |
| "Once less" after `drawing` | Page: after its map; its table by sizes saves nothing |
| `.left` | Page: only cells with 12 squares or more |
| "One refusal names all that is wrong" | Code: every switch and every value of a set. Page: what else the program refuses, such as two switches together, it names once those are mended |
| An arm that did nothing | Code: all three colours are asked |
| "Add finished=True" to who has it | Code |
| A wrong `without`; `--camera` in the program's words | Code: the parts are named; it says `camera=` |
| `sheet`: a word reads every plane once | Page: `'sharp'` twice, `'sharp in the dark'` once |
| `finish(without=, measured=)` did not name the numbers | Code |
| `.kept` of `drawing` holds withheld sizes | Page |
| Two switches that refuse each other | Page of each says so |

**The 23.** Each has a test now. In the reviewer's list no test saw 25 lines, the cure of the first bar
aside; he counts 23, for two change nothing that a test could see. All 25 are seen now by the tests
that need no program, as are 12 more, the bars and the sentences: 37 of 37, MEASURED. None was
left. All but the bars and the sentences were sound code without a test, so those tests passed at
once, and only the taking out shows that they bite.

**The two queries** lead to `arms` and to `drawing`. The name of a switch gives its page in small
letters, without `STREHL_`, and inside a sentence; what else the sentence asks is searched below it.

## The last round

A reader looked at the cures and found three things that were no bars. All three are mended.

**1. Which place is named for a net.** A strip of real mesh 4 px wide counted a hundred squares and was
not named, and a hard bar 5 px wide without a mesh was. The rule now asks for the mesh itself: four
pairs of pixels in a row that all go one on, one off, the same way, and their neighbours with them.
What no plane has of that must be over half of what the square has too much. Beside a hard edge one
pair parts, or two. MEASURED with the reader's shapes, at three spots of each of five kept windows. The
constants were chosen on scarab 1 and scarab 3 and then left alone:

| Laid in | | before | now |
| --- | --- | --- | --- |
| Hard bars, squares, discs and rings, no mesh: named, wrongly | scarabs 1 and 3 | 261 of 1,872 | 36 |
| | scarab 2, beetle, dragonfly | 424 of 2,808 | 64 |
| Strips and rings of mesh with 12 squares in a cell: not named, wrongly | scarabs 1 and 3 | 55 of 313 | 5 |
| | scarab 2, beetle, dragonfly | 76 of 490 | 8 |

Of the merges themselves, cells with 12 squares or more: today's on scarab 1 has 17, of which 14 were
named and 17 are now. After the cure of the net none is named on any of the five. What is still named
wrongly is mostly a bar made four times as bright or more. What is still missed is mostly columns 6 px
wide of 8 % of the light. The page says the first; both are open. The tests that failed first:
`test_a_mesh_is_named_however_thin_it_is` and `test_a_hard_edge_without_a_mesh_is_not_named`. New
beside them, and it passed at once: `test_a_broad_mesh_is_named_where_it_is_...`.

**2. The 59 other switches of the merge.** "Fills a new one under it" was untrue for most of 24. The
bench holds them now, each with its kind, and the page of the switch, the refusal of `arms` and that of
`fold` say the same words:

| Kind | Switches | What is said |
| --- | --- | --- |
| Refused | `STREHL_FUSION` and its three helpers, `STREHL_TEMPORAL_ENERGY` | The engine keeps no window under it; a whole render shows it |
| The other merge | `STREHL_MERGE` and the 15 of the estimator | A window and `render.fold` by hand ask for the pyramid; a recipe can ask for the estimator |
| Dropped | `STREHL_WEIGHT_MATH` | A new window's `.whole` is merged so; every fold of it drops the switch |
| Another command | two `STREHL_LIGHTING_...` | It is of `strehl session stack` |

A test holds each kind against the engine's source, and failed first. VERIFIED: the program takes a
recipe that names the estimator, and one with fusion (`--recipe-check`, which stops before it merges).
The rest is DERIVED from the source.

**3. No window was filled under any of the 59.** For the other 35 the page still says that a new window
shows them. Nothing in the source speaks against it. UNVERIFIED.

The new checks were taken out one at a time, 17 of them, and a test failed each time. MEASURED. This
lane's set has 78 tests now. Nobody but me has looked at this round.

## What they cannot do

- Say which arm is better. `drawing` says how strongly, not how well: any sharpening reads as more.
- See what the placing of the planes took: the shots have lost that too.
- `price` reads the merge. Of what the glint layer or the restoration did it says only that the merges
  are the same, and names the calls that see it.
- Tell grain in lit skin, or a weak net. Tell each hard edge from a net: 2 in 100 are still named.
- Show a switch that acts before the merge: that needs a new window.

## Not verified

- No arm was judged by an eye or by a blind read here. No whole render was made.
- `on='processor'` in `arms` was not run on a real window.
- The refusals of `_together` were seen on the made stack only.
- What was mended after the review was seen by no newcomer, and by nobody but me.
- No window was filled under any of the 59 merge switches that no kept window is folded under. That a
  new window shows the 35 which are not listed as exceptions is UNVERIFIED; so is that a whole render
  shows the others.
- What the arms cost in time or memory: nothing was timed.
- That 1.09 on the beetle comes from its coarse steps is ARGUED, not measured.
