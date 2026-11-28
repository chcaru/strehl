# Strehl capture stack: read-only review

Nothing was modified, built or run, and no network call was made. Root for all paths: `C:\dev\blog\death-of-software\projects\strehl\`.

**How this was read.** I read these myself: `crates/strehl-capture/src/ptp.rs` (all), `worker.rs` (all non-test code), `backend.rs`, `power.rs`, `model.rs`, `bin/headless.rs`, `remote.rs`, `session.rs:1-970`, `timing.rs`, parts of `transfer.rs`, `receiver.rs`, `journal.rs`, `tools/sony-control/provision-pi.py:86-151`, and `docs/pi-capture.md`. Four delegated readers covered the rest (docs and experiment notes; transfer/receiver/codec; desktop and CLI; provisioning and deploy). Tags:

- **CODE-VERIFIED**: I read the cited lines.
- **CODE-VERIFIED (delegate)**: a delegated reader cited the lines; I did not re-read them.
- **INFERRED**: reasoning from the above, or from Sony behaviour I could not check here.

Path shorthand: `ptp`, `worker`, `backend`, `session`, `remote`, `power`, `model`, `transfer`, `receiver`, `journal`, `timing`, `headless` are files in `crates/strehl-capture/src/` (`headless` = `bin/headless.rs`). `U/x` = `crates/strehl-ui/src/capture-x.rs`. `C/x` = `crates/strehl-cli/src/x`. `PROV` = `tools/sony-control/provision-pi.py`. `DEP` = `experiments/capture-implementation-2026-11-20/deploy.py`. Docs: `PC` = `docs/pi-capture.md`, `NC` = `docs/native-capture.md`, `P4`/`CAL`/`SHD`/`SETUP` = the four `docs/proposals/2026-11-*` files (plan-4, calibration spec, subject-highlights, setup page). Experiment notes: `PIPE` = `experiments/capture-pipeline-2026-11-20/results.md`, `IMPL` = `experiments/capture-implementation-2026-11-20/results.md`, `FL`/`SM` = `experiments/capture-fixes-2026-11-24/focus-limits.md` / `stillness-magnifier.md`, `CF25` = `experiments/capture-fixes-2026-11-25/README.md`, `CALI` = `experiments/capture-calibration-impl-2026-11-27/README.md`, `SPR` = `experiments/setup-page-2026-11-27/results.md`, `GR` = `experiments/capture-planning-flow-2026-11-26/grounding/results.md`, `SHDI` = `experiments/subject-highlights-detail-2026-11-23/impl/README.md`, `SURV` = `experiments/capture-pipeline-2026-11-20/evidence/pi-survey.txt`.

---

## Part A: factual answers

### A1. PTP operations and properties the bridge uses

**Operations** (all in `ptp`):

| Code | Meaning | Lines |
| --- | --- | --- |
| 0x1002 / 0x1003 | Open / close session | 562 / 1048 |
| 0x9201 | Sony connect, phases 1, 2, 3 | 564, 578 |
| 0x9202 | Extended device info; must report version 0x12c (PTP 3) | 568-577 |
| 0x9209 | Read all extended properties (every status and every poll) | 139 |
| 0x9205 | Set one property | 603-607, 941-942 |
| 0x9207 | Control "button": 0xd2c1 half press, 0xd2c2 release, 0xd301 power off | 862-866, 913-917, 1026 |
| 0x1008 / 0x1009 | Object info / object for handle 0xffffc001 (shot RAW) and 0xffffc002 (live view) | 852-854, 947, 955 |
| Events | 0xc206 image arrived, 0xc218 focus result; interrupt endpoint polled with a 10 ms timeout. All other events are ignored | 437-438, 1219-1225 |

**Properties:**

| Code | Name in the bridge | Use | Set? | Lines |
| --- | --- | --- | --- | --- |
| 0x500a | FocusMode | set to 1 (MF), saved and restored | yes | 640, 696 |
| 0xd222 | StillImageStoreDestination | set to 1 (host only) | yes | 641, 697 |
| 0xd23a | PixelShiftShots | 4 or 1 only | yes | 642, 651-653 |
| 0xd23b | PixelShiftInterval | forced to 65535 (shortest) | yes, constant | 643, 655, 691 |
| 0xd288 | RAW_FileCompressionType | set to 5 only inside `pixel-shift`; required to be 5 | constant | 658, 699 |
| 0xd21e / 0xd20d | ISO / shutter (`num<<16|den`) | `exposure` command | yes | 678-679 |
| 0xe042 | FocusPositionSetting | absolute target | yes | 782, 942 |
| 0xd254 | Focus_Magnifier_Setting (`ratio<<32|x<<16|y`) | `magnify` | yes | 1323-1335 |
| 0xd239 | PixelShiftMode | must be 1; enabled only in the camera menu | read only | 636, 691 |
| 0xd253 | FileType | must be 1 | never set | 698 |
| 0x5013 | DriveMode | must be 1 | never set | 701 |
| 0x500e | ExposureProgramMode | must be 1 (M) | never set | 671, 892 |
| 0x5007 | FNumber | status; held as a run invariant | never set | 721; `worker:1888-1901` |
| 0xe043 | FocusPositionCurrentValue | readback | n/a | 756, 803, 930 |
| 0xd221 | LiveViewStatus | must be 1 for a preview | read | 848 |
| 0xd23c / 0xd23d / 0xd215 / 0xd214 | Group status / progress / pending files / predicted size | capture loop and idle check | read | 626, 927-929, 734 |
| 0x5001 | BatteryRemain | status (null on the dummy battery, `GR:362-364`) | read | 725 |

- **Never touched** (CODE-VERIFIED by reading all of `ptp`, plus a grep of the capture crate and docs): aperture write, shutter type (mechanical, electronic, front curtain), flash mode or compensation, SteadyShot, white balance, exposure compensation, live-view quality, relative focus, AF, date/time, lens identity, body serial and firmware. The model is the literal `"ILCE-7CR"` (`ptp:741, 1286`).
- **Aperture:** cannot be set. It is read and checked only (`worker:962-965, 1888-1901`).
- **Shutter type, flash, SteadyShot:** cannot be read or set. SteadyShot off is a manual instruction (`tools/sony-control/README.md:37`).
- **RAW compression:** only the constant 5. `configure()` checks it but does not set it (see C4).
- **Recorded per group:** `capture_intent` carries the whole 21-property `camera_status` (`worker:1904-1908`; list at `ptp:713-735`). `capture_buffered` carries tier, ISO and shutter (`worker:1940`). Shutter type, flash, SteadyShot and white balance are therefore not in the journal.
- The bridge commands are tab-separated on stdin with JSON-line replies: `configure`, `status`, `pixel-shift N`, `exposure iso shutter`, `preview`, `focus target settle`, `capture-host timeout [next settle]`, `magnify r x y`, `power-off`, `quit` (`ptp:1288-1341`).

### A2. How a four-shot group is shot

- **By the camera's own Pixel Shift Multi Shooting.** One half press plus one release (`ptp:913-920`); the camera exposes four members and the bridge fetches each as it becomes ready (`ptp:945-967`).
- **16-shot is not reachable.** The bridge accepts 1 or 4 (`ptp:651`; "Public protocol allows writes 1 and 4 only", `ptp:642`); the controller refuses anything else (`worker:1342-1345`; `session:584`). Docs agree (`PC:19`; `SHD:513-516`).
- **Inter-shot delay:** the camera's interval, forced to shortest and not configurable (`ptp:643, 691`).
- **Settle:** `plan.settle_ms`, default 500, range 100-30000 (`model:223, 245`). It counts from the 0xc218 focus-result event, or from a stable readback (at least 200 ms) if no event arrives (`ptp:815-819, 531-535`). The first plane after the approach gets at least 2000 ms (`worker:1649-1652`).
- **Pipelining:** the lens is sent to the next plane as soon as the last exposure is in the camera (`ptp:511-517, 939-943`). It is switched off when a highlight group follows (`worker:1502-1506`).

**Per-plane budget (0.6 s, ISO 100, MEASURED 2026-11-20):**

| Component | Before | Pipelined, as built | Source |
| --- | --- | --- | --- |
| Half to full press | 0.30 s | no pause | `PIPE:35-38`; `ptp:911-914` |
| Four exposures plus camera time per image | 4 x (exposure + about 0.55 s) | same | `PIPE:82-89`; `timing:44-59` |
| Fourth RAW ready and fetched | 0.25 + 0.4-0.5 s | same; lens moves meanwhile | `PIPE:35-38` |
| Idle check | 0.25 s | 0.08 s | `ptp:545` |
| Focus move, readback, settle | 1.24-1.26 s | 0.02 s | `PIPE:28-33`; `IMPL:29-33` |
| Intent to shutter (journal, status, capacity) | 0.03-0.38 s | not re-measured | `PIPE:28-33` |
| **Plane** | **7.3 s** | **5.65-5.69 s** | `IMPL:29-33` |

- Model in code: plane = 4 x max(exposure + 0.55, 0.83) + 1.0 + max(settle - 0.55, 0) (`timing:54-59`).
- Floor: 4.29-4.44 s from 1/6 s down (`IMPL:77-86`).
- USB: 124.6 MB in 0.38-0.44 s at 5000 Mbit/s (`PIPE:19-21`); 3.1 s at 480 (`ptp:1054-1058`).
- Upload: 1.11-1.15 s a RAW, off the critical path until the 8-file queue fills (`IMPL:29-33`; `transfer:494`).
- Highlight group: 19.0 s a plane with one against 11.3 s without (`timing:21-27`).
- Retake: about 10.2 s (`worker:1729`).
- Lab best was 5.09 s; the gap is the last RAW still being fetched before the next shutter (`IMPL:38-39, 231-232`).

### A3. Focus control

- **Moves** are absolute 16-bit positions through 0xe042, read back from 0xe043 (`ptp:744-845`). Units are "normalized camera commands, not lens counts" (`model:4`).
- **Approach:** every capture first goes to `start - direction x approach` (default 128, range 1-4096) and reaches each plane from that side (`model:224, 262-269`; `worker:1427-1438`). Retakes and `Go` re-approach (`worker:2146-2159`; `session:604-619`). Explicit positions must be monotonic (`worker:2614-2630`).
- **Manual jog and click do not approach**; click uses a fixed 100 ms settle (`session:559-581`).
- **Lens ends:** a readback unchanged for 1.5 s short of the target returns `stopped_short` (`ptp:747, 825-829`), which becomes `LensStopped` (`backend:456-464`). Manual moves record the end in `lens-travel.json` and stay Ready (`worker:1685-1719`; `headless:70`). Captures past a known end are refused (`session:956-969`). A plane the lens fails to reach gets one retry through the approach (`worker:1658-1679`).
- **Ends are learned only by bumping into them.** `Plan::prestart` checks 0..65535, not the lens's travel (`model:262-268`).
- **Repeatability (docs):**
  - Return from 128 below: -2.05 units, deviation 0.81; from above: -6.18 (`SPR:248-259`).
  - Revisited planes register within 0.17-0.28 px (`experiments/capture-implementation-2026-11-20/evidence/l11-return-analysis.txt:4-9`).
  - 500 ms settle passed 45 of 48 groups, 2000 ms 48 of 48 (`worker:1645-1648`).
  - One stall at 61892 is unexplained (`FL:98-104`).
  - Live-view focus peak sits +27 to +30 units from the RAW peak, cause not established (`CALI:184`).
- **Recorded per frame:** `focus_intent`, `focus_complete` with before/requested/readback/completion (`worker:1480-1491`), and the group's actual focus in `camera_reply.focus` (`ptp:963, 987`). The engine uses the journal's commanded target (`C/pixel-shift-cmd.rs:252`, delegate). In-file Sony focus metadata is read only for the A7C II (`docs/sony-focus-metadata.md:3`; `crates/strehl-raw/src/sony-focus.rs:148-150`, delegate).

### A4. Live view

- **Frame:** 1024 x 680 JPEG (`PC:263`), fetched one object per call (`ptp:846-860`), sent as base64 in a JSON line and decoded to RGB on the Pi for every frame (`backend:532-549`).
- **Rate is set by three stacked polling loops, not by the camera:**
  1. The worker fetches one frame per idle turn of a 120 ms wait (`worker:607, 1082`).
  2. The web thread republishes every 160 ms (`remote:178`).
  3. The desktop polls state every 200 ms and then the preview (`U/client:400`; `U/client:843-851`, delegate).
- **Measured:** 5.6-6.0 fps through the host against 30 fps through the lab bridge (`SPR:272`; `PIPE:98`). First frame after a focus command arrives 0.72-0.91 s later (`SPR:268-272`).
- **During a capture** there is one frame per plane (`worker:1944`).
- **No capture timestamp** travels with a frame; the desktop times frames on arrival (`U/still:635-647`, delegate).
- **Uses:** Pi survey (33 positions, median of three frames, `worker:2760-2865`); desktop calibration sweep (33 positions over ±3000, 1.10 s each, `GR:194-196`); stillness check (about 20 s at the largest magnifier, `U/still:1-31`, delegate); automatic subject outline; peaking and histogram. The "depth lens" and its siblings are overlays of calibration results, not live measurements (`U/live:1622-1646`, delegate).
- **Magnifier:** ratios 0, 10, 47, 93 tenths (`SM`). The camera clamps the centre to x 73..567, y 59..421 of 639 x 479 (`ptp:337-352`). It resets to 0 after any focus move (`SPR:274-275`) and is locked during capture (`worker:890-894`). The state exposes only the ratio, not the centre the camera kept (`session:186`).
- **Known limits:** vertical motion reads about twice the frozen RAWs (`CF25:79-90`); brightness varies 4 % frame to frame (`SPR:239-241`); one live pixel is 9.3 sensor pixels (`SPR:272`).

### A5. The light

- **Device:** Schott KL 1500 LCD halogen source, 174 W (`worker:2242`; `SPR:8-9`), on a Shelly Plug US Gen4. The camera's dummy-battery supply is on a second plug.
- **Switching:** local HTTP RPC, no authentication (`power:134-150`; `PC:73-74`). Methods are `Shelly.GetDeviceInfo`, `Switch.GetStatus`, `Switch.Set` with readback and no replay (`power:151-246`).
- **Intensity and channels:** none. On/off only. Watts are used only to confirm a load before the first exposure (`worker:2233-2248`).
- **Warm-up on the Pi:** a fixed wait, default 5 s, at most 300 s (`power:38-40, 78-81`), skipped when this controller switched the light on long enough ago (`power:113-119`; `worker:2208-2211`).
- **Warm-up on the desktop:** calibration waits 150 s (`U/measure:26`), from the desktop's own inference of when the light came on.
- **Measured dimming:** +8.14 % at 6.9 s, within 1.05 % from 167 s, with a later +4.4 % step at 435 s (`SPR:199-218`); 10.9 % in 140 s (`GR:351-353`). The plug's watts do not track it.
- **A managed-power stack waits only the 5 s default**, so its first minutes are up to about 9 % brighter. No drift compensation exists (`IMPL:165-170`; `U/pre:302-303`, delegate).
- **Pi outputs:** no GPIO, PWM, I2C, SPI or serial use anywhere (delegate grep: zero hits). The 40-pin header, Ethernet (down, `SURV:73`) and spare USB ports are free.

### A6. Transfer and storage

- **Path:** each member is written to tmpfs (`/run/strehl-raw`, 2 GiB, `PROV:98`), hashed once on the Pi (`transfer:1042`), bound by a durable intent file before the next shutter (`transfer:735-753`), and sent with `PUT /api/files/{run}/{name}` as a CFA-predictor plus Zstd-1 stream.
- **Concurrency:** 2 upload threads, 4 encoder threads, queue of 8 (`transfer:494-497`).
- **Receiver:** decodes, checks SHA-256, re-encodes to archive format 2, decodes again to verify, fsyncs, commits without overwrite (`receiver:613-626`; `crates/strehl-raw-codec/src/archive.rs:192-196`, delegate).
- **Formats:** 1 = wire stream in an envelope; 2 = indexed, CRC per chunk, 4.3 % smaller (the default); 3 = lossy calibrated, written only by `strehl compact` (codec, delegate).
- **Throughput bound:** Wi-Fi, 58 MB/s on one stream and 69 on two (`PIPE:56-57`). ISO 1600 at the exposure floor needs 63 MB/s (`IMPL:77-86`).
- **Admission:** 4 x 160 MiB tmpfs reservation per group (`transfer:969-971`; `ptp:19`); PC space assumes 160 MiB per RAW plus 512 MiB (`capacity.rs:5-36`, delegate).

| Event | What the code does |
| --- | --- |
| Wi-Fi drop | RAW upload retries every 2 s for 180 s (`transfer:118-149`). The capacity check (3 s, no retry, at most every 5 s) aborts the run sooner (`transfer:159-164, 985-992`; `worker:1910`) |
| PC asleep | Same as a drop. The receiver blocks idle sleep only (`receiver-service.rs:41-49`, delegate) |
| PC disk full | Checked at start, per plane, per file. The receiver answers 503 and the Pi shows a generic wait for 180 s (`receiver:447`, delegate; `transfer:151`) |
| Receiver restart | Run registry and folder pin persist; uploads resume. Verdicts are memory only and are lost (`receiver:79-88`) |
| Pi process restart | tmpfs RAWs and intents survive; reconnect delivers them (`transfer:887-906`) |
| Pi reboot or power loss | Unacknowledged RAWs are lost. Their intents then block connect with no in-app way out (`transfer:446-464, 907-910`, delegate) |
| Receiver down | The camera cannot connect at all (`transfer:887-906`) |
| Resume of a stack | None. Only retakes or passes into an ended run, which need `result.json` and an in-memory pointer (`worker:2283-2286, 2343-2348`) |

### A7. State and recovery

- **Fault and Recover:** any error during an active phase sets `Fault` (`worker:1048-1066`). `Recover` quits the bridge, starts a new one and reconfigures; an uncertain exposure needs acknowledgement (`worker:777-821`). The run is not continued ("Start begins a new stack", `worker:815-818`). An idle status failure also faults (`worker:1086-1089`). There is no automatic reconnect.
- **Persisted on the Pi:** `headless.json`, `lens-travel.json`, `studio-schedule.json` (warm-up and schedule), `pending-transfers/`, `receipts/`, `active-journal.json`, and run journals.
- **Not persisted:**
  - `manage_power` (`worker:126, 644`), which confirms the reported reset;
  - error correction and its retake count (`worker:129-130`);
  - step, settle, approach, marks, subject and highlight plan (`session:31-43`);
  - the retake queue, the follow-up pointer, and when the light came on.
- **Camera settings:** each setting is saved on first write (`ptp:599-601`) and restored on quit, stdin EOF and power-off (`ptp:990-1004, 1012, 1046, 1342`). A remote exposure is therefore undone at shutdown. The notes add that the body wakes with its last capture's exposure and shot mode (`SPR:451-458`; `SHDI:80-81`).
- **Managed power** means wake camera, light on, light off, camera off for every capture (`schedule.rs:29-35`, grep-verified).
- **Version handshake:**
  - Bridge hello has protocol flags (`ptp:1286`; `backend:354-364`).
  - Controller state has `capabilities` flags (`session:206-225`).
  - Receiver reports `protocol: 1` and feature flags (`receiver:283`, delegate).
  - No build identity is served over HTTP. It exists only in each run's manifest (`journal:67-68`; `backend:335`).
- **Deploy:** `DEP` checks idle, copies, verifies hashes, backs up under `/root`, swaps, health-checks and rolls back (delegate). The Windows install script has none of that.
- **Logs:** two startup lines in journald; bridge stderr is discarded (`backend:241`); per-run `events.jsonl`; receiver and follow logs on the PC.

### A8. Security and safety

| Surface | Exposure |
| --- | --- |
| Pi controller, port 8787, HTTP | Client must be in the configured LAN; `/api/*` needs a static 48-hex bearer key and a same-origin check; 16 KiB body limit (`remote:124, 236-306`). An unauthenticated LAN device gets only the three static assets |
| A key holder | Can fire the shutter, move focus, switch both plugs and schedule stacks. Cannot change paths or run commands |
| PC receiver, port 8789, HTTP | LAN plus bearer key; folder and verdict routes are loopback only (`receiver:230-273, 292, 322`, delegate) |
| Shelly plugs | No authentication. Any LAN device can cut camera power mid-exposure |
| Pi accounts | Service runs as `strehl` with `NoNewPrivileges`, `ProtectSystem=strict` (`PROV:126-144`). `strehl` also has `sudo NOPASSWD: ALL` (`PROV:47`, delegate) and the SSH key lives in the workspace |
| Pi files | `/opt/strehl-capture` was mode 0777 on 2026-11-20 and is first on `LD_LIBRARY_PATH` (`SURV:102-110`, delegate; `PROV:130`) |
| Root | Only `strehl-radio` (oneshot) and sshd |

No TLS anywhere; the key crosses Wi-Fi in clear on every poll.

### A9. What is hard-coded

- **A7CR:** USB ID 054c:0e88 (`ptp:1092-1093, 1151`); model literal; 160 MiB member limit (`ptp:19`); magnifier space 639 x 479 (`ptp:1326`; `session:756`); 1 or 4 shots; Sony shutter and ISO encodings throughout; power-on waits for that USB ID (`worker:551, 591`); sensor width table for two bodies (`U/still:415-421`, delegate).
- **This lens:** approach 128, sweep window 3000, default depth 45, memory bin 2000 units (`model:224`; `U/sweep:38-57`, delegate). Lens travel and lens memory are not keyed by lens.
- **This light:** "KL 1500 LCD" in an error message (`worker:2242`); Shelly `S4PL-00116US` only; both plugs required (`power:32-37, 59, 158`).
- **This installation:** `/run/strehl-raw` (`ptp:1239`); `strehl.local` (`remote:80`); file names `frame-NNNNNN.ARW` and `stack-*` (`receiver:144-155`); desktop default LAN `10.0.0.0/24` (`U/client:43`, delegate).
- **A second Sony body** needs: an ID list, device-reported identity and limits, sensor size from the decoder.
- **Canon or Nikon** need a new bridge speaking the stdin/JSON protocol, plus maker-neutral exposure units.
- **A rail or stage** needs a focuser seam separate from `Camera::focus` (`backend:72`), an axis description in place of 16-bit lens units, and an "all exposures done" signal from the bridge, because the pre-move is currently inside the bridge (`ptp:939-943`).
- **A flash** needs exposure tiers that are not shutter codes (`worker:1220-1245`).

### Where docs and code disagree

- `PC:135-146` still says four-RAW queue, one upload, 128 MiB members and "focus never moves until all four members"; the code has 8, 2, 160 MiB and the pre-move.
- `PC:163-165` describes readback-held settle; the code counts from the focus event.
- `PC:176` says the PC holds original-size ARWs; the default is `.ARW.straw`.
- `PC:72` documents a five-second lamp warm-up as adequate; measurements say about 150-167 s.
- `crates/strehl-capture/README.md:10-27, 85` describes the pre-pipeline, pre-retake design (delegate).
- `CAL:3-4` says nothing is built; `CALI` shows it built.
- `worker:108` still says "Connect your A7C II"; `worker:298` says "inspect the SD card" although the A7CR path stores nothing on the card.

---

## Part B: improvement opportunities

Format: **Now** (with citation), **Change**, **Gain**, **Effort**, **Risk**, **Verify**, tag.

### New camera capabilities

1. **Pixel-shift interval as a setting.**
   - Now: forced to shortest (`ptp:643, 655, 691`). Members were 0.14-0.50 px off in 19 of 26 groups, cause not found (`CAL:377-386`), and 34 of 211 planes were retaken (`worker:1726-1731`).
   - Change: offer the values the camera lists for 0xd23b (already in `status`, `ptp:730-737`).
   - Gain: if the body's shift needs settling time, fewer failed groups; each retake costs about 10.2 s.
   - Effort: S. Risk: longer planes; values may be read-only.
   - Verify: 24 groups at shortest and 24 at the next interval, same plane; compare follow verdicts and witness misregistration.
   - CODE-VERIFIED (behaviour); gain INFERRED.

2. **Read and record shutter type.**
   - Now: never read (A1). The Setup spec requires measuring "in the mode you shoot in" (`SETUP:171-172`), and read noise is 17-18 % higher at 1/8000 s with no cause (`SPR:109-111`).
   - Change: add the property to `status` and the journal; set it if writable.
   - Gain: noise-model keys and vibration diagnosis.
   - Effort: S to read, M to set. Risk: the property code must be confirmed in the owner's Sony reference.
   - Verify: journal shows the value for a four-shot group and for a single shot.
   - INFERRED.

3. **A property dump command.**
   - Now: the bridge parses every property but reports 21 (`ptp:274-326, 713-735`).
   - Change: a read-only `dump` returning code, type, value, writable, allowed for all.
   - Gain: finds items 2, 4-8 without a lab bridge; first step for any new body; feeds diagnostics.
   - Effort: S. Risk: none.
   - Verify: run idle, diff against `status`.
   - CODE-VERIFIED.

4. **Flash through the camera.**
   - Now: no flash property is touched; exposure tiers are shutter codes (`worker:1220-1245`). Planes cost 11.3 s at 2 s exposures against a 4.3 s floor (`timing:21-27`; `IMPL:77-86`).
   - Change: read, set and record flash mode and compensation; a flash-ready wait; power tiers.
   - Gain: about 2.5x faster planes at long exposures and motion frozen within each member.
   - Effort: M to L. Risk: Sony limits flash sync in pixel shift; recycle time may need a longer interval (item 1). Check the A7CR help guide first.
   - Verify: one plane with flash, check member registration and levels.
   - INFERRED.

5. **Set file type, compression and drive mode at connect.**
   - Now: checked, not set (`ptp:631-648, 695-702`); a body left in another mode fails connect with "Capture mode invariant 0x5013 changed".
   - Change: set and restore them as the SDK bridge does (`backend:403-408`); name the setting in the message.
   - Gain: no menu trip after using the camera by hand.
   - Effort: S. Risk: some are read-only in pixel-shift mode.
   - Verify: set RAW+JPEG on the body, connect.
   - CODE-VERIFIED.

6. **Aperture set.**
   - Now: read and held invariant only (`ptp:721`; `worker:1888-1901`).
   - Change: a `aperture` command.
   - Gain: other lenses, and Setup-page sittings such as a stopped-down dust frame. Not for the owner's stacking, which stays wide open.
   - Effort: S. Risk: none.
   - Verify: readback.
   - CODE-VERIFIED (behaviour).

7. **Host-plus-card destination as a safety copy.**
   - Now: host only is forced (`ptp:641, 697`); "loss of Pi power … can lose that exposure" (`PC:204-205`).
   - Change: allow the camera's host-and-card value for long stacks.
   - Gain: a second copy for multi-hour runs.
   - Effort: S to try. Risk: card write may slow the group.
   - Verify: time 12 planes each way.
   - INFERRED.

8. **Identity from the device.**
   - Now: literal model, no serial or firmware (`ptp:741, 1286`); the Setup spec asks for them (`SETUP:1624-1660`).
   - Change: read standard device info at open; add lens model if exposed.
   - Gain: calibration keyed to body and lens (items 46, 49).
   - Effort: S. Verify: manifest shows serial.
   - CODE-VERIFIED.

9. **Fixed white balance, SteadyShot check, camera clock.**
   - Now: none read (A1).
   - Change: fix and record white balance for live-view measurements; assert SteadyShot off for single shots; set the camera clock from the Pi.
   - Gain: steadier live-view levels; RAW timestamps that match the journal.
   - Effort: S each. Verify: readback.
   - INFERRED.

10. **Abort a group.**
    - Now: Stop and Pause wait for the whole group (`worker:1101-1125`; `PC:47-48`), up to tens of seconds with highlights.
    - Change: use Sony's cancel control if the reference has one, draining what was shot.
    - Gain: faster stop.
    - Effort: M. Risk: partial-group handling (item 40).
    - INFERRED.

### Capture speed

11. **Stop draining the upload queue on every shutter change.**
    - Now: `set_exposure` and `set_pixel_shift` first wait for every queued RAW and the journal to reach the PC (`transfer:952-958, 793-805`). A highlight plane changes shutter twice; the two-shutter survey changes it at every second position.
    - Change: drain only when the change is between runs.
    - Gain: an estimated 2-4 s per highlight plane (of the 7.7 s a group adds, `timing:21-27`), and a much shorter survey (88 frames took 478 s, `CALI:182-183`, against a 1.6-2.3 s single-shot plane).
    - Effort: S. Risk: low; queued files do not depend on the camera's shutter.
    - Verify: no new capture is needed first. In an existing highlight run's `events.jsonl`, the gap between `exposure_intent` and `exposure_complete` (`worker:1267-1280`) shows the drain.
    - CODE-VERIFIED (cause); saving INFERRED.

12. **Pre-move the lens during the highlight group.**
    - Now: pipelining is off for a highlight plane and the highlight group is taken with no next target (`worker:1502-1506, 1303`).
    - Change: pass the next plane to the highlight group.
    - Gain: about 1.2 s per highlight plane (the old focus step, `IMPL:29-33`).
    - Effort: S. Risk: the shutter is set back while the lens settles; harmless.
    - Verify: plane period with groups, before and after.
    - CODE-VERIFIED.

13. **Fetch the last RAW during the next group.**
    - Now: a group ends only when all files are fetched (`ptp:542-548`); measured but not built (`IMPL:231-232`).
    - Change: carry the last fetch into the next group's first exposure.
    - Gain: 5.65 to about 5.1 s (10 %).
    - Effort: M. Risk: the uncertain-exposure accounting and the "extra RAW" guard (`ptp:519-522`) must span groups.
    - Verify: 12 planes, all receipts match, verdict rate unchanged.
    - CODE-VERIFIED.

14. **Survey in two passes instead of alternating shutters.**
    - Now: long and short exposures interleave (`U/measure:866-889`, delegate), so every pair costs two shutter changes.
    - Change: one pass per shutter, or the `exposures[]` field the Setup spec proposes (`SETUP:1624-1660`).
    - Gain: two changes instead of about sixty.
    - Effort: S. Risk: a second approach move.
    - Verify: survey wall time.
    - CODE-VERIFIED (delegate).

15. **Take verdict polling off the capture thread.**
    - Now: one GET per owed group, 2 s timeout, between planes on the camera thread (`transfer:1124-1136`; `worker:1963-2018`).
    - Change: a background poller with one batch request.
    - Gain: no round trips before a shutter; no 2 s stalls on a slow link.
    - Effort: S. Verify: intent-to-shutter time in the journal.
    - CODE-VERIFIED.

16. **Cheaper journal writes before the shutter.**
    - Now: every event is an fsync on the microSD (`journal:113-124`), at least four a plane. `capture_intent` embeds the full status with every `allowed` list (`worker:1904-1908`; `ptp:737`), and the whole `events.jsonl` is re-read twice a plane (`transfer:771-791`).
    - Change: one fsync per plane at the intent; values only; incremental snapshots.
    - Gain: part of the 0.03-0.38 s intent-to-shutter time, and less card wear.
    - Effort: S. Risk: keep the intent-before-shutter rule.
    - Verify: journal timestamps over 50 planes.
    - CODE-VERIFIED.

17. **Hash while downloading.**
    - Now: the bridge writes the RAW, then the controller re-reads all 123 MB to hash it (`ptp:953-957`; `transfer:1042`).
    - Change: hash in the bridge's write stream.
    - Gain: one fewer pass per RAW on the Pi.
    - Effort: S to M. Verify: same hashes, `camera_seconds` shorter.
    - CODE-VERIFIED.

18. **Wired Ethernet to the Pi.**
    - Now: Wi-Fi at 58-69 MB/s is the transfer bound; Ethernet is unused (`SURV:73`); the plan notes 110 MB/s is needed below about 0.3 s exposures (`P4:331-333`).
    - Change: cable, if the room allows.
    - Gain: headroom for short exposures or flash, and the Wi-Fi fault class disappears.
    - Effort: S. Verify: `RAW MB/s` in the state.
    - CODE-VERIFIED (delegate, docs).

19. **Offer ISO as a time-against-noise choice.**
    - Now: calibration never chooses ISO (`U/station:1581`, delegate). Exposure sets the plane time down to the 4.3 s floor.
    - Change: show the plane time and predicted noise at two or three ISOs, from the engine's noise model.
    - Gain: up to 24 % faster at 0.6 s. The owner decides.
    - Effort: M. Verify: A/B stack.
    - INFERRED.

### Robustness and recovery

20. **Stopping the service kills the bridge.**
    - Now: `KillSignal=SIGINT` with the default kill mode signals every process in the unit (`PROV:134-135`). The bridge has no handler, and the controller returns without joining its worker (`headless:102-105`).
    - Change: `KillMode=mixed`; handle SIGTERM; join the worker; let the bridge finish the group and restore.
    - Gain: restarts and reboots that leave the camera clean.
    - Effort: S to M. Risk: stop can take as long as a group.
    - Verify: `systemctl stop` with a camera connected and idle, then check settings on the body.
    - CODE-VERIFIED.

21. **A pre-move that does not arrive faults a finished group.**
    - Now: after the pre-move the group waits for the readback to reach the target with no stall detection (`ptp:526-548`). A stall runs to `capture_timeout_s` (default 120 s) and leaves an uncertain-exposure fault, though all four RAWs were fetched. The ordinary focus path detects a stall in 1.5 s and retries (`ptp:825-829`; `worker:1658-1679`). This is tested as intended (`ptp:1480-1487`).
    - Change: end the group when its files are in and report the move as unsettled; let `focus_plane` retry.
    - Gain: a stall like the one at 61892 costs a retry, not the stack.
    - Effort: S to M. Verify: the scripted-group test with a lens that stops short.
    - CODE-VERIFIED.

22. **A network blip aborts the run.**
    - Now: the capacity check has no retry (`transfer:159-164, 985-992`); journal uploads get 10 s against 180 s for RAWs (`transfer:118-119`).
    - Change: treat both as "PC not ready" and wait.
    - Gain: stacks survive short drops.
    - Effort: S. Verify: block the receiver for 20 s mid-run.
    - CODE-VERIFIED.

23. **Restore the base shutter on every exit.**
    - Now: an error inside a highlight group leaves the camera at the highlight shutter (`worker:1296-1305`); only two-shutter runs are set back (`worker:1561-1568`).
    - Change: one guard at the end of `capture()`.
    - Gain: the next run does not inherit a five-stop-under exposure.
    - Effort: S. Verify: simulated failure in a highlight group.
    - CODE-VERIFIED.

24. **Make the controller own the exposure.**
    - Now: remote exposure is undone at shutdown (`ptp:990-1004`), and the body wakes at another exposure (`SPR:451-458`).
    - Change: keep the intended ISO, shutter and shot count on the Pi and re-apply them at connect; show a mismatch.
    - Gain: removes both reported traps.
    - Effort: S to M. Risk: the owner's by-hand setting is overwritten, so make it a visible choice.
    - Verify: managed-power cycle, read exposure after wake.
    - CODE-VERIFIED.

25. **Persist controller settings.**
    - Now: manage power, error correction, retake count and plan settings are memory only (`worker:126-130`; `session:31-43`).
    - Change: a small state file, as lens travel already has.
    - Gain: fixes the reported reset.
    - Effort: S. Verify: restart the service.
    - CODE-VERIFIED.

26. **Continue an interrupted stack.**
    - Now: a fault or restart ends the run. The journal already holds plan, positions and planes taken (`worker:2266-2325`), but follow-up needs `result.json` and an in-memory pointer (`worker:2283-2286, 2343-2348`).
    - Change: "continue from plane N" from the journal on disk.
    - Gain: a fault at plane 150 of 200 no longer costs half an hour.
    - Effort: M to L. Risk: the lens must re-approach; mark the join in the journal.
    - Verify: kill the controller mid-run, continue, stack.
    - CODE-VERIFIED.

27. **Durable verdicts, and a per-group timeout.**
    - Now: one unanswered group turns error correction off for the rest of the run (`worker:1988-2007`). The state reports only the setting, not that it went off (`session:196`). Verdicts are memory only and the relay drops a batch after about 2 s (`receiver:79-88`; `U/follow:712-718`, delegate).
    - Change: persist or replay verdicts; fail open per group; show "checks off since plane N".
    - Gain: a two-second receiver hiccup stops costing every later check.
    - Effort: S to M. Verify: restart the receiver mid-run.
    - CODE-VERIFIED.

28. **Connect without the PC.**
    - Now: connecting needs the receiver (`transfer:887-906`).
    - Change: allow a look-and-focus connection with captures refused.
    - Gain: framing and focus while the PC is busy or off.
    - Effort: M. Verify: connect with the receiver stopped.
    - CODE-VERIFIED.

29. **An in-app way out of lost-RAW and stray-file states.**
    - Now: after power loss an intent without its RAW blocks connect until files are removed by hand; so does a stray temp file (`transfer:446-464, 898-910`, delegate).
    - Change: journal `capture_lost`, ask the receiver whether it has the hash, clear the intent on acknowledgement.
    - Effort: M. Verify: pull power with a queue.
    - CODE-VERIFIED (delegate).

30. **Automatic reconnect when idle.**
    - Now: an idle status failure faults and waits for a person (`worker:1086-1089`).
    - Change: retry with backoff when no exposure is uncertain.
    - Effort: S to M. Verify: replug USB while idle.
    - CODE-VERIFIED.

31. **Restart the checker; acknowledge commands.**
    - Now: a crashed `follow` is not restarted for the run (`U/workspace:1900-1903`). Desktop state machines never see a command's result and wait out 45-720 s deadlines (`U/client:506-516, 809-814`). Both delegate.
    - Change: restart with backoff; tie each result to its request.
    - Gain: removes the hangs seen in rig runs 1 and 2.
    - Effort: S and M.
    - CODE-VERIFIED (delegate).

32. **Watchdog and restart policy.**
    - Now: no watchdog; `Restart=on-failure` with five tries a minute, after which only SSH helps (`PROV:121-133`).
    - Change: `Restart=always`, a systemd watchdog fed from the worker loop, the board watchdog.
    - Effort: M. Risk: a false trip during a group, so a long timeout.
    - CODE-VERIFIED.

### Focus control

33. **Variable-step plans.**
    - Now: a plan is start, end and one step (`model:270-281`). Explicit positions exist but drop highlight groups (`worker:1347`).
    - Change: positions as a first-class plan.
    - Gain: fewer planes where the sharp depth is wider (lens memory already stores depth per focus bin).
    - Effort: M. Verify: detail retention on one subject.
    - CODE-VERIFIED.

34. **Find the lens ends at connect, per lens.**
    - Now: ends are learned only when a manual move hits one (`worker:1685-1719`); one file for all lenses (`headless:70`).
    - Change: two moves at first connect of a lens; key by lens identity (item 8).
    - Effort: S. Risk: two full-travel moves, about 2 s.
    - CODE-VERIFIED.

35. **Measure approach distance and settle instead of fixing them.**
    - Now: 128 units and 2000 ms are constants (`model:224`; `worker:1649`); the return offset is -2 from below, -6 from above (`SPR:248-259`).
    - Change: a short automatic return test per lens. The Setup spec's Return check describes it.
    - Gain: shorter retakes where the lens allows.
    - Effort: M. Verify: `l11-return` style analysis.
    - CODE-VERIFIED (constants).

36. **Marks set after a jog carry a direction offset.**
    - Now: jog and click do not approach (`session:559-581`); `Mark` reads where the lens is.
    - Change: re-approach before marking, as `Go` does.
    - Gain: marks that match capture positions to within the measured 0.8 units.
    - Effort: S.
    - CODE-VERIFIED (behaviour); size of effect from `SPR`.

37. **Explain the +27 to +30 unit live-to-RAW offset.**
    - Now: frames are paired with the lens position on arrival, with no latency allowance (`U/live:273-278`, delegate).
    - Change: host timestamps on frames (item 38), then re-measure.
    - Gain: sweep results usable without a correction.
    - Effort: S after item 38.
    - INFERRED.

### Live view

38. **Event-driven live view.**
    - Now: three polling loops cap it near 6 fps against 30 fps at the bridge (A4). Each frame is base64 in JSON and decoded to RGB on the Pi whether or not anything needs it (`backend:532-549`).
    - Change: a preview pump in the worker, binary framing, a stream or long-poll keyed by generation, a capture timestamp header, decode only for the Pi survey.
    - Gain: about five times the frames. A 20 s stillness check could take 5 s, and the sweep's 1.10 s a position could roughly halve.
    - Effort: M. Risk: USB contention; keep it off during groups.
    - Verify: previews per second in the UI; the smoothness measure the owner asks for.
    - CODE-VERIFIED.

39. **Report the magnifier centre the camera kept.**
    - Now: the state has the ratio only (`session:186`); the camera moves a centre near an edge by up to 73 of 640 (`ptp:337-345`); the desktop does not clamp (`U/live:1729-1734`, delegate).
    - Change: publish x and y from the readback.
    - Gain: correct mapping of magnified pixels to the sensor at frame edges.
    - Effort: S.
    - CODE-VERIFIED.

40. **Journal a partial group.**
    - Now: members of a failed group are uploaded but no event binds them; a later retake can reuse their names (`transfer:1041-1055, 1117`, delegate, medium confidence).
    - Change: a `capture_partial` event and a durable file counter.
    - Effort: S.
    - CODE-VERIFIED (delegate).

### Light and power

41. **Warm-up by the measured settle time, and report when the light came on.**
    - Now: host default 5 s (`power:38-40`); the Pi knows when it switched the light on but does not publish it (`power:52, 126-133`); the desktop infers it (`U/workspace:667-694`, delegate).
    - Change: publish `on_since`; default a cold start to the measured 150 s, or correct drift from per-frame photometry.
    - Gain: even exposure through the stack.
    - Effort: S to M. Verify: mean level by plane over a cold-start stack.
    - CODE-VERIFIED.

42. **Keep the light warm between captures.**
    - Now: managed power turns the light off after every capture (`schedule.rs:29-35`).
    - Change: leave it on for a set time, with the plug's own auto-off as a backstop.
    - Gain: no 150 s wait between captures in a session.
    - Effort: S.
    - CODE-VERIFIED.

43. **A per-run light choice.**
    - Now: managed power lights every capture, so dark frames were lit (`SPR:75-86`).
    - Change: `light: wake | keep | off` on a run (`SETUP:1624-1660`, not built).
    - Effort: S.
    - CODE-VERIFIED (delegate, docs).

44. **Optional and other plugs.**
    - Now: both plugs are required and must be one Shelly model (`power:32-37, 59, 158`).
    - Change: each part optional; accept other Shelly generations; a by-hand light.
    - Gain: matches the owner's "by hand and optional" rule.
    - Effort: S to M.
    - CODE-VERIFIED.

45. **Lighter plug polling.**
    - Now: every read re-verifies identity (two RPCs) under the same lock as writes, every 4 s (`power:96-107, 163-185, 206-211`).
    - Change: cache the verified address briefly; separate read lock.
    - Gain: faster switching, less LAN chatter.
    - Effort: S.
    - CODE-VERIFIED.

### Transfer and storage

46. **Admit stacks by observed size.**
    - Now: PC space assumes 160 MiB a RAW (`capacity.rs:5-36`; `ptp:741`) though stored RAWs are 31-61 MB (`CAL:179-180`).
    - Change: use the run's observed `storage_bytes`.
    - Gain: about 2.7 times deeper stacks admitted.
    - Effort: S.
    - CODE-VERIFIED (delegate).

47. **Say why the receiver refused.**
    - Now: disk full, overwrite conflict and unknown run all return 503 and the Pi retries blindly for 180 s (`receiver:447`, delegate; `transfer:151`).
    - Change: 409 or 507 with a reason, shown on the Pi.
    - Effort: S.
    - CODE-VERIFIED (delegate).

48. **Receiver work off the async threads.**
    - Now: decode, re-encode, verify and fsync run on a two-thread runtime under a write lock (`receiver:670-711`; `receiver-service.rs:9-12`, delegate).
    - Change: blocking pool; later, have the Pi send format 2 so the receiver stores verified bytes as they arrive.
    - Gain: steadier uploads while `follow` and the stacker use the PC.
    - Effort: S, then M to L.
    - CODE-VERIFIED (delegate).

49. **Housekeeping.**
    - Now: `.receiving-*.partial` files, Pi receipts and journals, and `runs.json` grow without limit; the previous journal is re-sent on every connect (delegate).
    - Change: sweep and prune; clear `active-journal.json` on delivery.
    - Effort: S.
    - CODE-VERIFIED (delegate).

50. **Progress-based upload timeout.**
    - Now: 90 s total per request (`transfer:61-86`, delegate).
    - Change: time out on no progress.
    - Effort: S.
    - CODE-VERIFIED (delegate).

### Calibration automation

51. **Wider staleness rules and keyed lens memory.**
    - Now: calibration goes stale only on an outline change or a cold light (`U/workspace:547-555`); lens memory is keyed by focus bin, not lens or body (`U/measure:249-290`). Both delegate.
    - Change: add lens, body, exposure and age.
    - Effort: S to M (needs item 8).
    - CODE-VERIFIED (delegate).

52. **Tie stillness to interval and settle advice.**
    - Now: stillness is measured; interval is fixed (item 1).
    - Change: when members disagree, try the next interval and report which setting passed.
    - Effort: M.
    - INFERRED.

53. **Detect light settle by measurement.**
    - Now: a 150 s constant (`U/measure:26`).
    - Change: watch RAW or live levels until the slope is under 1 %.
    - Gain: shorter waits on a warm lamp, longer on a cold room.
    - Effort: M. Risk: live levels vary 4 % frame to frame.
    - INFERRED.

### Extensibility

54. **Write down the bridge protocol and add a capabilities object.**
    - Now: the protocol exists only in code (`ptp:1288-1341`; `backend:354-470`); the controller infers backend and RAW format from one flag (`backend:148-154`).
    - Change: a short spec; the bridge reports axis range, shot options, exposure in seconds, sensor size, magnifier space, model and serial.
    - Effort: M.
    - CODE-VERIFIED.

55. **A focuser seam.**
    - Now: focus is a method of `Camera` and the pre-move is inside the bridge (`backend:72`; `ptp:939-943`).
    - Change: a separate focuser with units, range, approach and settle; the bridge emits "exposures done" so any focuser can pre-move.
    - Gain: a rail or Z block on the Pi's free serial or GPIO.
    - Effort: M to L.
    - CODE-VERIFIED.

56. **Tile index and lighting state in the run.**
    - Now: file names are a fixed 16-character pattern and a tier is a shutter (`receiver:149-155`; `worker:1220-1245`).
    - Change: manifest fields for tile, light set and flash power.
    - Gain: XY tiling, multiple lights, polariser passes.
    - Effort: L.
    - CODE-VERIFIED.

57. **Other Sony bodies.**
    - Now: one USB ID, one model, one member limit (`ptp:19, 741, 1092-1093`).
    - Change: an ID table and device-reported limits.
    - Effort: S to M for a body with the same sensor.
    - CODE-VERIFIED.

### Operations

58. **Build identity and a health endpoint.**
    - Now: none over HTTP (A7).
    - Change: build and commit in the state and in the receiver's status; the desktop compares and says which side is old.
    - Effort: S.
    - CODE-VERIFIED.

59. **Diagnostics a person can get without SSH.**
    - Now: bridge stderr is discarded (`backend:241`); Pi temperature, throttling, memory and Wi-Fi rate need SSH (delegate).
    - Change: keep stderr; add health figures to the state; a download bundle with keys removed.
    - Effort: M.
    - CODE-VERIFIED.

60. **One tracked deploy for both sides.**
    - Now: the Pi deploy imports a gitignored helper and its health check requires a `power` object, so a rig without plugs rolls back (`DEP:18-19, 51`). The Windows script has no in-flight check or backup and kills by process name (`experiments/capture-calibration-impl-2026-11-27/rig/deploy.ps1:7-18`). Delegate.
    - Change: versioned directories, a `current` link, hash and identity check, rollback.
    - Effort: M.
    - CODE-VERIFIED (delegate).

61. **Self-test and a scripted-camera test.**
    - Now: the bridge has a fake USB link and a scripted group in its tests (`ptp:1354-1437`), but no whole-run test with highlight groups or stalls.
    - Change: `--self-test` on the Pi (tmpfs, receiver, plugs, libusb, clock); extend the scripted camera to items 11, 12, 21.
    - Effort: M.
    - CODE-VERIFIED.

62. **Clock for schedules.**
    - Now: schedules use the wall clock with no sync check (`schedule.rs:113-115`, delegate).
    - Change: refuse to arm when unsynced; order after time sync.
    - Effort: S.
    - CODE-VERIFIED (delegate).

63. **Refresh the stale documents** listed at the end of Part A. Effort: S.

### Security

64. **Protect the plugs.**
    - Now: no authentication (`power:134-140`; `PC:73-74`).
    - Change: Shelly digest authentication or a separate network.
    - Effort: S for the plugs, M for the client.
    - CODE-VERIFIED.

65. **Key rotation and an encrypted or signed channel.**
    - Now: one static key in clear on every poll, kept in browser storage (`remote:63-64`; delegate).
    - Change: rotation; per-request HMAC or TLS.
    - Effort: M.
    - CODE-VERIFIED.

66. **Tighten the Pi.**
    - Now: `/opt/strehl-capture` world-writable and first on the library path; `sudo NOPASSWD: ALL` with the key in the workspace (delegate, evidence of 2026-11-20).
    - Change: root-owned 0755; a narrow sudo rule for the deployer.
    - Effort: S.
    - CODE-VERIFIED (delegate).

67. **Smaller limits on the receiver's JSON routes; firewall rules on the private profile only.**
    - Now: 256 MiB body limit applies to settings and verdict JSON before the loopback check (`receiver:222, 287-294`); rules use `-Profile Any` (`tools/sony-control/allow-web-remote.ps1:16-20`). Delegate.
    - Effort: S.
    - CODE-VERIFIED (delegate).

---

## Part C: bugs and fragile spots

Fairly confident, read myself:

1. **Service stop kills the bridge mid-operation** and skips settings restore (`PROV:134-135`; `headless:102-105`; no signal handling in `ptp`). Item 20.
2. **A stalled pre-move turns a complete group into an uncertain-exposure fault** after up to 120 s (`ptp:526-548, 971-974`). Item 21.
3. **Every in-run shutter change blocks on the upload queue** (`transfer:952-958`). If the PC is unreachable, a highlight plane fails on a transfer error rather than a camera one. Item 11.
4. **Connect fails with a hex code** if file type, compression or drive mode differ on the body, because `configure()` checks them without setting them (`ptp:631-648, 695-702`). Item 5.
5. **A highlight-group error leaves the camera at the highlight shutter** (`worker:1296-1305`). Item 23.
6. **A 3 s capacity request without retry ends the run** (`transfer:159-164, 985-992`; `worker:1910`). Item 22.
7. **One missed verdict silently disables error correction for the run**, and the state still shows it on (`worker:1988-2007`; `session:196`). Item 27.
8. **Documented maxima exceed the 16 KiB command limit** (`remote:124`). 4096 positions or planes (`worker:2616`; `session:320, 353`) need over 20 KB, and a subject of 64 rings x 256 points (`model:164-165`) far more. Requests above roughly 2,700 positions would be rejected by the body limit.
9. **Wrong words in messages:** "A7C II" at start (`worker:108`); "inspect the SD card" on a host-only camera (`worker:298`).
10. **Live view is capped by constants** (120, 160, 200 ms), not the camera. Item 38.

Reported by delegated readers, not re-read by me:

11. Lost-RAW intents and stray temp files block connect with no in-app exit (`transfer:446-464, 898-910`).
12. Two upload threads share one `state` string, so one thread's "saved" can overwrite the other's `waiting_for_pc` and defeat the exposure gate (`transfer:472, 487, 722-726`). Medium confidence.
13. Frame-name reuse after a partial group (`transfer:1041-1055, 1117`). Medium confidence.
14. The verdict relay drops batches after about 2 s and the receiver over-reports `stored` (`U/follow:706-720`; `receiver:325-357`).
15. Desktop state machines predict `sequence_id + 1` (`U/workspace:815, 1502`), which breaks if the phone or a schedule starts something.
16. `follow` judges highlight groups with `judge` while the stack uses `judge_highlight` (`C/follow-cmd.rs:188-189`; `C/highlight-fusion.rs:468`), so the feed can disagree with the stack.
17. The poll thread verifies up to 32 runs every 5 s (`U/client:917-929`), delaying commands and previews.
18. `strehl-radio` chains three `ExecStart` lines; a failing `iw reg set` skips turning Wi-Fi on (`PROV:110-112`, which I did read).
19. A failed Pi install rolls back binaries but not the tmpfs size edit (`DEP:79-85`).
20. No directory fsync on Windows, so `durable: true` does not cover the rename (`receiver:124-130`, which I did read).

**Not established here:** whether value 5 for 0xd288 means "uncompressed" on the A7CR. The bridge asserts the label from a constant (`ptp:658, 963, 1286`), and the same number is called Lossless L for the A7C II SDK path (`PC:269`). File sizes (122,968,064 bytes in `worker:2891`) say uncompressed for four-shot groups; single-shot frames are worth one check.