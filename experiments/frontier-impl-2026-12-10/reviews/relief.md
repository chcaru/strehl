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

## Round 2 (delta review of a382383e8, 418314c81 and the record cd7d0b5d9)

Reviewed on the root's word at cd7d0b5d9, merged into this branch (6a0a8c38e; its crates equal
cd7d0b5d9's). My builds of that head, release, `--locked`, the brief's environment, "Compiling" seen,
exit 0: desktop `Strehl-review2.exe` `6907b6cc...`, `relief-exports` `7c6a6203...`, `review-relief-dump`
`8781e3d1...`. Renders from the lane's scratch copies of the four masters and the owner's recipes; round
1 renders from the lane's round 1 `relief-exports` (`relief\bin\relief-exports-r2.exe`). Scripts,
results and pictures in [relief/round2/](relief/round2/); owner crops in
[relief/pictures/owner-r2/](relief/pictures/owner-r2/).

### Verdict

**Fit to merge as an option that is off by default, after one small change.** The field is now built as
the specification says. I found no stale field in eleven edits exercised in a running desktop, and no
ground pixel black today is lit at full size under the owner's looks or under five looks far from them.
My own smoothness cells on a quiet machine show no stall. The hold over the brightest quarter gives the
approved look on both crops. The change:

1. **A half save.** When another program has changed the dots' file and the next edit also changes
   Relief, the save fails with the dots' words, but Relief's file has already been rewritten. The edits
   file is not, so on reopening the photograph shows the new Relief over the old edits (MEASURED,
   below). Check both side files before writing either; then write Relief, the dots and the edits.

Follow-ups, not blocking: the field's cache key (below, ARGUED risk on a re-stack); the overview's own
field while Relief itself is dragged (the specification's stand-in); and telling the owner that Relief
also lifts a ground that today's look does not crush.

### The lane's claims

| Claim | Status |
| --- | --- |
| Field once per photograph, neighbourhood stage and strength; look-independent matte; own pool; ease and hold per edit; ground gain exactly 1; no rebuild on a look edit | **Stands** (code read; eleven edits exercised, 0 codes; no stall in my cells) |
| A superseded build stops at its next step | Not exercised; code read (`relief_want`, `superseded`) |
| Round 1's stalls were rebuilds, not CPU starvation (`RAYON_NUM_THREADS=28`: 74 to 116 ms) | **Stands.** The harness passes non-`STREHL_` variables through (VERIFIED in `check-smoothness.py`); the lane's R1 traces wait 75 to 116 ms after the drag and its R1t28 traces 70 to 116 ms |
| Smoothness: drag, after-drag and hover waits at the base's | **Stands** (my own cells, below) |
| 100 % final within 0.1 s of the base after a drag; opening 1.5 s | **Stands as DERIVED** from whole runs (below) |
| Overview 29 to 36 ms per edit against 17.5 | Not re-measured; judged below |
| Exports +2.1 to 2.9 s, +0.8 to 1.4 GB | Not re-measured |
| Hold over the brightest quarter: harlequin 2.9 codes (p95 5), scarab 2.0 (p95 7); remaining factors +0.045 / -0.056 stop | **Stands** with my transform: 2.86 / 5 and 1.98 / 7; +0.045 / -0.056 |
| Harlequin: parts 4 to 256 px inside the silhouette lift less; "no rim" | **Stands.** No rim in my crops. A blue leg over the unkeyed ground sits a few codes under today (below) |
| Rule 56: both files keep unknown fields; unchanged file left byte for byte | **Stands**, nested fields included (below) |
| External change to Relief's file: words name cause and remedy; Relief checked before dots are written | **Stands for that direction; the other direction fails** (the half save) |
| Ground: full size zero at 1.00 and 1.25; Web strict counts 12 / 0 / 7 / 3; HDR weevil 257 at most 0.0022 nits | **Stands** to the pixel with my renders and measure |
| No halo; outline slightly harder; moth ring 0.07 stop under the glint cores | **Stands** in figures; neither is visible at native size (below) |
| 100 % view equals the export | **Stands** (round 1's check, and 0 codes in the eleven-edit test through the same cache) |
| Build used for measures `2aa53118` against the head `ecea6a7b` | The head differs only in the order of the two side files' saves (418314c81, 3 lines); nothing that touches pixels or timing. The order matters for the half save, which I found with the head |

### 1. The ground under a look-independent matte (MEASURED, `varground.py`, `ground.py`)

The guarantee no longer rests on the field's matte. Each sample's gain is exactly 1 when today's shown
light (the current look) is at or under 1e-3 (`Relief::gain`, in the export, the tiles and the thumbnail
path; VERIFIED in code). The field's matte only shapes the pyramid. Inputs that try to break it,
full-size SDR, pixels at code 0 today lit / pixels clearly outside today's matte changed:

| Look | lit | changed |
| --- | --- | --- |
| harlequin, owner's look (Blacks -100; unkeyed ground crushed) | 0 | 0 |
| harlequin, Blacks 0 | 0 | 0 |
| harlequin, Blacks 0 and exposure +1 | 0 | 0 |
| harlequin, Shadows +60 and Blacks 0 | 0 | 0 |
| scarab (keyed), exposure +2 | 0 | 0 |
| scarab (keyed), exposure -2 | 0 | 0 |

The backdrop change and a heal over the silhouette were exercised in the desktop (point 2). A dot was
refused on the weevil ("needs the measured ground key") and is not exercised.

**But a ground the look does not crush is lifted.** It is not black today, so the owner's rule is kept,
yet it is a ground lift: the field's matte counts an unkeyed ground as dark subject, and the gain lifts
it. On three ground rectangles of the harlequin (top-left 3.1 Mpx):

| Look | ground today, 8-bit p50 / p99 | pixels lifted | mean lift, codes | largest |
| --- | --- | --- | --- | --- |
| Blacks 0 | 4 / 6 | 2 301 (specks) | 0.00 | 18 |
| Blacks 0, exposure +1 | 8 / 12 | 706 774 | 0.30 | 28 |
| Shadows +60, Blacks 0 | 9 / 13 | 1 202 117 | 0.62 | 28 |

[Crop](relief/round2/pictures/harl-b0e1-full-visible-unkeyed-ground-blacks0-exposure+1-x2200-y0-s400-today-vs-relief1.00.png):
the grey ground becomes faintly mottled. Round 1 did the same (its matte was the look's). Tell the
owner: on an unkeyed, visible ground, key the ground first.

**Tones under looks far from the default.** The relief follows the look sensibly. Median change by
tenths of today's subject light, scarab: owner's look +0.12 at the bottom, +1.1 in the middle, -0.04 at
the top; exposure +2: +0.52, then +0.6 to +0.9, -0.03 at the top; exposure -2: +0.03 at the bottom, +0.9
to +1.0 in the middle, **+0.16 in the brightest tenth** (the hold keeps the brightest quarter's mean, so
its very top rises a little). Nothing lands in the wrong tones (ARGUED; figures MEASURED).

**Web size and HDR** (my `ground.py` on round 2): code 0 today lit at full size 0 on all four at 1.00
and 1.25. Strict Web counts harlequin 12 (10), scarab 0, moth 7 (14), weevil 3 (5), all to code 1 within
7.6 full px; HDR weevil 257 (344), at most 0.0022 nits; nothing changes beyond 18 px. Stands.

### 2. Staleness (MEASURED, `stale.py`, `stale_cmp.py`)

One desktop on a weevil copy, Relief 1.00. After each edit the agent's `preview` of a 380 px native
region straddling the silhouette is taken. It renders through the same process-wide field cache as the
view and the exports. A fresh process then renders the recipe the editor held (development + Relief).

| After | preview against fresh render | the edit changed the preview |
| --- | --- | --- |
| Relief 1.00 | 0 codes | |
| Glints 0.7 | 0 | 1 358 px |
| a heal over the silhouette | 0 | 16 834 px |
| backdrop threshold x1.5 | 0 | 18 649 px |
| a dot (refused: no ground key) | 0 | 0 |
| warmth +15 | 0 | 68 443 px |
| exposure +2 | 0 | 128 681 px |
| undo, redo | 0, 0 | back to the earlier states exactly |
| exposure -2 | 0 | 128 779 px |
| Relief 1.25 | 0 | 33 449 px |

No stale field. Not exercised: dots, a crop (the field does not read it), a preset, switching
photographs and back, a re-stack.

**A risk in the key (ARGUED, code read).** A field is keyed on the image's identity: `gamut::image_key`
mixes the pixel buffer's address, its size, the baseline and 64 samples. All 64 samples lie in the top
53 rows of a 9 504 px master. A re-stack or a repair re-render that keeps the size and baseline, gets
the same buffer address from the allocator and leaves the top rows unchanged (usually ground) would be
served the old photograph's field. The gamut cache has the same key and only a scalar at stake; here a
whole field is. Key on the photograph's loaded hash or the file's identity instead.

**Memory:** the desktop's peak private bytes in that session (two full-size fields, 1.00 and 1.25, and
previews; no tiles) were 4.52 GB, working set 4.32 GB (MEASURED, psutil; one session, no "off" arm).

### 3. The outline and the moth's glints (native crops, today / round 1 / round 2 at 1.00)

- [Harlequin
  edge](relief/round2/pictures/harl-full-edge-x3200-y5600-s400-today-round1-round2-relief1.00.png),
  [weevil
  edge](relief/round2/pictures/weevil-full-edge-x6200-y3600-s400-today-round1-round2-relief1.00.png) (x4
  inspection panels beside them): round 1 and 2 differ by 1.4 to 1.5 codes on average. The edge is a
  little crisper than today in both rounds, with no rim and no dark line. From the owner's side it reads
  as more defined, not cut out (ARGUED).
- [Moth
  glint](relief/round2/pictures/moth-full-glint-worst-r2-x6178-y3208-s200-today-vs-relief1.00-vs-relief1.25.png)
  (the place with the largest dip by my measure): the glint is dimmer and the body round it lighter. No
  ring is visible at native size or at x2. The 0.07 stop is a figure, not a picture. The moth's median
  rings by my measure: core -0.04, 2 to 4 px -0.11, 4 to 8 px -0.07 (1.25: -0.07 / -0.20 / -0.11).
- [Harlequin leg over the
  ground](relief/round2/pictures/harl-full-leg-over-ground-x6856-y469-s200-today-round1-round2-relief1.00.png):
  round 1 lifted the blue leg; round 2 leaves it at or a few codes under today (4.2 codes from today on
  average). Seen alone it looks like today.

### 4. Smoothness (MEASURED, my own cells)

Taken by me on a quiet machine: `idle.ps1` read idle_s 28 849 to 29 020, wow 0, cpu_load 0 to 4 % before
each run, 17:44 to 17:47. No compiler or other lane's process was running, and the GPU lock was held per
run. The owner's installed desktop was open and idle, as in the lane's cells. `check-smoothness.py run`,
offscreen, 1 680 x 1 050, Develop, harlequin copies. B is candidate 14's packaged desktop; N1 is my
build of the head with Relief 1.00. Order B B N1 N1 B N1, so the first pair is the A/A. Worst values per
run, in ms:

| Cell, phase | B (A/A pair, then the third) | N1 (three runs) |
| --- | --- | --- |
| drag script: drag, longest wait / latency max | 18.6, 18.1 / 18.0, 17.7; 18.0 / 17.5 | 18.9, 18.5, 19.4 / 18.4, 18.2, 18.7 |
| drag script: after the drag, longest wait / latency max | 19.2, 18.4 / 17.9, 18.3; 18.0 / 18.3 | 18.0, 18.1, 18.7 / 18.3, 17.9, 18.2 |
| drag script: worst frame, drag / after | 2.0, 2.0, 2.3 / 2.5, 1.9, 1.6 | 4.8, 3.5, 3.5 / 1.5, 1.5, 1.6 |
| default script: hover, longest wait / latency max | 37.6, 37.5, 37.8 / 33.0, 34.1, 36.2 | 18.0, 18.0, 18.0 / 18.2, 17.5, 17.6 |
| default script: zoom worst frame; pan longest wait | 2.2, 2.1, 2.4; 17.9, 17.9, 17.5 | 3.4, 2.3, 2.5; 17.9, 17.8, 17.6 |

No stall anywhere, in any run (no latency over 33 ms in N1). The worst frame during the drag rises from
about 2 to 3.5 to 4.8 ms: well inside a 16.7 ms frame. The base's hover has a 37 ms wait that N1 does
not; not followed. Whole runs: default 11.1 s (B) against 12.6 s (N1), drag 15.2 s against 16.7 to 16.9
s, both 1.5 s. That is the opening's field build, so after the drag the zoomed picture settles as soon
as the base's to within about 0.2 s (DERIVED).

**Dragging Relief itself** (ARGUED from the code, not measured). Each strength is a new field. While the
slider moves, the overview builds its own field per value (1.6 Mpx, about 1/35 of the master's work:
some tens of ms each by scale) and develops; the full-size field is built once the strength stops
changing (`relief_want` stops builds for passed-over strengths). So at fit the photograph follows the
slider a few times slower than other sliders. At 100 % it shows the soft overview until about 2 to 2.5 s
after release. Frames should stay smooth, since the builds run off the UI thread on the capped pool. For
an option the owner mostly sets with "SET 1.00", that is acceptable for merge. The specification's
half-size stand-in can wait, but measure the overview's rate during a Relief drag in a quiet window
(owed).

**The overview at 29 to 36 ms per look edit** (lane's figure) against 17.5: with Relief on, the picture
at fit follows a drag of another slider at roughly 30 updates a second instead of about 55. Frames stay
at 60 Hz. A careful eye may notice the picture lagging a little; for an option, acceptable (ARGUED).

**The opening's 1.5 s**: the full-size field is built on opening, because at this window size fit
already uses stride-4 tiles. The overview with its own field stands in, and the UI does not wait. Fine.

### 5. Rule 56, both files (MEASURED, `state2.py`, scarab copy, my build of the head)

| Case | Result |
| --- | --- |
| both files with nested later fields; an exposure edit | both left byte for byte |
| Relief set 0.6 | Relief's file rewritten with the nested field kept |
| all dots restored | the dots' file kept with `[]` and its nested field |
| Relief set 0 | Relief's file kept with 0 and its nested field |
| `"relief": "0.8"`; `"format": "1"`; a duplicate `relief` key | held with the words, kept byte for byte, edits saved |
| a later field inside a dot | the dots' file cannot be read (`GroundSpot` refuses unknown fields), is kept byte for byte, and no dot applies: safe, but a later build must bump the format rather than add a field inside a dot |
| **another program changes the dots' file; then Relief is set 0.7** | **"The dust dots were not saved"; Relief's file is already 0.7; the edits file is not written**; a recovery record holds the edits, dots and Relief |

The last row is the half save of the verdict. The lane's change put Relief's check first so that
"nothing was saved" is true when Relief's file is the changed one. The mirror case still writes Relief
and then stops at the dots.

### 6. The hold, and the trade on the moth and the weevil (MEASURED)

Against the approved panels with my transform: harlequin 2.86 codes mean (p95 5, p99 16), log2 build
over approved p5 / p50 / p95 -0.09 / -0.05 / +0.02; scarab 1.98 (p95 7, p99 8), -0.08 / +0.04 / +0.16
([harlequin](relief/round2/pictures/ref-harl-x6800-y3000-s400-today-approved-build1.00-build1.25-absdiffx8.png),
[scarab](relief/round2/pictures/ref-scarab-x6400-y3000-s400-today-approved-build1.00-build1.25-absdiffx8.png)).
The harlequin's orange now matches the approved picture by eye.

The quarter hold costs a little in the darks, as expected from a factor that rises:

| Worst tile | fine noise today -> round 1 -> round 2 | grey today -> round 1 -> round 2 |
| --- | --- | --- |
| weevil black band x2400 y3400 | 1.75 -> 3.05 -> 3.18 | 9.7 -> 16.1 -> 16.6 |
| moth x1200 y5200 | 2.61 -> 3.80 -> 3.92 | 7.0 -> 9.7 -> 10.1 |

The weevil's band is the same as round 1 to the eye, a shade lighter by measure ([today / round 1 /
round
2](relief/round2/pictures/weevil-full-black-band-x2400-y3400-s400-today-round1-round2-relief1.00.png)).
It stays the worst place on the four. The ease's steepening is unchanged: log contrast gain 1.54 to 1.59
in the deepest band on the moth and the weevil.

### 7. Crops for the owner (round 2's build, native, one display transform; origin and size in the names)

In [relief/pictures/owner-r2/](relief/pictures/owner-r2/):

| Pair | Why |
| --- | --- |
| `harl-full-owner-best-approved-place-x6800-y3000-s400-today-vs-relief1.00.png` | The approved place; now the approved look |
| `scarab-full-owner-best-approved-place-x6400-y3000-s400-today-vs-relief1.00.png` | The approved place |
| `weevil-full-owner-worst-black-band-x2400-y3400-s400-today-vs-relief1.00.png` | The cost: black band to grey grain |
| `weevil-full-owner-worst-scale-gaps-x5600-y800-s400-today-vs-relief1.00.png` | The cost in colour: jewel scales flatter |
| `weevil-web-owner-worst-black-band-web-x560-y820-s300-today-vs-relief1.00.png`, `harl-web-...`, `scarab-web-...` | The same at the Web size |

No new worst place was found. The worst tiles of round 2 are those of round 1.

### What remains unshown (round 2)

- The half save, fixed and tested; then a round trip through candidate 14 and 10 with a changed dots
  file.
- Dots, a preset, switching photographs and a re-stack in the staleness test; the key's re-stack risk.
- The overview's rate while Relief itself is dragged; Develop's peak memory against "off" in the same
  session; the exports' cost (the lane's cells, not re-measured).
- A superseded build stopping (code read only).

Round 2's scratch (`C:\strehl-scratch\impl\review-relief\`, renders, run copies, binaries) and this
worktree's `target` were deleted at the end; the renders can be made again with the scripts in
`relief/round2/scripts/` and `relief/scripts/` (rule 58).

## Round 3 (second read of ca52e316a and 5a4774a3d; records 2a9a112a1 and 757fdf61e)

Only what changed since cd7d0b5d9. The lane's frozen build was used, not rebuilt
(`C:\strehl-scratch\impl\relief\r3\bin`). The desktop `Strehl-relief-round3.exe` (`70e5a66e...`) embeds
the commit string `5a4774a3d698`, the head's last code commit (757fdf61e is record only), so it is the head.
The example tools carry no commit string; their times (18:42 to 18:43) follow that commit (18:41).
Evidence in [relief/round3/](relief/round3/).

**Verdict: fit to merge and package, as an option off by default.** One wording correction, not
blocking: the row's new warning is wrong on a photograph whose ground a dark key blacks.

| Claim | Status |
| --- | --- |
| 1. Half save: both side files decided before either is written; a refusal writes nothing either way; recovery holds the whole edit | **Stands** (MEASURED, `state3.py`, scarab copy). Dots changed elsewhere, then Relief 0.7: refused, Relief's file still 1.0, edits unchanged. Relief changed elsewhere, then the dots restored: refused, dots unchanged. Both changed, then exposure: refused, nothing written. Recovery records hold edits, Relief and (where there are dots) the dots. Refused, both files put back as opened, then an edit: Relief 0.7, exposure and dots saved, recovery cleared |
| 2. Field identity by load number | **Stands** (code read). Reopening the same photograph, a re-stack or repair (both reopen through `load_tiff`) and a second photograph at a freed address all get new numbers. The registry stores addresses as numbers and is never dereferenced, and is capped at 256 entries: no leak, no stale pointer. The editor's master comes only from `load_tiff`, and `relief_want` runs once per edit on a registered image (256 reads). The full content hash is not reachable in the product's frame path. The stated limit (a rewrite in place away from the 256 samples) holds |
| 3. Open time with Relief off as round 2's | Not re-measured; the load adds a read of 256 samples (code) |
| 4. Staleness: dot, XMP preset, switch and back, master replaced and reopened | Not repeated; the code supports it (new load, new number) |
| 5. The row says "no ground key: key the ground first" on an unkeyed photograph | **Corrected.** The warning tests for a measured Ground key only. On the weevil (a **dark** key that blacks the ground: 40.9 M pixels at code 0) it says "no ground key: key the ground first", which is wrong there and replaces "the look you were shown". On the harlequin it does not appear: Develop seeds a measured ground key on opening when the saved recipe has none, so in the desktop it reads "the look you were shown". The offline renders of the harlequin (the lane's and mine) used the saved recipe without that key ([screens](relief/round3/pictures/relief-row-weevil-darkkey-scarab-groundkey-harl-seeded-harl-off-x1340-y560-w340-h160.png): weevil, scarab, harlequin 1.00, harlequin 0) |
| 6. Off-identity and the 100 % view on the head | **Closed** on the frozen build (MEASURED). Weevil, `STREHL_GAIN_MAP=on`, base `relief-exports-base` against the head's at 0: 13 of 13 files identical. The control (the head at 0.05) changes 12 of 13; the recipe written back is the same, as it must be. The 100 % view against the export, 2 048 px over the silhouette (x5888 y2560), 1.00 and 1.25: 0 codes; a planted code is counted |

Fix for the words: warn only when no enabled backdrop key blacks the ground (any key kind), or test the
ground's light rather than the key's kind. Kept: the worktree and branch `impl/review-relief`. Round 3's
scratch, all of `C:\strehl-scratch\impl\review-relief\`, was deleted; no `target` was built this round.

**Claim 5 after 1a5433009 (read by diff only; no build, no run).** The row now warns only when Relief is
on and no enabled Ground or Dark key exists (`develop-station.rs`); only the condition, the two strings
and the row's test moved, plus the record. As the desktop opens them: the weevil keeps its saved dark
key (no seeding when a backdrop exists), so no warning and "the look you were shown"; the harlequin gets
the seeded measured key, so no warning either; the warning appears only if seeding fails or the key is
removed or switched off, where "ground not keyed to black: key it first" is true. A light key, no key,
or a dark key switched off warn; off and at 0 do not; a held file's words still come first. The
condition reads only the recipe's backdrop. **Stands.** One limit, by reading: a dark key blacks the
ground only under its threshold (the weevil measured 40.9 M pixels at code 0), so on a poorly set dark
key the row says nothing while a ground left above the threshold would be lifted.
