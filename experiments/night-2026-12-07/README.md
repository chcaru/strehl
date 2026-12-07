# Night of 2026-12-07: the owner's greenlit list, built in lanes

Owner, 2026-12-07 ~01:30, before bed (answers to the root's list of what was left):

> 1. yes, do anything you need past 3:00am with the butterfly on the rig -- i haven't moved it.
> 2. agree, option (b)
> 4. yeah, time it, but sounds like it might be worth it. not everyone using strehl has follow.
> 5.1. yep. 5.2. sounds good.
> 5.3. sounds good. why is that an OR? warm up is fine if needed. should show in the UI/UX
> (does just being on actually warm it up -- does it need to be taking images?). nine sentinel
> frames is fine -- should be an option, default on if results show it's worth it.
> 5.4. sounds good. 5.5. sounds good. -- would be good to tackle this tonight then. 5.6. sounds good.
>
> ... proceed. practice good hygeine, commit and push to origin/main incrementally as you finish
> work. clean up temporary/test files, build caches ... disk space is limited. you can use the rig
> for whatever you need. you can install and update both the rig/controller + my local strehl
> install ... complete the work entirely. this includes checking performance on accepted items and
> then optimizing performance if needed. default on once optimized if the increase is within a
> reasonable amount (5-15% increase, aim for lower, if possible -- more requires my sign off).
> don't use the rig until after 3:00am though ... my heater can come on at any time ...

The items are those of the survey `docs/proposals/2026-12-improvement-opportunities-2.md`
(section 1 and 15.1) and the stacking-performance plan's Q13
(`docs/proposals/2026-11-a7cr-stacking-performance-plan-2.md`, "Q13").

## Lanes

Each lane is one agent in its own worktree. The root (orchestrator) owns the main checkout,
the rig schedule, installs, and this file's lane table.

| Lane | Items | Record |
| --- | --- | --- |
| rig | 5.1 the rig evening on the butterfly (aperture stack, breathing sweep GA5), 5.3's measurements (does being on warm the camera, or only capturing; the walk law; sentinel value) | [rig.md](rig.md) |
| capture | 5.2 V5 + A29 (stopped-down focus offsets), 5.3 product half (warm-up clock and rule in Capture, sentinel planes V3 as an option), 5.4 C1 (one capture program the host runs) | [capture.md](capture.md) |
| drift | 5.3 engine half: A25, A26 (the time/drift law as a placement prior) | [drift.md](drift.md) |
| glints | 5.5 E14 (glints as their own layer): premise first on compact-glint subjects, build if it holds | [glints.md](glints.md) |
| desktop | 5.6 X1, X8, X15, X17 | [desktop.md](desktop.md) |
| q13 | 4 Q13 (group checks on the device): time first, then build | [q13.md](q13.md) |
| gs3 | 5.5 continued: E14's premise failed on both subjects (glints lane), but the scarab render draws compact glints at about 1.9x their own-focus area; the specular plan's GS3, a glint layer weighted by the measured surface depth | [gs3.md](gs3.md) |
| root | 2 option (b): archive the uncompressed RAWs under `D:\personal\macro` losslessly; integration, installs | this file |

## Protocols every lane follows

**Worktree.** `git worktree add C:\strehl-wt\<lane> -b night/<lane> origin/main`. Never edit the
main checkout `C:\dev\blog\death-of-software\projects\strehl` (the root uses it). Build in the
worktree's own `target`. Scratch only under `C:\strehl-scratch\night\<lane>` (never delete
`C:\strehl-scratch` itself or `C:\strehl-scratch\night`).

**Disk.** D: is nearly full (75 GB free at 01:40). Write nothing to D: except what the rig's
receiver writes. C: had 549 GB free. Delete caches, renders and masters as soon as they are
measured. At the end: `git worktree remove`, delete the worktree's `target`, and your scratch.

**Commits.** `git commit -F <msg> -- <paths>` only (never `git add -A`, never a bare commit).
Push incrementally: `git fetch origin && git rebase origin/main` (your own unpushed commits only)
then `git push origin HEAD:main`; never force. Audit with `git show --name-only`. End every
message with the two trailer lines the root gives you.

**Host quiet (rule 51).** Timings run only while holding `C:\strehl-scratch\night\locks\host-quiet.lock`
(create it atomically with your lane name and the time; at most 45 minutes; delete it after).
Before starting any build, test or render, every lane checks for that file and, if another lane
holds it, waits (poll every 60 s). Before timing, also confirm no other `cargo`, `rustc` or
`strehl*` process runs apart from the installed receiver, and that `Wow.exe` is not running.
Record host load with every timing.

**Rig.** Only the lane holding `C:\strehl-scratch\night\locks\rig.lock` touches the Pi, the
camera, the lamp, the bench scripts or the thermostat; a Pi deploy counts as rig use. The root
grants it. Never before 03:00. The thermostat protocol is the rig lane's alone.

**Shipping (AGENTS "Shipping performance", rule 51).** Build behind a default-off switch;
prove the quality claim with a failing control first; time both folds (GPU and
`STREHL_GPU_FOLD=off`) with `STREHL_FOLD_TRACE=1` against the same build with the feature off.
Default on if the cost is within 5 % (owner: up to 15 % acceptable, aim lower); over 15 % stays
off and is reported for the owner. A default that moves the byte-freeze is re-baselined with
attribution (the switch off reproduces the old hash), as in `1029e7647`.

**Evidence.** Label MEASURED / VERIFIED / DERIVED / ARGUED / UNVERIFIED; give the command run.

**Installs.** The root installs the desktop and deploys the Pi at the end, except the capture
lane, which may deploy the Pi host while holding the rig lock.

## Root: option (b), the macro library's uncompressed RAWs archived (2026-12-07 02:05)

The owner chose (b): archive the uncompressed ARWs under `D:\personal\macro` losslessly, and
leave the camera-compressed ones and coffee-bean (the byte-freeze's input) as they are. The
photograph library (`C:\Users\chris\Pictures\Strehl`) was already compressed but for one
`result.tiff`, recompressed with Deflate and the predictor (188 -> 142 MB, pixels identical,
every tag kept).

VERIFIED: 1,560 ARWs over 50 MB in `couch-fibers-cpl`, `dry-erase-marker-head-cpl`,
`flat-fields\flat-fields`, `flat-fields\subject-focus-sweep-{no,with}-cpl`, `flat-on-ruler-cpl`,
`highly-angled-ruler-mm-cpl` and `tweezers-cpl` became `<name>.ARW.straw` (format 2) beside them,
each original deleted only after `strehl-raw-archive verify` reproduced its SHA-256 and size;
244 s; 97.8 GB of originals. D: free 75 -> 132 GB. MEASURED on samples first: camera-compressed
ARWs would save only 8-16 %, so they were left. `strehl_raw::is_raw_path` takes archives, so
stacking these folders works as before; research examples that list `*.ARW` themselves
(`m123-null-radius`, the `defect-*` examples on `flat-fields`, `build-demosaic-truth` and
`defect-geometry-verdict` on `tweezers-cpl`) need `strehl-raw-archive restore --output-dir`
first. Script and per-file log with every original's SHA-256: [root/](root/).

## Outcome

| Lane | Result | Default |
| --- | --- | --- |
| rig | idle-on warms like capturing; f/8 beats f/5.6 on the butterfly; GA5 fails its gate; sentinels not worth it by default | n/a |
| capture | C1 program, warm-up rule, sentinels option, focus follows aperture; Pi deployed | warm-up on (0.2 px/min), sentinels off, aperture offsets on |
| drift | a time law gains nothing in placement | nothing built |
| glints | E14 premise refuted on two more subjects; found glints drawn at ~2x area | nothing built |
| gs3 | depth-weighted glint layer, 2.12 -> 1.04 (scarab), 1.23 -> 1.04 (butterfly), +0.5..3.0 % | on |
| desktop | X1, X8, X15, X17 | on (depth map and highlight report written by desktop renders) |
| q13 | group checks on the device, exact; first renders 16-30 % faster | on (`auto`) |
