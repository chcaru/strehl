# Quality hunt (2026-12-18)

A research round. It looks for image quality that Strehl still loses or could gain, anywhere from the
rig controller to the published picture. It builds nothing into the product. Its output is a log of
opportunities, each with its evidence and a proposed fix, for a later implementation round.

## The owner's request, in the owner's words

"so now i want you to hunt, research, experiment, and investigate to find image quality improvements
that can be made. you can use the rig tonight as usual. the machine etc. whatever you need. the
improvements can exist through strehl e2e, from the rig controller, to the desktop ux, to the core
engine, etc. anything and everything is fungible.

look for opportunities to improve image quality, in the stacks i've got or that you can take from the
rig. and possibly also from static code analysis. etc. whereever you think will be useful to look.

dig deep -- no rush -- keep a log of opportunities and proposed solutions/fixes. we'll come back to it
later to implement the fixes. you should be confident of the opportunities.

feel free to be creative and think outside the box if needed. remember that strehl as a macro studio
is novel and avant garde -- it's pushing the boundaries of macro photography and your job is to push
its frontier."

## State

- Installed on the PC and equal to `main` (e7a794dee): candidate 19, build `desktop-ba170de2daa14c26`.
  The reference command-line build for this round is
  `C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe`. Run it in place; do not move or
  delete it. Never run the installed copy under `%LOCALAPPDATA%\Programs\Strehl`.
- The camera is a Sony A7CR in four-shot pixel shift, on a lens with a 2x converter, shot at f/8 marked.
  The camera host is `strehl-capture` on a Raspberry Pi. The rig holds the house heating off during a
  capture (the heating hold).
- The owner shoots dead insects in a studio, on a ground that must render pure black.

## Lanes

| Lane | Territory |
| --- | --- |
| `qh-ground` | Known ground: what earlier rounds already built, refused, refuted or left proposed |
| `qh-atlas` | The finished picture: an atlas of defects in the owner's own stacks, at native scale |
| `qh-raw` | The captured data: what the RAWs of existing stacks say about capture quality |
| `qh-code` | Static analysis of every stage that touches a pixel, each suspect proven by a failing input |
| `qh-export` | Delivery: develop, export presets, encoders, the site's derivatives, what a viewer sees |
| `qh-compute` | Frontier computation: what a RAW focus stack with a known optical model allows |
| `qh-capture` | Frontier capture: light, exposure, frames, optics, the controller's timing |
| `qh-ux` | The desktop and the phone page: where the tool lets quality slip, or could steer to more |
| `rig-night11` | The rig session of the night (only this lane touches the rig) |

Each lane writes `experiments/quality-hunt-2026-12-18/<lane>.md` and puts its evidence under
`experiments/quality-hunt-2026-12-18/<lane>/`. The root merges the lanes and has the claims reviewed.
The consolidated log will be `docs/proposals/2026-12-quality-hunt-log.md`.

## The bar: an opportunity the owner can be confident of

1. Show it. A defect is shown at native scale in a finished picture rendered at the owner's settings,
   and at the owner's export sizes where it survives to them (rule 57). A gain is shown as a pair:
   today against a prototype, same input, same display transform. Crops are 400 px or smaller, with
   origin and size recorded. A resized overview is orientation only.
2. Measure it with a metric that has been made to fail first. State the direction in which the metric
   can be fooled. For sharpness run the flat-region control first. Gradient energy alone proves nothing.
3. Label every claim MEASURED, VERIFIED, DERIVED, ARGUED or UNVERIFIED, with the command that was run,
   the input's identity, the flags and environment, and the build.
4. Name the cause only as far as it is shown. A correlation is not a cause; run the placebo.
5. Check known ground before logging. Search `docs/research/SYNTHESIS.md`,
   `docs/agents/engineering-ledger.md`, `docs/proposals/2026-11-improvement-opportunities.md`,
   `docs/proposals/2026-12-improvement-opportunities-2.md`, `docs/proposals/2026-12-image-quality-frontier.md`
   and its folder, `docs/agents/milestone-ledger.md`, and the records under
   `experiments/frontier-impl-2026-12-10/`. Lane `qh-ground` writes
   `experiments/quality-hunt-2026-12-18/qh-ground.md`; read it once it exists on its branch
   (`C:\strehl-scratch\impl\wt\qh-ground`). If an idea was refuted, say what is different now or drop it.
6. Say what was looked at and found clean. A negative saves the next hunter the same search.
7. Do not log a wish. An entry without evidence goes in the lane's "ideas not tested" list, which is
   kept apart and says what test would settle each.

## The form of an entry

```
### <lane>-<nn>: <short title>
- Where: capture | host | engine | develop | export | site | desktop | phone page
- What is lost today: in picture terms, one or two sentences
- Evidence: label, command, input identity, numbers; crop paths with origin, size and transform
- Cause: label and how far it is shown
- Proposed fix: concrete (files, functions, a switch name and its default, or the rig change)
- Expected gain: a number where there is one; at native scale and at the owner's export sizes
- Cost and risks: capture time, render time, memory, storage, what could go wrong, rule 51 exposure
- Control: what would falsify it, and the control that was run
- Known ground: earlier item ids and decisions it touches; what is new
- Confidence: high | medium | low, why, and the experiment that would raise it
```

## Limits

- Research only. Nothing is merged into product code and nothing is installed. A prototype lives in the
  lane's experiment folder (Python or Rust), or on the lane's branch behind a default-off switch.
- The contract for every lane in `experiments/frontier-impl-2026-12-10/README.md` (section "The contract
  for every lane") holds here too, with the project's `AGENTS.md`. The points most often needed:
  - `D:\StrehlCaptures` and the owner's library are read-only. Never write into them, never create a link
    into them. Outputs, caches and maps go under the lane's scratch folder
    `C:\strehl-scratch\impl\<lane>\`. Isolate command-line alignment with `STREHL_WARPMAP`, and never
    render against the product's default cache.
  - The owner's settings may be read as files (copy `develop-presets.json`, `export-presets.json`,
    `projects.json` from `%LOCALAPPDATA%\strehl` into scratch and read the copies). Never start a
    desktop, host or receiver that reads the owner's settings: every instance uses scratch
    `--capture-settings`, library, cache, state and `LOCALAPPDATA`. Never print the pairing file or a key.
    Only those three files may be opened. `capture.json`, `holds.json`, everything under
    `hold-programs`, and the receiver's folder `%LOCALAPPDATA%\StrehlCaptureReceiver` hold keys or
    credentials: do not open, copy, print or hash their contents (a lane printed `capture.json` into its
    own tool output on the first night; do not repeat it). Use names, sizes and times only.
  - Never open GPL, LGPL or AGPL sources (the list is in `AGENTS.md`). Papers and permissively licensed
    code are fine. Web requests carry no detail of the owner or the project.
  - Renders: set `STREHL_DECODE_THREADS=4`, `STREHL_READ_AHEAD_MB=1024`, `STREHL_PYRAMID_WORKERS=2`. GPU
    fold only, one render at a time under `C:\strehl-scratch\impl\locks\gpu.lock`. A render may start
    with 33 GB of memory available and the owner away (the idle probe
    `C:\strehl-scratch\impl\root\idle.ps1` shows `idle_s` of 300 or more and `wow=0`). Stop a render
    under 10 GB available.
  - Analysis in Python: work on crops or a few frames at a time, keep one process under about 6 GB, and
    do not start a heavy step with less than 15 GB available. Several lanes share this machine.
  - Start no build, test, render or desktop while `C:\strehl-scratch\impl\locks\quiet.flag` exists.
  - Never use `cargo -q`. Capture exit codes before filtering output. Use `--locked` and the lean cargo
    environment (`CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`, line-tables-only debug).
  - Only lane `rig-night11` touches the rig, the camera host, the plugs or the thermostat.
  - Stop only processes the lane started, by id. Never sleep, lock, log off, restart or shut down the PC.
  - Disk: keep the lane's scratch under 25 GB, delete renders and caches when their numbers are
    recorded (one explicit folder for each delete, never the `C:\strehl-scratch` root), and say what was
    kept. In git keep crops and small tables only, under 15 MB for a lane (`git add -f` for a PNG).
  - Commit on the lane's branch with `git commit -F <msgfile> -- <paths>`; write message files with the
    Write tool. No push, no history rewrite.
- Documents: plain words, short sentences, British spelling, no em dashes, no "we", one final newline,
  lines of about 104 columns.

## Requests to the rig

A lane that wants a capture writes it into `C:\strehl-scratch\impl\qh\rig-requests.md`: what to shoot,
why, how many frames, and what the answer would decide. The rig lane reads that file before it starts
and fits what it safely can. A request is not an instruction: the rig lane's limits come first.
A capture that needs the owner's hands (a target, a polariser, a moved light) is written up as a
proposed session and not asked of the rig.

## The hand-back

The top five entries by confidence and gain, in one line each; the count of entries, negatives and
untested ideas; what was not looked at; what is kept on disk; the branch head.
