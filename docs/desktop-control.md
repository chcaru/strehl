# Desktop control without mouse or keyboard automation

Strehl exposes the application's existing workspace commands through its local
agent mailbox. Use the packaged executable's `--control` mode for one request,
or `scripts/strehl-control.py` for launch, discovery, status, requests, and orderly
shutdown. The helper needs Python 3.9 or later and only the standard library.
It does not use Computer Use, a network listener, or a second command protocol.

## Launch a separate workspace

Use a dedicated state directory and a fresh publication filename within it.
Different catalog filenames in one directory still share presets and photograph
history; a separate directory keeps the automation workspace independent. The helper starts a
headless workspace by default and waits for bounded session publication. On
Windows it suppresses a console window and sends application logs to a sibling
`<session-file>.log`. The published JSON contains the process ID, build identity,
and path to the protected `session.json`; it contains no capability token.
Do not print or copy the contents of the protected descriptor.

```powershell
$exe = 'C:\path\to\packaged\Strehl.exe'
New-Item -ItemType Directory -Path 'C:\workspace\strehl-session-01' -Force | Out-Null
$session = 'C:\workspace\strehl-session-01\ready.json'
$ctl = @('scripts/strehl-control.py', '--exe', $exe, '--session-file', $session)
python @ctl launch --source 'D:\captures\stack' --output-dir 'C:\workspace\results'
$launchExit = $LASTEXITCODE
if ($launchExit -ne 0) { throw "Launch failed: $launchExit" }
python @ctl status
```

`launch` reports `session_published`, not completion of import or rendering.
Read snapshots to learn whether the workspace is ready. Source import,
stacking, metadata reading, and export may continue asynchronously.

If your execution environment ends child processes when their launcher exits,
use `launch --wait`. This prints and flushes the publication JSON first, then
keeps the helper attached until the owned application process exits. Use a
second command session for `snapshot`, `call`, and `shutdown`. The waiting
launcher then prints a second JSON line with `state: "process_exited"`, the PID,
and the actual child exit code; its own exit status is 1 for a nonzero child
exit. Its stdout is therefore a two-event JSON-lines stream, not one JSON
object. The publication timeout still bounds startup; the subsequent process
wait lasts until exit. A saved publication alone does not prove the process is
still alive.

```powershell
python @ctl launch --wait --output-dir 'C:\workspace\results'
# In another command session, with the same $ctl arguments:
python @ctl snapshot
python @ctl shutdown
```

Optional launch arguments:

| Helper argument | Meaning |
| --- | --- |
| `--source DIR` | Import this source directory. |
| `--grant DIR` | Share a directory for later imports; repeat for separate roots. |
| `--output-dir DIR` | Select the destination for generated results and reports. |
| `--catalog JSON` | Use a separate headless projects catalog; never the interactive desktop's catalog. |
| `--gui` | Explicitly launch a native window instead of headless mode. |
| `--wait` | Keep the launcher attached until its owned process exits; emit a final exit event. |

The default headless catalog is the publication path with its extension changed
to `.projects.json`. A headless session refuses the interactive desktop's own
`projects.json` ("Use a separate headless catalog"): pass a scratch copy with
`--catalog`. A headless process holds an exclusive catalog lease. Keep
outputs outside capture directories. Existing publication files are refused;
use a fresh filename for another launch. An existing isolated catalog can be
reused with `--catalog` after its previous process has exited. Do not remove an
active lease. A crashed process can leave its publication or lease behind;
verify that the process has exited before handling stale files.

The global `--timeout SECONDS` bounds launch or each control call (30 seconds by
default, at most 300). It precedes the subcommand. A timed-out launch leaves its
process running and reports the PID and log path. Do not launch duplicates until
you have inspected that state. A timed-out control request may already have been
accepted; the helper does not retry it.

## Read state and metadata

Snapshots return the complete `AgentReply`. The current revision is at
`data.revision`; the snapshot itself is at `data.result`. Source indices and run
indices are **zero-based**. Use `source_count`, `selected_frame`, projects, and
run lists to determine which imported source or saved run is available.

```powershell
$snapshot = python @ctl snapshot | ConvertFrom-Json
$snapshotExit = $LASTEXITCODE
if ($snapshotExit -ne 0) { throw $snapshot.error }
$snapshot.data.result
```

Pass request JSON through a UTF-8 file to avoid command-line quoting. This
PowerShell here-string example works without adding a UTF-8 byte-order mark:

```powershell
$requestPath = 'C:\workspace\strehl-request.json'
$requestText = @'
{"command":{"operation":"metadata","frame":0}}
'@
[IO.File]::WriteAllText($requestPath, $requestText, [Text.UTF8Encoding]::new($false))
python @ctl call --request $requestPath
$callExit = $LASTEXITCODE
if ($callExit -ne 0) { throw "Metadata request failed: $callExit" }
```

`metadata` reads a source from the currently imported bracket without changing
selection, settings, or the photograph. Its reply includes the captured
workspace revision, stack identity, source identity, full bounded audit report,
and JSON/log report paths in the configured output directory. Read its
`limitations` alongside AF and optical fields. Stored AF values are not
calibrated depth or evidence that the camera measured them freshly.

For a bounded source preview, the request is:

```json
{"command":{"operation":"preview","target":{"kind":"source","frame":0},"max_side":768}}
```

A preview reply preserves `image.mime_type` and base64 `image.data`. Decode that
image separately if needed. Preview limits and display transforms apply; a
headless preview is not evidence that the native desktop viewer was exercised.

`call --request -` reads one complete JSON request from standard input until
EOF. File input is preferable when PowerShell pipe encoding is uncertain.
The direct client caps input at 2112 KiB and rejects unknown fields, malformed
JSON, multiple JSON objects, and oversized requests. The bridge also caps the
serialized request envelope, so its transport allowance includes overhead.

## Say whose change it is

Only on a desktop that was started with `STREHL_EDIT_HISTORY=on` (off unless set). It
keeps a history of each photograph's edits in `<name>.strehl-history.jsonl`, beside the
settings, and `scripts/bench` reads and adds to the same file. `<name>.strehl-history.spare.jsonl`
is its second copy: what the first file loses at its end is read from there. On such a desktop a
mutation without an author is refused, and nothing is done. `author` stands beside
`command`, with a name of your own that you keep; `why` is a sentence for whoever comes
next. Both are accepted, and ignored, by a desktop without the setting.

```json
{"expected_revision":12,"author":"light agent","why":"the legs were lost","command":{"operation":"set_adjustments","adjustments":{"exposure":0.4}}}
{"expected_revision":13,"author":"light agent","command":{"operation":"switch_step","step":7,"on":false}}
```

`undo` and `redo` take the author's own last step on the photograph and never another's.
`switch_step` switches one step off or on by its number in the snapshot's
`history.steps` (the last 200; the bench shows all), and the others stay. A step that is refused (a place that the person
holds, for example) is the command's error, and the picture goes back to what stands. So
is one that is set aside, because the person changed the same thing and you had not seen
it: it stands in the history, switched off. Look, and send it again if it is still wanted.
While steps beyond a limit of the person's are on (`history.beyond_the_limit`), an export
is refused. When a history is there and cannot be used, so are every export, `undo` and
`redo`: nobody can tell what is limited, or whose an edit is. If a line of it is damaged, the
person can press *Shut out the damaged line* in Develop. The others then go on, and the file
as it was is kept beside it. No command does that for them: a hold of theirs may have stood in it.

A command that changes the photograph is answered when its step is on disk; until then
only commands that read are answered, and others wait in their order. If another program
holds the file for more than 10 seconds, the error says so. The command is not lost and is
not to be sent again: `history.waiting` in a snapshot names it until it is done, and until
then a further command of the same author is refused. An export waits until your last step
is in the picture, for 10 seconds at most, and a look is answered meanwhile too.

A photograph merged again in its own place keeps its history once somebody says that it is
the same one: `merged_again` in `scripts/bench/history.py` if the render left its record
beside the picture, else only the person, in the window. The new master is a step like any
other, and `switch_step` on it goes back to the master before, if that file is still in the
folder. Beside a `master.tiff` that is the old `master.tiff`, kept under another name, since
the window develops it; the old photograph alone is not enough. A `master.tiff` that was
written anew under an unchanged photograph stops the history too, until the person says that it
is the same photograph. `history.of_the_picture` says
which picture is shown, when it is not the last one, or that the old one is gone.

A layer (`layer` in `scripts/bench/history.py`: light of your own over the picture, with a
mask) appears in the open window by itself and is switched like any other step. No command
here makes or changes one, and `set_develop` leaves the layers as they are. While one is on,
the photograph's settings have the number 2, which an older Strehl refuses; so does this one
when it was started without the setting. A Strehl of before that stop writes over a layer, or
exports without it, and says nothing, and no program can find out whether one opens a library. So
`layer` refuses until the person has said it once for the library: Develop, Versions, *Allow layers*,
shown while the setting is on and the photograph lies in this window's library. That writes
`strehl-keeps.json` in the library's root. No command here does it: ask the person.
`history.layers_allowed` in a snapshot says how it stands (null outside the library). An export is
refused while the settings file has a layer that this window does not show. It says what the
layers did to the light (`drawn`, for example) in the file's description, and in
`<file>.made.toml` beside it; `preview` says it in `layers` of its answer and in the picture's
own text. A pure HDR file has no layer that lies after the curve: the answer to `export` names it in
`layers_left_out`, and so does the record beside the file. An AVIF with a gain map has such a layer
in its SDR picture and not in its HDR one: it carries the marks, and the answer and the record name
the layer in `layers_only_in_sdr`. A kept version brings no layer back:
only its step's switch does, and `photo_history.status` says which was left out. If a
layer's pixels are gone or were changed, `history.of_the_layers` says so, nothing is drawn
for it, and exports are refused until its file is back or its step is off.

## Make one deliberate change

Every mutation needs `expected_revision` from a fresh snapshot. The helper's
`call` command passes requests unchanged. It never fills a missing revision, retries a mutation, or
changes a request after a stale-revision error. Read the new state and decide
again if another action has changed the workspace.

For example, select a source using the current revision:

```powershell
$state = python @ctl snapshot | ConvertFrom-Json
$stateExit = $LASTEXITCODE
if ($stateExit -ne 0) { throw $state.error }
$change = @{
    expected_revision = $state.data.revision
    command = @{ operation = 'select_source'; frame = 0 }
} | ConvertTo-Json -Depth 8
[IO.File]::WriteAllText($requestPath, $change, [Text.UTF8Encoding]::new($false))
python @ctl call --request $requestPath
$changeExit = $LASTEXITCODE
if ($changeExit -ne 0) { throw "Source selection failed: $changeExit" }
```

The same command schema supports validated settings and development edits,
regions and annotations, stack start/cancel, source/run selection, project
organization, and exports. A queued result does not establish completion; poll
snapshots and inspect the requested output. The MCP tool catalog exposes the
full current schema and command descriptions.

Stacks also wait in a serial queue. `queue_stack` queues a catalog stack with
its saved recipe and starts it when no other stack runs. It carries the edits
saved beside the stack's newest saved photograph, read again when the run
begins, as an idle Start with that photograph open does; a stack with no saved
photograph on disk queues with no edits. Builds before the quality fixes of
2026-12-20 carried no edits here (hunt log Q62). `remove_queued_stack`,
`move_queued_stack` and `resume_queue` manage it. The same render is never
queued twice behind itself. The snapshot key `activities` lists running and
waiting work with phase, counts and time left, the recent history, and
`queue_paused`. A queue restored after a restart waits for `resume_queue`;
`start_stack` still answers as before and is refused while a stack runs.

The snapshot's `diagnostics.checks` lists the Stack tab's Checks for the render on
screen, live or reopened from its saved log: each row's `title`, `fact` and `mark`
(`fine`, `look`, `failed`, `not_yet`, or `fact` for a row with no threshold). It is
the machine-readable account of what the render gave up: planes stacked from one
shot, the alignment's held-out error against the engine's 4 px line, restoration
from a stand-in fit, highlight groups not used, the lateral-colour refinement not
applied, and a field of view that may be black where no frame reaches.

Imports are constrained to explicit grants. Commands do not grant arbitrary
filesystem access. Metadata cannot accept an arbitrary source or output path.
Exports use the configured destination and do not overwrite existing files.
There is no force-stop, automatic overwrite, automatic mutation retry, or
implicit selection of a source or run in this helper.

## Save and stop

```powershell
python @ctl shutdown
$shutdownExit = $LASTEXITCODE
if ($shutdownExit -ne 0) { throw "Shutdown refused or failed: $shutdownExit" }
```

`stop` is an alias for `shutdown`. This operation takes one fresh snapshot and
sends one revision-bound `shutdown` request. It applies only to an idle headless
workspace and saves before accepting shutdown. Active work, GUI sessions, or a
revision change can cause refusal. A GUI session (`--gui`, or a desktop started
with `--agent`) always refuses `shutdown`: close it through its own window close
(for example `CloseMainWindow` on the process id you started) and watch that
process exit. Inspect the state and decide what to do;
the helper does not cancel, kill, or retry on your behalf. A successful reply
means shutdown was accepted. Observe the published PID exiting to confirm
completion before reusing the catalog.

## Direct client and MCP

If you already have the protected descriptor **path**, the one-shot executable
client avoids the helper entirely:

```powershell
& $exe --control --session 'C:\path\to\session.json'
& $exe --control --session 'C:\path\to\session.json' --request $requestPath
& $exe --control --help
```

This direct client writes one full JSON `AgentReply` on stdout, including an
operation error or image. Usage, input I/O, and transport errors go to stderr.
Exit status is 0 for success, 1 for operation/I/O/transport error, or 2 for invalid
arguments/JSON input. `--help` is human-readable. The Python helper preserves
reply JSON and exit status; it wraps its own operational/transport errors in a
JSON error reply. Argument-parser errors still go to stderr with status 2.

MCP clients can instead start the same executable as
`Strehl --mcp --session <protected-session.json>`. Complete MCP initialization
before `tools/list` or `tools/call`. Available tools include `strehl_snapshot`,
`strehl_metadata`, `strehl_preview`, `strehl_probe`, `strehl_command`, and
`strehl_shutdown`. Both entry points use the same local bridge, request
validation, application command pump, and revision checks.

Headless mode runs the ordinary application state and CPU workers without a
native window or GPU renderer. It is useful for application control and result
inspection. It does not verify native rendering, layout, mouse interaction,
viewer commissioning, or GPU behavior. For those checks, launch a separate
interactive workspace and follow the [desktop build guide](desktop-build.md).

## Check the UI without opening a window

Native Capture is available through `launch --capture --capture-settings PATH`
and `screenshot --route capture --capture-settings PATH --png PATH` (or the older
`--capture`). The settings file
contains pairing credentials; do not include it in reports. Capture screenshots
read live state/preview but never initiate an exposure. `open_capture` selects
the tab in an existing session. Snapshots expose sanitized `capture` state,
preview dimensions, receiver status and completed-stack candidates.
`capture.in_progress` names the run being written (newest registered run with a
capture journal and no `result.json`). `capture.follow` reports stacking during
capture: the switches, and under `checker` the followed run, its `state`
(`running`, `finished`, `failed`, `stopped`), whether it only `observing` another
process's checker, and the counts `checked`, `passed`, `attention`,
`retake_positions` and `align_pairs`, plus `retaken` (planes taken again during the capture). Error
correction is the controller's `error_correction` state, set between stacks
with `capture_command` `{"op":"error_correction","enabled":true}`. `note` says what became of the last
finished capture. `capture.stored_raws` lists, per camera model, the newest
registered run with RAW receipts and its mean original and stored bytes per RAW
and storage encoding. The expected stack size beside the worst case counts every
RAW the plan takes, its highlight groups' too, each at what one run stored at the
same exposure below its base: the newest size sample of that camera at the plan's
ISO, listed as `capture.size_samples` (a finished capture stack, `capture_kind`
`plan`, at least eight RAWs at one ISO, its receipts paired with its journal; read
once on a thread of its own, never the one that polls the host). An exposure the
sample never stored counts at its darkest stored one plus 5 %. With no sample there
is no expected size (never the camera's worst case), and it never exceeds the host's
`storage_required_bytes` for the same RAWs.
`STREHL_PLAN_BYTES=off` gives the size before: the base groups' RAWs at the
newest run's mean. The receiver status carries `archive_format` (2, or 1 when the receiver
writes format 1). `scripts/replay-capture.py` re-creates a recorded run file by file
at its recorded pace and can register it with a scratch receiver configuration.
Use it to exercise this without a camera.

`capture_command` carries a `request` with a unique `id`, the camera's
`camera_revision`, `plan_revision`, `sequence_id`, and a `command` such as
`{"op":"mark","start":true}`. The outer command still needs the application's
`expected_revision`. Use the revisions from a fresh snapshot; never fill them
in after the decision or automatically retry a mutation.

With `STREHL_REQUEST_QUEUE` on (the default; `off` is the client as before), a
request made while another is pending is not refused: it waits, in order, and
`capture.queued_requests` lists the waiting ones' words. Stop, Pause and the
hold releases go ahead of the requests waiting (a Stop takes them with it) and
are offered while any wait. A request that waited goes with its own revisions,
unless the only change since was this desktop's own request before it, so
another controller's change is still refused ("State changed on another
controller"). When a calibration pass ends or is stopped, Stop, Pause and the
hold releases (Release now, Release standing, Release lost, Retry) still waiting
are always sent. Anything else still waiting then is not sent, and the
workspace's line says so ("Not sent, as the calibration ended: ..."). So with the
queue on, `capture_command` can answer "applied" for a request that is later not
sent; main refused such a request at once. A driver must judge a request by the
camera host's state or the log below, never by the call's answer. The desktop keeps a line for each request (sent, queued,
accepted, refused or not sent), each hold request the host makes of it and each
hold answer it posts, in `%LOCALAPPDATA%\Strehl\logs\capture-requests.log`
(turned over to `capture-requests.1.log` past 1 MB, so at most about 2 MB is
kept; a test desktop with a scratch LOCALAPPDATA writes into that; with the
switch `off` there is no such file), and on its standard error, which a
headless launch keeps beside the session file. **A calibration pass whose hold
request the host refuses no longer goes on unheld when that hold says "if it
fails: do not start"** (main went on); one whose holds all say "shoot and mark"
goes on and says so. The stopped pass's words end with what to do. For a hold
from the camera host's holds file (such as Heating): "Put the hold right, or set
on_fail to continue (now stop, in the holds file on the camera host), then
calibrate again". For a hold made on a desktop: "Put the hold right, or tick “If
it fails, shoot and mark the stack” in its settings, then calibrate again". With
one of each, both are given. With `STREHL_REQUEST_QUEUE=off` the pass goes on as before.
With `STREHL_HOLD_LEAVING` on (the default; `off` is the close as before), a
clean close ends with one hold heartbeat that lists no holds, so the host sends
the next hold request to the desktop opened after it. A desktop that is killed,
crashes, sleeps or loses power sends no such heartbeat. For up to 15 s after its
last call the host can still send a hold request to it, and that hold fails
when the request times out (41 s on rig day 10). That case needs a later change
to the camera host. `import_capture` with
an `index` from `capture.completed` rechecks and opens a completed receiver run.
`start_capture_receiver` starts/attaches the background receiver;
`set_capture_compression` changes its new-stack default via `compressed: true`
or `false`. Folder selection remains in the native UI. Closing a headless control
workspace does not stop the Pi or the background receiver.

`calibrate` runs the calibration pass of
[the capture calibration spec](proposals/2026-11-capture-calibration-spec.md)
(camera connected and idle, a host with `exposure_tiers`; no marks needed): a live
sweep of 33 lens positions over 6,000 units around the lens (or the marks' middle
until the lens has moved since it connected), read from the preview after each move.
Where the subject runs off an end of the window, another window of 32 positions is
swept beside it and every sweep is read together, at most three more; at an end of
the lens's travel nothing is added, and that end is named only when the kept range
comes within 375 units of it, two sweep spacings of 187.5 (`STREHL_SWEEP_EXTEND=off`:
the window moved half its width once,
as before). Then a wait until the light has been on 150 s; a test pair at the sweep's busiest position
(the camera's shutter, at most 1.3 s, and five stops under) read by `strehl survey`,
whose body top sets the survey's long shutter; and the survey around the sweep's
range, read by `strehl survey`. Unless the aperture was set by hand since New capture,
the pass works at the lens's preferred aperture (f/8 on the owner's macro lens and
converter, set before the sweep) and after the survey compares its neighbours (f/5.6
and f/11): 17 single RAWs each, a quarter of the survey's measured sharp depth apart,
around the busiest position moved by the lens's focus offset for that aperture, read
against the survey's cluster by `strehl aperture-check` and deleted. Within the error
(two errors of both readings, at least 10 %) the preferred aperture stays; only an
aperture clearly finer moves the camera (to the widest within the error of the finest),
and the survey's values, its summary included, are restated for it (lane qf-apcompare;
before, nine RAWs 0.6 sharp depths apart and a tie went to the widest). The engine's
`check` gains `within_error` (the apertures within the error of the best reading),
`kept_within_error`, and per compared aperture `fine_error_frames` (a delete-one-frame
jackknife), `fine_error_total` (with the tiles' `fine_error`; the one the choice uses)
and `fine_leave_one_out`. `aperture.plan` gives the arms as planned: `raws`, `seconds`
by the host's timing, and per arm `f_number`, `raws`, `spacing`, `seconds`. It then puts
the lens back at the busiest position and the camera's ISO and shutter as they were
(moved with the aperture). It
moves the lens and takes RAWs; the survey's are deleted once read. `stop_calibration`
stops it (or a `calibrate_step`) at once; what was measured stays.
`capture.tools.calibration.pass` reports its `stage` (`aperture`, `sweep`, `light`,
`test`, `survey`, `compare`, `return`, `done`, `failed`), `error`, `stopped_in`, the
sweep's `range`, `busiest` and kept tiles (`kept_by_position`: 33 bins over one window,
bins of one sweep spacing over a grown one), and, only when the kept range reached an
end of the lens's travel, `lens_cut` (`low` and `high`, each `null` or `at` and `met`:
`met` when a sweep of this pass asked past that end and the lens stood there, else
the end the host has recorded, which may fall short of the lens's real end; the
survey then runs to it and the plan's Depth line offers it as the limit, the
starting mark held the approach inside it), the test pair's `test_top`, the survey's
`shutters` and `survey_depth`, its `f_number` and `aperture` (`before`, `left`,
`note` saying why none was compared, and the engine's `check`); `light_on_seconds` beside it is
how long this desktop has seen the light on. Lane qf-survey adds, each only once known:
`sweep_curve_width` (`width`, the median half-height width of the kept tiles' sweep curves,
and `tiles`), `survey_plan` (`w0` and its `source`: `lens memory`, `sweep` or `default`; the
grid's `spacing`; the `cluster`'s `count` and `spacing`; `raws`; `seconds` by the host's
timing; `deadline_s`, the survey capture's deadline from its Start) and `survey_progress`
(`done`, `total`, `left_s`). The survey gives up when its plan's deadline passes, or when no
new RAW has been taken and the lens has not moved for the larger of 60 s and five of its
intervals between RAWs; the host is then asked to stop it, as `stop_calibration` does. `prove` with `count` (1 to 10) takes that
many proof planes at the busiest position exactly as the plan stands, each a test run
of the base group (and of the highlight group when the plan has them) checked by
`strehl pixel-shift` and then deleted; a finished pass takes one by itself.
`capture.tools.calibration.proof` reports `running`, `error`, the `results` (verdict,
reason, `retake`, `local_px` against `limit_px`, `residual_px`, `seconds`) and their
`line`. `measure_stillness` (capture item C3) takes the stillness probe at the busiest
position: two four-shot groups, the plan's shutter and the offered one nearest an
eighth of it, read by `strehl stillness probe` and then deleted; with
`capture-plan.json`'s `plan.stillness_probe` on, a finished pass takes one after its
proof plane. `capture.tools.calibration.stillness` reports `running`, `wanted`,
`error`, the `probe` JSON when measured since the pass began, and its readout `row`.
With `capture-plan.json`'s `plan.exposure` set to `by-capture-time` (capture item C1;
default `as-today`), a finished pass fills the shutter and ISO by the light a capture
collects per second of capture time; `capture.tools.calibration.exposure_rule` reports the
`choice` (chosen and next candidate, the stillness used, the expected displaced groups,
the profile) and its readout `rows`, or an `error` saying why there is none, and is null
with the switch off. `capture.tools.calibration.plan_settings` is the file as read. A
camera's exposure profile is the `exposure` table of its data profile,
`crates/strehl-core/profiles/<model>.toml` (one TOML document per camera model, read by
`strehl_core::profile::data_document` for the engine and the desktop), or the user's own
`capture-camera.toml` beside `capture.json` (the same form: its `model` and an `exposure`
table): what is true of the camera body only. What is true of the stand (the stillness probes,
hence its stillness, the longest shutter measured and the probe's error floor) is kept in
`capture-lens-memory.json` under `stand`, written once a probe is conclusive; a rig with
none keeps the calibration's 1.3 s and the readout's "Assumed" row says so. The
`choice` also carries the detail kept against the as-today shutter (`detail`, at least
0.97), the highlight groups' time in each candidate (`rungs_s`) and the capture time with
the choice and as today (`time`).
A finished pass keeps its survey's RAWs until Start, New capture or the next
calibration (`survey_kept`); `pin_core_sample` with a `column` and `row` of the
survey's 64 px tile grid reads that tile's core sample from them
(`capture.tools.calibration.core_sample`: the tile, its focus, the three frames' focus
and its contrast curve). `resume_calibration` runs a stopped pass's remaining stages
from the light's wait on. `search_whole_travel` runs the pass after a search of the
lens's whole travel, 1,200 units apart, for a subject re-staged since the marks (about
a minute more). `accept_calibration` takes each value a finished pass gives (range, step,
shutter) that differs from the plan, as the review card's Accept all does; marks that
already fit the measured in-focus range stay. `proof_picture` takes one frame where the lens
stands at one shot and f/22 (or the lens's nearest below), at the shutter that keeps
the exposure (30 s at most, the shortfall said), puts the camera's shots, aperture and
shutter back even after a failure, develops the frame for the canvas and deletes its
RAW; `capture.tools.proof_picture` reports its `stage` and `line`. It needs a host
with `capabilities.aperture`.

`check_lamp` (frontier C5) takes twenty identical single RAWs where the lens stands
(a four-shot camera is set to one shot and put back), reads each frame's whole-frame
level on this PC and deletes the RAWs. `capture.tools.lamp_check` reports its `stage`
(`idle`, `running`, `measuring`, `failed`), the lamp's `state` (`unchecked`, `steady`,
`not_steady`, or `switched`: the desktop saw the lamp switched since the check), the
plan column's `line`, the `result` (`steadiness`: `rms`, `largest_step`,
`largest_step_at`, `trend`, `steady` against `threshold` 0.005, and its `unix` time) and
the lamp `setting` (`check_in_calibration`, `rung_rule`, `ripple_hz`). Frames taken by
hand are read by the engine alone: `strehl lamp-check <folder> --json <file>` reads a
capture folder's journal or every RAW of a folder in name order.

`cancel_lamp_check` is the check's Cancel: while its frames are taken the host is told
to stop and the camera's shots are put back; while they are read the reading stops and
`stage` becomes `failed` ("The lamp check was cancelled"). `cancel_stillness_probe` is
the stillness probe's Cancel: while a run is taken the host is told to stop and the
plan's shutter goes back once it is idle; while the frames are read the reading stops.
The probe's runs are removed and `capture.tools.calibration.stillness.error` reads "The
stillness probe was cancelled". A Start straight after a probe's Cancel may be refused
with "Waiting for the cancelled stillness probe's run to stop on the camera host" until
the host has ended that run. Both Cancels are refused, with the reason, when nothing runs.

"Measure this hold" (frontier C8 step 6) is driven by the hold row's buttons, one
operation each: `hold_measure_open` with the hold's `name` (as `capture.state.holds.entries`
lists it) opens its explanation and takes nothing; `hold_measure_start` starts it (probes
with the hold applied, released, applied again, five minutes each, a held phase after its
settle wait; it takes RAWs);
`hold_measure_done` is Done after an `ask` hold was set, or put back, by hand;
`hold_measure_stop` stops it (whatever it applied is released and a probe it asked for
is cancelled); `hold_measure_close` is Cancel on the explanation or Close on a finished
or stopped measure. Each is refused, with the reason, where the panel does not offer
that button; `capture.tools.hold_measure_refused` says why Measure is not offered (null
when it is). `capture.tools.hold_measure` (null when none is open) reports `name`,
`route`, `stage` (`explain`, `measuring`, `applying`, `releasing`, `by_hand`, `done`,
`failed`), `running`, the `phase` being measured (`index` of `of` 3, `kind` `released` or
`held`, `elapsed_seconds`, `left_seconds`, `probes_read`), `probes_asked`, `probes_read`
per kind (each probe is two four-shot groups at one focus position), `probe_waiting`,
`failures_in_a_row`, `left_seconds` (the phases' time left, without the host's apply and
release waits), and the result: `verdict` (`helps`, `no_difference`, `worse`,
`inconclusive`), `speed` (`fast`, `slow`, `partly fast` or null), the engine's whole
`comparison` (its per-shutter `arms` with `kept`, `err`, `loss`), `probe_reading` (the
probe's own long-against-short reading, a second line), `offered_settle_s`, `error`, and
the panel's words: `status`, `by_hand`, `lines` and `failed`.

These controls have helper commands of the same form as `shutdown` (one fresh snapshot,
one revision-bound request, never retried): `cancel-stillness-probe`,
`cancel-lamp-check` and `hold-measure open NAME | start | done | stop | close`.
`hold-measure state` reads `capture.tools.hold_measure` and `hold_measure_refused` from
one snapshot and changes nothing. Each prints the reply, and exits 1 with the reason
when the workspace refuses.

```powershell
python @ctl hold-measure open 'Heating'
python @ctl hold-measure start
python @ctl hold-measure state
python @ctl hold-measure stop
python @ctl hold-measure close
python @ctl cancel-stillness-probe
```

A hold's other buttons are one operation, `capture_hold`, with a `button` naming the
`action` and the hold by `name` as `capture.state.holds.entries` lists it: `enable`
(with `enabled`), `earlier`, `test`, `release_now`, `retry`, `dismiss` (Done on "you can
put it back now", or Dismiss on a hold whose desktop was lost: nothing is run and its real
state stays unknown), `release_lost` (Release now on a hold whose desktop was lost: a
connected desktop that runs it runs its release program), `tick` (with `ticked`), `remove`, `use_settle` (with the `settle_s` a
finished measure offered), `release_standing` (no name), and `define`, the form's Save:
`hold` with `name`, `route` (`ask` or `outlet`), `line`, `outlet`, `settle_s` (default
0), `max_minutes` (90), `shutter_at_least_s`, `on_fail_continue`, `enabled` (true), and
`previous` to change a hold made here. Each is refused, with the reason, where the
holds' rows do not offer that button (the rows and the operation read one test). A
`command` hold, or any hold of a settings file, is never defined, changed or removed
through the interface, and no program or argument is ever taken (the form has no such
field; the host refuses the same through `capture_command`). `capture_command` refuses
`hold_desktop` and `hold_result`, the desktop hold runner's own reports to the host, which
would let a caller make the host believe a hold was applied or released. The host's answer to the
request it sends arrives as for any capture command (`capture.command_error`).

`use_exposure_rule` is the exposure rule's "By capture time" (frontier C1, with
`capture-plan.json`'s `plan.exposure` set to `by-capture-time`): the rule's shutter, ISO
and highlight groups, as its button applies them; refused while the rule is off, has no
choice, the camera is not ready, or the choice is in use. `set_lamp_setting` sets the
rig settings' lamp rows: `check_in_calibration`, `rung_rule` and `ripple_hz` (100 or
120); absent fields stay, and the file beside `capture.json` is written as the rows
write it (`capture.tools.lamp_check.setting`).

`set_step_offer` with `enabled` is the Depth step's "Offer the measured step after a
calibration" (off by default; saved in `capture-step-offer.json` beside `capture.json`,
`{"offer": true}`, written only when the option is changed). With it on, a calibration's
survey also measures the finest detail's through-focus width, and the planner works out
the step that width allows; the calibration still fills its own step. Once its fill is
on the camera host, the Depth step shows the measured step as a line under the step
table: `capture.plan_view.step_offer` gives its `state` (`offered`, or `in_use` after
Use while the plan still is the offer), its `line`, the actions' words (`use`, `keep`),
the `step`, the `bounds` Use leaves, the `ends` the planner needs, and the `planes`
against `planes_now`; null when nothing is offered (option off, no calibration, no width
measured, one the planner cannot use, a stale calibration, a measured step finer than the
plan's, or nothing to change). `step_offer` with `answer` `use` is "Use step N": the
owner setting by hand what the line lists (Start and End moved out where the planner
needs the subject's ends seen in focus, never in and never past the lens's travel ends;
the step; highlight groups spaced no wider in focus), each sent once the camera is ready
and each held as a hand edit holds it, so a later calibration does not move it. Marks
set by hand are offered too: never narrowed, moved out only with Use. Accept all takes
the calibration's values as it says, which ends the Use: it also puts back the highlight
groups' spacing Use set (the review card names it while it stands) and releases the
exposure hold Use took. `keep` is "Keep mine": the line
goes until the next calibration. Both are refused, with the reason, when no line is
offered; `use` also while the camera is not ready for a change.
`capture.tools.step_offer` reports `on`, the last calibration's `offer` (`step`,
`bounds`, `today`, `every`, `answer`) and `why` there is none. With `capture-plan.json`'s
`plan.step` set to `coherent-width` the planner already sets the step and nothing is
offered.

`capture.plan_view` gives the Capture step's words, so they are read without a
screenshot: `preflight` (`ready`, `summary`, the strip's `chips` with `label`, `mark`,
`sentence` and `fix`, the lamp's among them, and every `blocker` with `check`, `chip`,
`sentence`, `fix`); `footer` (`ends`, the `disk` row, `disk_refused` when the plan does
not fit and the `remedies` row then shown); `calibration` (`stage`, `doing`, the
`readout` rows, `calibration_cost`, `survey_price`: the survey's size and time at the
plan's range, said beside Calibrate before a pass, `probe_line`, `stale`, `proof`); `lamp` (`running`,
`line`, `history`, `measure_again`); and `holds` (null without holds: the standing
`notices`, each entry's `words`, the `standing` lines, the by-hand `asks` with `ticked`,
`caps`, `held` during a capture, `alerts`, `reminders`, the `test` line, `error`,
`desktop_error`, `can_define`, `can_stand`, `measure_refused`). The words are the
station's, in English, and may change with the interface; key on the codes (`check`,
`fix`, `mark`) where one exists.

With `STREHL_CAP_WORDS` on (the default; `off` shows the host's own cap line and
"Heating released", as before), `caps` holds the desktop's own line for each hold
whose cap falls inside the plan. It is timed by the plan view's own estimate and
says when and at about which plane, for example "Heating will be released at
13:55, about plane 52 of 70: it has been held 74 of its 90 minutes; release it now
and Start holds it afresh after its settle, or split the stack". A plan that ends
inside the cap has no line. At the cap the hold's line in `held` reads "Heating
released by its 90-minute cap at 13:55: planes from 54 on were shot after the
release". The plane comes from the stack's journal on this PC; until that line
has arrived the words end at the time.

Helper commands of the same form: `hold ACTION --name NAME` (with `--enabled on|off`,
`--ticked on|off`, `--settle-s N`, or for `define` `--hold FORM.json` and
`--previous NAME`), `use-exposure-rule`, `set-lamp-setting [--check-in-calibration
on|off] [--rung-rule on|off] [--ripple-hz 100|120]`, `step-offer on|off|use|keep`,
and `plan-view`, which reads `capture.plan_view` from one snapshot and changes nothing,
as `step-offer state` reads `capture.tools.step_offer` and the line.

`start_capture` is the plan's Start with its preflight (`{"op":"start_capture"}`;
`"subject"` names the plan's subject as the owner would type it, which the preflight
requires); with
`"guide_frames": true` it first takes guide frames: single frames at f/22 (the shutter
that keeps the exposure, 30 s at most) every 36 plan steps across the marked range,
ends included (at most 12), as a survey run, puts the camera's shots, aperture and
shutter back, starts the stack, moves those frames into the stack's `guide/` folder
once it exists, and takes the same frames again after the stack completes.
`guide/guide.json` (schema `strehl-guide-v1`) lists each frame's file, focus position,
`when` (`before`/`after`), f-number, ISO and shutter; each sweep's journal is kept
beside them. With "power the rig down" on, the stack is started with the power kept
on (`start` with `keep_power_on`, a host with `capabilities.start_keep_power`) and the
light and camera are switched off after the second sweep. A failed first sweep starts
no stack; a stack that does not complete gets no second sweep.
`capture.tools.guide_frames` reports `on`, `stage` (`idle`, `before`, `stack`,
`after`, `done`, `failed`) and `line`. The plan's "Guide frames before and after"
option is the owner's switch for the next Start (off in each new desktop).

`calibrate_step` (with the start and end marked and the camera idle) takes
single RAWs across the marked range and measures how far detail stays sharp: on a
host with `exposure_tiers`, a survey at two shutters read by `strehl survey`
(also the subject, its depth and the exposure advice), else 25 RAWs at one
shutter read by `strehl focus-step`. The dense cluster (25 positions 8 units
apart) is centred on the marks and runs past them when the range is shorter,
inside the lens's known ends; when nothing is measurable a second survey at four
times the spacing follows. It deletes the survey and puts the camera's
pixel-shift mode back, also when it fails or is stopped (it then waits for the
host and reports the failure once four-shot is set again); the host leaves the
camera at the shutter it found. `capture.tools.calibration` reports its `stage`
(`switching`, `capturing`, `measuring`, `restoring`, `done`, `failed`) and, when
done, the `result` with `width` (focus units) and `suggested_step`. Applying the
step is a separate `settings` capture command. `measure_focus_step` with an
`index` from `capture.completed` measures a completed capture
(`capture.tools.focus_step`). `compact_capture` with an `index` and `apply: false`
estimates a completed capture's calibrated compaction and writes nothing
(`capture.tools.compact_estimate`); `apply: true` compacts it (not lossless;
`capture.tools.compact`) and is refused unless that capture was estimated first.

Capture commands also include `{"op":"focus","target":37308}` (absolute
normalized focus, while idle) and `{"op":"pixel_shift","shots":4}` (or `1`).
Use `pixel_shift_options` from state for capability detection. `initial_seconds`,
`raw_max_bytes`, `storage_required_bytes` and `storage_error` describe the current
plan. The controller independently checks fresh disk capacity before starting;
an accepted command is not evidence that an oversized stack began. Confirm its
phase, sequence ID and status message. Never replay a rejected or unanswered
shutter request automatically. Pairing keys and QR contents are excluded from
public snapshots.

The offscreen path paints the real workspace with egui and wgpu into a texture,
then saves the GPU readback as a PNG. It creates no native window or graphics
surface and sends no operating-system mouse or keyboard events. It requires a
working GPU backend; ordinary headless command control does not.

```powershell
python scripts/strehl-control.py --exe $exe screenshot --source 'D:\captures\stack' --metadata --output-dir 'C:\workspace\results' --png 'C:\workspace\metadata.png' --size 1440x940
$renderExit = $LASTEXITCODE
if ($renderExit -ne 0) { throw "Offscreen render failed: $renderExit" }
```

`--metadata` opens the native bracket explorer after import. The screenshot waits
for metadata and source previews, with a 60-second overall readiness/readback
limit. It refuses an existing PNG. A separate catalog is derived beside the
screenshot unless `--catalog` is supplied. Use a dedicated output/state folder.
The offscreen runtime cancels and waits for its owned metadata worker before
returning any render result. The 60-second render budget excludes that
cooperative cleanup. The helper waits up to 70 seconds for the process; if that
expires, it requests termination of only its owned process tree and waits to
reap the parent. Tree termination and the final parent wait each have a further
10-second allowance. A tree-cleanup failure is logged and reported as
unconfirmed descendant cleanup, even if a fallback parent kill succeeds.
A timed-out screenshot is never reported as successful and is not retried.
On normal completion the helper checks the PNG header, dimensions and final
IEND chunk. Its screenshot command does not require `--session-file`.
This is the SDR workspace rendering path; it does not validate native monitor HDR
presentation. The normal interactive `--screenshot` option remains available.

### Stations and themes

`--route` opens a Studio 2 station: `library`, `subject`, `capture`, `stack`,
`engine` (the Stack station's engine room), `develop` or `export`. It is applied
after the launch's document is opened, so `--open-run DIR --route develop`
renders that run's photograph in Develop. `subject:NAME` or `subject:ID` opens
that subject's page (the name is matched without regard to case); a plain
`subject` opens the open stack's subject, else the subject with the most renders.
`--theme graphite|instrument|lightbox` sets the theme for that render only; the
owner's Preferences (`studio.json` beside the catalog) are never written by
offscreen or headless runs. The older `--edit`, `--export` and `--projects` flags
are forwarded too and open the Develop, Export and Library stations.

More of the shell and the stations can be drawn without input:

| Option | What it draws |
| --- | --- |
| `--overlay projects` | the project tree drawer over the station |
| `--overlay activity` / `agent` | the Activity log or Agent drawer |
| `--overlay palette` / `preferences` | the command palette, or Preferences |
| `--plane-hold N` | the Stack station holding plane N (from 1) beside the photograph |
| `--capture-fixture plan` / `flight` / `glance` | Capture from a fabricated state (a synthetic subject); no camera host is reached |
| `--capture-fixture plan+survey` | The plan with a two-shutter survey's choices, highlight groups' row, an outline and the automatic selection's panel (pass it to the executable; the helper lists the three base fixtures) |
| `--capture-fixture plan+step-offer` | The plan calibrated, its survey with a measured width the planner can use: with `capture-step-offer.json` `{"offer": true}` beside `--capture-settings`, the measured step's line in Depth; `plan+step-offer-used`: the plan as Use leaves it, after Use, the line in use; `plan+step-offer-marked`: Start and End marked by hand, wider than needed, the offer the step only |
| `--capture-fixture plan+picker-iso` / `-shutter` / `-aperture` | The plan with that exposure picker's list open (use a tall `--size`, such as 1440x1700, to reach the Exposure step) |

The helper's `screenshot` forwards all of them; `--route` alone is enough to
name what to render (no `--source` or `--open-run` needed for `library`,
`subject` or `capture`).

```powershell
python scripts/strehl-control.py --exe $exe screenshot --open-run 'C:\Users\me\Pictures\Strehl\strehl-run' --catalog 'C:\scratch\catalog.json' --route stack --plane-hold 150 --theme graphite --size 1680x1050 --png 'C:\scratch\stack.png'
$renderExit = $LASTEXITCODE
if ($renderExit -ne 0) { throw "Offscreen render failed: $renderExit" }
python scripts/strehl-control.py --exe $exe screenshot --catalog 'C:\scratch\catalog-2.json' --route 'subject:Blue weevil' --overlay projects --png 'C:\scratch\subject.png'
```

The executable accepts the same options directly with `--offscreen-screenshot
PNG`. Readiness waits for the photograph on Develop and Export, for the Library's
pictures and source checks, and on Capture for the station's state and the top
bar's rig lamp to agree. Use a copy of a catalog for every render: an offscreen
run may save the catalog it was given.

To draw Capture against a camera host without a camera, run the host's simulator
on this PC with scratch settings: `strehl-capture-headless --config host.json
--demo`, where `host.json` names `bind` `127.0.0.1:PORT`, a 48-hex-digit
`pairing_key`, a private `lan` such as `10.0.0.0/24` and scratch folders for the
journal and transfer state. Point a scratch `--capture-settings` file at
`http://127.0.0.1:PORT` with the same key and LAN, and a `receiver_config` path in
scratch. The simulator never opens a camera or transfers a RAW; `capture_command`
requests (`connect`, `focus`, `mark`, `settings`, `capture_positions` with `kind`
`test`, `start`) then change the state the next render shows.

Snapshots carry additive `route` (`key`, `station`, `drawer`, `focus`), `notices`
(the 16 newest, with `severity`, `source`, `read` and `resolved`) and `activities`
(`current`: what runs and waits, with `kind`, `state`, `phase`, `done`, `total`,
`eta_seconds`, `queued` and whether it can be stopped; `history`; `queue_paused`);
`status` and `error` keep their meaning. Catalog entries in `projects` have the
`kind` `Subject` for subjects and a `subject` for the subject a stack belongs to.
`create_subject` (`name`, `parent_id`), `move_node` (`id`, `parent_id`) and
`set_subject_meta` organise the Library; `import_stack` with a `parent_id` puts the
new stack there, named after its folder (a camera folder such as `100MSDCF` takes
its parent folder's name), and without one creates a project called `name`.
`export` adds the format's extension (`.jpg`, `.tiff`, `.png`, `.avif`) to a
`file_name` that has none.

### Clear dust on the ground

`clear_ground_spot` is Develop's **Heal** tool in its **Clear to ground** mode, a
click at `at` (normalized photograph coordinates) with the measured ground key on.
It clears the small lit dot within `reach_px` photograph pixels of `at` (8 when
omitted) to the ground's black, or restores the cleared dot there; it refuses a lit
area larger than the size limit (part of the subject) and a photograph without the
ground key. The reply's `result` says what happened in the tool's words and
`ground_spots` counts the cleared dots. `restore_ground_spots` restores them all.
Both are one undo step and need `expected_revision`.

```json
{"expected_revision":12,"command":{"operation":"clear_ground_spot","at":[0.0862,0.4734],"reach_px":8}}
```

`launch --open-run DIR` opens a saved run already present in `--catalog`, as the
screenshot command does. For a screenshot of the tool, `screenshot --clear-to-ground`
opens Develop with the Heal tool in that mode (its cleared dots ruled in squares),
and `--photo-scale S` with `--photo-center X,Y` shows the photograph at S screen
pixels per photograph pixel (1 is 100 %).

### Relief

`set_relief` sets Develop's **Relief** for the whole photograph: `strength` from 0
(off) to 1.25; 1 is the look the owner was shown. It is one undo step and needs
`expected_revision`. The value is never part of `development` (the recipe file
cannot hold it; it lives in `<name>.strehl-relief.json` beside the edits), so a
snapshot reports it as `relief`, `relief_maps_built` counts the maps this program has built
for it since it started (for timings), and `relief_held` gives the control's words when
that file could not be read. `set_develop` keeps the current Relief.

```json
{"expected_revision":12,"command":{"operation":"set_relief","strength":1.0}}
```

### Key areas: `set_key_area`

`set_key_area` says what the black key does in one region: `key` (as everywhere),
`keep` (the key takes nothing there) or `black` (the region is ground). It is one undo
step and needs `expected_revision`. Where regions overlap, `black` wins. The choice
fades in over a narrow edge inside the region, never outside it. Draw a `keep` region
inside the subject: ground it covers is no longer black. It acts with the ground key or
a dark key; a light ground's key has no areas. The choices live in
`<name>.strehl-key-areas.json` beside the edits, never in `development`; `set_develop`
keeps those whose region is still there. The file holds each region's outline as a
short text (`outline`); a choice whose region has another outline when the photograph
opens is left out, and Develop says so. A snapshot's `key_areas` lists them (`areas`),
says whether they act now (`act`) and, when their file could not be used, why (`held`).
The desktop shows the choice in the Adjust panel, under **Adjusting**. For a screenshot
of it, `screenshot --route develop --overlay develop-key-area` opens Backdrop with the
first such region selected, and `develop-key-marks` turns Clipping on too:
green is what a `keep` region gives back.

```json
{"expected_revision":12,"command":{"operation":"set_key_area","region_id":"region-3","choice":"keep"}}
```

### Crop and straighten: `set_plate` and `place_plate`

`set_plate` sets Develop's crop and straighten frame: `center` and `size` in the
photograph's pixels (`size` is the finished picture's) and `turn_deg`, how far the
picture is turned clockwise (0 when omitted). The frame may pass the photograph, where
it is pure black. Without `frame` it is the whole photograph, unturned. A frame no
older crop can hold lives in `<name>.strehl-plate.json` beside the edits, never in
`development`; `set_develop` keeps it unless it brings another `crop`.

`place_plate` places the frame on the subject's outline with one end of its long axis
up. `other_end` says which end is the head: look first, it is never guessed. `fill`
(the share of the frame the outline fills, 0.2 to 1) and `aspect` (`2:3`, `4:5`, `1:1`,
`photo`, `free`) are kept for the next photograph, as the tool keeps them. The first
call on a photograph may be refused while the outline is read; send it again.

Both are one undo step and need `expected_revision`. A snapshot's `plate` reports the
frame in effect (`own_file` when the plate's file holds it), the outline once read (its
axis, clockwise from up, both ends, and its box at the present turn; `doubt` says why it
should not be trusted when it reaches the photograph's edge or is under 2 % of it), the
margin, the shape, `held` when the plate's file could not be used, and `note` when a
change of the frame removed a crop that an older build had left beside the plate.

```json
{"expected_revision":12,"command":{"operation":"set_plate","frame":{"center":[4616.1,3220.5],"size":[6762,10143],"turn_deg":-0.7}}}
{"expected_revision":12,"command":{"operation":"place_plate","other_end":false,"fill":0.84,"aspect":"2:3"}}
```

For a screenshot of the tool, `screenshot --route develop --crop-tool STATE` opens it:
`open`, `head` or `other-head` (that end of the outline turned up), or `turning=DEG` (as
it looks while the photograph is being turned; nothing is saved). `head` and `other-head`
save the frame as any edit is saved: use a copy of the run.

## Measure smoothness: input-to-frame-out traces (U63)

`--input-script SCRIPT.json --frame-trace OUT.json`, beside `--screenshot` or
`--offscreen-screenshot`, makes the desktop play a deterministic scrub, zoom and pan
into its own egui input once the workspace is ready (the screenshot's readiness),
record every frame, write `OUT.json`, then take the screenshot and exit. The script's
pointer and wheel events are made inside the process; no operating-system pointer or
key is touched. Without the two options nothing is recorded and the painter observer
is not installed. `scripts/check-smoothness.py` prepares an isolated copy, runs one
traced launch, summarises and gates:

```powershell
$exe = 'C:\path\to\Strehl.exe'
python scripts/check-smoothness.py run --exe $exe --run 'C:\Users\me\Pictures\Strehl\strehl-run' --catalog 'C:\Users\me\AppData\Local\Strehl\projects.json' --out 'C:\scratch\smooth-a1'
$runExit = $LASTEXITCODE
if ($runExit -ne 0) { throw "Traced run failed: $runExit" }
python scripts/check-smoothness.py compare 'C:\scratch\smooth-base\result.json' 'C:\scratch\smooth-a1\result.json'
$gateExit = $LASTEXITCODE  # 0 no regression, 1 regression, 2 not comparable
```

`run` copies the saved render's photograph, log, edits and masters (never RAWs) as
`check-display-performance.py` does, points `LOCALAPPDATA` at the output folder and
strips every other `STREHL_*` variable. The catalog is only read. It opens the Stack
station (`--route` to change; `--capture-fixture flight` with a zoom-and-pan
`--script` for Capture's plane view) at `--size` (default 1680x1050). It is offscreen
by default, through the helper's `screenshot` command (which forwards
`--input-script` and `--frame-trace` and then waits up to 250 seconds). `--window`
opens a real native window instead: do not move the mouse over it while it runs.

The default script hovers the Stack station's depth rail across and back (240 moves,
8 ms apart), wheel-zooms the photograph 16 notches in and 8 out (40 ms apart), then
drags it round a loop (240 moves, 8 ms apart). Each phase ends with 600 ms of settling
that still counts. With `--capture-fixture` the default scrub instead drags along
Capture's plane strip (`"press": true`; that strip scrubs by dragging), and the zoom and
pan act on the plane picture. The script names targets (`scrub`, `photo`); the Stack
station (depth rail, photograph) and Capture's plane view (plane strip, plane picture)
report where they are drawn each frame. A phase whose events found no target is marked
invalid. Script fields per phase: `name`, `kind` (`scrub`, `zoom`, `pan`, or `undo` for Ctrl+Z), `steps`,
`interval_ms`, and `passes`/`press` (scrub), `notch`/`out_steps`/`at` (zoom), `radius`
(pan); top level `schema: 1` and `settle_ms`.

What one frame record holds, on one process clock:

| Field | Meaning |
| --- | --- |
| `input_ms` | Scheduled time of the oldest scripted event the frame consumed |
| `begin_ms` | The frame's raw-input hook (the frame reflecting the input begins) |
| `poll_ms` | Part of `update` taking worker results: decodes, textures, engine events |
| `update_end_ms` | End of `App::update`: layout and the app's paint |
| `paint_start_ms`, `uploaded_ms` | Renderer start (after tessellation); egui texture deltas and buffers written |
| `acquired_ms` | Window: swapchain image acquired (vsync or back-pressure wait) |
| `submitted_ms` | Queue submit returned |
| `presented_ms` | Window: `present()` returned. **Frame out** in a window |
| `gpu_done_ms` | Offscreen: the GPU finished the submission. **Frame out** offscreen |
| `scanout_ms` | Window on DX12: the vblank DXGI frame statistics report for this present, when reported |
| `photo_settled` | The photograph is developed with the current edits and sharp at the view's level. Its tiles are uploaded on a worker and are not in `texture_bytes` |
| `photo_view` | The part of the photograph in view: left, top, right, bottom, 0 to 1 |

"Input-to-photon" here means scheduled input to frame out (`latency`), plus input to
the DXGI vblank (`latency_scanout`) in a window when Windows reports it. It does not
include the mouse, driver and OS input path before an event exists, the compositor
and monitor after the vblank, pixel response, or photograph detail tiles that arrive
in later frames (the frame that reflects the input may show a coarser tier). The
script's events arrive on a fixed grid. A frame waits for its event as an OS event waits
for the next frame. Offscreen frames are painted on a fixed 60 Hz grid; the GPU wait
there is synchronous.

Per phase the summary gives p50, p95, p99, max and the frames over 16.7 ms and
33 ms for `latency`, `latency_scanout`, `frame_time` (begin to frame out) and
`interval` (frame out to frame out between consecutive input frames). It gives the same
for each stage (`wait`, `poll`, `update`, `tessellate`, `upload`, `acquire`, `submit`,
`present`, `gpu`, `scanout`). Spikes (frame time over 16.7 ms or latency over 33 ms) are
each charged to their longest stage. `compare` fails (exit 1) when a phase's p95 or
p99 of `latency`, `frame_time` or `interval` exceeds the base by more than
`--rel-tol` (0.10) plus `--abs-tol-ms` (1.0). `latency_scanout` is gated too when
both runs cover at least 90 % of input frames. It refuses (exit 2) a different mode,
script or canvas size, or an invalid phase.

`STREHL_FRAME_TRACE_DELAY_MS` (test only; `run --delay-ms N`) sleeps N ms in every
update while a trace runs, an input made to fail the gate. Timings are evidence only
on an idle PC. Run base and candidate alternately (ABBA) on the same build
machine and record the host load. The tolerance is a starting value; calibrate it
with A/A runs before trusting a pass.

## Export the ticked presets

The Export station's **Export N files** has its own operation. It runs every
ticked preset through the same batch as the button, for the open photograph:

```powershell
python @ctl export-ticked
$exportExit = $LASTEXITCODE
if ($exportExit -ne 0) { throw "Export refused or failed: $exportExit" }
```

The helper takes one fresh snapshot and sends one revision-bound request:

```json
{"operation":"export_ticked_presets"}
```

It takes no folder and no path. The files go to the folder chosen for the
subject in Export → Destination. When none is chosen, the operation uses the
photograph's export folder (the one `export_capabilities.destination` names)
and remembers it for the subject, as choosing it in the station does. It is
refused as the button is: a batch already running, the photograph still
opening, the presets still loading, or nothing ticked. The reply names the
ticked presets; a queued reply is not completion.

Read `export_capabilities.station` in snapshots: `ticked` (each preset's id,
name and summary), `running`, `result` (the line the station shows when the
batch ends) and `error`. `one_file` is `hidden`, `offered` or `unreadable`: the
"Both in one file" choice (lane d6-gainmap; on by default since 2026-12-16,
hidden with `STREHL_GAIN_MAP=off`). A preset marked for one file while the
switch is off writes its HDR file, and `result` says so.

## Export an independent-view bundle

An Independent views result keeps each photograph and focus map in its own coordinates. Open a completed result and choose **Export view bundle…** beside the view selector or in Export. Choose a fresh folder name. The app copies the bound photographs, linear masters, focus maps, original identity metadata and receipts. It preserves recorded original paths as provenance; it does not copy RAWs or developed edit versions. Selected-photograph export remains a separate action.

The control command uses an explicitly shared destination parent and a fresh child name:

```json
{"operation":"export_view_bundle","grant_id":"folder-1","relative_parent":"exports","folder_name":"insect-views"}
```

Read `export_capabilities.view_bundle` in snapshots for availability, busy state and the last completed destination. A queued response is not completion. `cancel_view_bundle_export` requests cooperative cancellation. Cancelled or failed copies may leave an incomplete folder, but the root `completed.json` is published only after every copied binding verifies. Choose another fresh destination for a retry. Reopen the exported folder with `import_completed_session`; original capture access is not required. Focus ordinal/width/support maps are descriptive within each view, not metric depth or a relative camera pose.

Use `select_session_output` with a zero-based `index` from the current session's output list to choose an aligned layer or independent view. The app rechecks the selected retained photograph/master/report hashes in the background, then saves the selected output in history. Poll `session.selection_busy` and `session.selected_output`; a queued response does not establish the switch. An invalid index, different saved directory or changed artifact refuses without changing the current photograph or saved recipe.
