# Review of lane relief: Relief, an optional control in Develop (plan item D4)

Reviewed: branch `impl/relief`, head cc23892bb, brought up to a8df7b61f on the root's word (that commit
adds the lane's rule 51 cells and touches no crate). Record [relief.md](../relief.md), brief
[briefs/relief.md](../briefs/relief.md). Review worktree `C:\strehl-scratch\impl\wt\review-relief`,
branch `impl/review-relief`; scratch `C:\strehl-scratch\impl\review-relief\`. Labels: MEASURED,
VERIFIED, DERIVED, ARGUED, UNVERIFIED. No GPL, LGPL or AGPL source was opened.

My builds (release, `--locked`, the brief's environment, "Compiling" seen, exit 0): the desktop
`d768cd40...` (`Strehl-review.exe`), `relief-exports` `3e975b07...`, and a tool of my own,
`review-relief-dump` `98248b88...` (`crates/strehl-edit/examples/review-relief-dump.rs` on this branch;
public interfaces only), which writes the SDR and HDR renditions at full and Web size, Relief's field,
the Develop overview and the 100 % view. All renditions are of the lane's scratch copies of the four
masters with the owner's recipes. Scripts are in [relief/scripts/](relief/scripts/), results in
[relief/results/](relief/results/), pictures in [relief/pictures/](relief/pictures/).

No timing was taken by me. The machine was not quiet (another reviewer was building). Seconds that
appear in logs are incidental and are not claims.

## Verdict

**Fit to merge as an option that is off by default, after named changes.** Off is candidate 14, byte for
byte, through the desktops themselves. The ground at full size is untouched at every strength. The look
at 1.00 is close to what the owner approved on the scarab and visibly darker than it on the harlequin's
orange. The changes, in order:

1. **Rule 56:** a later build's extra field in the Relief file is dropped by this build's next save of
   any edit (MEASURED below). Keep a file whose strength is unchanged as it is; a patch is given.
2. **Smoothness:** after every edit with Relief on, the field is rebuilt at full size. The UI thread
   stalls for up to 136 ms (the lane's own traces), the 100 % view is soft for about 3 s, and the fit
   view develops 5 times slower during a drag. Build the field on a capped thread pool and measure the
   drag cell again before merge; the larger fix (field per photograph and strength, as the specification
   says) can follow. Details under point 8.
3. **The record:** correct the five claims marked "corrected" or "overturned" below before anything goes
   to the owner, and use the worst crops named here.

Two owner questions come with it (my defaults in parentheses): hold the brightest quarter instead of the
brighter half, which brings the harlequin to the approved picture (yes); keep the eased matte with its
noise cost in the deepest tones, or widen it (keep, and say so).

## The picture, in my measures

**Best.** On the scarab the build is the approved picture: 1.57 codes mean from the approved panel, p95
4 codes; change against today p5 / p50 / p95 -0.23 / +0.50 / +1.04 stops against the approved -0.25 /
+0.51 / +1.16 (MEASURED, `refpanel.py`). The brown cuticle between the ridges lightens and the yellow
ridges keep their light. On the harlequin the pits open by 1.29 stops at p95 (approved 1.57).

**Not the approved look on the harlequin.** The build's orange is 0.17 stops darker than the approved
panel (9.2 codes mean, p95 13; MEASURED). It is visible side by side at native size: the build's crop
sits between the approved panel and the unmatched panel the screen-rest lane called "the orange
flattens" ([ref-harl
panel](relief/pictures/ref-harl-x6800-y3000-s400-today-approved-build1.00-build1.25-absdiffx8.png),
today / approved / build 1.00 / build 1.25 / difference x8).

**Worst.** The weevil's black scale band, at 100 % and at the Web size: black becomes a granular
blue-grey field
([pair](relief/pictures/owner/weevil-full-owner-worst-black-band-x2400-y3400-s400-today-vs-relief1.00.png),
[Web](relief/pictures/owner/weevil-web-owner-worst-black-band-web-x560-y820-s300-today-vs-relief1.00.png)).
Its fine noise in the darkest fifth rises from 1.75 to 3.05 codes rms and its grey from 9.7 to 16.1
(MEASURED, `darks.py`). That is the body lift the owner has refused as a default, shown plainly. Second
worst in look: the weevil's jewel scales lose the black between them and read flatter
([pair](relief/pictures/owner/weevil-full-owner-worst-scale-gaps-x5600-y800-s400-today-vs-relief1.00.png);
colour noise of the dark gaps 6.5 to 11.3 codes rms, the largest rise in colour of any tile on the
four).

### Crops for the owner

From the build, native, one display transform (the SDR rendition's 16-bit sRGB codes rounded to 8 bits),
origin and size in each name, in [relief/pictures/owner/](relief/pictures/owner/):

| Pair | Why |
| --- | --- |
| `scarab-full-owner-best-approved-place-x6400-y3000-s400-today-vs-relief1.00.png` | The approved place; the build matches it |
| `harl-full-owner-best-approved-place-x6800-y3000-s400-today-vs-relief1.00.png` | The approved place; pits open, but the orange is 0.17 stop darker than approved: say so |
| `weevil-full-owner-worst-black-band-x2400-y3400-s400-today-vs-relief1.00.png` | The honest cost: black becomes grey grain |
| `weevil-web-owner-worst-black-band-web-x560-y820-s300-today-vs-relief1.00.png` | The same cost at the Web size |

The lane's own worst crops are in the right regions but are not the worst tiles by a measure close to its
own on my renders: ranks 29 of 859 (harlequin), 5 of 520 (scarab), 10 of 606 (weevil), 2 of 969 (moth) by the rise
of fine noise in the darkest fifth (MEASURED). The weevil pair above should replace or join the lane's
weevil.

## The lane's claims

| Claim | Status |
| --- | --- |
| 1.00 gives the approved look on the four | **Corrected.** Scarab yes. Harlequin's orange 0.17 stop darker, visible (above) |
| Brightest tenth -0.09 to -0.16 stops; ground black; darks 7 to 16 rise about a stop; fine noise x1.1 to 2.3 in the two darkest tenths | **Stands as figures, cause corrected.** In the deepest tones the noise is not only "noise that was hidden": the eased matte steepens the curve there. See point 3 |
| Scarab within 1.6 codes; harlequin 0.16 stop darker "from running the pyramid over the whole photograph" | **Figures stand; explanation overturned.** The gap is one exposure factor, the hold. See point 1 |
| Two departures (eased matte, brighter-half hold) | **Corrected.** The hold over the brightest quarter is closer to the approved picture. The ease costs noise in the deepest tones |
| Off byte-identical, 52 of 52; code not entered | **Stands** (my own desktops against candidate 14, point 5) |
| Ground: code-0 counts identical at full size; at Web size nothing beyond 18 px changes | **Stands, with a correction inside 18 px** (point 2) |
| No halo at silhouette or glints; maximum 1.25 | **Stands** by eye on my crops (point 4) |
| 100 % view equals the export; fit 0.7 to 2.6 codes mean | **100 % stands** (re-measured, 0 codes). **Fit corrected:** the fit view shows half the darkest tenth's lift on the harlequin (point 6) |
| Saved in its own file; candidates 7, 10, 14 keep it | **Stands, with one rule 56 defect** (point 7) |
| The row, "SET 1.00", undo, `set_relief` | **Stands** (point 12) |
| Field rebuilt after each edit, 2 to 3 s | **Stands**; the lane's cells give 3.1 s to a final 100 % picture |
| Tests 249 / 1893, clippy and fmt clean, one press point moved | **Stands**; the moved press point is a true consequence of the row (point 11) |
| a8df7b61f: export +2.1 to 2.6 s, +1.27 to 1.84 GB; worst wait about 90 ms | **Memory reproduced. "About 90 ms" understates:** the worst traces hold 136 ms and 105 ms (point 8) |

## 1. Is 1.00 the look the owner approved?

MEASURED on my renders, `refpanel.py` and `varcmp.py`; the build's "today" equals the panel's "today" to
0 codes on both crops (the control that the transform matches).

- **Harlequin x6800 y3000.** Build 1.00 against the approved panel: 9.2 codes mean, p95 13, p99 32. The
  ratio of build to approved light over the subject is nearly constant: log2 p5 / p50 / p95 -0.26 /
  -0.17 / -0.12. By tenths of today's light the build sits 0.17 to 0.20 stop under the approved panel in
  every tenth from the fourth up. One exposure factor of +0.17 stop on the build's result leaves 3.2
  codes mean (p95 7; DERIVED, linear scaling without the shoulder). So most of the gap is the hold's
  single factor, not the extent of the pyramid. The lane's explanation is overturned. The approved panel
  held each crop's own mean light, which no product can do; a hold nearer the bright end comes close.
- **Scarab x6400 y3000.** 1.57 codes mean, p95 4: the approved picture (stands).
- **Alternatives, measured with a review-only variant** (`relief/scripts/variant.patch`, two environment
  switches; never for the lane's branch; at the defaults its output equals the lane's build byte for
  byte):

  | Hold / ease | Harlequin, codes from approved (mean / p95) | Scarab | | --- | --- | --- | | Lane:
  brighter half, ease 2 stops | 9.2 / 13 | 1.6 / 4 | | Brightest quarter, ease 2 stops | **5.1 / 8** |
  2.0 / 7 | | Whole subject | 11.0 / 15 | 1.8 / 5 | | Brighter half, ease 4 stops | 9.9 / 16 | 2.6 / 9 |

  Holding the brightest quarter (lattice points at or over today's 75th percentile) is the closer match
  at no cost in code or time: the harlequin halves its distance, the scarab moves 0.4 code. Panels:
  [harlequin](relief/pictures/variants-harl-x6800-y3000-s400-today-approved-build-holdq75-ease4.png),
  [scarab](relief/pictures/variants-scarab-x6400-y3000-s400-today-approved-build-holdq75-ease4.png)
  (today / approved / build / brightest quarter / ease 4 stops). A four-stop ease does not help: the
  pits open less (p95 +0.89 against +1.29).
- **The eased matte** leaves the approved crops alone, as the lane says (3 % of their pixels are in the
  band), and lifts the velvet less than the reference did. Its cost is in point 3.

## 2. The ground

Controls first (MEASURED, `ground.py`): the metric on today against today counts 0; a +1 code patch
planted on the ground is counted in full (2 500 of 2 500 at full size, 900 of 900 at Web size on the
scarab, weevil and moth). The harlequin and the moth have no ground key; the harlequin's ground is codes
1 to 12, so its code-0 control has only 26 pixels to count, and it counts them.

**Full size, SDR, before any codec: no failure.** At 1.00 and 1.25 on all four, no pixel at code 0 today
is lit, and no pixel clearly outside the matte (today's light under 0.9e-3) changes at all (MEASURED).

**Full size, HDR** (scarab and weevil written whole): the weevil has none. The scarab has 109 pixels at
exactly 0 today lit with Relief, all inside the matte, at most 0.38 nits: the saturated reds the lane
found (stands).

**Web size, before any codec.** A Web pixel is ground here when no subject pixel lies in the full-size
box it covers, grown by 1 px. This is stricter than the lane's rule, which only looks beyond 18 px.

| At 1.00 (1.25) | harlequin | scarab | moth | weevil |
| --- | --- | --- | --- | --- |
| SDR ground pixels at code 0 today, lit | 14 (12), to code 1 | 0 (0) | 6 (11), to code 1 | 3 (4), to code 1 |
| their distance from the subject, full px | 4 to 7.6 | | 6.7 to 7.6 | 5 to 5.8 |
| HDR ground pixels at 0 today, lit | 0 | 0 | 0 | 221 (300), at most 0.002 nits |
| SDR ground pixels changed within 18 px; up / down | 6 721; 143 / 6 578 | 1 752; 30 / 1 722 | 2 043; 27 / 2 016 | 449; 4 / 445 |
| largest change, codes | 3 | 3 | 2 | 1 |
| any ground change beyond 18 px, SDR or HDR | 0 | 0 | 0 | 0 |

So, by the strict rule ("any pixel at code 0 today lit at any size is a failure"), the Web renditions
fail in a few pixels per photograph: ground beside the silhouette that the resize and sharpening reach
goes from code 0 to code 1, and on the weevil from 0 to 0.002 nits. Code 1 is 0.03 % of white; no
display shows it. The mechanism is spill from the subject's lifted dark rim through the resize kernel.
Most of the band beside the subject goes slightly darker, not lighter (sharpening's undershoot against a
lifted rim). Inspection at x8 codes shows no rim and no glow ([harlequin's densest
place](relief/pictures/harl-web-web-litground-x1960-y0-s200-today-vs-relief1.00-vs-relief1.25-codesx8-inspection.png)).
The lane's "beyond 18 px nothing changes" stands; its "the lit pixels are the subject's own edge" is
corrected: a few are ground by footprint.

**In the files.** Decoded with imagecodecs (`codec.py`). The owner's real Web file (the owner's Web
preset: HDR AVIF, 2 546 px, quality 100, speed 0, through this build's Export station) on the weevil: 6
617 ground pixels that decode to 0 today decode to at most PQ code 9 of 1023 with Relief. The control is
an exposure edit of +0.05 with Relief off: 5 369 pixels, at most code 5 (MEASURED). So in coded files
the ground churns with any change to the subject; the coder, not Relief, decides those pixels, and the
coder's own spill is already in today's file (35 753 ground pixels lit today). The same holds for JPEG
and the gain-map file at speed 10 (control: 23 905 against 22 526 JPEG pixels). This is a codec property
worth knowing for the "pure black" rule generally, not a Relief defect.

**A ground without a key** (harlequin, moth): a speck on the ground above the matte's light is treated
as subject and lifted. On the harlequin's top-left ground rectangle (3.1 Mpx), 4 pixels rise by up to 3
codes at 1.00 and 4 at 1.25 (MEASURED). Dust on an unkeyed ground is brightened a little. Negligible
here; it is the mechanism, and the owner keys the ground on recent work.

## 3. The trade, worst case first

**Where.** By the rise of fine noise in the darkest fifth of the subject, per 400 px tile (MEASURED,
`darks.py`):

| Photograph | Worst tile, 1.00 | fine noise today -> 1.00 (1.25), codes rms | grey today -> 1.00 | lane's tile rank |
| --- | --- | --- | --- | --- |
| harlequin | x5400 y400 (blue band at the silhouette) | 4.15 -> 6.43 (7.06) | 5.9 -> 9.4 | 29 of 859 |
| scarab | x3000 y2200 (dark edge) | 0.94 -> 1.92 (2.22) | 5.1 -> 6.6 | 5 of 520 |
| moth | x1200 y5200 | 2.61 -> 3.80 (4.16) | 7.0 -> 9.7 | 2 of 969 |
| weevil | x2400 y3400 (black scale band) | 1.75 -> 3.05 (3.46) | 9.7 -> 16.1 | 10 of 606 |

Blotches (1.5 to 6 px band) rise less: at most 3.2 -> 5.3 codes (scarab x3800 y3800). Colour noise rises
most on the weevil's jewel scales (x5600 y800, 6.5 -> 11.3; above).

**Why, corrected.** By bands of today's shown light, the lift and the "log contrast gain" (rms of log
light less its 1 px blur, Relief over today; a pure gain gives 1):

| Light band | lift, stops (four photographs) | log contrast gain at 1.00 | at 1.25 |
| --- | --- | --- | --- |
| 1e-3 to 2e-3 | +0.22 to +0.31 | 1.50 to 1.74 | 1.63 to 1.93 |
| 2e-3 to 4e-3 | +0.76 to +1.29 | 1.30 to 1.61 | 1.40 to 1.78 |
| 4e-3 to 8e-3 | +0.80 to +1.35 | 0.97 to 1.16 | |
| 8e-3 upward | | 0.86 to 1.03 | |

In the deepest band the darks rise by a quarter stop and their texture and noise by 1.5 to 1.7 times.
That is the eased matte: the gain's exponent rises from 0 to 1 across these two stops of each pixel's
own noisy light, so the curve there is up to about 2.2 times steep in log terms (DERIVED from the
formula; MEASURED above). The lane's "the lift shows noise that was hidden" is right from 4e-3 up and
wrong below it. Options: leave it (my default: the hard matte's blotches were worse, see the lane's
velvet panel), or ease on a smoothed light so pixel noise does not modulate the weight (ARGUED;
untested).

**Banding:** none seen; the gain is applied in f32 before the 16-bit rendition. **Processed look:** the
black band on the weevil looks lifted and grainy at 1.00 and more at 1.25; elsewhere the lifted darks
read as detail. That is a matter of the owner's taste; the worst place is shown above.

## 4. Halos, reversals, the maximum

- Glints: 300 brightest groups per photograph, rings to 64 px. On the scarab the glint and 8 px round it
  keep today's light while the body beyond rises +0.43 to +0.55 stop; on the moth the 2 to 8 px ring
  falls 0.18 stop. In the crops at 1.00 and 1.25 neither reads as a ring: the body rises and the glints
  look a little less brilliant
  ([scarab](relief/pictures/scarab-full-glint-collar-x4182-y4121-s200-today-vs-relief1.00-vs-relief1.25.png),
  [moth](relief/pictures/moth-full-glint-collar-x8119-y462-s200-today-vs-relief1.00-vs-relief1.25.png);
  ARGUED by eye). My ring measure is fooled by bright bands (the harlequin's cream hair), which it reads
  as glints.
- Silhouette: the outline's contrast (6 to 10 px inside over 1 to 3 px inside) rises from 2.64 to 2.96
  stops (harlequin), 0.87 to 1.44 (scarab), 0.98 to 1.22 (moth), 2.72 to 3.05 (weevil). The rim lifts
  less than the inside, so the edge gets a little harder; no dark line is seen in the edge crops (ARGUED
  by eye).
- Reversals: neighbour pairs whose light differs by over a quarter stop and swaps order: 0 (harlequin),
  1 525 (moth), 14 317 (scarab), 24 504 (weevil) at 1.00, 0.0 to 0.15 % of such pairs; at 1.25 up to 38
  189. On the scarab their median light is 0.024 and the densest place is saturated blue scales
  ([crop](relief/pictures/scarab-full-reversals-densest-x756-y2391-s200-today-vs-relief1.00-vs-relief1.25.png)),
  where luminance through the finish's gamut step is not monotonic in the gain. Nothing reversed is
  visible (ARGUED).
- The maximum 1.25 breaks no picture in my crops; it adds a fifth to the lift and to the grain.

## 5. Off against candidate 14 (MEASURED, `same_desk.py`, `same_cmp.py`)

One scratch copy of the weevil's run; candidate 14's packaged desktop (`e55a9250...`), this branch's
desktop, and this branch's desktop with `{"format": 1, "relief": 0.0}` beside the edits; all with
`STREHL_GAIN_MAP=on`; exports through the control interface.

- JPEG, PNG, 16-bit TIFF sRGB, TIFF Display P3, SDR AVIF, HDR AVIF, gain-map AVIF: **byte-identical**,
  three sessions.
- `export_ticked_presets` with the owner's presets (destinations removed; Web and HDR ticked): the
  owner's Web file and the full HDR file have identical pixels and differ in 4 bytes, the EXIF date and
  time of export.
- The Relief file at 0 is read, Relief stays off, and the file is left as it was (no edit was saved).

## 6. Preview against export

- **100 %:** the view equals the export to 0 codes over a 2048 px region of the weevil that holds the
  silhouette, at 1.00 and 1.25 (MEASURED, my dump's view against its SDR rendition).
- **Fit** (the 1 600 px overview with its own field, against the export reduced to the same size): the
  difference Relief adds is 2.1 to 2.9 codes mean (largest channel), p99 8 to 19 (MEASURED, `fit.py`;
  the lane's 0.7 to 2.6 uses another measure). By tenths, the fit view shows the middle tenths within
  about 0.1 to 0.2 stop, but the darkest tenth's lift is 0.28 stop in the view against 0.57 in the
  export on the harlequin (scarab 0.23 / 0.29, moth 0.46 / 0.51, weevil 0.83 / 0.89). The owner judging
  the strength at fit sees the general look right and the very darkest tones under-lifted on the
  harlequin; the 100 % view is the one to trust for the darks. Say so in the hover text or the record.

## 7. Saved state (MEASURED, `state.py`, `rollback2.py`, weevil run copies, this branch's desktop)

| Case | Result |
| --- | --- |
| `set_relief 1.0`, then an exposure edit | file written `{"format": 1, "relief": 1.0}`; kept after the edit |
| empty file; truncated; format 2; relief 2.0 | held, words shown, Relief off, file kept byte for byte, edits saved |
| **format 1 with an extra field** (`"radius_px": 12`) | read (0.8 applied) and then **rewritten without the field** by the next exposure edit |
| relief 0 in a file | off; the file is removed at the next save |
| changed by another program while open (1.0 -> 0.5), then an edit | the whole edits save fails ("Saving edits: Relief was not saved: its file on disk is not the one this photograph opened with"); the edit is kept in a recovery record with a `.relief` beside it; the other program's file is kept |
| removed while open, then an edit | written again at 1.0 |
| version saved at 1.0, Relief set to 0.3, version restored | Relief back to 1.0 |

The extra-field case is a rule 56 trap one level down: the loader ignores unknown fields "so a later
field cannot make this build refuse the file", but its save then deletes that field. The dust tool's
file is written the same way. A patch, untested (ARGUED), in `save_relief_checked` after `ours` is
known:

```rust
// A file that already holds this strength is left as it is, so a later
// build's fields survive an edit that does not change Relief.
if ours
    && let (Some(Some(bytes)), Some(_)) = (&current, &want)
    && serde_json::from_slice::<strehl_edit::ReliefFile>(bytes)
        .ok()
        .is_some_and(|f| f.validate().is_ok() && f.relief == relief)
{
    *basis = SpotsBasis::Read(sha256_hex(bytes));
    return Ok(());
}
```

The external-change case behaves as the dust tool does (VERIFIED in code: `save_ground_spots_checked`
refuses the same way); its words name Relief when nothing was saved. Worth one word changed.

**Rollback** with candidates 14, 10 and 7 (my chain differs from the lane's: the older builds change
contrast, save a version and export a JPEG; between them this branch sets a new strength): this build
set 1.00; candidate 14 opened without a warning, added 5 to contrast, saved a version, exported a JPEG
and left the Relief file as it was; this build reopened with 1.00 and contrast 25 and set 0.70;
candidate 10 the same (Relief file unchanged); this build reopened with 0.70 and contrast 30 and set
1.25; candidate 7 the same; this build reopened with 1.25 and contrast 35. Every process was shut down
through the helper and seen gone. **Stands.** One oddity, not followed up: in each older build the
snapshot's recipe did not equal the saved edits file when both were read as JSON (the lane's chain read
them equal); the contrast chain shows each build read the others' edits. I did not re-check the older
builds' JPEG pixels against a render without Relief (the lane did).

**Export history.** An export records a version; the history row is "older than the current version"
when the version's recipe differs from the editor's (`app-develop.rs`, `export_history_rows`). The
version's recipe is read with its `.relief` (`read_preview_recipe`), so a Relief change after an export
marks the export older, exactly as a change of dust dots does (VERIFIED in code; not exercised through
the Export station). A damaged `.relief` beside a version or a recovery record makes that version or
record unreadable, as a damaged dots file does (code read).

**Not exercised:** a re-stack from Develop (no capture to stack) and a queued Start across a restart. By
the code, a re-stack writes the Relief file beside the new run's edits, and a queued Start reads the
photograph's files when it runs; the frozen queue copy carries no Relief (the lane says so).

## 8. Interaction (the root's question), judged from the owner's side

From the lane's traces at a8df7b61f (read, not re-timed) and the code:

- **The UI thread does not wait on Relief's lock.** `relief::field` is entered only from the tile worker
  thread, the overview, histogram and clipping tasks, exports and version thumbnails; none runs on the
  UI thread (VERIFIED in code). During a drag of another slider frames stay under 5 ms and intervals at
  20 ms.
- **After the drag**, while the full-size field builds, the UI's own frames take 6 to 12 ms (off 1.5)
  and the longest wait between frames is 70.7 and 105.3 ms in the two N1 runs; in the hover phase after
  opening one run waited 136.2 ms (`smoothness-summary.txt`). The lane's "about 90 ms" is a median of
  runs; the worst is 136 ms.
- **Acceptable?** A stall of 0.1 s after each release is a visible hitch (6 to 8 frames at 60 Hz). For
  an option the owner turns on per photograph it is tolerable for a short while, but not as the state of
  a merged control under the owner's standing rule that smoothness is critical. The larger costs are not
  in the frame times: with Relief on, every edit rebuilds the full-size field, so at 100 % the picture
  stays soft for about 3.1 s after each edit, and at fit the overview develops in 94 to 108 ms against
  17 to 23, so the photograph follows a drag about 10 times a second instead of about 50.
- **Is the lane's cause right?** Plausible and unshown. The frames themselves slowing 4 to 8 times fits
  CPU starvation (32 rayon workers plus the tile and overview threads on 32 logical processors). A
  second cause fits as well: each build allocates and frees about 2 to 3 GB of fresh buffers (planes of
  240 MB, a pyramid per sample level), and page faults and releases on every core slow every thread of
  the process. A test with no code change separates them: the drag cell again with
  `RAYON_NUM_THREADS=28` for the N1 arm only. If the waits stay near 0.1 s, the cause is memory, and
  fewer threads will not cure it.
- **Smallest change:** build the field on its own capped pool, leaving two processors to the UI and the
  presenter (ARGUED; untested; measure the drag cell before and after):

  ```rust
  fn pool() -> &'static rayon::ThreadPool {
      static POOL: std::sync::OnceLock<rayon::ThreadPool> = std::sync::OnceLock::new();
      POOL.get_or_init(|| {
          let n = std::thread::available_parallelism().map_or(2, |n| n.get());
          rayon::ThreadPoolBuilder::new()
              .num_threads(n.saturating_sub(2).max(1))
              .thread_name(|i| format!("strehl-relief-{i}"))
              .build()
              .expect("Relief's threads")
      })
  }
  // in `field`: let built = Arc::new(pool().install(|| build(image, recipe, staged, cancel))?);
  ```

  The change that removes the rebuilds is the specification's: build the local Laplacian once per
  photograph and strength (finish.md D4, "run once per (master, beta) ... cached") on a matte that does
  not depend on the look, and apply the ease and the hold, which do depend on it, per edit. The ground
  guarantee survives, because the ease still forces the gain to exactly 1 wherever today's light is at
  or under 1e-3. The tile cancellation also wastes builds today: panning at 100 % while a field builds
  cancels the tile that builds it, and the next tile starts the field again (code read).

## 9. Memory (MEASURED, `memory.py`, harlequin, not a timing)

Peak private bytes of one export process: full TIFF 1.02 GB off, 2.86 GB at 1.00; Web HDR AVIF 1.59 GB
off, 2.86 GB at 1.00 (the lane's +1.84 and +1.27 GB, reproduced). The field is always built at full
size, also for a Web export. In Develop the cache holds up to three fields of 241 MB each, and a build
of the full field adds its own buffers (above); not measured in the desktop by me.

## 10. Engineering rules

- f32 arithmetic and a f32 field; nothing stored at reduced precision (VERIFIED in code). The u16
  storage rule concerns CFA frames; the edit crate's images are f32 already.
- No noise estimate of its own: the operator uses no noise level at all (VERIFIED in code).
- The operator cites Paris, Hasinoff and Kautz (2011) and Aubry et al. (2014) and the research round's
  `llf.py`; nothing in it resembles another program's code that I could recognise, and I opened none.
- The cache key holds the image's address (as the gamut cache's does); a copied image builds its own
  field. Calls into `field` from inside the global rayon pool would block a worker on the slot's lock
  while it waits for another build; no caller does that today (ARGUED).

## 11. The tests (MEASURED; my runs)

| Command | Result |
| --- | --- |
| `cargo test --locked -p strehl-edit --lib relief` | exit 0, 8 passed; "Compiling" |
| `cargo test --locked -p strehl-ui -- relief adjust_exposure ticked_presets` | exit 0, 8 passed |
| `save_relief_checked` made a no-op | exit 101: `relief_lives_in_its_own_file_and_undoes_like_a_look_control` fails at the file read |
| gain applied outside the matte | exit 101: `the_ground_is_never_lifted` fails, "pixel ... moved" |
| press point back to 150 px | exit 101: 5 of the 8 Develop-action tests fail |
| press point 150 px and the Relief row not drawn | exit 0, all 8 pass |

The new tests fail for the right reason, and the moved press point is a true consequence of the new row.
Missing: a test for an unknown field surviving a save (it would have caught point 7), and a planted
failing input for the ground test (it checks the pixels the build itself calls ground). All mutations
were restored (`git status` clean apart from my files).

## 12. The control

From the helper's screenshots (1680 x 1050, offscreen): one row under Glints, drawn as Glints is; the
square slider with its hairline track, a hairline tick at 1.00, the number in the instrument style, and
in small grey "off  SET 1.00", "the look you were shown" at 1.00, "darks lifted, light held" at 0.50
([row](relief/pictures/screens-relief-row-on1-on050-held-x1340-y590-w340-h130-x2view.png)). A held file
shows the warning above the panel and "its file could not be read and is kept as it was: off here"
beside the row ([screen](relief/pictures/screen-develop-held-format2-1680x1050.png)). Square, ruled, no
new panel: fits the owner's taste. Two words: "darks lifted, light held" is true of every strength, so
it says nothing at 0.50 that it does not say at 1.25; and the held slider still looks movable.

## What remains unshown

- The capped pool and the `RAYON_NUM_THREADS` test of point 8 (timings, on the root's word).
- The planted-texture acceptance of the specification on the product's field (the lane's DERIVED
  stands).
- A smoothed ease (point 3) and the per-photograph field (point 8): ideas, not built.
- Develop's own peak memory with Relief on; a re-stack and a queued Start across a restart.
- The extra-field patch (point 7) is untested.

## Scratch

`C:\strehl-scratch\impl\review-relief\` (renders, run copies, binaries) and this worktree's `target` were
deleted at the end. The renders are deterministic renders of the lane's kept copies of the masters and can
be made again with `review-relief-dump` and the scripts in `relief/scripts/` (rule 58); the owner pairs and
panels committed here are the ones to show.
