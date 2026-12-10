# Strehl image-quality frontier: finish

Part of [the image-quality frontier plan](../2026-12-image-quality-frontier.md) (2026-12-10). Nothing
here is implemented. Evidence labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.

## 6. Finish

The default develop puts white on the top of the picture's distribution. On the dark, glinting subjects
counted the body then sits in the darkest display codes and the glints are flat; on tonight's evenly lit
scarab it does not (subject median at code 169). D1 is a bug, small and independent of everything else.
D2 is a placement control for the body with one roll-off for SDR and HDR. It is not a gain in detail, it
is not proposed as a default, and it cannot be offered at all until the band beside the silhouette
renders black. D9 records a stage that was tried with controls and is not proposed.

An independent review of this section's three headline claims was made after the first writing
([review.md](../../../experiments/frontier-2026-12-10/review.md), claims 8, 9 and 11). D1 and D2 below
are rewritten to it. The reviewer's own measurements are marked "MEASURED by the reviewer, not
independently checked".

Evidence for this section: [census.md](../../../experiments/frontier-2026-12-10/census.md) (ten default
renders of the current build, measured on the product's own exports),
[rendering.md](../../../experiments/frontier-2026-12-10/rendering.md) (a per-pixel prototype,
`rendering/pipe.py`, applied to the scarab and butterfly masters of the same build; no change in the
product), [veil.md](../../../experiments/frontier-2026-12-10/veil.md) (how much light lies on the
ground),
[review.md](../../../experiments/frontier-2026-12-10/review.md) (the independent review) and
[learned.md](../../../experiments/frontier-2026-12-10/learned.md) (D9). Every number below that comes
from the prototype is MEASURED on the prototype, not in the product. Checks marked "finalising pass" were
made on 2026-12-10 while this file was assembled: source lines read again, two counts on tonight's
product render (engine `3fa3a84c3`, f/8, focus 55760..56780, 52 planes) and one on the rendering lane's
overview pictures.

Pictures are cited by file name. At the time of writing they are in the round's scratch,
`experiments/frontier-2026-12-10/pictures/rendering/` and `experiments/frontier-2026-12-10/pictures/census/` (native
pixels unless the name says `overview`); the ones kept are committed with the record, as the plan's
evidence section says.

### D1. Black holes in saturated lights (bug)

Lane label: census R1.

**What the owner will see.** The hard black pits inside the brightest blue and violet glints, and in the
gaps between cyan and green sparkles, are gone. No in-gamut pixel changes and a keyed ground stays
exactly black. On a ground that is not keyed, a few noise pixels that were black become a faint colour:
about 17 per million over 4 display codes on the one picture measured.

**Mechanism.** The develop places a pixel by a gain computed from its luminance, and returns black when
that luminance is not positive. A colour outside BT.709 on the blue side has a negative luminance once
blue exceeds about ten times the negative green, because blue carries 7 % of the luminance (0.0722).
Saturated structural blue and violet land there. The rule was written for the ground, where a negative
luminance is noise and black is right. The saturation knee and the gamut blend that would bring such
colours in run after placement and never see them. For a pixel just on the positive side the gain is the
full linear gain, so the picture jumps from a saturated colour to black as the luminance crosses zero.

The gamut blend has the same blind spot, which the first writing of this item missed and the review
found (VERIFIED by reading both copies after the review). `gamut_map` blends an out-of-range colour
toward the grey of its own luminance, `luma(v).clamp(0.0, 1.0)`. For a colour of non-positive luminance
that grey is 0 and the blend needed to lift its negative channel is the whole of it (t = 1): black
again. Only the saturation knee, which runs before the blend, gives such a colour a positive luminance.
The knee is the identity when the picture's limit is 1 or less (`GamutKnee::new`,
`crates/strehl-edit/src/gamut.rs:57-60`), and the engine's photograph has none under
`STREHL_GAMUT_KNEE=off` (`image_out.rs:1545`). So a fix at the placement alone removes the holes only
on a picture whose knee is active.

The placement rule exists twice in the source, and both copies make holes (VERIFIED by reading both,
finalising pass):

1. `DisplayBaseline::place`, `crates/strehl-edit/src/image.rs:92-101`: the desktop's develop and its
   exports. `let l = crate::recipe::luma(v).max(0.0); if l <= 0.0 { return [0.0; 3]; }`.
2. `Tone::gain`, `crates/strehl-cli/src/image_out.rs:1389-1398`, called by `develop_pixel` at line 1520
   with `luma709(v)`: the engine's own photograph (`result.tiff`).
   `let l = lum.max(0.0); if l <= 0.0 { return 0.0; }`, and the zero gain multiplies the three channels.

The census lane named the first copy only. Its own count on `result.tiff`, equal to the export's, is the
second copy at work.

The blend exists twice too (VERIFIED by reading, after the review):

3. `gamut_map`, `crates/strehl-edit/src/gamut.rs:114-132`: the desktop's SDR finish (`display_finish`,
   `image.rs:445`) and, scaled to the peak, the HDR export (`hdr_gamut`, `avif.rs:57`).
4. `gamut_map`, `crates/strehl-cli/src/image_out.rs:1440`: the engine's photograph.

The holes are in every default output (the reviewer's reading of the export path): the SDR export
develops through `display_linear` and the HDR export through `developed_sample`, and both call `place`.
The owner delivers HDR, so the delivered files hold them.

**Evidence.**

- MEASURED ([census.md](../../../experiments/frontier-2026-12-10/census.md) section 3.2, `holes.py`: a
  developed pixel exactly black where the master's largest channel exceeds 5 % of the tone white), all
  eight pictures counted:

  | Picture | Hole pixels | per million bright px | Clusters | of 9 px or more | Largest |
  | --- | --- | --- | --- | --- | --- |
  | scarab | 10 255 | 2 949 | 1 392 | 288 | 290 px |
  | c23060 (wing) | 7 288 | 4 917 | | | |
  | bfly56 | 3 130 | 152 | | | |
  | bfly8 | 1 875 | 85 | 353 | 53 | 87 px |
  | c14989a (wing) | 1 330 | 1 387 | | | |
  | m1 (PLA and razor) | 225 | 10 | | | |
  | s2293 | 209 | 26 | | | |
  | s650 | 209 | 26 | | | |

  s2293 and s650 are two captures of one scarab and read the same count to the pixel. That is either a
  coincidence or one tag read the other's file; the masters are deleted and it was not checked (the
  review's point). The lower end of the range rests on it: without those two rows the range is 225 to
  10 255.

- MEASURED: on bfly8 and scarab the counts are the same in the engine's own photograph (`result.tiff`)
  and without the ground key (1 875 and 10 255). Every hole pixel has a negative BT.709 luminance in the
  master on seven pictures, and 7 283 of 7 288 on c23060 (the other five have a negative channel and were
  not examined). No hole pixel is in gamut. Example, bfly8 (3916, 3274): master (-0.878, -0.753, 8.775),
  luminance -0.092. The master is bright and smooth there.
- MEASURED, finalising pass, a ninth picture: tonight's product stack, the engine's photograph against
  its master with the census's definition (inline numpy, tone white 0.39191). 793 hole pixels, 16.7 per
  million bright pixels. All 793 have a negative luminance and a negative channel in the master, none is
  in gamut, and the converse holds too: every bright pixel of non-positive luminance is a hole (793 of
  793). Example (8192, 4867): master (-0.147, -0.006, 0.353), luminance -0.0102. The reviewer counted
  the same picture with separate code and also reads 793, all of non-positive luminance, none in gamut.
- MEASURED by the reviewer, not independently checked
  ([review.md](../../../experiments/frontier-2026-12-10/review.md) claim 8; the rendering lane's Python
  twin over the whole of that master, the placement with today's rule and with the new norm, then
  shoulder, knee, grey blend and coding):

  | Quantity, tonight's product picture | Number |
  | --- | --- |
  | Emulated present chain | 793 holes; 0.29 codes rms against the photograph on 46.8 million in-gamut pixels |
  | New norm at the placement, this picture's knee (limit 1.440) | 0 holes |
  | New norm at the placement, knee at identity (limit 1 or less, or the knee switched off) | 802 holes |
  | In-gamut pixels the new norm changes | 0 of 60.2 million |
  | The picture's knee limit, present norm and new norm (940 896 lattice samples) | 1.4402137 and 1.4402137 |
  | Unkeyed ground, the 9.85 million pixels the key blackens | 2 080 leave black; 170 over 4 codes; largest 50; mean code 1.6791 to 1.6797 |

  So the placement fix alone is not the whole fix, and it has a price on a ground that is not keyed:
  about 17 pixels per million over 4 codes, with the mean unmoved. The knee limit did not move on this
  picture. It can move in principle, because the gain of an out-of-gamut sample of small positive
  luminance changes too, and a moved limit would change in-gamut saturated colours through the knee.
- VERIFIED in source three times: by the census lane, by the root reading `image.rs` lines 92 to 96, and
  in the finalising pass (both copies, above).
- MEASURED on an emulation (`holefix.py`: placement, shoulder, a stand-in saturation knee, coding,
  contrast, on a master crop). The emulated current chain matches the engine's photograph to 0.29 codes
  rms (scarab crop, 18 990 in-gamut px) and 0.10 (bfly8) and reproduces the hole count exactly (1 204 and
  9). With the new norm: 0 holes, and 0 in-gamut pixels differ. Picture:
  `scarab-holefix-engine-vs-emulated-vs-newnorm-x1050-y2150-s160-x2view.png` (the root looked at it: the
  pits are plain in the first two panels and absent in the third). The stand-in knee had a fixed limit
  of 1.6 on both crops, so this emulation could not see that the result depends on the knee (the
  review's point).
- DERIVED here, not emulated and not run: with the same norm as the blend's grey target (Specification
  step 3) no colour with a positive channel can come out black, whatever the knee does. The grey `y` is
  then positive whenever the largest channel `m` is, `y` is at most `m`, and the blend leaves the
  largest channel at `m + (y - m) t`, which is at least `y` for any `t` up to 1. The example pixel
  above, (-0.147, -0.006, 0.353), comes out with the knee at identity as (0, 0.021, 0.074) times its
  gain: a dark blue.
- How the count can be fooled (the review's point): it rises with any lone bright pixel outside the
  gamut, and a red or blue photosite hit has a negative luminance too. On a picture with few holes some
  of them are hits ([P2](before-the-fold.md)), not lights.
- Where the two lanes agree and differ. They agree on the cause: both cite `image.rs:92-96`. They differ
  on the count and on the remedy. The rendering record says its two masters "hold no such subject pixel",
  and its `results/nonpositive.json` reads 0 pixels of non-positive luminance among 18 881 239 (scarab)
  and 53 651 828 (bfly8) subject pixels. Those are the masters on which the census counted 10 255 and
  1 875 holes, each with a negative luminance, in two renditions; the same record finds a negative
  channel on 17.7 % of the scarab's visible subject samples; and two separate counts find such pixels on
  a third master. The reviewer names the cause of the zero (the reviewer's reading, not independently
  checked): the rendering lane's matte is the ratio of two exports that are both black at those pixels,
  so it reads 0 there and classes every hole as ground. The census's count stands and the zero is set
  aside. Two things follow for D2: its "subject" statistics leave the holes out, and its proposal
  pictures are multiplied by that matte and keep the holes whatever the chain does. The remedies are
  compared under Specification.
- Not measured: the fix in the engine on whole pictures; the third edit (the blend's grey target) in any
  form; the unkeyed ground on a picture whose knee is at identity; the key's feather.

**Specification.** One norm is specified, the census lane's, in four places: the two copies of the
placement rule and the two copies of the blend. It is four small edits in two crates, not one line.

1. In `DisplayBaseline::place` (`crates/strehl-edit/src/image.rs`) replace

   ```rust
   let l = crate::recipe::luma(v).max(0.0);
   if l <= 0.0 { return [0.0; 3]; }
   ```

   by

   ```rust
   let n = crate::recipe::luma(v).max(0.0722 * v[0].max(v[1]).max(v[2]));
   if n <= 0.0 { return [0.0; 3]; }
   ```

   and use `n` wherever `l` was used below (the soft toe `y = (n - black) * s` and the gain
   `(soft / n).min(s) * exposure_gain`). For any colour with no negative channel
   `luma >= 0.0722 * max`, because 0.0722 is the smallest of the three luminance weights, so `n = luma`
   and the result is identical. An out-of-gamut colour now reaches the saturation knee, which was built
   for it.
2. In `develop_pixel` (`crates/strehl-cli/src/image_out.rs:1520`) replace

   ```rust
   let g = t.gain(luma709(v)) * dev.exposure_gain;
   ```

   by

   ```rust
   let n = luma709(v).max(0.0722 * v[0].max(v[1]).max(v[2]));
   let g = t.gain(n) * dev.exposure_gain;
   ```

   `Tone::gain` itself does not change: it stays a function of one number that is positive for any lit
   colour, and its two other callers, both in tests (lines 3149 and 3295), pass a luminance and hold. The Q47 body curve
   and the highlight shoulder that follow act on the largest channel and are untouched.
3. *The blend's grey target takes the same norm, in both copies.* Without this step the holes return
   whenever the knee is the identity or off (802 of them on tonight's picture, MEASURED by the reviewer).
   In `gamut_map` of `crates/strehl-cli/src/image_out.rs:1440`, where `hi` is already the largest
   channel, replace

   ```rust
   let y = luma709(v).clamp(0.0, 1.0);
   ```

   by

   ```rust
   let y = luma709(v).max(0.0722 * hi).clamp(0.0, 1.0);
   ```

   In `gamut_map` of `crates/strehl-edit/src/gamut.rs:114` the grey is the output space's luminance, so
   the floor is the smallest luminance weight of that space times the largest channel: 0.0722 for sRGB,
   0.079287 for Display P3, 0.0593 for Rec.2020 (the blue weights of `OutputColorSpace::luminance`,
   `color.rs:50-57`). The HDR export takes it through `hdr_gamut`. For a colour with no negative channel
   the luminance is at least that floor, so `y` and the result are bit-identical; a colour inside the
   range returns before the line is reached, as today. For a colour with a negative channel and a
   luminance under the floor the blend now ends on a dark, saturated colour instead of black. The
   blend's own promise, "luminance is preserved", already failed for these colours (a negative luminance
   was clamped to 0); it now lands at the floor. DERIVED, not emulated: see Evidence.
4. All callers of `place` take the change with the function (VERIFIED by search, finalising pass):
   `image.rs:385` (`developed_sample`) and `image.rs:426` (`display_linear`), `adaptive-spatial.rs:73`,
   `gamut.rs:180` (the picture's gamut limit), `neighbourhood.rs:538`, `white-balance.rs:67`. There is no
   shader copy: the toe's constant appears in no `.wgsl` file, and the desktop's only shader,
   `crates/strehl-ui/src/hdr-display.wgsl`, holds no placement arithmetic (VERIFIED by reading). The
   recipe's tone masks (`recipe.rs:223`) clamp the luminance the same way but leave such a pixel as it is
   and are not a source of holes.
5. No switch: this is a bug fix. The check that replaces "off is today" is step 3 of the acceptance.
6. *The ground.* Three cases.
   - Fully keyed: exactly zero under either norm. The desktop multiplies the sample by
     `1 - membership` before placement (`neighbourhood.rs:485-511`) and the engine keys the finished
     photograph (`image_out.rs:1993`, `tone_ground::apply_if_requested`). Nothing to do.
   - The key's feather: a partly keyed sample of non-positive luminance and one positive channel was
     black and becomes a faint colour scaled by what the key leaves of it. Not measured.
   - No key (switched off, or a scene where the ground cannot be measured, as the PLA scenes): ground
     noise of that kind changes from black to a faint colour. With steps 1 and 2 and an active knee the
     reviewer's emulation reads 2 080 of 9.85 million pixels leaving black, 170 over 4 codes, largest
     50, mean unmoved. With step 3 on a picture whose knee is at identity it is not measured and will be
     somewhat more, because step 3 rescues the pixels the blend used to return to black.
   No level floor is specified for the ground. A level cannot tell a noise pixel from a small light or
   from a photosite hit, and the brightest of these pixels are hits, which
   [P2](before-the-fold.md) removes before the fold (ARGUED). An arm, to build only if acceptance step 5
   or the owner's eye asks for it: scale the floor by a ramp on the placed largest channel, 0 at the
   toe's width and 1 at 5 % of white. It keeps every in-gamut colour bit-identical and leaves pits
   darker than 5 % of white black, which is below the level the hole count starts at. Not emulated.
7. Why this fix and not the rendering lane's. The rendering lane's rule (its R1: the gain multiplies the
   three channels whatever their sign, the colour passes the gamut knee, a channel still negative is set
   to zero, and the colour is toned on the luminance it then has) is not a change to this function. It
   belongs to the Body chain of D2, which replaces `place` only where a photograph carries the Body field,
   and it was shown on three synthetic colours. Every picture without that field, and the engine's
   photograph, would keep the holes. The census's norm is one expression, is the identity on every
   in-gamut colour by the inequality above, was emulated against the engine with the hole count
   reproduced exactly, and hands the colour to the stage built for it. The rendering lane's rule stays as
   D2's own handling of these colours and is tested there (D2 acceptance step 5). Its "the colour passes
   the gamut knee" has the same dependency on an active knee, so it needs step 3 as well.

**Acceptance.** Controls first: `holes.py` must report `in_gamut = 0` on the baseline build (it does), and
the emulation's hole counts must equal the engine's (they do). A build with steps 1 and 2 only must
still show holes under `STREHL_GAMUT_KNEE=off` (the reviewer's emulation reads 802 on tonight's
picture): that is the failing input for step 2 below. Then:

1. Hole count 0 on the eight pictures of the table, in the desktop's default export, in its HDR export
   and in the engine's photograph (`result.tiff`). The eight are the owner's stacks named in census.md
   section 1.
2. The same count 0 with the knee out of the path: the engine's photograph under `STREHL_GAMUT_KNEE=off`
   on the eight, and the desktop's exports of one picture whose knee is the identity (limit 1 or less),
   or of one whose knee is forced to it in a test. A unit test in both crates: the colour
   (-0.147, -0.006, 0.353) at any positive gain renders with a positive blue code through `gamut_map`
   with no knee.
3. Every in-gamut pixel of every output bit-identical to the baseline build's, on whole pictures (the
   reviewer's emulation reads 0 of 60.2 million changed for steps 1 and 2 on one picture; step 3 is not
   emulated). Every pixel that does change has a negative channel in the master. The changed set is
   larger than the holes (DERIVED from the gain's formula): a colour with a negative channel and a small
   positive luminance moves too, toward the full gain, where the black point is above zero (0.00009 and
   0.000238 on tonight's stack and on bfly8).
4. The picture's knee limit equal before and after on each of the eight (1.4402137 both ways on
   tonight's, MEASURED by the reviewer). A limit that moves fails step 3 through the knee and is
   reported by name.
5. The ground, with the key on and with it off, on the scarab and on tonight's picture. Fully keyed
   samples (membership 1): the exact-zero count equal before and after, pixel for pixel. Feather and
   unkeyed ground: pixels that leave black, pixels over 4 codes per million, the largest code and the
   mean, each reported; the mean moves by under 0.01 code (measured 0.0006 by the reviewer with steps 1
   and 2). The count over 4 codes is the owner's to accept on an unkeyed picture; the arm of step 6 is
   there if it is not.
6. Proposed here: the engine's frozen pictures that hold such pixels are re-baselined once, each with its
   count of changed pixels recorded, and step 3 is the proof that nothing else moved.

**Cost.** None measurable: one `max` per pixel at the placement, and one in the blend for the pixels that
are out of range.

**Risks.** Noise pixels on an unkeyed ground that were black become faint colour at the toe (measured
above for steps 1 and 2; not for step 3). The owner requires a black ground: the keyed ground is
unaffected by construction (the key writes exact zero where it is full), and step 5 of the acceptance
reports the rest. Step 3 is derived and not emulated; its unit test and acceptance step 2 are what stand
behind it. The knee limit moving on some picture (step 4).

**Falsified by.** Any in-gamut pixel changing. A hole surviving with the knee at identity or off. The
exact-zero count of fully keyed ground moving.

**Depends on / interacts with.** D2: the Body step replaces `place` and has its own rule for these
colours (above). D1 ships first and alone: it is four small edits, it is independent of taste, and it
stays the behaviour of every picture that does not carry the Body field. P2: photosite hits are counted
as holes today and are the brightest of the pixels that leave black on an unkeyed ground. D3: the constant-hue finish gives these
colours a defined hue. D8: the colours come from the camera matrix extrapolating on narrow-band light.

### D2. A Body control and one roll-off for SDR and HDR (a control, never a default)

Lane labels: rendering R1, R1b and R2; census R3 (a) and (b), with the taper of census R4.

**What the owner will see.** A "Body" control that sets how bright the animal sits, with a suggested
value. On a dark, glinting subject the suggested value lifts the body by 1.5 to 3.4 stops: legs with
their colour, cuticle with its texture. On a subject the default already places well it does nothing,
because the rule never darkens a picture unless the owner asks. Glints get a hot core inside a coloured
rim instead of flat yellow slabs, and the HDR export shows the same picture as the SDR one with more
room above white.

What it is not. It is not a gain in detail: the lift is an exposure change on the display side, and
fine contrast on the screen moves exactly as it does when the Exposure control is raised by the same
amount. It is not a default, now or later in this plan. And it is not ready to offer: lifted by 3.4
stops, the band of ground beside the silhouette renders at 15.9 codes on the scarab, which is the grey
ground the owner refused once. Until that band renders as black as it does today, the control is not
shown.

**Mechanism.** Three facts of the default develop, each VERIFIED in source (the first two by the census
lane, all three read again in the finalising pass).

1. *White is put on the top of the distribution.* The source has two white rules.
   - The frame rule: the 99.9th percentile of the frame's luminance mapped to 0.90 (`TONE_WHITE_PCT` and
     `TONE_WHITE_TARGET`, `crates/strehl-cli/src/image_out.rs:1229` and `:1234`; `Tone::from_luminance`
     on a stride subsample of the whole frame), a rule measured (M100) before these subjects.
   - The subject rule, used when the capture records its subject outline or one is given
     (`crates/strehl-cli/src/tone-subject.rs`): the 99.9th percentile (`SUBJECT_PCT`, line 77) of the
     brightest colour of the samples inside the outline, after pinned samples and compact glints (over
     2 times their neighbourhood's diffuse level) are set aside, placed at 0.85
     (`SUBJECT_WHITE_TARGET`), with a shoulder from 0.80 (`SHOULDER_KNEE`).

   The scarab and butterfly masters both lanes worked on carry a shoulder of 0.8 in their baseline
   (rendering.md, "Material and identities"), and only the subject rule sets a shoulder, so on them the
   subject rule ran. Tonight's product stack rendered under the frame rule (its log: white 0.39191, no
   shoulder). Either way white is an upper percentile, and on these subjects the
   median of the body lands five to seven stops under it: 0.033 of white on the butterfly, 0.0076 to
   0.016 on the scarab (table below). The display contrast curve (0.55) then darkens everything below
   its midpoint again (slope 0.45 in the toe).

   The two records quote the rule differently and neither is exact. The census cites the frame rule's
   line for pictures on which the subject rule ran; the percentile, 99.9, is the same in both rules. The
   rendering record says "the subject's 99th percentile"; no 99th percentile sets white anywhere in the
   source.
2. *The shoulder has 0.2 of room and keeps the hue.* `highlight_shoulder`
   (`crates/strehl-edit/src/image.rs:65`) rolls the largest channel from the knee (0.8) to 1,
   `k + (1 - k)(1 - exp(-(m - k)/(1 - k)))`, so everything above 1.4 display whites is within 1 % of the
   top, and scales the other channels with it. Two to five stops of structure become one saturated
   colour: a gold glint ends at (1, 1, 0.1) however bright it is.
3. *A body placement exists already, and was refused as a default.* `STREHL_TONE_BODY=on` (survey Q47,
   default off; `tone-subject.rs` `body_tone_on`, `image_out.rs` `BodyCurve`) re-places white so that the
   body's median lands at 0.053 when it lies five stops or more under the diffuse top, compresses the
   range above it by a curve on the largest channel, and moves the black point up to the ground's level
   so that the ground develops black. Its first form lifted the ground's light to a banded grey, which
   is why the owner refused a body lift as a default and requires a pure black ground. What D2 does
   differently is tabled under Specification. What it does not do differently is the band beside the
   silhouette, inside the key's matte: any lift raises it (Evidence).

The HDR export has no shoulder at all: the same placement, the per-channel contrast curve below white
and a straight line of slope 0.45 in coded units above it, times 203 nits, blended toward grey into 0 to
1000 nits. So the format with the headroom shows the body darkest.

**Evidence.**

From the product's own exports (census.md sections 3.3 and 3.4, MEASURED):

- Subject luma, 8-bit display codes of the default export (`tone.py`; middle grey is code 119):

  | Picture | Ground share | p5 / p25 / p50 / p75 / p95 / p99 | Below 16 | Below 32 |
  | --- | --- | --- | --- | --- |
  | c14989a (wing) | 0.347 | 0 / 1 / 1 / 3 / 17 / 70 | 95 % | 97 % |
  | c23060 (wing) | 0.344 | 1 / 1 / 2 / 5 / 25 / 102 | 92 % | 96 % |
  | scarab | 0.686 | 1 / 5 / 12 / 29 / 131 / 231 | 58 % | 77 % |
  | bfly56 | 0.110 | 6 / 13 / 31 / 56 / 120 / 192 | 30 % | 51 % |
  | bfly8 | 0.109 | 6 / 14 / 33 / 59 / 127 / 201 | 28 % | 49 % |
  | s650 | 0.742 | 2 / 14 / 46 / 86 / 127 / 230 | 28 % | 42 % |
  | s2293 | 0.743 | 2 / 14 / 47 / 87 / 127 / 229 | 27 % | 41 % |
  | e1, m1, b16 (PLA) | 0 | 14 to 16 / 23 to 25 / 31 to 34 / 49 to 52 / 99 to 103 / 170 | 5 to 7 % | 45 to 52 % |

  On the opaque subjects of this table the median is code 12 to 47. The two wing pictures read 1 and 2
  because on a transparent wing the median "subject" pixel is membrane over the velvet (the review's
  point), so they are not a measure of a dark body. Tonight's scarab, bright, evenly lit and filling
  84 % of the frame, reads code 169 under the same default (p5 / p50 / p95 = 34 / 169 / 197, MEASURED by
  the reviewer, not independently checked; the finalising pass reads the same median). So the dark body
  is a property of dark, glinting subjects on open ground, not of the default on every subject. Every
  native crop in the census needed a 3x to 6x display gain to be judged.
- Plateaus (pixels with a channel at code 250 or more):

  | Tile | Share of the tile on the plateau | Master inside it, p10 to p90 | Export inside it: sd of the largest channel |
  | --- | --- | --- | --- |
  | scarab (6000, 3000) | 6.8 % | 1.08 to 6.08 tone whites (2.5 stops) | 1.3 codes |
  | scarab (4400, 2400) | 4.0 % | 1.03 to 4.29 (2.1 stops) | 1.5 codes |
  | s2293 (4700, 4300), the lamp's reflection | 23.1 % | 1.37 to 43.9 (5.0 stops) | 0.8 codes |
  | bfly8 (7600, 0) | 6.9 % | 1.04 to 3.13 (1.6 stops) | 1.4 codes |
  | bfly8 (5600, 800) | 10.1 % | 1.05 to 4.44 (2.1 stops) | 1.4 codes |

  On the striped scarab's lamp reflection only chromaticity still varies and the band renders as pastel
  confetti (`s2293-dev-x4700-y4300-s400.png` against `s2293-master-white4-x4250-y4400-s400.png`).
- The flatness is the finish, not the capture (one glint field, `hlview.py`, scarab (6100, 3100), plane
  140): the single 1/30 s frame scaled by the shutter ratio 75 shows the same beaded ridges at the same
  level as the master (p99 2.98 against 2.58 tone whites, largest 17.4 against 16.4).
- The ground under today's key (census.md 3.7, `ground.py`): exactly black over 99.5 to 99.95 % of the
  ground tiles; without the key it sits at luma code 0.1 to 0.8 (median) and 0.8 to 1.1 (99th
  percentile).
- An illustration by the census lane (`tonefix.py`, not a proposal of constants): the kept subject's
  median anchored at display-linear 0.10 asks for +3.7 stops on the scarab, +1.9 on bfly8, +1.1 on
  s2293 and more than +5 on the wing. At overview scale the scarab's copper legs and blue tarsi appear
  (`scarab-tone-current-vs-subject-anchored-overview-reduced8.jpg`). At 100 % on the granule field the
  same global curve is **not** better: it washes the glint field
  (`scarab-tone-current-vs-subject-anchored-x6000-y3000-s400.png`).

From the prototype (rendering.md sections 1 to 3, MEASURED on a prototype; its Python twin of the
product's SDR path matches the product's key-off export to 1 code of 65535 on every sample of both
masters, VERIFIED):

- Where the default puts the subject (placed luminance, 1 = display white):

  | | butterfly | green scarab |
  | --- | --- | --- |
  | subject median | 0.033 | 0.016 (box-6), 0.0076 native |
  | 95th / 99th / 99.9th percentile | 0.24 / 0.67 / 1.9 | 0.37 / 1.28 / 3.4 |
  | largest sample | 27.6 | 34.0 |
  | subject samples over white | 1.1 % | 2.0 % |

- The owner's own recipes (Adaptive at its signature parameters, contrast +5 to +20, highlights +30,
  vibrance +5 to +50), developed with the product on the current master, give the same dark beetle as the
  default (`scarab-owner-recipe-overview-box6.jpg`).
- Planted fine texture (`measure_plant.py`: a band-limited texture, periods 3 to 8 px, 0.05 stop rms,
  multiplied into the master; display codes per stop of fine contrast; identity control reads log gain
  1.000). Green scarab, six 1024 px tiles; zones from the default placement, shares of the subject 56 /
  35 / 7 / 2 %:

  | Variant | dark | mid | bright | glint |
  | --- | --- | --- | --- | --- |
  | A product default | 7.1 | 25.5 | 43.6 | 25.4 |
  | B product, exposure raised to the body level | 30.4 (4.30x) | 43.8 (1.71x) | 17.8 (0.41x) | 3.4 (0.14x) |
  | N proposed: black point 0, body gain, luminance shoulder, constant-hue finish | 29.7 (4.18x) | 42.3 (1.66x) | 18.6 (0.43x) | 6.5 (0.26x) |

  Area-weighted over the subject: default 16.6, proposed 33.0 codes per stop. Butterfly, four tiles (run
  on the lane's first black-point variant, which differs from N by 2 % in the dark cell): 2.01x / 1.49x /
  0.59x of the default in dark / mid / bright.
- **What that table measures, after the review.** "Codes per stop" is the slope of the display curve at
  the pixel's level. It rewards gain and nothing else. Row B is the Exposure control the owner has
  today, raised to the same body level, and it reads 4.30x in the dark zone, more than the proposal's
  4.18x. So 4.18x is the size of a +3.4 stop exposure change on a subject that sits in the toe, not a
  property of the proposed chain. The planted texture is noise free; the master's noise is lifted by the
  same factor, and this measure cannot see it. The shares 56 / 35 / 7 / 2 % are the whole subject's; the
  six tiles themselves hold 43 / 46 / 9 / 1.5 % (the reviewer's re-derivation from the lane's JSON). What
  the chain adds over a plain exposure change is in the last column only: 6.5 against 3.4 codes per stop
  in the glint zone, the roll-off's work.
- **Three subjects, three signs.** The suggested value (median at 0.08) against today's placement:

  | Subject | Stops against today's placement | Displayed fine contrast, dark / mid / bright zone, against the default |
  | --- | --- | --- |
  | granulate scarab, the darkest opaque subject in the corpus | +3.4 | 4.18x / 1.66x / 0.43x (glints 0.26x) |
  | moth (bfly8) | +1.5 | 2.01x / 1.49x / 0.59x |
  | tonight's scarab, without the guard of Specification step 3 | -2.3 | 0.34x / 0.42x / 0.58x |

  The third row is MEASURED by the reviewer, not independently checked (codes per stop default against
  proposed: dark 9.6 / 3.3, mid 36.5 / 15.5, bright 58.7 / 34.0; subject median 0.1500 in master units,
  0.383 of today's white). The finalising pass derived the same -2.26 stops from the same master. The
  lane's own guard (-1 to +4.5 stops in master units) does not stop it: the move is -0.91 stops in
  master units. An automatic rule that can darken a correctly exposed picture by two stops is not a
  default, and without the guard of step 3 it is not a suggestion either.
- **What the proposal costs, stated plainly:** the brightest 9 % of the scarab keeps 0.43x (bright zone)
  and 0.26x (glint zone) of the default's fine contrast, because the whole picture moves up under the
  shoulder. Against raising the exposure by hand, which is the fair comparison at an equal body level,
  the glint zone keeps 6.5 against 3.4 codes per stop.
- Black point (`pedestal_ab.py`, rendering.md 3j). The lane's first version subtracted the ground's
  median from every pixel. It withdrew that after the veil lane's result on the old scarab: there the
  ground's 7 to 12 DN is the velvet's own light and does not lie over the subject, and against the
  darkest third of the body the non-subject light is 4 to 6 % (veil.md 1.7). Side by side on the scarab,
  subtracting bought 6 % in the dark zone by raising the ratio contrast of what was left (operator log
  gain 1.255 against 1.000): a black-point shift. Everything else is the same to 2 %.
- **The cause of the ground's light is not general, its size is** (the review, claim 11; MEASURED by the
  reviewer, not independently checked). On tonight's scarab, which fills the frame, the same colour test
  reads the scene's colour: far ground 2.2 / 7.4 / 2.0 DN (R / G / B), B/G 0.30 with the lit-frame black
  error added, against the scene's 0.227 and the old velvet's 0.62. About four fifths of it is
  scene-coloured. Its size is 0.2 to 0.3 % of the frame's mean far from the subject and 0.4 to 0.5 %
  near it, the same on three exposure times. Whether it is lens veil, defocused subject or velvet lit by
  the beetle is not separated, so whether it lies over the body is not known. If it does, it is over
  10 % of the local level on 1.9 % of tonight's subject blocks, over 5 % on 3.2 %, and under 1 % on
  91 %. So "nothing is subtracted from the subject" (Specification step 1) rests on size, not on cause:
  under 1 % on nine tenths of the body, and a subtraction that is a black-point shift where it is wrong.
  The black point of the subject is open. It can be read per picture, from the ground's colour against
  the frame's.
- The band beside the silhouette (`rim.py`: 3 to 24 px outside the solid subject where the key's matte is
  over 0.5; display codes of coded luma):

  | | scarab median / p90 / share over 4 codes | butterfly |
  | --- | --- | --- |
  | A default | 1.65 / 3.1 / 2.7 % | 0.74 / 1.1 / 0.6 % |
  | B exposure raised | 17.0 / 26.5 / 99.4 % | 2.29 / 3.5 / 4.6 % |
  | N proposed, black point 0 | 15.9 / 25.2 / 99 % | 2.26 / 3.4 / 4.3 % |
  | C pedestal subtracted everywhere (withdrawn; the bound for R1b) | 8.2 / 20.3 / 62 % | 0.41 / 1.6 / 1.4 % |
  | K pedestal only within 12 px of the matte's edge | 14.4 / 24.8 / 70 % | 0.70 / 2.7 / 2.2 % |

  About half of the band's light on the scarab is the velvet's own, seen because the key's matte reaches
  well past the silhouette (its threshold sits one stop over the ground, its widening 8 px more). The
  other half is the subject's: the surface's skirt and defocused edges. ARGUED by the lane: this band is
  the mechanism behind the grey banded ground that got the earlier body lift (Q47) refused.

  Read plainly (the review's point): the proposal's band, 15.9 codes with 99 % of it over 4 codes, is
  the band of a plain exposure raise (17.0). The band follows the gain. The only remedy on record,
  variant C, reads 8.2 codes with 62 % over 4 codes, and it is the withdrawn subtraction; the coverage-
  aware key meant to replace it (Specification step 4) is not built, and 8.2 is its best case. The first
  writing of this item set its acceptance at "at most 9 codes", just above that best case. A band of 8
  codes round the whole silhouette is not a pure black ground. On tonight's scarab the reviewer reads
  the same band at 3.41 codes median in today's photograph (29 % over 4 codes) and 0.65 under the
  unguarded proposal, because the proposal is darker there.
- The ground outside the matte under the proposal. MEASURED, finalising pass, on the lane's own overview
  pictures (8-bit, each pixel the mean of 6 x 6 native pixels, so a pixel is exactly zero only where all
  36 are): `scarab-t0.08-P-proposed-overview-box6.jpg` is exactly black over 68.0 % of the frame and
  `bfly8-t0.08-P-proposed-overview-box6.jpg` over 10.8 %. The keyed ground of the product's default is
  68.6 % and 10.9 % of those frames (the census table above; veil.md 1.1 counts 68.2 % zeros on the
  scarab). Between black and picture, 0.33 % and 0.84 % of the proposed overviews' pixels sit at codes 1
  to 4. In the prototype the lift leaves the keyed ground as black, over the same area, as it is today.
  This is the ground outside the matte only. The band of the row above is inside it.
- HDR (`hdr.py`; subject luminance in nits; run on the withdrawn black-point variant C, which by
  rendering.md 3j differs from N by 6 % in the dark zone and under 2 % elsewhere):

  | | median | p90 | p99 | p99.9 | over 203 nits |
  | --- | --- | --- | --- | --- | --- |
  | scarab, present | 0.77 | 14.7 | 195 | 413 | 0.9 % of the subject |
  | scarab, proposed (H = 4.93, knee at reference white) | 12.0 | 208 | 578 | 767 | 10.2 % |
  | butterfly, present | 3.1 | 26.2 | 142 | 315 | 0.5 % |
  | butterfly, proposed | 11.9 | 96.7 | 330 | 581 | 2.5 % |

- Noise after the lift (rendering.md 3g): the scarab's floor is 0.6 to 1.6 codes rms at display codes 15
  to 66 (default 0.07 to 0.33). At the edge of visibility at 100 %, nothing at a reduction. The lift also
  removes the worst 8-bit case: the scarab's legs move from display codes 2 to 12, where one code is a
  10 to 50 % step, to codes 15 to 100.
- What the lift reveals that the default hid (the lane's judgement from the pictures): defocused legs,
  dust on the specimen, dark rims round some glints, the skirt beside the silhouette.
- The automatic level against today's placement (DERIVED from the recorded baselines, and one count of
  the finalising pass). The prototype's gains are in master units: +3.01 stops on the scarab, +0.62 on
  the butterfly. Against what the default shows today that is +3.41 and +1.50 stops (baseline whites
  1.315 and 1.845, +0.40 and +0.88 stops); M1 reads +1.65. **A picture that moves the other way:**
  tonight's product stack, a 52-plane slice of a subject 340 planes deep that fills 84 % of the frame,
  most of it defocused. Its subject median is 0.150 in master units and 0.383 of today's white (luma
  code 169; the photograph's non-black pixels, every fourth pixel each way). The automatic gain to 0.08
  is -0.91 stops in master units, inside the lane's guard, and -2.26 stops against today's placement:
  the rule would render that picture more than two stops darker than the default does. It is not a
  finished picture, but it is the only frame-filling, evenly lit subject measured, and the lane's rule
  has no guard that sees it. The reviewer reproduced the figure independently. Specification step 3 now
  makes "never darker than today unless asked" part of the rule.

Pictures to judge by, default against proposed:
`scarab-default-overview-box6.jpg` and `scarab-t0.08-P-proposed-overview-box6.jpg` (the root looked at
this pair at overview scale: the ground is black and the animal is readable; orientation only; the
lane's "default" overviews are the product's key-off export, the proposed ones are keyed by the lane's
matte, which also blackens every hole of D1);
`bfly8-default-overview-box6.jpg` and `bfly8-t0.08-P-proposed-overview-box6.jpg`;
`m1-default-overview-box6.jpg` and `m1-t0.08-P-proposed-overview-box6.jpg` (no ground; rendered with the
lane's first finish). Native crops: `scarab-t0.08-x5888-y3072-s380-BCRO.jpg` and
`scarab-t0.08-c0.60-x7150-y2600-s380-ABCD.jpg` (glints: slabs against cores),
`scarab-t0.08-c0.60-x2900-y1050-s380-ABCD.png` (second tile: the band beside the silhouette),
`scarab-x7150-y2600-s500-A-P-E0.6.jpg` (default, proposed, proposed with D4).

Where the two lanes differed, and how each point is settled:

- *Units.* The census asks +3.7 stops on the scarab and +1.9 on bfly8; the prototype's gains are +3.01
  and +0.62. DERIVED from the recorded baselines: the prototype counts in master units and targets 0.08,
  the census counts from the present default and targets 0.10. Adding the baseline whites (+0.40 and
  +0.88 stops) and the target ratio (+0.32) gives +3.73 and +1.82. The lanes agree.
- *The white percentile.* Settled from the source under Mechanism 1: 99.9 in both rules.
- *Keeping glint texture.* The census proposed (its part (c)) compressing only a large-scale base from an
  edge-preserving low-pass at about 30 px. The rendering lane measured that construction (a bilateral
  lattice) and it does not work on these subjects: D4.
- *Acceptance.* The census asks for a subject median code of 70 to 110 and a plateau sd above 8 codes;
  the rendering lane asks for planted-texture ratios. DERIVED here for a neutral: a target of 0.08 is
  code 80 before the display contrast curve and code 69 after it (sRGB 0.3133, curve 0.2691); the
  census's own target of 0.10 is code 79. So the lane's default target misses the census's band by one
  code, and the band corresponds to targets of 0.083 and up. Acceptance step 9 is restated on the
  target. Which target is the owner's choice.
- *Negative luminance in these masters.* Settled in D1: the census's count stands, and the rendering
  lane's zero comes from its matte classing every hole as ground. The prototype's rule for those colours
  was exercised on three synthetic colours only, and its pictures cannot show whether it works.

Not measured: anything in the product; the automatic level on finished pictures of more than two subjects
(the striped scarab and the life-size weevil were withdrawn behind the render lock; tonight's scarab is a
slice); the automatic level across the owner's library; the band with any remedy built; the noise the
lift raises, by any measure that sees noise; the roll-off without the lift; the pictures on an HDR
display; the owner's preference.

**Specification.** Per pixel, in this order. Steps 1 to 3 are rendering R1, step 4 is R1b, step 5 is R2.
D3 completes the chain; the lane specifies D2 and D3 as one change behind one switch.

1. *Black point: zero on the subject.* Nothing is subtracted from subject pixels: no pedestal, no ground
   level, no black-point shift. The ground goes to black by the key's matte, as today. This rests on the
   size of the smooth light (0.2 to 0.5 % of the frame's mean; under 1 % of the level on nine tenths of
   tonight's body), not on its cause, which is open on a frame-filling subject. A diagnostic, no pixel
   change: when a photograph opens, report the far ground's level over the frame's mean and its colour
   against the frame's (the reviewer's construction: 16 x 16 block means, rings by distance from the
   subject). A reading over 1 % of the frame's mean is veil.md's own line for reopening the question.
2. *Body median.* `body_median: f32`, the matte-weighted median of the master's luminance on the gamut
   limit's lattice; the whole frame when no ground was keyed. One lattice pass when a photograph opens.
3. *Body gain.* `p = v * g`, `g = target / body_median`, target 0.08 of display white by default. The
   gain multiplies the three channels whatever their sign. A colour outside the gamut then passes the
   knee (largest channel kept), a channel still negative is set to zero, and the colour is toned on the
   luminance it then has. Only a pixel with no positive channel is black.
   Guards, the lane's: the automatic gain is limited to -1 to +4.5 stops in master units, and limited
   further so that the darkest decile's noise stays under 1.5 display codes (from D7's map, or the
   channel-independence estimate of rendering.md 3g until it exists).
   *The rule never darkens.* Master units are not display units (the three masters measured have whites
   of 1.315, 1.845 and 0.392), so a limit in master units does not bound how far a picture moves from
   what the owner sees today. The suggested level never places a picture darker than today's rule does:
   `g = max(target / body_median, g_today)`, with `g_today` the gain of the present white rule. On
   tonight's scarab that is today's placement exactly (the unguarded rule asks for -2.26 stops). Only
   the owner's hand on the Body control takes a picture down. This is part of the rule, not an option.
4. *The band beside the silhouette must be black first. A key that knows coverage (R1b; specified, not
   prototyped, and not enough as it stands).* The requirement: with Body at its suggested value the
   band 3 to 24 px outside the solid subject is no brighter than the same picture's default renders it
   (median and share over 4 codes; 1.65 codes and 2.7 % on the scarab, 0.74 and 0.6 % on the moth).
   Until a build meets that on the scarab, the Body control is not shown in the desktop and the engine
   switch stays a research switch. The lane's remedy follows; its best case in the prototype is 8.2
   codes, so it does not meet the requirement alone. Inside the matte, where a pixel has no
   subject coverage (no focus evidence in the fold's depth pass: velvet never comes into focus), subtract
   the ground region's per-channel median and shrink what is left below 3 sigma of the ground's noise,
   before the gain. Where the subject covers, nothing. This is the only subtraction in the chain and it
   acts on pixels that show the ground, never on the subject, so it does not depend on what the
   ground's light is made of. Level alone cannot tell the two apart (the darkest cuticle is about twice
   the velvet). The coverage map is the fold's
   ([F1](fold.md#f1-the-depth-product)): the depth product fills a cell with no confident peak from its
   neighbours (fusion.md 5.2), so this step needs the unfilled flag, "no confident peak at any plane",
   written beside it. That flag is a requirement on F1 that its specification does not yet list as an
   output. Also from the census (R4): taper the key's kept neighbourhood from the subject's edge to black
   over its width in place of a hard cut (the moat about 10 px wide round hair tips and specks is one
   code or less today and visible with the shadows lifted three stops), and let the key's threshold
   follow the Body gain.
   A second arm, proposed here, not prototyped: the lift itself follows coverage. The gain is `g` on
   the solid subject and falls to `g_today` across the matte's margin:
   `g_px = g_today * (g / g_today)^c`, with `c` the coverage (1 on the subject, 0 where nothing ever
   comes into focus). The band then keeps today's placement by construction and the requirement is met
   wherever `c` is right; the price is a gain gradient at the silhouette, which on hairs and defocused
   edges may read as a dark rim. Which arm, both, or neither is for a prototype on a master to say. If neither meets the
   requirement, the Body lift is not offered and what is left of D2 is the roll-off of step 5 at today's
   placement, which lifts nothing and has to be measured on its own.
5. *Shoulder on luminance, sized by the display's headroom.* `H` = 1 for SDR, peak over reference white
   for HDR (also the desktop's measured headroom). Knee `k_s` = 0.5 H for SDR, reference white for HDR.
   `T` = the picture's brightest subject sample after step 3 (floor 1). Identity to the knee, then

   ```text
   Y' = k_s + (H - k_s) * ln(1 + a (Y - k_s)) / ln(1 + a (T - k_s))
   a solves (H - k_s) a = ln(1 + a (T - k_s))        (slope 1 at the knee)
   ```

   Nothing clips; gradation is kept up the whole glint range. One function of (knee, T, H) replaces
   `highlight_shoulder` (SDR) and the straight line above white in `developed_sample` (HDR); `avif.rs`
   and `hdr-display.wgsl` take it with their own H.
6. *Ground key as today:* exact zero outside the matte.
7. *Where.* A new optional recipe field `body: { target, median }`, seeded when the photograph opens
   exactly as `backdrop` is (the `ground_key_seeded` pattern; `uses_finishing` then keeps old builds off
   the recipe). `LinearImage::display_linear` and `developed_sample` apply it in place of
   `DisplayBaseline::place` when present. The engine's photograph calls the same function: today that
   path has its own placement (`develop_pixel` in `image_out.rs`: `Tone::gain`, the Q47 `BodyCurve`,
   then `strehl_edit::highlight_shoulder`), so it is given the new function too. One uniform and one
   multiply per pixel in the preview.
8. *Controls.* "Body": stops about the suggested level, -2 to +3; the existing exposure stays a plain
   gain after it. "Highlights": the knee, 0.3 to 0.9 of H. "Glint colour": 0 keeps chroma by holding
   lightness down, 1 lets cores go white; default 1. Only the value 1 exists: the prototype's OKLab
   finish accepts the parameter (`white` of `finish_ok` in `rendering/pipe.py`) and never uses it
   (VERIFIED by reading, finalising pass), and the record gives no formula for other values. The control
   is specified by intent and must be designed with D3 before it is offered. On a transparent subject
   (the clear wing: 63 % of the kept pixels of c14989a sit at ground level, and 4 883 and 2 171 visibly
   lit pixels are cut on the two wing pictures) the key is offered as off and the median is the frame's.
9. *Switch and default.* With the Body field absent the bytes are today's. For the engine's photograph,
   proposed here: the existing `STREHL_TONE_BODY` keeps `off` (default) and `on` (Q47 as it is) and gains
   `median` for this chain, so the refused form and the new one can be rendered side by side from one
   build. The lane proposed Body on by default for new photographs. **That is not proposed here.** Body
   is an explicit control: a photograph carries the field only after the owner sets it, and no step of
   this plan turns it on by default. The reasons are the three subjects above (the rule's sign depends
   on the subject), the band, and the owner's earlier refusal of a body lift as a default.

What is different from the body lift the owner refused (source read in the finalising pass; the right
column is the prototype):

| | Q47, `STREHL_TONE_BODY=on` (exists, default off) | D2 |
| --- | --- | --- |
| When it acts | only when the body's median lies 5 stops or more under the diffuse top | always, within the guards |
| Body level | 0.053 of white (0.85 / 16) | 0.08 by default, a control |
| Black point | moved up to just over the ground's level (the ground's 99.5th percentile plus three toe widths), for every pixel, the subject included | zero; nothing is subtracted from the subject |
| How the ground goes black | by that black point; before it existed, the lift raised the ground to a banded grey | outside the key's matte: exact zero, the same area as today (68.0 % against 68.2 to 68.6 % on the scarab). Inside the matte's margin: not black (15.9 codes median on the scarab against 1.65 today) until step 4's requirement is met |
| Can it darken a picture | no: it acts only on a dark body | not unless asked (step 3); the lane's rule would, by 2.26 stops on tonight's scarab |
| Default | off; refused by the owner as a default | never a default; an explicit control, not offered until the band is black |
| Above the body | a curve on the largest channel with the hue kept, then the 0.8 shoulder: plateaus stay | one logarithmic shoulder on luminance up to the brightest sample; colour handled by D3 |
| HDR | no part of it | the same function at the display's headroom |
| Where | the engine's photograph at render time | a recipe field in develop; the engine's photograph calls the same function |

ARGUED: Q47's ground black is the same kind of operation as the lane's withdrawn variant C, a level taken
off every pixel, which on the scarab's dark cuticle raised the ratio contrast by a quarter (log gain
1.255). Whether the light it took off lies over the body is known for the old scarab (it does not) and
open for a subject that fills the frame. What remains of the old complaint under D2 is the band inside
the matte beside the silhouette (15.9 codes median on the scarab, 1.65 today). Step 4 is not an answer
to it yet: its best measured case is 8.2 codes.

**Acceptance.** Controls first: the planted texture's identity control reads 1.000; the Python twin
matches the product to 1 code; a subject meant to be dark must be recoverable with Body at -2. The
planted texture measures gain only, so it is used below against the Exposure control at an equal body
level, never against the default.

1. *The chain adds nothing but the roll-off.* Planted texture in the dark, mid and bright zones within
   5 % of what the Exposure control gives at the same body level (measured on the scarab: 29.7 against
   30.4, 42.3 against 43.8, 18.6 against 17.8 codes per stop). In the glint zone at least 1.5x the
   Exposure control's (measured 6.5 against 3.4, 1.9x; the lane's R2 text quotes 6.3, the withdrawn
   black-point variant's figure). No sample at the display maximum except T's neighbourhood (count under
   0.01 %).
2. Operator log gain 1.000 +- 0.01 on subject pixels (no black-point shift).
3. **The ground.** Ground samples outside the matte exactly 0, and the exact-zero share of each test
   picture equal with Body on and off. **The band** 3 to 24 px outside the solid subject, with Body at
   its suggested value: median and share over 4 codes no higher than the same picture's default (1.65
   codes and 2.7 % on the scarab, 0.74 and 0.6 % on the moth), on the scarab, the moth and one dark
   subject, and no step over 1 code across the key's contour. The owner then judges the native crop
   (`scarab-t0.08-c0.60-x2900-y1050-s380-ABCD.png` is the prototype of that place without any remedy).
   Failing input, run first: the prototype without step 4 must fail this test (it reads 15.9 codes).
4. *Never darker.* On tonight's product master, and on any picture whose median already sits above the
   target under today's rule, the suggested level equals today's placement to the bit. The butterfly's
   suggested gain stays under 1 stop in master units (0.62).
5. A planted colour of negative luminance and one positive channel renders above code 8 at white, and
   `holes.py` (D1) reads 0 on the eight pictures with the Body chain on, on outputs that are not
   multiplied by the rendering lane's matte.
6. *The library column* (the review's cheapest experiment; no render): one lattice pass per master over
   the owner's library, printing the suggested Body gain against today's placement for every picture,
   with and without the guard. The sign and spread of that column say whether a median target is a
   usable suggestion at all. Reported before anything is built.
7. *Noise.* The darkest decile's noise after the lift, in display codes, by a measure that sees noise
   (D7's map, or the channel-independence estimate of rendering.md 3g), reported beside each lifted
   picture; the guard of step 3 holds it under 1.5 codes.
8. HDR export of the scarab: subject median at least 8 nits and at least 5 % over 203 nits (measured 12.0
   and 10.2 % on variant C). SDR and HDR renditions equal to 1 code below the SDR knee. The lane writes
   "below the HDR knee"; with the SDR knee at 0.5 and the HDR knee at reference white the two renditions
   differ between the knees by construction, so the test is taken below the lower one.
9. From the census, where the rule lifts: the subject's median display code within 3 codes of the code
   the target implies (69 at 0.08, 79 at 0.10; the census's band of 70 to 110 is met from a target of
   0.083 up); the sd of the largest channel inside what is plateau today above 8 codes; hue of in-gamut
   mid-tones unchanged (D3 measures it). Where the guard holds, the median stays where today's rule
   puts it (169 on tonight's scarab).
10. Desktop: preview drag p95 within 1.2 ms of today's.

**What must hold before the control is offered.** Build D2 behind its switch as a research arm. Show
the Body control in the desktop only when all of these hold:

- acceptance step 3 in full: the keyed ground exactly as black as today, pixel for pixel, no contour
  where the matte ends, and the band no brighter than the default's on the scarab, the moth and one dark
  subject, with the owner judging the native crop and not only the number;
- acceptance step 4: the suggested level never darkens a picture;
- acceptance step 6 is in hand and the owner has seen it;
- D1 is in the build.

It is never a default. Once it is offered, the owner's choices are the target (0.08 or 0.10), the knee
(0.5), cores to white, and whether to use it on a given picture. The pairs named under Evidence are
what there is to judge the look by today; they are not a promise about the band.

**Cost.** None measurable per pixel; one lattice pass when a photograph opens. Step 4 reads a flag the
fold already has to compute (F1); its cost there is not estimated. The cost in the picture is stated
under Evidence: bright tones and glints lose (0.43x and 0.26x on the scarab), and noise rises with the
lift.

**Risks.** No remedy makes the band black, and the Body lift is then never offered. The lift shows what
the merge left in the darks (ringing round glints, the skirt, defocused parts, dust) and raises the
noise by the same factor, so faults of sections 3 to 5 matter more after it. A black beetle's median may
sit in the noise (the guards). A subject meant to be dark (Body down). More of the picture is under
compression than today (knee 0.5 against 0.8): the butterfly's bright zone keeps 0.59x of its default
fine contrast, which the Highlights control is for. A median target has the wrong sign on some subjects;
the guard turns that into "no change", which on such a subject makes the control's suggestion empty.

**Falsified by.** The band staying above the default's with both arms of step 4 built (the lift is then
withdrawn and only the roll-off is left to judge). The library column showing the suggested gain
negative or near zero on most of the owner's pictures. The owner preferring the present default, side by
side on the scarab and the moth with Q47 as the third panel. Cores going white reading as clipping
(Glint colour then defaults lower, once it exists).

**Depends on / interacts with.** D1 (ships first; D2's own rule for colours of negative luminance needs
D1's step 3 too). D3 (same switch; the roll-off's colour behaviour is D3's). [F1](fold.md#f1-the-depth-product)
(the coverage flag for step 4, for either arm). D7 (the noise guard). D4 (returns part of the
bright-zone contrast). [P2](before-the-fold.md) and sections 3 to 5: every fault they remove in the
darks is one a lift would otherwise show.

### D3. Contrast and gamut at constant hue

Lane label: rendering R3.

**What the owner will see.** A colour keeps its hue as it gets brighter or darker. Golds no longer turn
redder in the shadows and greener in the highlights, and a glint's core goes to white as it gets
brighter instead of sticking at a saturated plateau.

**Mechanism.** The display contrast curve is applied to each channel, which turns hues (it is also what
sets the picture's saturation: 1.20 to 1.33 times the scene's in the mid tones). The shoulder on the
largest channel keeps chromaticity, so chroma above white stays at its maximum at any brightness. A
linear blend toward grey is not hue-constant either (cyan -12.7 degrees at +2 stops).

**Evidence.** MEASURED on a prototype (`hue2.py`, rendering.md 3c): thirteen real colours (patch means of
the two masters) swept over 12 stops; worst OKLab hue drift of the output against the scene colour where
output chroma exceeds 0.02, median / maximum over the colours:

| Finish | Hue drift, degrees |
| --- | --- |
| product (largest-channel shoulder, per-channel contrast) | 7.4 / 10.4 |
| luminance shoulder, per-channel contrast | 7.4 / 10.3 |
| luminance shoulder, contrast on luminance, linear grey blend | 6.0 / 19.7 |
| the same with the ratio power | 2.4 / 10.0 |
| OKLab finish, after the product's knee | 0.0 / 2.3, constant with exposure |

The 2.3 degrees is the knee's own move on the three colours outside the gamut, the same at every
exposure; the drift with exposure is 0.0 for all thirteen. Golds in the product run from -9 degrees in
the shadows to +8 in the highlights. The OKLab finish reproduces the product's saturation (1.25 to 1.35
at -4 to -2 stops at kappa 1) without the turn. With the contrast on luminance alone (kappa 0) the
butterfly's orange goes pale (`bfly8-t0.08-c0.60-C-overview-box6.jpg`). The pedestal does not enter this
measure. Not measured: the cost in the product, smoothness, blues side by side, any gamut but sRGB (the
prototype reduces chroma into sRGB only).

**Specification.**

1. First the product's saturation knee, with the picture's lattice limit as today (largest channel kept,
   the others drawn toward it); then any channel still negative is set to zero. The record reads two
   ways on this step: its chain keeps the knee, its "Where" line lists the knee among what is replaced.
   The prototype that produced every number above keeps it (`finish_ok` in `rendering/pipe.py`, read in
   the finalising pass), and the 2.3 degree offset is the knee's. The specification follows the
   prototype. Dropping the knee and letting step 5 alone bring the colour in is an arm, judged on that
   offset and on the blues.
2. After D2's shoulder: `x = srgb(Y')`, `T(x)` the display contrast curve, `Yd = srgb^-1(T(x))`.
3. Scale the pixel's OKLab lightness and chroma by `(Yd / Y)^(1/3)` (exact for a neutral); lightness is
   limited to 1.
4. Scale chroma further by `1 + kappa (gamma - 1)`, with `gamma = x T'(x) / T(x)` the curve's log-log
   slope. `kappa` default 1, which gives the saturation the per-channel curve gave, to first order.
5. Reduce chroma at constant lightness and hue until the colour is inside the output gamut. The
   prototype's bisection (20 halvings) is replaced by the closed-form gamut intersection for OKLab: one
   polynomial root with one Halley step per out-of-gamut pixel. P3 and Rec.2020 use their own cusp
   tables.
6. Where: `LinearImage::display_finish` (replacing the grey blend and the per-channel encode and
   contrast; the knee stays as step 1) and the HDR finish; a shader twin.
7. Switch: the same as D2's; off is today's bytes.

**Acceptance.** Control: a neutral ramp unchanged to 1 code. Hue drift with exposure over the thirteen
colours under 1 degree (measured 0.0; product up to 10.4; a constant offset of up to 2.3 degrees remains
for colours the knee moves). Mid-tone saturation within 5 % of the product's on those colours. Preview
p95 within 1.2 ms of today's.

**Cost.** UNVERIFIED in the product: only numpy prototypes ran. Per pixel: an OKLab round trip, and one
root with one Halley step for out-of-gamut pixels.

**Risks.** Blue and violet are where OKLab's hue lines are least exact. Colours outside the spectral
locus (D8) get a defined hue, not a correct one.

**Falsified by.** Side-by-side crops of blues looking more purple than today's.

**Depends on / interacts with.** D2 (one change; the "Glint colour" control is defined here or not at
all). D2's lift waits on the band beside the silhouette; this item lifts nothing and does not wait on
it, but it has only been rendered together with the lift, so on its own it has to be measured again at
today's placement. D1 (the same colours). D8 (9.3 % of the scarab is outside Rec.2020 through the matrix; this item
only decides how such a colour is brought in).

### D4. Relief: a local Laplacian step (optional, off by default)

Lane label: rendering R4.

**What the owner will see.** A little more form in the elytra and more of the cuticle between the glints,
at slightly less brilliance. A refinement and a matter of taste.

**Mechanism.** D2 lifts the body with a global curve, which compresses the bright end. A local operator
can compress large steps and keep small ones. The kind matters. A bilateral lattice over position and
level, which is how the product's Adaptive treatment is built (20 x 13 x 33 nodes, at most 1 stop), is
not detail-preserving on these subjects: where glints and body interleave at a few pixels its base
follows the pixel's own level and the operator reduces to the global curve. A local Laplacian pyramid
does not have that failure.

**Evidence.** MEASURED on a prototype (rendering.md 3a, 3b).

- Planted texture on the scarab, codes per stop (multiple of the default), run on the lane's first
  black-point variant: with the local Laplacian (sigma 1 stop, beta 0.6) dark 29.3 (4.15x), mid 40.6
  (1.59x), bright 21.7 (0.50x), glint 10.0 (0.39x); without it 31.4 / 42.7 / 18.3 / 6.3. So +19 % in the
  bright zone and +59 % in the glint zone for -5 to -7 % elsewhere. Butterfly: 2.12x / 1.41x / 0.77x
  against 2.01x / 1.49x / 0.59x.
- Operator log gain on the scarab, mid / bright / glint (1 = the texture's ratio contrast kept): global
  gamma 0.64 / 0.61 / 0.60; bilateral lattice (198 x 132 x 39 nodes) 0.72 / 0.64 / 0.62; local Laplacian
  0.88 / 0.78 / 0.76.
- Controls (`llf_test.py`): identity (beta 1) 1e-6 stops; a synthetic 5-stop step with a 0.1 stop
  texture on both sides at beta 0.5 keeps the texture at 0.990 / 0.997, leaves a step of 2.99 stops
  (the law gives 3.00) and a profile flat to 0.1 stop over 64 px. A first version compressed the
  residual linearly and drew a 0.27 stop halo; the control caught it.
- The lane's judgement from `scarab-t0.08-E-laplacian-overview-box6.jpg` and
  `scarab-x7150-y2600-s500-A-P-E0.6.jpg`: beta under about 0.5 starts to look processed.
  `scarab-relief-c0.55-t0.10-overview-box6.jpg` (the lattice with darks lifted) is flat and
  over-saturated: the look to avoid.

**Specification.**

1. `rendering/llf.py` is the reference: log2 luminance; sigma 1 stop; alpha 1; beta the control (1 off,
   0.6 the look tested); levels to the coarsest; the residual follows the same law about the Body level;
   pyramids normalised by the matte so the ground carries no weight. No level is subtracted anywhere:
   the operator works on ratios about the Body level.
2. It is a neighbourhood operation: run once per (master, beta) on the GPU into a gain texture at native
   size (about 35 pyramid builds over the level samples), cached; the preview multiplies by it. While
   the control is dragged, a half-size gain texture upsampled is the stand-in.
3. Control: "Relief", off by default.
4. Do not build the lattice form of it, and do not enlarge the Adaptive lattice for this purpose.

**Acceptance.** Synthetic step control: profile flat to 0.1 stop. Planted texture log gain at least 0.85
in the mid zone and 0.75 in the bright and glint zones at beta 0.6 (measured 0.88 / 0.78 / 0.76). The
band beside the silhouette not above D2's. Ground exactly 0.

**Cost.** UNVERIFIED on the device. The numpy prototype takes 8.3 s per megapixel (39 level samples), so
about 8 minutes for a master on the CPU as written. Interactive only through the cached gain texture.

**Risks.** The processed look below beta 0.5. A cost that keeps it from being interactive.

**Falsified by.** Proposed here (the lane names none): the device version not reaching an interactive
preview through the cache, or the owner seeing no gain over D2 alone at beta 0.6.

**Depends on / interacts with.** D2 (it acts about the Body level). The owner's existing Adaptive
recipes: the finding says they cannot open these pictures however they are tuned.

### D5. Reduced exports: resize in scene-linear light, then tone, then sharpen

Lane label: rendering R5.

**What the owner will see.** A web-size copy that sparkles as the full-size picture does, with no dark
holes beside glints.

**Mechanism.** The product develops at native size and resizes the display-linear result. A glint that
was compressed by the tone curve before the resize contributes less to the reduced pixel than its light
would. Reducing in scene-linear light first is what a coarser sensor would have recorded. That needs a
kernel with no negative weight: Mitchell's largest negative weight is -0.035 of the kernel's scale
(DERIVED), which beside a glint 30 times the body and at least an output pixel wide is a hole as deep as
the body is bright (Lanczos 3: -0.148).

**Evidence.** MEASURED on a prototype (`resize_order.py`, factor 4, the same box filter both ways, two
1520 px regions of the scarab; the "proposed" rows were run on the withdrawn black-point variant C,
which stands to within 2 % outside the dark zone by rendering.md 3j):

| Chain | Order | Mean display luminance | Pixels over display 0.8 |
| --- | --- | --- | --- |
| default | tone then resize | 0.0321 / 0.114 | 0.24 % / 2.4 % |
| default | resize then tone | 0.0345 / 0.123 | 0.83 % / 4.9 % |
| proposed (D2) | tone then resize | 0.166 / 0.434 | 2.7 % / 11.6 % |
| proposed (D2) | resize then tone | 0.180 / 0.460 | 3.9 % / 15.0 % |

Tone-then-resize loses 6 to 8 % of mean luminance and a third to two thirds of the bright pixels in
glint fields (`scarab-resize-order-f4-x6600-y2200-s1520-AD-AS-CD-CS.jpg`). Transfer at reduction 4
(DERIVED, at 0.125 / 0.25 / 0.375 / 0.5 cycles per output px): Mitchell with the default sharpening 1.05
/ 1.08 / 0.90 / 0.57; a tent of width two output pixels with unsharp 0.6 at 0.8 px 1.05 / 1.07 / 0.91 /
0.62, with no negative weight (aliasing at 0.75 cycles 0.084 against Mitchell's 0.045).

**Specification.**

1. Matte-premultiplied master reduced with a non-negative kernel: a tent of width two output pixels.
2. Develop at the output size.
3. Unsharp 0.6 at 0.8 px in the coded domain, the result held inside the local 3 x 3 range of the
   unsharpened picture.
4. Where: `export-pipeline.rs` stage order for resized exports (the Web preset) and the desktop's
   zoomed-out view, which also cures its aliasing (the audit's item 6).
5. Full-size exports are untouched.
6. Switch, proposed here (the lane names none): `export.resize_order = tone-first | linear-first` in the
   export preset, default `tone-first`, which is today's bytes.

**Acceptance.** Full-size exports byte-identical to before. Transfer through the chain within 0.05 of
Mitchell with default sharpening to 0.375 cycles per output px. Pixels over display 0.8 in the two
scarab regions at least the resize-then-tone figures of the table. No sample under the local minimum.

**Cost.** Not estimated by the lane. ARGUED: the develop runs on fewer pixels for a reduced export, so
the export should not get slower.

**Risks.** Small glints twinkle more (aliasing 0.084 against 0.045).

**Falsified by.** Proposed here (the lane names none): visible aliasing on glint fields in the owner's
2546 px exports that Mitchell did not show.

**Depends on / interacts with.** D2 (the gain in bright pixels is larger with it). Not proposed: Lanczos
or Mitchell in scene-linear light.

### D6. Gain-map export

Lane label: rendering R6.

**What the owner will see.** One file that is right on an SDR display and on an HDR display.

**Mechanism.** An SDR base picture plus a map of how much brighter each pixel is in the HDR rendition.
D2 makes the two renditions the same function at two headrooms, so the map is small and sparse.

**Evidence.** MEASURED on a prototype (rendering.md 3e, on the withdrawn black-point variant C; see D2's
HDR table): the map is non-zero on 14 % of the scarab (over one stop on 6 %), at most 2.28 stops. It
must be stored at full size: at 8 bits full size it reproduces the HDR rendition to 0.16 PQ codes rms
(10-bit); at half size 8.1 rms and 46 at the 99.9th percentile; at quarter size 16 and 77, because
glints are a pixel or two wide. File size UNVERIFIED.

**Specification.** SDR base = the SDR rendition. Map = log2(HDR / SDR) of luminance, 8 bit, full size,
range 0 to log2 H. ISO 21496-1 metadata. JPEG first (widest support), AVIF when the in-tree container
gains the derived item. A new export format beside the existing ones: nothing changes for a file the
owner exports today. Not proposed: a reduced gain map.

**Acceptance.** Reconstruction of the HDR rendition within 0.5 PQ codes rms. The SDR base byte-equal to
the SDR export.

**Cost.** One more 8-bit plane per export; size not measured (the map is zero on 86 % of the scarab).

**Risks.** ARGUED here (the lane names none): viewer support for the metadata varies; the plain HDR AVIF
and the SDR file remain.

**Falsified by.** Proposed here: the reconstruction missing 0.5 PQ codes rms at full size on a glint
field.

**Depends on / interacts with.** D2 (without one roll-off for both renditions the map is not small).

### D7. A noise map from the fold, and what reads it

Lane label: rendering R7.

**What the owner will see.** Nothing directly. Guards and thresholds that follow the picture's real
noise: the Body level on a thin stack, the sharpening threshold, an optional clean-up of dark tones.

**Mechanism.** No per-pixel noise figure exists on the default backend (`--n-eff-map` is estimator-only;
`--confidence-map` is rank balance at the cost of a second pass). The fold accumulates sum(w) per band
for its output. One more accumulator, sum(w^2), for the finest band gives, with the injected noise
model, sigma per pixel at no extra pass.

**Evidence.** MEASURED on masters (rendering.md 3g).

- The channels of a four-shot master come from different exposures of each site, so noise is independent
  between them and texture is common. In the smoothest tenth of dark blocks the channel-independent part
  is 1.8 % (R) to 4.2 % (G) of level on the scarab, 3.2 to 3.6 % on the butterfly, 4.2 to 5.7 % on M1 (31
  planes), and about 11 % in M1's darkest smooth windows.
- A finish denoise on M1's dark windows, synthetic control first (white noise, texture at 1 sigma keeps
  0.49 through a wavelet threshold and 0.51 through non-local means): wavelet (a trous, 3 scales, 1.5
  sigma) keeps 0.37 to 0.39 of the fine-band power and 0.68 to 0.73 of the planted texture; non-local
  means 0.74 to 0.77 and 0.86 to 0.92. Useful on thin stacks, a trade everywhere. On a deep stack the
  lift does not need a denoiser.
- Not measured: the accumulator in the engine; the map against a measured sigma.

**Specification.**

1. In the fold, beside sum(w) of the finest band, accumulate sum(w^2). With the injected model this is a
   sigma per pixel: a plane the size of the half-resolution luma, written beside the master.
2. Readers: D2's guard, the restoration's gate, the output sharpening's threshold, and an optional
   dark-tone denoise (non-local means on log luminance, strength from the map) for thin stacks, off by
   default.
3. Switch: default off; off writes no map and the master is byte-identical.

**Acceptance.** The lane gives an acceptance for the denoise only: planted 1-sigma texture gain at least
0.85 with fine-band power under 0.8 on M1's dark windows (measured 0.86 to 0.87 and 0.74 to 0.77), after
the synthetic control above. For the map itself, proposed here: on a flat patch the map's sigma within
10 % of the sigma between the odd-plane and even-plane halves of one stack, and equal to the injected
model on a synthetic stack; a map that passes neither is not read by anything.

**Cost.** One accumulator and one half-resolution plane; no extra pass (ARGUED by the lane, not timed).

**Risks.** A map that is a model, not a measurement: it inherits the noise model's errors. Two are known
from this round. The swinging sites of [P2](before-the-fold.md) are outside the model. A group the
engine rebuilds from measured positions carries 0.91 to 1.87 times (median 1.07) the variance of an
assembled plane, as the engine's own log states for 22 of 52 groups of tonight's product stack
([P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly)); the accumulator must take that stated
figure per group or the map reads low there (ARGUED).

**Falsified by.** Proposed here: the map disagreeing with the half-stack sigma by more than the model's
own error.

**Depends on / interacts with.** [F2](fold.md#f2-matched-filter-fusion-of-the-finest-band-and-of-noise-limited-detail). The root's
note, ARGUED: a matched filter's weights are analytic, so the output variance per pixel falls out of the
same sums and this item is nearly free once F2 exists; under today's election the map must be accumulated
as specified. [R3](restoration.md) (the restoration's gate reads it). D2 (the guard). D9 (the learned
lane asks for the same accumulator, weighted by the model's variance, in place of its robust estimate).

### D8. Camera colour: a chart frame, and the matrix on narrow-band colour

Lane label: rendering R8.

**What the owner will see.** A white balance that is measured for this lamp instead of assumed, and
fewer colours forced in from outside every display's range.

**Mechanism.** As-shot white balance is one fixed preset on every stack (R 1.7842, B 2.5732, about 3400
K): consistent, not verified. The corpus holds no neutral reference. The camera's 3 x 3 matrix
extrapolates on narrow-band structural colour and throws it outside every real gamut; the knee (SDR)
and the grey blend (HDR) then desaturate it.

**Evidence.** MEASURED values, the inferences ARGUED (rendering.md 3h).

- M1's brightest 0.02 % of samples read R/G 0.67 [0.49, 0.86], B/G 1.08: not a white. A specular on
  these insects is structurally coloured.
- In M1's master the razor blade's steel face reads R/G 0.85 to 0.87 and B/G 1.28 to 1.35 in three
  regions, and the black printed plastic beside it 0.85 and 1.40. Steel and black plastic are near
  neutral, so either both carry the rig's surroundings or the preset renders neutrals blue by about 0.2
  stop in red and 0.4 in blue. The product's own white-balance pick on the blade would set temperature
  +58, tint -14. Applied to the scarab the gold deepens and the legs lose blue
  (`scarab-t0.08-P-proposed-blade-neutral-overview-box6.jpg` beside
  `scarab-t0.08-P-proposed-overview-box6.jpg`). Only a grey card or the owner's eye on the specimen can
  decide.
- Share of visible subject samples with a negative channel: scarab 17.7 % in sRGB, 10.7 % in Display P3,
  9.3 % in Rec.2020; butterfly 2.5 / 1.0 / 0.8 %; M1 0.1 / 0 / 0 %. The scarab's glint cores read B/G =
  -0.18. Wide-gamut export gains the 7 points between sRGB and P3; the rest is matrix error.

**Specification.**

1. By hand, once, no code: one four-shot frame of a grey card and a colour chart (24 patches with a grey
   row) under the rig's lamp at the working aperture. It gives the lamp's white and a matrix for this
   lamp. Take it with the lamp settled, which is measured and not assumed (C5's twenty identical
   frames reading under 0.3 % rms): the lamp's level was unsettled twice on the night measured, by 1 to
   2.6 % rms, and its colour moves a little with the level (exposure.md section 1).
2. The white then lives in the rig's profile and seeds every master; the camera's as-shot value stays
   the fallback. Until then the white-balance pick already in Develop, on a neutral placed in a test
   frame, is the manual route.
3. Research item, size unknown: for the colours outside Rec.2020, the camera's spectral sensitivities
   (published for this sensor family; UNVERIFIED for the A7CR) and the lamp's spectrum, to fit the matrix
   with the constraint that monochromatic light lands inside the locus; or a scene-referred gamut
   compression toward the locus before the tone curve.

**Acceptance.** The lane names none. Proposed here for steps 1 and 2: the chart's grey row neutral to
1 % in R/G and B/G in a master made with the rig's white, and the 24 patches' mean colour error reported
against the as-shot matrix. For step 3 none yet: it is research.

**Cost.** One frame by hand; one field in the rig's profile.

**Risks.** ARGUED here: a chart lit at one angle on a rig built for speculars; the frame must avoid the
lamp's reflection on the chart.

**Falsified by.** Proposed here: the grey card reading neutral under the present preset. Then the
blade's cast is the surroundings and step 2 changes nothing.

**Depends on / interacts with.** [C5](capture.md) (once settled the lamp's colour is steady to 0.2 %, so
one white holds). D3 (what happens to out-of-locus colours). D1 (the same colours).

### D9. Learned restoration from the stack's own halves (tried with controls; not proposed)

Lane label: learned (the whole lane).

**What the owner will see.** Nothing: this item proposes no change. It records what a learned clean-up
stage buys today, so that the question need not be asked again until the fold changes.

**Mechanism.** A small network (bias-free, 10 layers of 3 x 3 convolutions, 48 channels, 168 912 float32
weights, 0.68 MB) trained by Noise2Noise on the stack's own two half-stack pictures (odd planes, even
planes), with no outside data, then applied to the full-stack fold before the optical restoration:
`z = x + (1 - guard) s net((x / s) - local mean, rho)`, with `s` the local noise scale. It can act only
where the two halves are the same picture.

**Evidence.** [learned.md](../../../experiments/frontier-2026-12-10/learned.md), MEASURED on held-out
blocks unless labelled.

- At unchanged detail (signal kept at least 0.997) the network removes 23 % of the noise power above
  0.30 cycles/px on the butterfly (f/8, 99 planes; 1.1 dB) and 35 % on the green scarab (f/5.6, 182
  planes; 1.8 dB); 27 % and 42 % in their dark thirds; 6 % and 18 % between 0.15 and 0.30 cycles/px;
  nothing below. The classical filter given the same information (two-stage DCT) removes 8 % and 21 %
  and does harm in places. No linear filter removes more than 2 %.
- Hallucination controls: no planted detail came out above its amplitude, pure noise comes out flatter,
  a planted grid stays a grid. It thins faint detail of a kind the stack has not shown it, by 5 to 25 %
  at one noise sd.
- Cost: training 224 s per stack on a free RTX 5090 (6000 steps; 711 to 807 s with the card shared),
  about 4 GB on the card; applying it to a 60.2 MP master 1.31 s and 0.85 GB; about 98 s per master on 8
  CPU threads. Float32 is required.
- Two instrument faults were found and fixed on the way, both flattering or damning a learned stage
  falsely: a noise map that leaked the training target to the network, and a band filter that rang
  glints into the scored pixels. Every number above is after both fixes.

The three reasons it is not proposed:

1. *The halves are not the same picture where it matters.* 15 % of the subject's pixels hold 93 to 98 %
   of the energy by which the halves differ (glints that change from plane to plane, a different plane
   elected). Keeping the network away from them leaves it about half of the subject and a sixth of its
   bright third.
2. *The noise it works on is already small.* 1.0 to 1.4 % rms contrast in the full stack; at native
   scale its picture cannot be told from its input.
3. *The matched fold takes most of it first.* After [F2](fold.md#f2-matched-filter-fusion-of-the-finest-band-and-of-noise-limited-detail)
   an estimated 0.6 to 1.5 dB remains for it, on top of that fold's 3.0 to 3.6 dB (DERIVED, UNVERIFIED).
   F2 is worth two to three times as much, in every band, on every pixel, with no training.

Against the gain stand a training run per stack on the card the fold also needs, and two ways for the
training to cheat that only a planted control catches. Not measured: the gain on the full-stack fold (no
third independent picture exists), noisier stacks, F2's halves, the spread between training seeds.

**Specification.** None is proposed. The lane's specification is kept on file in learned.md,
"Specification (kept on file for the day the verdict changes; not proposed)": the stage's place (after
the fold and its second accumulator, before the optical restoration), its inputs (the two half-stack
accumulators the restoration already keeps, a guard grown 14 px from a mismatch mask, nothing of the
other half handed to the network), the switches `STREHL_LEARNED_FINISH=off|stack|<weights file>`
(default off) and `STREHL_LEARNED_GUARD=<px>`, and seven controls. Nothing of it is to be built in this
round.

**Acceptance.** For reopening, the lane's: at least 3 dB above 0.30 cycles/px on the unguarded subject
and a visible difference in a blind pair of native crops. The kept specification's own threshold is a
risk of at most 0.5 above 0.30 cycles/px on the unguarded subject with signal kept at least 0.995;
today's figures are 0.66 to 0.77, so it does not pass.

**Cost.** As measured above; a product version would have to schedule the training on the device as the
fold is scheduled (an unscheduled training run of this lane filled the card and killed another lane's
render with a lost device, learned.md "Cost").

**Risks.** A leak makes every self-scored number wrong in the flattering direction. Faint unfamiliar
detail is thinned. A stack with few planes gives too few agreeing pixels to train on. The guard makes
the result piecewise. On a synthetic pair with planted glints the network did harm next to glints both
halves shared (risk 1.25 to 1.79 above 0.30 cycles/px on unguarded pixels), a reason to keep the guard
if it is ever built.

**Falsified by.** What keeps it closed: the gain on a matched fold measuring under 1 dB.

**Reopen when.** After F2 ships, scored on F2's halves, if grain in the dark tones is then still the
complaint. Or on noisier stacks, which the lane did not score: a stack at a quarter of the exposure
(capture it again with `rig/fr.py`, commands in rig.md: 121 positions 56140..56860 at step 6, 0.25 s,
ISO 100, f/8; tonight's copy is deleted with the round's test captures), a shallow stack, or a subject
two stops under.

**Depends on / interacts with.** F2 (changes both the noise it would work on and how far the halves
agree). D7 (the same variance accumulator). [R3](restoration.md) (the restoration would spend the noise
removed on a sharper target within its budget).

### Smaller items, and what is not proposed

- *The clear wing.* On a membrane the ground shows through, the ground key is the wrong idea (census
  3.7); D2 step 8 offers it as off. The wing pictures' median is membrane over velvet, not a body, so a
  median target asks for more than +5 stops there, past D2's +4.5 guard: they are a case the suggested
  level does not cover.
- *Field softness* (census R4): no finish item; it is the restoration's field map
  ([R4](restoration.md)).
- *Gather phase* (census R4): no finish action; [P3](before-the-fold.md).
- *A darker band hugging the silhouette with the key off* at +3.7 stops (census 3.7): cause UNVERIFIED
  there; rendering.md 3d's reading (velvet inside the matte plus the subject's skirt, on the old scarab)
  is the candidate.
- Not proposed (rendering.md): dither (smooth areas already carry 0.2 to 0.5 code of noise, and D2
  removes the worst 8-bit case); a larger Adaptive lattice; Lanczos or Mitchell in scene-linear light; a
  reduced gain map.
- Not proposed: any subtraction of a veil, a pedestal or a glint skirt from subject pixels. The reason
  is size, not cause. The lens's tail beside a sharp edge is at or under diffraction from 5 px out (one
  subject, f/5.6; veil.md, and the review lets it stand). A smooth light of 0.2 to 0.3 % of the frame's
  mean lies on the ground far from the subject and 0.4 to 0.5 % near it (0.24 % on tonight's flat
  frames, veil.md 1.5, reproduced by the reviewer; three frames of tonight's scarab, MEASURED by the
  reviewer, not independently checked). "The ground's light is the velvet's own" holds on the old
  scarab, a small subject on open ground, where the velvet's 7 DN outshines this light (about 0.5 DN).
  It does not hold in general: on tonight's frame-filling scarab most of the ground's light has the
  scene's colour, and whether it is lens veil, defocused subject or scene-lit ground is not separated.
  So the black point of the subject is open. It can be read per picture from the ground's colour
  against the frame's (D2 step 1), and the cheapest experiment that settles the cause is the
  reviewer's: a black trap in the frame beside a frame-filling subject, one four-shot group. veil.md's
  own line for reopening (over 1 % of the frame's mean) stays.
- Review. Claims 8, 9 and 11 of
  [review.md](../../../experiments/frontier-2026-12-10/review.md) cover D1, D2 and the veil, and this
  file is rewritten to them. Not reviewed: rendering.md 3b, 3c and 3e to 3i, which carry D3 to D8 (the
  local Laplacian, hue, HDR, the resize order, noise, camera colour, dither), and learned.md (D9). No
  reviewer judged a picture by eye beyond one hole crop, and none looked at an HDR display. Still to
  re-choose by someone other than the author: the zones, the plant's band and amplitude, and the
  body-level statistic (median against a trimmed mean).
