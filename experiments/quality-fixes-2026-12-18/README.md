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
  `71403c444`. Work only there. Begin every shell command with a `cd` into it, or use `git -C` and
  absolute paths. Never change a file in the main checkout. Never push. The hunt's prototypes and tests
  are on local branches `impl/qh-*` (read them with `git show <branch>:<path>`); its records, scripts
  and small tables are on main under `experiments/quality-hunt-2026-12-18/`.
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
