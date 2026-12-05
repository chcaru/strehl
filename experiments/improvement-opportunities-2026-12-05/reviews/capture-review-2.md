# Capture review 2: host, bridge, receiver, transfer, calibration workflow

Date: 2026-12-05. Second survey; read-only code review. Nothing was run: no cargo, no
contact with the Pi host or the plugs, no desktop launch, no commit.

This file adds to, and does not repeat:

- `docs/proposals/2026-11-improvement-opportunities.md` sections 3, 5, 6, 7, 8, 14
  (items H1-H45, W1-W18, N1-N18, R1-R17), cited below as "P".
- `experiments/improvement-opportunities-2026-11-28/reviews/capture-review.md` (67 items
  and 20 bugs), cited below as "review 1".

## Labels and sources

| Label | Meaning |
| --- | --- |
| CODE | Read in the source at the cited lines today; not executed |
| DOC | Stated in a repository document or experiment record |
| MEASURED (record) | Measured earlier by someone else; the record is cited |
| CENSUS | A line of the camera property census |
| ARGUED | My reasoning from the above |
| UNVERIFIED | Not established by anything I read |

Short names for files (all under the repository root):

| Short | Path |
| --- | --- |
| `ptp` | `crates/strehl-capture/src/ptp.rs` |
| `worker` | `crates/strehl-capture/src/worker.rs` |
| `session` | `crates/strehl-capture/src/session.rs` |
| `model` | `crates/strehl-capture/src/model.rs` |
| `remote` | `crates/strehl-capture/src/remote.rs` |
| `journal` | `crates/strehl-capture/src/journal.rs` |
| `backend` | `crates/strehl-capture/src/backend.rs` |
| `transfer` | `crates/strehl-capture/src/transfer.rs` |
| `receiver` | `crates/strehl-capture/src/receiver.rs` |
| `power` | `crates/strehl-capture/src/power.rs` |
| `schedule` | `crates/strehl-capture/src/schedule.rs` |
| `headless` | `crates/strehl-capture/src/bin/headless.rs` |
| `bounds` | `crates/strehl-capture/src/bounds.rs` |
| `timing` | `crates/strehl-capture/src/timing.rs` |
| `follow` | `crates/strehl-cli/src/follow-cmd.rs` |
| `U/client` | `crates/strehl-ui/src/capture-client.rs` |
| `U/follow` | `crates/strehl-ui/src/capture-follow.rs` |
| `U/measure` | `crates/strehl-ui/src/capture-measure.rs` |
| `U/sweep` | `crates/strehl-ui/src/capture-sweep.rs` |
| `U/still` | `crates/strehl-ui/src/capture-stillness.rs` |
| `U/guide` | `crates/strehl-ui/src/capture-guide-frames.rs` |
| `U/live` | `crates/strehl-ui/src/capture-live.rs` |
| `PIDOC` | `docs/pi-capture.md` |
| `PROV` | `tools/sony-control/provision-pi.py` |
| `LAB` | `experiments/capture-pipeline-2026-11-20/results.md` |
| `PISURVEY` | `experiments/capture-pipeline-2026-11-20/evidence/pi-survey.txt` |
| `PICPU` | `experiments/capture-pipeline-2026-11-20/evidence/pi-cpu.txt` |
| `IMPL` | `experiments/improvements-impl-2026-11-28/README.md` |
| `LADDER` | `experiments/exposure-ladder-2026-12-04/README.md` |

**Census path correction.** The path in the brief,
`experiments/improvement-opportunities-2026-11-28/rig/l1-census.txt`, is a four-line
command script (`configure`, `status`, `lab-census`, `lab-ext`). The census itself is
`experiments/improvement-opportunities-2026-11-28/results/camera-property-census.txt`
(427 lines; line 1 is the header). "CENSUS n" below is line n of that file. Line format:
`code tType W|- eN fN value [allowed]`; `W` writable, `e1` enabled, `e0` disabled, `e2`
shown but not changeable now, `f1` a range `[min, max, step]`, `f2` a list.

**Names in the census.** Only the standard PTP codes (0x50xx) have names I can state as
fact. For Sony's own codes the product names 23 of them (`ptp:794-850`); every other name
below is a guess from the shape of the value and is marked UNVERIFIED. IMPL records that
no property was found for SteadyShot or shutter type.

**Not read:** `receiver.rs` lines 479-797 (the file-receive path), `receiver-service.rs`,
`lan.rs`, `capacity.rs`, `tools/sony-control/pi-wifi-setup.py`, most `capture-*` desktop
files beyond their headers, and the two specs beyond targeted searches.

## Part A: the questions

### A1. The host's command surface today (CODE)

**Transport.** `POST /api/command`, body at most 16 KiB (`remote:125`), JSON
`{id, camera_revision, plan_revision, sequence_id, command: {op, ...}}`
(`session:892-900`). No field names the client. Other routes: `GET /api/state`,
`GET /api/preview`, `GET /api/camera-properties` (`remote:120-123`).

**Gating** (`session:268-432`). `id` is 8-80 characters and the last 128 ids are
remembered, so a repeat is answered and not run twice (`269-286`). `pause`, `resume`
and `stop` must carry the current `sequence_id` (`289-314`). `cancel_schedule`,
`queue_pass` and `queue_retakes` have their own checks (`315-416`). Every other op needs
both revisions equal to the host's (`417-420`), no schedule running, no command pending
and the host not active (`421-432`). Unknown fields are refused (`deny_unknown_fields`,
`session:901`).

**Every op** (`session:901-1051`; 32 by my count):

| Op | Parameters | Notes |
| --- | --- | --- |
| `connect` | none | Opens the bridge; applies connect settings |
| `disconnect` | none | |
| `recover` | `acknowledge_uncertain` | Leaves a fault |
| `focus` | `target` | Direct move, 100 ms settle, no approach (`session:602-611`) |
| `jog` | `delta` | Only -128, -16, -1, 1, 16, 128 (`session:589-601`) |
| `mark` | `start` (bool) | Marks the start or the end at the lens's position |
| `go` | `start` (bool) | Moves to a mark |
| `settings` | `step`, `settle_ms`, `approach`, `capture_timeout_s` | Limits in `model:283-308` |
| `roi` | `roi` | Subject box |
| `subject` | `subject?` | Outline, at most 64 rings of 256 points (`model:214-215`) |
| `new_plan` | none | |
| `survey` | none | The host's own live-view bounds survey (`worker:3307-3412`) |
| `apply_bounds` | none | Takes the survey's suggestion as marks |
| `magnify` | `ratio`, `x`, `y` | Camera magnifier; idle only (`ptp:1443`) |
| `pixel_shift` | `shots` | 1, 4 or 16; 16 can be set and a run refuses it (`worker:1656-1659`) |
| `pixel_shift_interval` | `interval` | |
| `exposure` | `iso`, `shutter` | Each must be on the camera's list |
| `aperture` | `f_number` | |
| `highlight` | `highlight?` | See below |
| `start` | `keep_power_on` | The plan's stack |
| `capture_positions` | `positions`, `keep_power_on`, `kind`, `shutters?` | See below |
| `pause`, `resume`, `stop` | none | Bound to `sequence_id` |
| `queue_retakes` | `planes` | During or after a run |
| `queue_pass` | `planes`, `tier`, `shutter` | Highlight or shadow groups into a run |
| `error_correction` | `enabled`, `max_retakes?` | Not persisted (`worker:146-150`) |
| `power` | `device` (`light` or `camera`), `on` | Plugs |
| `power_plan` | `enabled` | Managed power for stacks |
| `set_warmup` | `seconds` | 0-300, default 5 (`power:38-40, 78-81`) |
| `schedule_stack` | `start_at`, `power{wake_camera, light_on, light_off, camera_off}`, `warmup_seconds?` | One job |
| `cancel_schedule` | `id` | |

**`capture_positions` exactly** (`session:709-749`; `worker:1640-1665, 1785-1880,
3161-3177`):

| Can each position carry its own... | Answer |
| --- | --- |
| Shutter | **Yes.** Optional `shutters`, one per position, each on the camera's allowed list (`session:719-730`); written before that position's group (`worker:1838-1847`) |
| Shots (1 or 4) | **No.** Read once from the camera at the start (`worker:1653`) and asserted before and after every group (`worker:2426-2429, 2466-2469`) |
| ISO | **No.** A run invariant: a change stops the run (`worker:2432-2446`) |
| Aperture | **No.** Same check (`FNumber`, `worker:2436`) |
| Kind | **No.** One `kind` for the run: `positions`, `test` (exactly one position, `session:715-718`) or `survey` (`session:857-890`) |
| Repeat count | **No field.** But a position may be listed several times in a row: each repeat is its own plane number (`worker:3159-3160`, "a burst") |
| Tier or highlight group | **No.** A positions run drops the plan's highlight groups (`worker:1665`), and every group is labelled `base` whatever its shutter (`worker:1841-1843`) |

Order: 1 to 4096 positions (`worker:3163`), though the 16 KiB body limit stops well short
of that (P H8, still open). Each step must not go against the plan's direction:
`(next - previous) * direction >= 0` (`worker:3166-3172`). So **repeated positions are
accepted; any reversal is refused**, and a list cannot visit a plane, leave and come back.
When the marks are not both set the direction comes from the first and last position
(`session:733-737`). All positions must lie inside the remembered lens travel
(`session:739`, `1056-1072`). Error correction applies to kind `positions` only; `test`
and `survey` are never checked (`worker:1634, 1724-1728`).

**Guide frames.** There is no host op. The desktop runs a sequence: one shot, f/22, the
matching shutter, a `capture_positions` of kind `survey`, the settings back, then `start`
with `keep_power_on`, then the same sweep again (`U/guide:1-16`). A frame every 36 plan
steps, at most 12 (`U/guide:35-36`).

**Highlight groups and the ladder.** `highlight` sets `Plan.highlight` =
`{shutter, every, first_plane, last_plane, shots, shorter?, shortest?, react}`
(`model:106-132`): `every` 1-16, `shots` 1 or 4 and equal to the run's, each ladder step
strictly shorter (`model:155-186`; `worker:1666-1672`). Only a `start` run takes them. Each
ladder shutter is taken in turn at the same plane with the lens held, and the lens moves
on during the last (`worker:1462-1493`). `react` adds one still shorter group when the PC
reports 64 or more pinned sites in the shortest (`worker:1499-1621`).

**Schedule.** One job. The recipe (plan, model, shots, ISO, shutter, aperture, power,
warm-up) is frozen when it is saved (`schedule:43-52`); it is missed when the host is busy
or faulted, or more than 60 s late by the Pi's wall clock (`schedule:248-256`).

**Calibration.** No host op either. The desktop composes `focus`, `power`, `exposure`,
`pixel_shift` and `capture_positions` of kind `test` or `survey` with `shutters`
(`U/measure:5-17`), one command at a time, because "a host given both in one frame
applied the first and dropped the second" (`U/measure:69-72`).

### A2. What the journal and the manifest record (CODE)

**Clock.** Every event is `{sequence, unix_ms, event, data}` (`journal:113-124`).
`unix_ms` is `SystemTime::now()`, the Pi's wall clock, in whole milliseconds
(`journal:12-17`). There is no monotonic time in an event and nothing checks that the
clock is synchronised. `PROV` sets up no time service (searched; none found), so the Pi
keeps whatever its system image does by default (UNVERIFIED whether that is running and
reaching a server). The run folder's name is that clock too: `stack-{now_ms}-{pid}`
(`journal:61`). Each event is flushed to the microSD with `sync_all` (`journal:113-124`).

**Manifest** (`journal:64-77`): schema, build, executable hash, `started_unix_ms`, camera
identity, the camera's whole status at the start, plan, capture kind, focus positions,
planned planes and RAWs, focus units, RAW destination and format, shots, file binding.

**Per plane:**

| Event | Carries |
| --- | --- |
| `focus_intent` | `ordinal`, `target` (`worker:1812`) |
| `focus_complete` | The bridge's reply: position before, requested, **read back**, how completion was seen, whether the focus-result event came, settle time and what it was counted from, seconds (`ptp:851-952`) |
| `exposure_intent`, `exposure_complete` | `ordinal`, `iso`, `shutter`, on each shutter change (`worker:1426-1453`) |
| `capture_intent` | `ordinal`, `target`, shots, tier, `exposure{iso, shutter}` and the camera's whole status: 23 named properties with value, writable and allowed list, battery among them (`worker:2447-2452`; `ptp:794-850`, battery at `809`) |
| `capture_buffered` or `capture_complete` | Per file: name, path, bytes, SHA-256, plane, group id, member index (`transfer:1014-1077`); and the bridge's reply (below) |
| `retake_intent`, `retake_focus`, `retake_abandoned`, `highlight_reaction`, `error_correction`, `error_correction_off` | The retake and reaction decisions (`worker:1550-1562, 2532-2552, 2657-2744`) |

The bridge's group reply (`ptp:1043-1049, 1074, 1089-1099`): a list of state changes as
`(seconds, active, member, buffer)`; per file the seconds from the full press to the end
of **its fetch**, the camera's own file name and sequence number, and the lens position;
the **count** of image arrivals; for the pre-move the requested and read-back position and
two timings; the group's seconds. All of these seconds are from a monotonic counter that
starts at the full press.

**Not recorded:**

- When each member's exposure began or ended. The arrival event is counted, not timed
  (`ptp:516-517`).
- The full press in wall time. Only the journal writes either side of it are stamped.
- The aperture in the `exposure` field (it is in the status block only).
- Any temperature. Nothing reads the Pi's or the camera's.
- The plugs' watts, or how long the light has been on.

**Transfer timings.** The Pi keeps one receipt per file under `receipts/{run}/`
(`transfer:440-445`) with `upload_seconds`, `upload_MB_per_second`,
`wire_MB_per_second` and `transfer_saved_percent` (`transfer:363-376`). The PC's receipt
adds `saved_unix_ms` on the PC's clock, bytes on the wire and as stored
(`PISURVEY:39-56`), and the run folder holds `transfer-receipts.jsonl` (`PIDOC:206-210`).

### A3. Can the bridge act while an exposure is open? (CODE, with one MEASURED record)

**As built: no command reaches the camera while a group is open, other than the ones the
bridge itself issues.**

- The bridge is one thread. It reads one line from standard input, runs it to the end,
  then reads the next (`ptp:1399-1455`). While `capture-host` runs it reads nothing. The
  host's worker thread is itself blocked reading the group's replies
  (`backend:189-243`).
- There is one PTP session (opened at `ptp:581`), and every transaction is synchronous:
  command, data, response, on one pair of bulk endpoints (`ptp:69-137`). A failed
  transaction poisons the session.

**What the bridge does send inside an open group**, all on that one session:

| Transaction | When | Lines |
| --- | --- | --- |
| Read of all properties (0x9209) | Every pass of the loop, with a 5 ms sleep | `ptp:1032-1041, 1086` |
| Fetch of an earlier member (0x1008, 0x1009) | While later members are exposing | `ptp:1056-1077` |
| One property write: the next plane's focus (0x9205 on 0xe042) | Only after the last image has arrived, or the group has ended | `ptp:504-506, 530-536, 1051-1055` |

So the camera is known to answer property reads and object fetches during an exposure.
For writes, the record is `LAB:107-114` (MEASURED 2026-11-20): the camera accepted a
focus move sent at the fourth arrival event, with the last RAW still inside it and the
group still reported active, and it accepted the next full press with that RAW unfetched.

**Not established:** a focus move or any property write while a member is still exposing,
or between two members of a four-shot group. The code never tries it, and it guards
against it: before the pre-move it requires the lens position equal to the group's
("Focus changed within pixel-shift group", `ptp:527-529`), and every pass it checks the
mode properties (`ptp:1035-1037`; the set at `772-793`). UNVERIFIED either way. A test
needs the lab bridge (`experiments/capture-pipeline-2026-11-20/ptp-lab/`).

**Movie.** The bridge has no movie command. The only controls it presses are half press
0xd2c1, full press 0xd2c2 (`ptp:1024-1028`) and power off 0xd301 (`ptp:1137-1138`). One
read-only property is shaped like a recording state and is not enabled in this mode
(CENSUS 298; name UNVERIFIED).

**Drive mode.** Written once at connect to single (`ptp:453-457`), then asserted. In
this mode the camera offers single and three other values only (CENSUS 9), no continuous
and no bracket; `LAB:76-78` records the same and that the pixel-shift mode property
itself cannot be written.

**Event stream: yes, and mostly unused.** The bridge polls the interrupt endpoint with a
10 ms timeout (`ptp:1330-1336`), up to 512 events a pass (`ptp:141-150`). It acts on two
codes: 0xc206 (an image arrived in the camera's buffer) and 0xc218 (focus result)
(`ptp:440-441, 515-524, 903-907`). Everything else is parsed and dropped. `LAB:71-73`
names two more that the camera sends: 0xc201 (the image can be fetched, 0.34-0.38 s after
its arrival) and 0xc202 (it has been fetched). The lab logs also hold 0xc203 more often
than any other code (131 times in `l3-overlap.jsonl`, 554 in `l8-settle.jsonl`); its
meaning is not written down (a property-changed notice is my guess, UNVERIFIED).

### A4. Live view today (CODE)

| Aspect | Today |
| --- | --- |
| Path | Bridge `preview` (0x1008/0x1009 on object 0xffffc002, `ptp:953-967`), JPEG as base64 in a JSON line; the Pi decodes every frame to RGB (`backend:546-549, 597-615`); the worker takes one frame per idle pass of 120 ms (`worker:1246-1262`); a republish thread wakes every 160 ms (`remote:147-180`); the desktop polls state every 200 ms and fetches `/api/preview` when the generation changed and the Capture station is open (`U/client:398-402, 844-887`) |
| Rate | 5.6 to 6.0 frames a second at the desktop against 30 at the bridge (P H6; MEASURED there) |
| Size | 1024 x 680 (`docs/proposals/2026-11-capture-calibration-spec.md:258`) |
| During a capture | None while a group is open: the bridge is busy. One frame after each group (`worker:2487-2490`) |
| Magnifier | `magnify{ratio, x, y}` in a 639 x 479 space (`U/live:59-60`); the camera offers off, 1.0x, 4.7x and 9.3x (CENSUS 331). The host's own survey refuses to run with it on (`worker:3324`) |
| Time | The camera gives none. The bridge numbers frames, the host numbers generations (`remote:341-357`), and the desktop stamps each frame when it arrives (`U/still:36-42`) |

**Analysis, and where it runs:**

- On the Pi: only the old bounds survey. 24 tiles (6 x 4) of gradient energy over the
  subject box, the median of three frames per position (`bounds:8, 23-72`;
  `worker:3307-3412`).
- On the PC: focus peaking and levels on the client thread for every frame
  (`U/client:868-875`); the calibration sweep, 33 positions, 32-pixel tiles, each tile's
  peak (`U/sweep:1-22, 33-59`); the stillness check, 20 s, every frame registered whole
  against the first with a gain and an offset (`U/still:1-31, 45-57`); the estimate panel
  (`U/live:13-24`).

### A5. Retakes, error correction and the verdict relay (CODE)

**The path of one verdict:**

1. The desktop starts `strehl follow --interval-ms 250 <run>` at below-normal priority
   (`U/follow:37, 763-778`). It decodes each group and judges it with the stack's own gate
   (`follow:127-274`), one JSON line per group.
2. A desktop thread reads that journal every 200 ms (`U/follow:36, 623-673`), turns each
   new line into a verdict (`U/follow:721-739`) and posts it to the receiver on loopback,
   up to ten tries 200 ms apart (`U/follow:742-758`).
3. The receiver keeps verdicts in memory only, 4 runs of 16,384 (`receiver:79-105`), and
   accepts the post from loopback alone (`receiver:316-368`).
4. The Pi asks for each owed group with one GET, 2 s timeout (`transfer:1140-1152`), on
   the capture thread before the next plane (`worker:2499-2563`).

**Who decides what:**

| Decision | Where |
| --- | --- |
| Whether a base group should be taken again, and why | PC (`follow:127-274`). A slip the engine can rebuild is `rebuilt: true, retake: false` (`follow:245-259`). Highlight and shadow groups are measured and never sent back for a retake (`follow:405-436`; `U/follow:722-730`) |
| How many times | Host: 2 by default, 5 at most (`worker:2264-2272`) |
| When and how | Host: before the next plane, through the approach from below, settle at least 2 s (`worker:1789-1797, 2657-2744`) |
| A shorter highlight group | Host, from the PC's `pinned` count: 64 sites or more, the next shorter shutter on the camera's list (`worker:1499-1525`) |
| Giving up | Host: a verdict unanswered for 15 s, or a 404 or 405, turns checking off **for the rest of the run** (`worker:2277, 2532-2552`; P H14, open) |
| By hand | `queue_retakes` and `queue_pass`, during a run or into an ended one, for planes the run took (`worker:2594-2651, 2800-3157`, limit at `2905-2908`) |

A consequence worth stating: verdicts exist only when a desktop is following. A client
that drives the host over HTTP alone (an agent, the phone) with error correction on gets
15 s of waiting at the first group and then no checking.

### A6. What the host knows about light (CODE)

- **Plugs only.** Two Shelly plugs of one model, both required (`power:32-37, 56-65`).
  A thread reads each every 4 s: on or off, watts, errors (`power:96-107, 186-197`). The
  state shows that and `warmup_seconds` (`power:126-133`).
- **No flux per frame anywhere on the host.** Nothing reads a sensor, and the host never
  opens a RAW's pixels (it hashes the bytes, `transfer:1058`).
- **Warm-up.** A managed-power stack waits the rest of `warmup_seconds` (default 5 s),
  then requires the light's plug to draw more than 0 W within 5 s (`worker:2748-2796`).
  After that the lamp is **not checked again during the run**. The time the light came on
  is kept only when this controller switched it (`power:50-52, 235-242`) and is not
  published (`power:113-119`).
- The desktop's calibration waits a fixed 150 s, counted from when it saw the light,
  because the output falls 11 % in the first 140 s (`U/measure:8, 26`).
- Watts are not written to the journal.

### A7. The Pi's unused resources

| Resource | Today | Source |
| --- | --- | --- |
| 40-pin header (GPIO, I2C, SPI, UART) | Unused: a search of the capture crate and `PROV` for GPIO, I2C, SPI and serial devices finds nothing | CODE |
| Two camera connectors (CSI), PCIe, real-time clock | Unused. Whether a clock battery is fitted is UNVERIFIED | ARGUED from the board model, `PISURVEY:62` |
| CPU | Four cores. During a 0.6 s four-shot plane each core runs at 30-55 % for about 5 s (the host process 75-120 % of one core, the bridge 1-14 %), then about 2 s near 0 %. Idle: 0-2 % | MEASURED (record), `PICPU:6-49` |
| RAM | 4 GB board, 3.8 GB free (`PISURVEY:63`). The spool was a **1 GiB** tmpfs on 2026-11-20 (`PISURVEY:96, 99`) where `PROV:98` and `PIDOC:159-164` say 2 GiB. Eight queued RAWs of 124.6 MB are 997 MB (`transfer:494`) | MEASURED (record) |
| Second network interface | `wlan1` 10.0.0.178 (USB 3 adapter, route metric 100) and `wlan0` 10.0.0.187 (metric 600) are both up on the same /24; `eth0` is down (`PISURVEY:73-84, 125`). All traffic leaves by `wlan1`. The upload client binds no interface (`transfer:81-86`) and the server binds one address (`headless:89-94`). The second radio only answers | MEASURED (record) + CODE |
| microSD | 117 GB, 110 GB free (`PISURVEY:95`); by policy never a RAW spool (`PIDOC:159-164`) | MEASURED (record) |
| Camera card slot | Unused: the destination is forced to host only (`ptp:651-689`); the camera also offers two other values (CENSUS 303), one shaped like host plus card (P H32, open) | CODE + CENSUS |

### A8. Writable properties the bridge does not use (CENSUS)

"Shape" is my reading of the values. Names of Sony codes are UNVERIFIED unless the
product already names them.

| Code | Line | Now | Allowed | Shape | Worth |
| --- | ---: | --- | --- | --- | --- |
| 0x5005 | 2 | 32786 | 15 values | White balance (standard PTP name) | Fix it for live-view measures (review 1 item 9) |
| 0xd20f | 287 | 3300 | 2500-9900 step 100 | Colour temperature in kelvin; 3300 suits the halogen lamp | The same, by number |
| 0xd210, 0xd21c | 288, 297 | 192 | 164-220 | Two white-balance tint axes | The same |
| 0x500c | 6 | 3 | 3, 32769, 32771 | Flash mode (standard name) | P H27 |
| 0xd200 | 272 | 0 | -3000..3000 | Flash compensation | P H27 |
| 0x5013 | 9 | 1 | 1, 229380, 229379, 229381 | Drive mode: single and three others (self-timer shaped). No continuous, no bracket | Nothing in this mode |
| 0x500b | 5 | 32769 | 6 values | Metering mode (standard name) | None in manual exposure |
| 0x5010 | 8 | 0 | not changeable now | Exposure compensation (standard name) | None in manual exposure |
| 0xd2a1, 0xd2a2 | 389, 390 | 3, 4 | 2-299, 1-10 | Focus bracket count and step width | P H28 |
| 0xd29d, 0xd29f, 0xd2a4, 0xd2a5 | 386, 387, 391, 392 | 3, 0, 0, 60 | [3, 5, 10], [1, 0], [1, 0], 2-900 | Neighbours of the bracket pair: order, interval or exposure-bracket shaped | Read once with H28 |
| 0xd169-0xd16d | 154-158 | 65535, 1, 30, 30, 3 | [off, 10..300], 1-5999, 10-600 step 10, 1-9999, [4, 3, 2] | Interval shooting or a timer: a start delay, an interval in tenths of a second, a shot count | The host already sequences; low |
| 0xd254 | 331 | centre | off, 1.0x, 4.7x, 9.3x | Magnifier (used by `magnify`) | Used |
| 0xd1bd | 219 | 10 | [10, 47] | Magnifier's first ratio | Low |
| 0xd222 | 303 | 1 | [1, 17, 16] | Store destination (used; 17 shaped like host plus card) | P H32 |
| 0xd253, 0xd288 | 330, 375 | 1, 5 | not changeable now, no alternatives | File type, RAW compression: fixed while pixel shift is on | None on this body (P R17) |
| 0xd22c | 307 | 1 | 7 values | Focus area | None in manual focus |
| 0xd211 | 289 | 1 | [1, 3, 2, 4] | Aspect ratio | None |
| 0xd0fa-0xd102 | 107-115 | 3; ranges -9..9 | 16 looks; eight sliders | Creative look or picture profile and its sliders | Fix the live-view rendering so preview measures do not change with a menu setting |
| 0xd231, 0xd252, 0xd255, 0xd25a, 0xd262, 0xd263, 0xd26a, 0xe00d, 0xe0cd, 0xe0d5 | 308, 329, 332, 333, 341, 342, 347, 407, 420, 422 | various | two to five states each | Unnamed switches. Silent mode, shutter type, first-curtain, SteadyShot, crop, touch and anti-dust are all switches of this size and would be among these or the ~150 others | Name them by the differential census of C25 |
| 0xd23f, 0xd241, 0xd242 | 318-320 | 0, 9, 63 | [0-6, 10, 11], [11, 8, 9, 14, 15], [61, 63, 66] | Unnamed lists | The same |
| 0xd052, 0xd055 | 35, 36 | 120, 1 | [120, 60, 30, 15, 8, 4, 2, 1], [60..1] | Rate or step lists | Unknown |
| 0xe040, 0xe050, 0xe059, 0xe097 | 408, 412, 413, 418 | 0, 32, 3, 0 | 0-16384 (disabled), 0-31 (not now), [3, 12], 1-255 | Lens-side controls beside the focus position 0xe042 (zoom or focus-speed shaped) | One read each during a jog |
| 0xd04c, 0xd1ca, 0xd1ce, 0xd1cf, 0xd1dc, 0xd223 | 31, 230, 233, 234, 243, 304 | "", "DSC", "", "", "C", "" | text | File-name prefix, folder or owner and copyright text | A run or specimen id written into every RAW by the camera itself (UNVERIFIED that these land in the file) |

Read-only and useful: 0xd218 (CENSUS 295; 100, range -1..100: battery per cent shaped),
0xd214 and 0xd215 (CENSUS 291-292; predicted size and pending files, used), and two
64-bit counters 0xe0d9 and 0xe0da (CENSUS 423-424; unknown: read them before and after
one exposure).

**Asked for and not found by shape:** a date and time property (the standard 0x5011 is
not in the census, so the camera's clock cannot be set through this list); shutter type,
silent mode, SteadyShot, pixel mapping, anti-dust and crop as named properties; any
writable movie property (starting a movie is a control press in Sony's protocol, not a
property; UNVERIFIED on this body); a bulb timer distinct from the 0xd169 family.

## Part B: new opportunities

Each item: what; evidence; why; a cheap test; effort (S, M, L); confidence that it is
feasible and worth it. "Extends" names the November item it builds on; the text says what
is new.

Not proposed again, because P section 14.3 or IMPL records a measurement against them:
longer settle; ISO in place of exposure; live view to time the settle; a proof from
camera previews; highlight groups only where the glints are; Sony's focus metadata as a
prior; a longer pixel-shift interval (H26).

### B1. Capture patterns a commanded lens allows

**C1. One "shot list" op in place of four special cases.** Extends W8, N8, N9, H3 and
review 1 item 33.

- What: `capture_list{steps: [{position, shots, shutter, iso, f_number, role, repeat}],
  validate_only}`. `role` is `base`, `highlight`, `shadow`, `guide`, `reference`, `dark`
  or `probe`, written to the manifest and to each file. The list is one or more runs of
  positions in the capture direction; the host puts an approach move between runs. With
  `validate_only` the host answers with the expanded list, the time and the bytes, and
  touches nothing.
- Evidence: today a list cannot reverse (`worker:3166-3172`); shots, ISO and aperture are
  run invariants (`worker:2426-2446`); a positions run drops highlight groups
  (`worker:1665`) and labels every shutter `base` (`worker:1841-1843`); guide frames and
  calibration are desktop command sequences with their own failure handling
  (`U/guide:1-16`, `U/measure:69-72`).
- Why: C2, C3, C4, W8's per-position treatment, N8's interleaved stopped-down stack and
  N14's long tier are each a few lines of list once the host takes one. It also moves the
  multi-command sequences off the Wi-Fi link, where one command of two was dropped.
- New here: roles as data, several monotonic runs in one journal, and the dry run.
- Test: write the op against the simulator (`headless --demo`, `headless:25-27`) and run
  a list with three roles; then twelve planes on the rig.
- Effort M to L. Confidence high: aperture and shutter writes take 0.1 to 0.3 s and read
  back (P H24, MEASURED).

**C2. Come back to a reference plane during the run.**

- What: every N planes, and once at the end, re-shoot one fixed plane (say plane 1)
  through the approach, at the run's own exposure.
- Evidence: nothing in a run is ever seen twice, so drift, lamp fall and lens
  repeatability are all read from different pictures. The retake path already goes back
  to an earlier plane from below and returns (`worker:2657-2744`).
- Why: the same plane at 0, 5, 10 and 15 minutes gives, with no model in between: how
  far the picture walked (1 to 6 px on record), what the lamp did (8 to 11 %), and
  whether the lens returns to the same focus (P section 3 found a rotation shaped like a
  V about the reference plane, cause not established: "drift in time would not turn
  round"). It is an anchor in time where N3's guide frames are an anchor in depth, and it
  is at the working aperture.
- Cost: about one retake (10 s) per visit: six visits in a 150-plane stack is a minute.
- Test, with no code: start a 100-plane run with `max_retakes` 5 and send
  `queue_retakes{planes: [1]}` every 20 planes. `follow` then holds five attempts of
  plane 1 spread through the run: register them against each other and compare their
  levels.
- Effort S for the test, S to M as a plan option (needs C1 or a plan field). Confidence
  high that it measures; medium that the engine should use it as an alignment anchor.

**C3. Interleaved passes: odd planes, then even planes.** Related to W7 (a draft first);
the purpose here is different.

- What: pass A takes planes 1, 3, 5, ... in the capture direction; one approach move;
  pass B takes 2, 4, 6, ...
- Evidence: in every stack so far time and depth rise together, so anything that changes
  with time is indistinguishable from something that changes with depth. Three open
  questions sit exactly there: the V-shaped rotation, the fall of four-shot yield over 25
  minutes (IMPL, open) and the walk of the picture.
- Why: with two passes a drift in time shows as a step between neighbouring planes
  (odd against even), which no optical law produces, so the alignment solve can separate
  the two. And pass A alone is a complete stack at twice the step after half the time:
  the draft of W7 at no extra cost, and the place for W14 to decide where pass B is
  needed at all.
- Risk: whether the lens returns to the same focus units after the long move between
  passes (C2 measures that first).
- Test, with no code: two `capture_positions` runs back to back, odd list then even
  list, same marks; align each and compare plane k of one against its neighbours in the
  other.
- Effort: S for the test, M for one run (C1) plus an engine check that planes may be out
  of time order. Confidence medium.

**C4. Matched dark frames at the end of every run.** Extends H35 (a per-run light choice
"so dark frames are dark").

- What: after the last plane, switch the lamp's plug off, wait for 0 W, take a few frames
  at the run's shutter and ISO (role `dark`), then power down.
- Evidence: the host already switches the lamp and reads its watts (`power:212-246`); a
  managed run ends by turning the light off anyway.
- Why: a hot-site map and a black level at the sensor temperature the run ended at, for
  the one injected noise model, at 2 to 10 s a run. Room light leaks in unless the room
  is dark: the frames say so themselves.
- Test: by hand today: `power{light, off}` then a `capture_positions` test shot; look at
  the level and the hot sites against the profile's.
- Effort S after C1. Confidence medium (value depends on how far the profile's values
  drift with temperature, which nobody has measured here).

**C5. A magnifier raster in calibration.**

- What: at 9.3x, visit a grid of magnifier centres and run the sweep's peak measure in
  each, in place of one sweep of the whole frame at 1024 x 680.
- Evidence: the camera offers 4.7x and 9.3x (CENSUS 331) and the host can centre it
  (`magnify`); the sweep places half its tiles within 14 to 17 units of their RAW focus
  with a preview curve nine sharp depths wide (`U/sweep:6-13`); the host's survey refuses
  the magnifier (`worker:3324`). The camera clamps the centre near the edges.
- Why: at 9.3x a live pixel is close to a sensor pixel, so the peak is as narrow as the
  RAW's. It may also settle review 1 item 37 (the +27 to +30 unit offset between live and
  RAW focus) by showing whether the offset survives at full resolution.
- Test: one tile by hand: 33 positions at 9.3x on the slide, compare the peak's width and
  place with the RAW cluster of the same tile.
- Effort M. Confidence medium; it costs time (centres x positions) unless H6 is built.

### B2. The engine in the loop

**C6. Verdicts that ask for more than a retake.** Extends W14, W15.

- What: let the checker answer with an action: `infill{position}` (a new plane between
  two that leave a focus gap), `extend{count}` (the subject has not ended at the last
  plane), `stop_after{plane}` (it has), `pause{reason}`. The host carries out a bounded
  number, journals each, and gives new planes numbers by position.
- Evidence: the receiver accepts five verdict words and a retake flag only
  (`receiver:316-368`); a follow-up can only repeat planes the run took
  (`worker:2905-2908`); `follow` already writes in-focus surveys per plane
  (`follow:166-182`).
- Why: W14 would stop a run early; nothing today can make one longer or denser, and
  running out of focus at the far end is found after 40 minutes. A rail operator cannot
  see that while shooting; the engine can.
- Test: offline on a kept stack: drop every third plane and the last ten, run `follow`,
  and see whether its surveys name the gaps and the missing end.
- Effort M (host) plus M (the checker's rule). Confidence medium.

**C7. Photometry on the Pi for every RAW.** Extends R4 and N16; uses what H5 calls waste.

- What: while the Pi reads each RAW to hash it, also compute from the pixel strip: the
  count of sites at the white level, the mean of one or two fixed patches, the frame's
  mean. Journal them per member.
- Evidence: the whole file is in RAM and read once already (`transfer:1058`); the format
  is uncompressed (`ptp:453-457`), so the strip needs no decoder; about two and a half
  cores are free even in the busy five seconds (`PICPU:6-49`).
- Why: (a) a flux reading per frame with no photodiode, for Q21 and the highlight ratio
  fit; (b) the N16 reaction decided at once on the Pi, where today it waits for the PC
  and is dropped in silence when the checker is absent (F2 below); (c) "this plane is
  dark" caught before the next 150 are (C19).
- Not included on purpose: registration on the Pi. The lens has left the plane before
  the RAWs are fetched, so it would not save the approach.
- Test: on the PC, from kept RAWs: count pinned sites in the strip and compare with the
  `pinned` numbers in the follow journal; plot a patch mean against time for one run and
  compare with the lamp's known fall.
- Effort M. Confidence medium to high.

**C8. Wait for quiet.** Extends R13 (stillness log) and review 1 item 52.

- What: when the rate of slip verdicts over the last K planes passes a threshold, pause,
  take a single probe group every half minute, and resume when one passes. Journal the
  disturbed intervals.
- Evidence: 0.37 retakes a plane with the owner walking against 0.13 in a quiet house
  (P section 3.7); each retake costs about 10 s and the count is capped at 2
  (`worker:2264`), after which the plane keeps a bad group.
- Why: a robot can wait; a person at a rail would not. A storm of retakes spends more
  time than a pause and still ends with single-shot planes.
- Test: replay the follow journals of the walking and the quiet run and count what a
  rule "pause after 3 slips in 6 planes" would have saved or cost.
- Effort S to M. Confidence medium.

**C9. Capture without the PC, to a durable spool.** Extends H21 (connect without the PC,
captures refused) and H32.

- What: an optional spool on a USB SSD or NVMe on the Pi that takes RAWs when the PC does
  not answer, and drains when it does.
- Evidence: the run stops when the PC is away for 180 s (`transfer:118-149`); a Pi power
  loss before the PC acknowledges loses the exposure (`PIDOC:244-245`); the RAM queue is
  eight frames (`transfer:494`).
- Why: a scheduled stack at night must survive the PC sleeping, restarting for an update
  or losing Wi-Fi for five minutes. Error correction is off in that state, which the run
  should say.
- Test: time `write + fsync` of a 125 MB file on a USB 3 SSD on the Pi while a group is
  being fetched; it must stay under a plane's 5.6 s.
- Effort M. Confidence medium (hardware, about the price of the SSD).

### B3. Speed

**C10. Write the next shutter at the last arrival, as the lens is.** Extends H1, H2
(both built).

- What: give the bridge the next group's shutter with the capture command; it writes
  0xd20d where it now writes the focus position.
- Evidence: a shutter change is a separate command after the group, with a readback poll
  every 40 ms (`ptp:611-643, 713`), twice per highlight plane (`worker:1462-1493`); a
  highlight group adds 0.7 s for its two changes in the host's own estimate
  (`timing:28-34`). The camera takes a focus write at that instant (`LAB:107-114`).
- Why: up to about 0.5 s a highlight plane, and each ladder step adds another change.
- Test: lab bridge: write the shutter at the fourth arrival event, take the next group,
  read its exposure time. A shutter write there is UNVERIFIED.
- Effort S to M. Confidence medium.

**C11. Use the second radio or switch it off.**

- What: either bind RAW uploads to one interface and control plus live view to the
  other, or take `wlan0` down.
- Evidence: two interfaces on one subnet (`PISURVEY:79-84`); no binding in the client
  (`transfer:81-86`); upload speed is the bound once exposures shorten (P H7).
- Why: two addresses on one subnet let the Pi answer for either address on either radio
  unless the kernel is told otherwise (UNVERIFIED how it is set), which is a candidate
  for the spread in upload speed; and an idle second radio shares the air with the busy
  one. If the two are on different bands, splitting uploads from control would keep live
  view and commands responsive during a burst. Wired Ethernet (H7) remains the real fix.
- Test: `experiments/capture-pipeline-2026-11-20/wifi-rate.py` with `wlan0` down, then
  bound to each interface.
- Effort S. Confidence low to medium.

**C12. Size the RAM spool to the board.** Extends H22.

- What: check the mount; make it 3 GiB and the queue 20 frames on the 4 GB board.
- Evidence: 1 GiB measured against 2 GiB documented (`PISURVEY:96, 99`; `PROV:98`);
  eight frames are 997 MB (`transfer:494`); 3.8 GB is free (`PISURVEY:63`).
- Why: at 1 GiB a full queue leaves 27 MB; at 3 GiB the run rides out a Wi-Fi stall of
  five planes without stopping the shutter.
- Test: `df` on the Pi when the rig is free.
- Effort S. Confidence high.

### B4. Time and telemetry

**C13. A time for every exposure, from the camera's own events.** Extends review 1
item 62 in spirit; H6 asks for a timestamp on live view only.

- What: in the bridge, stamp the full press and every 0xc206, 0xc201, 0xc202 and 0xc218
  with the monotonic time and the wall time, and put them in the group's reply. Count
  0xc203 and find out what it is.
- Evidence: arrivals are counted, not timed (`ptp:516-517`); the per-file `seconds` is
  the end of the fetch (`ptp:1074`); the events exist (`LAB:71-73`).
- Why: with each member's time to 10 ms the engine can fit sway against time inside a
  group (members are 1.1 s apart), verdicts can be laid against the clock, and live
  frames can be matched to RAWs. It is also the instrument for the yield that falls over
  25 minutes.
- Test: the lab logs already hold these times (`l8-settle.jsonl`, `l9-sustained.jsonl`):
  check that arrival spacing is stable enough to carry meaning before building.
- Effort S. Confidence high.

**C14. Clock discipline.** Extends review 1 items 9 and 62.

- What: add a monotonic millisecond count and a boot id to every journal event; publish
  the Pi's time in the state so the desktop records the offset at the start of a run;
  refuse a schedule when the clock is known to be unsynchronised.
- Evidence: wall clock only (`journal:12-17`); the schedule fires by it within 60 s
  (`schedule:248-256`); run folders are named by it (`journal:61`); no time service is
  provisioned (`PROV`).
- Why: a Pi that starts without the network keeps a stale clock: a schedule then fires
  at the wrong time or is missed, and folders sort wrongly.
- Test, with no rig: for an old run compare each `capture_buffered` time (Pi clock) with
  the receipt's `saved_unix_ms` (PC clock) less the upload seconds: the offset and its
  spread fall out.
- Effort S. Confidence high.

**C15. One health row per plane.** Extends H41 (a health block over HTTP).

- What: journal with each group the Pi's temperature and throttle flags, free RAM, the
  Wi-Fi signal and rate, the USB link speed, the plugs' watts and the light's age.
- Evidence: the USB speed is read once at connect (`worker:552-555`); none of the others
  is read at all.
- Why: a series joined to planes is what explains a slow drift in yield or speed
  afterwards; a block over HTTP shows only now.
- Effort S. Confidence high.

**C16. A run report command.**

- What: `strehl run-report <run>`: one table, a row per group, joining `events.jsonl`,
  both receipts, the follow journal and C15's row.
- Evidence: the pieces lie in four places with three clocks (A2);
  `experiments/capture-pipeline-2026-11-20/group-timeline.py` is the one-off version.
- Why: every investigation so far rebuilt this join by hand.
- Effort S. Confidence high.

### B5. Sensing the surroundings

**C17. Temperature, from the files first.** Extends H37 and R12.

- What: (a) see whether the RAW's maker notes carry a camera or ambient temperature and
  whether the linked decoder exposes it; (b) a small I2C sensor at the subject and one
  on the lens barrel, logged in C15's row.
- Evidence: the picture walks 1 to 6 px for thermal reasons (P R11) and the lamp is
  174 W; nothing measures temperature (A2).
- Why: drift against temperature tells whether the walk is the lamp heating the stage,
  the lens or the body, before the rigid frame is built to cure it.
- Test: (a) costs one metadata dump of an existing RAW. Tag numbers may be used as
  facts; do not open GPL sources to find them (AGENTS source-license rule). UNVERIFIED
  that the field exists on this body.
- Effort S for (a), S to M for (b). Confidence medium.

**C18. A witness camera.**

- What: a small camera on one of the Pi's camera connectors, looking at the stage from
  the side; a still with every run and on request.
- Evidence: both connectors are free (A7); a remote or scheduled run has no view of the
  stage except through the taking lens.
- Why: is the specimen still on its pin, is the diffuser in place, is the lamp head
  where it was, did something fall: questions a person answers by glancing, and an agent
  or a schedule cannot. It also records the staging with the run (W9, by picture).
- Effort M. Confidence medium; optional hardware, so it must stay optional in the
  configuration.

### B6. Light

**C19. Watch the lamp for the whole run.** Extends H34.

- What: before each group look at the cached plug reading; if the light is off or its
  watts have fallen below a share of the run's first reading, pause with a message. Write
  watts and the light's age in each `capture_intent`.
- Evidence: one check before the first exposure (`worker:2781-2795`); the reading is
  already refreshed every 4 s (`power:96-107`); the plugs take commands from any device
  on the LAN (P H44).
- Why: a failed bulb or a plug switched by something else turns the rest of a 40-minute
  stack black, and the PC's checker does not call a dark group a slip.
- Note: watts are probably not a measure of light output (the slow fall is likely
  thermal, not electrical; UNVERIFIED), so this is a watchdog, not a meter. C7 is the
  meter.
- Test: simulator: a plug that reports 0 W at plane 5.
- Effort S. Confidence high.

**C20. A dead-man for the lamp.** Extends H35 (which names the plug's auto-off as a
backstop for keeping the light warm).

- What: when the host turns the light on, arm the plug's own flip-back timer for a few
  minutes and re-arm it every plane.
- Evidence: the host sets the switch with no timer (`power:212-246`); if the Pi stops
  mid-run the 174 W lamp stays on until somebody comes.
- Why: unattended runs. The plug then needs no host to be safe.
- Test: one RPC to a plug by hand when the rig is free. UNVERIFIED that this plug model
  takes a timer on its switch call.
- Effort S. Confidence medium.

### B7. More than one client

**C21. Say who is driving.** Extends H22b and review 1 item 31.

- What: a `client` name on every request; in the state, `controller{client, since,
  last_command}` and a ledger of the last commands with their outcome (accepted, started,
  finished, failed with the error); an explicit `take_control`; 409 for a command from
  anyone else while a run or a calibration is in flight.
- Evidence: a request names no client (`session:892-900`); the gate is revisions only
  (`session:417-432`); commands were accepted and never run with two clients (P H22b,
  MEASURED); the brief for this review had to say "another session is driving the rig
  right now" in words, because nothing on the host could have told me.
- Why: the desktop, the phone, a schedule and agents now share one rig. A client that
  can read "the desktop's calibration owns the rig until it ends" does not need to
  guess, and one that waits on a command id does not need to infer success from a
  revision.
- Test: simulator with two scripted clients.
- Effort S to M. Confidence high.

**C22. Scoped keys, a brake on guessing, a careful dump.** Extends H44.

- What: an observe key (GET only) beside the operate key; a count of failed
  authentications with a growing delay, shown in the state; text properties left out of
  `GET /api/camera-properties` unless asked for.
- Evidence: one key does everything, power off included, and nothing counts failures
  (`remote:237-283`; `receiver:230-273`); the dump returns the camera's text properties
  as they are (CENSUS 31, 230, 233, 234, 243, 304), which can hold an owner's name once
  set and would travel in any diagnostics bundle (H41).
- Effort S. Confidence high.

### B8. Updates and observability

**C23. A tail of the run's events over HTTP.**

- What: `GET /api/events?since=<sequence>` (long poll or server-sent events) for the
  current run.
- Evidence: clients poll the whole state five times a second (`U/client:398-402`) and
  read the journal's copy on the PC through the receiver's folder; an agent on another
  machine has only the state.
- Why: exact, ordered, cheap progress for any client, and the base for C21's ledger.
- Effort S to M. Confidence high.

**C24. A standing simulator, and replay.** Extends H43.

- What: a second instance on another port with `--demo`, always up; and a simulator
  camera that plays back the `camera_reply` blocks of a recorded journal with their
  timings.
- Evidence: the flag exists (`headless:25-27`); today the only way to try a command
  sequence against the real HTTP surface is the rig, which was busy during this review.
- Why: agents and the desktop's tests can exercise new ops (C1, C6, C21) while the owner
  shoots; replay turns every past fault into a test.
- Effort S for the instance, M for replay. Confidence high.

**C25. Name the census by difference.** Extends H29 and H31.

- What: the owner changes one menu item on the body at a time (shutter type, silent,
  SteadyShot, crop, anti-dust, touch); a script takes the property dump before and after
  and prints what moved.
- Evidence: 428 properties, 23 named (`ptp:794-850`); IMPL found no property for
  SteadyShot or shutter type by looking; the dump is one GET (`remote:120-123`).
- Why: twenty minutes at the camera settle which of the unnamed switches of A8 matter,
  and whether the vertical motion that live view shows at twice the RAWs' is
  stabilisation (R12's untested cause).
- Effort S, with the owner at the body. Confidence high.

## Fragile spots found while reading (CODE; none was run)

| # | What | Where | Confidence |
| --- | --- | --- | --- |
| F1 | A `capture_positions` run of kind `positions` with `shutters` and error correction on: a retake is taken with the base tier, whose expected shutter is the one the run started at, while the camera holds the last position's shutter. The group check then stops the run ("ShutterSpeed changed during the run"). Surveys and test shots escape because they are never checked | `worker:1794, 1838-1847, 2438-2445` | Medium |
| F2 | A highlight reaction whose verdict errors or does not come in 15 s is removed with no journal event; and once a base verdict is missed (`verify` false) no later plane registers a reaction either, also silently | `worker:1566-1570, 1858-1860, 2532-2552` | High |
| F3 | A positions run with `shutters` labels every group `base`. A consumer that takes `tier` to mean "the run's exposure" reads groups of different exposure as one tier | `worker:1841-1843, 2475` | Medium |
| F4 | The spool measured 1 GiB where provisioning and the document say 2 GiB | `PISURVEY:96, 99`; `PROV:98`; `PIDOC:159-164` | High that it was so on 2026-11-20 |
| F5 | The service user has password-less sudo and is in the `sudo` group (review 1 item 66 covers the first; listed so it is not lost) | `PROV:23, 47` | High |

## Suggested order

1. No code, when the rig is free: C2's test (queue plane 1 five times in one run), C3's
   test (two runs), C12's `df`, C25 with the owner.
2. No rig: C14's offset from old receipts, C7's and C8's replays on kept files, C16.
3. Small host changes: C13, C15, C19, C21, F1, F2.
4. Then C1, which C3, C4 and C6 rest on.
