# Fixes lane, item 4: site lift and green-pair lift checks

The independent review (`../../review.md` §2) said the two lifts went default without these four
checks: a one-frame identity that can actually fail, flat-area noise, fine texture on the butterfly,
and crops of what the green-pair lift moves on the coffee bean. All four were run on 2026-12-07.
No source, default or byte-freeze changed.

## Build, inputs, method

- **Build.** Detached worktree at `e65e4d83d739e3096dd383b358451fda84c23907` (origin/main at the
  time, the review lane's commit). `cargo build --release --locked -p strehl-cli` with
  `CARGO_TARGET_DIR=C:\strehl-scratch\sw\fixes\target-sl` and `NASM` set; "Compiling strehl-cli"
  seen. `80fada102` (glint layer off by default) landed later. It touches only the glint default,
  and every arm below sets the glint layer the same way in both arms of a pair (see below).
- **Inputs, read only.**
  - S1 scarab: `D:\StrehlCaptures\stack-1796268703331-23913`, four-shot, 182 placed frames.
  - S2 butterfly at f/5.6: `D:\StrehlCaptures\stack-1796590004308-2293`, four-shot, 99 placed
    frames.
  - Coffee bean: `D:\personal\macro\coffee-bean`. This is an ordinary Bayer stack. The row uses
    `--limit 20`, which selects DSC00016..DSC00035.
- **Isolation.** `render.py` clears every `STREHL_*` the caller had. It then sets
  `STREHL_PIXEL_SHIFT=remosaic`, `RAYON_NUM_THREADS=32` and `STREHL_PYRAMID_WORKERS=32`, plus a
  private `STREHL_CACHE_DIR` per capture under `C:\strehl-scratch\sw\fixes\site-lift\cache`. The
  alignment sidecar goes to the cache root, so nothing is written beside a capture.
  `STREHL_WARPMAP` was not used because it needs an existing map file. The private cache isolates
  the run in the same way. The command is
  `strehl stack <capture> --merge pyramid --srgb --out result.tiff --linear-master master.tiff`
  plus the switches listed per arm.
- **Glint layer.** Item 2 and 3 arms set `STREHL_GLINT_LAYER=off` in both arms, as the root
  decided. The item 1 arms left it at the build's default (on) in both arms. The identity
  differences below are at float rounding, so it cannot have hidden a difference there.
- **No timings.** None are claimed. Other lanes' cargo builds were running during some renders.

Scripts (this directory):
- `render.py`: renders one arm.
- `run-identity.ps1`: item 1.
- `run-noise-texture.ps1` and `run-unrestored.ps1`: items 2 and 3.
- `coffee-crops.py`: item 4.
- `diff-masters.py`, `diff-where.py`, `pair-check.py`, `vs-frame.py`: sample comparisons.
- `flat-noise.py`: flat-ROI noise.
- `halves-full.py`: half-stack spectra at photosite resolution.
- `logs/`: the runs' console output (`identity.txt`, `noise-texture.txt`, `unrestored.txt`, with
  every master hash) and the result JSONs.
- Restored-arm master hashes:

  | Arm | SHA-256 prefix |
  | --- | --- |
  | S1 off | `61E053EF` |
  | S1 on | `F60451B2` |
  | S2 off | `28C25BDF` |
  | S2 on | `190B632F` |
  | S1 off, unrestored | `1A153852` |
  | S1 on, unrestored | `56B094FC` |
  | S2 off, unrestored | `1336A30E` |
  | S2 on, unrestored | `0CF6489C` |

## 1. Identity with one frame: holds, and the gate can now fail

All arms use S1 with `STREHL_ONLY_FRAME=100 STREHL_OPTICAL_RESTORE=off`. Each lift is compared on
against off.

| Arms | Master SHA-256 (on / off) | Differing | Max abs diff |
| --- | --- | --- | --- |
| Site lift, default hull | `48C59EAD…` / `48C59EAD…` | 0 | 0 |
| Site lift, `STREHL_HULL=unclamped` | `D11C2539…` / `2104DBC3…` | 35.7 % | 1.9e-6 at level 8.93 (relative 2e-7) |
| Green pair (`STREHL_CARRY_RGB=off`), unclamped | `0DECFE6E…` / `5465528F…` | 20.7 % | 1.46e-4 at (x 5094, y 1746) R, 0.05288 vs 0.05303 (relative 0.28 %) |
| Failing input: whole stack, unclamped, site lift | `EA7F2F4D…` / `7748690D…` | 97.6 % | 1.61 at (x 6301, y 2754) G, 7.44 vs 9.05 |

All values are **MEASURED**. Full hashes and per-channel numbers are in `logs/identity.txt`.

- **The spec's gate was vacuous.** Under the default hull, a single frame is clamped to its own
  range. The on and off masters are therefore byte-identical whether or not the lift is an
  identity (**DERIVED** from `HULL_ENV` in `pyramid.rs`).
- **Without the hull, the comparison can fail.** The failing-input row shows the metric reacts
  when the lift does act.
- **The unclamped one-frame fold is not forced to the frame (MEASURED, `vs-frame.py`).** Each free
  arm was compared with the hull arm, which is the frame itself:

  | Arm | Max abs diff from the frame | Samples over 1e-4 relative |
  | --- | --- | --- |
  | Site lift on | 2.9e-5 | 29 |
  | Site lift off | 2.9e-5 | 5 |
  | Green pair on | 1.9e-6 | 5 |
  | Green pair off | 1.46e-4 | 31 |

- **Site lift.** It agrees with off to float rounding. The largest differences at ordinary levels
  are about 6e-7 at a level near 0.4.
- **Green pair.** The 1.46e-4 on/off difference comes from the *off* arm departing from the frame.
  The lift brings the one-frame result closer to the frame, not further from it (`pair-check.py`).

**Verdict: holds.** Both lifts are identities to rounding on one frame once the hull is off.
Future identity gates should use `STREHL_HULL=unclamped`.

## 2. Flat-area noise, off against on: the lift does not add noise; the restoration does, slightly

**Method.** ROIs are chosen first, on the OFF master: 64 px tiles of lowest relative gradient
energy.
- Ground: under 1 % of the 99.5th-percentile luma.
- Body: over 5 % of it.
- 40 tiles per class, none touching another.

For each ROI and channel, the metric is the standard deviation of `x - box5(x)` over the inner
56 px of the linear master. The reported number is the on/off ratio: median, then quartiles in
brackets.

**Control first (MEASURED).** Gaussian noise of 5 % of each ROI's level was planted on the off
master. Every class read close to the ratio predicted from the off arm's own noise:

| Stack, class | Measured | Predicted |
| --- | --- | --- |
| S1 ground g | 2.564 | 2.573 |
| S1 body g | 1.0080 | 1.0077 |
| S2 body r | 1.323 | 1.329 |

The metric therefore registers added noise down to about 1 %.

**Default path, restoration on (MEASURED).** On/off ratios. Median, then the quartile range in
brackets.

| Stack | Ground r | Ground g | Ground b | Body r | Body g | Body b |
| --- | --- | --- | --- | --- | --- | --- |
| S1 | 1.023 (1.023-1.025) | 1.015 (1.014-1.025) | 1.008 (1.007-1.011) | 1.024 (1.020-1.026) | 1.012 (1.010-1.014) | 1.006 (1.003-1.008) |
| S2 | 1.004 (0.992-1.009) | 1.019 (1.014-1.024) | 1.012 (1.006-1.022) | 1.002 (1.001-1.003) | 1.002 (1.001-1.003) | 1.011 (1.009-1.012) |

**Lift alone, `STREHL_OPTICAL_RESTORE=off` (MEASURED).** Same ROI rule.

| Stack | Ground r | Ground g | Ground b | Body r | Body g | Body b |
| --- | --- | --- | --- | --- | --- | --- |
| S1 | 0.998 | 1.000 | 1.000 | 0.999 | 1.000 | 0.999 |
| S2 | 0.990 | 1.006 | 0.996 | 1.000 | 1.001 | 0.999 |

S1 quartiles all fall within 0.991-1.002.

**Attribution (ARGUED from the logs, MEASURED numbers).** The restoration designs its gain from
the half-stacks' noise. With the lift on, that noise is lower above 0.3 cycles/photosite (see
item 3), so the restoration designs more gain:

| Stack | Green designed rise, off → on | Green delivered noise in 0.30-0.50 c/px, off → on | Green 0.4-0.5 signal gain, off → on | Red designed rise, off → on |
| --- | --- | --- | --- | --- |
| S1 | x1.90 → x2.06 | x1.53 → x1.68 | x1.01 → x1.06 | x2.86 → x3.18 |
| S2 | x1.61 → x1.68 | x1.55 → x1.62 | — | — |

- S1's target sigma stays 0.70 px. Its detail guard reports "even the widest target exceeds the
  budget, so it is used" in both arms. S2 stays SAFE at 0.58 px.
- The 0.2-2.4 % rise in flat noise is the restoration spending the lift's high-frequency
  headroom, not the lift adding noise.

**How this metric could be fooled.**
- A blur reads as less noise.
- The ROIs are chosen where the off arm is smoothest, which slightly favours "off" (regression to
  the mean). The unrestored ratio of about 1.000 under the same rule bounds that bias at a few
  tenths of a percent.
- The masters are colour-converted, so a per-channel std mixes camera channels.
- `x - box5` keeps 24/25 of white-noise variance but weights frequencies unevenly. It cannot see
  the redistribution across bands that item 3 finds.

**Verdict: the default holds.** The lift is noise-neutral in flat areas. With restoration on (the
default), flat-area noise rises 0.2-2.4 % (median per channel), because the restoration designs
slightly more gain. That is within the restoration's own budget logic. Raise it with the owner
only if the scarab's ground looks grainier, which it is not expected to: the change is 1-2 % in
std. **UNVERIFIED** visually.

## 3. Fine texture, off against on: about 6 % cross-power lost at 0.35-0.42, and noise moved to mid frequencies

**Method.** Half-stacks were dumped with `STREHL_HALVES_DUMP`, from the default-path arms of
item 2. Each half is finished by its own merge, lift included, before restoration. The 12 site
planes were put back on the photosite lattice (`SITE_LIFT_SLOTS`), measured over 128 px Hann
tiles, per ring of cycles per photosite:
- noise = power of `(E - O)/2`
- signal = cross power `Re(E·conj(O))`

Classes are set on the off arm:
- subject: over 3 % of the p99.5 level
- smooth: lowest quarter of subject tiles by cross/noise at 0.1 cycles/photosite and above
- textured: highest quarter
- dim and ground

Each ratio is on/off over summed tiles, ± a 200-sample bootstrap over tiles.

**Control (MEASURED).** Off against itself reads exactly 1.000 in every ring and class.

**Results, green (MEASURED).** On/off ratio per ring, in cycles/photosite:

| Stack, class | 0-0.02 | 0.02-0.05 | 0.05-0.1 | 0.1-0.2 | 0.2-0.3 | 0.3-0.35 | 0.35-0.42 | 0.42-0.5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| S1 subject, noise | 1.010 | 1.019 | 1.050 | 1.138 | 1.082 | 0.821 | 0.597 | 0.501 |
| S1 subject, signal | 0.999 | 0.997 | 0.992 | 0.986 | 0.995 | 0.991 | **0.938 ± 0.006** | 0.850 ± 0.010 |
| S1 textured, signal | 0.998 | 0.997 | 0.993 | 0.989 | 0.998 | 0.988 | **0.949 ± 0.009** | 0.903 ± 0.013 |
| S2 subject, noise | 1.010 | 1.016 | 1.048 | 1.123 | 1.062 | 0.803 | 0.591 | 0.518 |
| S2 subject, signal | 1.000 | 0.999 | 0.993 | 0.987 | 1.001 | 0.988 | **0.942 ± 0.004** | 0.917 ± 0.006 |
| S2 textured, signal | 1.000 | 0.999 | 0.993 | 0.987 | 1.001 | 0.986 | **0.944 ± 0.006** | 0.940 ± 0.007 |
| S2 smooth, signal | 1.000 | 0.999 | 0.993 | 0.985 | 0.999 | 1.006 | 0.904 ± 0.007 | 0.752 ± 0.011 |

- Total noise power on subject tiles is 0.971 (S1) and 0.975 (S2) over all rings. Above
  0.1 cycles/photosite it is 0.954 and 0.956.
- Luma (the mean of the three colours) gives the same picture. In the 0.35-0.42 ring, signal is
  0.934 (S1 subject) and 0.931 (S2 subject).
- The full table, with ground and dim, is in `logs/s1-halves.json` and `logs/s2-halves.json`, and
  printed in `logs/unrestored.txt` (the rerun that adds totals and the textured class).

**Reading (DERIVED).**
- **0.35-0.42 cycles/photosite.** The lift costs about 6 % of cross power on the subject, about
  3 % in amplitude, on both subjects. The spec's two crops lost 7 and 13 % there; this is the
  whole-subject average. Noise power in the same ring falls to 0.59-0.60, so per-ring SNR rises
  by about 1.6x.
- **0.42-0.5.** The ring loses 8-15 %. This ring holds the period-2 alternation the lift exists to
  remove. Both halves share it, so it counts as "signal". This metric cannot separate that from
  real detail.
- **Noise moves to mid frequencies.** Noise power rises 12-14 % at 0.1-0.2 cycles/photosite and
  5-8 % at 0.05-0.1 and 0.2-0.3. Signal there is unchanged within 1.5 %. So SNR in those bands
  falls about 12 %, while total noise power falls 3-5 %. The flat-ROI metric in item 2 is blind to
  this redistribution. This is the one new fact here. It is a real redistribution of noise from
  the top octave into the octave below, and 0.1-0.2 cycles/photosite (0.2-0.4 cycles per quad
  pixel) is where grain is most visible.

**How it can be fooled.**
- A change that moves detail between the halves reads as lost cross power.
- The halves fold half the frames, so depth-dependent behaviour acts at half depth.
- These are pre-restoration halves, not the delivered image. The restoration then raises the top
  band (item 2).
- An adequate texture metric would need a reference image: none exists.

**Verdict: the default holds, with one open question.** The lift trades a small, measured
high-band detail loss (about 3 % amplitude at 0.35-0.42) for a much larger high-band noise cut.
The mid-band noise rise (+12-14 % power at 0.1-0.2) has not been looked at by eye. A matched
native crop comparison of S1 or S2 smooth body, off vs on, at the same display transform would
settle it. That is **UNVERIFIED**, and it is worth one owner look before calling the site lift
finished.

## 4. Coffee bean: what the green-pair lift moves

**Row reproduction (MEASURED, VERIFIED against `byte-freezes.tsv`).** Row
`coffee-bean-20-gate2-pyramid`, with every `STREHL_*` cleared, then `STREHL_ALIGN=0` and
`STREHL_DEFECT=off`, plus a private `STREHL_CACHE_DIR`:

```
strehl stack D:/personal/macro/coffee-bean --merge pyramid --limit 20 --pyramid-gate 2.0 --out out.tiff
```

| Arm | Output SHA-256 | Matches the row? |
| --- | --- | --- |
| On (default) | `F0AA963E29DC2C76D60BB5610CE210E75E5FA4D0D9F04954570FAC5A1260051D` | Yes |
| Off (`STREHL_GREEN_PAIR_LIFT=off`) | `27077917D9A50C4B3BF771683080C69D4E78862865B55FF3522E7B42CD8CF533` | Yes |

**Binned row output** (3516 x 2344, one RGB pixel per 2x2 quad, linear camera RGB, 16-bit):
- **What moves:** only green, in 849,053 samples (3.43 %).
- **Size:** max 1233 DN, mean 0.335 DN over all samples. 197 samples move more than 256 DN and
  5853 more than 64 DN.
- **Where:** some change appears in 1862 of 1944 64-px blocks, so it is spread rather than
  clustered. Only 3 blocks have more than 10 % of their samples moved, and 587 blocks have a change
  over 64 DN. The largest changes sit on the bean's textured surface at mid levels (median about
  7000 DN).

The binned output averages the two greens of each quad, so it cannot show the green checker the
lift acts on. The same command with `--demosaic` added (full resolution, 7032 x 4688) shows it:

| Arm | SHA-256 |
| --- | --- |
| On | `A36F75F5DBE2BD4FBA072D8C1BC678575187AAF3C9A31919F83CF8D1D76943D4` |
| Off | `B42E496021E834D84D77BF416BABB3E5C45F43295974C08BFB3FE592F8232F03` |

- **What moves:** 55.3 % of samples differ, because the demosaic spreads the green change into R
  and B. By channel: R 14.7 M, G 26.0 M, B 14.0 M.
- **Size:** max 3790 DN, mean 11 DN.
- **Pattern:** the |diff| panel is a fine diagonal lattice that follows the texture. This is the
  pair alternation the lift removes.

**Crops (MEASURED; visual reading ARGUED).** Location: `C:\strehl-scratch\sw\shared\fixes\site-lift\`.
- **Format:** 256 px native, no resampling. Panels are off | on | |on − off| x64.
- **Display:** the same transform for all three panels: white = the off output's 99th percentile
  (65535), sRGB curve, camera-native RGB as written. Origins are each crop's top-left in output
  pixels. Each crop was centred on one of the largest-change 64 px blocks, with no overlap
  between crops.

| File | Max abs diff | Moved | Off median |
| --- | --- | --- | --- |
| `coffee-pair-binned-x1184-y1120-256px-off-on-diffx64.png` | 1233 DN | 4.7 % | 7020 |
| `coffee-pair-binned-x1376-y288-256px-off-on-diffx64.png` | 713 DN | 4.5 % | 9602 |
| `coffee-pair-binned-x800-y672-256px-off-on-diffx64.png` | 598 DN | 4.2 % | 6880 |
| `coffee-pair-binned-x1056-y480-256px-off-on-diffx64.png` | 591 DN | 4.8 % | 7998 |
| `coffee-pair-full-x1888-y1056-256px-off-on-diffx64.png` | 3790 DN | 63.5 % | 7004 |
| `coffee-pair-full-x2528-y2336-256px-off-on-diffx64.png` | 3438 DN | 50.5 % | 6677 |
| `coffee-pair-full-x2784-y992-256px-off-on-diffx64.png` | 2337 DN | 61.5 % | 12898 |
| `coffee-pair-full-x2208-y1696-256px-off-on-diffx64.png` | 1887 DN | 51.5 % | 4843 |

At this display, off and on are not distinguishable by eye in any crop I looked at. Those were
binned x1184 y1120 and full x1888 y1056. The diff panels show that the change sits in textured
areas and follows surface structure as a fine lattice; it is not clustered at edges or
highlights.

**Verdict: holds.** The 3.43 % of the row is a spread, small, green-only change. In the
full-resolution render it is the expected removal of the pair lattice. The owner should look at
the full crops at 1:1 before treating "invisible" as settled; that judgement is **UNVERIFIED** by
the owner.

## Summary for the parent

| Check | Result | Default |
| --- | --- | --- |
| 1 Identity | Site lift: identity to 2e-7 relative once the hull is off. Green pair: closer to the frame than off. The old hull-on gate was vacuous. | Holds |
| 2 Flat noise | Lift alone: 0.99-1.006. Default path: +0.2-2.4 %, from the restoration designing more gain. | Holds |
| 3 Texture | 0.35-0.42: cross power x0.94 (about 3 % amplitude), noise x0.60. 0.1-0.2: noise +12-14 %, not looked at by eye. | Holds; one visual check open |
| 4 Coffee bean | Row hashes reproduced. Green-only, spread, max 1233 DN binned. Lattice removal at full resolution. Crops saved. | Holds |
