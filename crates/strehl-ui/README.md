# Strehl desktop

Strehl is a native Rust workspace for RAW focus stacking. Windows is the primary
desktop target; source import currently accepts Sony ARW brackets. The application
includes its processing engine. Stacking folds on an eligible GPU when the machine
has one and on the CPU otherwise, with identical pixels; the GPU also draws the
workspace. See the [build prerequisites](../../docs/desktop-build.md).

For scripted work, use the [local control guide](../../docs/desktop-control.md)
and [`strehl-control.py`](../../scripts/strehl-control.py) to launch a headless
workspace, read state, inspect metadata, and send revision-checked commands.

Build a source-inclusive package and launch the application from the repository
root:

```powershell
./scripts/package-desktop.ps1 -Destination ./outputs/strehl-desktop
./outputs/strehl-desktop/Strehl.exe
```

Choose a fresh destination: the packager refuses to overwrite an existing package.
The package includes **Strehl.exe**, the standalone **strehl-cli.exe**, the matching
source and rebuild instructions. Keep the source kit and licence notices with
redistributed binaries; see the [RAW decoder notice](../../docs/raw-decoder-notice.md)
and [release checklist](../../docs/public-release.md).

**Working with a stack**

The top bar holds the five stations, in the order a stack lives:
**01 Library**, **02 Capture**, **03 Stack**, **04 Develop** and **05 Export**.
A mark beside each of the last four says whether that step is done, running or
still to do. To their left, the breadcrumb names where you are (Library /
subject / stack / render, then the version or the engine room); a subject in it
opens that subject's page. To their right: the rig (camera and light), what is
running, and **Ctrl K**. The hint bar along the bottom lists the keys of the
open station, and the window's last undo.

| Key | Where | What it does |
| --- | --- | --- |
| Ctrl K | everywhere | the palette: go to any subject, stack or render, or run a command |
| F | Capture, Stack, Develop, Export | focus mode: the canvas takes the window until F or Escape |
| Ctrl Z / Ctrl Shift Z | everywhere | undo and redo the latest change, whichever pane made it |
| Ctrl O | everywhere | open source photos |
| Wheel, Shift wheel | Capture | over the depth rail: zoom around the pointer, pan; drag the empty rail to pan; **Fit** returns to the bounds |
| Drag | Capture | the subject box's handles resize it, inside moves it, outside draws a new box |
| Enter, F2 | Library | open the selected subject; rename it |
| Ctrl click, Shift click, Ctrl A | Library, a subject | select subjects or stacks; Escape clears |
| Delete | Library, a subject | delete what is selected (it asks first) |
| Enter, N | a subject | open the stack; new stack of this subject |
| Hover, click | Stack | hover the photograph for a core sample, the depth rail for a plane; click to pin the sample or hold the plane |
| ← → | Stack | step a held plane; Escape lets it go |
| 1–5 | Stack | lenses: Photograph, Plane, Depth, Soft spots, Alignment |
| Space | Stack | the clean photograph while held |
| E | Stack | the engine room and back |
| Ctrl Enter | Stack | stack these photos |
| B, [ ], \ | Develop | depth brush, brush size, before and after |
| Ctrl E | Export | export the ticked presets |

The **Strehl** menu (the brand at the left of the top bar) and the palette open
**Preferences…**, **Focus mode**, **Agent**, **Activity log**, **Project tree** and
**Reset layout**. Preferences choose the Graphite, Instrument or Lightbox theme,
the surround around the photograph, reduced motion and **Quiet** (hold stacks
while a full-screen program is in front). The project tree, Agent and Activity
log open in the inspector over the station you are on; **Close** returns it.

1. **Library.** The left list filters the subjects: **All subjects**, **On the
   rig**, what **Needs you** (to stack, to check, to develop, exported) and your
   **Collections**. Each card shows a subject's newest pictures, its stacks and
   size, and its next step. Search covers names, notes, lenses and dates; sort
   by **Recent**, **Name** or **Size**. **New subject** makes a subject; drop
   capture folders onto the Library to make one subject per folder and one
   stack per camera folder (`100MSDCF`, `101MSDCF`, … under a subject folder).
   Collections and subjects are library objects: reorganising them never moves
   your source photographs. The storage card at the bottom shows the capture
   volume's free space; **Review storage…** opens Capture.

   Right-click a card or list row to open, rename, stack, **Move to
   collection**, **Merge into** another subject, show its photographs or renders
   in Explorer, or **Delete…**; a stack row on a subject page has the same menu
   with **Move to subject**. Ctrl click or Shift click selects several, and the
   bar along the bottom moves, merges or deletes them; cards can also be dragged
   onto a collection. **Delete…** asks first and says what happens: the
   subjects and stacks leave the library at once, with their renders, versions
   and export records (Ctrl Z puts them back). Files are deleted only if you
   tick them: Strehl's render folders, and separately the source photographs,
   which need a second confirmation. Each goes to the Recycle Bin when the bin
   can hold it, and is otherwise deleted permanently; the confirmation says
   which before anything happens. Only files the stack recorded go (in a
   capture folder, also its records), and a folder only once nothing else is in
   it. Stacks that are stacking, waiting or being captured stay, the open
   stack keeps its files, and a capture without its result is never deleted.
2. **A subject.** Its page shows the picture, notes, **Optics and scale** (camera,
   lens, magnification and the scale bar's calibration; **Set optics and
   scale…**), what is on disk, every stack with its renders and versions, and a
   journal of what was done with which settings. **Rig log** (in the Library's
   side list) charts the rig's measurements across stacks (members'
   stillness, retakes, placement, planes a minute), compares only stacks of
   the same setup, and scores the changes you note there ("rigid frame")
   before and after. **Open** takes a stack to the
   Stack station; **Shoot again with these settings** and **New stack of this
   subject** open Capture with the subject named; **Add folders…** imports
   folders into it; a stack whose photographs moved offers **Locate the
   sources…**.
3. **Capture** plans and runs a capture on the camera host: the pre-flight
   strip, the live view, the focus rail with the start and end marks, and the
   plan in the inspector. During a capture it shows the plane, the time left,
   the checks of each plane and what happens when it finishes; **Glance** (G)
   shows that across the room. A finished capture opens in its subject. See
   [native Capture](../../docs/native-capture.md).
4. **Stack** shows the photograph with its evidence. Hover the photograph for
   a core sample of where its detail came from, or the depth rail for a plane;
   click to hold a plane beside the photograph. The lenses colour the
   photograph by plane, depth, soft spots or alignment, at a chosen detail
   size. The inspector's **Checks** list what needs a look; **Capture** lists
   what happened while the stack was captured (retakes and why, pauses, a
   capture that stopped), read from its journal, and the held plane's events
   show beside it; **Recipe** holds the
   next render's settings; **Renders** lists this stack's renders. Pin a core
   sample and **Why** says why that region looks as it does, row by row:
   capture, depth, placement, merge, highlights, restoration, clipping and
   develop, each from what the engine recorded and saying whether it covers
   the region, its planes or the whole stack. A render's checks are kept: the
   Library's cards, a subject page's renders and Export show what needed a
   look. **Render again** stacks
   with the recipe; **Develop this render** moves on. The **engine room** (E,
   or **Engine room** in the palette) has the process instruments: the capture network,
   the band matrix, the accumulating image and the capture timeline.
5. **Develop** finishes the photograph: the tools along the left (move, crop,
   regions, the depth brush), **After / Before / Split** and **Clipping** above
   the canvas (in **Split**, drag the line anywhere along it; it keeps its
   place on screen while you zoom and pan, for the session), and the
   inspector's **Adjust** (looks such as **Natural** and **Signature**, light
   and colour, detail, crop, display), **Layers** (regions
   and their notes) and **Versions**. **Save version** asks for a name at the
   head of Versions and keeps that version; **Export…** goes to Export. Edits
   are saved beside the result and the rendered pixels are never changed.
6. **Export** writes files from presets: **Web**, **HDR**, **Print** and
   **Archive**, or your own (**New preset…**). An AVIF preset's **Encoder
   effort** trades encoding time against compression; Quality is separate.
   Tick the presets, set the name pattern and the folder under **Name and
   place** (the button chooses one if none is set), then **Export N files**;
   the result, or what went wrong, heads the inspector.
   **Copyright and description** (under **In every file**) shows the lines it
   writes and takes them there: your **Artist** and **Copyright**, kept for
   every photograph (also under the Strehl menu, **Preferences…**, **Exports**),
   and this photograph's **Description**. Presets keep only the switch; an
   empty line writes nothing. Every exported file names Strehl as the software
   that made it, whatever the switches say.
   The table below lists this photograph's exports with **Reveal**, **Copy
   path** and **Export again**.

Stacks wait in a serial queue: asking for a second render while one runs puts
it behind; the activity in the top bar shows the running one ("Merging 120 /
299 · 1:40 left") and how many wait, and its tray lists them with Stop and
Remove. Output defaults to your Pictures/Strehl folder. The default output is a
full-resolution, 16-bit sRGB TIFF and a linear master. Half-size output changes
spatial sampling; it still uses every included capture. Each run gets a fresh
output folder and log. Stopping a render does not publish a partial TIFF as the
finished photograph. Opening a saved render restores its photograph and recorded
observations without rendering again. Source previews are withheld if the
recorded source identities no longer match. Identity checks use ordered paths,
sizes and modification times, not file hashes.

A capture that records four-shot pixel-shift groups opens as its focal planes: one
capture per focus position (member 1's file), in the order the capture recorded
them, and the render assembles each plane from its four members' measured channels
(`STREHL_PIXEL_SHIFT=remosaic`; the render log says so). Capture limits and
source ranges count focal planes. A capture with no complete four-shot group opens
as an ordinary stack of every RAW.

Since 2026-12-12 each group's members are placed by measuring the group's own
windows first, and the gate judges those positions; a group the windows cannot
place keeps the green witness's measurement. Since candidate 20 each member's light is
fitted too, so a lamp that flickers by a few per cent no longer costs a group its
four shots; a member more than 15 % off member 1's light is refused as a change
of light and retaken (`STREHL_GROUP_CHECK_GAIN=off` for before). Since 2026-12-11 a stack with too
few in-focus tiles to measure its own lens cutoff (one to seven) is restored on a
stored, screened fit of the same lens set-up when one exists; the render log names
the fit. The desktop removes inherited `STREHL_*` variables from its renders, so a
desktop render always uses both. Their off values are for `strehl stack` on the
command line: `STREHL_PIXEL_SHIFT_OFFSETS=witness` and
`STREHL_RESTORE_STORED_WHEN_SHORT=off`. Since 2026-12-14 a stack whose member 1
leaves fewer than eight tiles clear of clipping is judged on its merged planes
when they leave eight or more (`STREHL_RESTORE_MEMBER_FALLBACK=off` for before),
and a render that skips its restoration says why in plain words in the Checks
row, ending "Fine detail is softer than in a restored picture."
(`STREHL_RESTORE_SAY_WHY=off` for the engine's own text). A stack too shallow
for the subject to come into focus and go out of it again within its planes, or
whose in-focus areas are nearly all glints, may be written unrestored; more
planes, running past the subject at both ends, may let it restore. See
[ARCHITECTURE](../../docs/ARCHITECTURE.md).

Renders share the engine's cache (`%LOCALAPPDATA%\strehl\warpmaps` on Windows, the
same one the CLI and `strehl follow` use): alignment, pixel-shift group
measurements, verified-archive records and GPU setup are kept, keyed by what they
were computed from, so a later render of the same capture skips them. The render
log names the folder. The windows-first group measurements, the restoration's
tile plan and the lateral-colour refinement are also keyed on the running build,
so the first render of a capture after an update measures them again.

**Stack while capturing** (on the Capture screen, on by default) puts that cache to
work during the capture. When the newest run registered with this PC's receiver
has a capture journal and no result yet, the desktop runs the engine's
`strehl follow` on it at below-normal priority. As each focal plane's RAWs all have
durable receipts, it decodes the plane, checks a four-shot group as the stack
will, and measures the plane's alignment pairs. The panel shows the planes checked,
the four-shot groups that pass, the planes the stack will not assemble as recorded
and the focus positions worth retaking. On a four-shot capture of 16 planes or
more the checker also measures whether a frame was smeared along one direction
during its exposure; when half the judged planes have one, the Checks row and the
render say "Moved while shooting: ... Fine detail is likely reduced." It only
reports: nothing is retaken or left out. `STREHL_FOLLOW_SMEAR=off` turns it off;
`on` also judges captures of 8 to 15 planes. **Stack when the capture finishes** then
opens the completed capture in its subject and starts the stack with the current
settings, which reads those measurements instead of repeating them (the checker
records the green witness's offsets only, so the stack still measures each group's
windows at its first render). It does this
only when nothing else is running and either Capture is the open tab or no other
bracket is loaded; otherwise it leaves a note. A stopped or incomplete capture is
never stacked automatically. Only one checker runs per capture, whichever window or
command started it; another Strehl window shows its progress. The checker's
journal and log are in the cache's `follow` folder. Restarting it resumes where it
stopped, and a run with no new RAWs for 10 minutes, with the camera idle, is no
longer followed. Both switches reset to on when the desktop starts.

**Error correction** (Capture screen, off by default; it is the camera host's
setting) uses those checks during the capture. After each plane the camera holds
focus until this PC has checked the group, about 2 s on the A7CR. If the group
failed for a fault of its exposures, it is taken again later in the run at the
plane's recorded focus, up to twice. Such faults are movement or a focus slip
between the shots (the green witness disagrees) or a level change. Planes that
fail for too little scene detail, or for anything else a new exposure would
repeat, are not retaken. The stack uses each plane's last complete group, and the
panel counts the planes retaken. A late check is still acted on while the capture
runs. Only when the PC stops checking (no new check for 60 s while checks are
due) does the camera carry on as without error correction for the rest of that
capture, and the end message says so. The checks reach the camera through this
PC's receiver.

**Offer the measured step after a calibration** (Capture screen, the last row of
the Depth step, off by default; kept in `capture-step-offer.json` beside the
Capture settings). With it on, a calibration that measured how deep fine detail
stays sharp may offer a coarser step under the step table: the planes it would
take, how far Start and End move out, the minutes saved and what it can cost in
fine detail. **Use step N** sets those values as if typed, and they are held as
hand edits are; **Keep mine** leaves the plan. Nothing is applied by itself.

**Holds** (Capture screen, rig settings): something that shakes the stand, such as
a heating system, can be put into a quiet state before each stack and put back
after it, by a program, a smart plug or a line to tick by hand. A hold that the
desktop runs needs that desktop open: with none, Start is refused at once and a
scheduled stack waits up to 2 minutes, then fails with the reason. If the desktop
that holds it dies, its watchdog helper puts the appliance back (in about 3 to
12 s), the host shows the hold's state as unknown with Dismiss, and the next
Start or calibration puts the hold on again through the desktop now connected.
A PC that crashes outright leaves the appliance quiet until Strehl starts again on
it. See [Pi capture](../../docs/pi-capture.md), "Optional holds during capture".

**Closing Strehl with a hold kept or standing** (on by default since 2026-12-16;
`STREHL_HOLD_CLOSE=off` for the close before): a clean close (the window's close
button, or `shutdown` through the control interface) first gives back each hold
the host shows standing for this desktop, then tells the host. The status line
reads, for a hold named Heating, "Giving back Heating before closing; close again
to close now", and the window closes once the host's row reads released, at the
hold's own time limit plus 10 s, or when you close again. The host's row then
reads released, and the
next stack starts without an alert or a mark. A release that fails is not told to
the host: the record stays for the watchdog helper, as before. A stack running at
the close keeps its own hold until the process has gone, as before. With the host
out of reach, a close waits up to 3 s for a fresh reading of it first.

**Closing and opening Strehl again quickly** (on by default;
`STREHL_HOLD_LEAVING=off` for the close before): a clean close ends by telling the
camera host that this desktop runs no holds now, so a desktop opened within 15 s
gets the next hold request. Before, that request went to the closed desktop and
the hold failed about 41 s later. A desktop that is killed, crashes, sleeps or
loses power cannot say so. That case still fails as before, until a later change
to the camera host.

**Requests wait in line** (on by default;
`STREHL_REQUEST_QUEUE=off` for one request at a time, as before): a lens move, a
mark or any other control request made while the last one is still on its way
waits and is sent after it, in order, instead of being dropped. Stop, Pause and
Release now go ahead of what waits and are offered all the time. A request that
waited is still refused if another controller (the phone page, say) changed the
plan meanwhile. When a calibration ends or is stopped, a Stop, Pause or hold
release still waiting is always sent; anything else still waiting is not, and the
workspace's line says "Not sent, as the calibration ended: ...". One change in
behaviour: a calibration whose hold request the camera host refuses now stops
when that hold says "if it fails: do not start", as a stack would; with "shoot
and mark" it goes on and says so. The stopped calibration's words say what to
do. For a hold from the camera host's holds file (such as Heating): "Put the hold
right, or set on_fail to continue (now stop, in the holds file on the camera
host), then calibrate again". For a hold made on a desktop: "Put the hold right,
or tick “If it fails, shoot and mark the stack” in its settings, then calibrate
again". With one of each, both are given. Each request and hold
answer is logged in `%LOCALAPPDATA%\Strehl\logs\capture-requests.log`, turned
over to `capture-requests.1.log` at 1 MB (about 2 MB at most). With the switch off
there is no such file.

**A hold's time limit** (on by default;
`STREHL_CAP_WORDS=off` for the host's own line): when a plan would run past a
hold's cap, the plan says when and at about which plane, how long the hold has
been on, and what to do, for example "Heating will be released at 13:55, about
plane 52 of 70: it has been held 74 of its 90 minutes; release it now and Start
holds it afresh after its settle, or split the stack". At the cap the hold's line
reads "Heating released by its 90-minute cap at 13:55: planes from 54 on were
shot after the release".

**Disk space** (Capture screen): below the plan, the expected size of the stack
on disk. It counts every RAW the plan takes, highlight groups included (the
strip's RAW count says so too), each priced from one run: the newest finished
capture stack of the same camera model at the plan's ISO (never a test shot, proof
plane, survey or aperture arm), by its exposure below that stack's base, since darker
RAWs store smaller; an exposure that stack never stored counts at its darkest stored
one plus 5 %. With no such stack no expected size is shown, and it never exceeds the
host's own "needs up to". It is adjusted to how the receiver stores RAWs now (uncompressed RAWs
in archive format 2 are 4 % smaller than in format 1). `STREHL_PLAN_BYTES=off`
gives the earlier figure, the base groups' RAWs at the newest capture's mean. It
stands beside the worst case the disk must
have free before the stack can start (every RAW at the camera's largest size,
uncompressed). Only the worst case decides whether the stack may start.

**Working with several passes of one subject**

Multi-stack sessions are experimental and only in builds with the `multi-stack`
feature (`cargo build --release -p strehl-ui --features multi-stack`). In such a build,
import a source stack, then choose **Create multi-stack session** in the project
tree or the Stack station's recipe. The new session has its own saved recipe; the original stack remains in
the library. Add an **independent pass** for a repeat, changed exposure or lighting
treatment. Use **Add continuation folder** when another directory continues the
same focus sweep. Folder segments and passes have explicit order; folder names
never imply matching focus.

Choose **Combine detail**, **Interleaved focus**, **Repeated captures**, **Exposure
range**, **Aligned layers**, **Wider mosaic**, or **Independent views**. Combined output requires matching
aperture and ISO; exposure range can vary shutter time. Use layers for incompatible
capture conditions. Proposed repeats must pass the engine's agreement checks;
uncertain matches remain separate. Experimental Wider mosaic requires qualified
native overlap and retains unsupported regions as transparent coverage. Its
supplied-capture validation is still in progress. Independent views keeps each
viewpoint in its own coordinates, with its own photograph, master and focus maps.

An optional **Primary** pass anchors framing and appearance and retains its reliable
content when matched sources disagree. Automatic framing gives no pass that
preference. Mosaic and Independent views have no primary pass; switching to
either clears that preference.
The capture timeline shows pass ranges, continuation boundaries and the selected primary. Camera metadata inspects the selected folder segment.

Adjust exposes the session **RAM budget** and **CPU thread limit** alongside its
supported pyramid and exposure controls. Session rendering uses full resolution
and retains a linear master. It does not apply temporal detail smoothing,
source-range repairs or automatic exposure. Develop the resulting photographs
after rendering; earlier photographs and edits remain intact.

Optional **Weight repeats by predicted noise** is available for repeated captures
and exposure range with at least two passes. **Save contribution maps** records
source and pass influence by detail scale; **Save focus evidence** records focus
ordinals, support and ambiguity. These diagnostics are not physical depth or
final-image uncertainty. Mosaic computes its own focus and coverage evidence.
**Compare the first two passes** is available for combine, interleaved, repeated
and layer modes with at least two passes. It compares the first two declared
passes, even when more are present; correlation is not a resolution cutoff.
Older saved recipes keep every new option off.

**Original-CFA reconstruction (experimental)** is available for combine,
interleaved, repeated and exposure-range sessions. Supported pixels are estimated
directly from original sensor samples; unsupported pixels retain the native
stacked RGB. Support and fallback overlays explain which path was used. Native
dimensions and phase support alone do not establish additional resolved detail.

Every run saves a fresh manifest, source snapshot and log. The engine's photographs,
masters, alignment envelope and reports live in its `session-output` subdirectory.
Original CFA and matching alignment caches are shared between revisions under
`.strehl-session-cache` in the chosen output destination, outside all source folders.
Aligned layers each have a `layer-NN` folder; use **Aligned layer** in the project
tree or the engine room to inspect them individually. A running job uses an immutable snapshot even
if the next recipe is edited later. Sources changed since import require Reload.
Independent views has a view selector that remembers the displayed result.
Changing viewpoints fits the new canvas; reopening that view preserves zoom.
**Export view bundle…** copies all bound photographs, masters, focus maps and
geometry manifests to a fresh folder for relocation or external use. Relative
pose remains unknown; focus ordinals are not metric depth. RAW originals and
personal development edits are not copied.

The local control API can compose already imported catalog stacks without granting
new filesystem access:

```json
{
  "expected_revision": 12,
  "command": {
    "operation": "create_session",
    "name": "Repeated subject",
    "passes": [
      {"name": "First pass", "stack_ids": [3, 4]},
      {"name": "Repeat", "stack_ids": [5]}
    ],
    "mode": "repeat",
    "primary_pass": null,
    "memory_limit_gib": 16
  }
}
```

Use actual stack IDs and the latest workspace revision from a snapshot. Stack IDs
within one pass are ordered folder segments. The queued response does not mean the
scan or render has finished. Snapshot `session.capture_groups` and `stack_blocker`
expose readiness; `start_stack` launches the saved recipe.

**Experimental detail smoothing**

Under **Adjust → Merge**, **Temporal detail smoothing** uses neighboring captures
to guide the finest detail layers on the next stack. It defaults Off and saves
with each stack recipe. It can reduce grain, but may remove faint detail visible
in only one capture. Compare an Off result before retaining an On result. Use
full-resolution output and a positive/default Noise gate, without source-range
repairs. See the [mode guide](../../docs/temporal-energy.md).

**Exploring the photograph**

The tools below are those of the Stack station's **engine room** (E), where the
photograph, its detail views and the capture timeline stay together. **Agent**
and the engine log (**Activity log**) open in the inspector from the Strehl menu,
the activity tray or Ctrl K. Drag pane boundaries to change proportions;
double-click a boundary or use **Reset layout** to restore them. The top bar's
empty space moves the window (double-click maximizes); its right end has
minimize, maximize and close; outer edges and corners resize the window.

After completion, hover or scrub the capture timeline to compare a camera source
beside the final photograph. Click to hold a capture. With the timeline focused,
Left/Right and Home/End move the comparison; the wheel steps through captures.
**Photograph** or Escape returns to the final view. During processing, **Live**
returns to the developing image and **Sources** opens camera inspection.

Shift-click or Shift-drag selects a capture range; Ctrl-drag adds another range,
Ctrl-click adds or removes a capture, and Shift-arrows extends the active range.
Pinned ranges keep their identities and colors during ordinary source scrubbing,
clicks and keyboard steps. Their estimated regions remain visible alongside a
separate region for the current capture, including when it lies within a pinned
range. Mixed stripes mark spatial intersections. Escape, **Photograph**, or a
completed-timeline double-click clears the selection; **Fit** also resets linked
views and ranges. **Undo** and **Redo** restore exploration changes.

On the finished photograph, wheel or pinch to zoom. Drag at fit to select a
region; while zoomed, drag to pan or Shift-drag to select another region. Click
to focus a point. The linked details follow the same region, and the overview
inset helps navigate while zoomed. Double-click or **Fit** restores the scene.
Hold Space for a temporary clean photograph. The **Overlay** menu, also available
by right-clicking the photograph, controls admission marks, estimated regions,
and optional sample marks over selected ranges.

**Reading the diagnostics**

Camera previews are embedded JPEGs with camera processing. They are distinct from
Strehl's developing image and final TIFF. The live coarse green reconstruction is
an intermediate view before final bounds and color development. Completed
photographs retain an overview while the visible area progressively refines to
source pixels. Supported Windows DX12 and macOS Metal displays can present a
linear master's HDR headroom; other display paths remain SDR. The saved 16-bit
TIFF is unchanged. The desktop is not an ICC soft-proofing viewer, and a reduced
preview cannot establish native-pixel sharpness. See the
[display guide](../../docs/development-and-hdr.md#progressive-photograph-display).

Admission marks record where sampled coefficients passed the detail gate. They
are not fractional RGB ownership, a winning-frame map, or a quality score. Region
polygons estimate coherent areas between those samples; their boundaries are not
pixel-exact provenance. Gaps mean missing observations, while an observed zero
remains a measured value. Broad-tone fallback can contribute even where detail
admission is zero. Earlier runs retain the diagnostic resolution they recorded.

Overlays on a finished photograph require compatible output geometry. Detail
labels use photograph pixels when that geometry is known and explicit grid pixels
otherwise; the spacing describes the coefficient grid, not feature width. Dashed
regions on the original camera JPEG are an approximate normalized projection,
not a measured registration. A source comparison does not turn camera pixels into
an aligned diagnostic surface.

**Save confidence map** adds an observation-balance pass: a second decode and warp
of every frame on the CPU, which can take longer than the stack itself. It is off
for new stacks; saved recipes retain their own setting. When present, the map can be viewed
as **Observation balance**. It describes the rank balance of aligned observations;
it is not a confidence probability or defect detector. Missing observations and
bounded diagnostic retention remain explicit. **Activity** provides the engine
log; reported memory plans are not live RAM measurements.

**Developing and repairing a photograph**

Open **Develop** after stacking (**Develop this render** on the Stack station).
Adjust the whole photograph, or choose **Ellipse**, **Rectangle**, **Polygon**, or
**Lasso** and draw a region. Select its name to adjust only that region, set its
feather, or leave a note. **Before** temporarily shows the original rendering; Undo/Redo also covers
these edits. Recipes save beside the result, preserving the original image.

**A photograph's saved files.** Beside a photograph `<name>.tiff` (a result's is
`result`) Develop keeps up to five files: `<name>.strehl-edits.json`, the edits;
`<name>.strehl-ground-spots.json`, the dust dots cleared to the ground;
`<name>.strehl-relief.json`, the Relief strength; `<name>.strehl-plate.json`, a
crop and straighten frame that an older build's crop cannot hold (a quarter turn, or
a frame past the photograph's edge); and `<name>.strehl-key-areas.json`, the regions
in which the ground key keeps the subject or makes it black. A version or a recovery record keeps its own
copies. The dots', Relief's, the plate's and the key areas' files are replaced or removed only
when this session read or wrote them; one changed by another program while the
photograph was open is kept as it is and the save is refused, with the edits kept
for recovery. A file a later build wrote keeps the fields this build does not
know. Older builds open the photograph without a warning: they leave Relief's,
the plate's and the key areas' files alone and show the photograph without them, and those with the dust tool (from 2026-12-14) may rewrite the dots' file
without a later build's fields.

**The history of the edits (off unless asked for).** A desktop started with
`STREHL_EDIT_HISTORY=on` keeps every edit of a photograph in
`<name>.strehl-history.jsonl` beside it, the same file that the toolbox `scripts/bench`
reads and adds to. Then Ctrl Z takes back your own last edit, also after a restart and
also when an agent has worked since, and never an agent's. **Versions** in Develop lists
the steps, with who made each one, when and why, and a switch that takes one step out or
puts it back while the others stay. The switch of a depth repair changes the settings at
once, and the picture when the stack is merged again. The five
files above hold the same settings as without it, so any build shows the photograph as it
was left. A history that is damaged, or was written by a later Strehl, is left alone:
Develop says why, and Undo holds the last 64 edits of the session, as without the
setting. A look at a photograph begins no history. A second copy lies beside it,
`<name>.strehl-history.spare.jsonl`: lines that the first file loses at its end are read from there and
put back, and Develop says so. Whoever takes a history away on purpose takes both. A new render of the
stack takes the history along: what you hold binds there too, and its layers are off, for they were
made for the old picture.

**A settings file that cannot be read.** When `<name>.strehl-edits.json` is there and
cannot be read (a newer Strehl wrote it, it is damaged, it is over 2 MiB, or another
program has it open), Develop says so with the reason and shows the photograph with
first settings, to look at only. Nothing is changed, saved, exported or stacked with
those settings, by hand or through the control interface, and the file stays as it is.
**Read again** opens the photograph again from its files. **Put aside** renames the
file, and the photograph's other saved files with it, to
`<name>.strehl-edits.put-aside-<date>-<time>.json` in the same folder and starts from
first settings; nothing is deleted or replaced, and the notice names every file that
was renamed. One of those files that another program holds stays, is not used, and is
renamed at the next save; until it can be, nothing is saved. A photograph whose folder
or drive goes away while it opens counts as not read, never as without settings. When
the file could be read at the opening and cannot be read at a save, or is another file
by then (another program or another Strehl window wrote it), the save is refused with
the reason, the changes stay in the window and are kept for recovery, and **Put aside**
saves them in a new file. For a file that changed, **Read again** shows it as it is now,
and Undo brings the refused changes back. The control interface's snapshot gives the
same words as `settings_unread`.

**Dust on the black ground.** With the measured ground key on (Backdrop,
**Measured**), the **Heal** tool's **Clear to ground** switch turns a click into
a clear: the small lit dot under the pointer, up to 48 px across on a 9504 px
master, becomes ground, pure black in the view and in every export. A lit area
larger than that is part of the subject and is left as it is; the tool says so.
It never repairs dust on the subject (use **Heal** for that). Cleared dots are
ruled in squares while the tool is out; click one again to restore it, or
**Restore all**. Each clear is one undo step, kept beside the photograph's edits
in its own file, `<name>.strehl-ground-spots.json`, and listed in **Layers** as
**Ground spots**. The master is never changed. A dots file that another program
changed after the photograph opened is kept as it is: the save is refused and the
edits are kept for recovery.

**Where the key takes the subject.** The ground key judges light, so it can take a
dark part of the subject with the ground. Draw a region inside that part (**Region**,
**Lasso**), select it, and under **Adjusting**, at **Ground key**, choose **Keep**:
the key takes nothing there. **Black** makes a region ground, whatever the key
thinks, and wins where regions overlap; **Key** gives the region back to the key. The
choice fades in over a narrow edge inside the outline (64 px on a 9504 px master, in
proportion on others) and changes nothing outside it; the region's **Feather** is for
its other adjustments. A **Keep** region gives back everything it covers, so ground
inside it is no longer black. **Clipping** shows this: green is what a Keep region
gives back, blue is what is still black. The tool never guesses which is skin. Each
choice is one undo step and is named in **Layers**. A choice belongs to the region's
outline as it was saved: if an older build has moved the region since, or made another
one under its name, the photograph opens without that choice and says which region lost
it. It acts with the measured ground
key and with a dark key, not with a light ground's key. "Measure again" and the
subject's outline do not read it.

**Crop and straighten: a plate.** The frame stands upright and the photograph turns
beneath it. Drag outside the frame to turn, its sides and corners to size it (Alt
sizes about the centre), inside it to move it; the wheel looks closer, a double click
fits. The strip above the canvas has quarter turns, a half turn and a typed angle;
the inspector has the shape (**2:3**, **4:5**, **1:1**, the photograph's own, or
free), upright or wide, and typed sides and centre. The frame may pass the
photograph: what is added is pure black, the ground key's black, and where the ground
is not keyed the tool says that the edge may show. **Suggest from the subject's
outline** reads the outline from the ground key, or from the capture, and draws its
long axis. Which end is the head is never guessed: click that end on the photograph
(or its name under **Head**), and it is turned up, with the frame placed on the
outline by one margin, **Outline fills**. The margin and the shape are kept for the
next photograph. Every suggestion can be dragged or typed over, and the switch turns
them off. A drag moves a preview; the photograph is developed again once, on release.
**Reset** goes back to the whole photograph.

**Relief** (Light, under **Glints**) opens the darks of the subject's body while
the brightest quarter keeps its light: pits, hair roots and the cuticle between
ridges come up. It is off by default and set per photograph; **SET 1.00** gives
the look it was tuned to, and the slider reaches 1.25. The trade is grain: the
darkest body tones rise and show their noise, and a black area on the subject,
such as a weevil's black scales, turns to a blue-grey grain. Judge it at 100 %:
the fit view shows about half of the darkest tones' lift. A ground stays black
only where a key cleans it, so key the ground first; with Relief on and no Ground
or Dark key the row says "ground not keyed to black: key it first". In a region
set to **Keep** Relief follows the picture without the key; the first
such region has a second map of gains worked out. With Relief
on, a photograph opens about 1.5 s later, an export takes about 2 to 3 s longer,
and at fit the picture follows other sliders a little less quickly. The value is
kept beside the edits in its own file, never in a preset. On the command line,
`strehl develop --relief` applies it.

**Source repair** restricts a region to a chosen capture span. Press
**Stack** to rebuild it; changing that span or region does not change the already
rendered pixels. Such a repair renders without colour carry and the restoration;
a Start from Develop without one renders as a first stack does, with both
(`STREHL_REGION_RECIPE=always` gives the behaviour before 2026-12-14, when an
edited Start of a four-shot stack lost them). Each run saves a new result and
editable float master. Export a new TIFF, PNG, JPEG, or HDR AVIF from the
**Export** station. Older SDR
results remain editable but need a new stack for HDR. See the
[development guide](../../docs/development-and-hdr.md)
for supported preset controls and HDR limits.

Use **Agent → Enable agent access** (from the Strehl menu, the activity tray
or Ctrl K) to connect an existing MCP host. Its
conversation stays in that host; annotations, suggestions, adjustments, and
results appear in Strehl. **Circle an issue** opens the same region tool used for
manual edits. See [connection instructions](../../docs/agent-interface.md).

**Development**

The Cargo crate and development binary retain the internal name `strehl-ui`:

```powershell
cargo run -p strehl-ui
cargo test -p strehl-ui
```

See [desktop build and rebuild instructions](../../docs/desktop-build.md), the
[settings audit](../../docs/desktop-settings-audit.md), and the
[reproducible application artwork](assets/README.md). Normal builds need neither
Python nor a separately installed engine. Diagnostic launch options such as
`--screenshot` are development tools. CPU paint timings exclude GPU presentation,
decoding and operating-system input, so they do not measure end-to-end frame rate
or interaction latency.

## Camera metadata

Select a capture on the timeline and click **Camera metadata**. The legacy
**Sources** toolbar opens the same native panel. One background read loads the
imported bracket; the panel follows the selected capture without another engine
call. Click a focus-chart point to select that capture in the workspace.

The panel shows the stored AF grid, exact hovered record bits and flags, and
focus position/scalar A/scalar B progression across the bracket. Click a grid
cell and choose **Selected AF cell** to follow its stored values. **Signed view
(i16)** uses a two's-complement display interpretation on a fixed -32768 to
32767 color scale; it does not establish the camera's arithmetic or depth units.
Unavailable or incompatible frames leave gaps in the progression chart.

Optical curves show all 16 shading, 16 distortion and 32 color-fringing samples
against their stored indices. RAW settings and MakerNote settings remain separate.
A zero setting does not erase a table or activate a correction. **Full capture
details** expands the original values inside Strehl. The CLI's optional `--html`
export remains available for a standalone report.

JSON and worker logs live in fresh `metadata/strehl-*` folders under the selected
output destination. **Refresh bracket metadata** rereads the bracket. Closing the
panel or importing another bracket cancels its owned read; a replacement waits
for that worker to finish. Reopening a completed snapshot reuses its cache.
Inspection leaves the render recipe and source photographs unchanged.

Source size and modification time are checked before and after reading; the
entire RAW is not hashed. AF units, exact mapping onto the photograph, complete
flag meanings and exposure-time freshness remain uncalibrated. Optical sample
indices do not establish a radius, channel assignment or correction law.
Unsupported, malformed, missing and unreadable metadata remain distinct; AF and
optical outcomes are independent.
