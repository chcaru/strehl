# Frontier implementation, first hand-off (2026-12-10)

The owner asked on 2026-12-10 for the plan
[docs/proposals/2026-12-image-quality-frontier.md](../../docs/proposals/2026-12-image-quality-frontier.md)
to be built by delegation: the root session is architect and manager, lanes are separate agents. Scope:
steps 0 to 2 of the plan's section 7 (the three bug fixes, the capture-side items, the four-shot work),
then a review with the owner. Section 12 of the plan records what the owner granted. The work went on
from 2026-12-11 to 2026-12-15 with the owner's word on each install and default (below).

## State on the evening of 2026-12-16 (candidate 16 installed; candidate 17 built)

Read this first; the sections below stand as their days' records. Sources: [integration.md](integration.md),
"Candidate 17"; [rig-night7.md](rig-night7.md), "Candidate 16 installed".

- **Installed: candidate 16 on the PC and the Pi** since 05:10 to 05:12 on 2026-12-16 (`rig-night7.md`):
  desktop and receiver `desktop-273690463d57a228`, host `ed5946aafd4a`. The session hold is in it.
- **Built, not installed: candidate 17** (PC only; no Pi payload; the build id is in `integration.md`). It
  adds three things to candidate 16:
  - **A clean close gives holds back**, on by default (`STREHL_HOLD_CLOSE=off` for the close before).
    Closing Strehl by its window, or `shutdown`, while a hold is kept or standing now gives the hold back
    first and then tells the host, so the next stack starts with no lost-desktop alert and no mark. The
    window waits for it (at most the hold's time limit plus 10 s; close again to close at once). With the
    host out of reach, the close waits up to 3 s for a fresh reading. Reviewed in two passes.
  - **The measured step offered in Capture**, off by default: a last row in the Depth step, "Offer the
    measured step after a calibration", kept in `capture-step-offer.json`. With it on, a calibration that
    measured the width may offer a coarser step; Use sets it as if typed, Keep mine leaves the plan. Nothing
    is applied by itself. Reviewed in three rounds.
  - **"Both in one file" on by default** in the Export station's Range row (`STREHL_GAIN_MAP`, `off` for
    the build before), with its cost stated at the choice. The owner said yes on 2026-12-16 (22:20) after
    looking at the check page, so its commit, 202c5c944, stays in. A preset that does not choose it writes
    the same file as candidate 16 (MEASURED on 16 file pairs). The record keeps the revert steps as the way
    back only.
- **Stays off:** `plan.step` (C2's planner setting the step by itself), and everything else listed off in
  the sections below.
- The checks, the package's hashes, the install and roll-back steps and what is not proven are in
  `integration.md`, "Candidate 17".

## State of the machine and the rig on the evening of 2026-12-15 (candidate 15 installed)

(2026-12-16: the section above comes first.) Sources: [integration.md](integration.md), "Candidate 15";
[rig-day7.md](rig-day7.md); [relief.md](relief.md) and [reviews/relief.md](reviews/relief.md);
[d6-gainmap-timing.md](d6-gainmap-timing.md). The morning's sections follow and stand as that morning's
record. What each built item is, and where the product's own documents describe it, is in
[documentation-audit.md](documentation-audit.md).

- **Installed: candidate 15 on the PC**, since 20:25 on 2026-12-15: desktop and receiver
  `desktop-5a08dae8bbe8f782`, `Strehl.exe` `1f0bb7b0…2ef9` (VERIFIED by hash, `rig-day7.md`, "install of
  candidate 15"). The receiver was down for 18 s; the owner's files were equal before and after.
- **Rollback:** `%LOCALAPPDATA%\Programs\Strehl-backup-20261215-pre-c15` holds candidate 14; every earlier
  backup is kept. **The Pi is unchanged since candidate 10's install** (host bc2bffff56ac, candidate 8's
  payload): candidate 15 touches no crate the host builds from (DERIVED from the dependency tree).
- **On main:** candidate 15 at d54de24be.
- **The rig, as left at 14:55 on 2026-12-15** (`rig-day7.md`, "Restore and read-back"): camera and lamp
  plugs read off; thermostat Heat 21 C (the furnace running on its own call); no hold standing, no alert;
  the camera at ISO 100, 1 s, f/8, four-shot; the owner's settings files and the Pi's `holds.json`
  byte-equal to what the session found. Nothing was done on the rig after that.
- **The Heating hold's settle stays 900 s**, as rig night 6's review said.

**Candidate 15** (`integration.md`, "Candidate 15"; checks MEASURED there; scripts in
[integration/c15/](integration/c15/)): candidate 14, main's test fix (74d1e89bb) and **Relief**, plan item
D4, an optional control in Develop.
- Built `desktop-5a08dae8bbe8f782` from 7af861377. Host 267 in both configurations, desktop 1898,
  `strehl-edit` 255, CLI lib 670 with the base line's 13 failures. The product master `dbbd6f27` as
  candidate 14's (the others DERIVED). `scripts/check-defaults.py`: 37 undeclared, as before; Relief adds
  no switch.
- **Off is free and identical:** with no Relief file beside a photograph, or a file at 0, every export is
  candidate 14's byte for byte apart from the export time (15 of 15 files, gain map on and off; the
  control at 0.05 changes 15 of 15). Develop's smoothness with Relief off is within the base's own spread.
- **Saved state:** the value lives in `<name>.strehl-relief.json` beside the edits (`<id>.relief` beside a
  version or a recovery record); never in a recipe, a preset or the activity file. Relief's file and the
  dots' file now keep fields a later build writes. Both side files are checked before either is written,
  so a refused save writes nothing; the edits go to recovery. Candidates 14, 13, 10 and 7 open a Relief
  photograph without a warning and leave Relief's file alone; 14, 13 and 10 drop a later field from the
  dots' file when they save (their own code).
- **The owner's decision** (2026-12-15, `briefs/relief.md`): "I would make it an option in Develop. it's a
  tradeoff. but yes, my feedback still stands, but some other parts I do like. hence the optionality." The
  refusal of a body lift as a default stands: Relief is off by default, per photograph, never in a preset.

**What the owner should know when using Relief** (`reviews/relief.md`, three rounds; smoothness and the
opening re-measured by the review; the view's rate and the export costs are the lane's, MEASURED, not
re-measured):
- **The trade.** At 1.00 (the "SET 1.00" tick, the look the owner approved) the pits and the dark cuticle
  open and the brightest quarter keeps its light. The darkest body tones rise and show their noise: the
  weevil's black scale band becomes a blue-grey grain (fine noise 1.75 to 3.18 codes rms), and the black
  between its jewel scales fills in. The ground keyed to black stays code 0 at full size at every
  strength.
- **Judge it at 100 %.** The fit view shows about half the darkest tenth's lift (harlequin 0.30 stop
  against 0.65 in the export); the 100 % view equals the export to 0 codes.
- **Key the ground first.** Relief lifts a visible ground that no key blacks. The row says "ground not
  keyed to black: key it first" when Relief is on and no enabled Ground or Dark key cleans the ground.
- **Speed with it on:** opening a photograph takes about 1.5 s longer (its field is built once); the fit
  view follows another slider at about 30 updates a second instead of about 55; dragging Relief itself has
  no stand-in, so the picture lags while frames stay smooth (ARGUED by the review). An export takes 2.1 to
  2.9 s longer and peaks 0.8 to 1.4 GB higher.

**The gain map ("Both in one file")** stays off behind `STREHL_GAIN_MAP`. Its rule 51 timing is now
measured (`d6-gainmap-timing.md`, 36 runs on the candidate 14 package, not independently reviewed): one
"Both" file costs 1.57 to 1.81 times one SDR export and is 12 to 25 % quicker than writing the SDR and HDR
files one after the other (DERIVED from separate runs); at full size it peaks at 6.3 to 6.5 GB private
against 4.5 to 4.7 GB for either plain file. The choice waits on the owner's look at the check page.

**The session hold** (the heating hold kept between a session's stacks, so only the first stack waits the
settle) is built and reviewed: "fit after named changes" (`impl/review-hold2` 5603d9109). It is in a fix
round on `impl/session-hold` (e1b356aad), not on main and not installed. Its Pi payload changes, so the PC
and the Pi must be updated together, followed by a rig acceptance night.

**Rig day 7** (2026-12-15, 13:37 to 14:55, the owner at work; `rig-day7.md`): session 1, the lamp (cold,
re-lit with the camera warm, camera cold with the lamp warm), 14 fixed-focus blocks, 22.96 GB kept in
`C:\strehl-scratch\impl\rig\caps\day7\`. A first look only, UNVERIFIED and not reviewed: the day's still
null was softer than night 6's; the lamp's cold start was not softer; the camera's cold start moved the
four-shot positions more. Session 2 (the Start's ring-down) was not run, because the day was not quiet
enough. **Rig night 7**, planned by the root for 02:30 on 2026-12-16: the coarser-step pair on the weevil,
which decides whether `plan.step` can be offered. As planned, not done; no brief or record of it is on
main yet.

## For the owner on the evening of 2026-12-15

### Decided on 2026-12-15, afternoon and evening

1. **Relief, an option in Develop:** "I would make it an option in Develop. it's a tradeoff" (above).
   Built, reviewed, installed with candidate 15.
2. **Install candidate 15 on the PC:** yes (relayed by the root, `rig-day7.md`). Installed 20:24 to 20:25.
3. **Rig use during the day:** "I'm at work, so you can go ahead with any rig use as you normally would at
   night" (`rig-day7.md`).
4. **D3, the hue held through the finish:** hue stays as today (relayed by the root; no record holds the
   owner's words). Item 3 of the morning's "waiting on the owner" list closes with it.

### The open list

The morning's open list below ("Open on 2026-12-15") is brought up to the evening in place: items done or
changed carry "(evening)". One risk applies to what is installed today and is put first:

- **A PC put to sleep or shut down while a hold is applied leaves the heating held** until Strehl is next
  opened on the PC. The owner's Heating hold runs on the PC; while the PC sleeps or is off nothing runs
  its release, and the thermostat has no timed hold of its own. Today this can happen during a stack or a
  stand; the session hold would add 15 minutes after every stack. ARGUED from the code, not run
  (`reviews/session-hold.md` on `impl/review-hold2`, case A). Until a fix lands: release the hold, or let
  the stack end and wait for the heating to come back, before putting the PC to sleep or shutting it down.

## State of the machine and the rig on 2026-12-15 (after rig night 6)

(Evening of 2026-12-15: superseded by the evening's state section above; kept as the morning's record.)

Read this first. Sources: [integration.md](integration.md), "Candidate 11" to "Candidate 14";
[rig-night5.md](rig-night5.md), its two install sections of 2026-12-14 and 15;
[rig-night6.md](rig-night6.md); the lane records named below. The sections of 2026-12-13 follow and
stand as those days' records.

- **Installed: candidate 14 on the PC**, since 01:06 on 2026-12-15: desktop and receiver
  `desktop-d8ec74bdbf584e08` (VERIFIED by hash, `rig-night5.md`, "2026-12-15 01:06"). Candidate 13
  (`desktop-9a32c7ee14a2ed8f`) was installed at 18:59 on 2026-12-14 and is now the rollback.
- **The Pi is unchanged since candidate 10's install** on the night of 2026-12-14: host bc2bffff56ac
  (candidate 8's payload), bridge fa00af42953c. Candidates 12 to 14 cross-built both byte-identical to
  it, and candidate 11 did not touch `strehl-capture`, so none was deployed.
- **Rollbacks on the PC** (commands in `rig-night5.md`): `Strehl-backup-20261215-pre-c14` (candidate
  13), `Strehl-backup-20261214-pre-c13` (candidate 10), `Strehl-backup-20261214-pre-c10` (candidate 7).
  On the Pi, as before: `/root/strehl-before-deploy-1797243877` (candidate 7).
- **On main:** candidate 13 at 4b25d1d6e, candidate 14 at 0482bbfcc. Lane spot-flake's fix to one
  desktop test (no product code) is at 74d1e89bb.
- **The rig, as left at 03:07 on 2026-12-15** (`rig-night6.md`, "Restore and read-back"): camera and
  lamp plugs cut and read off at 03:06:10; thermostat Heat 21 C, idle (read at 03:06:11); no hold
  standing and no alert; the camera at ISO 100, 1 s, f/8, four-shot, as found that night. The owner's
  settings files, store of fits and the Pi's `holds.json` were byte-equal to what the session found.
  Drive C: had 186.2 GB free.
- **The Heating hold's settle stays 900 s** (15 minutes). Rig night 6 measured whether it could be
  shorter; the review of that analysis says keep it ("For the owner on 2026-12-15", below).
- **A bathroom fan** across the hall from the studio was on for every rig night before night 6 and off
  for night 6 (the owner's word; not measured).

**Candidates built on 2026-12-14** (`integration.md`; checks MEASURED there; scripts in
[integration/c13/](integration/c13/) and [integration/c14/](integration/c14/)). Each carries the one
before it.

| Candidate | Payload built at | What it adds | Desktop build | State |
| --- | --- | --- | --- | --- |
| 11 | 4365eb73c | `frame-blur` 752789444 with `review-blur` 4f29d757c: the "Moved while shooting" report on by default for stacks of 16 judged planes or more | `desktop-364fb3b4180b258b` | packaged, never installed |
| 12 | 2672df976 | `step-thin` e04b70bad with `review-step`: an early measured-step planner behind `plan.step` (off); the capture minutes corrected (a highlight group counts 4.1 s, not 6.0 s; every group of a ladder counted; no switch) | `desktop-870d6e7518f37665` | packaged, never installed |
| 13 | 2984278c4 | `step-thin` 432c753d3 (the final planner, off); `restore-short` f35d26bf6 (the plain "Not restored" line, on; two switches off); `d6-gainmap` a329a1994 (the gain-map AVIF and its export choice, off); `spot-tool` 2dfa74b60 (the dust tool through round 6 and the re-stack fix, on); their reviews | `desktop-9a32c7ee14a2ed8f` | installed on the PC 2026-12-14 18:59; main 4b25d1d6e |
| 14 | b0a457c0d | `avif-exif` 8af1967c1 with `review-avif` 613f38f82: the Exif item of an AVIF export in one extent | `desktop-d8ec74bdbf584e08` | installed on the PC 2026-12-15 01:06; main 0482bbfcc |

Checks on candidate 14 (MEASURED, `integration.md`, "Candidate 14"): host 267 in both configurations,
desktop 1887, `strehl-edit` 242, CLI lib 670 passed with the base line's 13 failures, clippy and fmt as
the base line. Each failure on a first run was a wall-clock or race test that passed alone (open list,
small faults). Masters from the packaged command lines: product `dbbd6f27` (default) and `8a3fde3a`
(`witness`), E1 `dcc1f031`, night 5's A1 `4a6aeac4` and S-on `ea7e9cea`, unchanged since candidate 10
(MEASURED to candidate 13; for candidate 14 the product master MEASURED and the others DERIVED, its
engine crates being candidate 13's).

**Candidate 14 (installed) against candidate 10: switches and defaults** (`integration.md`, candidates
11 to 14):
- **`STREHL_FOLLOW_SMEAR`, now on by default from 16 judged planes.** The capture checker measures each
  four-shot group and, when enough planes have a smeared frame, the Checks row and the render say "Moved
  while shooting: ... Fine detail is likely reduced." Report only: no retake, no frame left out. `=off`
  gives candidate 10's behaviour (no record, no line); `=on` also speaks on 8 to 15 planes. Rule 51
  (`frame-blur.md`, round 16; reviewed, twelfth pass): the checker +0.011 to +0.013 s a plane during
  capture, a render no measurable change on either fold, 2 to 8 ms at the checker's end off the UI
  thread, smoothness no regression.
- **The capture minutes** in the plan summary, guide and schedule are corrected (above). No switch.
- **`STREHL_RESTORE_SAY_WHY`, on.** A skipped restoration says why in plain words in the Checks row and
  the log, and ends "Fine detail is softer than in a restored picture." `=off` gives candidate 10's
  text. No pixel changes.
- **`STREHL_REGION_RECIPE`, the default sends `--region-recipe` only for an enabled source-range
  repair.** A re-stack from Develop now keeps colour carry and the restoration, as a first stack does.
  `=always` gives candidate 10's argument list and picture (`cc59b53748235bb7` against
  `c844000a39a4903a`, decoded pixels).
- **The dust tool** (no switch), rounds 4 to 6: dots of a queued request kept in their own file beside
  the queue; dots whose edits file is gone kept and not applied; a save never deletes a dots file it did
  not read; "discard these dots" for dots held on a picture of another size.
- **`STREHL_AVIF_EXIF`, on.** Every plain AVIF export is 8 bytes smaller and opens in ffmpeg 8.1.1; the
  AV1 payload, the pixels and the Exif bytes are unchanged. `=off` gives candidate 13's bytes.
- **Off by default:** `plan.step` (the measured step, final form); `STREHL_GAIN_MAP` (one AVIF with an
  SDR base and a gain map; with it on, Export offers "Both in one file");
  `STREHL_RESTORE_SHORT_STAND_IN` (documented unsafe: it reads unscreened fits);
  `STREHL_DEPTH_PEAK_FOCUS` (an experiment).
- **Unchanged from candidate 10:** `STREHL_RESTORE_MEMBER_FALLBACK`, `STREHL_PIXEL_SHIFT_OFFSETS` and
  `STREHL_RESTORE_STORED_WHEN_SHORT`, all on.

**Captures kept on C:** (the owner may keep or delete them; none is a library stack)
- `C:\strehl-scratch\impl\rig\caps\night6\`: 18.6 GB, rig night 6's seven captures, every frame
  (`rig-night6.md`). They are the only fan-off data and the settle probe.
- The 13 folders that `C:\strehl-scratch\impl\root\caps-audit-2.tsv` marks KEEP, 42.9 GB by the audit of
  10:53 on 2026-12-14. Each still existed on 2026-12-15 (VERIFIED by path):
  - in `C:\strehl-scratch\frontier\caps\`: the flat ISO 100 set behind the shipped profile's filled
    rows, and the product stack (every candidate's default master);
  - in `...\impl\rig\caps\night4\`: C7 and F-on 2, and two journal-only folders of item 1;
  - in `...\impl\rig\caps\night5\`: A1, D1, D3, the product-path D1, S-on, the ordinary Start and the
    stopped try.

## For the owner on 2026-12-15

(Evening of 2026-12-15: the decisions of the afternoon and evening are in "For the owner on the evening of
2026-12-15" above. The open list below is kept up to date in place.)

### Decided on 2026-12-14 and 15

1. **The smear report on by default** for stacks of 16 planes or more, accepting about 0.012 s a plane
   of checking during capture: yes (relayed by the root; no record holds the owner's words). In
   candidates 11 to 14.
2. **Install candidate 13:** yes to "Install candidate 13 on your PC once it passes review (the Pi needs
   no update)?" (`rig-night5.md`). Installed at 18:59 on 2026-12-14.
3. **The site change on a branch, with nothing uploaded or published:** yes (ledger row
   `frontier-impl-site-sdr-2026-12-14`).
4. **Rig night 6, the settle probe only:** "sure" to "Run a 40-minute settle probe on the rig tonight
   after 02:30 on the beetle as loaded, with camera and lamp off and the heater back to 21 °C at the
   end?" (`rig-night6.md`). It ran from 02:23 to 03:07 on 2026-12-15, with two fan-off arms added; part
   2, the step pair, was not run.
5. **Install candidate 14:** "you can install 14" (about 01:00 on 2026-12-15). Installed at 01:06.
6. **A side note from the owner:** at about 01:45 on 2026-12-15 he switched off a bathroom fan across
   the hall. It is usually on, and was on for every earlier rig night.
7. **The architect's rulings of the day, recorded in the lanes:** the plain line ships on, the stand-in
   stays off and is not offered (`restore-short.md`, section 9); no AV1 decoder for the gain map now,
   and its closed loop only if the owner sees a shadow defect (`d6-gainmap.md`, "the architect's
   rulings"); the planner change behind `plan.exposure` not merged (`integration.md`, "Candidate 11").

### What the reviewed lanes found

- **Short stacks that come out unrestored** (`restore-short.md`; `reviews/restore-short.md`,
  `reviews/restore-short-2.md`). Night 5's 8-plane D1 and D3 and the product-path D1 plan no tile, or
  fail the depth map, because too little of the subject comes into focus and goes out again within so
  short a span. An 11-plane window of the weevil has 23 of its 28 areas near clipping and no checked
  f/5.6 lens value near its focus. **Not a regression:** the build of 2026-12-09 restores none of them
  either (MEASURED by the lane; not re-checked by the review). What decides is the stack's span in
  through-focus widths: every case that failed spanned 8 widths or less, every case at 10 or more held
  (ARGUED from eight cases; a 6.3-width beetle slab still restores at 0.4 of its width), and the owner's
  own stacks span 37 to 68 widths and keep the restoration at every second plane (15 to 117 usable tiles). The plain
  "Not restored" line was found fit to ship on, the stand-in unsafe, the peak switch worth keeping off.
- **The step planner, final form** (`step-thin.md`, section 9; `reviews/step-thin.md`, "Final delta
  read"). A step of 0.6 of the finest band's width, held so a sharp surface stays over 30 % of its peak
  for 5 frames (a curve of `W / sqrt 2`), and offered only when Start to End spans at least 20 widths.
  It plans: butterfly kept, scarab step 10 (18 % less time), golden beetle 11 (24 %), weevil 11 (36 %),
  with highlight groups on every plane (DERIVED from the journals). Every second plane keeps 0.989 to
  0.996 of the mid band on four of the owner's stacks (MEASURED) and could not be told apart at native
  size (ARGUED, the lane's eye); every third is a small, real loss (MEASURED). Before it is offered, one
  rig night must shoot a usual subject over its whole depth at today's step and at the planner's step
  and show the coarser stack restores, looks the same at 100 % and takes the shorter time.
- **One file for SDR and HDR screens** (`d6-gainmap.md`; `reviews/d6-gainmap.md`, the research and four
  reads of the build). Built behind `STREHL_GAIN_MAP`, off, with a desktop choice "Both in one file".
  Edge 159 applies the map; the SDR side equals the SDR export to 0 codes; at the Web size the file is
  22 to 67 % larger than today's HDR file. Its cost is below 1 nit (deltaE ITP medians 1.4 to 3.5
  against today's 0.7 to 0.8 on three pictures; MEASURED by the review). Reviewed fit to merge off; the
  design is the one to finish if the owner sees no shadow defect. Owed: the owner's look at the check
  page and the export timings under rule 51.
- **The dust tool, rounds 4 to 6, and the re-stack fix** (`spot-tool.md`; `reviews/spot-tool.md`). Round
  4 fixed the review's three open defects; round 5 was not fit as it stood, because any recipe sent as
  `--region-recipe` turns colour carry and the restoration off; round 6 sends it only for a real repair,
  reviewed "fit to merge, on by default". The review also found that no photograph can be open while a
  stack renders, so a queued Start never carries edits. Lane spot-flake (`spot-flake.md`, reviewed in
  `reviews/spot-tool.md`, "Spot-flake") traced the intermittent restart test to the test itself; the
  installed build loses no edits on that path (MEASURED, 10 of 10 runs); the fix is to the test only.
- **The owner's photographs stacked without colour carry and restoration** (`region-recipe-survey.md`;
  `reviews/region-recipe-survey.md`). Two: the weevil (`stack-1795460665629-8651`) and the golden beetle
  (`stack-1796268703331-23913`), both re-stacked from Develop on 2026-12-05, both the source of their
  latest exports; neither recipe held a repair (VERIFIED). On the weevil a first stack carries 1.23 and
  1.60 times the power in the two finest bands at 100 % (median tile) and adds no defect; at the Web
  size the two are the same within 3 % (MEASURED by the review; the lane's Web gain is not confirmed).
  The cure is a re-stack and a new export.
- **The site's SDR sizes** (`site-sdr.md`; `reviews/site-sdr.md`, three rounds; the end-to-end run in
  `reviews/avif-exif.md`, "Addendum"). Today the gallery tone-maps the HDR export, which gives SDR
  visitors 0.82 to 0.85 of the light and 16 to 27 % less chroma than the owner's SDR rendition
  (MEASURED, `reviews/screen-rest.md`, second pass). A LOCAL branch of the monorepo,
  `site/sdr-from-strehl-export`, head 45575bb2, never pushed, makes the SDR sizes from Strehl's own SDR
  export of the same edits, with a guard against a stale pair. Round 3 was reviewed "fit to offer to the
  owner after one README change"; round 4 made it (fe5e5c38). The last commit, 45575bb2, notes in the
  README that the Exif fix is installed; no record or review covers it. Photographs without a Strehl SDR
  export build byte for byte as before (435 of 435 files). End to end, two new photographs exported by
  candidate 14 built every SDR size, every HDR size and the download with the README's steps as written
  (MEASURED).
- **AVIF exports that ffmpeg can open** (`avif-exif.md`; `reviews/avif-exif.md`). Since 2026-11-21
  Strehl wrote the Exif item of a plain AVIF export in two pieces, which ffmpeg 8.1.1 refuses; on the
  site's scripts that blocks the HDR photographs. The Exif item is now one piece; only `iloc` and
  `meta`'s size change. Reviewed "fit to merge and to ship on by default"; in candidate 14.
- **Rig night 6, the settle and the fan** (`rig-night6.md`; `night6-analysis.md`;
  `reviews/night6-analysis.md`).
  - **Keep the 15-minute settle.** The beetle's frames were soft 7 to 10 minutes after a forced furnace
    stop and still from 11 (MEASURED). The analysis proposed 13 minutes; the review overturned that: the
    scarab's records show a loss lasting to 12.3 minutes after one stop, night 6's boundary coincides
    with the lamp's first minutes, and a long cold-morning run was never tested.
  - **No sign that the fan matters.** Read at each area's own best focus, the fan-off night is within
    0.5 % of the two fan-on nights along y against x and within 1.5 % overall. A steady smear as large
    as the furnace's after-stop smear would have shown; a smaller one cannot be ruled out (MEASURED /
    ARGUED, the review).
  - **Keeping the hold standing across a session's stacks** saves the whole settle on every stack after
    the first. The records support it (night 5's stand held through ten arms, every report silent); it
    is not built.
  - **The lamp's first minutes** coincide with softer frames twice (night 6's P1 and P2 lose 2 to 5 % of
    detail in every direction; night 5's A1 reads 1.4 % low). Suspected, not shown.
  - **Night 5's soft start** (`frame-blur.md`, round 17, not reviewed on its own) was a ring-down over a
    few seconds at the Start: plane 1's member 1 lost most, member 2 less, members 3 and 4 nothing,
    against its own retake 17 s later (MEASURED by the review). It is not the furnace's decay tail. The
    cause is not known.
- **The screen of the plan's remaining items** (`screen-rest.md`, "Follow-up"; `reviews/screen-rest.md`,
  two passes). Nothing left in the engine shows in a finished picture. D6 shows: in Edge the owner's HDR
  Web file shows about half the light of the SDR rendition on bright subjects on an SDR screen (MEASURED
  by the review), and the site's own tone map replaces the owner's SDR rendition for SDR visitors
  (above). D3 (hue held through the finish) is a small change; D4 (Relief) shows as a look, close to the
  body lift the owner refused (Q47).

### Open on 2026-12-15

**Waiting on the owner**
1. **Re-stack the weevil and the golden beetle from Develop, then export them again.** Candidates 13 and
   14 keep colour carry and the restoration on a re-stack, and the edits carry over
   (`region-recipe-survey.md`, section 3). The gain shows at 100 %, not at the Web size. The golden
   beetle also has a clean export of 2026-12-02.
2. **Look at the HDR check page** `C:\strehl-scratch\impl\d6-gainmap\for-owner\index.html` on a real HDR
   screen in a dark room: is anything wrong in the deepest shadows of the gain-map files? If not, the
   open-loop design ships behind its switch (`d6-gainmap.md`, "the architect's rulings"). (Evening: its
   rule 51 timings are measured, `d6-gainmap-timing.md`; only this look is left.)
3. ~~The harlequin hue crop, left or right~~ (evening: decided, hue stays as today; relayed by the
   root).
4. **The site:** merge the branch `site/sdr-from-strehl-export`, add an `SDR` preset beside `HDR` in
   Strehl's Export (AVIF, sRGB, SDR, quality 100, the same size, sharpening and scale bar as `HDR`), and
   export each site photograph again with both ticked. Then the README's steps 3 to 5 (`site-sdr.md`,
   "The owner's steps").
5. **The Madagascan flower beetle's source:** its Strehl folder is gone, so every macro build drops it.
   Its surviving copy is
   `.local-assets\entomology-photos\macro\madagascan-flower-beetle\original.23686d9e.avif` in the
   monorepo; copy it to a lasting place and point its `ALBUMS` line there (`reviews/site-sdr.md`, R3.3).
6. **Earlier questions with no answer recorded:** the dust tool's choices (where it sits, the 48 px
   limit, the wording, a click near a cleared dot; `spot-tool.md`), and whether dots kept beside a
   photograph whose edits file was deleted should apply again once new edits are saved (`spot-tool.md`,
   round 4); F4's crops `owner-1` and `owner-4` (`f4-proto.md`); P2's dots, dust or bristles
   (`p2-hits.md`). (Evening: D4's Relief is decided and built as an option, candidate 15.)

**Needs a rig night**
1. **The step pair** on one of the owner's usual subjects, spanning at least 20 widths: today's step
   against the planner's, highlight groups on every plane (`reviews/step-thin.md`, "Final delta read").
   (Evening: planned as rig night 7, 02:30 on 2026-12-16, on the weevil; not done.)
2. **Several product stacks under one standing hold**, read against each other, and the room's cooling
   against the 90-minute cap (`reviews/night6-analysis.md`, section 6).
3. **Whether the lamp's first minutes soften frames:** blocks within a minute of lamp-on, with no
   furnace run for 30 minutes, against blocks 15 minutes later (the same section). (Evening: rig day
   7's session 1 shot it; a first look only, unreviewed, and the day's still null was soft, so it is not
   settled; `rig-day7.md`.)
4. **The cause of the Start's ring-down:** one product Start 13 or more minutes after a stopped short
   call, the checker on, read against a survey block at the same planes (`night6-analysis.md`, 2.5).
   (Evening: rig day 7's session 2, not run; notes for it in `rig-day7.md`.)
5. **A same-night fan on and off test,** only if the owner wants the fan on during captures: about 35 to
   40 minutes, the owner switching the fan to a printed list (`reviews/night6-analysis.md`, section 5).
   Otherwise leave it off on capture nights.
6. **Carried:** block R, a rigid surface, to tell stand from specimen; the late-retake seam; the
   live-view recorder, which registered almost no frames on the beetle (`rig-night4.md`); the optional
   exposure pair, the product's own full plan at ISO 100 against the same plan at ISO 400 with a quarter
   of the shutter (`reviews/expose-long.md`, "Is there an exposure question left?").

**To build next if the owner agrees**
1. **Keep the hold standing across a session's stacks,** so only the first stack pays the settle.
   (Evening: built as lane `session-hold`, reviewed "fit after named changes", in a fix round; then the
   PC and the Pi together, and a rig acceptance night.)
2. ~~The gain-map export timings under rule 51~~ (evening: measured, `d6-gainmap-timing.md`; not
   independently reviewed).
3. **The gain-map closed loop,** only if the owner sees the shadow defect: the encoder's own
   reconstruction is exposed (rav1e `Packet.rec`), no decoder needed; the file grows to about +78 to
   +111 % of today's HDR file.
4. **Carried:** the hold's later-candidate items of night 5 (list of the evening of 2026-12-13, item 9;
   the second becomes item 1 here); Detail with real steps (`restore-gear.md`, R11; ARGUED); the
   calibration setting base ISO itself, since it inherits the camera's ISO (`reviews/expose-long.md`,
   "Is there an exposure question left?").

**Small faults, listed and not fixed**
1. A build deletes the queue's extras file when it cannot read the recipe in it, where it should move it
   aside (`reviews/spot-tool.md`, round 6, point 5). Nothing in the product writes such a recipe today.
2. A real source-range repair still turns colour carry and the restoration off, and only the Checks row
   says so, as "colour carry is off" (the same, point 6). No photograph in the library has one.
3. A stack queued with "Queue a render" names no photograph and carries no edits: its new photograph
   opens with default edits and no dots (`spot-flake.md`, "The answer"). This replaces the evening's
   item 3 defect "a queued re-stack ... does not carry the dots".
4. One rewritten test no longer covers a development-only recipe without a retained master, which
   `validate_settings` still refuses (`reviews/spot-tool.md`, round 6, "The two changed tests").
5. Three wall-clock tests trip under load and pass alone:
   `a_living_holder_with_a_slow_check_is_not_taken_as_lost` (candidate 12),
   `worker::program_tests::a_lower_bound_age_is_not_held` (candidate 13) and
   `hold::tests::a_silent_check_once_and_a_release_that_did_nothing_are_told_at_the_end` (candidate 14),
   named in `integration.md`. A fourth,
   `frame_trace::tests::a_run_injects_due_events_at_their_targets_and_writes_once`, did the same in the
   spot-tool review and in lane spot-flake.
6. `scripts/check-defaults.py` lists 14 undeclared switches, all older than this effort, and exits 1
   (2026-12-16; it listed 37 before this effort's 23 were declared; `documentation-audit.md`,
   section 3).
7. No screened f/5.6 restoration fit exists, so short f/5.6 stacks cannot use the stored-fit path. The
   cure, re-rendering the owner's f/5.6 source stack, writes the owner's store and is his decision
   (`restore-short.md`, section 9).
8. Dots are matched to an image by its path and size only: a same-sized replacement image would take
   them (`reviews/spot-tool.md`, round 4, point 2, and round 5 on the size guard).
9. The Exif fix was not exercised on an export with a burnt-in scale bar (`reviews/avif-exif.md`, "What
   remains unshown"; ARGUED unaffected).
10. AVIF exports written before candidate 14 stay unreadable by ffmpeg until they are exported again; a
    container repair in place would change each file's hash, so the site's guard and Strehl's history
    would not match.
11. (Evening, Relief and candidate 15; `integration.md`, "Candidate 15", `relief.md` and
    `reviews/relief.md`.) Owed or unshown: the "SET 1.00" tick pressed with a pointer (tests only); the
    fit view's rate while Relief itself is dragged; Develop's peak memory with Relief off against on; a
    re-stack from the captures with Relief on (a master replaced and reopened was shown).
12. The gamut cache's key keeps the blind spot Relief's field key had: the buffer's address and a few
    samples of the top rows (`relief.md`, round 3, item 2). It holds one number per photograph.
13. An unkeyed, visible ground and its dust specks are lifted by Relief (`reviews/relief.md`, round 2,
    section 1); the row's warning covers only a missing Ground or Dark key, not a dark key set too high.
14. A later field inside a dot makes the whole dots' file unreadable to this build: it is kept and no dot
    applies. A later build that needs such a field must bump the file's format.
15. The dots' refusal words name the cause but state no remedy (the remedy Relief's words state works).
16. The desktop snapshot's `error` keeps the last refusal after a good save (`integration.md`, "Candidate
    15", "The remedy").
17. The example `native-cfa-develop` (under `experiments/raw-quality-2026-10-27`) does not compile:
    "missing field body in image_out::Tone". Not in Relief's diff; the suites build.
18. In every arm of the gain-map timings a Web-size export took longer than a full-size one (for example
    the harlequin's HDR file 34.8 s against 19.9 s). Not looked into; the Web preset encodes at speed 0,
    the full size at speed 6.
19. (Documentation, [documentation-audit.md](documentation-audit.md).) None of this effort's decisions
    is folded into `docs/research/SYNTHESIS.md` yet (audit section 2; a fold lane is allocated).
    (2026-12-16: the plan file's and lamp file's keys, a render's side files, a photograph's side files,
    the C5 lamp check and the exact assembly now have homes in the product documents, and the 23
    switches this effort added are declared; audit sections 1, 3 and 4.) Left: lane restore-gear's
    `STREHL_RESTORE_MIN_TILES` and `STREHL_RESTORE_BLEND_PIN` carry the kind `experiment`, which the
    script counts in no bucket.

**Still open from the lists of 2026-12-13** (unchanged unless said): the member-1 fallback's limits
(evening item 7); the CPU fold's first-render cost, measured on one pair (item 8); the parked code (item
10: `plan.exposure` on `impl/expose-long`, now with its last read "fit to merge behind `plan.exposure`
(off)", and the others as listed); a version beside an unreadable dots file cannot be previewed, and a
detached piece of the subject under 48 px can be cleared (item 3); the morning's items 10 (the stored
fit's limits), 11 (windows-first leftovers) and 12 (the end wait); and the carried day-2 items. A
smaller point: a render whose defaulted restoration fails is not the same picture as one with the
restoration switched off (`restore-short.md`, section 7; not followed).

**Closed since the evening of 2026-12-13:** item 1 (night 5's captures analysed: `frame-blur.md` rounds
14 and 17, `expose-long.md` sections 14 and 15 with their review, `restore-short.md`); item 2 (the rung
policy: the review found no exposure question left of the kind the lanes asked, and carried the two that
remain, above); item 3's first defect (replaced by small fault 3) and its orphan-dots defect (now kept
and not applied; the owner's question above); the morning's item 3 (the smear report's default: decided,
on).

## State of the machine and the rig on the evening of 2026-12-13

(2026-12-15: superseded by "State of the machine and the rig on 2026-12-15 (after rig night 6)" above;
kept as that evening's record.)

Read this first. Sources: [integration.md](integration.md), "Candidate 8" to "Candidate 10";
[rig-night4.md](rig-night4.md), the last section; [briefs/rig-night5.md](briefs/rig-night5.md); the lane
records named below. The morning's section follows this one and stands as that morning's record.

- **Installed since the night of 2026-12-14: candidate 10** (VERIFIED, [rig-night5.md](rig-night5.md),
  Part 1). Pi host bc2bffff56ac (02:24), bridge fa00af42953c unchanged; desktop and receiver
  `desktop-4d02a6766be6b4b2` (02:25). Rollbacks, both candidate 7: Pi
  `/root/strehl-before-deploy-1797243877`, PC `Strehl-backup-20261214-pre-c10`. Night 4's stale
  `released` record no longer blocked the deploy. Nothing was installed during 2026-12-13 itself.
- **The rig, as left at 04:03 on 2026-12-14** (`rig-night5.md`, Part 6): plugs cut and read off, camera
  and lamp off, thermostat Heat 21 C, no hold and no alert, the camera at ISO 100, 1/4 s, f/8, four-shot;
  the owner's settings files, store of fits and the Pi's `holds.json` (`settle_s` 900) byte-equal to
  what the session found. C: 124.7 GB free.
- **The Heating hold's settle is 900 s** (15 minutes) on the owner's rig since 11:46 on 2026-12-13, on the
  owner's yes. It lives in the Pi's `/etc/strehl-capture/holds.json` (`settle_s` 120 to 900; backup
  `holds.json.before-settle-900`); the host reloaded it without a restart (VERIFIED, `rig-night4.md`, last
  section). The cap stays 90 minutes from the moment the hold goes on, so 75 minutes of capture remain
  after the settle.

**Candidates built on 2026-12-13** (`integration.md`; checks MEASURED there). Candidate 10, which carries
8 and 9, was installed on the night of 2026-12-14; 8 and 9 alone were never installed.

| Candidate | Payload built at | What it adds | Desktop build | Checks |
| --- | --- | --- | --- | --- |
| 8 | cf11531fb (payloads) | `hold-state` to its final head ba9b7af95 with the reviewer's 77c3147b0; `frame-blur` rounds 9 to 13 (53b14a481) with `review-blur` 256f4b936; `pi-install.py` refuses while any hold may be on | `desktop-969ad5691e3f69f9`; Pi host bc2bffff | host 266 / 265 (one timing test passed alone 3 of 3), desktop 1835, `rule.py` 62 of 62; masters `dbbd6f27` (default) and `8a3fde3a` (`witness`) as candidate 7 |
| 9 | 0c7610aa3 | `restore-plan` d3fc5c885 (code 741fca247) with `review-plan` 2cf52b74d: the restoration's member-1 fallback | `desktop-95725114ca9a2236`; Pi payload of candidate 8 | CLI lib 659 passed (13 failed, the base set); masters as before; E1 `dcc1f031` (fallback off `8cb6bcf1`) |
| 10 | d3ac2903f (payload) | `spot-tool` b85dd01e8 with `review-spot` 02a49a935: the dust spot tool | `desktop-4d02a6766be6b4b2`; Pi payload of candidate 8 | strehl-edit 229, desktop 1840, CLI 659 / 13 / 31; masters as before; exports without dots byte-equal to candidate 9's in five formats |

**Candidate 10 (installed) against candidate 7: switches and defaults** (`integration.md`):
- `STREHL_RESTORE_MEMBER_FALLBACK`, **on by default**; `=off` gives candidate 7's behaviour. When member
  1 leaves fewer than 8 cool tiles and the merged planes leave 8 or more, the restoration judges its tiles
  on the merged planes. It restores the highlight-ladder stack E1 again, which the windows-first default
  had left unrestored since 2026-12-12 (`restore-plan.md`, "The fault" and "The fix").
- The dust spot tool: no switch. A mode in Develop ("Heal | Clear to ground"); its dots are kept in
  `<name>.strehl-ground-spots.json` beside the edit recipe; the master is untouched (`spot-tool.md`).
- `STREHL_FOLLOW_SMEAR` stays **off**; frame-blur rounds 9 to 13 changed what it does when on (a short band
  of 8 to 15 planes, stored-record wording) and made "off" print nothing. `STREHL_CAPTURE_CHECKS` is new and
  used only when that switch is on.
- The hold: no switch. Candidate 8 carries the hold lane's final behaviour (`hold-state.md`, sixteenth to
  eighteenth readings).
- Unchanged from candidate 7: `STREHL_PIXEL_SHIFT_OFFSETS` (default windows-first, off value `witness`) and
  `STREHL_RESTORE_STORED_WHEN_SHORT` (default on, `=off`).

**The final timing** (the gate lane's unattended run for the root, 2026-12-13 16:40 to 16:47; logs
[gate-windows/root-timing/](gate-windows/root-timing/) `timing-final-summary.txt` and `timing-final.jsonl`).
Every cell started only after 3 minutes with no input, no game running and the processor under 20 %; a
render's own load was 50 to 69 % of the machine. A fresh cache for every render (a capture's first
render). Masters checked against the expected ones. MEASURED, cell by cell:

| Cell | Build or arm | Fold | Repeats (s) | Mean | Peak private | Peak working set |
| --- | --- | --- | --- | --- | --- | --- |
| Product stack, first render | 2026-12-09 build (`desktop-bb08ab2446905786`) | GPU | 48.3, 40.1, 40.1 | 42.8 s | 41.4 to 42.9 GB | 23.5 to 24.8 GB |
| Product stack, first render | candidate 7 (`desktop-fcd97557e3ccd700`) | GPU | 45.1, 45.1, 42.1 | 44.1 s (+3 %) | 41.1 to 43.3 GB | 23.3 to 25.4 GB |
| Case g, first render | tip 6d62bff771cc, A `witness` | GPU | 26.1, 27.1, 26.1 | 26.4 s | 37.3 to 38.6 GB | 23.5 to 24.7 GB |
| Case g, first render | tip 6d62bff771cc, B default | GPU | 22.0, 22.1, 22.1 | 22.1 s (-16 %) | 36.2 to 36.8 GB | 18.1 to 18.6 GB |
| Product stack, first render, repeats 1 and 2 | tip, A and B | CPU | **not run** (4 cells): 40.4 GB of memory available, 45 GB needed | | | |
| Case g, first render | tip, A and B | CPU | **not run** (6 cells): 40.7 GB available, 45 GB needed | | | |

- So the week's cost on a capture's first render, GPU fold, product stack, is about +3 % against the
  2026-12-09 build, with the same peak memory. The first 2026-12-09 repeat (48.3 s) was the run's first
  render. The CPU fold's first render is not measured beyond the one pair of 2026-12-12 (93.5 to 109.8 s,
  `timing-gate4b-cold.log`) and stays open. Case g on the GPU fold agrees with the cut-4 run (26.2 to
  22.2 s).

**What protects a picture from the furnace's smear** (`frame-blur.md`, rounds 1 and 3; `rig-night4.md`).
- Leaving the flagged frames out lifts the beetle stacks' y-detail by 14 to 36 % of the loss, against -16
  to +23 % for random members, at 1.1 to 2.2 times the noise power (MEASURED, round 1): little.
- Retaking the better of two whole groups recovers 0.10 / 0.03 of the loss, as a random pick does
  (MEASURED, round 3). Round 1's retake rules are withdrawn.
- "The real gain is a still stand": the still stack keeps 1.5 to 2.4 times the y detail (round 1).
  Frames read still about 10 minutes after the furnace stops (rig night 4, reviewed). The frame-blur
  record does not test the hold itself; the 900 s settle is the owner's choice on that evidence.
- The "moved while shooting" report stays report only, off: no retake and no frame left out (round 3).

## For the owner on the evening of 2026-12-13

(2026-12-15: superseded by "For the owner on 2026-12-15" above, whose open list carries what is still
open here.)

### Decided on 2026-12-13, in the owner's words

1. The heating hold's settle from 2 to 15 minutes, and the timing run finished: "1. yes. 2. yes, detect
   idle though. i'll be using my PC most of today. but gone around 4PM for 45m". Then: "btw - push the
   timing run by 30m, to 4:30pm". Done: settle 900 s (above); the timing ran from 16:40.
2. The restoration target's crops, tonight's rig session, a click-to-clear dust tool, and a crops-only
   prototype for hairs at depth edges: "1. i prefer today's in both crops. 2. yep 3. yep 4. yep". So R3
   is parked and today's strength stays; the rig session runs tonight; the spot tool is built (candidate
   10); the hair prototype ran (`f4-proto.md`).
3. The architect's rulings of the day, recorded in the lanes: D5 stopped and D2 not built
   (`finish-export.md`, "Closed"); F4 not built (`f4-proto.md`); P2, F3 and R3 parked on their branches.

### Open on the evening of 2026-12-13

1. **Rig night 5's captures, being analysed** ([rig-night5.md](rig-night5.md)). Fifteen stacks in
   `C:\strehl-scratch\impl\rig\caps\night5\`, 58.9 GB, every frame kept for the `expose-long` and
   `frame-blur` lanes' analyses and their reviews (rule 55): the ten exposure arms under one stand, the
   product-path D1, the two smear blocks, the ordinary Start and an empty stopped try. Both analyses are
   running; there is no result yet. The record notes only the checker's replay lines: silent on every arm
   under the stand; "14 of 16" and "15 of 16" planes on the furnace block and the block 5.7 minutes after
   it (MEASURED by replay; not scored by the absolute measure).
2. **The rung policy for long exposures** waits for that analysis of D1 and D3 (`expose-long.md`,
   section 9a; `reviews/expose-long.md`, "Follow-up").
3. **The dust spot tool, the owner's choices** (`spot-tool.md`): where it sits, the 48 px limit, the
   wording, and what a click near a cleared dot does. Open defects, none blocking (`reviews/spot-tool.md`):
   a queued re-stack that survives a restart does not carry the dots, silently; a version beside an
   unreadable dots file cannot be restored; orphan dots come back; a detached piece of the subject under
   48 px can be cleared.
4. **Detail with real steps** (`restore-gear.md`, R11; ARGUED, nothing built): today's strength as the top
   step and softer steps below it, since the owner prefers today's.
5. **F4 by the owner's eye:** `owner-1` and `owner-4` were sent so that the owner has the last word on "not
   visible" (`f4-proto.md`). No answer is recorded.
6. **P2's dots:** dust or bristles is the owner's to say (`p2-hits.md`). Dust dots now have the by-hand
   tool.
7. **The member-1 fallback's limits** (`reviews/restore-plan.md`): a no-rung stack with 1 to 7 cool tiles
   in member 1 and 8 or more in the merged planes takes the new branch and changes; none of the stacks
   tried is in that class. E1's render took about 45 s against 25 s (rough, not a rule 51 timing).
8. **The CPU fold's first-render cost** is measured once (one pair); the final run could not run it for
   memory (above).
9. **The hold, for a later candidate; none started** (`reviews/hold-state.md`, seventeenth reading;
   `rig-night5.md`, Part 2 and Part 5, MEASURED on the rig):
   - a release whose check could not say ends as `release_run` with a plain notice (two faults at once);
   - a Start takes a standing hold over and its end releases it, so several stacks in a row each pay the
     settle (so night 5's ten arms were shot as survey runs under one stand);
   - Stop during the settle releases the stand (the safe side);
   - an ordinary Start's host message stays at "settling 900 s" and does not count down;
   - the settle keeps counting during Pause.
10. **Parked code, not on main** (each on its `impl/<lane>` branch, pushed as `frontier-impl/<lane>`):
    the planner change behind `plan.exposure` (`expose-long`), `STREHL_RESIZE_ORDER` (`finish-export`),
    `STREHL_SITE_HITS` and `STREHL_GROUND_ISLANDS` (`p2-hits`), `STREHL_COLOUR_FOCUS` (`f3-focus`),
    `STREHL_RESTORE_TARGET` and `STREHL_RESTORE_JOINT_CHANNELS` (`restore-gear`). None of P2, F3 or R3 is
    independently reviewed.
11. **From the morning's list, still open:** items 3 (the smear report's default; rounds 9 to 13 moved it
    on), 4 (the live-view recorder), 5 (block R), 6 (the late-retake seam), 10 (the stored fit's limits),
    11 (windows-first leftovers) and 12 (the end wait). Item 7 (the hold after candidate 7) closes with the
    hold lane (candidate 8); item 8 (restoration round 7) is parked as above; item 9 (the week's first-render
    cost) is answered for the GPU fold (+3 %).

## State of the machine and the rig on 2026-12-13 (after rig night 4)

(Evening of 2026-12-13: superseded by "State of the machine and the rig on the evening of 2026-12-13" above;
kept as the morning's record.)

Read this first. Sources: [rig-night4.md](rig-night4.md), Part 1 and Part 4;
[rig-day3.md](rig-day3.md); [rig-night3.md](rig-night3.md); [integration.md](integration.md), the
sections "Candidate 2" to "Candidate 7 for main (2026-12-13)". The day-2 section further down is kept as
that day's record.

- **Installed:** candidate 7 (integration 2be42c75f; on main as ad23627cc). Host
  `strehl-capture-headless` dd3dceab09f3, bridge `strehl-sony-ptp` fa00af42953c (unchanged since day 2),
  desktop and receiver `desktop-fcd97557e3ccd700`. VERIFIED by hash (`rig-night4.md`, Part 1). The
  receiver's `strehl-raw-archive.exe` was left as installed (built from the same codec source).
- **Rig, as left at 04:46 on 2026-12-13** (`rig-night4.md`, Part 4): camera plug and lamp plug off (read
  back), thermostat Heat 21 °C, host idle with the owner's settings (marks 55760 / 56780, step 8,
  highlight ladder, subject 22642, error correction on (2), managed power). The camera at ISO 100, 1/4 s,
  f/8, four-shot: as found that night (day 3 had left it at ISO 800; night 4 read ISO 100). Holds: none
  held, no alert. Only the owner's receiver runs. The owner's settings files and restoration store are
  byte-equal to what the session found.
- **Before the next Pi deploy.** The host still lists the last standing hold as `released` (`ended:
  by_hand`). It is not a hold, but `pi-install.py` refuses while any entry is listed, so the next
  `deploy-pi.py install` refuses until a new stand or a restart of the idle host clears it (MEASURED at
  02:26 on night 4; `rig-night4.md`, Part 1 and Part 4).
- **Rollbacks kept:** Pi `/root/strehl-before-deploy-1797157601` (host 2636d0d309ab); PC
  `Strehl-backup-20261213-pre-c7` (`desktop-2293450d9d4ed076`, candidate 5); the earlier backups named in
  `rig-night3.md` and `rig-day3.md`. A rollback to a build before 2026-12-11 needs both `holds.json`
  files removed first (day-2 section below).

**What was installed, and when.** Times from the rig records. `integration.md` gives "installed at
midnight" for candidate 1 and "since 03:15" for candidate 2, and the root's message gave 02:46 for
candidate 7; the rig records' times are used here and the difference is not reconciled.

| Candidate | Integration head | What it added | Installed | Identities |
| --- | --- | --- | --- | --- |
| 1 | 64f78fd68 | `capture-fixes`; `hold-state` to e775511f2 | 2026-12-11 23:22 (Pi), 23:29 (PC) (`rig-night3.md`, Part 1) | host 543d1130a7de; `desktop-9aa36e84bcc66aed` |
| 2 | 9796d168d (code 2c9605a6a) | `restore-gear`: short stacks restored on a stored fit, default on | 2026-12-12 02:35 to 02:40, PC only; the owner's store seeded with two screened fits (`rig-night3.md`, "Candidate 2 installed") | `desktop-cff2da3d9855bc28` |
| 3 | 91344ff1d | the hold fix after night 3 (892e2a1fc) | 2026-12-12 11:32 (Pi), 11:33 (PC) (`rig-day3.md`, Part 1) | host 2636d0d309ab; `desktop-5f7425b3e16f974a` |
| 4 | 5959d2f99 | `gate-windows`: windows-first the default four-shot gate | built, never installed | |
| 5 | ea02c5bf1 | `frame-blur`'s report behind its switch, off; on candidate 4 | 2026-12-12 15:52 to 15:56, PC only (`rig-day3.md`, "Candidate 5 installed") | `desktop-2293450d9d4ed076` |
| 6 | af36fbc88 | the hold rework (32d3885bb) | built, never installed | |
| 7 | 2be42c75f | the hold rework's twelfth reading (ef3d8a050) and the reviewer's 79205455e | 2026-12-13 02:26 (Pi), 02:27 (PC) (`rig-night4.md`, Part 1) | host dd3dceab09f3; `desktop-fcd97557e3ccd700` |
| 10 (added 2026-12-14) | d3ac2903f (payload) | candidates 8 and 9 (the hold lane's final head, frame-blur rounds 9 to 13, the member-1 fallback) and the dust spot tool | 2026-12-14 02:24 (Pi), 02:25 (PC) (`rig-night5.md`, Part 1) | host bc2bffff56ac; `desktop-4d02a6766be6b4b2` |
| 11 (added 2026-12-15) | 4365eb73c | the "Moved while shooting" report on by default from 16 planes | built, never installed | `desktop-364fb3b4180b258b` |
| 12 (added 2026-12-15) | 2672df976 | an early `plan.step` planner (off); the capture minutes corrected | built, never installed | `desktop-870d6e7518f37665` |
| 13 (added 2026-12-15) | 2984278c4 | the final `plan.step` planner (off); the plain "Not restored" line; the gain-map AVIF (off); the dust tool through round 6 and the re-stack fix | 2026-12-14 18:59, PC only (`rig-night5.md`, "2026-12-14 18:58 to 19:00") | `desktop-9a32c7ee14a2ed8f`; Pi as candidate 10 |
| 14 (added 2026-12-15) | b0a457c0d | AVIF exports with the Exif item in one extent | 2026-12-15 01:06, PC only (`rig-night5.md`, "2026-12-15 01:06") | `desktop-d8ec74bdbf584e08`; Pi as candidate 10 |
| 15 (added 2026-12-15, evening) | 7af861377 | Relief, an option in Develop, off by default (plan item D4) | 2026-12-15 20:24 to 20:25, PC only (`rig-day7.md`, the install section) | `desktop-5a08dae8bbe8f782`; Pi as candidate 10 |

**Defaults that changed since day 2** (both installed and on main):
- **The four-shot gate measures each group from its own windows first.** `STREHL_PIXEL_SHIFT_OFFSETS`;
  off value `witness` (the gate of before). The owner's yes about 11:40 on 2026-12-12, accepting first
  renders 11 to 18 % slower on the CPU fold, the fallback path (`rig-day3.md`, "Candidate 5 installed";
  `gate-windows.md`, "The flip"). Installed with candidate 5. Effect: assembled groups 238 to 288 and
  one-shot planes 23 to 1 over six stacks; on 1 s stacks noise power halved (MEASURED,
  `gate-windows.md`).
- **A short stack is restored on a stored, screened fit of the same lens set-up.**
  `STREHL_RESTORE_STORED_WHEN_SHORT`; `=off` gives the eight-tile rule of before. The owner's yes on the
  night of 2026-12-11 (`restore-gear.md`, "R8. The flip"). Installed with candidate 2. Effect: stacks with
  1 to 7 usable tiles are restored (before: not restored); stacks with 8 or more keep today's bytes
  (VERIFIED). One subject, one lens; f/5.6 not tested against the screen (`docs/ARCHITECTURE.md`).
- **New and off:** `STREHL_FOLLOW_SMEAR=on`, a "moved while shooting" line from the capture checker;
  report only, no retake and no frame left out (`frame-blur.md`, round 5 onward).
- The desktop strips inherited `STREHL_*` variables from its renders, so a desktop render always takes
  the two defaults; their off values apply to `strehl stack` from the command line. `STREHL_FOLLOW_SMEAR`
  is the exception: a desktop started with it passes it to its checker. VERIFIED by reading
  `crates/strehl-ui/src/jobs.rs` (`remove_experimental_overrides`) and `capture-follow.rs` (`command`).

**The heating hold when the desktop that holds it is lost** (candidate 7; MEASURED on night 4,
`rig-night4.md`, "Part 2, item 1 recheck"; earlier on night 3 and day 3):
- A desktop that is closed runs the release itself on its way out, 3 to 5 s after the close (night 3,
  day 3). A desktop that is killed is released by its watchdog: about 3 s on night 4 (7 to 12 s on day 2).
- The host then shows the hold "unknown" with a notice that names Dismiss. The notice clears at the next
  confirmed release or on Dismiss.
- A stand or a Start over it puts the hold on again through the desktop now connected. A Start 1.0 s after
  the holder was killed applied a fresh hold and settled 120 s before the first frame; a Start over a
  healthy standing hold took the hold over and shot after 15.1 s (about 2 s of it the take-over, DERIVED).
- With no desktop that runs the hold, Start is refused at once (HTTP 409, 0 ms measured), and a scheduled
  stack waits up to 2 minutes for the holds, then fails with the reason (`rig-night3.md`, items 1 and 2).
- A PC that crashes outright leaves the heater at the hold's 15 °C until Strehl starts again on it (day 2;
  ARGUED).

**The furnace smears the frames** (rig night 4; independent review "stands, with stated limits",
`reviews/frame-blur.md`, "Sixth pass"): with the furnace running every frame of the beetle was deeply
soft, twice; frames read sharp again about 10 minutes after it stopped (between 8 and 12); the PC's
load and the lamp made no difference (MEASURED). What part of the furnace, and whether the stand or the
specimen moves, is not shown. The owner's hold settles 120 s; the reviewer would defend 15 minutes
after the furnace last ran. Details and limits: open item 1 below.

**Memory** (`rig-day3.md`, "The memory question"; MEASURED, one run each). A GPU render of the 52-plane
product stack peaks at about 42 GB private bytes and 24 GB working set on candidate 5, default and
`witness` alike (42.1 / 41.4 GB private). The build of 2026-12-09 (`desktop-bb08ab2446905786`) peaks at
43.2 GB private and 24.5 GB working set on the same stack: this is old behaviour. One cold GPU render
each, with other lanes possibly at work: 41.0 s on the 2026-12-09 build, 50.6 s on candidate 5. A hint,
not a timing.

**The new gate's timing** (the root's runs; the four logs are in
[gate-windows/root-timing/](gate-windows/root-timing/)). Arm A is `witness` (the gate of before), arm B
windows-first (set explicitly on the cut-4 build, which predates the flip; the default on the tip). Means
of three repeats unless marked; seconds; MEASURED. "Later render": one untimed warm-up per arm, then each
timed render reads its cache. "First render": a fresh cache for every render, as for a capture's first.

| Stack, fold | Cut 4, later render | Cut 4, first render | Tip, later render | Tip, first render |
| --- | --- | --- | --- | --- |
| Product, GPU | 19.9 -> 16.5 (-17 %) | 39.8 -> 41.5 (+4 %) | 21.8 -> 19.4 (-11 %) | 39.7 -> 42.2 (+6 %) |
| Product, CPU | 68.0 -> 64.7 (-5 %) | 89.6 -> 106.0 (+18 %) | 69.7 -> 66.1 (-5 %) | 93.5 -> 109.8 (+17 %), **one repeat each** |
| Case g, GPU | 14.5 -> 10.5 (-28 %) | 26.2 -> 22.2 (-15 %) | 15.3 -> 9.4 (-38 %) | **not run** |
| Case g, CPU | 33.4 -> 29.2 (-13 %) | 45.3 -> 50.3 (+11 %) | 34.8 -> 30.7 (-12 %) | **not run** |

- Cut 4: binary `4e3a77f19a49`, 2026-12-12 05:35 to 06:17, idle PC (`timing-gate3-warm.log`,
  `timing-gate3-cold.log`; byte-equal to `gate-windows/timing-root-2026-12-12-cut4-*.log`, which
  `gate-windows.md` cites).
- Tip: binary `6d62bff771cc` (the flip and one timing-script commit). The later-render run is complete
  (15:19 to 15:39, `timing-gate4b-warm.log`). The first-render run is **incomplete**: 8 of its 24 renders,
  stopped at 15:48 for low memory and not rerun (`timing-gate4b-cold.log`). The host load of the tip's
  runs is not recorded in the logs.
- The owner's "11 to 18 %" is the cut-4 first render on the CPU fold. The tip's one CPU pair (+17 %)
  agrees.
- **Not measured:** the week's whole cost on a capture's first render against the 2026-12-09 build, on an
  idle PC (open item below).

**Captures kept on C:** night 3 and night 4 added captures under `C:\strehl-scratch\impl\rig\caps\night3\`
(the beetle's four stacks, the survey moved off D:, the hold stacks) and `...\caps\night4\` (the most
smeared block, F-on 2, and the clean C7, plus journals). Not re-measured since day 2's 221 GB. None is a
library stack; the owner may keep or delete them.

## State of the machine and the rig at the end of 2026-12-11 (day 2)

(2026-12-13: superseded by the section above; kept as day 2's record.)

Read this first. Source: [rig-day2.md](rig-day2.md), "The owner's standing heating hold" to the end.

- **Rig, as found** (read back at 16:2x): camera plug off, lamp plug off, thermostat Heat, target
  21 °C. Host settings as the owner's: marks 55760 and 56780, step 8, error correction on (at most 2),
  managed power on, subject 22642.
- **Installed:** host `strehl-capture-headless` e899e438 (bridge `strehl-sony-ptp` fa00af42), desktop and
  receiver `desktop-1ad57166b2e10e96`. Their code is main's at 8eb96da28 (`integration.md`, "Day 2,
  closing"). The rig re-test of this build passed every step.
- **Managed power now survives a host restart** (MEASURED after the deploy and after a kill). With it
  on, a host that dies has the camera and the lamp cut: by the restarted host in about 6 s, or by the
  watchdog timer in about 19 s ([camera-safe.md](camera-safe.md), "On the real rig").
- **The owner's standing heating hold** (desktop side): during a capture it keeps the heater on Heat with
  a target of 15 °C; it settles 120 s, is capped at 90 minutes, and its release sets Heat 21 °C. If it
  fails, Start is refused. Files: `%LOCALAPPDATA%\Strehl\holds.json` with its programs in
  `%LOCALAPPDATA%\Strehl\hold-programs\` on the PC, and `/etc/strehl-capture/holds.json` on the Pi.
  It needs a desktop open: with none, a capture is refused, but only after the camera's warm-up.
- **Rollbacks kept:** host `deploy-pi.py 10.0.0.178 rollback --latest` (back to 9521f8a7; older
  backups named in `rig-day2.md`); desktop `desktop-rollback.ps1 -Backup Strehl-backup-20261211-pre-9b60`
  (or `-pre-fixed`, `-pre-acceptance`). **Before any rollback, remove both `holds.json` files**: the
  owner's hold needs this build.
- **The camera fault of day 1:** "USB write failed: -7" after a host kill. It was cleared by a power
  cycle before the morning (the plug read off at 10:15). The same fault came back on day 2 with the
  camera idle, so a download in flight is not its cause. Since `camera-safe` the host cuts the camera's
  power when it dies, and "Shut down camera" cuts a camera that does not answer.
- **Captures kept on C:** about 221 GB, the round's and the implementation's test captures, none of them
  library stacks: `C:\strehl-scratch\frontier\caps` (53 GB) and `C:\strehl-scratch\impl\rig\caps` (168
  GB, of which `day2\` is 63 GB). MEASURED at 16:27 (apparent size). The owner may keep or delete them.

## Lanes

Each lane's record is `<lane>.md` in this folder and its review is `reviews/<lane>.md`. The day-1 lanes
were copied here from `impl/integration` at 5f2e63495; the day-2 lanes and the integration's day-2
rounds are on main at 8eb96da28.

**Where the code is.** On main. The day-1 code stayed off main until the rig passed; the rig re-test of
2026-12-11 passed every step, and the root landed the code on main (8eb96da28) and left that build
installed under the owner's standing permission. Code of lanes still open (`restore-bright`,
`gate-windows`, `matched-fusion`, and `hold-state` after faa993d55) is on their branches, not on main and
not installed.

(2026-12-13.) Candidates 1 to 7 brought `capture-fixes`, `restore-gear`, `gate-windows`, `frame-blur`
and `hold-state` to its twelfth reading onto main (ad23627cc) and the installed build. Still off main:
`restore-bright` and `matched-fusion` (findings, not merged), `restore-gear` round 7 (a9954a254), and
`hold-state` after ef3d8a050 (bb1378353 and later). Rows below carry each lane's state on 2026-12-13.

(2026-12-15.) Candidates 11 to 14 brought `frame-blur` rounds 14 to 16, `step-thin`, `restore-short`,
`d6-gainmap`, `spot-tool` rounds 4 to 6 and `avif-exif` onto main (0482bbfcc); 13 and 14 were installed.
The rows of those lanes and of `integrate`, `docs`, `expose-long` and `rig-night5` are brought to
2026-12-15, and the day's lanes are added at the end.

| Lane | Item | Head | State |
| --- | --- | --- | --- |
| `d1` | D1 black holes in saturated lights | 7dfa11d6c | reviewed ACCEPT; on main, installed |
| `c6` | C6 storage admission | dc364b155 | reviewed, reworked by the reviewer, that rework re-reviewed (`rr-lanes`); on main, installed |
| `c5` | C5 lamp steadiness, lamp history, rung rule | f2a031db1 | reviewed ACCEPT WITH FIXES; on main, installed |
| `c8a` | C8 holds: the core | bd50bd33b | reworked, second review ACCEPT WITH FIXES; on main, installed |
| `p6` | P6 the filled blue rows | 1a0dc6162 | reviewed ACCEPT WITH FIXES; on main, installed |
| `c3c2` | C3 stillness from RAWs; C2 the measured step | e9dc36a33 | reworked, second review ACCEPT WITH FIXES; merged inside `c1`; its capture request fixed in `rr-lanes` |
| `c1` | C1 the exposure rule behind `plan.exposure` | c460a7740 | reviewed, reworked twice, re-checked (`rr-lanes`); on main, installed, off by default |
| `g1` | A run is read or removed only by its caller | d0444b072 | reviewed ACCEPT WITH FIXES; on main, installed |
| `x1` | X1 a lost graphics device; the one-plane hang (h1) | 1bff45d3c | two reviews ACCEPT WITH FIXES; on main, installed |
| `p4-proto` | P4 step 8: the prototype's failure (Python) | cf69738f7 | reviewed; merged inside `p4b` |
| `p4a` | P4 steps 1, 2, 6: group report, offsets, the rebuilt red | 396df021d | estimator reworked, second review ACCEPT WITH FIXES; merged inside `p4b` |
| `p4b` | P4 steps 3 to 5: the exact assembly | 7d72cc605 | bars 1 to 6 reviewed, guard re-checked; on main, installed, off by default |
| `c8b` | C8 steps 6 to 8 and what the reviews left | 2787e6e41 | reviewed twice; continued in `c8c`; on main, installed |
| `c8c` | C8 step 6: no unsettled baseline, held first; the trace's record name; a stale reminder | f37f66222 | reviewed inside `rr-final` (no review file of its own); on main, installed |
| `ctl` | Control operations for the new buttons, and an audit of the lanes' controls | 85a0acbd5 | reviewed inside `rr-final` (no review file of its own); on main, installed |
| `p4c` | Three group counts that disagreed in the desktop | 3c23a275b | reviewed inside `rr-final` (no review file of its own); on main, installed |
| `rr-integ` | Independent review of the integration's own code | abdaaba94 | ACCEPT WITH FIXES |
| `rr-lanes` | Independent review of reviewer-written reworks (c6, c1); the probe's capture path | 86eb3f406 | ACCEPT WITH FIXES |
| `linux` | First Linux build and tests of the host on the Pi; deploy and watchdog | 9c3b6fc84 | reviewed ACCEPT WITH FIXES; on main, deployed |
| `rr-final` | Final review of the late changes (p4b, p4c, c8c, ctl merges; the member offsets) | b70d8e2ec | ACCEPT WITH FIXES; fixes 9ace379d4, ae710d75a, 51fdee482 on main |
| `accept` | Default pixels, rule 51 timings, the desktop | 14e42d1e5 | part A PASS at 80907831b; part B done; see below |
| `pair` | The rendered equal-time pair (1 s at step 9 against 3.2 s at step 20) | 07ddeaac2 | done; NOT independently reviewed; one subject only |
| `rig` | Day sessions of 2026-12-10 | 8208094be | done |
| `rig-night` | Night session 1: the furnace at 1 s; session 2: on-rig acceptance | be8bb52d8 | session 1 done; session 2 stopped at 05:38 at d2 (`rig-session2.md`); the rest of the acceptance ran on day 2 in `rig-day2` |
| `docs` | Corrections to the research record, the plan and the specifications; the ledger rows | bfc6d01d2, then `impl/docs2` (61250d794), `impl/docs3`, `impl/docs4`, `impl/docs5` and `impl/docs6` | done to the evening of 2026-12-15; the documentation audit in `documentation-audit.md` |
| `integrate` | One branch for every reviewed lane | 7af861377 (candidate 15, its payload); main d54de24be (candidate 15) | day 1 closed at bb14d439c; day 2 below; candidates 1 to 7 in the morning's state section of 2026-12-13, 8 to 10 in the evening's, 11 to 14 in the morning's state section of 2026-12-15, 15 in the evening's |
| `camera-safe` | The host cuts the camera's power when it dies or the camera does not answer (rig failure d2) | b6bf79b5d | first review REWORK of one piece, second pass ACCEPT, third pass one case fixed (d52aa046d); rig-proven; on main, installed |
| `hold-state` | A desktop-run hold whose desktop was lost (rig failure d3): honest state, Release now, Dismiss | ba9b7af95 (final; code 576b37ee2, tests to dad1ba9c9) | DONE 2026-12-13: seventeen readings reviewed, the last "Yes: fit to install as candidate 8" (`impl/review-day2` 77c3147b0); in candidates 8 to 10, installed with candidate 10 on the night of 2026-12-14. One later-candidate item in the review's last section |
| `restore-bright` | Restoration refused on a well-exposed stack ("near clipping") | 55726ebd8 | a finding; round 1 reviewed ACCEPT WITH FIXES, round 2 (an evidence gate of mass 12) not reviewed; code not merged. `restore-gear` took the other route (a stored fit for short stacks) |
| `gate-windows` | Windows-first offsets for the default four-shot gate | 47650b6d8 (the flip); records 6b93fa99a | six review passes, the last "fit to install" (`reviews/gate-windows.md`); default on since the owner's yes of 2026-12-12; candidate 4, installed with candidate 5; on main. Final timing of 2026-12-13 (16:40 to 16:47): 12 GPU cells complete, 10 CPU cells not run for memory (state section) |
| `rig-day2` | Rig recovery, the final build, the rest of the acceptance, the settle curves, the owner's hold | 21c166ed2 (records on main from 636daf3ab and this branch) | done: every case of the acceptance run; d2 and d3 failed, were fixed in `camera-safe` and `hold-state`, and passed on re-test |
| `hold-picture` | What a heating hold is worth in a finished picture | 7e7716094 | done; NOT independently reviewed |
| `step-gap` | Whether a coarser step leaves thin structures soft between planes | 20077dd99 | done; NOT independently reviewed |
| `matched-fusion` | Plan steps 3 and 4, first round: P1, F1, F2 on green | 3dc8bcaa9 | CLOSED, "not now"; reviewed twice (`reviews/matched-fusion.md`); code not merged, record on main (`matched-fusion.md`) |
| `review-camera` | Review of `camera-safe` | d0878d38d | three passes (`reviews/camera-safe.md`) |
| `review-day2` | Review of `hold-state` | 77c3147b0 (day 2 f57e2cab0) | seventeen readings (`reviews/hold-state.md`); fixes a6453a463 and 79205455e on main; the last verdict "fit to install as candidate 8" |
| `review-restore` | Review of `restore-bright`, round 1 | ae68dee7b | ACCEPT WITH FIXES |
| `review-gate` | Review of `gate-windows`, rounds 2 to 5 | 88481bf50 (day 2 14776554e) | round 2: the gate ACCEPT, the two downstream fixes REWORK; round 3: ACCEPT; fourth to sixth passes on the one-render rework, the build identity and the flip; sixth: "the tip is fit to install" |
| `review-fusion` | Review of `matched-fusion`, two passes | f2209cb9d | the first harness not fit; the repaired harness sound with limits; F-A fails; matched fusion not worth engine work now |
| `capture-fixes` | Error correction went off on a late checker; Start refused only after the warm-ups | 58de44949 | reviewed ACCEPT WITH FIXES (fix f5183c0c7), the rework agreed (`reviews/capture-fixes.md`); candidate 1; on main, installed; rig-checked on night 3 (items 1, 2, 4) and night 4 (item 4) |
| `review-capture` | Review of `capture-fixes` | 9cbc5cd98 | ACCEPT WITH FIXES; second read "mergeable" |
| `restore-gear` | R1: the restoration without a cliff; short stacks on a stored, screened fit; then R3 | 785649051 with 883a319ed (candidate 2); lane 4625da459 | five review passes; the stored fit default on since 2026-12-11, on main, installed. Round 7 (`STREHL_RESTORE_JOINT_CHANNELS`) and R3 (`STREHL_RESTORE_TARGET=aperture`, code 0feb039fe), both off, **code on the branch, not on main**, neither reviewed. R3 parked on the owner's "i prefer today's in both crops". Records on this branch |
| `review-gear` | Review of `restore-gear`, five passes | 327727684 | fourth pass: mergeable and installable; fifth pass: the beetle (n1 the only still stack) |
| `frame-blur` | Frames smeared along one direction: a detector, the cost, the cause; a report behind a switch | 36103cbb5 (round 17); 752789444 in candidate 11 | rounds 1 to 13 as before (in candidate 8). Rounds 14 to 16 (night 5, the report on by default from 16 planes, its rule 51 timing) reviewed: "fit to install" and rules 51 and 53 to 55 met (`impl/review-blur` 4f29d757c, tenth to twelfth passes); on by default since candidate 11, installed with candidate 13. Round 17 (night 5's ordinary Start) not reviewed on its own; re-measured in `reviews/night6-analysis.md` |
| `review-blur` | Review of `frame-blur` | 4f29d757c (sixth pass 409c7a2d6 on main) | every frame of n2 to n4 smeared, not a share; merge behind the switch; the furnace result stands with stated limits; rounds 9 to 13 reviewed for candidate 8; rounds 14 to 16: default on from 16 planes stands, the 8 to 15 band stays behind the switch, the timing meets rule 51 (one table row corrected) |
| `rig-night3` | Night of 2026-12-11/12 on `impl/rig-day2`: candidates 1 and 2 installed, the hold and checker cases, the beetle's four stacks | 2f0375b28 (records) | done: items 1, 2, 4, 5 pass; item 3 not run; a stuck standing-hold record found (fixed in candidate 3); the beetle calibrated and four stacks taken |
| `rig-day3` | 2026-12-12 on `impl/rig-day2`: candidate 3 and its hold cases; candidate 5 (PC); the memory question | 2f0375b28 (records) | done: item 1 the refusal gone with one gap (fixed in candidate 7), items 2 and 3 pass; item 4 moved to night 4 |
| `rig-night4` | 2026-12-13 on `impl/rig-day2`, under the rig-day3 brief and ledger row: candidate 7, the hold recheck, the smear blocks, item 4 | 2f0375b28 (records) | done: the hold recheck passes; the smear result reviewed "stands, with stated limits" (`reviews/frame-blur.md`, sixth pass); item 4 ran with no retake |
| `expose-long` | Plan rank 3: 3.2 s at step 20 against 1 s at step 9 on today's build; a planner change behind `plan.exposure` | c7d1263f7 (reviewed 89b2e77dd, follow-up f0b5a15cf) | measured: level detail, noise power about 0.70 (the light's share); the old "third" was the old gate. Review `impl/review-expose` 8c6a7cfa7: "The answer stands, with limits." **Code on the branch, not on main** (off). The rung policy waits for the night of 2026-12-13/14. (2026-12-15.) Lane head d629ba5c7, review 4b3e2acc3: the planner "fit to merge behind `plan.exposure` (off)", not merged on the root's word; no exposure question of the kind asked is left (the product already exposes to full); open: the calibration inherits the camera's ISO, and an optional 8 s against ISO 400 pair |
| `review-expose` | Review of `expose-long` | 8c6a7cfa7 | stands with limits; detail 1.02 to 1.05 corrected to 0.99 to 1.01; glint loss not visible on display |
| `finish-export` | D5 reduced exports resized in linear light; D2 measured only | ec2fbef6f (reviewed 0c916b651) | D5 stopped, D2 not built (the architect, 2026-12-13). **Code on the branch, not on main** (`STREHL_RESIZE_ORDER`, off) |
| `review-finish` | Review of `finish-export` | e0ef1a822 | "Fit to merge behind the switch: yes." "Fit to offer the owner as the new behaviour: no, not yet." The plan's 6 to 8 % luminance loss is wrong |
| `p2-hits` | P2 photosite hits and dust islands; P3 step 0 | 8624fc673 | parked: `STREHL_SITE_HITS`, `STREHL_GROUND_ISLANDS`, both off; **code on the branch, not on main**; not reviewed. P3 step 0 run; P3 not built |
| `f3-focus` | F3 red and blue at their own focus | cace97928 | parked: `STREHL_COLOUR_FOCUS`, off; **code on the branch, not on main**; not reviewed; three acceptance lines fail |
| `f4-proto` | F4 hairs crossing detail behind them: prototype and crops only | 04f03e49f | closed: F4 not built (not visible at native scale; needs F1, stopped). No engine code; Python on the branch |
| `restore-plan` | The restoration's member-1 fallback (a regression since windows-first) | d3fc5c885 (code 741fca247) | reviewed "Fit to install tonight as part of candidate 9: yes" (`impl/review-plan` 2cf52b74d); in candidates 9 and 10, installed with candidate 10 on the night of 2026-12-14; `STREHL_RESTORE_MEMBER_FALLBACK` on, `=off` for before |
| `review-plan` | Review of `restore-plan` | 2cf52b74d | fit to install; one class of stacks may change (open list) |
| `spot-tool` | A by-hand dust tool in Develop: a click clears a dust dot on the keyed ground | 2dfa74b60 (round 6; code af4171ded) | rounds 1 to 3 in candidate 10. Round 4 (three open defects) fit to merge; round 5 not fit as it stood; round 6 (`--region-recipe` only for a real repair, `STREHL_REGION_RECIPE=always` for before; "discard these dots") "fit to merge, on by default: yes" (`impl/review-spot`); in candidate 13, installed 2026-12-14 |
| `review-spot` | Review of `spot-tool`, six rounds, and of `spot-flake` | 4d0d71a61 | round 1 found the rollback data loss, fixed in round 2; round 3 fit to install; round 4 fit; round 5 found that any recipe sent to the engine turns colour carry and the restoration off; round 6 fit, with minor defects listed (open list); spot-flake: the test change fit to merge |
| `rig-night5` | Night of 2026-12-13/14 on `impl/rig-day2`: candidate 10, the hold with the 900 s settle, ten beetle arms, two smear blocks | 9474e2be1 (records) | done: candidate 10 installed; hold lines passed except Stop during the settle, which released the stand (safe side); fifteen stacks kept (58.9 GB), analyses running. The settle change of 11:46 on 2026-12-13 is in `rig-night4.md`, last section. (2026-12-15.) Analysed by `frame-blur` (rounds 14 and 17), `expose-long` and `restore-short`; seven of the stacks kept. The installs of candidates 13 and 14 are recorded at the end of `rig-night5.md` (records 6c42d6e41) |
| `screen-rest` | Rule 57's screen of the plan's remaining items: which would show in a finished picture | eca345691 | reviewed twice (`impl/review-screen`); corrected answer: nothing left in the engine shows; D6 visible, D3 a small change, D4 a look; (R) occurs on short stacks. Records on main (4871f2353) |
| `review-screen` | Review of `screen-rest`; then of `d6-gainmap` | b273d4de1 | screen-rest: four findings corrected, then D6 in Edge and the site's tone map measured; d6-gainmap: the research, then four reads of the build, each "fit to merge behind its switch" |
| `d6-gainmap` | D6: one Web file for SDR and HDR screens (an SDR base with a gain map) | a329a1994 (code 743e5660b) | built behind `STREHL_GAIN_MAP` (off), with the desktop's "Both in one file"; in candidate 13, installed off. Owed: the owner's look at the check page, the rule 51 timing |
| `step-thin` | Fewer planes on the owner's stacks; then the planner behind `plan.step` | 432c753d3 | every second plane not told apart at native size, every third a small real loss; the final planner (0.6 of the width, a five-frame rule on `W / sqrt 2`, a 20-width span) "fit to merge behind `plan.step`, off" (`impl/review-step`); in candidates 12 (early) and 13 (final), off; one rig night owed before it is offered |
| `review-step` | Review of `step-thin`; second review of `restore-short`; review of the region-recipe survey | 2317f87dc | step-thin: seven reads, the last fit to merge off; restore-short: the five-frame rule and the 20-width span; the survey right, the lane's Web gain not confirmed |
| `restore-short` | Short stacks written unrestored with nothing said; then the region-recipe survey | f35d26bf6 (code 3fee5fa7e) | causes found, not a regression; the plain line on (`STREHL_RESTORE_SAY_WHY`, `=off` for before); `STREHL_RESTORE_SHORT_STAND_IN` off and documented unsafe; `STREHL_DEPTH_PEAK_FOCUS` off; in candidate 13, installed. The survey: the weevil and the golden beetle stacked without colour carry and restoration on 2026-12-05 |
| `review-short` | Review of `restore-short` | 528c1c515 | the plain line fit to ship after a wording fix; the stand-in to stay off; the owner's four stacks keep the restoration at every second plane |
| `spot-flake` | The dust tool's intermittent restart test | 40bfef7dd | the fault is in the test; the installed build loses no edits on that path (10 of 10 runs); the test fix on main at 74d1e89bb; reviewed in `impl/review-spot` 4d0d71a61, fit to merge |
| `avif-exif` | AVIF exports that ffmpeg can open | 8af1967c1 (code 690303a3c) | reviewed "fit to merge and to ship on by default"; in candidate 14, installed; `STREHL_AVIF_EXIF` on, `=off` for before |
| `review-avif` | Review of `avif-exif`, with an addendum | b60910fe1 (review 613f38f82) | fit to ship on; only HDR exports were blocked on the site's scripts; the addendum: two new photographs exported by candidate 14 reach the site's files by the README's steps |
| `site-sdr` | The site's SDR sizes from Strehl's own SDR export, on a monorepo branch | 9167dfda8 (record); site branch `site/sdr-from-strehl-export` 45575bb2, LOCAL, never pushed | four rounds; round 3 reviewed "fit to offer to the owner after one README change", made in round 4 (fe5e5c38); 45575bb2 adds a README note after candidate 14's install, in no record; nothing uploaded or published |
| `review-site` | Review of `site-sdr`, three rounds | 877c0a431 | fit to offer after named changes; then fit as it stands; then fit after one README change (the Madagascan flower beetle's source) |
| `rig-night6` | Night of 2026-12-15 on `impl/rig-day2`: the settle probe and two fan-off arms | 6c42d6e41 (records) | done: part 1 and the fan-off arms; part 2 (the step pair) not run; no install; the rig restored, Heat 21; seven captures kept (18.6 GB) |
| `night6-analysis` | The settle and the fan, from night 6's frames | b98c95c48 | proposed a 13-minute settle (overturned by its review); the fan: the data cannot tell |
| `review-night6` | Review of `night6-analysis` | ccada9c5f | keep 15 minutes; the fan bounded below the furnace aftermath's size; the lamp's first minutes a confound; night 5's soft start a ring-down of seconds |
| `relief` | D4: Relief as an optional control in Develop | 1a5433009 | three rounds; candidate 15, installed on the PC 2026-12-15; off by default, per photograph, `<name>.strehl-relief.json`; owed items in the open list |
| `review-relief` | Review of `relief`, three rounds | 6559dd833 | round 1 fit after named changes; round 2 fit after one change (the half save); round 3 "fit to merge and package, as an option off by default", the warning fix read by diff |
| `d6-timing` | The rule 51 export timings of the gain map's "Both in one file" | e08e2cc47 | done, 36 runs on the candidate 14 package; not independently reviewed; the switch stays off |
| `session-hold` | The heating hold kept between the stacks of a session | e1b356aad (round two) | reviewed "fit after named changes" (`impl/review-hold2` 5603d9109); in a fix round; not on main, not installed; the Pi payload changes |
| `review-hold2` | Review of `session-hold` | 5603d9109 | fit after named changes: a raised settle not waited; the PC asleep or off with a kept desktop hold; a Start whose warm-ups outlast the kept time; two wordings |
| `rig-day7` | 2026-12-15 on `impl/rig-day2`: the lamp's first minutes; the Start's ring-down; then candidate 15's install | ddea11a2b (records) | session 1 shot (14 blocks kept), a first look only, unreviewed; session 2 not run; the rig restored; candidate 15 installed on the PC at 20:24 to 20:25 |

Details, from the records:

- **`rr-final`** (`reviews/final.md`). The master is `8a3fde3a...` on the GPU fold, the CPU fold
  and after a forced device loss. On the demo host, a hold removed from the list while it is applied
  is still released: at capture end, on cancel, after a host kill (about 2 s later, by the watchdog
  helper) and in "Measure this hold" (tests 010452a63). A graceful Ctrl-C stop was not tried. The review
  covers `ctl`, `c8c` and `p4c`.
- **`accept`** (`accept.md`). With every switch off there is no measurable render cost on either fold or
  stack. Part B's first reading of +1.3 % on the scarab's GPU render pass was withdrawn on re-timing
  (before 34.20 s, after 33.97 s; the probe read-back first blamed moves 0.5 to 0.7 s between runs). The
  per-group record is written after the render pass. The desktop's update stage grew by about 0.15 ms a
  frame (flight 0.45 to 0.51 ms before, 0.61 to 0.72 ms after; plan 0.69 against 0.82 ms); the
  smoothness gate passes; the cause is not found (ruled out: the snapshot clones, the inspector's scroll
  area, the new per-frame polls, the strip's second layout); the next step is a sampling profiler. For
  information: the exact assembly costs 2.3 times the render pass and stays off.
- **`rig-night`** (`rig-night.md`, `rig-session2.md`). Session 2 passed a1, a2, b1, b2, b3, c1, c4 and
  d1; d2 failed (the camera faulted after the host kill); e was partial; the rest was not run that night.
- **`rig-day2`** (`rig-day2.md`). e, c3, g, f, c2, g2 and d4 passed; d3 and d2 failed and passed on the
  re-tests of the fixed builds (696f7c774, then 9b60eddc4). Also measured: a dense stack (151 planes at
  step 4), two settle curves after a furnace run, a held and a furnace-running stack for `hold-picture`.
- **`integrate`** (`integration.md`). Day 1 closed at bb14d439c: host tests 184 (both configurations),
  desktop 1813, the product stack's master `8a3fde3a...`; the full check set (CLI 606 passed plus the base
  line's 13 private-corpus failures) ran at 80907831b. Day 2 at 9b60eddc4 (code 9f312011b), the installed
  build: host tests 214 in both configurations (one known wall-clock test failed once at 4.05 s against
  4 s and passed on reruns), desktop 1817, clippy and fmt clean, the Pi and Linux builds without warnings;
  the engine unchanged (master `8a3fde3a...` at 625fc01b4). MEASURED.
- **`pair`** (`pair.md`). Not independently reviewed. One subject; a second is owed. Control (c) was not
  run: the quarter-shutter RAWs no longer exist.

Specification files are in `docs/proposals/2026-12-image-quality-frontier/`. Each lane's brief is in `briefs/`
(later lanes were briefed in their prompts).

## For the owner on 2026-12-13

(Evening of 2026-12-13: superseded by "For the owner on the evening of 2026-12-13" above.)

### Decided from the night of 2026-12-11 to 2026-12-13

1. **Short stacks are restored on a stored fit** (the owner's yes on the night of 2026-12-11; default on,
   installed with candidate 2).
2. **The four-shot gate reads each group's own windows first** (the owner's yes about 11:40 on
   2026-12-12, accepting first renders 11 to 18 % slower on the CPU fold; default on, installed with
   candidate 5).
3. **The hold fix on the rig and the smear test after 02:30 with the beetle left as it is** ("sure" and
   "yeah", 2026-12-12; `rig-day3.md`, `rig-night4.md`).
4. **Candidate 7 to main** (the root, 2026-12-13): installed on both machines, rig-checked, on main as
   ad23627cc.

### Open on 2026-12-13

Each with its evidence label and source.

1. **What smears the beetle's frames: the furnace, reviewed "stands, with stated limits".** Rig night 4
   shot blocks of 8 to 24 groups at one focus on the beetle (`rig-night4.md`, Part 3). The independent
   review re-measured the kept blocks from the RAWs (`reviews/frame-blur.md`, "Sixth pass", on
   `impl/review-blur` 409c7a2d6). Established, in the reviewer's words: "On night 4, turning the furnace
   on smeared every frame of the beetle badly, twice, and the frames came back sharp about 10 minutes
   after it stopped. With the furnace held off, the PC's load and the lamp made no difference." MEASURED:
   128 of 128 frames shot with the furnace running are deeply soft (Qa 0.37 to 0.40 against still
   frames); by a point measure the image moves about 7 photosites along about 87 degrees (near the
   sensor's y) during each exposure. Nothing is built on it. The review's limits:
   - Three running periods only: a one-minute natural call, one run the lane forced, and a natural call
     the lane then forced. The set-point change, burner, blower and warm air coincide: burner against
     blower against air is not shown, nor stand against pinned specimen (block R was not shot).
   - 79 of 824 frames are soft with the furnace idle for over 12 minutes, 36 of them in block A3, 53
     minutes after the last run. Unexplained (MEASURED / UNVERIFIED).
   - "Still from about 10 minutes" rests on two series and one point; the boundary lies between 8 and 12
     minutes. The reviewer would defend waiting 15 minutes after the furnace last ran. "Worst 5 to 8
     minutes after the stop" is suggestive only (one series).
   - The rig record's 72 degrees is an artefact of a spectral fit outside its range for smears this long.
     Both nights smear close to the sensor's y axis; direction does not separate their causes. This
     withdraws the disagreement with lane `frame-blur`'s 93 to 95 degrees.
   - The furnace is the leading candidate for night 3's n2 to n4, not proven: night 3's call times are
     inferred, and A3 shows a mild softness without it. Lane `frame-blur`'s last word on the cause
     ("cannot be told; the onset fits furnace activity", ARGUED) stands for night 3.
   - The rig lane's reference was C7's first group only, about 1 % low against all of C7; where "still"
     lies is uncertain by about 0.03, and the mild verdicts sit inside that.
   - The report (`STREHL_FOLLOW_SMEAR`) spoke on F-on 2 (20 of 24 planes) and was silent on C7 and F-on 1
     (8 planes each, under its 16-plane floor) and on item 4 (40 planes). The other blocks were deleted
     before a replay, block A among them. It is built for the running furnace, not for a mild post-run or
     idle softness, and does not clear one.
   - For the owner: the heating hold settles 120 s; the reviewer would defend 15 minutes after the furnace
     last ran. Which to use is the owner's choice.
2. **The beetle story as the reviews leave it** (`reviews/frame-blur.md`; `frame-blur.md`, round 3).
   Not "15 to 23 % of frames smeared in three stacks": every frame of n2 to n4 is softer along y than
   n1, 358 of 392 under the still range on an absolute measure (MEASURED); the lane's detector catches
   0.44 of them. A continuous vibration whose strength wanders, not independent events (ARGUED from
   MEASURED). Retaking the better of two whole groups recovers 0.10 / 0.03 of the loss, as a random pick
   does (MEASURED).
3. **The smear report's default.** Its conditions are only partly met (`reviews/frame-blur.md`, third to
   fifth passes; night 4): silent on one still 40-plane stack under load, not on three stacks of 16 planes
   or more on two subjects; it spoke on a 24-group furnace block at one position, not on a stack shot
   just after a furnace call; it keeps up under load (no check past 15 s live; replay 0.41 s a plane
   median, the smear measure 0.016 s). Not met: the line does not stay with the capture in the library,
   the desktop and the render use different rules, `finals` is not taken from the groups the stack uses,
   and a stored record is not checked against the capture's current planes.
4. **The live-view stillness recorder registered almost no frames**: 1 of about 125 a run on the
   beetle's setae, so it cannot tell still from shaken there (`rig-night4.md`; MEASURED).
5. **Block R, a rigid surface, was not shot.** Nothing but the beetle is reachable by focus; a slide swap
   needs the owner's hands. Stand against specimen stays open (`rig-night4.md`).
6. **The late-retake seam was not checked.** No retake happened in item 4's 40-plane stack under load,
   and a requested retake of a passing plane is skipped by design ("its newest try passed"), so no seam
   could be made (`rig-night4.md`, item 4; MEASURED).
7. **The hold, after candidate 7.** bb1378353 (a silent check puts the hold on again with a full
   settle, by its `on_fail`; and the review's four points) was reviewed "fit for a later candidate"
   (`impl/review-day2` 3249d2adb) and is not integrated; its author is on the review's open points
   (`impl/hold-state` f2a4cec86, not reviewed). The fourteenth reading's open points: a failed release
   reads as a lost desktop; 81.9 s to the first shot when the check is dead; the unconfirmed path is now
   dead code; a release can come before a later refusal.
8. **Restoration round 7** (`STREHL_RESTORE_JOINT_CHANNELS`, off by default; outcome "change nothing";
   stopped) is on `impl/restore-gear` a9954a254 only, not on main and not independently reviewed. The
   root decides on it (`integration.md`, "Candidate 7 for main").
9. **The week's cost on a capture's first render** against the 2026-12-09 build is not measured on an
   idle PC. One cold GPU render each, other lanes possibly at work, read 41.0 s and 50.6 s (state
   section). The tip's first-render timing is incomplete (8 of 24 renders).
10. **The stored restoration fit's limits** (`docs/ARCHITECTURE.md`; `restore-gear.md`): one subject and
    one lens; the screen's limits fitted to that subject; the stored value 5 to 13 % above the DERIVED
    physical cutoff; f/5.6 not tested against the screen; R1's sweeps (S1, S2) not run; the record lives
    in the engine cache, not with the capture; `strehl session` has its own empty store.
11. **Windows-first leftovers** (`gate-windows.md`; `reviews/gate-windows.md`): the capture checker
    journals the witness only, so a capture's first render pays the windows estimator; skipping the
    witness rerun where the offsets did not change (490 of 514 groups) is not done.
12. **The capture-fixes end wait** can reach about 6 minutes at a stack's end when checks are behind
    (`capture-fixes.md`, 9.4; DERIVED); not seen on the rig.

Carried from the day-2 list below, unchanged: 2 (the longer exposure), 4 (the step), 8 (a PC crash
leaves the heater at 15 °C), 9 (matched fusion, closed "not now"), 10 to 18. Item 5 (the furnace) now
has night 4's reviewed result (item 1 above). Item 3 (the restoration's eight-tile cliff on the scarab) is
softened: a stack that falls under eight tiles is now restored on a stored fit.

**Closed since day 2:** day-2 item 1 (the default gate: decided, default on); item 6 (error correction
goes off only when the checker is silent for 60 s; rig night 3, item 4, went off 86 s after the desktop
closed, and night 4's loaded 40-plane stack kept it on); item 7 (Start with no desktop is refused at once:
rig night 3, item 1); the smaller point on a takeover's restore token (the fifth to eighth hold readings).

## For the owner at the review after step 2

(2026-12-13: superseded by "For the owner on 2026-12-13" above; kept as day 2's lists.)

### Decided on 2026-12-11

1. **The heater is held during every capture.** The owner's words, relayed by the root: "definitely hold
   heater during every capture". Built as the standing hold above (`rig-day2.md`).
2. **The owner prefers the render that uses all four shots**: he preferred the windows-first side in
   the A/B crops of 2026-12-11 (relayed by the root; no record holds the owner's words; the crops are in
   `gate-windows/`).
3. **The code is on main and the build stays installed.** The root landed it (8eb96da28) and left the
   build installed under the owner's standing permission, after the rig re-test passed.

### Open

Each with its evidence label and source.

1. **The default four-shot gate.** Windows-first (the default gate reading the windows estimator) is
   sound and accepted, behind its switch, off byte-identical. On 1 s stacks, end to end with the
   restoration on: detail 1.020 / 1.059 / 1.124 of today's in the first three rings and noise power 0.39
   to 0.57. The restoration's tiles and decision equal today's on eight stacks. Lateral colour judged in
   camera colour is better on the 1 s stacks (B5 red 0.04 / 0.09 px at mid-field / corner down to 0.01
   / 0.03) and within 0.03 px elsewhere; in output colour it is a wash (worst, case g's red 0.22 px
   worse at the corner with blue 0.15 px better). MEASURED by the lane, VERIFIED by its review
   (`gate-windows.md`, round 3; `reviews/gate-windows.md`, "Second pass"). Not a default yet: (1) it
   borrows today's restoration plan by running today's whole path first, about a second render, and the
   lane is making it one render; (2) a rule 51 timing is owed; (3) then the owner's word. Today's witness
   reads 1.28 to 1.32 times too high and refuses good groups.
   - **A finding, and its own open point:** today's lateral-colour refinement measures on single-shot
     demosaiced planes, which already copy green, so it has been cancelling most of the shipped profile's
     correction (red -465 ppm; the net applied correction about -36 ppm on B5). Harmless for those planes;
     the few truly assembled planes of such stacks are left nearly uncorrected, about 1 px at mid-field
     (MEASURED by the lane and the reviewer, agreeing with the profile; the 1 px DERIVED, not
     inspected). The reviewer's earlier lateral-colour objection is withdrawn: it was measured in output
     colour, which mixes channels.
2. **The longer exposure.** At equal capture time the 3.2 s arm has level detail only with the restoration
   off on both arms (1.01 to 1.04 over both pairs). The restoration is refused on 3.2 s scarab stacks for
   lack of unclipped evidence: mass 4.5 against a threshold of 12 (`restore-bright.md`, round 2, not
   reviewed). The pair's "a third of the noise" was mostly the 1 s arm's groups folded as one shot: once
   every group is assembled the 3.2 s arm carries 0.72 to 0.77 of the noise power, about the light's 0.7
   (`pair.md`, "The exact assembly"; MEASURED). C1 as built cannot lengthen at base ISO (plan section
   14.1). A second subject is owed.
3. **The restoration's decision is fragile on the scarab.** Every 1 s render ran on exactly 8 tiles, the
   minimum, and the evidence mass of those stacks is 11.1 to 11.4, just under the proposed 12
   (`restore-bright.md`; MEASURED).
4. **The step.** Step 20 keeps thin structures within 3.4 % at the worst phase; the 5 % line is crossed
   between step 20 and step 40; the measured-step rule is about twice as careful as 5 % needs (DERIVED)
   (`step-gap.md`; not independently reviewed).
5. **The furnace.** In its first two minutes it costs 5 to 12 % of mid-band detail; in its steady phase a
   1 s frame keeps only 0.12 to 0.18 of it. After it stops the detail is back within 5 % in 2 to 5 minutes
   and within 2 % in 18 to 28 (two runs, one position; cause not established). A stack in its first two
   and a half minutes kept 96 % of mid-band and 91 % of the finest detail (`rig-day2.md` part 3,
   `hold-picture.md`; MEASURED). The hold's settle of 120 s covers the 5 % level only.
6. **Error correction goes off when the desktop's checker is late on a loaded PC**: once, by 1 to 2 s
   against the host's 15 s limit, with highlight groups queued ahead of a base group (`rig-day2.md`, step
   8; the load as the cause UNVERIFIED). Error correction is also off for a capture with no desktop open.
7. **Start with the desktop closed is refused only after the camera's warm-up** and the lamp, though the
   host knows at Start that no desktop runs the hold (`rig-day2.md`; MEASURED; VERIFIED in code).
8. **A PC crash during a capture leaves the heater at the hold's 15 °C** until Strehl is started again:
   the thermostat offers no timed hold (`rig-day2.md`; ARGUED; the thermostat's service read MEASURED).
9. **Matched fusion: not now** (lane closed). The cheap arm A8 was dropped. The full arm with the
   noise-limit gate fails criterion 0 on the repaired harness: flat 0.95 against a bar of 0.85 and an
   oracle of 0.70, rough 1.34, dim 1.09, unequal planes 3.11. On the plant, true plane variances fix the
   unequal row (3.11 to 0.88); true depth helps dim (1.09 to 0.77) and rough (1.34 to 1.20) but hurts
   flat (0.95 to 1.13). A perfect estimator takes about 30 % off the finest band's error, a third of its
   noise power, not half. P1 (one level per plane) works on both folds behind its switch. Later only
   depth-guided, after the depth product and the plane variances exist and a real subject is shown to
   hold enough noise-limited fine detail (`matched-fusion.md`, "Conclusion" and round 3;
   `reviews/matched-fusion.md`; MEASURED on a plant).
   - **F-A's noise unit, built on the injected model, reads about twice too high for the lifted
     planes**: on real stacks the typical lifted coefficient reads 0.43 to 0.61 of the noise unit; the
     in-focus mean of 32 to 70 comes from a tail of edges and glints (`matched-fusion.md`, round 3,
     question 1; MEASURED by the lane, not reviewed). The
     restoration's gate reads the same injected model, so it may be affected too (ARGUED, not measured).
10. **The desktop's update stage grew by about 0.15 ms a frame**, cause not found (MEASURED, `accept.md`):
    rule 51 asks for the owner's acceptance or a profiler round.
11. **The exact assembly (P4)** is off: it cuts noise but measures softer after the restoration, which
    gates on one frame's modelled noise.
12. **C1** cannot lengthen an exposure at base ISO (plan section 14.1).
13. **D1 beyond holes:** pixels on glint rims change by at most one eight-bit code, not visible
    (`accept.md`).
14. **The ground key and dim violet glints (D1):** a key by connection to the ground is a new item.
15. **The lamp check in every calibration (C5):** built, off by default; it adds twenty frames.
16. **Plug holds made in the UI** can address any plug of that model on the network, for up to 24 h.
17. **The captures kept on C:** about 221 GB (top section), to keep or delete.
18. **Five leftover demo-host processes** from the c8a review (IDs 82716, 82684, 76932, 69404, 31332) wait
    for the owner's word; two used about two thirds of a processor each on day 1 (`accept.md`).

Smaller open points: the stillness probe's text never says when the engine refused a member
(`reviews/final.md`); `demoted_noise::folded` is still a process-wide map, behind a default-off switch;
"Measure this hold" gives a false "worse" on the control's short arm in session 1's re-read
(`rig-session2.md`); the unexplained shake at 01:09 to 01:13 on 2026-12-11 (`rig-night.md`); X1's stated
limits (the heartbeat counts only CPU work, so a healthy render slowed by a slow disk can be wrongly
called stalled, and it cannot see a hang that keeps spinning; `reviews/x1.md`); on a hold takeover the
first desktop's restore token is never run (`reviews/hold-state.md`; the owner's script releases to Heat
21 °C whatever the token, ARGUED from `rig-day2.md`); an extension tube fools a probe record's "same
conditions" test; capture is about 40 % slower per plane when the PC is fully loaded (one observation);
the owner's `capture-lens-memory.json` had its lamp times rewritten by test instances on 2026-12-10 and
corrected by the root.

Closed on day 2, from the day-1 list: the rest of the on-rig acceptance (run, with d2 and d3 fixed and
re-tested); the host that left a faulted camera on (`camera-safe`); the desktop dying with a hold applied
(its watchdog releases in 7 to 12 s, MEASURED three times, and a lost hold can be released or dismissed);
managed power lost at a host restart (now kept; whether error correction, the plan step and the subject
survive was not re-checked); "the install waits for the owner" (installed). The furnace and the rendered
pair are carried forward in items 2 and 5.

## The contract for every lane

1. **Read first:** `AGENTS.md` of this repository (binding, including the list of sources never to
   open), then your item in its specification file, then the records it cites if you need them. The
   specification is the authority. Where it is wrong or cannot be met, say so in your record and take
   the conservative reading. Do not widen your scope.
2. **Your tree.** The root has made you a git worktree at `C:\strehl-scratch\impl\wt\<lane>`, on a
   branch named `impl/<lane>`. Work only there. Your shell starts in the main checkout
   (`C:\dev\blog\death-of-software\projects\strehl`) and returns to it between commands, so begin
   every shell command with `cd /c/strehl-scratch/impl/wt/<lane> &&` (or use `git -C` and absolute
   paths), and read and edit files only under your worktree's path. Never change a file in the main
   checkout. Commit with scoped commits (`git commit -F <message file> -- <paths>`; never `git add
   -A`). Never push, never merge into `main`, never touch another lane's branch. The root merges. Your
   brief is `experiments/frontier-impl-2026-12-10/briefs/<lane>.md` in your worktree.
3. **Switches.** Every new behaviour sits behind a switch that is off by default, and off is
   byte-identical to the commit you started from: prove it with the master's SHA-256 on at least one
   stack, GPU fold and CPU fold (`STREHL_GPU_FOLD=off`), wherever your change can reach the engine. The
   exceptions are the bug fixes the plan names as such (D1, C6, X1).
4. **Evidence.** Every claim comes with the command actually run and its exit code. Labels: MEASURED,
   VERIFIED, DERIVED, ARGUED, UNVERIFIED. Controls first: before a gate, a test or a metric is
   trusted, show an input that makes it fail.
5. **Builds and tests.** Never `cargo -q`. Use `--locked`. Look for "Compiling" to know the edited code
   was built. Capture the exit code before any output filter. For each crate you touch: its tests,
   `cargo clippy --locked -p <crate> --all-targets --no-deps -- -D warnings`, `cargo fmt -p <crate> --
   --check`. Set `CARGO_BUILD_JOBS=8`: other lanes are building beside you.
6. **The machine.** The owner's Strehl window is running (process `Strehl`; it is the capture
   receiver). Never close, restart or attach to it, and never kill a process you did not start. No
   installs. No performance timings: the `accept` lane runs them alone.
7. **The rig.** No lane touches the camera, the lamp, the heater or the capture host on the Pi,
   except the `rig` lane. Host code is tested with unit tests and the fixtures in the tree.
8. **The GPU.** One GPU job at a time across all lanes. Before a render or a GPU test:
   `mkdir C:\strehl-scratch\impl\locks\gpu.lock` (it succeeds only when free), write your lane's name
   into `owner.txt` inside it, and remove the folder when the job ends, also when it fails. If it is
   held, wait and try again every 30 s. If it is older than 45 minutes, report that to the root
   instead of breaking it.
9. **Data.** `D:\StrehlCaptures` is the owner's library: read only. The round's kept test stacks are in
   `C:\strehl-scratch\frontier\caps`: read only too (`captures.json` there and
   `experiments/frontier-2026-12-10/rig.md` say what each is). Isolate alignment maps with
   `STREHL_WARPMAP`; never write into a capture folder. Scratch goes in
   `C:\strehl-scratch\impl\<lane>\` and nowhere else; delete it before your final report (one explicit
   `Remove-Item -LiteralPath` per folder) and keep what the record cites inside the repository. Leave
   your worktree's `target` folder; the root removes it after the merge.
10. **Desktop work** is exercised in the real UI with the control helper (`docs/desktop-control.md`,
    `scripts/strehl-control.py`, its `screenshot` command), in an instance you start from your own
    build, never the owner's. If a second instance cannot run safely beside the owner's, say so and
    stop there. The owner's taste: square, ruled, instrument character; no generic rounded look;
    smoothness matters and is measured.
11. **Equipment features** have an automatic path, a by-hand path with no driver, and nothing that
    assumes a piece of equipment a user may not have. Nothing of this house's set-up is named in the
    product.
12. **Additive interfaces.** Journals, settings and report files gain fields; existing fields are not
    renamed or removed. Other lanes are adding fields beside yours, so keep each change small and
    local, and describe every new field, switch and public function in your record so the lanes of
    the next wave can use them.
13. **Your record:** `experiments/frontier-impl-2026-12-10/<lane>.md`, committed on your branch. What
    was built (files, switches, defaults), the commands and their results, the specification's
    acceptance lines with pass, fail or not run for each, what is not done and why, risks. Plain
    words, short sentences.
14. **Your final message to the root:** at most 200 words. Worktree path, branch and head commit;
    acceptance lines passed, failed, not run; anything that needs the architect's decision. No file
    dumps.
15. **Decisions.** A design choice inside your item: make it and record it. A choice that changes
    what the owner sees, a default, a file format or another lane's code: do not make it; put the
    question in your final message.
16. **Shell.** Windows 11, PowerShell and Git Bash. Write scripts and commit messages to files; do not
    rely on heredocs with apostrophes. `python -X faulthandler` for native crashes.
