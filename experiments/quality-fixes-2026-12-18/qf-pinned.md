# qf-pinned: highlights clipped in every rung, drawn white (log Q17)

Lane `qf-pinned` of the quality fixes of 2026-12-18, ledger row `quality-fixes-qf-pinned-2026-12-19`. Brief: the
root's message of 2026-12-19. Worktree `C:\strehl-scratch\impl\wt\qf-pinned`, branch `impl/qf-pinned`, base main
`06310a46f`. Work ran from 07:40 to about 09:30 on 2026-12-19, the owner away at every render start (`idle.ps1`:
`idle_s` over 79 000, `wow=0`). Every render and export under a queue ticket and `gpu.lock`, 27 GB available to
start, a watchdog at 10 GB. Evidence labels as in `AGENTS.md`.

## In short

- **A gain, larger than the log expected, with one small cost.** On the green-gold scarab's capture of
  2026-12-05, `STREHL_HIGHLIGHT_PINNED_HUE=white` removes the two pink-violet patches inside the white
  specular (108 and 104 px in the HDR file) and, more visibly, the **bright green flames along the edges of
  the specular stripes**, plain at T1 in the full-size HDR file and at the Web size. The ladder capture of
  2026-12-06, whose shortest rung pins nothing, has neither: white is nearer it in 79 % of the changed
  blocks (MEASURED, below). Crops: `qf-pinned/owner-pairs/owner-1-*` and `owner-2-*`.
- **The cost:** at a few stripe edges where the true colour is partly green, white draws thin blue-violet
  rims or small lavender specks instead (the worst about 2 x 30 px; 633 new violet pixels in 250 specks, none
  of 25 px or more, against 684 violet pixels gone). Visible at zoom 4, hard to see at 1:1
  (`owner-3-*`).
- **Off is byte-identical** to candidate 20 on the GPU fold on four captures, and **the CPU preparation and
  the device preparation agree bit for bit** with white on (MEASURED). Renders with no pinned site (green
  scarab, dragonfly, butterfly) are byte-identical with white on; the ladder capture's 6 pinned samples
  change only their own neighbourhood.
- **The Checks line is built:** "highlights still clipped in the shortest exposure at N sites; colour there is
  not true", in the render's highlights line and in the desktop's highlight-groups check, from 64 sites.
  Unit-tested; not exercised in a running desktop.
- **Not shown:** a held-out capture with the defect (no other capture in hand pins its shortest rung), the
  four-shot CPU fold (rule), timings (rule), the desktop exercise.

## 1. The defect today (rule 57)

Input: `D:\StrehlCaptures\stack-1796516720085-650` (2026-12-05), candidate 20's engine (main equals it), the
owner's render settings and published recipe and HDR preset, as qf-restack rendered and exported it (master
`3e15e96f...`, HDR file `2db2400a...`, `C:\strehl-scratch\impl\restack\green-gold-scarab\`). My own build
with the switch unset reproduced the master (section 3).

**Violet inside white** (`scripts/violet.py`: largest channel at least reference white, green under 0.85 of
both red and blue; 8-connected components). Control first: a planted 120 px violet patch inside a 6.7 x white
plateau is found exactly; a violet glint under the level and a near-neutral bright patch are not
(`tables/violet-control.tsv`, PASS). MEASURED:

| Picture | Violet px | Components | 9 px or more | 50 px or more | Largest |
| --- | --- | --- | --- | --- | --- |
| Master, off | 1261 | 247 | 32 | 2 | 111 px at (4849, 4809), 105 px at (4907, 4576) |
| HDR file, off | 2309 | 475 | 56 | 4 | 108 px at (4849, 4809), 104 px at (4907, 4576) |
| Web size (emulated), off | 61 | 25 | 0 | 0 | 8 px at (1314, 1225) |

At T1 the patches are white (the tone rolls them into white); at T3, how an HDR screen with about 4 x
headroom shows them, they are lilac blotches (`crops/defect-hdr-4770-4730-160-T3z3.png`); at the Web size a
faint pink dot (`crops/defect-web-*`). **The larger defect, found here:** bright green flames along both
edges of the white stripes, plain at T1 at full size and at the Web size (`owner-1`, `owner-2`, left
panels). The ladder capture of 2026-12-06 has no flames at the same places (right panels).

**The pinned sites.** The engine's own count (render log, highlights line): 3 251 229 fused samples whose
companion sample is near its own pin over the 135 frames of the main pass, 405 895 over the 17 of the
lateral-colour preview; the hunt's review counted 152 of 155 frames with 64 or more (qf-restack's
`highlight-report.jsonl` agrees: 132 of the main pass's 135, up to 32 903 a frame). Where they reach the
picture is the map of what white changes (`crops/map-master-change-0.01-x8.png`): the specular stripes on
the elytra and the pronotum's highlight, 0.33 % of the master's pixels by 0.01 of white or more.

## 2. The code (commit `f4f7e3830`)

`STREHL_HIGHLIGHT_PINNED_HUE`, default unset or `off`: byte-identical. `white`: at a photosite where any
colour's companion sample reaches the companion's pin (`companion_pin`, 0.98 of the full scale, times the
ladder's top), every colour of that photosite blends **one white-balanced level, the largest of its colours'
white-balanced samples** (each colour then `level / gain`). Anything else fails the render. The counts (`c[4]`
and the others) keep their meaning: they count each colour's own sample.

Why white-balanced and not "the pin in every colour" taken literally: equal raw samples are not white. Red and
blue carry gains of about 2.6 and 1.6, so equal raw values render magenta wherever the fold leaves them under
the develop clip (`color.rs` `clip_highlights` acts only on a channel at its ceiling). ARGUED from the code;
the literal form was not rendered.

A photosite's colours: with colour carry (the owner's settings) a CFA site and its two carried planes
(planes 0/4/5, 1/6/7, 2/8/9, 3/10/11); without, the quad's four sites.

- `crates/strehl-cli/src/highlight-fusion.rs`: the switch (`pinned_hue`, read once), the groups
  (`pinned_group`), the value (`pinned_white`, `pinned_largest`). In `Fusion::apply_planes`, with white, the
  native sites' companion samples and coverage are kept until the carried channels are in hand, then every
  plane blends; off takes exactly the old path. The still-clipped count (`still_clipped`, from 64 summed
  samples) and its words.
- `crates/strehl-gpu/src/fold.wgsl`: a kernel `hl_pin_max` stores each photosite's largest raw and
  white-balanced companion samples, plane by plane, in two level-0 planes after `w2`; `hl_blend`'s flag 8
  reads them. `lib.rs`: the two planes are allocated only with white; with white the dispatches go photosite
  by photosite (maxima, then the blends); off records exactly the old dispatches. `strict.rs`: the entry
  point.
- `merge_cmd.rs`: the flag passed to the device (`Companion::pinned_white`).
- The report: `ui-progress.rs` adds `clipped=N` (and `clipped_hue=white`) to `event=highlights`; the desktop
  (`strehl-ui` `pipeline.rs` `HighlightUse`) appends the sentence to the check's line and shows it as a
  warning (`app-station-capture.rs`, `clean()`); the render's highlights line ends with the same sentence.
- `scripts/check-defaults.py` declares the switch (undeclared back to the base's 14).

Agreement by construction (VERIFIED by reading): each side computes the companion sample as before (the
existing parity); the maxima take the same values (the device writes 0 for a native site without coverage,
which the CPU skips; that cannot change a maximum that reaches the pin); `level * inv` on both sides with
`inv = 1.0 / gain[c]` from `wb_gains` of the companion's member 1. Measured in section 3.

## 3. Proofs (MEASURED; `tables/ledger.txt`, every render exit 0, each capture's listing unchanged)

Build A, the renders: `cargo build --locked --release -p strehl-cli --bin strehl -p strehl-ui --bin strehl-ui`
(exit 0, "Compiling strehl-gpu / strehl-cli / strehl-ui"; `scripts/build.sh`), `strehl.exe` SHA-256
`42e25368e143264a...`, the tree of `f4f7e3830` without its last edit, a type alias (`WhiteBlend`) that clippy
asked for. Build B from `f4f7e3830` itself: section 7. GPU fold; the integration's four-shot environment as
qf-restack ran it (`scripts/run.py`), private cache and `LOCALAPPDATA`, `STREHL_DECODE_THREADS=4`,
`STREHL_READ_AHEAD_MB=2048`, `STREHL_PYRAMID_WORKERS=2`; alignment pinned to the S4 map candidate 20's own
render solved (`MAP_FROM`, which reproduces those masters bit for bit, `reviews/qf-restack.md` section 5).

| Capture | Arm | Master | Against |
| --- | --- | --- | --- |
| green-gold scarab 12-05 (`stack-1796516720085-650`) | unset | `3e15e96f0d2c5e6d` | candidate 20: **equal** |
| the same | white, device preparation | `025e6fcb25ac74eb` | differs (the switch acts) |
| the same | white, CPU preparation (`STREHL_GPU_PREP=off`, log "preparation: CPU") | `025e6fcb25ac74eb` | the device preparation: **equal** |
| green scarab (`stack-1796268703331-23913`, fused at ratio 79-82, 0 pinned) | unset / white | `af2f8af5f5405132` both | candidate 20: **equal** |
| dragonfly (`stack-1795713444768-14989`, fused at ratio 50, 0 pinned) | unset / white | `754588422a1482eb` both | candidate 20: **equal** |
| glitter weevil (`stack-1795460665629-8651`, no highlight groups) | unset | `20206763fa66fb21` | candidate 20: **equal** |
| butterfly ladder (`stack-1796648455445-2293`, 0 pinned) | unset (own solve) / white (its map) | `542524b15043f69c` both | each other: **equal** |
| green-gold scarab ladder 12-06 (`stack-1796555766941-2293`, 6 pinned samples) | white | `7cecdca300d651c6` | candidate 20's `6816d8d2`: differs only near the 6 (below) |

The CPU-preparation row's control: the white master differs from off, so a preparation that ignored the
switch would have matched off, not white. The four-shot CPU fold was not run (rule); the fold itself is not
touched by the change (only the preparation's blend), so the CPU fold's parity rests on the existing fold
parity (ARGUED). A first CPU-preparation try and a first green scarab render were stopped by the watchdog
(9.9 GB available) while my own test suite ran beside them; both were run again alone.

**The ladder capture, 6 pinned samples** (`tables/diff-master-ladder-off-vs-white*.txt`): 644 master pixels
change by 0.001 of white or more, in two components of 331 and 214 px at (4900..4924, 4616..4636) and
(4865..4884, 4668..4689), 20 to 34 x white deep inside the stripe; elsewhere at most 0.0011 in the next tile
and 1e-6 or less beyond (the fold's coarse bands). No visible difference at T3 x4
(`crops/m-ladder-4850-4590-100-T3z4-off-white.png`).

**Tests** (`scripts/checks.sh`, `--locked`, lean environment, every `STREHL_*` unset; build A's tree):
`strehl-gpu` exit 0 (with the two new tests: the photosite groups, and the shader compiling with
`hl_pin_max` at its kernel's index); `strehl-cli` lib 702 passed, 13 failed, 37 ignored: the 13 are the base's
private controls (`m194f`, `m194g`, `native-green-probe`, `native-parallel-writeback`), the five new or
changed tests pass (`the_pinned_hue_switch_is_off_unless_white_and_refuses_anything_else`,
`a_pinned_group_is_one_photosites_three_colours`, `white_replaces_only_where_a_colour_pins_and_is_neutral`,
`still_clipped_sites_are_counted_from_sixty_four_and_named`, `the_checks_lines_are_tokens`). Clippy
`strehl-gpu` exit 0; `strehl-cli` 38 errors against the base's 37, the one new a type-complexity at my
blend closure, fixed in `f4f7e3830` (section 7 re-checks). `cargo fmt --check`: `strehl-gpu` clean,
`strehl-cli` exit 1 with only the base's hunks (none in the touched files; `rustfmt --check` of each touched
file clean). The `strehl-ui` suite: section 7.

## 4. The finished pictures: off against white (12-05 capture)

White master exported with the published recipe and preset (`strehl develop --hdr --color-space rec2020
--quality 100 --speed 2`, exit 0, `exports/ggs-white-HDR.avif` in scratch, SHA-256 `0a64721e...`); the off file
is qf-restack's from the same master as mine. Web size: the hunt's `web.py` emulation (Mitchell to 2546 px and
the preset's output sharpening, no AV1 step; DERIVED; its control against an owner's Web file reads rms 12.5
codes, `reviews/qf-fusion.md` section F). The ladder file (qf-restack's, candidate 20) as a third panel. Crops
and captions in `qf-pinned/`; all seen.

- **Violet patches:** gone (`crops/hdr-4770-4730-*`, `hdr-4840-4520-*`). Violet in the HDR file: 2309 px,
  56 components of 9 px or more, 4 of 50 or more -> 2250, 65, 3 (the largest left is 89 px at (4318, 4682),
  at 1.5 x white, unchanged by the switch); master 1261 / 32 / 2 -> 868 / 26 / 0; Web 61 -> 50 px.
- **Green flames:** gone at T1 in the HDR file and at the Web size (`owner-1`, `owner-2`); the pronotum's
  highlight loses its yellow-green cast and a bright green spot in a dark gap (`hdr-4500-1950-*`,
  `hdr-4550-2030-*`). The ladder agrees in each.
- **Transition from pinned to unpinned sites:** no hard rim and no step in level at the stripe edges I looked
  at (`hdr-4880-4560-96-T3z4-*`); no flat white blob: the white keeps its texture, because the fold mixes
  frames and only pinned photosites are set.
- **The cost:** a thin blue-violet rim where the ladder shows a green-yellow edge (`owner-3`, (5338,
  4762..4790)); lavender along some stripe edges where off is green-yellow (`hdr-4303-4545-*`: the ladder is
  lavender at part of it, green further right); a few new magenta specks (`hdr-4893-4730-*`, 22 px).
  `scripts/violetnew.py` (violet at 0.3 of white or more, new if no violet within 2 px in the other file):
  684 violet px gone (16 components of 9 px or more, 4 of 25 or more: the two patches among them), 633 new
  (250 components, 10 of 9 px or more, none of 25 or more).

**Against the ladder capture** (`scripts/truth.py`, `tables/truth-ggs-hdr-lum0.1.txt`): per 128 px tile the
ladder's best integer shift (+-8 px about (7, 11)) on luma; then 16 px blocks where off and white differ by
more than 8 codes on average; block-mean colour in linear Rec.709. Blocks whose ladder luma is 0.1 of white or
more: 1609; **white nearer the ladder in chroma in 78.6 %**; chroma distance median 0.408 -> 0.196 (log2 R/G
plus log2 B/G); luma over the ladder median 0.896 -> 0.952. By level (all 2892 blocks): dim glow (0.03-0.1 of
white) white nearer in luma 91 % and chroma 94 %; under 0.01 of white chroma is noise (59 %). The worst
blocks for white are owner-3's rim. **How it can be fooled:** the ladder is another capture (other noise,
focus steps, framing that varies by a few px), and its own fused stripe at 40 x white lifts its dim
neighbourhood through the fold (`reviews/qf-restack.md` section 3), so "nearer in the dim glow" may partly be
the same mechanism, not truth. In dark blocks the measure flags noise (`hdr-4260-2020-*`: no visible
difference); the luma floor removes them. No planted control was run for this measure.

## 5. Whole-frame audit

**12-05 capture, HDR file** (`scripts/diffmap.py export`, control: 56 planted changed pixels found exactly,
a 3-code change not, PASS): **5.48 % of the pixels move by 4 codes or more** (3 299 659 of 60 217 344).
Where (`scripts/attrib.py`, `tables/attrib-ggs-hdr.txt`; `crops/map-hdr-export-change-4codes-density-x8.png`):

- 1.04 % of the frame within 32 px of a master change of 0.01 of white or more (the stripes and the
  pronotum's highlight): the gain above, and the cost.
- 4.44 % elsewhere, of which a fifth under PQ code 64 (the unkeyed ground and deep shadow, invisible: a dark
  tile at +4 stops shows nothing, `hdr-6080-2780-256-T2z1-*`, not kept in git). The rest is the dim glow
  around the stripes, brighter by 2 to 30 % (tile (5632, 4608) +12 %), nearer the ladder as above. Mean
  signed change of those pixels +2.1 G, +3.8 B codes.
- Why elsewhere at all (MEASURED from the logs): the switch also changes the lateral-colour preview, from
  which the render measures its colour refinement (red shift (+0.058, -0.075) -> (+0.057, -0.079) px, 276 of
  282 tiles -> 278 of 281), the restoration's reference tiles (237 -> 239) and the tone subject's white (0.4357
  -> 0.4307). So every master pixel changes a little (98 % of them, by at most 2e-5 of white away from the
  highlights), and the AV1 coder turns some of that into codes. This cascade belongs to the switch: it is what
  a render with it on gives.

**Web size (emulated):** 3.19 % of its pixels move by 4 codes or more, in 28 of its 256 px tiles, the
largest component the stripes at (1158..1460, 1044..1454) (`tables/diff-export-ggs-web.txt`). No coder in the
emulation, so no scatter.

**Captures I did not tune on.** Nothing was tuned: the rule has no parameter but the existing pin. No other
capture in hand pins its shortest rung (the hunt's review: 0 or 1 site on every other render), so the
held-out audit is the controls: green scarab, dragonfly and butterfly with white are **byte-identical**
masters (0 changed pixels, so 0 % of any export), and the ladder capture changes 644 master pixels at its 6
pinned samples only.

**The log's controls:** the butterfly's real violet glints and the dragonfly's blue eye and cyan glints do
not move (byte-identical masters, MEASURED); the blue glints beside the pronotum's highlight on the 12-05
capture are unchanged (`hdr-4500-1950-*`, seen). A unit test holds a violet glint with nothing pinned and a
colour just under the pin unchanged.

## 6. The Checks line

Built, small (section 2): the render's highlights line ends with "highlights still clipped in the shortest
exposure at 3251192 sites; colour there is not true (drawn white, STREHL_HIGHLIGHT_PINNED_HUE=white)" on the
12-05 capture (white render; the off render's count is 3 251 229, the 37 fewer being the changed colour
refinement's different pulls); `event=highlights planes=135 used=135 clipped=3251192 clipped_hue=white`. Given
the off render's event, the desktop's highlight-groups line reads "Used on 135 of 135 planes; highlights still
clipped in the shortest exposure at 3251229 sites; colour there is not true" and turns to the warning colour
(unit test `the_highlight_groups_use_is_reported_for_the_checks`); with white it ends "(drawn white)". From 64
summed samples, so the ladder capture's 6 say nothing. **The line is not behind the switch:** the off render
of the 12-05 capture says it too (`clipped=3251229`, MEASURED from its log), so as built it is a report change
on by default (no pixel changes; masters byte-identical, section 3). It changes what the owner sees in the
desktop, so whether it ships on is the root's decision; gating it behind the switch is a one-line change in
`report_use` and `summary_of`. **Not exercised in a running desktop** (it would need
a stack rendered inside a scratch desktop session); the parse and the words are unit-tested only. "Sites" is
the engine's word (samples summed over planes and frames), not picture pixels: the owner may find the number
large. A plainer count (planes, or picture area) is a wording choice for the root.

## 7. Build B, final checks

Build B: `scripts/build.sh` on `f4f7e3830` (exit 0, "Compiling strehl-cli / strehl-ui"), `strehl.exe` SHA-256
`3d935aa4d472b21c...`, version line `f4f7e38307cf`. Re-rendered on the 12-05 capture, same procedure (MEASURED):
unset `3e15e96f0d2c5e6d` (candidate 20: equal), white `025e6fcb25ac74eb` (build A: equal). The other rows of
section 3 were not re-run with build B; the edit between A and B is a type alias (ARGUED to change no code).

Checks on `f4f7e3830` (`scripts/checks2.sh`, MEASURED; logs not kept in git, exits in
`tables/checks2/exits.txt`): `cargo clippy -p strehl-cli` exit 101 with 37 errors, the base's count, none in a
touched file (the type-complexity one is gone); `cargo fmt -p strehl-cli --check` exit 1 with only the base's
hunks (none in a touched file); `cargo test -p strehl-ui` exit 0, 2042 passed, 65 ignored, with
`the_highlight_groups_use_is_reported_for_the_checks` (the new parse and words); `cargo clippy -p strehl-ui`
exit 0; `cargo fmt -p strehl-ui --check` exit 0.

## 8. Not checked

- A capture other than 12-05 with highlights pinned in every rung: none in hand.
- The four-shot CPU fold with white (rule); timings (rule); peak memory with white beyond the render
  watchdog's readings (CPU preparation peaked at 33.1 GB private, device 30.5 GB, off 31.5 GB).
- The real AV1 Web file (only the emulation) and the desktop's Export; the gain-map file.
- The Checks line in a running desktop.
- The literal "pin in every colour" (equal raw samples), argued magenta, not rendered.
- A narrow feather variant: not built. Nothing showed a hard rim it would soften; the cost seen (blue-violet
  rims at green edges) comes from the true colour being green, which no feather of white restores.

## 9. Three weakest points, for the reviewer

1. **The reference is another capture.** "White is nearer the truth" rests on the 12-06 ladder capture, whose
   own fused stripe lifts its dim glow through the fold; the chroma comparison in bright blocks is the
   stronger half, the luma in the glow the weaker. Attack with the ladder's raw 1/125 s rung itself at the
   stripe edges (the colour there without any fold).
2. **The cascade.** Through the preview's colour refinement, the restoration's tiles and the tone subject,
   the switch moves every master pixel a little and 4.4 % of the HDR file's pixels by 4 codes or more away
   from the highlights. I read those as invisible or toward the ladder; check the glow brightening (+12 to
   +30 %) beside the stripes against the published file by eye, and whether it reads as a halo.
3. **The cost may be under-counted.** I looked at the worst blocks of one measure and the largest new violet
   components; thin blue-violet rims at green edges are hard to count by colour test (they are blue as much as
   violet). A rim counter on the HDR file at T1 would settle it.

## Kept and deleted

- In git: this record; `qf-pinned/` (three owner crops, 14 crops and two maps, `captions.txt`, `tables/`,
  `scripts/` with the batch files). Scripts reused unchanged and not copied: `rv.py` (qf-restack's
  `scripts/`), `web.py` and `atlas.py` (`quality-hunt-2026-12-18/qh-atlas/scripts/`).
- Kept in scratch `C:\strehl-scratch\impl\qf-pinned\` for the reviewer: the white master of the 12-05 capture
  (`work/ggs-white/out/master.tiff`), the ladder capture's white master (`work/ladder-white/out/`), the white
  HDR file (`exports/ggs-white-HDR.avif`), the decoded arrays (`npy/`), every render's log, journal and map.
- Deleted: the masters equal to candidate 20's or to each other (12-05 off, CPU preparation, green scarab,
  dragonfly, weevil, butterfly both), every render's `result.tiff` and cache.
- No key-holding file was opened; no settings file was read (the recipes were qf-restack's scratch copies). No
  desktop was started. A directory listing of `C:\strehl-scratch\impl\restack\*\` showed the names of the
  subfolders of `published-backup` once, by a glob; nothing in it was opened.

## After the review (fix round, 2026-12-19, 10:20 to about 12:00)

The review (`reviews/qf-pinned.md` on `impl/qf-review-pinned`, record `4ef34a936`) confirmed the gain on the 12-05
picture and corrected two of my statements above. **The worst rim** is not 2 x 30 px: it runs about 190 px along the
left edge of the right-hand stripe, in four components. **The change outside the stripes** is mostly a 1.2 %
brightening of the whole picture, because the tone subject's white moves (0.4357 to 0.4307); it is not the knock-on
I described. The root's five items, each answered below. Evidence and crops in
[qf-pinned/after-review/](qf-pinned/after-review/). Builds: C (`target\release\strehl.exe`, SHA-256
`19a34dc7d5d9102f...`, frozen as `C:\strehl-scratch\impl\qf-pinned\builds\final\strehl.exe`). Build C was made
from the working tree before the three commits, so its version line reads `2036fe231771-dirty`; every touched
file equals head `2e128cbb2` (VERIFIED by comparing the files, line endings aside). Every render ran on the GPU
fold with the round's limits and candidate 20's own alignment maps, under the queue and lock.

### 1. Holding the picture's measurements at off's: two of three held, the tone not

Commit `830a4b468`. **Measured before the replacement:** the lateral-colour preview now blends as off whatever the
switch says (`plan_for`: `lift` reads as off while `ca_preview_active()`). With `lift` on the 12-05 capture, the
refinement (red (+0.058, -0.075) px, scale +302.5 ppm, 276 of 282 tiles), the 668 predicted reference tiles and the
237 captured tiles equal off's to the digit (MEASURED, `work/ggs-lift1/stack.log` against `ggs-off-C`).

So the master now differs only through the fold, within about 500 px of the stripes
(`tables/rings-masters-off-lift.txt`, `scripts/rings.py`; control: a master against itself reads no change):

| Distance from the core change | Share of frame | Master px moved by 1e-4 / 1e-3 of white | HDR file px moved by 4 codes or more: as rendered / with off's tone |
| --- | --- | --- | --- |
| 0-16 px | 1.4 % | 63 % / 48 % | 46.9 % / 41.8 % |
| 16-128 px | 3.9 % | 52 % / 25 % | 32.2 % / 26.3 % |
| 128-256 px | 4.6 % | 46 % / 7.4 % | 21.2 % / 12.8 % |
| 256-512 px | 9.7 % | 10.8 % / 0.01 % | 9.7 % / 5.5 % |
| 512-1024 px | 21.9 % | 0.0018 % / 0 | 2.40 % / **0.44 %** |
| beyond 1024 px | 58.6 % | 0.0001 % / 0 | 0.61 % / **0.12 %** |

**The tone subject's white still moves:** 0.43570 (off) to 0.43095 with `lift`, -1.09 %. It is measured on the main
pass's own picture. "With off's tone" is the `lift` master with off's `DisplayBaseline` written into its TIFF
description: same length, black and white only, nothing else changed (`work/ggs-lift-offtone`), developed with the
published recipe (`exports/ggs-lift-offtone-HDR.avif`). **Separating the coder's scatter:** beyond 512 px the
masters are equal to within 1e-4 of white at all but 0.0018 % of pixels. So what the HDR file still moves there
with the tone held, 0.44 % and 0.12 %, is the AV1 coder (MEASURED). The review's own uncoded control read 0.69 %
beyond 1024 px for white with the tone and preview moving. **With the tone held, the line is met; as built, it is
not:** 2.40 % and 0.61 % move beyond 512 px, the tone's share.

Why the tone moves (MEASURED counts, ARGUED cause): the diffuse top is the 99.9th percentile of the subject's
brightest colour after the highlight set-aside, about the brightest 4 000 quads. Within 16 px of the change, 33 274
quads lie over off's diffuse top (0.37034) in off and 31 993 with `lift`; elsewhere 9 428 against 9 417. The
quads that leave the top are the green flames. The tone's set-aside does not take them as highlights, because the
fold left them under 0.95 of the base pin, so off's tone is raised in part by the defect itself.

Holding the tone exactly at off's value means measuring it on the off picture, which a `lift` render does not
fold. "Leave those sites out" cannot reach off's value either: off's percentile counts the flames, and any set-aside
in the `lift` arm alone removes more bright quads, not fewer. A set-aside in both arms changes off. The honest
routes:
- (a) accept the shift: 1.1 % brighter, under a side-by-side threshold (the review's reading);
- (b) a second, off fold for the measurement only: about doubles the render with the switch on, not built;
- (c) a tone change for every render (setting aside quads near fused pinned light in both arms): its own lane,
  because off would move.

**The root's decision (11:31 on 12-19): accept the 1.09 %.** The measurement follows the corrected picture, off's
value is raised by the flames, and an exact hold would double the render or move off. No second fold and no tone
change.

### 2. A guard for saturated glints: `lift` adopted, `white` removed

Commit `ddd0ed2c2`. `STREHL_HIGHLIGHT_PINNED_HUE=lift` is the one value (`white` now fails like any unknown value).
Where a photosite triggers as before (a colour's companion sample at its pin), each colour whose own sample is at
0.9 of the pin or more is raised to the photosite's largest white-balanced level, divided by its own gain, and never
lowered. A colour under that share keeps its sample.

Where it differs from white: white set every colour to that level. On a saturated glint whose dominant colour clips
in every rung, that colour is already the largest, so lift changes nothing and the glint keeps its hue, where white
drew it grey. On the 12-05 scarab the pinned green rises to the level red and blue reach, and red and blue keep
their samples: near neutral, as white. The 0.9 share is the reviewer's, not tuned. A misspelt value now fails at
the render's start, also on a capture without highlight groups (review defect 2).

- **Unit test** (`lift_raises_only_clipped_colours_and_keeps_saturated_glints`, numbers with gains 2.6 / 1 / 1.6),
  each passing:
  - the scarab's case (log2 R/G +0.23, B/G +0.40) goes to (-0.17, 0.00);
  - a blue glint (raw 0.10 / 0.30 / 0.995 of full) and a saturated green glint are unchanged;
  - a violet glint with red and blue over the pin keeps red and green, and blue rises to red's balanced level, so
    it stays violet and is not desaturated;
  - a real violet glint with nothing clipped is unchanged;
  - a colour at exactly 0.9 of the pin rises, one under it does not;
  - nothing is ever lowered.
- **Real-frame test: not done.** No capture in hand clips a saturated glint in every rung (the review's corpus: only
  the 12-05 capture pins). Planting one would mean rewriting RAW samples of a companion. I judged that not an
  honest plant within this round.
- **On the 12-05 picture, equal to white or better** (MEASURED, master `e102666a...`, HDR file `ac2498cf...`, Web
  emulated):

  | Measure | Off | White | Lift |
  | --- | --- | --- | --- |
  | Violet px in the master (of 50 px or more) | 1261 (2) | 868 (0) | 900 (0) |
  | Violet px in the HDR file (of 50 px or more) | 2309 (4) | 2250 (3) | 2296 (3) |
  | Violet px at the Web size | 61 | 50 | 49 |
  | Changed blocks nearer the ladder in chroma, chroma distance median | - | 78.6 %, 0.408 -> 0.196 | **92.1 %, 0.472 -> 0.140** |

  The violet left over 50 px in the files is the 89 px place at (4318, 4682), 1.5 x white, which no arm changes.
  The flames and patches are gone at both sizes (`after-review/crops/lift-gain-hdr-*`, `lift-gain-web-*`,
  `lift-violet-hdr-*`, seen). Lift's better ladder score is mostly the held preview: fewer blocks move by chance.

### 3. The Checks sentence

Commit `2e128cbb2`. It now counts focal planes. A plane is still clipped when its fused frame holds 256 or more
samples near the companion's own pin: samples are counted per colour plane, so that is about 64 quads, the
capture's own reaction threshold (log Q8, `REACT_MIN_SITES`). "Sites" is gone. On the 12-05 capture the line
reads "highlights still clipped in the shortest exposure on 135 planes (1 to 135); colour there is not true",
with "(clipped colours lifted, STREHL_HIGHLIGHT_PINNED_HUE=lift)" under `lift` (MEASURED, render logs).
`event=highlights` carries `clipped_planes=135 clipped_first=1 clipped_last=135` (and `clipped_hue=lift`). The
ladder capture (6 samples in the whole stack) and every capture without pinned sites say nothing.

The owner can act on it: every plane, so the shortest rung was too long for the whole subject. Unit tests:
- the count: nothing from 4, 2 and 255 samples, one plane from 256, three planes named first to last;
- the words;
- the tokens;
- the desktop's parse: words, warning colour, and the first build's `clipped=` and a malformed span read as
  nothing.

**Still unverified in a running desktop.** The sentence shows only in the capture panel after a stack of a capture
just received, so a scratch desktop cannot show it without a capture from the rig (the review read the same in
the code).

### 4. The rims, mapped again with lift

`scripts/rims.py`, the reviewer's counter, unchanged but for its import path. Its control repeats the review's:
233 of 240 planted found, and off against itself gives 0 new and 0 gone. Cool pixels (luma at least 0.25 of white,
blue at least 1.2 x green) in the HDR file (MEASURED, `tables/rims-hdr-lift-lum0.25.txt`):

| Arm | Cool px | New against off (components, of 9 / 25 / 60 px or more) | Gone |
| --- | --- | --- | --- |
| White (the review) | 18 564 | 2264 (558, 54, 10, 5) | 968 |
| Lift | 18 547 | 2215 (582, 60, 9, 4) | 983 |
| Lift, Web size | 914 (off 709) | 165 (86, 1, 0, 0) | 62 |

The guard does not change the rims: the same four components along x 5345 to 5365, y 4728 to 4921 (102, 88, 62 and
31 px), and the lavender at x 4327 to 4334. The review's 74 % also-blue-in-the-ladder was measured on white; lift
was not re-measured against the ladder (ARGUED from equal counts and places). Crop of the worst:
`after-review/crops/lift-rim-hdr-5290-4720-200-T1z2-off-lift-ladder.png`. Off draws a green-yellow edge, lift a blue
edge with a lavender tint, the ladder a green-yellow edge: a cost, faint at 1:1.

### 5. Proofs with the final code (GPU fold; MEASURED; `tables/ledger.txt`, exit 0 each, listings unchanged)

| Capture | Arm | Master | Against |
| --- | --- | --- | --- |
| green-gold scarab 12-05 | off | `3e15e96f0d2c5e6d` | candidate 20: equal |
| green scarab | off | `af2f8af5f5405132` | candidate 20: equal |
| glitter weevil | off | `20206763fa66fb21` | candidate 20: equal |
| green scarab (0 pinned) | lift | `af2f8af5f5405132` | equal to off |
| dragonfly (0 pinned) | lift | `754588422a1482eb` | equal to off |
| butterfly ladder (0 pinned) | lift | `542524b15043f69c` | equal to off |
| 12-05 | lift, device preparation | `e102666adb2c25ca` | |
| 12-05 | lift, CPU preparation (`STREHL_GPU_PREP=off`) | `e102666adb2c25ca` | the device's: equal |
| 12-05, region repair (the review's recipe, planes 97..111; colour carry off, so the quad groups) | lift | `10929009055ff6f5`, exit 0 | renders; the Checks line as above |
| 12-05, lean limits and restoration off (for the CPU fold) | off / lift | `91beeb3103a076fb` / `4a3d19ce85fb334f` | the CPU fold's references |

Exports of the final form, kept for the reviewer:
- the HDR file `C:\strehl-scratch\impl\qf-pinned\exports\ggs-lift-HDR.avif` (SHA-256 `ac2498cf...`, the
  published recipe, speed 2);
- the Web emulation `npy\ggs-lift-web.png`;
- the off-tone HDR file `exports\ggs-lift-offtone-HDR.avif` (`14005709...`);
- the master `work\ggs-lift1\out\master.tiff`.

Checks (`scripts/checks3.sh` on the final tree, lean environment, `--locked`, every `STREHL_*` unset; MEASURED,
exits in `after-review/tables/checks3/exits.txt`):
- `strehl-gpu`: tests exit 0, 9 passed (the two lane tests); clippy 0; fmt 0.
- `strehl-cli`: lib tests 702 passed and 13 failed, only the base's private controls (`m194f`, `m194g`,
  `native-green-probe`, `native-parallel-writeback`); the five lane tests pass. Clippy 37 errors and fmt exit 1:
  the base's, none in a touched file.
- `strehl-ui`: tests exit 0, 2042 passed, with the desktop parse test; clippy 0; fmt 0.

### Owed: the four-shot CPU fold

Not run (the root's rule). Runner: `C:\strehl-scratch\impl\qf-pinned\scripts\cpufold.py` with
`scripts\b-cpufold.txt` (copies in `after-review/scripts/`):

```
python -I C:\strehl-scratch\impl\qf-pinned\scripts\cpufold.py C:\strehl-scratch\impl\qf-pinned\scripts\b-cpufold.txt
```

Its rules:
- It starts a job only while `quiet.flag` exists.
- It queues a ticket and takes `gpu.lock`, and needs 27 GB available, `idle_s` 300 or more and `wow=0`.
- The watchdog stops at `QFP_KILL_UNDER` GB, default 10.

Three arms on the 12-05 capture, at lane qf-fusion's lean limits (read-ahead 512 MiB, 2 decoders, 1 pyramid
worker, restoration off) on candidate 20's map, `STREHL_GPU_FOLD=off`:
- candidate 20, off;
- the frozen build C, off;
- build C, lift.

Expected: the first two equal `91beeb31...` (off on the GPU fold at the same settings), and the third equals
`4a3d19ce...`.

### Commits of this round

- `ddd0ed2c2`: lift.
- `830a4b468`: the preview held.
- `2e128cbb2`: the Checks planes.
- The record commit follows.

The three code commits were cut from one tree by `scripts/split.py`: block by block, each intermediate file
written out and committed by path. Only the head was built and tested.

### The CPU fold proof: not run, the owner came back (11:41 on 12-19)

The root set the quiet flag at 11:31 and the 5 GB stop for these runs. The runner (now also waiting until no `cargo`
or `rustc` runs, and noting the probe at each start) took the queue and the lock at 11:31:41. It waited first for
another lane's build to end (three build processes, gone by 11:38), then for the owner's absence. At 11:41 the probe
read `idle_s` 0 to 1 four times over a minute (wow 0): the owner was back. No arm had started. The lane stopped its
own runner (by process id), removed its lock and ticket, and reported (`after-review/tables/ledger-cpufold.txt`). The
proof is still owed, with the same runner and arms.

### The re-review's lift defect, fixed (14:00 to 15:00 on 12-19)

The re-review ("After the fix round", section 1, `tables/after-lift-cases.txt` on `impl/qf-review-pinned` at
`967bd1e12`) found that lift raised a second bright colour of a saturated glint to its clipped first one: a colour
that was itself clipped, or a true reading at 0.90 to 0.98 of the pin, both count as at the share. An orange glint
clipped in every rung turned yellow (green x 1.8 to 1.9), a deep blue one cyan (green x 2.6 to 2.8). My unit test
never put a second colour at or over the share.

**The fix** (commit `982eec951`, the reviewer's rule): a clipped colour (at 0.9 of the pin or more) is raised only to
the largest white-balanced level among the photosite's colours under that share. A clipped colour is at least as
bright as what the photosite measured truly, and nothing more is known. When every colour is clipped there is no
such level: each rises to the largest balanced level, so the site is drawn white, its only lower bound, as the
first lift drew it. A colour under the share is never touched, and nothing is lowered.
- **Sound?** The all-clipped case is the one place the rule needs a fallback. Without it, a fully clipped site
  would keep off's violet or green cast. With it, the fallback gives exactly what both earlier builds gave on the
  12-05 core's fully clipped sites.
- **CPU:** `pinned_largest` also keeps the unclipped level, `LIFT_NONE` (-1e30) for none; `pinned_lift` uses it, or
  the largest when it is none.
- **Device:** `hl_pin_max` keeps the same level in a third plane after `w2` (-1e30 for a clipped colour and for a
  native site without a sample, which the CPU skips), and `hl_blend` reads it. The lift arm allocates one more
  level-0 plane; off records exactly the old dispatches.

**1. Unit test** (`lift_raises_only_clipped_colours_and_keeps_saturated_glints`; raw samples in units of the full
scale, gains 2.6 / 1 / 1.6, companion pin 0.98): each passes.

| Case | Raw R, G, B | First lift | Fixed lift |
| --- | --- | --- | --- |
| Red-orange, red and green clipped | 1.0, 1.0, 0.10 | green to red's level: yellow | unchanged |
| Deep blue, blue and green clipped | 0.05, 1.0, 1.0 | green to blue's level: cyan | unchanged |
| Orange, red clipped, green true at 0.93 of the pin | 1.0, 0.911, 0.05 | yellow | unchanged |
| Blue, blue clipped, green true at 0.92 of the pin | 0.03, 0.902, 1.0 | cyan-white | unchanged |
| Every colour clipped | 1.0, 0.99, 0.985 | white | white (log2 R/G, B/G within 1e-5 of 0) |
| 12-05, green pinned, red and blue true | log2 R/G +0.23, B/G +0.40 | green to blue's level | the same |
| 12-05 brightest, green and blue clipped, red true | 0.62, 1.0, 0.98 | both to blue's level | both to red's level, where higher |
| Violet, red and blue clipped | 0.99, 0.30, 0.995 | blue to red's level | unchanged (off's violet) |
| The share's edge: red at the share / just under it, green pinned | 0.882 / 0.882 - 1 DN, 0.98, 0.10 | | unchanged / green raised to red's balanced level |

Nothing is lowered in any case. The blue and green glints far under the share, the real violet glint and the
near-pin case are unchanged, as before.

**2. The 12-05 master with the fixed lift is not equal to the first one:** `704a43aa6ca53337` against `e102666a...`
(GPU fold, MEASURED).
- **Where:** 0.084 % of the pixels (50 379) move by 0.01 of white or more, all on the stripes and the pronotum's
  highlight (`after-review/tables/diff-master-lift1-lift2-0.01.txt`, largest components at (4826..4961,
  4444..4878), (4593..4752, 2059..2151) and (5353..5419, 4620..4972)). The rest move by 3e-8 or less: the fold's
  coarse bands carry the core's change.
- **Why:** at sites where two colours are at the share, the first lift raised both to the clipped one's level; the
  fixed lift raises them only to the unclipped colour's.
- **Better or worse?** The same within 0.02 stops: the summed hue of the moved pixels against the first lift's is
  stripe (-0.185, -0.146) for (-0.183, -0.142), pronotum (-0.13, -0.60) for (-0.11, -0.58), right stripe (-0.278,
  -0.180) for (-0.277, -0.179), log2 R/G and B/G.
- In one gap under the pronotum's lobes (16 px box at (4652, 2088)) the fixed lift sits between off and the first
  lift (B/G -0.67; off -0.70, the first lift -0.62), a little greener. The ladder is darker there and far from all
  three (B/G -1.26).
- Violet in the master: 908 px, none of 50 px or more (the first lift 900).
- The tone, the colour refinement and the reference tiles read the same as the first lift's (log lines equal).
- Not visible at T1; at T3 x3 the stripe looks the same and the gap is faintly greener
  (`after-review/crops/m-lift1-lift2-*`). The picture is neither better nor worse here; the fix is for glints this
  capture does not have.

**3. Proofs** (build D, `target\release\strehl.exe` SHA-256 `b31f0e3fb6064a4e...`, built from the tree committed as
`982eec951`; its version line reads `b396764c6652-dirty` because it was built before the commit; GPU fold,
MEASURED):

| Capture | Arm | Master | Against |
| --- | --- | --- | --- |
| 12-05 | off | `3e15e96f0d2c5e6d` | candidate 20: equal |
| 12-05 | lift, device preparation | `704a43aa6ca53337` | |
| 12-05 | lift, CPU preparation | `704a43aa6ca53337` | the device's: equal |
| green scarab (0 pinned) | lift | `af2f8af5f5405132` | off and candidate 20: equal |

Tests, clippy and fmt (`after-review/tables/checks4/exits.txt`):
- `strehl-gpu` 9 passed, clippy 0, fmt 0.
- `strehl-cli` lib 702 passed and 13 failed: only the base's private controls; the four lane tests pass. Clippy 37
  and fmt exit 1: the base's, none in `highlight-fusion.rs`.
- `strehl-ui` 2042 passed, clippy 0, fmt 0.
- `scripts/check-defaults.py`: 14 undeclared, as the base.

**4. The frozen build and the runner.** `C:\strehl-scratch\impl\qf-pinned\builds\final\strehl.exe` is now build D
(`b31f0e3f...`). The GPU-fold reference arms at the lean settings could not be rendered: the owner came back at
14:55, and the first was stopped by the watchdog. They are now the batch's first two arms
(`scripts\b-cpufold.txt`), run under the flag before the CPU arms.
- Expected: `ggs-c20-cpu` == `ggs-off-cpu` == `ggs-off-gpu-lean2` (`91beeb31...`, build C's lean off; off's path is
  unchanged by the fix, ARGUED).
- Expected: `ggs-lift-cpu` == `ggs-lift-gpu-lean2` (a new hash, not yet rendered).
- Command unchanged: `QFP_KILL_UNDER=5 python -I C:\strehl-scratch\impl\qf-pinned\scripts\cpufold.py
  C:\strehl-scratch\impl\qf-pinned\scripts\b-cpufold.txt`.

**Change of plan (root, 12-19 afternoon):** the lane's own four-shot CPU fold proof is cancelled; the integrator runs the CPU-fold arms on the candidate 21 package tonight and may reuse `scripts/cpufold.py` and `b-cpufold.txt` by path. No process of the lane is waiting for the flag (checked by process listing), and no ticket of it is queued.
