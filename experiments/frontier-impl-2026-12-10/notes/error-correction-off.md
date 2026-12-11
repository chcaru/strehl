# Why script-started stacks log "error correction off: no check from the PC within 15 s"

Read-only, 2026-12-10, `impl/rig`; paths under `crates/` unless stated. VERIFIED = code path read end to
end; MEASURED = observed today; ARGUED; UNVERIFIED.

## Answer in brief

The host waits for a verdict that only an open Strehl **desktop window** sends; the receiver only stores
it. No desktop window ran during the script stacks (the only Strehl process is the receiver). The line
is expected whenever no desktop follows the capture, whoever started it: owner captures included.

## 1. What error correction is

- The checker is `strehl follow <run>` (`strehl-cli/src/follow-cmd.rs:1-20`). It decodes each group
  once its receipts are durable. It checks four-shot groups with the stack's own gate: member offsets,
  structure, the green witness, gains, margins and levels (`follow-cmd.rs:183-214`). Verdicts are
  `pass`, `demote`, `failed` (decode, `:147`), `incomplete` (`:485`) or `decoded` (single). VERIFIED.
- `retake` is set only for an exposure fault (`retake_helps`, `:214`); with a subject, only if its own
  check fails (`:218-240`); never when measured assembly rebuilds the group (`:242-259`). VERIFIED.
- On the host, a base group with `retake: true` is taken again, up to the max-retakes setting (2 here).
  After that the host writes `retake_exhausted` (`strehl-capture/src/worker.rs:2795-2805`). VERIFIED.
- Highlight reactions (survey N16) read the same checks: a shortest highlight group with 64 or more
  pinned sites gets one group two stops shorter (`worker.rs:1594`, `1627-1676`, `2126-2138`). VERIFIED.
- It applies only to a run stored on the PC that is not a test or survey, with the setting on
  (`worker.rs:1772`, `1802`, `1888-1909`). So survey-kind script runs never log the line. VERIFIED.

## 2. What makes the host print the line

- When a group is taken, the host records it as owed (`Retakes::taken`, `worker.rs:2623-2656`). Between
  planes it asks the receiver `GET /api/runs/<run>/verdicts/<group>` (`transfer.rs:1162-1174`).
- If a group is still `pending` 15 s after it was taken, the host prints the line (`VERDICT_WAIT`,
  `worker.rs:2551`, `2809-2810`). It sets `r.verify = false` for the rest of the run, drops every owed
  group, and gives up all pending highlight reactions (`2821-2841`). Nothing turns it back on: `verify`
  is only set at `1900`. A 404/405 or a non-HTTP error has the same effect (`2811-2819`). VERIFIED.
- The receiver only stores verdicts that are POSTed to it. Posts are accepted from loopback with the
  receiver key (`receiver.rs:219-220`, `255-264`, `316-368`). The receiver computes nothing. VERIFIED.
- The only sender in the tree is the desktop's relay thread (`strehl-ui/src/capture-follow.rs:751-767`).
  It runs only in a `Follower` that started its own checker. An observing follower (another process
  holds the checker lock) does not relay (`capture-follow.rs:803`, `824-851`). The CLI `strehl follow`
  posts nothing (`follow-cmd.rs` has no receiver call). VERIFIED.
- The desktop starts a follower for **any** in-progress run on the receiver, whoever started it
  (`capture-workspace.rs:2593-2697`). It takes the most recently active registered run without
  `result.json` (`capture-client.rs:1169-1189`). The conditions are: (a) a desktop window is running;
  (b) it has a connection to the Pi (an interactive window connects whenever Capture is configured,
  `capture-workspace.rs:3411-3415`; a headless instance only once the Capture station is opened,
  `app-station-capture.rs:83-89`); (c) "check during capture" is on (default on, not saved,
  `capture-workspace.rs:279`, `2758`); (d) the engine is found; (e) the run is not a test, a survey, a
  calibration or a sequence the desktop let go (`693-700`); (f) its previous follower has ended. VERIFIED.
- So it would have been sent for these stacks too, had a desktop been open. MEASURED about 17:45 today:
  the only Strehl process is `Strehl.exe --capture-receiver` (since 00:10). The newest checker journal
  in `%LOCALAPPDATA%\strehl\warpmaps\follow` is from 2026-12-06 13:04. B7 (`stack-1796952883206-8919`) logged
  `error_correction_off` for its first group (`ptp-10996-126`), 34.7 s after the run was created. The
  last desktop-followed stack (`stack-1796590004308-2293`, 12-06) kept error correction on and took
  8 retakes. Lane fixes-2026-12-09 saw the same line with "the receiver alone" running (`experiments/
  fixes-2026-12-09/rig.md:154-157`).

## 3. Expected, or a defect that can hit the owner

The line is the designed fallback ("the capture is never stalled on the PC", `worker.rs:2771-2775`).
The defect is that nothing checks for a checker before the run starts, and the owner is hardly told.
An owner-started capture runs without error correction in these cases (VERIFIED from the gates above,
except where labelled):

- It was started from the phone page or a schedule, and no desktop window is open and connected.
- The desktop was closed, crashed or restarted mid-capture for more than about 15 s from the oldest
  unchecked group. Once off, error correction stays off, even when the desktop comes back and posts
  verdicts again. ARGUED: a restart plus checker start usually takes longer than 15 s.
- "Check during capture" was turned off in that window. Or the checker failed or was refused for that
  run: it is not restarted for the same run until the owner retries (`2677-2696`).
- The only checker is an observing window, or a CLI `strehl follow` holds the run's lock.
- ARGUED, UNVERIFIED: the checker (below-normal priority) is slower than 15 s on one group under heavy
  PC load. The documented normal time is 1.5-2 s (`worker.rs:2547-2551`).

Is the owner told? The phone page never mentions error correction (`strehl-capture/web/*` has no such
text). The host status still reports the setting as on (`session.rs:212`), not the run's state. The
desktop's capture record shows "Error correction switched off for the rest of the capture: ..." and
"error correction off" in the headline (`run-events.rs:111-128`, `370-379`). Failing planes say "Not
retaken: error correction is off." (`capture-flight.rs:823`). So it is only visible once a desktop reads
that run. VERIFIED for the text; which panel shows it and when was not traced.

## 4. What this means for the script stacks already captured

- Not retaken: any base group the gate demoted for an exposure fault, such as members moved between the
  four exposures (sway), a slip, a level jump or a decode failure. Also any incomplete group. Not taken:
  shorter highlight groups where the shortest rung was still pinned. The night's product stack
  `stack-1796903300319-8919` (ladder, react on) logged two given-up `highlight_reaction`s. B4-B7 had no
  ladder. VERIFIED from the events and code above.
- The render runs the same gate, so such a group is demoted or rebuilt, not assembled blind
  (`follow-cmd.rs:8-9`, `184-187`, `242-259`). ARGUED. The cost is quality, not silent corruption.
- Check a finished stack after the fact with either (not run here):
  - `strehl pixel-shift <run folder> --json <out.json>` (add `--all-groups` to include retakes). It
    reports offsets, residuals, gains and witness, and the verdict for each group the stack uses
    (`strehl-cli/src/lib.rs:209-211`, `pixel-shift-cmd.rs:20-38`).
  - `strehl follow <run folder>` with `STREHL_CACHE_DIR` set to a scratch folder. On a run that has
    `result.json`, it checks every plane, prints the planes to retake as a `capture_positions` command,
    and exits (`follow-cmd.rs:14-17`). It never writes inside the capture folder (`:5-7`). VERIFIED from
    the code. Not run here.
- In `events.jsonl`, `error_correction_off` means no checks after that point; `retake_intent` or
  `retake_exhausted` lines mean checks did arrive.

## 5. What a script must do to get error correction

Either of these, running **before** the run's first group, and kept running until the capture ends:

1. **Product path (preferred).** Have one desktop instance running, connected to the Pi, with "check
   during capture" on. Its Capture settings must name the live receiver config, because the relay posts
   through `receiver_config` (`capture-client.rs:664-680`). A headless instance must have the Capture
   station opened, or it never connects. It follows the script's run by itself. Do not also run a CLI
   `strehl follow` on the run: the window would observe and stop relaying. ARGUED from the code;
   matches the 12-06 stack.
2. **Script relay.** Start `strehl follow <D:\StrehlCaptures\run>` once its `events.jsonl` exists. Tail
   its journal (`<cache>/follow/<name>-<hash>.jsonl`). POST each new line to
   `/api/runs/<run>/verdicts` on the local receiver, from 127.0.0.1, with `Authorization: Bearer <key
   from receiver.json>`, mapped exactly as `capture-follow.rs:730-748` does: tiered lines send
   `group_verdict`, never a retake, plus `tier` and `pinned`. UNVERIFIED end to end.

For either: keep PC load low, do not move a folder (`fr.py dense` then `move`) while its checker runs,
and after each run confirm `events.jsonl` has no `error_correction_off`.
