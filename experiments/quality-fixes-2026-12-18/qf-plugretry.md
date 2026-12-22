# qf-plugretry: the host retries a plug that does not answer

> **Status, 2026-12-22: parked, not merged.** Reviewed three times, FIT WITH CHANGES each time
> ([reviews/qf-plugretry.md](reviews/qf-plugretry.md)); the fixes of section 14 have not been reviewed.
> The code is on branch `impl/qf-plugretry`, not on main, and nothing is on the Pi. Owed before a merge:
> a review of bc05f10e0 to b7a373c11 on a quiet PC with ten full runs of the tests, then seven checks on
> the rig and the owner's word for the Pi.

Lane `qf-plugretry`, branch `impl/qf-plugretry`, base main 343247a60. Hunt log entry Q67. Host crate only
(`crates/strehl-capture`). Nothing was sent to a real plug, lamp, camera, thermostat or the Pi; every test
runs on loopback stand-ins. The evidence and scripts are in [`qf-plugretry/`](qf-plugretry/).

The first version (fedf2683e) was reviewed: FIT WITH CHANGES, four must-fix findings (F1 to F4) and
corrections to the bounds and the survival claim. This record describes the second version, with the
review's tests taken in (section 6) and its numbers (section 5). Added since: the calls to the PC (section 11),
the switch-off of a camera that answers after a fault (section 12), and the fixes from the delta review with
the phone page (section 13).

## 1. The answer first

- **Why.** The lamp's plug left 8.9 % of reads unanswered while the lamp was lit, and 4.6 % with it off
  (session 2B, read from the PC). Before every switch and read, the host made one identity request with a
  3 s wait and no retry. One miss ended the run, and the fault path then switched the lamp off. The risk
  to a long capture from the plugs sits at its start and at its end, in five plug calls. It does not grow
  with the planes: the run sends no plug request per plane. The calls to the PC do grow with the planes,
  and were the larger risk: section 11.
- **What changed.** A call to a plug is tried again when the plug does not answer: six tries, 1 s apart,
  each from the identity check, and no try started more than 30 s after the call began. Only a request
  with no answer is tried again. Any answer ends the call: another identity, an error from the plug, a
  protection fault, a switch the plug did not make, a plug that reads "off".
- **The camera never left on.** Today one miss at a run's end left the camera on, with no further try.
  Now a switch-off that still fails because the plug did not answer is owed. The host tries it again
  every 15 s from its idle loop, one try at a time, under the same rules as a cut made at once, until the
  plug answers. It says: "The camera may still be on: its plug did not answer the switch-off; trying again
  every 15 s". A command that powers or claims that device drops the debt (table in section 4). Another
  device's answer no longer ends it (section 13).
- **The survival claim (section 3).** The logs alone support a failed-call rate of at most 3.5 % at 95 %
  (MEASURED bound). "Under one in a thousand captures" (3e-6 to 3.0e-4) is DERIVED from a model whose
  one-step memory carries it. Gaps over 20 s are not excluded by the logs. The true rate will be learned
  on the rig.
- **The cost (MEASURED by the review, DERIVED with the deadline; section 5).** A silent plug ends a call
  after 23 s (base 3 s). The slowest set, a plug that answers slowly and then not at all on every try,
  takes up to 40.9 s (base 11.6 s; 74.9 s without the deadline). So in that contrived case the camera's
  plug is switched about 29 s later than today.

## 2. Stage zero: where the host talks to a plug (ARGUED from the code at 343247a60)

Every `RigPower::set` and `read` first runs `address` (`power.rs`). It sends `Shelly.GetDeviceInfo` to the
configured address with a 3 s wait, then resolves the plug's `.local` name. A name that resolves to the
same address adds no request. The comparison of id, model and generation is the safety check. Every other
request is transport.

| Call | Requests | Where it runs |
| --- | --- | --- |
| read | GetDeviceInfo, Switch.GetStatus | `warm_light`, `switch_camera_off`, start-up |
| set, state already made | GetDeviceInfo, Switch.GetStatus | every switch |
| set, switching | GetDeviceInfo, GetStatus, Switch.Set, GetStatus | every switch |

- **A run's start.** `warm_light` calls set(light on) and read(light): six requests. The worker test
  `plug_requests_are_unchanged_and_groups_carry_the_lamp` pins them for a three-plane capture.
- **Per plane.** None. The lamp record in each group's journal entry reads the cache (`lamp_record`).
- **A run's end, with managed power.** set(light off), then `switch_camera_off`: read(camera), standby,
  set(camera off). Both are tried whatever the other did; that was already so ("Attempt the other
  requested outlet even if the first reports a fault").
- **The fault path.** set(light off) when the exposure is known. Then the command handler's
  `camera_safe` cuts the camera only if the camera itself does not answer. A camera that answers after a
  fault is left as the fault left it (the camera-safe ruling, unchanged).
- **Follow-ups** call `warm_light` again. The power buttons, a clean stop and the start-up read are
  callers too.
- **The status thread** reads both plugs every 4 s. A failure there only reaches the cached reading and
  never ends a run. It shares the operation lock with the worker's calls.
- **`hold.rs` `PlugSwitch`** (outlet holds, the managed-power record) has the same single try. It is hold
  code and was not changed (section 8).

**What a miss did before (ARGUED).**
- At a run's start, the run failed and the fault path switched the lamp off.
- At a run's end, the run failed with "Capture saved; studio power needs attention". A missed read of the
  camera's plug came before standby, and `camera_safe` leaves a camera that answers. So the camera was
  left on, with no further try.

## 3. Stage zero: the misses and the size of the retry

**The miss pattern (MEASURED).** Command, with `<r>` the folder `qf-rigsessions/session2b/results`:
`python -I qf-plugretry/misses.py <r>/lamplog.jsonl <r>/readlog-lamp-off.jsonl misses.json`. A sample
is one `Switch.GetStatus` every 2 s with a 1.5 s wait, sent from the PC, not the Pi. Output:
[`misses.json`](qf-plugretry/misses.json).

| State | Samples | Missed | Runs of 1, 2, 3 samples | Longest |
| --- | --- | --- | --- | --- |
| Lit, about 199 W | 811 | 72 (8.9 %) | 50, 8, 2 | 6.1 s |
| Lit, about 17 W | 104 | 7 (6.7 %) | 7, 0, 0 | 2.7 s |
| Off | 237 | 11 (4.6 %) | 6, 1, 1 | 6.1 s |

- Every miss was a timeout at about 1.5 s, on the connect or the read. None was a refusal.
- P(miss 2 s after a miss) was 0.17 lit and 0.27 off. At 4 to 16 s after a miss it was 0.04 to 0.14,
  about the base rate. So the bursts are short and the plug forgets quickly.
- The answer tail is heavy: 113 of 811 lit answers took over 1 s, the slowest 2.9 s. So the 1.5 s figures
  overstate what the host sees with its 3 s wait. They are used here as an upper bound.
- The reads went from the PC over its own network path. The Pi's path to the plugs (its radio, its
  distance) may miss more or less often. Not measured.

**What the logs alone support (from the review).**
- Sliding the six-try pattern over the logs (MEASURED by the review): 0 failed windows in 905 starts lit
  and 227 off.
- The windows overlap; a six-try window is about 22 s, so the logs hold about 84 independent windows lit
  and 22 off. With none failed, the 95 % upper limit is 3.5 % per call lit and 14 % off (DERIVED by the
  review). Even counting every start as independent it is 0.33 %. The logs cannot show "under one in a
  thousand" per capture of five calls.
- No gap over 6.1 s was seen in 39 minutes. The 95 % upper limit on the rate of longer gaps is 0.077 a
  minute (DERIVED by the review), so gaps over 20 s, which six tries cannot bridge, are not excluded. A
  gap longer than a call fails it: at a run's start the run ends with the lamp switched off; at a run's
  end the switch-off is owed. Safety rests on the owed path, not on the rate.

**The model (DERIVED).** Command:
`python -I qf-plugretry/retry_model.py misses.json retry_model.json 200000`, then again with 1,000,000
calls per cell for the two last schedules (added to the script after the first run, which they do not
change). Output:
[`retry_model.out`](qf-plugretry/retry_model.out), [`retry_model-6.out`](qf-plugretry/retry_model-6.out).

- The plug's state is a two-state Markov chain on 1 s steps. It matches the stationary miss rate p and
  the 2 s continuation q = 0.167 fitted to the runs. Its memory is one step: a miss says nothing about
  the plug 5 s later beyond the base rate. That is what makes six tries nearly independent, and it is the
  assumption the small figures below rest on. A plug with longer outages (a Wi-Fi reconnection, a
  reboot) breaks it.
- A missed request costs the 3 s wait; an answered one 0.15 s (the median).
- Two variants bracket how requests sent 0.15 s apart share fate. "Shared": requests in the same second
  share the plug's state (optimistic). "Fresh": each request draws anew (pessimistic).
- A capture is five calls. The lamp's plug is taken at the lit rate for every lamp call (pessimistic for
  the switch-on). The camera's plug is taken at 2 of 39 (session 2B).

| Schedule | Failed captures, shared | Failed captures, fresh |
| --- | --- | --- |
| Today, one try | 0.37 | 0.63 |
| 3 tries, waits 1 s, 2 s | 0.0042 | 0.038 |
| 4 tries, waits 1 s, 2 s, 2 s | 0.00039 | 0.0063 |
| 5 tries, 1 s apart | 5e-5 | 0.0015 |
| **6 tries, 1 s apart (built)** | **3e-6** | **3.0e-4** |

- A check against the field (ARGUED): session 2 faulted about five times in about 20 runs. The model
  gives 17 % to 30 % for a run's two start calls. The field sits inside that range.
- Five tries miss the line in the pessimistic variant, so six were built. Longer waits do not help much
  under the model: a miss costs 3 s already, and the plug has nearly forgotten a miss by the next try.
- **The claim, as it stands.** Under the model, fewer than one capture in a thousand fails for transport
  reasons. The logs support only "at most 3.5 % of calls". The rig will tell: the host now writes each
  failed try to its standard error ("Light plug did not answer (try 2 of 6)"), so the rate of tries and of
  calls that ran out can be counted from the Pi's journal.

## 4. The change

Files: `crates/strehl-capture/src/power.rs`, `worker.rs`, `power-fixture.rs`, two new test files,
`power-retry-tests.rs` and `worker-plugretry-tests.rs`, and the review's tests, `review-worker-tests.rs`
(copied in; rustfmt changed only its line wrapping and the order of two imports). No new setting.

**In `power.rs`.**
- `Retry::CALL`: six tries, 1 s apart, no try started 30 s or more after the call began, for every `set`
  and `read`. `Retry::ONCE`: one try, for the status thread and every owed attempt.
- **The deadline** (from the review's suggestion). Before a further try, the call checks that the time
  so far plus the wait is under 30 s. A plug that never answers needs 23 s for six tries (29 s with a 1 s
  lookup), so the deadline changes nothing there. It cuts only tries longer than about 5 s: slow answers,
  or a `.local` name that gives a second silent address.
- `tries` runs the whole call again from `address` on each try. So every try checks the identity first.
  A set reads the state before it switches, so a second `Switch.Set` is sent only after a read shows the
  first was not made. A set made on an earlier try whose read-back was lost still counts as this
  controller's: the light's warm-up runs from it.
- `unanswered` decides what is tried again: a reqwest timeout, connect, request or body error, HTTP 502 to
  504, an input or output error, or a `.local` name with no address. Nothing else.
- `address` keeps why it failed. An identity mismatch outranks a request with no answer, so a wrong
  device ends the call on its try. An address outside the capture LAN from the `.local` lookup is no
  longer a candidate.
- **No address cache (ARGUED).** Caching the verified address for a run would cut two requests at a
  run's start. It would also stretch the gap between the identity check and the switch from milliseconds
  to hours. A miss is exactly the sign that the plug may have rejoined the network at another address.
  So the identity is checked on every try, as before.
- **A plug that ran out of tries** gets one try per call until a request to it is answered. The status
  thread's answered read clears the mark. A failed status read never sets it. This keeps the fault path
  that follows a failed call from waiting out the tries again.
- **The lock.** Each try holds the operation lock; the waits between tries hold nothing. The reading and
  its publication stay under one lock, as before.
- **Words.** A try that failed: "Light plug did not answer (try 2 of 6); trying again in 1 s: ...", on the
  host's standard error. A call that ran out: "Light plug did not answer: 6 tries over 23 s: Could not
  verify the configured Light Shelly on the LAN: ...". The same text goes into the run's error and the
  host state's `power.error`, as before.

**In `worker.rs`: the owed switch-off.**
- **When it is owed.** A switch-off that failed because the plug did not answer, after its tries: at a
  run's end, in the fault path, in `camera_safe` and from a power button. An answer that refused (a
  camera whose standby is not confirmed) owes nothing and is reported as before. Another identity did too
  until section 13; now it owes.
- **Each attempt is one try of each plug call** (`Retry::ONCE`), from the worker's idle loop, every 15 s
  (`OWED_OFF_EVERY`). Every try checks the plug's identity.
- **The camera's attempt** reads its plug first:
  - The plug reads off: the debt is settled. Nothing is switched, the host is no longer answerable for
    the camera, and a camera still connected is let go (it has no power; the words are the existing
    "The camera's plug reads off, so Strehl let go of the camera").
  - A camera still connected: the power button's rule (`shut_down_camera`). Standby, confirmed by the
    camera leaving USB, then the cut; the cut without standby only for a camera that does not answer.
  - A camera let go because it did not answer (`camera_safe`, "could not switch its power off"): its plug
    is cut, as `camera_safe` would have done.
  - Any other camera (put in standby before the cut failed): cut only with its standby confirmed, as at a
    run's end (`switch_camera_off`: standby within 90 s, or kept since section 12, and no camera on USB).
- **The light's attempt** switches its plug off; a plug that reads off already settles it.
- **After an attempt.** Made or settled: the debt ends and its words go. The plug did not answer: owed
  again. The plug answered and refused: the debt ends, and `power.error` says why ("The camera was not
  switched off: Connect the camera first so Strehl can confirm standby before cutting power").
- **Words**, in `power.error`: "The camera may still be on: its plug did not answer the switch-off; trying
  again every 15 s (...)", and the same for the studio light. "May": the plug may have switched and only
  its reply been lost. When it is made: "The camera's plug answered: the camera is off"; settled by an
  "off" reading: "The camera's plug reads off: the camera is off".
- **It never fires under a run (ARGUED from the code, and tested).** It is tried only from the idle loop,
  and a run is a command carried out on the same thread.
- **A clean stop** tries an owed light switch-off once more (one try), then puts the engaged camera in
  standby and cuts it whatever the light did (finding F1). If either fails, the managed-power record is
  left for the watchdog, as before, and the words name both.

**Which command drops which debt (finding F4).** Only a command that powers or claims a device drops a
switch-off owed to it. Tested row by row
(`each_command_drops_only_the_debts_of_what_it_powers_or_claims`), and the wiring with a focus move.

| Command | Light's debt | Camera's debt |
| --- | --- | --- |
| A capture, a scheduled run, a follow-up | dropped when the run switches the light (section 13) | dropped when the run switches its plug, or at the first exposure (section 13) |
| Managed power switched off | dropped | dropped |
| The light's power button, on or off | dropped | kept |
| The camera's power button, on or off | kept | dropped |
| Connect, reconnect, disconnect | kept | dropped |
| Move, inspect, magnify, pixel shift, exposure, aperture, pixel-shift interval, scan | kept | dropped with a camera connected; kept with none (the command fails) |
| Managed power switched on, read the mark, camera properties, error correction, metadata export | kept | kept |
| A clean stop | tried and settled by the stop itself | tried and settled by the stop itself |

**A restart of the host.**
- **With the camera's cut owed (tested by the review).** A failed cut leaves the managed-power record
  engaged (`set_engaged(false)` runs only after a cut that worked). So the next start's sweep cuts the
  camera, and the light with it. If that fails, the start keeps it as its power debt and retries every
  24 s (`hold.rs` `pay_power_debt`). The review's
  `review_a_restart_with_an_owed_camera_cut_cuts_the_camera` passes on both versions.
- **With only the light's switch-off owed: left open (the review's test still fails).** The camera was
  cut, so the record says "not engaged", and a start's sweep removes such a record and switches nothing.
  The lamp stays on. The base has the same gap (it has no retry at all). Keeping the debt across a
  restart is not small and safe here:
  - The record has one engaged flag, and its undo switches both plugs. Marking it engaged for the light
    would make a restart cut a camera this host had deliberately left alone, for example one switched
    on by hand, against the ruling that set the flag.
  - Doing it properly needs a light-only mark in the record, read by the start's sweep and by the
    watchdog helper: a change of the record's format in `hold.rs`, with a tolerant loader (rule 56).
    That is hold code, outside this lane.
  - The watchdog's own passes undo the record whatever the flag (`hold.rs`, `sweep_impl`), so a host
    that dies and stays down for the watchdog's pass has the light switched off. Which comes first on
    the Pi after a crash, the restart's sweep or the watchdog's pass, is not verified.
  - The review's test cannot pass as written whatever the code does: its `die` copies `camera_engaged`
    into the record, and the test asserts `camera_engaged` false just before. A test of a fix would have
    to copy the flag the worker itself writes.

## 5. Bounds

**Per call, at the host's 3 s wait.** The middle column and the base's 11.62 s are the review's
measurements (MEASURED by the review on its stand-in at host timings); the other base figures are one try
of the same pattern (DERIVED). The deadline column is DERIVED from the review's figures: each try's length
is (time - 5 s of waits) / 6, and a try starts only while the time so far plus the 1 s wait is under 30 s.

| Case | Base | Six tries, no deadline | Six tries, 30 s deadline (built) |
| --- | --- | --- | --- |
| A silent plug | about 3 s | 23.04 s | 23.04 s (6 tries) |
| A silent plug, 1 s name lookup | about 4 s | 29.11 s | 29.11 s (6 tries; the last starts at 25 s) |
| A silent plug whose name gives a second silent address | about 6 s | 41.15 s | about 34 s (5 tries) |
| The slowest read (a slow answer, then none, each try) | about 5.8 s | 40.00 s | about 33 s (5 tries) |
| The slowest set (three slow answers, then none, each try) | 11.62 s | 74.91 s | 36.87 s (3 tries; MEASURED by the review) |
| The longest: a slow set whose last try starts just under 30 s | 11.62 s | | **40.9 s** (4 tries; MEASURED by the review) |

- **The general bound (DERIVED).** A try that fails before 29 s is followed by one more, which starts before
  30 s and runs whole. So a call lasts at most 30 s plus one try: 30 + 11.8 s. An earlier version of this
  record gave about 37 s, which was wrong. One try is at most four requests of 3 s each, plus the lookup, plus 3 s for each
  further silent address the name gives.
- **On the fixture (MEASURED).** The slowest-set pattern at the fixture's timings (1 s wait, 0.1 s between
  tries, 10 s deadline): 3 tries over 10.54 s, where six tries would take about 21 s
  (`no_try_starts_after_the_calls_deadline`).
- **The camera's cut against today.** The same call to the camera's plug can take longer, by:
  - the set alone: about 29 s in the slowest pattern (40.9 s against 11.6 s). Without the deadline
    it was about 63 s (74.9 s against 11.6 s; the first version's record said 20 s, which was wrong);
  - a silent plug: 20 s (23 s against 3 s), plus 5 lookups.
- **The run's end** makes three calls in turn: the light's switch-off, the camera's read, the camera's
  cut. When the light's plug is silent, the camera's standby and cut come about 20 s (plus 5 lookups)
  later than today. In the contrived case where all three calls meet the slowest pattern, the cut comes
  up to about 41 + 36 + 41 = 118 s after the run's end, against about 29 s in the base (DERIVED).
- **A command behind an owed attempt.** Each attempt makes one try of each call and stops at the first
  request with no answer. On the fixture the review's test measured 0.76 s (fedf2683e: 6.32 s, a whole
  call). At the host's timings that is one 3 s wait plus the lookup, plus 3 s for each further silent
  address (DERIVED). A plug that answers some requests slowly before falling silent adds those answers'
  time, up to about 12 s per call in the slowest pattern.
- **A clean stop** waits up to 90 s for the worker. It makes one try at an owed light, then two calls to
  the camera (read, then cut): at most 46 s plus lookups for a silent plug, about 77 s in the slowest
  pattern, plus 3 s for the light. The service's stop timeout is 240 s
  (`tools/sony-control/provision-pi.py`).
- **The start-up read** of the camera's plug (`keep_managed_power`) can take 23 s plus lookups when that
  plug is gone. Before, it took 3 s plus one lookup.
- **The status reads.** A status read waits at most for the try in progress, never for the whole call. A
  try is at most 12 s for a slow plug, plus the lookup and 3 s per other resolved address; for a silent
  plug it is 3 s plus the lookup. Before the change a call was one try, so the longest stall of a status
  read is unchanged. The phone page and the desktop read the cache and never wait for a plug.
- **A status read cannot make a run's call fail.** It makes one try. Its failure only reaches the cached
  reading and never sets the "ran out of tries" mark. A run's call waits for it for at most one of its
  tries.

## 6. Tests (MEASURED)

**The stand-ins.** They are on a loopback server (`power-fixture.rs`), reached through a proxy, so no
request can leave the machine. The `.local` lookup is replaced by one that resolves nothing. A script
decides each request's fate:
- lost before the plug acts;
- reply lost after it acts;
- slow by a given time;
- another device at the address;
- a switch answered and not made.

The tests' tries are six, 100 ms apart, with a 1 s client wait and a 10 s deadline (the host's: 1 s,
3 s and 30 s). One test uses the host's own tries against a closed port.

**The review's tests**, copied from the review into `review-worker-tests.rs` (formatting only). Command:
`cargo test --locked --jobs 6 -p strehl-capture --lib -- --test-threads 6 review_`. Output:
[`review-tests.txt`](qf-plugretry/review-tests.txt).

| Review test | fedf2683e | This version |
| --- | --- | --- |
| `review_a_clean_stop_cuts_the_camera_even_when_the_owed_light_fails` (F1) | FAILED | ok |
| `review_an_owed_cut_never_cuts_a_camera_whose_standby_is_unconfirmed` (F2) | FAILED | ok |
| `review_an_owed_cut_whose_plug_reads_off_is_settled` (F3) | FAILED | ok |
| `review_a_focus_move_does_not_drop_an_owed_light_off` (F4) | FAILED | ok |
| `review_a_command_can_wait_a_whole_call_behind_an_owed_try` | FAILED (6.32 s) | ok (0.76 s) |
| `review_a_restart_with_an_owed_camera_cut_cuts_the_camera` | ok | ok |
| `review_a_restart_with_an_owed_light_off_switches_the_light_off` | FAILED | FAILED, left open (section 4) |

**The lane's tests.** Command: `cargo test --locked --jobs 6 -p strehl-capture -- --test-threads 6`.
Results in section 7; the lines of the new tests are in [`head-tests.txt`](qf-plugretry/head-tests.txt).

| Test | What it shows |
| --- | --- |
| `a_plug_that_drops_a_fraction_of_requests_never_fails_a_call` | 25 % of requests lost, before or after the plug acts (about three times the lit rate): 30 calls, none fails, the plug ends in the state asked |
| `a_plug_that_drops_requests_in_bursts_never_fails_a_call` | Everything lost for 2.5 s of every 5 s: no call fails |
| `a_dead_plug_ends_the_call_inside_the_bound_and_then_gets_one_try` | The host's own tries against a closed port: the call ends after 5 s of waits and inside its bound, with "6 tries"; the next call is one try; the other plug keeps its own tries |
| `a_silent_plug_ends_the_call_inside_the_bound` | Every request lost: six identity requests, no switch, inside the bound |
| `a_wrong_identity_is_refused_at_once_and_never_switched` | Another device: one request, refused, never switched; after a miss, refused on the second try with no third |
| `a_slow_plug_is_answered_once_and_a_slower_one_is_a_miss` | 600 ms answers: the four requests of a call with no miss. 1.5 s answers: six tries, inside the bound |
| `no_try_starts_after_the_calls_deadline` | Three slow answers and a lost switch on every try: three tries, inside the deadline plus one try |
| `an_answer_is_final_whatever_it_says` | "Off" is read once with no retry; a switch answered and not made fails at once |
| `a_lost_reply_and_a_lost_readback_send_the_switch_once` | Reply and read-back lost: the next try finds the state made and sends no second switch; the light counts as switched on. A switch lost before the plug is sent again after the read |
| `status_reads_are_not_held_for_a_call_and_cannot_fail_one` | A status read during a silent plug's call returns within one try; a failed status read does not shorten the next call |
| `the_tries_are_six_a_second_apart` | `Retry::CALL` is 6 tries, 1 s apart, 30 s deadline; the bound for a silent plug is 23 s |
| `the_runs_end_tries_both_plugs_whatever_the_other_did` | Light's plug silent at the end: the camera is still put in standby and cut, and the light is owed and switched off when the plug returns. Camera's plug silent: the light is still switched off, and the camera is owed, then put in standby and cut when its plug returns |
| `the_fault_path_tries_both_plugs_whatever_the_other_did` | The camera falls silent at a focus move. Light's plug silent: the camera is still cut. Camera's plug silent: the light is still switched off, and the camera's cut is owed and made later |
| `an_owed_switch_off_is_dropped_by_a_new_run_and_never_fires_in_one` | An owed light switch-off, then a run starts: it is dropped, and no switch-off reaches the light during or after the run |
| `an_owed_cut_never_switches_another_device` | Another device at the camera plug's address while a cut is owed: tried, never switched; the answer ends the debt and the words name the mismatch |
| `a_clean_stop_tries_an_owed_light_off_and_leaves_the_record_if_it_fails` | The light's plug silent: one request to it, then the engaged camera is cut anyway; the words name both and leave the record |
| `an_owed_cut_whose_plug_reads_off_is_settled_and_its_words_go` | The plug switched off elsewhere: nothing switched, the debt and its words go, the camera is let go and no longer engaged |
| `each_command_drops_only_the_debts_of_what_it_powers_or_claims` | Every row of the table in section 4, with and without a camera connected |
| `a_move_drops_the_cameras_debt_and_keeps_the_lights` | Both owed; a focus move with the camera connected drops the camera's debt only; the light's is then made and the camera left on |

- **A rig with no plug, or managed power off,** sends no request, as before. This is covered by the
  existing `without_managed_power_no_plug_is_called_and_only_words_change` and
  `plug_requests_are_unchanged_and_groups_carry_the_lamp`, both passing unchanged. The second also shows
  that a run with no miss sends the same six requests as before.
- **The fault path keeps the light when the exposure is uncertain.** A failed capture owes nothing,
  because that path keeps the light on by design. The fault-path test therefore fails a focus move.

**Failing inputs (MEASURED).** Command: `python -I qf-plugretry/mutants.py <worktree> <out>`. Each mutant
removes one property, runs `cargo test --locked --jobs 6 -p strehl-capture --lib -- --test-threads 6 retry
review_worker_tests` (the power tests, the lane's worker tests and the review's), lists the tests that
fail, and restores the sources. The hashes before and after match. Output:
[`mutants.txt`](qf-plugretry/mutants.txt). The review's light-restart test fails on every tree and is
left out of the lists below.

| Mutant | Property removed | Tests that fail (all compiled) |
| --- | --- | --- |
| `single-try` | Six tries (the old code's one try per call) | 10 of the 11 power tests, among them the dropping and the burst stand-ins |
| `no-owed-pay` | The idle loop's owed attempts | 5 lane worker tests that wait for an owed switch-off; review F3 and F4 |
| `no-deadline` | The 30 s deadline | `no_try_starts_after_the_calls_deadline` |
| `clean-stop-early` | F1: the camera tried whatever the light did | `a_clean_stop_tries_an_owed_light_off_...`; review F1 |
| `re-owe-any` | F2/F3: owed again only while the plug does not answer | `an_owed_cut_never_switches_another_device` |
| `no-settle` | F3: a plug that reads off settles the cut | `an_owed_cut_whose_plug_reads_off_is_settled_and_its_words_go` |
| `move-drops-light` | F4: a camera command keeps the light's debt | the table test, the move test; review F4 |
| `owed-full-call` | One try per owed attempt | review `review_a_command_can_wait_a_whole_call_behind_an_owed_try` |

- **Review F2 under the mutants.** No single mutant makes the review's F2 test fail. It has two guards: an
  owed cut with the camera gone needs its standby confirmed (`switch_camera_off`), and an answered refusal
  ends the debt. `re-owe-any` removes the second; the first still refuses the cut. The F2 test failed on
  fedf2683e, which had neither.
- **`no-settle`** leaves the review's F3 test passing: without the first read, the plug's "already off"
  answer ends the debt as a refusal. Only the lane's test, which also asks that the words go and the
  camera be let go, catches it.

## 7. Checks against the base

| Check | Base 343247a60 | fedf2683e | This version |
| --- | --- | --- | --- |
| `cargo test --locked --jobs 6 -p strehl-capture -- --test-threads 6` | 309 passed, exit 0 | 324 passed, exit 0 | 334 passed, 1 failed, exit 101 |
| `cargo clippy --locked --jobs 6 -p strehl-capture --all-targets --no-deps -- -D warnings` | exit 0 | exit 0 | exit 0 |
| `cargo fmt -p strehl-capture -- --check` | exit 0 | exit 0 | exit 0 |

- The one failure is the review's `review_a_restart_with_an_owed_light_off_switches_the_light_off`, left
  failing as the review asked for a test that cannot be met here (section 4). It fails on the base's
  behaviour too. Every other test passes.
- The base's clippy and fmt were run on the base's own `power.rs`, put back for the run and restored
  after it. Each run showed "Compiling strehl-capture" (tests) or "Checking strehl-capture" (clippy).

## 8. Open points, untouched

- **The light's switch-off owed across a restart** (section 4): needs a light-only mark in the
  managed-power record, in hold code.
- **`power.error` on the screens.** The desktop never shows it; the phone page shows it as small text.
  The desktop part is assigned to another lane by the root.
- **The worker's panic path.** A panic in the worker thread ends the owed switch-offs with it, and
  nothing tries them again until a restart; the record, if engaged, is left for the watchdog. Not
  examined further.
- **`hold.rs` `PlugSwitch`** (outlet holds, the start-up sweep and the watchdog's power-off) makes one try
  per request, as the host's calls did before. The start's power debt is retried every 24 s, so a cut
  owed across a restart is retried. A single miss in an outlet hold's switch is not.
- **A standby older than 90 s.** An owed cut after the camera's standby needs that standby confirmed
  within 90 s, as every cut does. A camera's plug silent for longer is not cut by the host: the debt ends
  with "Connect the camera first", and the engaged record leaves the cut to the watchdog or the next
  start. Closed by section 12.
- **The 3 s wait.** The answer tail is heavy: 113 of 811 lit answers took over 1 s, the slowest 2.9 s.
  Whether 3 s is the right wait is open. A longer wait would turn some misses into slow answers; a
  shorter one would make each try cheaper.
- The `.local` lookup time on the Pi is not measured. It enters every bound above once per try.
- The fault path keeps the lamp on when the exposure is uncertain (a failed capture). Since section 11 it
  goes off after the plan's capture timeout.
- A camera that answers after a fault is left on and connected, as the camera-safe ruling has it. It is
  not owed a cut. Changed by section 12.

## 9. What a deployment to the Pi needs

- A build of the host for the Pi from this branch, by the root's written procedure. There is no change of
  settings, files or protocol, and no new setting. The desktop needs nothing: the words arrive in the
  existing `power.error` field.
- On the rig, a check that a plug's gap of a few seconds no longer ends a run, and that a switch-off owed
  after a longer gap is made when the plug returns. Both need the plugs and wait for the root. The Pi's
  journal then gives the true rate of failed tries and calls (section 3).

## 10. What was not verified

- Nothing ran on the Pi or against a real plug. The miss figures are session 2B's 1.5 s reads from the
  PC, not the host's 3 s requests from the Pi.
- The model's figures rest on a two-state chain with one step of memory, fitted to 75 runs of misses.
  Gaps longer than 6.1 s are not in the data; gaps over 20 s are not excluded.
- The deadline column of section 5 is derived from the review's per-try lengths, not measured at host
  timings; the fixture measures the same pattern at its own timings.
- Which comes first after a crash on the Pi, the restart's sweep or the watchdog's pass.

## 11. The calls to the PC during a run (qf-pcread, 2026-12-21)

New commits on 2cb552a1a. The plan for the whole-depth close-up found that one unanswered free-space
reading ends a run; its review found that the wait for the last checks has no limit. Tests on loopback
stand-ins only: this crate's own receiver on a local port, the real transfer queue, a simulated camera and
the two stand-in plugs.

### What a long capture risks (corrected)

- **Plugs:** five calls, at the start and the end (sections 1 to 5).
- **The free-space reading:** about 374 in the planned 187 planes (DERIVED by the plan's review from the pace
  of an earlier capture; the plan said up to 561). None failed in 4,645 replayed readings, which allows at
  most 0.21 failed runs of that length at 95 %, not 3 in 10.
- **The registration before every RAW, and the journal after every group.** Each gave up after about 10 s.
  So the RAW's own 180 s was reached only by a RAW already on its way, and an absence of the PC over about
  12 s ended a run. This hole was not in the plan's statement.
- **Now** a run ends for the PC only when it has been silent for 180 s without a break, when one RAW cannot
  be delivered for 180 s, or when it answers and refuses.

### The calls (VERIFIED by reading, at 2cb552a1a and now)

| Call | How often | Before | Now |
| --- | --- | --- | --- |
| Free space, `/api/runs/{run}` | before a group, last reading 5 s old | 3 s, one try, ends the run | waiting state; waits of 3, 6, 10 s, 2 s apart; 180 s |
| Registration | before every RAW | 10 s of tries, but one request could hang 90 s | waits of 10, 20, 30 s; 180 s |
| RAW upload | every RAW | 180 s of tries, each up to 90 s | the same 180 s; the first three tries 20 s and the length at 8 MB/s each, then 90 s |
| Journal, append then whole file | twice a group, newest only | append once, whole file 10 s | append 10 s, whole file 180 s |
| Free space at Start, status, manifest | once | 3 s one try; the others 10 s | waits of 5, 10, 20 s: at least three tries and 10 s |
| Check of a group, during the run | while owed | 2 s, asked again; off after 60 s | the same, but the PC's absences do not count in the 60 s |
| Check of a group, after the last plane | until all are in | **asked again without end** | 60 s, as for a late check |
| Status for the page | at most every 2 s | 1 s, one try, harmless | unchanged |

- The waiting state ("Waiting for PC receiver") covered the registration, the RAW, the journal and the
  start's calls. The free-space reading and the checks were outside it. The reading is now inside.
- Not the PC: the plugs, and outlet holds (one try each, by their own rule). The desktop and the phone page
  call the host, never the reverse. No time or name lookup is made during a run but a plug's `.local` name.

### What the host does now

- **One clock.** Every call shares the PC's absence: it starts when the first unanswered request was sent and
  ends at any answer. Calls that wait in turn do not add up.
- **A refusal acts at once.** "Not enough space" and any 4xx end the run as before. A refused journal has the
  10 s it had.
- **Stop works during the wait for the reading.** What is already taken is then still saved, so Stop ends the
  run when the PC returns or the 180 s are over.
- **A repeat is safe when only the answer was lost.** The receiver returns the run it has registered, answers
  a RAW it has with its receipt after checking the file, and refuses a journal shorter than its own. All
  three are tested with a stand-in that acts and drops the reply.
- **A group is never split.** The camera takes a group's four exposures on one command, and the RAWs go to the
  host's memory first. A pause of 10, 60 or 180 s inside a group delays delivery only. The next group waits.
  So no gate refuses a group for it and nothing is retaken. The journal has a `pc_absence` event with its
  length before the next group. What does grow is the time between two planes, with the lens in place and the
  lamp on (ARGUED: slow drift, as in any pause).
- **Memory.** At most 8 RAWs are held, so at most one more group begins before the silence is noticed. The
  queue reserves 160 MiB for each member of a group before it starts. 8 RAWs of 125.7 MB are 1.0 GB.
- **The PC gone after the last RAW.** The run ends as a completed capture. Lamp and camera go off as at any
  end. The message names the planes that were not checked and says that the journal's end is kept on the
  host. The next connect or Start sends it.
- **The lamp after a failed exposure.** No commit or record says why the lamp is kept; the reading here is
  that a frame may still be exposing (ARGUED). It now goes off when the plan's capture timeout has passed
  (120 s by default, up to 3,600 s if the plan sets it), the longest the host itself allows a group. The page
  says so. A successful reconnect, a new run or the light's button ends that timer. A plug that does not
  answer then owes the switch-off (section 4).

### Bounds (DERIVED; the PC gone for 60 s and for good in mid-run also MEASURED at the real limits)

| Case | Camera and lamp on, nothing taken |
| --- | --- |
| The PC gone in mid-run | 180 s from the first unanswered request, and at most the last try (5 s) |
| The PC back before that | its absence, and the rest of the try under way (up to 30 s if that request hangs) |
| Answers, but one RAW does not get through | 180 s, and one try of up to 90 s |
| The PC gone during the last checks, every RAW saved | about 250 s: 60 s of checks (2 s more for each plane owed), then 180 s |
| A failed exposure | the lamp: the plan's capture timeout |
| The PC gone at Start | about 40 s; the lamp is not yet on |

After a fault the lamp goes off. **A camera that still answers stays on and connected**, by the camera-safe
ruling. That has no limit in time (open, below).

### Tests (MEASURED)

The files are `worker-pcread-tests.rs` (whole runs), `transfer-repeat-tests.rs` (the calls) and `pc-fixture.rs`
(the stand-ins). The limits are 20 times shorter: 180 s are 9 s. "Old code" is 2cb552a1a with only the
stand-ins added, at its own limits and with groups of 6 s, so that every group meets a reading
([`pcread-old.py`](qf-plugretry/pcread-old.py), [`pcread-old.txt`](qf-plugretry/pcread-old.txt)).

| Whole run, and the input | Now | Old code |
| --- | --- | --- |
| One request in four lost (none more than twice running), half after the PC acted | complete, all files right | did not start |
| Three readings lost before one group | complete | fault |
| The reading alone never answered | fault at 180 s, lamp off, RAWs saved | fault after 3 s |
| Silent 20 s in every 50 | complete | fault |
| Silent 5 s, from inside a group | complete, the group goes on | fault |
| Silent 60 s, from inside a group | complete; the next group waits; page and journal say so | fault |
| Silent for good, from inside a group | fault at 180 s, lamp off, 1 to 8 RAWs held; Reconnect saves them | fault after 8 s |
| Every answer 8 s late | complete | fault |
| The PC says 1,000 bytes are free | fault at once, one reading | the same (a control) |
| Stop during an absence of 80 s | stopped, nothing more taken, both plugs off | fault before the Stop |
| Silent 90 s with error correction on | complete, error correction still on | fault |
| Silent from the last RAW on | complete, both plugs off, planes 1, 2, 3 named, journal sent at the next connect | **still waiting after 330 s** |

"Did not start" is the old code's Start failing on its own registration, not a later call. Three more whole
runs are of new behaviour, with no old counterpart: the next Start sends a journal left unsent; the lamp kept
for a failed exposure goes off; a reconnect keeps it.

Eight tests of the calls: a registration, a RAW and a journal (whole and append) whose answer was lost; one
RAW sent twice at once; a late older journal; one hung request; calls that share one absence; a start without
the PC.

**At the host's own limits** (`absences_at_the_hosts_real_limits`, ignored by default, about three minutes;
[`pcread-real-limits.txt`](qf-plugretry/pcread-real-limits.txt)): no absence (the control), 5 s, 60 s, and for
good. Passed twice. The last two exposures took 0.14 s with and without an absence.

An earlier run of this test failed: two exposures of one group were 1.31 s apart, where the test allowed
0.6 s. The limit was not simply raised. By reading (VERIFIED), no lock that an exposure takes is held during
a request. The test now asks what matters: the group's last two exposures must end within 3 s of the start of
the silence. The shortest wait for an answer is 3 s, so an exposure that waited for a request would end later.
The variant `held-lock` breaks exactly this and fails. The cause of the 1.31 s was not found: it did not come
back in the two later runs, whose longest gap was 0.09 s. A stall of the test machine's disk is only a guess
(UNVERIFIED).

**With one property taken out** ([`mutants-pcread.py`](qf-plugretry/mutants-pcread.py),
[`mutants-pcread.txt`](qf-plugretry/mutants-pcread.txt)): 15 variants, each fails at least one test, and
the sources were restored byte for byte. `held-lock` ran last, after the change to the test above; the other
14 ran just before it. The tests that pass on every variant are controls of the receiver's side, which this
change did not touch: the repeats of a RAW and of a journal, the late older journal.

| Check | 2cb552a1a | Now |
| --- | --- | --- |
| `cargo test --locked -p strehl-capture` | 334 passed, 1 failed, exit 101 | 357 passed, 1 failed, 1 ignored, exit 101 |
| `cargo clippy ... --all-targets --no-deps -- -D warnings` | exit 0 | exit 0 |
| `cargo fmt ... -- --check` | exit 0 | exit 0 |

The one failure is the same on both: `review_a_restart_with_an_owed_light_off_switches_the_light_off`, left
open on purpose (section 8).

### Open points

- **A camera that answers after a fault stays on without a limit.** The owner's rule is that it is never left
  on. The same timer could put it in standby and cut it, but a RAW still in the host's memory refuses the
  standby today, and Reconnect needs the camera. Not changed here; built in section 12.
- **A lost request for a highlight group's check** gives up that plane's shorter group (one try, as before).
  The run goes on.
- **A PC that answers now and then** has no bound in sum: each absence has its own 180 s, and planes are taken
  in between.
- **Pause** during an absence waits for the RAWs before it says "Paused", as before; now up to 180 s.
- **Outlet holds** switch their plug in one try (section 8).
- Checks are kept in the receiver's memory. A receiver restarted in mid-run loses them, and error correction
  then goes off (from the plan's review; not changed).

### Not verified

- Nothing ran on the Pi, over Wi-Fi, or against the installed receiver.
- A lost request is held open here. A PC without power refuses or drops connections; the host treats both as
  no answer (its connect limit is 5 s), but that case was not run.
- The waits of 10 to 30 s and the RAW's first try are chosen, not measured. At 125.7 MB the RAW's short tries
  are 35 s each: an uncompressed one that gets less than 3.6 MB/s loses all three and needs the 90 s try
  (DERIVED).

## 12. A camera that answers after a fault is switched off (qf-cameraoff, 2026-12-21)

Commit 4138736b1, on b4eecbb42. Until now a camera that still answered after a fault stayed on without a limit. The
ruling of 2026-12-11, that only a camera which does not answer is cut, was the root's, made for a dead host
and a silent camera; it never weighed this case. The owner's own rule is that the camera is never left on,
not idle and not faulted. The change goes to the owner as a question with "yes" as the default. If the
answer is otherwise, the timer comes out before any deployment.

### What the host does now

- **When.** Managed power on, the camera powered or connected by this host, its plug not reading off, and a
  failure standing (or the camera refused the switch-off at a completed run's end). The time is 10 minutes
  from the fault, or the plan's capture timeout if that is longer and the last exposure is uncertain. It is
  set and looked at in one place in the idle loop (`camera_off_due`), so never under a command or a run.
- **What ends it.** Connect, Reconnect, either camera power button, and managed power switched off (not a
  Disconnect: section 14). If a failure stands after such a command, a new time begins. Opening the page, the light's button and
  a refused command do not touch it.
- **Time up.** The camera is asked for its status once.
  1. No answer: its plug is cut, as before.
  2. It answers: standby without waiting for the PC, then the cut. RAWs the PC has not taken stay in the
     Pi's memory with their records on its disk.
  3. After an uncertain exposure the bridge refuses standby in the same session. The session is closed and a
     new one opened; its `configure` accepts the camera only when it is idle with an empty buffer.
  4. It answers and refuses: it gets one more capture timeout and is asked again. If it refuses again, the
     plug is cut without standby, and the words name the unfinished group's frames as lost.
  5. Its plug does not answer: the cut is owed, as in section 4.
  A camera the host has no connection to (a Reconnect that switched it on and then failed) is cut without
  standby, as a clean stop does.
- **The owed cut remembers the standby.** It replaces the 90 s limit for as long as the camera has not been
  seen on USB. The memory ends when the camera is seen on USB, with Connect, Reconnect,
  the camera's on button or a new run's first exposure, and when the cut is made. The camera's **off** button keeps
  it: otherwise a press of "off" would lose the cut that is owed. **Its blind spot:** a camera that is awake
  but off USB, because its cable is out or it is in another USB mode, still counts as in standby and is cut.
  The old rule limited that to 90 s; now there is no limit. Such a camera does no work for the host.
- **"Shut down camera"** on a faulted camera takes the same path at once. It still does not cut a camera that
  answers and refuses standby; the timer then does.
- **Reconnect** first sends the held RAWs to the PC over the old connection. If the PC is still away, the
  connection is kept, so the camera can still go to standby. It switches on a camera the host switched off,
  also with managed power taken off meanwhile, and then returns the lens as Connect does.
- **Words.** The failure is followed by how long the camera stays on, that a reconnect does not fetch frames
  still in the camera, and how many RAWs are kept on the Pi with "do not switch the Pi off". The page adds
  the clock time. Without a plug, or with managed power off, no plug is called and no time runs. The page
  now says so; it did not before.
- New state fields: `failure.reason` (the failure without the words above; after a switch-off it begins
  with the switch-off's own words), `power.camera_off_in_s`, `storage.held_raws`. No
  new setting.

### Tests (MEASURED)

`cargo test --locked --jobs 6 -p strehl-capture --lib -- --test-threads 6 cameraoff_tests`: 16 tests, all
pass; `a_refused_followup_keeps_the_lights_debt` belongs to section 13. The real transfer code, this crate's
receiver, a simulated camera and stand-in plugs, all on loopback; the 10 minutes are 2 s and the capture timeout 5 s. The last test runs the real bridge calls against a
scripted bridge (Windows only). `--lib` is enough for these. The whole suite is run as section 13 says.

| Test | What it shows |
| --- | --- |
| `a_camera_left_on_by_an_absent_pc_goes_off_and_its_raws_are_kept` | PC gone for good: standby and cut at the time, every RAW kept, no further plug call; the later Reconnect switches on, delivers all and returns the lens |
| `after_a_failed_group_the_camera_has_its_capture_timeout` | the capture timeout is the floor; standby from a new session; Reconnect works with managed power taken off |
| `a_camera_that_stays_busy_is_cut_after_one_more_timeout` | one more timeout, then the cut, with the loss named |
| `a_camera_that_is_idle_by_the_second_time_goes_to_standby` | the second time ends in standby, nothing lost |
| `a_reconnect_without_the_pc_does_not_leave_the_camera_on` | from on: connection kept, new time, standby; from off: cut without standby |
| `a_reconnect_or_managed_power_off_ends_the_time` | both end it; the light's button and a move do not; the words without managed power and without a plug |
| `the_button_shuts_a_faulted_camera_down` | at once, RAWs kept; a busy camera is not cut by the button, but at the time |
| `a_camera_that_falls_silent_meanwhile_is_cut` | cut without standby, no loss claimed |
| `a_silent_cut_after_a_failed_group_names_the_loss` | the same after a failed group |
| `an_owed_cut_remembers_the_standby` | a plug silent past 90 s (the clock set back) is cut when it answers; not after the camera was seen on USB, which then gets a new time |
| `a_cut_without_standby_is_owed_too` | the plug silent at the second time: cut when it answers |
| `a_camera_that_refuses_the_runs_own_switch_off_is_not_left_on` | a completed run; and a new run of 20 planes, longer than the time, is not cut into |
| `without_managed_power_no_plug_is_asked` | no plug call, no time |
| `the_state_says_when_the_camera_goes_off_and_what_is_held` | the state the page and the desktop get |
| `the_bridge_is_opened_anew_for_a_standby_after_a_failed_group` | the bridge's commands in order, refused while busy and then taken |

Each property taken out in turn makes at least one test fail; the variants and the checks against b4eecbb42
are in section 13.

### Checks to add to the rig preflight

1. **PC gone.** Stop the test receiver in mid-stack, leave the fault alone until the time is up. Expect:
   standby, plug off, the RAWs still on the Pi. Start the receiver, Reconnect. Expect: camera on, every RAW on
   the PC, the lens back where it stood.
2. **A fault inside a group.** Break a four-shot group, leave it until the time is up. Expect: standby from a
   new session, or the second time and the cut with the loss named. Then Reconnect.
3. **Does the body report busy during a single exposure?** Read `0xd23c` and `0xd215` during a long
   single-shot exposure. If either is not 0 throughout, the new session's idle check guards it too. Until
   then only the capture timeout does.

### Open points

- **A healthy camera left connected** without a failure has no time limit. The owner's rule covers it ("not
  idle"); this change does not.
- **A camera that wakes by itself while its cut is owed.** An earlier text here had this wrong. After a
  completed run a failure does stand ("Capture saved; studio power needs attention"), so the time begins
  again. The case without a failure was "Shut down camera" on a healthy camera, and a disconnect that gave
  the cut up. Both left the camera on; both are fixed in section 14.
- **The single exposure** (check 3 above) is guarded by the capture timeout alone.
- If the new session cannot be opened at all, the camera counts as one that does not answer and is cut.
- The camera's settings are not restored after an uncertain group; the new session restores only what it
  finds. Reconnect configures the camera again.
- The desktop's glance line puts `failure.message` in the middle of a sentence. It should use
  `failure.reason`; the desktop is not part of this lane.
- The switch-off holds the worker while it runs: a new bridge session is up to 160 s at the bridge's own
  limits (50 + 35 + 20 + 55 s), plus the plug's calls. A command waits behind it, and a clean stop's 90 s
  wait can run out; the engaged record then leaves the cut to the watchdog (DERIVED).
- With the PC away, Reconnect tries the start's limit before it answers, now with the old connection open.

### Not verified

- Nothing ran on the Pi, with a real camera, plug or bridge. That the bridge accepts a new session and a
  standby after a broken group is read from its code, not seen.
- A clean stop during the time takes its own path, unchanged. The third review measured it (section 14): with
  the PC away, or after an unfinished group, it does not switch the camera off itself.

## 13. The delta review's findings, and the phone page (2026-12-21)

The review of 2cb552a1a found three new faults and gave a failing test for each. Its second set of tests is
in the crate unchanged but for formatting: `review2-worker-tests.rs` and `review2-power-tests.rs` (the
latter holds the first set's power tests too).

- **N1, a confirmed standby lapsed after 90 s.** Closed by section 12: the standby is kept with the debt, and
  the cut is made at any age while the camera is off USB. The camera seen on USB, or a connect, ends it.
- **N2, another device at the plug's address ended the debt.** The other device is still never switched, and
  a call still ends at its answer. The debt now stands. Each later attempt asks the configured address and
  then the `.local` name. The words: "The camera may still be on: another device answers at its plug's
  address and is not switched; looking for the plug again every 15 s".
- **N3, a run dropped the debts with its command.** A run, a scheduled run and a follow-up now drop the
  light's debt when they switch the light, and the camera's when they switch its plug. The first exposure
  also drops the camera's: from then on the camera is in use, as with a focus move. A run refused earlier
  leaves both, and they are paid.
- **Disconnect** while a cut is owed says "Disconnected · the camera is left on", and why. Since section 14
  the camera then goes off when its time is up.
- **The deadline's bound** is corrected in section 5 to 40.9 s. The review measured it. The rule itself is
  unchanged. The review's `review_timing_deadline_maximiser` is in the suite and fails above 45 s.
- **R1 stays open.** A light's debt is not kept across a restart. It needs a light mark in the managed-power
  record. Its test is marked ignored with that reason; `cargo test -- --ignored` shows it.
- Two of the lane's own tests asserted the old behaviour and were changed: the other device's answer no longer
  ends the debt, and the runs' rows of the drop table.

### Before and after (MEASURED)

Before: b4eecbb42 with the review's files added, in a copy with its own target folder. After: this version.

| Review test | b4eecbb42 | This version |
| --- | --- | --- |
| `review2_a_camera_in_confirmed_standby_is_cut_after_a_long_silence` (N1) | FAILED | ok |
| `review2_a_wrong_identity_while_the_plug_is_away_does_not_end_the_debt` (N2) | FAILED | ok |
| `review2_a_run_that_fails_before_the_plugs_keeps_the_light_debt` (N3) | FAILED | ok |
| `review2_disconnect_drops_an_owed_cut` | ok | ok |
| `review_a_clean_stop_cuts_the_camera_even_when_the_owed_light_fails` | ok | ok |
| `review_a_command_can_wait_a_whole_call_behind_an_owed_try` | ok | ok |
| `review_a_restart_with_an_owed_camera_cut_cuts_the_camera` | ok | ok |
| `review_a_focus_move_does_not_drop_an_owed_light_off` | ok | ok |
| `review_an_owed_cut_whose_plug_reads_off_is_settled` | ok | ok |
| `review_an_owed_cut_never_cuts_a_camera_whose_standby_is_unconfirmed` | ok | ok |
| `review_a_restart_with_an_owed_light_off_switches_the_light_off` (R1) | FAILED | ignored |
| The 13 tests of `review2-power-tests.rs` | ok | ok |

N2 and N3 were also seen failing on 4138736b1, the commit before their fix; N1 passed there. New tests of the
lane: `a_refused_scheduled_run_keeps_the_lights_debt`, `a_refused_followup_keeps_the_lights_debt`,
`a_refused_run_keeps_the_cameras_owed_cut`,
`a_disconnect_that_drops_an_owed_cut_says_the_camera_is_left_on`.

### The variants (MEASURED)

[`mutants-cameraoff.py`](qf-plugretry/mutants-cameraoff.py) takes out one property of sections 12 and 13 at a
time and runs the tests of both and the review's second worker set. Output:
[`mutants-cameraoff.txt`](qf-plugretry/mutants-cameraoff.txt).

| Variant | Tests that fail |
| --- | --- |
| `no-timer` | 13, among them `a_camera_left_on_by_an_absent_pc_goes_off_and_its_raws_are_kept` |
| `waits-for-pc` | 4, among them `a_camera_left_on_by_an_absent_pc_goes_off_and_its_raws_are_kept` |
| `old-session` | `a_camera_that_is_idle_by_the_second_time_goes_to_standby`, `after_a_failed_group_the_camera_has_its_capture_timeout`, `the_bridge_is_opened_anew_for_a_standby_after_a_failed_group` |
| `no-floor` | `after_a_failed_group_the_camera_has_its_capture_timeout` |
| `no-second-time` | 4, among them `a_camera_that_is_idle_by_the_second_time_goes_to_standby` |
| `never-cut` | 4, among them `a_camera_that_refuses_the_runs_own_switch_off_is_not_left_on` |
| `ninety-seconds` | `an_owed_cut_remembers_the_standby`, `review2_a_camera_in_confirmed_standby_is_cut_after_a_long_silence` |
| `memory-for-ever` | `an_owed_cut_remembers_the_standby` |
| `let-go-first` | `a_reconnect_without_the_pc_does_not_leave_the_camera_on` |
| `time-goes-on` | `a_reconnect_without_the_pc_does_not_leave_the_camera_on` |
| `no-lens` | `a_camera_left_on_by_an_absent_pc_goes_off_and_its_raws_are_kept` |
| `button-refused` | 6, among them `a_camera_left_on_by_an_absent_pc_goes_off_and_its_raws_are_kept` |
| `refused-end` | `a_camera_that_refuses_the_runs_own_switch_off_is_not_left_on` |
| `unmanaged` | `a_reconnect_or_managed_power_off_ends_the_time`, `without_managed_power_no_plug_is_asked` |
| `cut-forgotten` | `a_cut_without_standby_is_owed_too` |
| `stays-off` | `after_a_failed_group_the_camera_has_its_capture_timeout` |
| `loss-unsaid` | `a_silent_cut_after_a_failed_group_names_the_loss` |
| `other-ends` | `an_owed_cut_never_switches_another_device`, `review2_a_wrong_identity_while_the_plug_is_away_does_not_end_the_debt` |
| `run-drops` | 5, among them `a_refused_followup_keeps_the_lights_debt` |
| `run-never-drops` | `an_owed_switch_off_is_dropped_by_a_new_run_and_never_fires_in_one` |
| `quiet-disconnect` | `a_disconnect_that_drops_an_owed_cut_says_the_camera_is_left_on` |
| `no-words` | `the_state_says_when_the_camera_goes_off_and_what_is_held` |

22 variants, each caught. In the first run no test caught `time-goes-on`, `cut-forgotten` and `stays-off`.
Their tests were sharpened and the three run again; the sources were restored byte for byte both times.

### The checks

| Check | b4eecbb42 | This version |
| --- | --- | --- |
| `cargo test --locked --jobs 6 -p strehl-capture -- --test-threads 6` | 357 passed, 1 failed, 1 ignored, exit 101 | 393 passed, 0 failed, 2 ignored, exit 0 |
| `cargo clippy ... --all-targets --no-deps -- -D warnings` | exit 0 | exit 0 |
| `cargo fmt ... -- --check` | exit 0 | exit 0 |

**How to run the suite.** Without `--lib`, as above. The hold tests start a helper program,
`examples/hold-fixture.rs`. `--lib` does not build it, so in a new target folder many hold tests then fail.
With `--lib`, first run `cargo build --locked -p strehl-capture --examples`. Two checkouts must not share a
target folder: both give the test program the same file name.

### The phone page

- `power.error` stood as small text under the warm-up form. It now has a box at the top of the page, like the
  camera's, for as long as the host reports it. The words are the host's, unchanged.
- `journal_unsent` is a waiting state, so the page shows the host's words for it.
- Checked by [`page-check.py`](qf-plugretry/page-check.py): the real page in a headless browser, fed one real
  state of the crate's session and changes to it. All 9 checks pass; on the page of b4eecbb42 5 of them fail.
  Output: [`page-check.txt`](qf-plugretry/page-check.txt). Not checked on a phone.

### Open points

- **Three older tests fail now and then** (the review's counts; not touched here):
  `hold::tests::a_stalled_holder_is_told_truly`, 3 of 20 suite runs, and alone 4 of 72 on the base and 7 of 72
  on 2cb552a1a; `hold::tests::session::a_close_whose_host_refused_and_is_not_read_again_is_not_confirmed` and
  `worker::checker_tests::a_prompt_checker_is_asked_as_before`, 1 of 20 each and 0 of 72 on both. All three
  wait on real time.
- **R1**, above.
- If another device keeps the plug's address for good and the name finds nothing, the host goes on asking
  every 15 s and says so. Only a person can end that.

## 14. The third review: a switch-off is carried through, and words end with their truth (2026-12-21)

The review of bc05f10e0 found three faults, each with a failing test. Its tests are in the crate as
`review3-worker-tests.rs`, unchanged but for formatting, with the gate they need in front of the stand-in PC
(`pc-fixture.rs`: connections refused, dropped, or a new receiver on the same folder). One of its 23 tests is
left out: `review3_states_for_the_desktop` needs a copy of the desktop's source in this crate. It was run
once with that copy, on the old and on the new code, and passes on both.

### What the host does now

- **D1, "Shut down camera" is carried through.** Whatever keeps the button from switching the camera off, the
  page says so and the host goes on. A silent plug is asked again every 15 s, as before. If that debt ends
  because the camera woke or the plug answered without switching, or if the plug refused the button's own
  switch, the camera gets the time of section 12 and is then switched off; refused again, it gets the time
  again, without end. Somebody asked for this switch-off, so it holds with managed power off too. A camera
  that is asked by the button while busy is still not cut by it, but at the time.
- **D2, a Disconnect does not take a switch-off back.** The time that was running goes on to the same moment.
  If a failure stood and no time ran yet, it begins. If a cut was owed, the tries end, the page says so, and
  the time begins. The camera has no connection then, so it is cut without standby when the time is up. A
  healthy camera is still left on by a Disconnect, as before; that question is the owner's.
- **What ends a carried switch-off:** the camera off, by the host or by hand; Connect, Reconnect, the camera's
  buttons; a command that uses the connected camera; managed power switched off.
- **RAWs held on the Pi** are said with every state that is not at work, not only beside a failure: with the
  plugs, or in the message on a rig without plugs.
- **D3, words end with their truth.** What is said of a camera that is on is kept apart from what is said of
  the light, and goes when the camera is off or in use again. A switch-off without a failure is said in the
  message. Two more of the same kind were found while the list below was made: a failure that asked for the
  hand ("could not switch its power off") kept asking after the late cut, and "the light is off" stayed after
  the light's on button. Both are fixed.
- **The page** adds the clock time to the plugs' words when no failure is shown. No state field was added or
  renamed. `power.error` can now also hold the sentence about RAWs held, and `message` does so on a rig
  without plugs.

### Every sentence about power, held RAWs and an absent PC

Shown on the page: F the failure, P the plugs' box (`power.error`), M the message, S the storage line. In a
failure the sentences follow each other.

| Sentence | Where | Appears | Clears |
| --- | --- | --- | --- |
| The camera stays on for 10 minutes so that you can reconnect; then Strehl switches it off. | F, or P without a failure | A failure with managed power, or a camera switch-off that was refused or given up. It names the length, not what is left; the page adds the clock time | The camera off, Connect, Reconnect, a camera button, managed power off; without a failure also a command that uses the camera |
| The camera did not go to standby (why). Strehl tries once more after N s and then cuts its power. | F or P | The time was up and the camera refused | As above; a Disconnect puts the sentence above in its place |
| Strehl has no plug to switch this camera off: switch it off by hand if you leave it. | F | A failure, connected, no plug | The failure or the connection ends |
| Manage power is off, so the camera stays on until you switch it off. | F | A failure, connected, managed power off, nothing to carry through | The same, or managed power on |
| A reconnect does not fetch frames that are still in the camera. | F | The last exposure is uncertain and the camera connected | Reconnect, or the camera let go |
| N RAWs that are not on the PC yet are kept on the Pi: do not switch the Pi off. | F, or P without a failure, or M without plugs | RAWs in the Pi's memory and nothing at work | The PC has them, or a run or connect is at work |
| Strehl switched the camera off after 10 minutes without a reconnect. (how) Reconnect switches it on again. (failure) | F, M | The host switched it off after a failure. Without "after ..." when the button or a late plug did it | Connect or Reconnect |
| Strehl switched the camera off. (how) | M | The same without a failure | The next message |
| (how:) It did not go to standby, so its power was cut. / It was in standby. / It was not connected, so its power was cut without standby. / Frames of the unfinished group that were still in it are lost. | F, M | With the two above, as it happened | With them |
| Switching the camera off… | M | While the host does it, at the time | At its end, whatever that is: the switch-off's words, or the message from before |
| Camera shut down · supply off | M | The button did it | The next message |
| The camera did not answer, so Strehl cut its power without standby. ... | F, M | A silent camera cut by the button or at the time | Connect or Reconnect |
| The camera is not answering, so Strehl switched its power off. ... | F, M | A silent camera cut after a failure, at once or when its plug answered | Connect or Reconnect |
| The camera is not answering, and Strehl could not switch its power off (why). Switch the camera off and on by hand, then reconnect. | F | That cut failed | The camera off (the sentence above, or the next, takes its place), Connect or Reconnect |
| The camera's plug reads off, so Strehl let go of the camera. ... | F, M | A faulted camera's plug switched off by hand | Connect or Reconnect |
| The camera is not answering. Switch it off and on by hand, then reconnect. | F, M | The same without managed power | Connect or Reconnect |
| The camera was not switched off: (why) | P; M too if the button did it and the camera is let go | A run's end, the button, an owed cut or the time was refused | P: the camera off, connected again or in use by a command. M: the camera off, or the next message |
| The camera may still be on: its plug did not answer the switch-off; trying again every 15 s (why) | P | A camera cut is owed | The cut made or refused, the plug reads off, or a command that decides the plug |
| The camera may still be on: another device answers at its plug's address and is not switched; looking for the plug again every 15 s (why) | P | The same, and another device answered | The same |
| The camera is left on: its plug had not answered the switch-off, and disconnecting ended those tries | P | A Disconnect with a cut owed. The time is said after it | The camera off, or connected again |
| Disconnected · the camera is left on | M | With it | The camera off, or the next message |
| The camera's plug answered: the camera is off | M | An owed cut was made | The next message |
| The camera's plug reads off: the camera is off | M | A camera that was to be off is found off | The next message |
| The camera's plug is on and was not switched on by Strehl: it is left on. | M | At a start, as before | As before |
| The studio light may still be on: (the two forms of the camera's) | P | A light switch-off is owed | As for the camera |
| The studio light was not switched off: (why) | P | An owed one was refused | The light's button or the next run's end |
| The studio light's plug answered: the light is off | M | An owed one was made | The light's on button, or the next message |
| The last exposure may still be running: the studio light stays on for it and goes off within N s | P | A run ended inside a group | The light off, Reconnect, or a command that decides the light |
| Check the light outlet: (why) | P | The light's switch-off failed otherwise | The next power action or run |
| Capture saved; studio power needs attention: (why) | F or M | A completed run's own switch-off failed | F: Connect or Reconnect; M: the next message |
| Waiting for PC receiver: (why). No new exposure until it answers. Keep the Pi powered; pending RAWs stay in RAM. | S | The PC does not answer a call | The PC answers ("PC receiver reconnected; transfer acknowledged") or the limit |
| The PC receiver has not answered for N s: its free space is not known, so no new exposure. RAWs not yet saved stay in Pi RAM. Restore the receiver and use Reconnect camera | S, F | The limit | S: the next transfer state; F: Connect or Reconnect |
| PC transfer stopped; any pending RAW is retained in Pi RAM. Restore the receiver and use Reconnect camera | S, F | A transfer ended in an error | The same |
| the PC stopped answering: the journal's end is kept on the host and sent at the next connect or start | S, M | A completed run whose last journal lines did not get through | S: they are sent; M: the next message |
| N planes were not checked in time (planes ...) | M | A completed run | The next message |

After a Disconnect no failure stands, so "use Reconnect camera" has no button: **Connect** delivers what is
held just as well (`a_disconnect_keeps_the_time_that_was_running`).

### Before and after (MEASURED)

Before: bc05f10e0 with the review's tests and gate, nothing else changed
([`review3-base.txt`](qf-plugretry/review3-base.txt)). After: this version
([`review3-tests.txt`](qf-plugretry/review3-tests.txt)).

| Review test | bc05f10e0 | This version, passed in full runs |
| --- | --- | --- |
| `review3_a_camera_that_wakes_after_the_button_is_not_left_on` (D1) | FAILED | 6 of 6 |
| `review3_a_disconnect_after_a_fault_does_not_leave_the_camera_on` (D2) | FAILED | 6 of 6 |
| `review3_a_plug_that_refuses_an_owed_cut_after_the_button_is_asked_again` (D1) | FAILED | 6 of 6 |
| `review3_held_raws_are_said_after_a_disconnect` (D2) | FAILED | 6 of 6 |
| `review3_no_stale_power_words_once_the_camera_is_off` (D3) | FAILED | 6 of 6 |
| `review3_the_message_after_a_switch_off_without_a_failure` (D3) | FAILED | 6 of 6 |
| `review3_words_after_a_given_up_cut_and_a_connect` (D3) | FAILED | 5 of 6 |
| `review3_a_bridge_that_cannot_be_opened_again_reads_as_silent` | ok | 6 of 6 |
| `review3_a_camera_that_wakes_after_a_run_is_not_left_on` | ok | 6 of 6 |
| `review3_a_clean_stop_while_the_time_runs` | ok | 5 of 6 |
| `review3_a_pc_that_comes_and_goes_has_no_bound_in_sum` | ok | 5 of 6 |
| `review3_a_pc_that_drops_connections_is_waited_for` | ok | 6 of 6 |
| `review3_a_pc_that_refuses_connections_is_waited_for` | ok | 6 of 6 |
| `review3_a_pc_that_refuses_for_good_ends_the_run_at_the_limit` | ok | 6 of 6 |
| `review3_a_pc_that_restarts_is_waited_for` | ok | 6 of 6 |
| `review3_a_plug_that_refuses_an_owed_cut_after_a_run_is_asked_again` | ok | 6 of 6 |
| `review3_a_reconnect_at_the_moment_the_time_runs_out` | ok | 5 of 6 |
| `review3_a_run_that_uses_the_camera_takes_its_debt` | ok | 6 of 6 |
| `review3_an_unrelated_failure_after_a_healthy_disconnect` | ok | 6 of 6 |
| `review3_last_checks_with_a_pc_that_comes_and_goes` | ok | 4 of 6 |
| `review3_last_checks_with_a_pc_that_refuses` | ok | 3 of 6 |
| `review3_states_for_the_desktop` (run apart) | ok | ok |
| `review3_the_button_does_not_wait_for_the_capture_timeout` | ok | 6 of 6 |

New tests of the lane: `a_button_that_did_not_switch_the_camera_off_is_carried_on`,
`managed_power_off_takes_back_a_carried_on_switch_off`, `a_disconnect_keeps_the_time_that_was_running`,
`a_disconnect_with_an_owed_cut_does_not_leave_the_camera_on`,
`words_about_a_camera_that_is_on_end_when_it_is_off_by_hand`,
`the_words_of_the_two_plugs_do_not_take_each_other_along`, `held_raws_are_said_on_a_rig_without_plugs`; and an
assertion on the failure's words in `the_fault_path_tries_both_plugs_whatever_the_other_did`.

### The variants (MEASURED)

14 variants of [`mutants-cameraoff.py`](qf-plugretry/mutants-cameraoff.py) run on this change; output in
[`mutants-review3.txt`](qf-plugretry/mutants-review3.txt). The other new ones in the script were not run.

| Variant | Tests that fail |
| --- | --- |
| `button-forgotten` | `a_button_that_did_not_switch_the_camera_off_is_carried_on` |
| `managed-only` | `a_button_that_did_not_switch_the_camera_off_is_carried_on` |
| `never-cut` | `a_camera_that_refuses_the_runs_own_switch_off_is_not_left_on`, `a_camera_that_stays_busy_is_cut_after_one_more_timeout`, `a_cut_without_standby_is_owed_too`, `review3_the_message_after_a_switch_off_without_a_failure`, `the_button_shuts_a_faulted_camera_down` |
| `ninety-seconds` | `an_owed_cut_remembers_the_standby`, `review2_a_camera_in_confirmed_standby_is_cut_after_a_long_silence` |
| `plan-off-ignored` | `managed_power_off_takes_back_a_carried_on_switch_off` |
| `refusal-forgotten` | none: see the open points |
| `refused-end` | `a_camera_that_refuses_the_runs_own_switch_off_is_not_left_on`, `review3_the_message_after_a_switch_off_without_a_failure` |
| `time-goes-on` | `a_reconnect_without_the_pc_does_not_leave_the_camera_on` |
| `unmanaged` | `a_reconnect_or_managed_power_off_ends_the_time`, `managed_power_off_takes_back_a_carried_on_switch_off`, `without_managed_power_no_plug_is_asked` |
| `by-hand-unseen` | `words_about_a_camera_that_is_on_end_when_it_is_off_by_hand` |
| `debt-forgotten` | `a_disconnect_with_an_owed_cut_does_not_leave_the_camera_on` |
| `first-exposure` | `review3_a_run_that_uses_the_camera_takes_its_debt` |
| `hand-asked` | `the_fault_path_tries_both_plugs_whatever_the_other_did` |
| `raws-unsaid-bare` | `held_raws_are_said_on_a_rig_without_plugs` |

### The checks

`cargo clippy ... --all-targets --no-deps -- -D warnings` and `cargo fmt ... -- --check`: exit 0. The whole
suite, `cargo test --locked --jobs 6 -p strehl-capture -- --test-threads 6`, in this order:

| Run | Code | Result | Failed |
| --- | --- | --- | --- |
| 1 | this version | 412 passed, 10 failed, 2 ignored, exit 101 | `a_checker_slowed_as_on_the_rig_keeps_error_correction_on`, `a_checker_that_stops_is_still_given_up_on`, `a_disconnect_with_an_owed_cut_does_not_leave_the_camera_on`, `a_lower_bound_age_is_not_held`, `a_prompt_checker_is_asked_as_before`, `an_absence_of_five_seconds_costs_nothing`, `review3_a_clean_stop_while_the_time_runs`, `review3_a_reconnect_at_the_moment_the_time_runs_out`, `review3_last_checks_with_a_pc_that_comes_and_goes`, `review3_last_checks_with_a_pc_that_refuses` |
| 2 | this version | 416 passed, 6 failed, 2 ignored, exit 101 | `a_checker_slowed_as_on_the_rig_keeps_error_correction_on`, `a_living_holder_with_a_slow_check_is_not_taken_as_lost`, `a_pc_gone_during_the_last_checks_ends_a_completed_run`, `a_prompt_checker_is_asked_as_before`, `review3_words_after_a_given_up_cut_and_a_connect`, `the_next_start_sends_the_journal_left_unsent` |
| 3 | this version | 413 passed, 9 failed, 2 ignored, exit 101 | `a_checker_slowed_as_on_the_rig_keeps_error_correction_on`, `a_close_whose_release_fails_is_not_confirmed`, `a_reconnect_without_the_pc_does_not_leave_the_camera_on`, `a_wait_asked_for_is_kept_and_survives_a_lost_clock`, `an_absence_does_not_turn_error_correction_off`, `base_groups_first_on_the_rig_keep_retakes_and_let_reactions_wait`, `review3_last_checks_with_a_pc_that_comes_and_goes`, `review3_last_checks_with_a_pc_that_refuses`, `the_desktop_releases_a_hold_its_host_no_longer_asks_for` |
| 4 | bc05f10e0 | 391 passed, 2 failed, 2 ignored, exit 101 | `a_capture_over_a_dismissed_hold_tells_the_owner_at_its_end`, `a_confirmed_standing_hold_is_taken_over_quickly` |
| 5 | this version | 422 passed, 0 failed, 2 ignored, exit 0 |  |
| 6 | this version | 420 passed, 2 failed, 2 ignored, exit 101 | `review3_a_pc_that_comes_and_goes_has_no_bound_in_sum`, `review3_last_checks_with_a_pc_that_refuses` |
| 7 | this version | 422 passed, 0 failed, 2 ignored, exit 0 |  |

Runs 1 to 3 went while other work on the machine loaded its disks and processor. The tests that failed there
wait on real time, and stood-in calls ran out of theirs ("operation timed out" at the loopback receiver).
They were a different set each time and failed on nothing this change decides. The sources are the same in all
runs of this version. Run 4 is the old code under what was left of that load. The third review's tests of the
last checks, of a PC that comes and goes and of the clean stop are of this kind too. (Runs 4 and 5: the exit
code was not kept; it is read from the result line.)

The page check has two new lines; both pass, and the one about the clock time fails on the page of
bc05f10e0.

### What the third review measured, and rules on

- **A PC that comes and goes has no bound in sum.** One absence is bounded; many are not. In the review's
  test 16 planes took about 1,270 s (21 minutes) at the host's scale, 960 to 1,130 s of it absence, with the
  lamp on throughout. Ruled acceptable: planes are taken and saved, every wait is shown, and Stop works.
- **A clean stop** with the PC away, or after an unfinished group, never switches the camera off itself. The
  managed-power record stays and the watchdog cuts after the host has gone. So the watchdog comes first on the
  rig.
- **A new bridge session that cannot be opened** reads as a silent camera, which is cut at once, also from
  the button. `docs/native-capture.md` now says so.
- **An unrelated failure after a healthy Disconnect** (a refused export) starts the time, and the camera goes
  off. Ruled acceptable.
- **The 1.31 s gap** inside a group, seen once in this lane, was not explained and did not come back in three
  runs at the real limits (longest 0.099 s).

### Tests outside this work that fail now and then

The review's counts at bc05f10e0: 17 of 20 full runs clean. Not touched here.

| Test | Seen |
| --- | --- |
| `a_late_verdict_retakes_its_own_plane_and_late_ones_at_the_end_are_recorded` | 1 of 20; under eighteen copies and a disk load 66 of 108, and 84 of 108 on 2cb552a1a |
| `a_checker_killed_in_a_long_stack_is_still_given_up_on` | the same run; 0 of 108, and 3 of 108 on 2cb552a1a |
| `a_close_as_the_kept_time_ends_waits_for_the_hosts_own_release` | 1 of 20; its code is not in this lane's change |
| `a_stalled_holder_is_told_truly` | 1 of 20; also fails on the base |
| `ten_percent_more_load_never_turns_error_correction_off` | once, beside the review's trial fix |

### On the rig, in this order

1. The watchdog: the host stopped by its service with the camera on and a fault standing.
2. `0xd23c` and `0xd215` during a long single exposure, and during and after a four-shot group.
3. The test receiver stopped in mid-stack and left so until the time is up; then started, Reconnect.
4. The same with the PC's network cut instead of the receiver.
5. A group broken on purpose, left until the time is up.
6. After a standby, the plug's network off for five minutes, then on: is the owed cut made, and does the body
   come back to USB by itself?
7. A stack of 20 planes or more with the PC away for 60 s twice, files compared.

### Open points

- **A healthy idle camera** has no time limit, connected or after a healthy Disconnect. For the owner.
- "10 minutes" does not count down. The page adds the clock time; the desktop does not.
- After a Disconnect the camera is cut without standby when the time is up: the host has no connection left
  to ask with.
- Whether the timer looks for a waiting command is held by no test (the review's variant `under-a-command`,
  ruled low: that command would switch the camera on again).
- That a refused owed cut begins the time after a completed run with the camera still connected is held by no
  test (variant `refusal-forgotten`); the button and a run that let the camera go are covered.
- A carried switch-off is not kept across a restart of the host with managed power off. With it on, the
  record is.
- Nothing ran on the Pi, with a real camera, bridge or plug.
