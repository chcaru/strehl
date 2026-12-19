# Review of qf-restack (quality fixes of 2026-12-18)

> **Note added with the round's records (lane `qf-records`, 2026-12-19).** The review's diagnostic
> tool `qfr-rawdump` has its source here, [qf-restack/rawdump.rs](qf-restack/rawdump.rs). It was built
> as an example of `strehl-raw` through four lines added to `crates/strehl-raw/Cargo.toml` on branch
> `impl/qf-review-restack`. Those manifest lines are **not on main**: only this record, the lane's
> record and their folders were taken. The lines are kept as
> [qf-restack/cargo-example.patch](qf-restack/cargo-example.patch), which applies to main's
> `crates/strehl-raw/Cargo.toml` as of `1a700862e` (checked with `git apply --check`).

Independent review of the lane's record `qf-restack.md` at its head `bd9f4eec7`. Reviewer's branch
`impl/qf-review-restack`. Scripts and small tables in `reviews/qf-restack/`, crops with captions in
`reviews/qf-restack/crops/` (each name carries the origin x, y, the size, the transform and the zoom; T1
to T4 as the lane's `rv.py`). Builds: candidate 20 (`integration\c20\package\strehl-cli.exe`,
`desktop-0af176782e80c7dc`) for every render unless named; candidate 19 for one. Work ran from 01:55 to
about 03:40 on 2026-12-19, the owner away at every start (`idle_s` over 59 000, `wow=0`); each render
under the round's ticket and `gpu.lock`, 27 GB available to start, a watchdog at 10 GB (it stopped two
renders, below). The library, the published files and the lane's fresh files were read only; the owner's
masters were opened with `tifffile.memmap(mode='r')`.

## Verdicts

| Item | Verdict | In one line |
| --- | --- | --- |
| Gains: pits and zipper | CONFIRMED | The hunt's pit counter, a second counter of the reviewer's and the zipper peak agree on two pictures |
| Anything worse | CORRECTED | The lane missed one fault: a multicoloured cluster inside a dragonfly glint, made by highlight fusion |
| Ladder's green speckle | CORRECTED (stage found, mechanism in part) | In candidate 19 too; it needs highlight fusion, yet no site there is fused in any frame; light added by the fold |
| Dragonfly's cyan glints | CORRECTED (the premise) | No channel clips in the highlight frames: the colour is measured, and it is cyan; the published white is a clip |
| Dragonfly's red dots | UNVERIFIED | Dim, unclipped in every frame; the RAW test cannot tell them from the warm specks around them |
| `STREHL_WARPMAP` failure | CORRECTED | The route reproduces the masters bit for bit; the lane fed it `strehl align`'s map, which is never the in-focus map |

## A verdict for each picture

| Picture | Verdict | Why, in short |
| --- | --- | --- |
| Butterfly (export again) | Safe to replace | Same master; the only differences above threshold are the black pits filled (79 to 0) |
| Green scarab (re-stack) | Safe to replace | Pits 934 to 0, grid gone, glints cleaner; nothing worse found by the scan or by eye |
| Glitter weevil (re-stack) | Safe to replace | Pits 417 to 0 (the lane's count), saturated blue specks gone, about 6 PQ codes darker on the scales; nothing worse found |
| Dragonfly (re-stack) | Safe with a caveat | Grid and pits gone, glints show their measured cyan and their inner structure; one multicoloured cluster at (5765, 2750) and the red dots are new |
| Green-gold scarab | Safe to replace with the 12-05 arm, not yet with the ladder arm | 12-05 arm: zipper gone, nothing worse; the ladder arm fixes the violet patch but adds the green speckle at several band edges |

The dragonfly's caveat for the owner: the cluster is about 10 x 12 px inside a bright glint, plain at T1
native (`crops/dfly-colour-cluster-*`); the rest of the fresh file is better. Whether to publish it with
the cluster, or wait for a fix, is the owner's call.

## 1. The gains (MEASURED; `tables/gains.txt`, exit 0 for each command)

Controls first. The hunt's `pits.py --control`: a planted 9 px pit inside a glint is found (1 pit, 9
px), a dark line open to the ground is not, a real 4 px pore is counted (its blind spot). The reviewer's
own counter `holes.py` (a dark pixel with at least 6 of 8 bright neighbours; not the hunt's rule) on ten
planted holes in the published green scarab's brightest strip: 5 of 5 single-pixel holes found, 0 of 5
holes of 2 x 2 (each of their pixels has only 5 bright neighbours: its blind spot, by construction). The
harlequin's published file (no saturated blue glints) reads 0 on both. Zipper: `zippeak.py --control`
reads a texture 0.64, a 1 % column alternation 8.60, the same blurred 8.64, the texture blurred 0.54.

| Picture | `pits.py` published -> fresh | `holes.py` published -> fresh | Zipper peak (256 px box) published -> fresh |
| --- | --- | --- | --- |
| Green scarab | 934 (1122 px) -> 0 | 2261 (2404 px) -> 1 | box (6976,3136): x 1.40 / y 5.11 -> 0.97 / 1.21 |
| Dragonfly | 18 (24 px) -> 0 | 48 (60 px) -> 0 | box (6420,1590): x 4.49 / y 4.69 -> 0.81 / 0.90 |
| Harlequin (control) | 0 | 0 | not run |

Verdict: CONFIRMED. The lane's numbers repeat (its box was 160 px; the direction and size agree).

## 2. Anything worse: the whole frame, published against fresh

**Method** (`tiles.py`, controls in `tables/tiles-control.txt`). Both files decoded to PQ codes. Per 256
px tile: D, the mean largest-channel difference after a Gaussian of 2 px (tolerant of the sub-pixel
shift between two stacks); the change of mean PQ luma; the fine-band ratio F and the chroma-speckle
ratio C, fresh over published. **Threshold stated before looking: a tile is listed when D > 6 codes, or
C > 1.5, or F < 0.8 on a lit tile, or F > 1.5 on a dark one.** Control: a synthetic texture shifted by 1
px everywhere, with one tile blurred, one given blue speckle and one darkened by 40 codes: exactly those
three listed, with the right hints. PQ codes keep a recovered highlight from reading as fine band, but a
blur of 2 px hides speckle in D alone (hence the separate ratios), and a 40 px band of speckle inside a
256 px tile moves C little: the ladder's speckle tiles were listed by D and F (1.58, 1.41) but hinted
"colour". Every listed lit tile with F > 1.3 and the top tiles by D and by hint were looked at by eye
(the counts below); the rest are counted, not each seen. Registration (`shift.py`): green scarab and
weevil within 0.1 px of the published; the dragonfly differs by up to 2.4 px across the frame (another
alignment); the ladder is the 12-05 framing moved by (+7, +11) at the centre.

| Picture | Tiles (not black) | Listed | Seen by eye, and what they are | Worst place |
| --- | --- | --- | --- | --- |
| Butterfly | 888 | 0 | the 16 px difference map's largest regions: the filled pits, better | (5048, 1992), a filled pit |
| Green scarab | 435 | 160 (155 lit) | 7 seen: glints cleaner, yellow more even, red and green dots gone (better); 5 "speckle" tiles are keyed black ground, a ratio of zeros (same look) | none worse; the rim's few dark pixels at +4 stops (lane) |
| Glitter weevil | 422 | 207 (all lit) | 3 seen: scales the same, saturated blue specks gone, about 6 codes darker (better) | none worse |
| Dragonfly | 525 | 424 (417 lit) | 9 seen, and 4 more glints at T3 x4: clipped white plateaus now cyan with structure and no grid (better); dim glow beside glints darker (different); one multicoloured cluster (worse) | (5765, 2750), the cluster |
| Green-gold scarab, 12-05 | 888 | 20 (9 lit) | the top one: ground noise, same look; the zipper's place, better (the lane's pair) | none worse |
| Ladder against fresh 12-05 | 888 | 139 (136 lit) | mostly framing (the shift varies to (12, 17) at the left); four lit tiles with F up: the green speckle, at three band edges | (5376, 4608), the speckle |

Counts across the whole frame of single coloured dots (`dots.py`; control: 20 of 20 planted dots found;
it counts real coloured sparkle too, so only the direction means anything), published -> fresh:
butterfly 168 779 -> 168 299, green scarab 162 721 -> 100 035, weevil 65 509 -> 24 427, dragonfly 15 873
-> 10 561, green-gold scarab 33 708 -> 32 400 (ladder 31 712). A counter of multicoloured clusters in
glints (`clusters.py`) read the dragonfly 23 -> 114, but its top places are the glints' recovered inner
structure (white veins in cyan), seen: it is fooled by exactly the gain, and it missed the one real
cluster (its luma test). It is not used.

**The dragonfly's multicoloured cluster**
(`crops/dfly-colour-cluster-pub-vs-fresh-5720-2660-128-T3z3.png` and `-T1z3.png`). At about (5765, 2750)
the fresh file has red, magenta, blue and yellow pixels in blocks of two or three, inside a glint the
published file draws as a white blob. It is in the fresh master (not the develop). The highlight frames
there hold a near-white glint (the brightest 20 quads of frames 493, 509 to 512 and 521 to 524, short
highlight frames of the planes in focus there, white-balanced R:G:B 0.88 to 1.26 : 1 : 0.85 to 0.99, the
glint's core at (5763, 2762) in each, no sample pinned in any of 304 highlight frames;
`tables/raw-dfly-cluster.txt`). Arms on the same alignment (`STREHL_WARPMAP`, the render's own in-focus
map; the default reproduces the lane's master `754588422a1482eb`): highlight fusion off removes it (a
white clipped blob); the refused groups not rebuilt (`STREHL_PIXEL_SHIFT_ASSEMBLY=gated`), member
offsets from the witness, the glint layer off and the optical restoration off all leave it unchanged
(`look` crops, MEASURED by eye at T3 x5). So highlight fusion draws it from companion data; which part
of the fusion (a companion borrowed from the next plane at another focus, or the placement of a
three-pixel glint's colours) was not found. UNVERIFIED beyond the stage.

**The dragonfly's darker glow.** Beside the brightest glints the fresh file is darker (for example the
glow under the glint at (6420..6480, 1690..1710): PQ 26/33/44 -> 21/26/34) although both masters hold
the same linear value there (green 0.0073 and 0.0074). The published master developed today with
candidate 20 and the published recipe gives exactly the published values there and on the wing
(`Xdfly-oldmaster`, exit 0), so the develop has not changed; it places the same recipe differently on a
master whose highlights now reach 38 times white instead of 1.07 (ARGUED: `STREHL_HIGHLIGHT_CEILING`'s
default raises the develop ceiling for the whole picture by the fused ratio, VERIFIED in
`highlight-fusion.rs`; that this darkens the glow was not isolated). Different, not a fault; the owner
should see it in the overview.

## 3. The ladder arm's green speckle

**What it is** (MEASURED; `speckle.py`, a green point over 1.5 times its 7 x 7 median, per 10 000
pixels, in the band's right edge (5500..5580, 4760..4990) and a control box inside the band where none
is seen):

| Render of the ladder capture (all on the same in-focus map unless said) | Edge | Inside |
| --- | --- | --- |
| Candidate 20, the lane's master `6816d8d2` (and the reviewer's identical re-render) | 171.2 | 1.7 |
| Candidate 19, its own alignment (master `19c3ea3d`, the hunt's candidate 19 render) | 170.1 | 1.7 |
| Highlight fusion off | 66.3 | 1.7 |
| Exposure ladder off (the 1/125 s rung alone, ratio about 48) | 165.8 | 0.9 |
| Optical restoration off | 104.3 | 0.9 |
| Glint layer off | 171.2 | 1.7 |
| Shift fallback refused (`STREHL_HIGHLIGHT_SHIFT=refuse`) | 171.2 | 1.7 |
| Ensemble gate off (`STREHL_PYRAMID_ENSEMBLE=off`), fusion on / off | 171.2 / 66.3 | 1.7 / 1.7 |
| Input-range hull clamp off (`STREHL_HULL=unclamped`), fusion on / off | 371.7 / 541.8 | 124.3 / 169.6 |
| The 12-05 capture, published master / fresh master (boxes moved by the framing) | 14.7 / 13.6 | 0.0 |

Crops: `crops/ladder-speckle-arms-L0-fusoff-ladoff-resoff-glintoff-refuse-c19-5520-4800-128-T1z2.png`.

- **Candidate 19 has it** (VERIFIED: same count, same look). It is not new in candidate 20.
- **It is in the master**, so neither the develop's gamut knee nor anything after the stack makes it
  (VERIFIED: crop of the master through T1).
- **It needs highlight fusion** (171 -> 66). The ladder's shorter rung is not the cause (ladder off:
  166). The restoration sharpens it (171 -> 104 without) but does not make it. The glint layer, the
  shift fallback and the ensemble gate leave it bit for bit in this box.
- **No site at the band edge is fused in any frame** (MEASURED from the RAWs,
  `tables/raw-ladder-band-edge.txt`, the reviewer's diagnostic `qfr-rawdump` on all 1084 frames over
  photosites (5480..5600, 4740..5000)): the brightest sample there in any base frame is 2283 DN above
  black, 15 % of the range, and fusion replaces only within four photosites of a sample above 75 % of
  it. The in-focus map moves a site here by at most about 7 master px across and 20 down (shifts up to
  3.3 plane px, scale under 0.75 %), inside the box read.
- **What fusion does there**: the master's green with fusion minus without is positive at every
  differing pixel of the band edge (5504..5584) and zero in the band's middle (5456..5500)
  (`crops/ladder-green-difference-fusion-on-minus-off-5376-4736-256-z1.png`, grey is no change, white is
  more light). So light is added, as points, 70 to 150 px from the stripe, where no frame was fused; it
  is not the companion's noise at those sites (there is none), and it can only reach there through the
  fold.
- **Which exposure's light**: the highlight companions' (fusion on, either rung) at the stripe, 40 times
  white, carried by the fold to the dim band beside it. The base exposure alone holds about 66 points
  here against 14 in the 12-05 capture: this capture's band edge is also brighter in its own base frames
  (a different capture, not only a different render).

**Where in the fold** (MEASURED in part, then ARGUED). With the input-range hull clamp off, 40 to 51 %
of the band's pixels beside the stripe read zero or less (inside box: fusion on 51 %, off 40 %), while
the elytral surface far from it is unchanged by the switch (`crops/ladder-hull-clamp-*`): the pyramid's
own reconstruction undershoots far below the band's level within about 200 px of the stripe, and the
delivered band there is held up by the clamp. So the stage is **the fold's pyramid reconstruction next
to a very bright highlight**: its coarse bands, which reach 100 px and more, carry the stripe's light
(40 times white when fused, 1.07 when clipped), the reconstruction rings, and the clamp to each pixel's
range over the frames decides what is left; at the band edge what is left is the green points. ARGUED
from these arms: the per-band winners were not read (the weight dump twice ran the machine under 10 GB
and was stopped), so which coarse band and which frames carry the light is not shown.

**The smallest change** (ARGUED, not built): keep the fused excess out of the pyramid. Fold every fused
sample cut at a small multiple of the base pin, and add the excess back at the fused sites after the
collapse, the way the glint layer's `RESTORE=split` and `STREHL_RESTORE_GLINTS=carry` already carry
glints around the restoration. The coarse bands would then see a stripe of the 12-05 capture's height or
less. Control to run first: the 12-05 capture must stay as it is (its ceiling 6.7 already sits near such
a cut), and the ladder's violet-patch gain must stay (the excess is added back at its own sites). A
prototype was not built: the fused values enter the fold on the device, and the CPU fold that would let
it be tested without device code needs more memory than the rule allows with a dump, and was not tried
without one.

**Any other ladder capture?** The mechanism needs a highlight fused far above the base pin (here 40
times) beside a dim band of low detail within the reach of the fold's coarse bands. The 12-05 capture of
the same subject (companion ceiling 6.7) shows about a twelfth as much. Any capture whose highlights the
ladder recovers to tens of times white beside dim structure is expected to show it (ARGUED); the
dragonfly, whose glints reach 38 times white, should be looked at the same way at its glow edges (not
done beyond the crops in section 2).

## 4. The dragonfly's cyan glints and red dots: the RAWs

The capture's planes each have a base group and, every second plane, a highlight group at about 1/50 of
the exposure; 76 planes use their own, 75 borrow the nearest plane's (the render's log). The reviewer's
`qfr-rawdump` read every frame over photosites (6300..6660, 1470..1830), the brightest glint
(`tables/raw-dfly-glint.txt`, `tables/raw-dfly-glint-colour.txt`):

- **Base frames (604)**: every one pins green and blue somewhere in the box; red pins in 530 of them but
  in at most 922 photosites against green's 5471; the frames with the most pinned green pin no red at
  all.
- **Highlight frames (304)**: not one photosite pinned in any colour. The engine says the same ("0 near
  the companion's own pin").
- **Where two channels clip and one does not** (the base of plane 63, member 1 frame 381: 712 quads with
  green and blue pinned and red not; 828 with all three): the companion (frame 385, ratio 50.29 by the
  engine, 50.63 by green where both are unpinned) gives the colour. Where only red is unpinned, base red
  against companion red times the ratio reads 1.023 (quartiles 0.976 to 1.079): the two exposures agree,
  so the companion's colour is trustworthy there. White-balanced R:G:B 0.22 to 0.26 : 1 : 1.12 to 1.30:
  cyan, red a quarter of green. So **the true colour is known from the data and it is cyan**; in the
  base exposure alone it would not be known (green and blue at the pin, red not).
- **The published rule**: the 11-26 render fused no highlight group ("0 planes fused, 151 the base
  exposure alone" in its log); its master holds red and green at one ceiling, 1.0689, and blue up to
  1.9, and the develop draws that white or pale yellow. **Today's rule** fuses the companion and draws
  the measured cyan, up to 30 to 38 times white in green and blue.
- Three ways at native scale: `crops/dfly-glint-three-ways-6400-1570-160-T1z2.png` (published; fresh;
  fresh with every place where the base exposure clipped simply drawn white, the clip read from the
  published master's green plateau and moved by the measured 2 px shift). Facts, not taste: the fresh
  file is what the camera measured; the white of the published file and of the third panel is what the
  base exposure could not measure.

**The red dots** (the lane's "a few red dots at the lower edge of the glow"): five, at (6480, 1669),
(6491, 1672), (6523, 1687), (6555, 1696), (6576, 1696), PQ red 296 to 455, green 225 to 375: dim, far
below the glint. One, (6555, 1696), is also reddish in the published file. No frame pins any colour
there. In the base groups of planes 56 to 76 the reddest quad near each dot is redder than its surround
by 1.3 to 2.3 times in all four members (`tables/raw-dfly-red-dots.txt`); ten places chosen at random in
the same box read 1.2 to 3.4, one of them a genuinely red quad (R 5126, G 2102 in all four members of
plane 67). So the wing holds warm and red specks here, and the test cannot tell whether these five are
among them or made by a stage: UNVERIFIED. They are not clipping artefacts.

## 5. The `STREHL_WARPMAP` failure

What failed (VERIFIED): the lane made its map with `strehl align <capture> --out`, which runs only the
ordinary solve even with `STREHL_ALIGN_TILES=infocus` set (its log has no in-focus line;
`run_with_frames` in `align_cmd.rs` never calls the in-focus solve); the render's own solve makes both
maps and keeps the in-focus one by its census (0.414 against 0.419 px). The lane's map hashes
`8b472e36...`, the same as the render's cached ordinary map, whose header reads `strategy
S3-ba-unit-measured-component-v1`; the map the render used reads `strategy S4-infocus-information-v1`.
With `STREHL_WARPMAP` naming that S4 map, the render reproduced the lane's own-solve masters bit for
bit: ladder `6816d8d2...`, dragonfly `754588422a1482eb...` (MEASURED, exit 0).

Two lines for the log:

> `STREHL_WARPMAP` isolates a render exactly when it names the map the render would solve (two masters
> reproduced bit for bit); `strehl align --out` cannot make that map when `STREHL_ALIGN_TILES=infocus`,
> since `align` runs only the ordinary solve and says nothing. Check with `grep ^strategy <map>` (S4
> wanted), or take the S4 map from a first render's private `STREHL_CACHE_DIR`.

Classification: a product gap (`align` silently ignores `STREHL_ALIGN_TILES`; not documented), met by
the lane following `AGENTS.md`'s generic advice; not the documented resampler limit, and not a fault of
the override.

## 6. The replacement: the desktop's own masters (second brief, 2026-12-19 03:35 to 04:05)

The owner said yes to replacing the green scarab and the glitter weevil. The installed desktop
re-stacked both into the library (runs `strehl-1797679372537-32704-0`, master `b387097f...`, and
`strehl-1797680081874-67276-0`, master `a057e572...`). Its masters are not the ones reviewed above
(`af2f8af5...`, `20206763...`). The lane gave the stored restoration cutoff as the cause. Evidence in
`reviews/qf-restack/tables/replacement/`; pairs in `crops/` (names `gs-*`, `gw-*`).

| Question | Verdict | In one line |
| --- | --- | --- |
| Is the cause right, and the whole difference? | CONFIRMED | Two renders with only the butterfly's stored fit reproduce both desktop masters bit for bit |
| Is the desktop's master as good? | CONFIRMED | Every counter equals the reviewed master's; desktop against reviewed lists no tile; desktop against published lists the same kinds of tile, none worse |
| Which is nearer the published strength? | Neither, in practice | The published masters were not restored at all; desktop and reviewed differ in the fine band by +0.2 % (scarab) and -1 % (weevil) |

**1. The cause, and nothing else (VERIFIED).** The two logs agree line for line on alignment (the same
in-focus census, 0.523 against 0.686 px on the scarab), the group verdicts, highlight fusion (every
count, ratio and hand-over), the glint layer and the gamut knee. They differ only in the restoration's
stored fit: reviewed green 0.768 (the harlequin seed), desktop 0.876 (`from=stack-1796590004308-2293`,
the butterfly of 12-06), and in what follows from it (target 0.53 against 0.47 px on the scarab, 0.55
against 0.50 on the weevil, and the develop's measured white). The decisive test was two renders
(candidate 20, the lane's in-focus maps through `STREHL_WARPMAP`, a private cache whose cutoff store
holds one hand-written record: that capture, focus 22 667, green 0.876 from the desktop's log;
`tables/replacement/hand-written-store-*`). Both came out bit-identical to the desktop: green scarab
`b387097f5351598a...` and glitter weevil `a057e57215da19a1...`, full SHA-256 equal (MEASURED, exit 0).
Controls: the same renders with the seeds alone gave the reviewed masters again (`af2f8af5...`,
`20206763...`). A first try failed for a reason worth knowing: candidate 20 rendering the butterfly's
12-06 capture into a fresh store does **not** measure that fit again (its own fit ran to 0.896 and it
took the harlequin seed), so the owner's record was written by an older build and cannot be remade with
today's. So the desktop's master depends on which builds have rendered which captures into the owner's
cache: the class of log entry Q16.

Where and how much (`masterdiff.py`; controls on a 2048 px crop: a sharpening puts 72 % of the
difference in the fine band with no shift and no level change; a 0.5 px shift puts 53 % in the mid band
and reads 0.41 px; a 2 % level change puts 85 % in the low band):

| Picture | Pixels differing | Largest | Energy low / mid / fine | Shift | Level change, lit tiles | Fine band desktop / reviewed |
| --- | --- | --- | --- | --- | --- | --- |
| Green scarab | 19.1 M of 58.4 M | 0.086 | 0.004 / 0.248 / 0.748 | under 0.002 px | at most 0.02 % of code | 1.001 (0.997 to 1.006) |
| Glitter weevil | 22.4 M of 58.4 M | 0.442 | 0.027 / 0.819 / 0.154 | under 0.001 px | at most 0.10 % of code | 0.993 (0.990 to 1.000) |

By brightness: on the dark ground (luma under 0.001) 6 % (scarab) and 7 to 14 % (weevil) of pixels
differ, where the restoration's noise gate leaves samples alone; on the lit subject 85 to 100 %, by up
to 1.5 to 6 % of the local level (99th percentile). The weevil's difference sits mostly in the mid band
(1 to 16 px), which on its own would look like more than restoration; the bit-identical reproduction
settles it: it is the restoration's kernel and its 2 px noise gate moving with the cutoff, and nothing
else.

**2. As good as the reviewed master (MEASURED; `tables/replacement/`).** The exports below were made
from the desktop's masters with the published recipes at the published preset (`develop`, speed 0, exit
0; in scratch only).

| Counter | Green scarab published / reviewed / desktop | Glitter weevil published / reviewed / desktop |
| --- | --- | --- |
| Pits (`pits.py`) | 934 / 0 / 0 | 417 / 0 / 0 |
| Holes (`holes.py`) | 2261 / 1 / 1 | 808 / 0 / 0 |
| Zipper x / y | box (6976,3136) 1.40/5.11, 0.97/1.21, 1.01/1.24; box (5170,2100) 1.73/2.46, 0.90/1.45, 0.92/1.46 | box (6464,2368) 6.74/7.34, 0.91/0.77, 0.91/0.80 |
| Ground corners | all four 0 codes, all zero, in every file | the same |
| Tiles listed, desktop against reviewed | 0 of 431 (largest D 0.58 codes) | 0 of 421 (largest D 1.52 codes) |
| Tiles listed, desktop against published | 160 (153 colour, 2 level, 5 keyed-ground ratios); reviewed: 160 (152, 3, 5) | 184 (122 colour, 62 level); reviewed: 207 (108, 99) |

No tile of either picture is hinted softer, speckled or noisier against the published file, as before.
Where the desktop restores harder or softer the effect is at most 1 % in the fine band. No ringing, halo
or noise was seen at the largest differences at native scale:
`crops/gs-largest-diff-reviewed-vs-desktop-2588-4380-200-T1z2.png` and
`crops/gw-largest-diff-reviewed-vs-desktop-5660-3612-200-T1z2.png`, reviewed left, desktop right: the
same picture. The flattest lit tile (the control) moves by 0.0 % on the scarab and -1 % on the weevil.

**3. Fine-detail gain against the published master** (`finegain.py`, places chosen by rule from the
reviewed master's fine-band percentiles, the flattest lit tile first as the control; cube-root luma):

| Place | Scarab reviewed / desktop over published | Weevil reviewed / desktop over published |
| --- | --- | --- |
| Flattest lit (control) | 1.151 / 1.151 at (4864,1280) | 0.872 / 0.861 at (5632,4352) |
| p50 of detail | 1.150 / 1.152 at (5120,2048) | 1.072 / 1.062 at (4608,4352) |
| p75 | 1.036 / 1.038 at (5376,2304) | 1.042 / 1.033 at (4096,3840) |
| p90 | 0.967 / 0.969 at (6144,3328) | 1.093 / 1.083 at (8704,2816) |
| p99 | 0.999 / 1.002 at (5376,3072) | 0.916 / 0.908 at (6400,2816) |

Both published renders ran with the restoration off ("colour carry is off" in their logs), so neither
re-stack is "nearer" to a published strength: both restore, and they differ from each other by 0.1 to
1.1 % of the fine band. The gains against the published file also hold the zipper's and pits' removal
(the scarab's control tile rises 15 % for that reason, its grid gone). The desktop's master is what the
owner's own desktop gives today, which is what the owner asked for. Pairs three ways (published,
reviewed, desktop): `crops/gs-typical-pub-reviewed-desktop-6656-2560-128-T4z3.png` and
`crops/gw-typical-pub-reviewed-desktop-6656-2816-128-T1z3.png`: reviewed and desktop cannot be told
apart; both are cleaner than the published file.

**4. Verdicts.** Green scarab: **safe to replace with the desktop's master**. Glitter weevil: **safe to
replace with the desktop's master**. One note for the root, not a fault of these masters: another render
of either capture in the owner's desktop will match only while the owner's cutoff store holds the same
record (Q16); the export should be made from these masters, not from a later re-stack.

Commands for this section (each exit 0): `masterdiff.py --control` and on both pairs; `decode2.py`;
`holes.py`, `pits.py`, `zippeak.py`, `tiles.py` (desktop against published and against reviewed),
`finegain.py`; two develops (`Xgs-desktop`, `Xgw-desktop`) and five renders (`Bfly1206`, `GSfit`,
`GWfit`, `GSfit2`, `GWfit2`), each under the ticket and lock with the owner away, ledger
`tables/ledger.txt`. The owner's run folders were read only; the hand-written store lived in scratch.

## Commands, exit codes and what ran

- Renders (`arms.py`, ledger `tables/ledger.txt`): 19 stack jobs, 17 with exit 0 (each named in the
  tables above, with its master's SHA-256 in the ledger), the capture's listing unchanged after each.
  Identity controls: the ladder on the render's own in-focus map gave `6816d8d2...` and the dragonfly
  `754588422...`, the lane's masters, so every arm differs from the default by its switch alone. Two
  CPU-fold renders with `STREHL_PYRAMID_WEIGHT_DUMP` (to read which frames win at the speckle) were
  stopped by the watchdog at 8.7 GB and 9.9 GB available (exit 15), the second at frame 68 of 135 with
  two decode threads, one pyramid worker and no restoration: the dump is not reachable within the memory
  rule on this capture. Not repeated.
- One develop (`Xdfly-oldmaster`, exit 0): the published dragonfly master with candidate 20.
- Build: `cargo build --release --locked -p strehl-raw --example qfr-rawdump` (exit 0, "Compiling
  strehl-raw", twice); the example is `reviews/qf-restack/rawdump.rs`, registered in
  `crates/strehl-raw/Cargo.toml`. It reads RAWs through `strehl_raw::decode` only; it is a diagnostic
  and changes no product code. Checks: `rustfmt --edition 2024 --check rawdump.rs` (exit 0) and `cargo
  clippy --locked -p strehl-raw --example qfr-rawdump --no-deps -- -D warnings` (exit 0, "Checking
  strehl-raw"); the crate's tests were not run (no product code changed). `wdump.py` (the dump reader)
  never had a complete dump to read.
- Python scripts (each exit 0): `decode.py`, `tiles.py`, `diffmap.py`, `shift.py`, `sheet.py`,
  `dots.py`, `clusters.py`, `holes.py`, `mcrop.py`, `speckle.py`, `rawsum.py`, `glintraw.py`,
  `reddots.py`, `glint3.py`; the hunt's `pits.py`, `zippeak.py` and `rv.py` run from the lane's copies.

## What was not checked

The weight dump (memory); the finer cause of the dragonfly's cluster inside highlight fusion; the
dragonfly's glow edges for the speckle's mechanism; the Web size; the desktop. The lane's harlequin and
lycorma were not re-stacked by anyone and are not judged here.

## Kept and deleted

Kept in git: this record, `reviews/qf-restack/` (scripts, tables, crops with captions, the diagnostic
example and its `[[example]]` entry in `crates/strehl-raw/Cargo.toml`). Deleted from scratch after the
numbers were recorded: every render's master and cache (6.9 GB), the decoded arrays (4.4 GB), the RAW
region dumps (114 MB), the difference maps, dot lists and look crops. Left in
`C:\strehl-scratch\impl\qf-review-restack\` (under 1 MB): the batch files, the runner's ledger and logs.
For the second brief, also deleted: the five renders' masters, the two scratch exports of the desktop's
masters, their decoded arrays and the two private caches (with the hand-written store, kept in git under
`tables/replacement/`). The worktree's `target` folder is left for the root. No key-holding file was
opened; no settings file was read (the recipes were the lane's scratch copies and the published backups;
the owner's run folders were read only).
