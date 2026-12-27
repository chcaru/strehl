# The green scarab's dense glints, laid over the pit cure

Lane `qf-scarabglints`. A recipe for this one photograph. No engine change, no default. Part 1, on
kept windows only. No whole stack was rendered. Author-run: no independent reader has read it yet.

## The answer so far

- On three kept windows the mix has the dense glints of the one-exposure merge and, outside the mask,
  the bits of the pit cure. MEASURED.
- The mask touches 1.4 to 2.1 % of a window. The violet hair and the flat false patches stay outside.
  MEASURED.
- By the bench's `price` the mix brings nothing new that is bad: figures below. MEASURED.
- The whole picture needs one render more. The script is ready; the root runs it.

## 1. How the newest whole master was made

VERIFIED from the record beside it.

| | |
| --- | --- |
| Master | `G:\strehl-work\qf-pitcard\whole\scarab-cure3\master.tiff`, sha256 `b0a11048…f3b6` |
| Program | sha256 `3b821beb…`, built from 17516c6b4 with changes not committed. The file is gone |
| Switches | the five below |
| Placement | that of the chosen master, sha256 `99f1f078…` |

`STREHL_GLINT_LAYER_RING=layer`, `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`,
`STREHL_SITE_HITS=reject`, `STREHL_PYRAMID_PITS=two-reads`, `STREHL_GLINT_LAYER_CONSERVE=3`.

## 2. The one render

`G:\strehl-work\qf-scarabglints\whole-on.py`, the same file as `qf-scarabglints/whole-on.py` here. It
calls the bench's `render.fold`. It takes the cure's switches out of the cure's own record. In place
of `STREHL_PYRAMID_PITS=two-reads` it sets two others:

- `STREHL_PYRAMID_ONE_EXPOSURE=on`, for the dense glints;
- `STREHL_SITE_LIFT_DETAIL=whole`, against the net of 2 px beside glints (`qf-glintnet.md`). It came
  with round 2. The program refuses it beside `two-reads`, so the cure's own part of the mix cannot
  have it.

What it needs:

- Program: main's, `strehl-main-6fb285dc6.exe`, sha256 `5ab563de…`. The script refuses another.
- Placement: the same map. The script refuses another.
- To set: `BENCH_LOCKS` to the lock folder. Not to set: `BENCH_NEED_GB`. No lock held round it. The
  script sets `BENCH_HOME`, `BENCH_STORE` and `BENCH_LANE` itself.
- It lands under `G:\strehl-work\qf-scarabglints\whole\green-scarab\hand-…\master.tiff`. The script
  prints the place.
- Checked: `--dry` on the real capture (renders nothing), and `--trial`, the same call on the bench's
  small drawn stack, exit 0. The trial proves the call, not the picture.

**Two programs.** The cure's master came from a program that is gone, and the new one comes from
main's. So the pair could differ by the program too. The new program folded and finished the cure on
all three kept windows, and that was held against the cure's whole master (`both.py`). 1.0 is where
the long exposure clips. MEASURED:

| Window | middle | 99 % | most | control, 99 %: today's master |
| --- | --- | --- | --- | --- |
| scarab-3 | 0.000000 | 0.000008 | 0.0012 | 0.0119 |
| scarab-2 | 0.000000 | 0.000003 | 0.0031 | 0.0164 |
| scarab-1 | 0.000000 | 0.000028 | 0.0010 | 0.0119 |

With `on` alone the new program gives every value of the old one. On scarab-3 the fold is not moved
against the whole master (0.000 px; the control, moved by 1 px, reads 1.19; `pair.py`, by the old
program). So the two masters will lie on each other, and the change of program does not show in the
windows. The rest of the picture was not checked. Therefore `mix-whole.py` asks again on all three
windows before it mixes. It refuses if 99 % of a window do not lie within 0.0005 of the window's own
fold with both switches. Given today's master, it refuses (0.0064). A master with `on` alone lies
within 0.0007 on scarab-2, so near the line. Therefore the script also reads the record beside the
master, and refuses one that does not name both switches (tried on a master with and one without).

### What `whole` does to the glints

`both.py`, `check.py`, `nets.py`, `apart.py`, `costs.py`. MEASURED:

- **The dense glints stay.** Over the mask's cells the distance from the shots is 12.0, 9.2 and 8.9
  noises, as with `on` alone. The strengths are the same to 0.01.
- **The mask is the same** but for 0.005 % of the px. All its checks, the seam check and `price` read
  as in part 3.
- **In the mask `whole` changes little:** 1.1 % of the px (4.6 % on scarab-1) by over 0.02 in the root
  of the light, 0.1 % (1.0 %) by over 0.05. By eye I see no difference (`crops/whole-3.png`,
  `whole-1.png`).

The net, by the glint-net reviewer's measure: squares with a net over 1 % of the light.

| | scarab-3 | scarab-2 | scarab-1 |
| --- | --- | --- | --- |
| whole window: the pit cure | 0 | 0 | 0 |
| whole window: `on` alone | 680 | 40 | 4 |
| whole window: `on` with `whole` | 87 | 39 | 3 |
| in the mask: `on` alone | 3 of 6,839 | 1 | 0 of 1,217 |
| in the mask: `on` with `whole` | 3 | 1 | 0 |
| whole window: the mix of `on` alone | 1 | 1 | 0 |
| whole window: the mix of `on` with `whole` | 1 | 1 | 0 |

So the net of `on` lies outside the mask, and the mix would hardly have had it. `whole` is kept as a
safeguard for the parts of the animal that no window holds. **The measure is weak here:** of nets
planted in the mask it finds 0 % at 2 % of the light, 6 % at 4 % and 21 % at 8 %. The hunt's measure
on the finished light agrees in direction only: in the mask it reads between -0.15 and 0.33 % for
every mix, against 0.18 to 1.12 % for the cure. So "none" means "no strong net", and the whole picture
must be looked at.

The one red px that the glint-net review found in a glint's core, at 2154,3780 on scarab-2, lies
outside the mask. The mix has the cure's px there.

## 3. The mask

`mask.py`, `rule(on, cure)`. It sees only the two masters.

1. A glint is a px of `on` whose red, green or blue photosite holds over 0.6 of what clips the long
   exposure.
2. It counts as smeared where, within 5 px of it, the two merges part by over 0.25 in the root of the
   light.
3. From there the mask grows, by 24 px at the most, through px that are lit (over 0.06) in one of the
   two and where the two part. So it takes the whole disc that the cure draws in place of a glint.
4. It takes 3 px of margin and a soft edge of 1.2 px.

The numbers were chosen by eye and by `reach.py` on these same windows. A first reach (lit over 0.25,
margin 2 px) left a faint arc of the cure's disc round single glints.

The tables below are of `on` alone, round 1. With `whole` beside it the figures are the same but for
the last digit.

**What must fail, and does** (`check.py`, MEASURED on scarab-3, scarab-2, scarab-1):

| Input | Must give | Gave |
| --- | --- | --- |
| each merge laid on itself | nothing | 0 |
| two places of 256 px without a glint, each window | nothing | 0 |
| all light over 0.4 cut off | nothing | 0 |
| the hair that `on` turns violet, 3185,2315 | outside | hair outside; a single glint beside it fills 2 % of the 60 px square |
| false patch at 3832,2517 | outside | 0 % |
| six flat patches of the review, on three windows | outside | 0 % each |
| control: a mask of all that differs | takes some of them in | 35 % at the hair, 13 % at 3832,2517, up to 24 % at the others |
| the mask moved by 200 px | no gain | no gain (table below) |
| `on` made 25 % brighter before the mix | the seam check sees it | step .19 to .20, against .03 to .05 |
| `on` made 8 % brighter | the same | hardly: .06 to .07. **A step under a tenth would pass this check** |

**Against the two sharp shots.** Cells of 40 px with drawing in them that the mask touches. Distance
from the shots in noises; strength of the drawing of 1 to 2 px and of 2 to 4 px, 1 is all. MEASURED:

| | scarab-3, 27 cells | scarab-2, 53 cells | scarab-1, 2 cells |
| --- | --- | --- | --- |
| the pit cure | 26.9; .64, .77 | 20.6; .75, .85 | 30.1; .58, .72 |
| `on` | 11.3; .96, .98 | 9.1; .94, .97 | 8.6; .98, .97 |
| **the mix** | **12.0; .95, .97** | **9.2; .93, .97** | **8.9; .97, .96** |
| the mask moved by 200 px | 26.9; .64, .77 | 20.6; .75, .85 | 30.1; .58, .72 |

In the 1,028, 771 and 318 cells that it leaves, the mix is the cure. scarab-1 has only two such cells
and says little.

**What it costs**, by the bench's `price` against the cure (`costs.py`). Green is exact there, red and
blue nearly. MEASURED:

| Against the cure | scarab-3 | scarab-2 | scarab-1 |
| --- | --- | --- | --- |
| lost drawing cells: before, back, newly lost | 10, 6, 0 | 23, 22, 0 | 1, 1, 0 |
| the same for `on` everywhere | 10, 6, 4 | 23, 22, 4 | 1, 1, 6 |
| the mix: new light, new dark, wider rims, dimmed glints | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 |
| `on`: new light, new dark, wider rims, dimmed glints | 0, 4, 17, 17 | 1, 4, 17, 25 | 0, 10, 22, 14 |
| the mix: black ground, most in any colour | 0.00 DN | 0.00 DN | 0.00 DN |
| `on`: black ground | 0.02 DN | 0.06 DN | 0.10 DN in blue |

`price` cannot say which picture is better, and it does not judge 500 px along a window's cut edge.

**By eye** (`crops/`): one framing and one brightness a row; single sharp shot, cure, `on`, mix,
mask's edge.

- `glints.png`: the smeared discs are gone, single glints stand as in the shot, no ring is left. The
  violet hair and the false patch are not taken over.
- `edges.png`: the places where the two merges part most on the mask's edge, 2 stops brighter. No seam
  was seen there. The last row is one of the review's flat patches, left out.
- `more.png`: scarab-2.

One fault of both merges stays: a flat yellow patch at 2380,4050 stands in the cure too. The mask does
not touch it.

## 4. The mix as a step

`python -B mix-whole.py <the new master.tiff>`. It asks whether the pair lies on each other. Then it
copies the cure's master and its depth map to `G:\strehl-work\qf-scarabglints\mixed\`, and writes the
mix into the copy in strips of 512 rows, each read with 48 px more on both sides. Two strips are in
memory, never a master. Beside it it writes `master.tiff.made.toml` with the marks and debts of both
merges and `MIXED`: `remake` refuses a merge without that record.

Checked with `--test` on a cut of scarab-2, MEASURED:

- in strips against in one piece: 0 px differ of 103,638 touched;
- px outside the mask that changed: 0;
- must differ, strips that reach 4 px and not 48: 284 px do;
- turned by a quarter, as the masters lie in their file: the mask is the same. It was not at first:
  OpenCV's own round shape is another one when it is turned. The mask now has a true disc.

`compose` was asked first. It lays pictures on a page and changes no pixel of them, so it is not the
call.

## Not shown

- The whole picture. The windows hold 3 places; the legs, the head's rim and the outline were not all
  seen.
- Three windows chose the numbers and were then used to judge them.
- No blind reader. No timing.
- Whether the owner's finish shows the gain at the size he looks at.

## Written by hand that a call should have done

1. Mixing two masters by a mask, in strips, with a record of both (`mix-whole.py`). No call does it.
2. The mask itself: "where is a glint smeared in one merge and whole in the other" (`mask.py`).
3. Holding a whole master against a window's own fold: same light, same place (`pair.py`, `lie`).
4. The way from a master's colours to photosites, 1 = clipped (`CAMERA` in `mask.py`).
5. Crops of one shot and several merges in one framing, with a mask's edge drawn (`view.py`).
6. `seam` with glints let in: it had to be fed `glint=1e9`, or it drops over half of such an edge.
7. `stacks.json` for `render.fold` out of another lane's list.
8. The net of 2 px within a mask, by two borrowed scripts (`nets.py`).
