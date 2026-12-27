# The net of 2 px beside glints (`qf-glintnet`)

**Status: reviewed, MAY MERGE** as a switch that is off by default and UNTIMED
([the review](reviews/qf-glintnet.md), of f42172b7e). It is no default and no control. A recipe may name
it only after a whole render has been looked at. Figures marked *review* are the reviewer's; all others
are author-run. What the review corrected, mended in place below:

- "Zero" or "about zero" means only "no strong net". Weak nets that an eye can see are missed (1, 5).
- Not every net goes: the reviewer's measure still finds some in all five windows (5).
- What writes the net is the votes that differ from size to size, not the splitting as such (3).
- Most of what stays seems to come from the shots, not from the merge (5).
- One new fault: one px in a glint's core turns red, `c` 2154,3780 (6).
- With `STREHL_HULL=per-level` and on single-shot stacks the switch silently does nothing. Open (4).
- `STREHL_PYRAMID_ONE_EXPOSURE` alone makes the net worse in `a`; a recipe should name both (5).
- The failing doc test and the 25 clippy errors stand on main too (4).
- The blind read is done: no harm seen, and by lot no proof of a gain (7).
- Two rows of the list written by hand had a call already (9).

## In short

Beside bright glints of the green scarab the merge wrote a mesh, one pixel on and one off, 20 to 40 px
across. The cause is one step of the site lift. It splits what tells a colour's four sites apart into
sizes, and lets each size come from other planes. Beside a glint those sizes are large and cancel only
within their own plane. Mixed, they do not cancel, and what is left is an offset between neighbouring
sites. `STREHL_SITE_LIFT_DETAIL=whole` merges each plane's difference in one piece. The strong nets go,
and weak ones may stay. The bench finds no change in glint tops, rims, black ground or drawing. One px
in one glint's core turned red (*review*).

## 1. The measure

It is the second hunt's (`qf-hunt2/verify/net.py`), unchanged: 2 codes each way at 2 stops up, in the
same phase in two boxes 12 px apart, less what chance gives. Below, "net" is that figure in % of the lit
px. A small minus is chance.

    python qf-glintnet/find.py control

| Input | Net | Verdict |
| --- | --- | --- |
| flat field, noise of 20 DN | 0.018 % | quiet, as it must be |
| mesh of 15 or 30 DN planted on it, 32 px wide | 0.018, 0.019 % | MISSED |
| mesh of 60 DN planted on it | 0.146 % | found |
| meshes of 12 % of the light, 28 px wide, on real single shots | 31 and 26 of 60 found | chance finds 2 and 1 |
| real single shots of the scarab | 0.000 to 0.015 % | quiet |
| the finest 2 % of those shots (hairs, scale dots) | -0.017 to 0.133 % | can look like a net |

MEASURED. It is fooled LOW by nets that are weak, under about 20 px wide, or that turn their phase. It
is fooled HIGH by real texture near 2 px that keeps one phase. It misses about half of the planted nets
even at 12 % of the light, and most of the weaker ones. A share under 0.02 % says nothing.

The reviewer planted nets round five real glints of `b`, and made a second measure that works in another
way: the pattern between neighbouring sites that no plane of the stack holds. *Review*, MEASURED:

| Planted, % of the local light | This measure finds | The reviewer's finds | An eye, 2 stops up |
| --- | --- | --- | --- |
| 1 | 3.5 % | 0.1 % | nothing |
| 2 | 12 % | 3.5 % | only on flat yellow |
| 4 | 37 % | 35 % | yes |
| 8 | 87 % | 62 % | plain |

So beside glints both measures miss most nets of 2 to 4 % of the light, and an eye sees 4 %. "Zero" from
either means "no strong net", and the crops must be looked at.

## 2. Where it lies

    python qf-glintnet/find.py places

Three kept windows of the green scarab hold it. Here they are `a`, `b` and `c` (`common.py` says which
is which). In the program's own merge: `a` 0.163 %, `b` 0.228 %, `c` 0.221 %. MEASURED.

Of the four places in the brief, 3736,3134 and 3345,2908 lie in `a`, about 226 and 452 px from a cut
edge of what was kept. The bench trusts a merge from 256 px inward (at 500 px it is safe), so
3736,3134 is shown for its form only. 2092,5490 and 3328,5463 lie in no kept window. No new window was
opened. Good deep places: `b` 4290,5313 (606 px) and 4544,4906 (839 px); `c` 1983,3640 (743 px).

## 3. The mechanism

The lift (`crates/strehl-core/src/pyramid.rs`, `PlaneCache::ensure`) turns a colour's four sites into a
mean and three differences. All are split into sizes, and each size is merged with its own weights.

- A plane's difference beside a glint is small, but its pieces at 4, 8 and 16 px are large and cancel.
- Each size takes its planes by its own votes. So the pieces that should cancel come from different
  planes.
- What is left is smooth over 4 to 16 px. As a difference between neighbouring sites, a smooth value is
  one px on and one px off.

As a sum (DERIVED): merged difference = each plane's whole difference by its share at the finest size,
plus a REST, the sum over planes and sizes of (share at that size less share at the finest) times that
piece. The rest is zero if a plane has one share at every size.

### The kill test

`own size` keeps the mean, all weights and the clamp as they are, and only stops the splitting of the
three differences. If the cause is right the net must go. If it comes from the mean, its slope, the
weights as such or the clamp, it must stay.

    python qf-glintnet/cause.py b 4290 5313
    python qf-glintnet/cause.py a 2879 2699

| Arm, squares of 400 px (net with / without the last clamp) | `b` 4290,5313 | `a` 2879,2699 |
| --- | --- | --- |
| today | 0.741 / 4.024 % | 1.286 / 3.920 % |
| **own size** | **-0.092 / 0.045 %** | **0.116 / 0.048 %** |
| only the mean's slope, no differences | -0.033 / 0.042 % | -0.006 / -0.394 % |
| differences without the sizes of 4 px and over | -0.084 / 0.004 % | 0.278 / 0.283 % |
| without 8 px and over | 0.221 / 1.298 % | 0.937 / 3.618 % |
| without 16 px and over | 0.698 / 4.037 % | 1.490 / 7.293 % |

MEASURED: the net went. It is the bench's numpy merge, held first against the program: in `b` 99 % of
the values within 0.305 DN; in `a` within 6.4 DN, which is the edge of my own cut.

- The clamp hides most of the net. It does not make it.
- The root's guess was that the shared weights of the four sites come apart by exposure. In that form it
  is refuted: the mean and its slope, merged with the same weights, leave no net.

The reviewer ran another kill test: the splitting stays, but all sizes of the differences get one vote.
Squares with a net over 1 % of the light, without the clamp, at three places in `b`: 1355 to 78, 725 to
43, 1838 to 282. With the one vote given to the mean only (the placebo) a net stays: 595, 218, 820.
*Review*, MEASURED. So the net is written by the votes that differ from size to size.

### Why only beside light from the shorter exposure

    python qf-glintnet/why.py b 4290 5313
    python qf-glintnet/why.py a 2879 2699

- Over the net's quads the rest is 20.7 DN of a difference of 115.7 in `b`, and 18.7 of 232.6 in `a`.
  100 % and 99 % of it comes from planes with light over the long exposure's white within 24 px.
  MEASURED.
- With the differences of all planes cut at that white, the net falls to 0.244 % in `b` and 1.034 % in
  `a` (without the clamp: 1.930 and 1.948 %, about half). MEASURED. So the sheer brightness is a part of
  the cause: only the shorter exposure can hold pieces that large.
- With the votes made as if the filled light had the long exposure's noise, it falls in `b` (0.376 %)
  and not in `a` (1.019 %; without the clamp it rises to 5.344 %). The noise is no steady part of it.
- Both changes together leave 0.204 and 0.581 %. So the exposure feeds the net.
  The votes that differ from size to size write it.

## 4. The cure

`STREHL_SITE_LIFT_DETAIL`: `sizes` (the default, as today) or `whole`.

`whole` puts each plane's whole difference into the finest level and zeros into the others. The mean,
all weights, the election and the clamp stay. It acts on four-shot stacks only (twelve planes).

- **Folds:** card (`GpuFold::record_fold`) and processor (`PlaneCache::ensure`).
- **Refused:** beside `STREHL_SITE_LIFT=off`, and with `STREHL_PYRAMID_PITS=two-reads`.
- **Silently without effect:** with `STREHL_HULL=per-level` (*review*, MEASURED: the same bytes as
  without it), and on single-shot stacks (*review*, ARGUED from the code, not run). The program does not
  say so. OPEN: one printed line would mend it. It is not built.
- **Work:** nine pyramids a plane fewer to build, nothing added to the critical path. ARGUED. UNTIMED.

### Off, the bytes are the same

    python qf-glintnet/arms.py <program> <tag> <window> today today+whole

The program of main 016109183 (`old`) and this lane's (`new`), switch unset, SHA-256 of the merged
floats (first 16 digits). MEASURED, equal in all five:

| Window | old = new |
| --- | --- |
| `a` | `4d9fb8cc80ec99ca` |
| `b` | `bf2d36ca50bbcf38` |
| `c` | `3298481ca5b2aeeb` |
| beetle | `beb54e093c9effb3` |
| dragonfly | `275b9b58470d5a76` |

Card and processor agree to the bit on `b`, off (`bf2d36ca50bbcf38`) and on (`612d89b02de2c777`).
The reviewer's own build gives the same bytes off, and card equals processor with it on for `b`, the
beetle and the dragonfly (*review*). For `a` and `c` the two were not compared.

### Tests

| Command | Passed, failed, ignored | Exit |
| --- | --- | --- |
| `cargo test --locked -p strehl-core` | 1239, 0, 13 | 0 |
| `cargo test --locked -p strehl-gpu` | 36, 0, 62 | 0 |
| its card tests, `tests/fold.rs --ignored` | 8, 0, 0 | 0 |
| `cargo test --locked -p strehl-cli --no-fail-fast` | 896, 1, 44 | **101** |

- The one failure is a doc test, `Command::Stack` in `lib.rs` line 345: indented help text that Rust
  takes for code. This lane did not touch that file. It fails on main too, with the same words
  (*review*).
- The other 54 ignored tests of `strehl-gpu` were not run.
- `cargo clippy --all-targets --no-deps -- -D warnings` stops with exit 101 at 25 errors in
  `strehl-core`. Without `-D warnings` it ends with exit 0 and 212 warnings that name a place. None is
  on a line of this lane or next to one. The same 25 errors stand on main (*review*).
- `cargo fmt --check`: no difference in `strehl-gpu`; 81 in `strehl-core` and 331 in `strehl-cli`,
  none on a line of this lane.
- `scripts/check-defaults.py` ends with exit 1, for `STREHL_RESTORE` alone. The new switch is declared.

The new tests in `pyramid-site-lift-tests.rs`:

- `a_difference_kept_whole_stays_between_the_frames`: a glint made by a program. By sizes 248 quads
  leave the range of the two frames, whole none. The first glint tried gave 0 by sizes, so the test
  failed; the scene was then changed until the control found something.
- `whole_differences_are_off_by_default_and_leave_one_frame_alone`: off, the bits are the same.

With the cure taken out of the core both fail, and with it taken out of the card fold all five card
tests that were run fail (*review*).

## 5. What it does to the picture

The program's own folds on the card, before and after:

    python qf-glintnet/report.py nets <window> today-new today+whole-new

| Window | Whole window | Within 48 px of light over white | 256 px inside the cut edges |
| --- | --- | --- | --- |
| `a` | 0.192 to -0.027 % | 0.528 to -0.070 % | 0.183 to -0.025 % |
| `b` | 0.270 to -0.006 % | 0.485 to -0.012 % | 0.251 to -0.042 % |
| `c` | 0.235 to 0.000 % | 0.632 to 0.003 % | 0.178 to -0.009 % |
| beetle | 0.003 to -0.004 % | 0.003 to -0.014 % | -0.005 to -0.010 % |
| dragonfly | 0.007 to 0.001 % | 0.063 to 0.010 % | 0.000 to -0.002 % |

MEASURED. With the haze rule off, `a` goes from 0.208 to -0.018 %. Zero here means only "no strong
net" (part 1). A few of the worst places keep a part: in `a` 3188,3329 (397 px of net to 158), in `b`
3590,4037 (168 to 142, 6 px from a cut edge). The beetle has a few small nets; the worst goes
(5451,3843: 171 px to 0) and one does not (4663,4990: 139 to 172).

The reviewer's measure agrees on the direction and still finds some net after the cure. Squares with a
net over 1 % of the light, *review*, MEASURED:

| | Today | `whole` | One exposure | Both |
| --- | --- | --- | --- | --- |
| `a` | 289 | 95 | **727** | 103 |
| `b` | 478 | 35 | 7 | 7 |
| `c` | 277 | 80 | 89 | 66 |
| beetle | 27 | 21 | not run | not run |
| dragonfly | 10 | 3 | not run | not run |

- **One exposure** is `STREHL_PYRAMID_ONE_EXPOSURE`, a switch that main has. `on` and `untied` give the
  same counts to 1 square; "both" was run with `untied`. Alone it makes the net in `a` more than twice
  as large. With `whole` beside it that harm is gone. A recipe that names the one should name both.
- **What stays** seems to come mostly from the shots: counting any mesh, `b` goes from 0.496 to 0.186 %
  of the squares, and sharp single planes hold 0.056 to 0.122 % themselves (*review*, MEASURED; the
  cause ARGUED). Faint upright lines stay in `b` left of 4441,4602 and right of 3738,4789 (*review*).

The finished picture (glint layer, restoration, colour), 256 px inside the cut edges: `a` 0.060 to
0.014 %, `c` 0.238 to -0.045 %. MEASURED. `b` cannot be finished: it was kept without what that needs.

    python qf-glintnet/finished.py <program> a today-new today+whole-new <file.jpg> 1 3345,2908,136 ...

Crops: 80 px, drawn four times as large, one display transform a row. Columns: a single shot that is
sharp there, before, after.

- `qf-glintnet/window-a.jpg`, `window-b.jpg`, `window-c.jpg`: the merge, 1.5 stops up.
- `qf-glintnet/window-a-finished.jpg`, `window-c-finished.jpg`: the finished picture, 1 stop up.

By my own eye: the net is plain at `b` 4290,5313, `c` 1983,3640 and `a` 3345,2908, and I see none
after. In these crops I see nothing else change. In three rows (`a` 3617,1948, `b` 4364,5787, `c`
2036,2524) the shot is out of focus and proves nothing.

## 6. The price

    python qf-glintnet/price.py <window> today-new today+whole-new

| | `a` | `b` | `c` | beetle | dragonfly |
| --- | --- | --- | --- | --- | --- |
| glints looked at | 1496 | 290 | 857 | 1013 | 1243 |
| tops a tenth lower or higher | 0 | 0 | 0 | 0 | 0 |
| rims wider, bright or dark | 0 | 0 | 0 | 0 | 0 |
| drawing newly lost, cells | 0 | 0 | 0 | 0 | 0 |
| black ground moved, DN | 0.00 | 0.00 | 0.00 | 0.00 | no ground there |
| new light in smooth parts, cells | 0 | 0 | 0 | 0 | 0 |
| new dark in smooth parts, cells | 1 | 0 | 2 | 0 | 0 |
| finest detail near glints, like the sharp plane: before | 0.771 | 0.850 | 0.757 | 0.959 | 0.925 |
| after | 0.777 | 0.855 | 0.762 | 0.959 | 0.926 |
| cells there that got worse / better by over 0.02 | 58 / 75 | 24 / 66 | 40 / 79 | 3 / 5 | 2 / 6 |

MEASURED, by the bench's `price` and `drawing`; the last three rows are a figure of my own (`fine` in
`price.py`).

- **What moves:** 22 to 31 % of the values in the scarab's windows by over 1 DN, 9 to 10 % by over 10.
  Of those, 98 to 99 % lie within 48 px of light over white. The mean of the four sites moves by over
  1 DN in 4 to 5 % of the quads, through the last clamp, which works on each site (ARGUED). In the
  finished picture 0.06 % (`a`) and 0.23 % (`c`) of the px move by over 8 codes of 255.
- **The three cells of new dark:** `a` 3380,1644, `c` 2116,3284 and 2196,2844. I looked at all three and
  see no dark there. Nor does the reviewer.
- **One new fault:** in `c` 2154,3780 one px in a glint's core turns red. The reviewer found it by
  eye. I had not looked there, and none of the counts above shows it.
- **The cells that got worse:** in `b` I looked at four of the worst (4268,4768; 3932,4816; 4052,5152;
  3692,4192) and see no difference. In `a` and `c` I did not look at them. The reviewer looked at
  some of the worst in `a`, `b` and `c` and sees no harm. Nobody has looked at all 122.

## 7. A blind read

A deck of 48 cards from `b`, 20 of them hidden checks. The reviewer read it, passed the checks, and
saved the answers before opening this record. *Review*, MEASURED, for `whole` against today:

| Lot | Nearer to the shots | Alike | Farther |
| --- | --- | --- | --- |
| by lot | 2 | 8 | 0 |
| largest change | 5 | 5 | 0 |
| flat dark | 0 | 4 | 0 |
| the ground | 0 | 3 | 0 |
| picked by the author | 3 | 1 | 0 |

- By lot it proves nothing: a coin does as well half of the time. It shows no harm.
- The picked places are where the net was strong. They speak only for themselves.
- The reader was not quite blind: the brief had said that the matter was a mesh. On the cards with grain
  the reader took grain for drawing at 1 of 4.
- A second reader failed the hidden checks and is void. So there is one reader.
- A deck judges truth to the shots, not beauty.

    python qf-glintnet/deck.py b today-new today+whole-new <new folder> 4290,5313 4544,4906 4086,4600 4434,4028

## 8. What is not known

- **No timing.** Rule 51 asks for both passes on both folds, on a typical stack and on one that
  triggers it everywhere.
- **No whole render.** Only kept windows were folded, and only `a` and `c` were finished. `b`, which
  held the most net, has not been seen finished by anybody. In a whole render look at glint cores too,
  for single red or dark px.
- **The mean of the four sites is not touched.** Rims, rings and steps beside glints that come from it
  stay as they are, and the crops show them.
- **Two of the brief's four places** were not seen.
- **Stacks shot with one exposure** were not tried apart. The beetle and the dragonfly show little net.
- **Single-shot stacks** lift their two greens by sizes in the same way. They may hold the same net, and
  this switch does not reach them. UNVERIFIED.
- **The pit floors** (`STREHL_PYRAMID_PITS`) cannot run beside it yet.

## 9. Written by hand, for the toolbox

No call of the bench finds the net. The nearest, `foreign`, is blind to it: 1.796 to 1.797 % (*review*).
Two rows had a call that I missed (*review*), marked "there was one".

| What | Lines | The call I wanted |
| --- | --- | --- |
| A measure of the net (the hunt's, borrowed) | 40 | a call that counts a pattern of 2 px |
| Its places, ranked, with the distance to the cut edge | 15 | the same call's `.places` |
| A smaller place out of a kept window for `replay` | 35 | there was one: `replay(Window(folder, place=[x, y, w, h]), filled_by=...)` |
| Arms that treat the sites' differences apart from their mean | 25 | `replay(..., differences=...)` |
| The split of a merged difference by plane and size | 45 | `by_size` for the differences too |
| A plane's light or noise replaced in the replay | 10 | `replay(..., planes=...)` |
| Engine arms kept as arrays, with hashes | 25 | `fold(..., keep=name)` |
| Crops beside the shot that is sharp in the DARK part | 20 | the automatic choice falls for glints |
| Likeness of the finest detail near glints and away from them | 25 | `texture` of two merges, split by a mask |
| The finish of a merge that was folded over a larger place | 10 | `finish(..., light=...)` that cuts by itself |
| The builders' queue | 25 | one script for all lanes |
| One turn on the card for a test program | 10 | there was one: `render.held`, which my script only wraps |
