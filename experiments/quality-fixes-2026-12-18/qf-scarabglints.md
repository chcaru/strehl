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
calls the bench's `render.fold`. It takes the cure's switches out of the cure's own record and changes
one thing: `STREHL_PYRAMID_ONE_EXPOSURE=on` stands in place of `STREHL_PYRAMID_PITS=two-reads`.

- Program: main's, `strehl-main-016109183.exe`, sha256 `a3af7571…`. The script refuses another.
- Placement: the same map. The script refuses another.
- To set: `BENCH_LOCKS` to the lock folder. Not to set: `BENCH_NEED_GB`. No lock held round it. The
  script sets `BENCH_HOME`, `BENCH_STORE` and `BENCH_LANE` itself.
- It lands under `G:\strehl-work\qf-scarabglints\whole\green-scarab\hand-…\master.tiff`. The script
  prints the place.
- Checked: `--dry` on the real capture (renders nothing), and `--trial`, the same call on the bench's
  small drawn stack, exit 0. The trial proves the call, not the picture.

**Two programs.** The cure's master came from a program that is gone, and the new one comes from
main's. So the pair could differ by the program too. On the kept window scarab-3, folds by main's
program were held against the whole masters of the same recipes (`pair.py`). 1.0 is where the long
exposure clips. MEASURED:

| Fold by main's program | against | middle | 99 % | most | moved by |
| --- | --- | --- | --- | --- | --- |
| today's rules | today's whole master | 0.000000 | 0.00001 | 0.003 | 0.000 px |
| the pit cure | the cure's whole master | 0.000000 | 0.00001 | 0.001 | 0.000 px |
| control: the pit cure | today's whole master | 0.000027 | | | |
| control: the cure's master moved by 1 px | itself | | | | 1.19 px |

So main's program makes the cure's master again on that window, to a hundredth of a thousandth. The
two masters will lie on each other, and the program change does not show. That is shown on one window,
not on the whole picture. Therefore `mix-whole.py` asks again on all three windows before it mixes. It
refuses if 99 % of a window do not lie within 0.0005 of the window's own fold with `on`. Given today's
master in place of `on`, it refuses (0.0064).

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

- in strips against in one piece: 0 px differ of 103,640 touched;
- px outside the mask that changed: 0;
- must differ, strips that reach 4 px and not 48: 282 px do;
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
