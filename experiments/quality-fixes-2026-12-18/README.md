# Quality fixes of 2026-12-18: the first build round from the quality hunt's log

Status: in progress. The root session keeps this file. Each lane keeps its own record beside it.

## The owner's words

The quality hunt ended with a log (`docs/proposals/2026-12-quality-hunt-log.md`) and six questions. The
owner answered on 2026-12-18 at about 09:15:

> 1. restack, sure, go for it. maybe after your fixes?
> 2. not sure, i'll check later.
> 3. yes.
> 4. yes.
> 5. what is this? i don't understand.
> 6. sure.

Read against the questions: (1) re-stack and export the published pictures again, after the fixes; (2)
the monitor's colour management waits for the owner; (3) build the four fixes; (4) prototype a fix for
the veil behind a switch; (5) the stereo product is not decided, nothing is built for it; (6) renew the
camera host's pairing key.

Later, on the evening of 2026-12-19 (times as the root recorded them):

> what's the depth window?
>
> yes, install it.

(about 20:45: the second is the yes to candidate 21's install)

> depth window, go.

(about 20:50)

> yeah, flame fix automatic on such stacks.
>
> please always just install new candidates if strehl isn't open and im not using -- most of the time
> while you're building.

(about 21:40)

The PC was restarted at about 22:20 on 2026-12-19 at the owner's request. Three lane agents were lost;
two lanes were continued by fresh agents from their records.

On 2026-12-20 the root put three questions, each with its recommendation: build the veil prototype
(yes), stop the depth window (yes), keep today's hue curve (keep). The owner answered at 07:20:

> agree.

Later on 2026-12-20, answering the root's questions, the owner wrote these (only these words of the
owner's from that day are recorded here):

> you can use the rig.

(the first sentence of that line)

> please always delete old backups moving forward.

> they're local network, right? if so, it's fine to keep.

> you can change the heating program as you need per your suggestion

(the last at about 11:35, per [qf-rigsessions.md](qf-rigsessions.md) section 7.7)

## Lanes

| Lane | Log entry | What it builds | Switch |
| --- | --- | --- | --- |
| `qf-gate` | Q13 | A gain term in the four-shot group check, engine and device mirror | Off by default until timed and reviewed; off is byte-identical |
| `qf-preload` | Q12 | The read-ahead shelf cannot deadlock at the end of the fold | None: scheduling only, output bytes equal today's |
| `qf-cutoff` | Q16 | A restoration cutoff that does not move between renders of one capture | Off by default; off is byte-identical |
| `qf-veil` | Q15 | A prototype against the veil at a depth step | Off by default; off is byte-identical |
| `qf-survey` | Q7 | The close-up calibration survey finishes | None: a fault fix, no setting |
| `qf-key` | (the key incident) | A plan, then on the root's word the renewal of the camera host's pairing key | Not product code |

The root decides defaults after the reviews and the timings. A lane does not turn its own switch on.

Later steps, run by the root: one independent review for each lane; integration into a candidate build;
rule 51 timings with the owner away; a rig pass for Q7; the owner's word before any install; then the
re-stack and export of the published pictures (Q1).

## The contract

The contract for every lane in `experiments/frontier-impl-2026-12-10/README.md` (section "The contract
for every lane") holds, with the project's `AGENTS.md`. Read both first, then your entry in the log, then
the records that entry cites. In the contract read `experiments/quality-fixes-2026-12-18/` for the
record's folder, and take your brief from the root's message. The points below add to it or change it.

- **Your tree.** A worktree at `C:\strehl-scratch\impl\wt\<lane>` on branch `impl/<lane>`, based on main
  `f145d884d` (the commit that added this brief; it first named its parent, `71403c444`). Work only
  there. Begin every shell command with a `cd` into it, or use `git -C` and absolute paths. Never
  change a file in the main checkout. Never push. The hunt's prototypes and tests are on local
  branches `impl/qh-*` (read them with `git show <branch>:<path>`); its records, scripts and small
  tables are on main under `experiments/quality-hunt-2026-12-18/`.
- **Show it before building it in (rule 57).** A fix for a picture defect comes with a native crop pair
  from a finished picture at the owner's settings: the defect today, and the same place with the fix.
  Crops of about 400 px or smaller, the same display transform in both, origin and size in the file
  name, a line for each in `captions.txt`. Keep them under
  `experiments/quality-fixes-2026-12-18/<lane>/owner-pairs/` (`git add -f` for a PNG).
- **Controls first.** Before a test, a gate or a measure is trusted, show an input that makes it fail.
  Each log entry names its control. A fix that passes only its own author's check is not done: say what
  a reviewer should attack.
- **Data.** `D:\StrehlCaptures` and the owner's library are read-only: never write into them and never
  create a link into them. Night 11's captures in `C:\strehl-scratch\impl\rig\caps\night11\` are the
  round's controls and are read-only too (its `README.md` and `captures-night11.json` say what each set
  is; do not list the `caps` folder above it). Outputs, caches and maps go under
  `C:\strehl-scratch\impl\<lane>\`. Isolate command-line alignment with `STREHL_WARPMAP`. Never render
  against the product's default cache.
- **The owner's settings and keys.** Under `%LOCALAPPDATA%\strehl` a lane may open only
  `develop-presets.json`, `export-presets.json` and `projects.json`, as copies in its scratch folder.
  `capture.json`, `holds.json`, everything under `hold-programs`, and the folder
  `%LOCALAPPDATA%\StrehlCaptureReceiver` hold keys or credentials: do not open, copy, print or hash
  their contents. Names, sizes and times only. Lane `qf-key` has its own rule in its brief.
- **Test instances.** A desktop, host or receiver that reads the owner's settings could switch the
  house heating. Every instance a lane starts uses a scratch `--capture-settings` file that the lane
  wrote itself (never a copy of the owner's), a scratch library, cache and state, and a scratch
  `LOCALAPPDATA`. Never start the installed Strehl. The owner's window (process `Strehl`, the capture
  receiver) is never closed, restarted or attached to.
- **The rig.** No lane touches the camera, the lamp, the plugs, the thermostat or the capture host on
  the Pi unless the root's brief assigns it. Host code is tested with unit tests and fixtures.
- **Renders.** Set `STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=2048` (a smaller value hangs on
  night 11's captures today: that is Q12, and only lane `qf-preload` renders below it),
  `STREHL_PYRAMID_WORKERS=2`. GPU fold unless the test is of the CPU fold. One render at a time across
  all lanes: put a ticket file named `<UTC time>-<lane>.txt` in `C:\strehl-scratch\impl\locks\queue\`,
  wait until it is the oldest, then `mkdir C:\strehl-scratch\impl\locks\gpu.lock` with your lane's name
  in `owner.txt` inside; remove both when the job ends, also when it fails. A render may start only
  with 33 GB of memory available and the owner away: the probe
  `powershell -NoProfile -ExecutionPolicy Bypass -File C:\strehl-scratch\impl\root\idle.ps1` shows
  `idle_s` of 300 or more and `wow=0`. Stop a render under 10 GB available. Wait for the owner to be
  away with background waits of a few minutes; do coding, builds and tests meanwhile.
- **No timings.** No lane measures speed. The root runs rule 51 timings alone, with the owner away.
  Builds and tests may run at any time.
- **Quiet flag.** Start no build, test, render or desktop while
  `C:\strehl-scratch\impl\locks\quiet.flag` exists.
- **Cargo.** Never `-q`. `--locked`. Capture the exit code before any output filter. Look for
  "Compiling" or "Checking". The lean environment: `CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`,
  `CARGO_PROFILE_DEV_DEBUG=line-tables-only`. For each crate touched: its tests, clippy with
  `-D warnings`, `cargo fmt --check`.
- **Processes and the PC.** Stop only processes the lane started, by id. Never sleep, lock, log off,
  restart or shut down the PC.
- **Sources never opened.** The list in `AGENTS.md` (GPL, LGPL and AGPL code). Web requests carry no
  detail of the owner or the project.
- **Disk.** Keep the lane's scratch under 25 GB. Delete renders and caches once their numbers are in the
  record (one explicit folder for each delete, never the `C:\strehl-scratch` root; look at the target
  first). In git keep crops and small tables only, under 15 MB for a lane. Leave the worktree's `target`
  folder: the root removes it.
- **Commits.** On the lane's branch with `git commit -F <message file> -- <paths>` (`git add -- <path>`
  first for a new file). Write message files with the Write tool, a new file name each time. No
  `git add -A`, no bare commit, no history rewrite. Sign with
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- **Documents.** Plain words, short sentences, British spelling, no em dashes, no "we", one final
  newline, lines of about 104 columns.

## The record and the hand-back

The record is `experiments/quality-fixes-2026-12-18/<lane>.md` on the lane's branch: what was built
(files, switches, defaults), the commands run with their exit codes, each control with pass, fail or not
run, what is not done and why, the risks, and what a reviewer should attack. Evidence labels: MEASURED,
VERIFIED, DERIVED, ARGUED, UNVERIFIED.

The final message to the root is at most 200 words: worktree, branch and head commit; controls passed,
failed and not run; what is kept on disk; anything that needs the architect's decision. No file dumps.
A choice that changes what the owner sees, a default, a file format or another lane's code is not the
lane's to make: put the question in the final message.

## Outcome

Written on 2026-12-19 by lane `qf-records` from the records named in each item; every statement is the
record's, with its label. The brief above is left as it was, apart from the base in "Your tree". The
quality hunt's log carries the same outcomes under its entries, and the round's new findings as Q34 to
Q62 (`docs/proposals/2026-12-quality-hunt-log.md`, section 11). The section was brought up to date
later the same day ("Since the first pass", "The replacement and two more lanes", then "Candidate 21,
the depth window and the last replacements") and on 2026-12-20 ("Candidate 22, the fifth picture and
three more lanes", then "The owner's agreement: the depth window, the hue and the veil", then "The veil
prototype, the rig sessions and the step test", then "The light steps and the next two
lanes") and on 2026-12-21 ("Candidate 23 and the close-up capture plan", then "The close-up's preflight
on the PC") and on 2026-12-22 ("The finished close-up, four picture lanes and two host lanes"); the
findings now run to Q85.

### The lanes

- **`qf-gate` (Q13): a gain term in the four-shot group check.** A change of light between a group's
  members no longer reads as "offsets unmeasurable"; a member outside 0.870 to 1.15 of member 1's light
  is refused as "the light changed between exposures", with a retake. On four whole captures (514 base
  groups) 2 groups change verdict, each right by its frames; on the scarab's ladder four changed groups
  are right and one rung (plane 57) is doubtful (MEASURED). It costs nothing measurable on either fold
  (MEASURED, rule 51). Reviewed by `qf-review-gate`. **In candidate 20 and on by default.** Records:
  [qf-gate.md](qf-gate.md), [reviews/qf-gate.md](reviews/qf-gate.md), [integration.md](integration.md)
  sections 11 and 12.
- **`qf-preload` (Q12): the read-ahead shelf cannot hang a render at the fold's end.** The shelf closes
  at the fold's end and counts its budget exactly; the review added that only files a decode takes are
  read ahead, so camera RAWs are not. Night 11's product at 512 MiB, the configuration that hung on
  candidate 19, finishes with candidate 19's master (MEASURED); every arm rendered is byte-identical,
  the four-shot CPU fold at the lean limits included (MEASURED). Reviewed by `qf-review-preload`. **In
  candidate 20, no switch.** Records: [qf-preload.md](qf-preload.md),
  [reviews/qf-preload.md](reviews/qf-preload.md), [integration.md](integration.md) sections 3 and 11.
- **`qf-cutoff` (Q16): a steady restoration cutoff.** Switched on, green's cutoff over the full stack
  and its two halves moves 2.8 % instead of 10.6 %, but the close-up is restored harder (designed noise
  rise x6.45 against x4.15) and the green-gold scarab is written unrestored (MEASURED); no difference is
  seen on the close-up and a faint one on the scarab (ARGUED). Off is the base byte for byte on both
  folds (MEASURED). Reviewed by `qf-review-cutoff`: safe to merge as off; as built, not to be turned on.
  **In candidate 20 behind `STREHL_RESTORE_STEADY_CUTOFF`, off, not offered in the desktop.** Records:
  [qf-cutoff.md](qf-cutoff.md), [reviews/qf-cutoff.md](reviews/qf-cutoff.md).
- **`qf-veil` (Q15): a prototype against the veil at a depth step.** A reasoned negative: four arms
  behind `STREHL_DEPTH_STEP`; the best takes a tenth off the veil and adds blotches on the glittering
  weevil (MEASURED). The review corrected the cause (about two thirds of the light enters through the
  base level, the rest through levels 4 and 5), ran its own experiment, also negative, and named the
  route: a front layer on a coherent depth surface, about 6 to 9 days. Reviewed by `qf-review-veil`.
  **Record only**: the code is not merged and is kept as
  [qf-veil/prototype.patch](qf-veil/prototype.patch). Records: [qf-veil.md](qf-veil.md),
  [reviews/qf-veil.md](reviews/qf-veil.md).
- **`qf-survey` (Q7): the close-up calibration survey finishes.** Rig day 12 part 1 confirmed it (three
  passes, widths 120.2, 116.1 and 117.7 units); part 3 refuted the lens-memory path (the cluster split
  at whole-unit spacings, the fall-back read 146.3 and then 167.0, and the lens memory carried each
  reading on); the fix (a run grown by its own median gap, a sparse fall-back never remembered and
  never coarsening the step, a cap on the default path) held in part 4: every survey read its dense
  cluster, widths 111.0, 108.6 and 118.9 (MEASURED). Reviewed by `qf-review-survey`, with checks of
  each later commit. **In candidate 20, no setting.** Records: [qf-survey.md](qf-survey.md),
  [reviews/qf-survey.md](reviews/qf-survey.md), [rig-day12.md](rig-day12.md).
- **`qf-key`: a plan to renew the camera host's pairing key.** The plan was read from the code and a
  script written. The review fixed five defects that could leave the host down or the two sides on
  different keys, and four smaller ones, tested against a stand-in only (VERIFIED there; the real Pi
  UNVERIFIED). Reviewed by `qf-review-key`: ready to run after the root's three checks. **Record and
  script only; the renewal has not been run.** Records: [qf-key.md](qf-key.md),
  [reviews/qf-key.md](reviews/qf-key.md).

Lanes added during the round:

- **`qf-aperture` (ledger `quality-fixes-aperture-closeup-2026-12-18`): which aperture at the
  close-up.** From rig day 12's aperture series: f/7.1 carries more fine detail in the frames but is
  equal in a finished picture; f/5.6 and f/6.3 lose 10 to 18 % of the middle bands in the frames, and
  f/5.6 keeps the loss in the finished picture (0.80 to 0.88 of f/8 with restoration off), visibly
  softer on the glints and scale edges; f/11 is plainly softer (MEASURED; what the eye sees ARGUED).
  Reviewed by `qf-review-aperture`. **Record only.** Records: [aperture-closeup.md](aperture-closeup.md),
  [reviews/qf-aperture.md](reviews/qf-aperture.md).
- **`qf-apcompare`: the calibration's aperture comparison repeats.** 17 RAWs an arm, an error from the
  frames, the standing aperture kept within the error, words that follow the rule. On the rig (rig day
  12 part 3) all three passes kept f/8, and the readout, the summary and the Plan row agreed (MEASURED);
  in 337 replays the review never saw f/5.6 or f/11 chosen on real frames. Reviewed by
  `qf-review-apcompare`. **In candidate 20, no setting.** Records: [qf-apcompare.md](qf-apcompare.md),
  [reviews/qf-apcompare.md](reviews/qf-apcompare.md).
- **`rig-day12`: the rig passes.** Part 1 the survey, part 2 the aperture series (330 RAWs), part 3 the
  aperture comparison and Stop on the real host, part 4 the survey after the cluster fix. Every
  restore read back equal; the heating was never held (MEASURED). **Record only.** Record:
  [rig-day12.md](rig-day12.md).
- **`integration`: candidate 20.** The reviewed lanes merged with no hunk resolved by hand; with every
  new switch off its masters equal candidate 19's on the GPU fold and, at the lean limits, the CPU fold;
  rule 51 timings; the package `desktop-0af176782e80c7dc` (MEASURED). No Pi payload: the host keeps
  candidate 16's programs. Record: [integration.md](integration.md).

### Since the first pass (later on 2026-12-19)

- **Candidate 20 installed on the PC** (01:41 to 01:51, on the owner's word): `desktop-0af176782e80c7dc`,
  9 of 9 files equal to the package's receipt, both version lines read back, the receiver running from
  the new files; candidate 19 kept as the roll-back `Strehl-backup-20261219-c19-desktop-ba170de2daa14c26`
  (MEASURED). No Pi payload. Record:
  [install-candidate-20-record.md](install-candidate-20-record.md).
- **The pairing key renewed** in the same session, the reviewed script's first real run (stamp
  `20261219-014807`): both sides on the new key, the old refused, the host answering the PC's settings
  (MEASURED). 220 scratch copies of the old key were deleted; the renewal's own backups, which hold the
  old key, are kept for a roll-back. Same record, section C.
- **What differed from the steps** (that record, "Differences from the steps"): the root's quiet flag
  was absent, because another lane's render was to be left running; putting the host's plan back after
  the service restart needed the camera powered for about 13 s (no lamp, no capture, no live view),
  since a disconnected host takes no plan; the receiver was started a second time, because the first
  start sat inside the install agent's tool job object; a different read-only helper (`inst20.py`) read
  the owner's files. The restart also made the host forget its run counter and the runs it had named.
- **`qf-restack` (Q1, Q4): the published pictures stacked and exported again** with candidate 20,
  outside the library. Every fresh file has no black pits and every re-stacked one no zipper or grid
  (MEASURED). Reviewed by `qf-review-restack`: butterfly, green scarab and glitter weevil safe to
  replace; dragonfly safe with a caveat (a multicoloured cluster about 10 x 12 px inside one fused
  glint; its cyan glints are the colour the camera measured, the published white a clip); the
  green-gold scarab safe from its 12-05 capture, its ladder arm not yet (green speckle beside the
  stripe, found in candidate 19 too). The Web size, the artist tags and the ground key need the
  desktop. **Nothing replaced: the owner has been asked.** The review's four lines in
  `crates/strehl-raw/Cargo.toml` (its diagnostic) are not on main. Records:
  [qf-restack.md](qf-restack.md), [reviews/qf-restack.md](reviews/qf-restack.md).
- **`qf-veil-surface` (Q15): the veil's route, step 0 and one further attempt.** Step 0 (a depth
  surface, a matte and a composite, outside the engine) reported every pass line met. A fresh review,
  `qf-review-veil-surface`, refuted it: over the close-up's whole frame the composite acts in 53 wrong
  regions, with black voids at glints in 11 of them; the engine design was undersized; build not
  funded (MEASURED). One bounded round 2, judged by the review's audit scripts unchanged, failed its
  lines narrowly: no void and nothing changed outside the targets on five subjects, hairs kept, but the
  eye still 16 / 10 / 8 % above its own frames at 8 / 16 / 24 px from the edge against a line of 8 %
  (MEASURED). Routes priced (DERIVED): automatic, depth-bin sums on the device, 12 to 18 days plus 2
  for the criterion; by hand, a Develop brush with a region re-fold, 7 to 9 days. **Parked pending the
  owner's answer; records only**, no code merged. Records: [qf-veil-surface.md](qf-veil-surface.md),
  [reviews/qf-veil-surface.md](reviews/qf-veil-surface.md).
- **A new lane, `qf-fusion`**, works on the two fusion faults the re-stack's review found (the ladder's
  speckle and the dragonfly's cluster); its row is in the milestone ledger.

### The replacement and two more lanes (later on 2026-12-19)

- **Two pictures replaced.** The green scarab and the glitter weevil were re-stacked and exported in the
  owner's library through the installed desktop, 04:00 to 04:31; each master equals the desktop master
  the review passed, and nothing was overwritten (MEASURED). The desktop's masters differ from the first
  reviewed ones only by the restoration's stored cutoff, which depends on the history of the owner's
  engine cache. Records: [qf-restack.md](qf-restack.md) "The replacement",
  [reviews/qf-restack.md](reviews/qf-restack.md) section 6.
- **A heal spot for the dragonfly.** One Develop heal over the cluster, tested in scratch, removes its
  colour and leaves a smooth oval seen at three times; it is kept for the owner's word
  ([qf-restack.md](qf-restack.md) "A dust spot on the dragonfly's cluster").
- **`qf-fusion`: reviewed negative.** The lane's fold knee (`STREHL_HIGHLIGHT_FOLD_KNEE`, off) masks the
  ladder's speckle; the review (`qf-review-fusion`) found the cause in the input-range clamp half
  engaged, violet and dimmer glints as the knee's costs, and no narrow repair of the cluster (MEASURED).
  **Record only**: the code is kept as [qf-fusion/fold-knee.patch](qf-fusion/fold-knee.patch). Records:
  [qf-fusion.md](qf-fusion.md), [reviews/qf-fusion.md](reviews/qf-fusion.md).
- **`qf-hdrneg` (Q20): reviewed, not a gain.** `STREHL_HDR_CURVE_NEGATIVE=odd` is correct as code and
  off byte-identical, but farther than today from a hue-and-chroma-keeping reference in the mid-tones on
  every picture measured, and it whitens the dragonfly's real cyan glint cores (MEASURED; review
  `qf-review-hdrneg`). Not offered to the owner. **Record only**: the code is kept as
  [qf-hdrneg/curve-negative-odd.patch](qf-hdrneg/curve-negative-odd.patch). Records:
  [qf-hdrneg.md](qf-hdrneg.md), [reviews/qf-hdrneg.md](reviews/qf-hdrneg.md).
- **`qf-pinned` (Q17)** is built (`2036fe231`) and in review; its record comes with its review.

### Candidate 21, the depth window and the last replacements (afternoon and evening of 2026-12-19)

- **`qf-pinned` (Q17): in candidate 21, off by default.** `STREHL_HIGHLIGHT_PINNED_HUE=lift` raises a
  colour clipped in every rung only to the level of the site's unclipped colours. On the 12-05
  green-gold scarab it removes the pink-violet patches and the green flames along the specular stripes,
  with thin blue-violet rims at a few stripe edges as its cost. The review (`qf-review-pinned`, after
  the lift fix) found it ready, and that render fit to replace the published file (MEASURED). Off is
  byte-identical; the Checks sentence names captures clipped in every rung. The switch is not offered
  in the desktop, so its measured cost (the later render 16.4 s off against 18.7 s with `lift`, main fold
  +0.6 s) is not shipped. Records: [qf-pinned.md](qf-pinned.md),
  [reviews/qf-pinned.md](reviews/qf-pinned.md).
- **Candidate 21** (candidate 20 plus `qf-pinned`): its night session in units finished at 19:32 with
  every identity equal ([integration.md](integration.md) sections 25 and 26); final desktop
  `desktop-b03534778d92b0f1`; merged to main as `f332aaa10`. **Not installed**: the owner has not been
  asked yet (the root's account).
- **The depth window.** The fusion review's global plane window (a diagnostic, kept as
  [reviews/qf-fusion/window/plane-window.patch](reviews/qf-fusion/window/plane-window.patch)) removed
  the ladder's speckle band and took the dragonfly's cluster from 1.53 to 0.28 (MEASURED;
  [reviews/qf-fusion.md](reviews/qf-fusion.md) "A depth window"). Lane `qf-depthwin` built a per-place
  window on the GPU fold: it met two of its six lines and failed four (the pink patch returns, the
  cluster only reduced, thin structures across a depth step softer, one line by a mis-chosen
  statistic). That report is the author's and **not reviewed**. **Record only**: the code is kept as
  [qf-depthwin/depth-window-code.patch](qf-depthwin/depth-window-code.patch). Record:
  [qf-depthwin.md](qf-depthwin.md). The root's decision on the owner's yes: the veil and the depth
  window are parked as the priced main candidate for the next round (10 to 13 days, no guarantee).
- **The last replacements** (on the owner's "yes, yes, yes." of about 14:10): the dragonfly
  re-stacked with one heal spot and exported (14:18 to 14:27; master equal to the reviewed
  `754588422a1482eb`), the butterfly exported again with the accepted seeded ground key (14:32 to
  14:37); nothing overwritten (MEASURED, [qf-restack.md](qf-restack.md) "The dragonfly and the
  butterfly"). With the green scarab and the glitter weevil of the night, four pictures are replaced.

### Candidate 22, the fifth picture and three more lanes (evening of 2026-12-19 to 2026-12-20)

- **Candidate 21 installed on the PC** at 20:46 on 2026-12-19, on the owner's "yes, install it." (the
  root's account). The install agent's read-only checks are
  [rig-day12/inst21.py](rig-day12/inst21.py); the record taken from that lane names no roll-back copy.
- **`qf-pinned-auto` (Q17): the engine chooses the flame fix per frame, on by default.**
  `STREHL_HIGHLIGHT_PINNED_HUE=auto` takes the lift path on a fused frame whose companion holds one or
  more photosites at its pin in its shortest fused rung, and the off path exactly otherwise. Built
  because the desktop removes inherited `STREHL_*` variables, so `lift` could not be used from it; the
  owner said yes to the fix being automatic. The threshold was first 256 photosites; the review's
  ruling lowered it to one. Records: [qf-pinned-auto.md](qf-pinned-auto.md),
  [reviews/qf-pinned.md](reviews/qf-pinned.md) "The auto value".
- **The review of the auto value** (`qf-review-pinned-auto`): ready for integration per frame at one
  photosite; off by path and by bytes where nothing pins; the decision pure of fold, cache and journal
  (MEASURED and VERIFIED by reading). It read the lane's threshold commit `61de4d866` but did not build
  or render it (it rendered the threshold through its own review switch: on the ladder, 8 planes lifted
  and the master unchanged). Still owed by the review: its third cache-history arm (stopped, not run)
  and its renders at the lane's final head. The integration session re-proved those identities on the
  package. Two minor points are new log entries: Q63 (the count reads member 1 only) and Q64 (under
  `auto` the highlights line still says `lift`).
- **Candidate 22** (candidate 21 plus `qf-pinned-auto`; merges `532011974` and `5bbe6e093`, main
  `0a8c6eb6e`), build `desktop-524da95a7efa3939` ([integration.md](integration.md) sections 27 to 32,
  MEASURED):
  - every identity equal: the 12-05 scarab `704a43aa...` under `auto` and `3e15e96f...` under `off`,
    the 12-06 ladder `6816d8d2...` with 8 of 135 planes lifted, the dragonfly, weevil and green scarab
    as candidate 21; the four-shot CPU fold at the lean limits; a scratch desktop's re-stack takes the
    lift path and gives `704a43aa...`;
  - rule 51: the typical stack equal within the noise (later render 18.8 against 18.9 s on the repeat,
    first render 45.8 against 45.5 s); the 12-05 scarab pays the lift, +0.8 s later render (16.1
    against 16.9 s) and +0.9 s main fold;
  - smoothness: 5 of 5 capture pairs, 4 of 5 develop pairs (one p99 zoom frame), no regression shown
    (ARGUED for that pair); peak memory equal;
  - **installed on the PC** at 03:49 on 2026-12-20 under the owner's standing word, with no Strehl
    window open and the machine not in use; candidate 21 kept as the roll-back
    `Strehl-backup-20261220-c21-desktop-b03534778d92b0f1`. The root verified the installed programs
    against the package by SHA-256 (the root's account). No Pi payload.
- **The fifth picture: the green-gold scarab replaced** through candidate 22's installed desktop, 03:51
  to 04:05 on 2026-12-20 by the lane's record, with no switch set. The library master equals the lane's
  scratch prediction bit for bit (`3f079b9d...`) and is not `704a43aa...`, because the run took the
  stored fit of the butterfly's capture from the owner's store, as the product does (Q60). The lane's
  measures, fixed before the master existed, pass: flames nearer the fix in 97.1 % of 103 tiles, ground
  corners equal, no speck tile (MEASURED). One violet place of about 91 px remains, which no arm of the
  pinned lane changes; the two violet patches inside the white specular are gone. Nothing was
  overwritten. **The published set of five is complete.** Record: [qf-restack.md](qf-restack.md) "The
  green-gold scarab replaced".
- **`qf-reliefrace` (Q58): fixed in test code**, merged as `ddf0decfb`. The test pins the field it
  asserts on; parallel tests sharing the cache of eight fields had evicted it (VERIFIED by a
  deterministic control). The lane's counts: base 19 of 300 and 12 of 150 full runs failed, fixed 0 of
  400 (MEASURED); the root's re-run of the lane's binaries: base 7 of 100, fixed 0 of 250. Found and not
  fixed: an empty-slot eviction race in the field cache (Q65; only a slower update). Record:
  [qf-reliefrace.md](qf-reliefrace.md).
- **`qf-chroma` (Q14): stopped at the restart, interim and unreviewed.** `STREHL_CHROMA_FILTER=guided`
  removes the lent colour (dark side x0.93 to x0.99 of the raw arm) but raises the temporal colour noise
  x1.5 to x2.2 and the colour speckle (x3.6 moth, x12.4 weevil), and moves glint cores; `guided-dark`
  fails by construction (MEASURED by the author). A negative on its own lines so far. No owner pairs
  made; a CPU-fold off identity owed. **Record only**: the code is kept as
  [qf-chroma/chroma-filter-code.patch](qf-chroma/chroma-filter-code.patch). Record:
  [qf-chroma.md](qf-chroma.md).
- **In work, records to come** (the root's account): `qf-depthwin2`, the depth window in the fold,
  stage one, on the owner's "depth window, go.", with a review of the prototype beside it; and
  `qf-huekeep` (Q57), reviewed as fit to show the owner as a comparison, not as a default, with a
  clamped form in work.

### The owner's agreement: the depth window, the hue and the veil (morning of 2026-12-20)

- **The auto value's review closed** (`0838d25f9`; renders 04:04 to 04:22, MEASURED). Its third
  cache-history arm gives `3e15e96f` (off, unset, off: `3e15e96f`, `704a43aa`, `3e15e96f`), and the
  lane's final head `7bf9dd1db` gives `704a43aa` on the 12-05 scarab. The verdict stands. What the
  section above lists as owed by the review is done; the smaller GPU's binding limit stays open.
  Record: [reviews/qf-pinned.md](reviews/qf-pinned.md) "The auto value", section 7.
- **`qf-depthwin2`: the depth window in the fold, a reviewed negative, stopped** on the owner's
  "agree.". The work is on the dragonfly's glare near glints, judged against a line of 0.60 of today's
  light:
  - with the fused-cell rule at every level, no split, extent or depth source takes the in-fold window
    below about 0.86 (0.859 to 0.942; MEASURED);
  - without the rule at the coarse levels it reaches 0.315, with 96 blue and 87 magenta components
    (MEASURED by the lane and the review alike);
  - the review: not sound as a per-coefficient fold window in any form measured;
  - a blend of two folds in pixel space, with a mask made before the fold, reaches 0.515 with 3 blue
    and 0 magenta components, but does not pass line 7b (+2.99 codes) or the noise tail (MEASURED). It
    costs a second GPU fold and a 723 MB master (DERIVED). It stays on record as a priced option, not
    built.

  **Record only**: the code is kept as
  [qf-depthwin2/depth-window-stage-one-code.patch](qf-depthwin2/depth-window-stage-one-code.patch).
  Records: [qf-depthwin2.md](qf-depthwin2.md) section 7, [reviews/qf-depthwin.md](reviews/qf-depthwin.md)
  sections 5.7 and 7 (the review also covers the first prototype, `qf-depthwin`).
- **`qf-huekeep` (Q57): shown, today's curve kept, lane closed.** Round 3's
  `STREHL_HDR_SHOULDER=hue-light`, capped at the peak, turns the dragonfly's glint cores 0.50 degrees
  (today 12.78), changes no pixel under white and no SDR file, and keeps the over-peak count at today's
  (MEASURED). The review (`qf-review-huekeep`) found the build and pairs fit to show, form A (one file,
  side by side) first and form B for flipping. Its costs: the brightest glint cores paler than today's,
  and the dragonfly's cores about a tenth brighter (median 1.10, p95 1.34) (MEASURED). Not verified:
  anything on a display, and which hue is the specimen's own colour. The owner saw the pairs and keeps
  today's curve. **Record only**: the code is kept as
  [qf-huekeep/hue-light-code.patch](qf-huekeep/hue-light-code.patch). Records:
  [qf-huekeep.md](qf-huekeep.md) (pairs in `qf-huekeep/owner-pairs-r3/`, forms A and B, with captions),
  [reviews/qf-huekeep.md](reviews/qf-huekeep.md).
- **The veil (Q15): a model study done, a CPU prototype agreed.** The picture is night 11's close-up
  weevil (`stack-1797591159745-115392`, its eye beside the pronotum), never published.
  - Lane `qf-veilseam` (merged as `9992e4f5f`, records only): the eye side's level-2 coarse level,
    replaced after the fold by the mean of the frames near that side's depth, loses the lift beyond
    about 16 px from the edge (MEASURED with a stand-in for the near bin).
  - Rule 57 pairs, as an upper bound: 38 to 60 % of today's light taken off the eye at 16 to 48 px, the
    bright side 0.13 % lower, the ground black (MEASURED).
  - The independent check ([reviews/qf-depthwin.md](reviews/qf-depthwin.md) section 9): not circular,
    judged against frames the form did not use; holes beside bright granules without the median and
    floor; a default-off CPU prototype justified, not a GPU form or a default.
  - The owner agreed. The build is allocated as `quality-fixes-qf-veilbuild-2026-12-20` and continues on
    `impl/qf-veilseam`. Record: [qf-veilseam.md](qf-veilseam.md).
- **Corrections of the root's own statements** (the root's account, set against the records):
  - The root wrote "dragonfly" for the veil's picture in the veil lane's brief and in one ledger row.
    The picture is night 11's close-up weevil; the row was corrected on main at `29bbf1cb1`. The depth
    window's glare work is on the dragonfly, which is right.
  - "The depth window's open problem is the depth source" is not true: the builder measured that the
    full first pass's depth gains nothing at the near-glints mask (0.942 against the preview's 0.885)
    and that no depth source takes the glare below about 0.86 with fused cells as today
    ([qf-depthwin2.md](qf-depthwin2.md) sections 7.2 and 7.2d).
  - "The window touches the veil" is not true: on the close-up the window removes about a seventh of the
    veil, and no windowed path carries the rest (MEASURED,
    [reviews/qf-depthwin.md](reviews/qf-depthwin.md) section 6).
  - The root's own clock estimates ran up to an hour ahead on 12-19 and 12-20; the records' times and
    the probes' times are the ones given here.

### The veil prototype, the rig sessions and the step test (later on 2026-12-20)

- **The veil (Q15): the CPU prototype built and reviewed; a patch on record, not on main.** Lane
  `qf-veilbuild` built six forms; form 6 (`f80aee115`, `STREHL_VEIL_SEAM`, CPU fold only) is off
  identical on both folds (VERIFIED by the review).
  - On night 11's close-up eye the finished HDR export falls from 2.75 / 2.50 / 2.31 to 1.82 / 1.66 /
    1.63 nits at 16 / 24 / 32 px; the bright side keeps its 20.05 nits (MEASURED by the review).
  - The review found the capture's pronotum planes lit 1.24 times brighter than the eye's, because the
    lamp was failing (MEASURED). In the model, with the gains equalised, the join's excess falls from
    0.0118 to 0.0042 against a truth of 0.0037 (DERIVED; the real share is smaller by an amount not
    known).
  - None of the five published pictures is clearly better at the owner's sizes, and the plan cuts
    notches into smooth glow: four visible harms of one class (MEASURED, ARGUED by eye).
  - The root's earlier idea that the cure would remove the dragonfly's glare is refuted: 0.899 of
    today against the line of 0.60 (MEASURED by the lane).
  - Next only after a gate: an evenly lit capture with a dark near surface in front of a bright far
    one. That gate was run and reviewed later the same day (Q66, below): the light step carries 66 to
    85 % of the eye's veil, and the residual at 16 to 24 px (0.16 against the 0.10 line) is most likely
    the fold electing the pronotum's defocus spill (ARGUED), which is what the shelved seam patch
    removes. **Record only**: the code is kept as
    [qf-veilbuild/veil-seam-code.patch](qf-veilbuild/veil-seam-code.patch) against `9992e4f5f`.
    Records: [qf-veilbuild.md](qf-veilbuild.md), [reviews/qf-veilbuild.md](reviews/qf-veilbuild.md),
    [reviews/qf-depthwin.md](reviews/qf-depthwin.md) section 9b.
- **Light steps (Q66): open.** The rig lane measured the lamp's light stepping by up to a fifth between
  groups (19.5 %) and 24 % inside one, following the plug's power, and then the lamp stopped giving light
  at 14:23:23 (MEASURED). Lane `qf-lampsteps` is still running; its interim, UNREVIEWED, finds the five
  published captures clean and the 12-06 ladder and night 11 not. The engine corrects a step between a
  group's members and nothing between planes (ARGUED from the code). The next result is the evenly lit
  gate.
- **The heating hold program: rewritten, reviewed, installed and proven.** On the owner's word of
  2026-12-20 the program records the setting found before it writes, never raises it, and restores
  exactly that setting; it does nothing when no hold is recorded (56 tests OK, MEASURED). The
  independent review found it **SAFE TO INSTALL AND PROVE** (an exhaustive model of the program's own
  code, no violation, VERIFIED); its three changes and five tests were taken. It was installed at
  12:13:41 and proven on the real thermostat from 12:14:08 to 12:14:51: read, hold, release, read, with
  the setting found returned. The residual cases, as the review states them:
  - a hand change to exactly the hold target during a hold that lowered it: the release puts back the
    setting found;
  - a power cut in the middle of a hold: the hold target stays until the owner's account logs on, and
    the receiver then puts back the setting found;
  - the state file lost while a hold is on: the hold target stays, with no record of the setting found.

  Records: [qf-rigsessions.md](qf-rigsessions.md) section 7,
  [reviews/qf-holdrestore.md](reviews/qf-holdrestore.md).
- **The rig sessions, unattended** (lane `qf-rigsessions`, head `b41f35e7c`):
  - Session 1 (12:22 to 13:16): the short rig acceptance of candidates 21 and 22 passed, with the
    limits the lane names: the host's timed release of a kept hold was not exercised (the hold was
    released by hand 32 s after the stack), and the Checks sentence as the desktop words it was not
    checked.
  - Session 2 (13:20 to 13:50): the light steps above; the host cut the lamp twice after its plug
    missed a check.
  - Session 2B (13:55 to 14:36, the lamp only): the steps are the lamp's, not the mains'; the lamp's
    plug left 8.9 % of reads unanswered while lit and 4.6 % off (MEASURED).
  - Session 3 was not run; the rig was handed back at 15:07. A slip in session 2B put two files into the
    owner's warp-map cache; they were moved out (section 11.4). Record:
    [qf-rigsessions.md](qf-rigsessions.md).
- **Step 34 at the close-up (Q10): holds with limits** per its review. Across the whole frame step 34
  keeps 99 % of step 17's B1 detail in phase and 96 to 97 % of B0; banding larger than a 0.2 px blur is
  excluded; noise is not visible in the owner's exports (MEASURED). Limits: in 2 to 6 % of in-focus tiles
  one step-34 arm loses detail, not visible at Web size; the two map kinds place frames 1 to 4 px apart
  (Q71); the lane's "0.96" is mostly its measure. A whole-subject capture takes 144 to 151 minutes and 76
  to 80 GB with rungs on every plane (VERIFIED), more than D: holds today. Records:
  [qf-step34.md](qf-step34.md), [reviews/qf-step34.md](reviews/qf-step34.md).
- **Q53: built; reviewed FIT FOR THE NEXT CANDIDATE at `fb8c0703b`.** `strehl develop` gives four
  published files byte for byte with their presets and is identical to main without the new options
  (MEASURED by the review). The violet place and the collar (Q21) are stage zeros with the review's
  limits; the disc switch was built and reverted. The lane's record and code come to main with the next
  candidate. Review: [reviews/qf-clidevelop.md](reviews/qf-clidevelop.md).
- **`qf-chroma` (Q14): closed** by the root, the owner leaving the choice to the root. No pairs were
  made.
- **New open points**, as hunt log entries: Q67, the host cuts the lamp after a failed identity check of
  its plug with no retry (`crates/strehl-capture/src/power.rs` 277-299); Q68, the kept hold's timed
  release is untested; Q69, the command line stops on a short stack with "the in-focus solve is
  singular"; Q70, `scripts/check-defaults.py` exits 1 on main with 14 undeclared switches; Q71, the two
  alignment map kinds place frames 1 to 4 px rms apart. The scoping reading of Q71 (ARGUED, not
  reviewed): the desktop keeps the census's pick, and the in-focus map has slightly more fine power, not
  less.
- **Corrections of the root's own statements:**
  - A private detail in two ledger rows, reworded.
  - "The cure fixes a real fault on close-ups" was said before the review. The review found most of the
    close-up's veil made by the failing lamp (by the model), and no published picture clearly better.
  - "Switching between the two alignment methods costs as much detail as halving the planes" is not
    right: the figure is a difference in coherence between two placements, not a loss of detail; the
    in-focus map carries 1.033 of the ordinary map's finest-band power (`reviews/qf-step34.md` section
    1).
  - The root's clock times ran ahead again; the probes' times are authoritative.
  - Before the light-steps review, the root told the owner that a per-plane correction "looks like the
    real cure", gave "70 to 90 %" and said "the line passes". The review restates these: the light step
    carries 66 to 85 % of the veil, the line misses at 24 px by 0.004 when read strictly, and the
    correction as proposed is not sound (next subsection).

### The light steps and the next two lanes (evening of 2026-12-20)

- **Light steps (Q66): the gate holds; build the warning, not the correction.** Lane `qf-lampsteps`
  (head `421d79b7f`) re-rendered night 11 from a copy with the light between planes evened out. Its
  independent review (head `e61f48f46`), whose figures are used where the two differ:
  - against judges at each arm's own light, the light step carries 66 to 85 % of the eye's veil at 16
    to 48 px (MEASURED);
  - a placebo with one uniform gain keeps today's lift, and restoring the noise to the model moves the
    arm by at most 0.001, so the noise mismatch did not make the fall (MEASURED);
  - read strictly, the line "under a third" misses at 24 px by 0.004;
  - the correction as proposed is not sound: one gain per plane leaves a 3.7 % red-to-blue step; the
    dead band lets a 10.5 % drift through and is discontinuous; the carrier should be the per-frame
    white-balance gains; the noise scale needs two terms; the gauge must be causal. Its gain is not
    visible at the owner's display or Web size (ARGUED by eye).

  The review's four conditions stand for a later correction. Records: [qf-lampsteps.md](qf-lampsteps.md),
  [reviews/qf-lampsteps.md](reviews/qf-lampsteps.md).
- **Two lanes allocated** by the root at about 17:15: `qf-lightwarn` (the warning in Checks and live
  during capture, no pixel change) and `qf-plugretry` (Q67, a bounded retry in the host).
- **Candidate 23 is with the integrator.** The export tooling's record (`qf-clidevelop`) and the small
  fixes' review come to main with it.

### Candidate 23 and the close-up capture plan (2026-12-21)

- **Candidate 23: on main and installed on the PC; no picture changes.** It is candidate 22 plus the
  command line's export steps (Q53, `qf-clidevelop`) and the small fixes (`qf-smallfixes`: Q19, Q25, Q45,
  Q52, Q58, Q60, Q62, Q63, Q64 and Q65, in part where the hunt log says so).
  - Merged as `6bd8cc821`; its crates equal the package's build commit `cf50f5039` (VERIFIED). Identity
    `desktop-86ea3d4578ae6eba`. All six reference masters are equal on both folds (MEASURED).
  - Installed at 15:51; the receiver was off for about 7 seconds. All 9 files equal the package's
    receipt, checked again by the root with its own script (the root's account). The Pi's host is
    unchanged (candidate 16's programs). Roll-back copies of candidates 22 and 21 are kept.
  - Not exercised after the install: the installed desktop opened, and a transfer through the new
    receiver.
  - Left open: Q72 to Q75 in the hunt log. Record: [integration.md](integration.md) sections 33 to 41.
- **The plan for one whole-depth close-up capture: reviewed as sound with changes; not scheduled.** The
  review keeps its corrections. The preflight on the PC (`quality-fixes-qf-closeupp0-2026-12-21`) came
  next and is below. Records:
  [qf-closeupplan.md](qf-closeupplan.md), [reviews/qf-closeupplan.md](reviews/qf-closeupplan.md).
- **A correction:** the light-steps review said the failed lamp had been replaced. That was not
  evidenced: the bulb was reported failed, and its replacement is not confirmed.

### The close-up's preflight on the PC (2026-12-21)

- **A whole-depth close-up of the weevil already exists.** Lane `qf-closeupp0` stacked it from 141 single
  test shots of night 11's calibration survey: knee, leg, foot, antenna, eye, back and snout sharp
  together. Reviewed as sound with changes, and the lane made them. No build, no engine change, no rig.
  - The alignment holds over the planned range: a scale change of 11.2 % on the real frames, and 12.8 %
    planted, recovered to 0.63 plane px rms (MEASURED).
  - At the owner's Web size neither the lane nor the review could tell it from night 11's four-shot
    close-up where both are sharp. At full size night 11 is a little cleaner and crisper. A night would
    buy that, and colour in about 750 small burnt-out spots.
  - Withdrawn after the review: the stop rule for the first minutes, the pass line of 1.6 and "the gain
    comes from light". The plan's own line of 1.4 needs replacing before it is used.
  - Found on the way: Q76 to Q82 in the hunt log. The first two: the engine reports a failed solve, and a
    subject knocked between two planes, as every plane placed and none refused.
- **Pictures left out:** 61 of the two records' 97 crops were left out for size (uncited ones, and 15 of
  the review's 16 half-size crops). The captions say which are kept.
- Records: [qf-closeupp0.md](qf-closeupp0.md), [reviews/qf-closeupp0.md](reviews/qf-closeupp0.md).

### The finished close-up, four picture lanes and two host lanes (2026-12-21 and 22)

None of these lanes' code is on main. Where a switch was built it is off by default, on the lane's
branch.

| Lane | What it found or built | State |
| --- | --- | --- |
| [qf-closeupfinish](qf-closeupfinish.md) | The whole-depth weevil close-up, finished from the 141 survey shots: fit to stand beside the published pictures at Web size. 757 small burnt glints hold it back at full size (Q84, Q85) | done, not reviewed; not in the owner's library |
| [qf-hairspeckle](qf-hairspeckle.md) | The coloured points on fine hairs (C12) are real colour, not drawn by the engine | closed, no fix; not reviewed |
| [qf-fringes](qf-fringes.md) | The close-ups' red and blue rims (Q81, Q82) are the lens's colour error; the published pictures are clean | closed, nothing built; not reviewed |
| [qf-specks](qf-specks.md) | One-frame specks (Q78) are particle strikes; `STREHL_SITE_HITS=reject` takes the 15 found on two published grounds to black | done; [reviewed](reviews/qf-specks.md), fit, off by default; timings and CPU fold owed |
| [qf-glintsquares](qf-glintsquares.md) | Thin outlines round glints (Q83); `STREHL_GLINT_LAYER_RIM=measured` takes most away for some of the glint's weak colour | parked; [reviewed](reviews/qf-glintsquares.md), fit with changes |
| [qf-lightwarn](qf-lightwarn.md) | A warning when the light changes (Q66), and the host's power messages on the desktop | closed, ready for the next candidate; [reviewed twice](reviews/qf-lightwarn.md), the last round not |
| [qf-plugretry](qf-plugretry.md) | The host tries a silent plug and an absent PC again, and switches the camera off 10 minutes after a fault (Q67) | parked, not merged; [reviewed three times](reviews/qf-plugretry.md), the last fixes not |

- **Pictures left out:** 58 are only on the lanes' branches. No record names 50 of them; the other eight
  are screenshots that the light warning's record cites by pattern (`pw-*.png`).

### The jewel beetle and what it showed (2026-12-21 and 22)

None of these lanes' code is on main. The switches named are off by default, on the lanes' branches.

| Lane | What it found or built | State |
| --- | --- | --- |
| [qf-javanica](qf-javanica.md) | A new subject, a jewel beetle, captured whole three times, and ten planes at 6 s and at 25 s. At 25 s eight of ten groups slipped, at 6 s two of ten | done, not reviewed |
| [qf-javanicafinish](qf-javanicafinish.md) | The beetle's finished picture, from one pass. The three passes joined are no better | done, not reviewed |
| [qf-unionnoise](qf-unionnoise.md) | Why three passes are no better: the dark body's coloured speckle is the animal's own. Two more stops of light do not make the finished dark body look cleaner | done, nothing to build; not reviewed |
| [Light source](../../docs/proposals/2026-12-light-source.md) | What a brighter lamp could be. Two diffused LED heads come before flash; no purchase is recommended yet | investigation, not reviewed |
| [qf-javanicahunt](qf-javanicahunt.md) | The whole finished picture inspected: 196 places listed and ranked. The most visible faults are parts outside the captured depth. The program's worst new one is skin texture lost beside bright things | done, not reviewed |
| [qf-haze](qf-haze.md) | Why that texture is lost: beside bright things the coarse levels of the fold take planes far out of focus. One remedy (`STREHL_PYRAMID_COARSE_LIMIT`) is not fit; a second passes most conditions in a replay | open; not reviewed |
| [qf-hotsites](qf-hotsites.md) | Hot sensor sites draw dashed lines at long exposures; `STREHL_HOT_SITES=stack` takes them out | [reviewed](reviews/qf-hotsites.md), fit to merge switched off; timings, a CPU-fold render and a rule for the ground key's threshold owed before it is on by default |
| [qf-flakeline](qf-flakeline.md) | A dark line round bright flakes, made by the merge where highlight groups are used. `STREHL_HIGHLIGHT_VARIANCE=rank` mends it and harms the brightest places on a stack held out | [reviewed](reviews/qf-flakeline.md), not fit in this form; two revised forms not fit |
| [Review of qf-specks](reviews/qf-specks.md) | `STREHL_SITE_HITS=reject` on the beetle: 66 repairs, none on a real point of light | fit, off by default; timings and CPU fold owed |

### The root's decisions

- The gain term (`STREHL_GROUP_CHECK_GAIN`) is on by default, with the bound 1.15; `off` or `0` gives
  the fit of before, bit for bit ([integration.md](integration.md) section 12).
- The steady restoration cutoff stays off and is not offered in the desktop.
- The read-ahead's exact budget accounting stays, and camera RAWs are not read ahead (no loss at 3,072
  or 2,048 MiB; candidate 19's read-ahead of camera RAWs gave nothing from a cold cache and held 1.2 GB
  more: [integration.md](integration.md) section 11).
- f/8 stays the standing aperture at the close-up.
- The veil prototype is not merged; step 0 of the review's route runs as lane `qf-veil-surface`.
- Rig day 12 part 4 is accepted as "the defect is fixed", although two widths (111.0 and 108.6) fell
  under the run sheet's 114 line, the second also under its 110 refutation line. The root's reading:
  the estimator repeats to about 5 % on the rig without a heating hold, the sheet's lines came from one
  simulated survey, and the suggested step errs fine, not coarse.
- On the owner's yes of about 21:40 on 2026-12-19, `STREHL_HIGHLIGHT_PINNED_HUE` defaults to `auto`
  per frame at one photosite (the review's ruling), in candidate 22.
- On the owner's standing word, a checked candidate is installed on the PC without asking when no
  Strehl window is open and the owner is not using the machine.
- On the owner's "agree." of 07:20 on 2026-12-20: the depth window is stopped, today's HDR curve is
  kept, and the veil goes to a default-off CPU prototype (`qf-veilbuild`).
- The veil seam stays a patch on record and is not merged; a next stage only after the evenly lit gate.
- On the owner's word of 2026-12-20 the heating hold program restores the setting found and never raises
  it; it was installed and proven on 2026-12-20.
- `qf-chroma` (Q14) is closed.
- `strehl develop` (Q53, `fb8c0703b`) goes into the next candidate.
- Light steps: the warning is built (`qf-lightwarn`), not the correction.

### Open now

As of 2026-12-22, after candidate 23's install and the lanes of 2026-12-21:

- Candidate 23 is installed on the PC; all five published pictures are replaced. The installed desktop
  has not been opened since, and no transfer has gone through the new receiver.
- Q72 (what a roll-back to candidate 22 drops), Q73 (`scripts/check-defaults.py` exits 1 on
  `STREHL_RESTORE`: retire it or file it as a control), Q74 (frame times while dragging Relief) and Q75
  (a strehl-cli test that differs between the two sides).
- Light steps (Q66): the warning is ready for the next candidate (`qf-lightwarn`), and not yet tried on
  the rig. A correction waits on the review's four conditions.
- The veil seam stays a patch on record; its residual at 16 to 24 px is argued, not measured.
- The rig's open points: Q67 (the host's retry, `qf-plugretry`: parked; owed are a last review with ten
  full runs of the tests, seven rig checks and the owner's word for the Pi), Q68 (the kept hold's timed
  release), and the host's marks, left set at 59,495 and 59,551, which wait for a
  word.
- Q69 (the command line's singular solve on a short stack) and Q71 (the two map kinds' placement).
- **The owner's decision:** whether to run the whole-depth four-shot close-up at step 34. It is planned
  ([qf-closeupplan.md](qf-closeupplan.md)) and not scheduled; the preflight is done
  ([qf-closeupp0.md](qf-closeupp0.md)). If it runs, the plan's picture test needs a new line (Q80), and
  1.3 s a shot may do (Q79; dark parts not read).
- The alignment's silent failures: a failed solve (Q76) and a knocked subject (Q77) are reported as every
  plane placed. A report of the largest step between the two maps is proposed, not decided.
- One-frame bright specks (Q78): the switch is built, off by default, and reviewed on the jewel beetle's
  capture (fit). Timings and the CPU fold are owed before it is on by default.
- **The owner's look:** the glint outlines (Q83), two crops for an HDR screen. No gain seen, no change.
- Burnt glints on single shots: the colour roll-off whitens them (Q84), and single-shot highlight frames
  cannot be used (Q85). Neither is started.
- The finished close-up is not in the owner's library; the steps are in
  [qf-closeupfinish.md](qf-closeupfinish.md) and were not run end to end.
- The two-fold blend for the dragonfly's glare: a priced option on record, not built.
- The lift's 5-plane scratch against a smaller GPU's binding limit is not checked (the auto value's
  review, section 6).
- The phone is to be paired again: its old link holds the old key.
- The renewal's backups, which hold the old key, are kept for a roll-back until the root's word.
- What candidate 20 has not proven: [integration.md](integration.md) section 15.
