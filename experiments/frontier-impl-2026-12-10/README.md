# Frontier implementation, first hand-off (2026-12-10)

The owner asked on 2026-12-10 for the plan
[docs/proposals/2026-12-image-quality-frontier.md](../../docs/proposals/2026-12-image-quality-frontier.md)
to be built by delegation: the root session is architect and manager, lanes are separate agents. Scope:
steps 0 to 2 of the plan's section 7 (the three bug fixes, the capture-side items, the four-shot work),
then a review with the owner. Section 12 of the plan records what the owner granted. The work went on
from 2026-12-11 to 2026-12-13 with the owner's word on each install and default (below).

## State of the machine and the rig on the evening of 2026-12-13

Read this first. Sources: [integration.md](integration.md), "Candidate 8" to "Candidate 10";
[rig-night4.md](rig-night4.md), the last section; [briefs/rig-night5.md](briefs/rig-night5.md); the lane
records named below. The morning's section follows this one and stands as that morning's record.

- **Installed since the night of 2026-12-14: candidate 10** (VERIFIED, [rig-night5.md](rig-night5.md),
  Part 1). Pi host bc2bffff56ac (02:24), bridge fa00af42953c unchanged; desktop and receiver
  `desktop-4d02a6766be6b4b2` (02:25). Rollbacks, both candidate 7: Pi
  `/root/strehl-before-deploy-1797243877`, PC `Strehl-backup-20261214-pre-c10`. Night 4's stale
  `released` record no longer blocked the deploy. Nothing was installed during 2026-12-13 itself.
- **The rig, as left at 04:03 on 2026-12-14** (`rig-night5.md`, Part 6): plugs cut and read off, camera
  and lamp off, thermostat Heat 21 C, no hold and no alert, the camera at ISO 100, 1/4 s, f/8, four-shot;
  the owner's settings files, store of fits and the Pi's `holds.json` (`settle_s` 900) byte-equal to
  what the session found. C: 124.7 GB free.
- **The Heating hold's settle is 900 s** (15 minutes) on the owner's rig since 11:46 on 2026-12-13, on the
  owner's yes. It lives in the Pi's `/etc/strehl-capture/holds.json` (`settle_s` 120 to 900; backup
  `holds.json.before-settle-900`); the host reloaded it without a restart (VERIFIED, `rig-night4.md`, last
  section). The cap stays 90 minutes from the moment the hold goes on, so 75 minutes of capture remain
  after the settle.

**Candidates built on 2026-12-13** (`integration.md`; checks MEASURED there). Candidate 10, which carries
8 and 9, was installed on the night of 2026-12-14; 8 and 9 alone were never installed.

| Candidate | Payload built at | What it adds | Desktop build | Checks |
| --- | --- | --- | --- | --- |
| 8 | cf11531fb (payloads) | `hold-state` to its final head ba9b7af95 with the reviewer's 77c3147b0; `frame-blur` rounds 9 to 13 (53b14a481) with `review-blur` 256f4b936; `pi-install.py` refuses while any hold may be on | `desktop-969ad5691e3f69f9`; Pi host bc2bffff | host 266 / 265 (one timing test passed alone 3 of 3), desktop 1835, `rule.py` 62 of 62; masters `dbbd6f27` (default) and `8a3fde3a` (`witness`) as candidate 7 |
| 9 | 0c7610aa3 | `restore-plan` d3fc5c885 (code 741fca247) with `review-plan` 2cf52b74d: the restoration's member-1 fallback | `desktop-95725114ca9a2236`; Pi payload of candidate 8 | CLI lib 659 passed (13 failed, the base set); masters as before; E1 `dcc1f031` (fallback off `8cb6bcf1`) |
| 10 | d3ac2903f (payload) | `spot-tool` b85dd01e8 with `review-spot` 02a49a935: the dust spot tool | `desktop-4d02a6766be6b4b2`; Pi payload of candidate 8 | strehl-edit 229, desktop 1840, CLI 659 / 13 / 31; masters as before; exports without dots byte-equal to candidate 9's in five formats |

**Candidate 10 (installed) against candidate 7: switches and defaults** (`integration.md`):
- `STREHL_RESTORE_MEMBER_FALLBACK`, **on by default**; `=off` gives candidate 7's behaviour. When member
  1 leaves fewer than 8 cool tiles and the merged planes leave 8 or more, the restoration judges its tiles
  on the merged planes. It restores the highlight-ladder stack E1 again, which the windows-first default
  had left unrestored since 2026-12-12 (`restore-plan.md`, "The fault" and "The fix").
- The dust spot tool: no switch. A mode in Develop ("Heal | Clear to ground"); its dots are kept in
  `<name>.strehl-ground-spots.json` beside the edit recipe; the master is untouched (`spot-tool.md`).
- `STREHL_FOLLOW_SMEAR` stays **off**; frame-blur rounds 9 to 13 changed what it does when on (a short band
  of 8 to 15 planes, stored-record wording) and made "off" print nothing. `STREHL_CAPTURE_CHECKS` is new and
  used only when that switch is on.
- The hold: no switch. Candidate 8 carries the hold lane's final behaviour (`hold-state.md`, sixteenth to
  eighteenth readings).
- Unchanged from candidate 7: `STREHL_PIXEL_SHIFT_OFFSETS` (default windows-first, off value `witness`) and
  `STREHL_RESTORE_STORED_WHEN_SHORT` (default on, `=off`).

**The final timing** (the gate lane's unattended run for the root, 2026-12-13 16:40 to 16:47; logs
[gate-windows/root-timing/](gate-windows/root-timing/) `timing-final-summary.txt` and `timing-final.jsonl`).
Every cell started only after 3 minutes with no input, no game running and the processor under 20 %; a
render's own load was 50 to 69 % of the machine. A fresh cache for every render (a capture's first
render). Masters checked against the expected ones. MEASURED, cell by cell:

| Cell | Build or arm | Fold | Repeats (s) | Mean | Peak private | Peak working set |
| --- | --- | --- | --- | --- | --- | --- |
| Product stack, first render | 2026-12-09 build (`desktop-bb08ab2446905786`) | GPU | 48.3, 40.1, 40.1 | 42.8 s | 41.4 to 42.9 GB | 23.5 to 24.8 GB |
| Product stack, first render | candidate 7 (`desktop-fcd97557e3ccd700`) | GPU | 45.1, 45.1, 42.1 | 44.1 s (+3 %) | 41.1 to 43.3 GB | 23.3 to 25.4 GB |
| Case g, first render | tip 6d62bff771cc, A `witness` | GPU | 26.1, 27.1, 26.1 | 26.4 s | 37.3 to 38.6 GB | 23.5 to 24.7 GB |
| Case g, first render | tip 6d62bff771cc, B default | GPU | 22.0, 22.1, 22.1 | 22.1 s (-16 %) | 36.2 to 36.8 GB | 18.1 to 18.6 GB |
| Product stack, first render, repeats 1 and 2 | tip, A and B | CPU | **not run** (4 cells): 40.4 GB of memory available, 45 GB needed | | | |
| Case g, first render | tip, A and B | CPU | **not run** (6 cells): 40.7 GB available, 45 GB needed | | | |

- So the week's cost on a capture's first render, GPU fold, product stack, is about +3 % against the
  2026-12-09 build, with the same peak memory. The first 2026-12-09 repeat (48.3 s) was the run's first
  render. The CPU fold's first render is not measured beyond the one pair of 2026-12-12 (93.5 to 109.8 s,
  `timing-gate4b-cold.log`) and stays open. Case g on the GPU fold agrees with the cut-4 run (26.2 to
  22.2 s).

**What protects a picture from the furnace's smear** (`frame-blur.md`, rounds 1 and 3; `rig-night4.md`).
- Leaving the flagged frames out lifts the beetle stacks' y-detail by 14 to 36 % of the loss, against -16
  to +23 % for random members, at 1.1 to 2.2 times the noise power (MEASURED, round 1): little.
- Retaking the better of two whole groups recovers 0.10 / 0.03 of the loss, as a random pick does
  (MEASURED, round 3). Round 1's retake rules are withdrawn.
- "The real gain is a still stand": the still stack keeps 1.5 to 2.4 times the y detail (round 1).
  Frames read still about 10 minutes after the furnace stops (rig night 4, reviewed). The frame-blur
  record does not test the hold itself; the 900 s settle is the owner's choice on that evidence.
- The "moved while shooting" report stays report only, off: no retake and no frame left out (round 3).

## For the owner on the evening of 2026-12-13

### Decided on 2026-12-13, in the owner's words

1. The heating hold's settle from 2 to 15 minutes, and the timing run finished: "1. yes. 2. yes, detect
   idle though. i'll be using my PC most of today. but gone around 4PM for 45m". Then: "btw - push the
   timing run by 30m, to 4:30pm". Done: settle 900 s (above); the timing ran from 16:40.
2. The restoration target's crops, tonight's rig session, a click-to-clear dust tool, and a crops-only
   prototype for hairs at depth edges: "1. i prefer today's in both crops. 2. yep 3. yep 4. yep". So R3
   is parked and today's strength stays; the rig session runs tonight; the spot tool is built (candidate
   10); the hair prototype ran (`f4-proto.md`).
3. The architect's rulings of the day, recorded in the lanes: D5 stopped and D2 not built
   (`finish-export.md`, "Closed"); F4 not built (`f4-proto.md`); P2, F3 and R3 parked on their branches.

### Open on the evening of 2026-12-13

1. **Rig night 5's captures, being analysed** ([rig-night5.md](rig-night5.md)). Fifteen stacks in
   `C:\strehl-scratch\impl\rig\caps\night5\`, 58.9 GB, every frame kept for the `expose-long` and
   `frame-blur` lanes' analyses and their reviews (rule 55): the ten exposure arms under one stand, the
   product-path D1, the two smear blocks, the ordinary Start and an empty stopped try. Both analyses are
   running; there is no result yet. The record notes only the checker's replay lines: silent on every arm
   under the stand; "14 of 16" and "15 of 16" planes on the furnace block and the block 5.7 minutes after
   it (MEASURED by replay; not scored by the absolute measure).
2. **The rung policy for long exposures** waits for that analysis of D1 and D3 (`expose-long.md`,
   section 9a; `reviews/expose-long.md`, "Follow-up").
3. **The dust spot tool, the owner's choices** (`spot-tool.md`): where it sits, the 48 px limit, the
   wording, and what a click near a cleared dot does. Open defects, none blocking (`reviews/spot-tool.md`):
   a queued re-stack that survives a restart does not carry the dots, silently; a version beside an
   unreadable dots file cannot be restored; orphan dots come back; a detached piece of the subject under
   48 px can be cleared.
4. **Detail with real steps** (`restore-gear.md`, R11; ARGUED, nothing built): today's strength as the top
   step and softer steps below it, since the owner prefers today's.
5. **F4 by the owner's eye:** `owner-1` and `owner-4` were sent so that the owner has the last word on "not
   visible" (`f4-proto.md`). No answer is recorded.
6. **P2's dots:** dust or bristles is the owner's to say (`p2-hits.md`). Dust dots now have the by-hand
   tool.
7. **The member-1 fallback's limits** (`reviews/restore-plan.md`): a no-rung stack with 1 to 7 cool tiles
   in member 1 and 8 or more in the merged planes takes the new branch and changes; none of the stacks
   tried is in that class. E1's render took about 45 s against 25 s (rough, not a rule 51 timing).
8. **The CPU fold's first-render cost** is measured once (one pair); the final run could not run it for
   memory (above).
9. **The hold, for a later candidate; none started** (`reviews/hold-state.md`, seventeenth reading;
   `rig-night5.md`, Part 2 and Part 5, MEASURED on the rig):
   - a release whose check could not say ends as `release_run` with a plain notice (two faults at once);
   - a Start takes a standing hold over and its end releases it, so several stacks in a row each pay the
     settle (so night 5's ten arms were shot as survey runs under one stand);
   - Stop during the settle releases the stand (the safe side);
   - an ordinary Start's host message stays at "settling 900 s" and does not count down;
   - the settle keeps counting during Pause.
10. **Parked code, not on main** (each on its `impl/<lane>` branch, pushed as `frontier-impl/<lane>`):
    the planner change behind `plan.exposure` (`expose-long`), `STREHL_RESIZE_ORDER` (`finish-export`),
    `STREHL_SITE_HITS` and `STREHL_GROUND_ISLANDS` (`p2-hits`), `STREHL_COLOUR_FOCUS` (`f3-focus`),
    `STREHL_RESTORE_TARGET` and `STREHL_RESTORE_JOINT_CHANNELS` (`restore-gear`). None of P2, F3 or R3 is
    independently reviewed.
11. **From the morning's list, still open:** items 3 (the smear report's default; rounds 9 to 13 moved it
    on), 4 (the live-view recorder), 5 (block R), 6 (the late-retake seam), 10 (the stored fit's limits),
    11 (windows-first leftovers) and 12 (the end wait). Item 7 (the hold after candidate 7) closes with the
    hold lane (candidate 8); item 8 (restoration round 7) is parked as above; item 9 (the week's first-render
    cost) is answered for the GPU fold (+3 %).

## State of the machine and the rig on 2026-12-13 (after rig night 4)

(Evening of 2026-12-13: superseded by "State of the machine and the rig on the evening of 2026-12-13" above;
kept as the morning's record.)

Read this first. Sources: [rig-night4.md](rig-night4.md), Part 1 and Part 4;
[rig-day3.md](rig-day3.md); [rig-night3.md](rig-night3.md); [integration.md](integration.md), the
sections "Candidate 2" to "Candidate 7 for main (2026-12-13)". The day-2 section further down is kept as
that day's record.

- **Installed:** candidate 7 (integration 2be42c75f; on main as ad23627cc). Host
  `strehl-capture-headless` dd3dceab09f3, bridge `strehl-sony-ptp` fa00af42953c (unchanged since day 2),
  desktop and receiver `desktop-fcd97557e3ccd700`. VERIFIED by hash (`rig-night4.md`, Part 1). The
  receiver's `strehl-raw-archive.exe` was left as installed (built from the same codec source).
- **Rig, as left at 04:46 on 2026-12-13** (`rig-night4.md`, Part 4): camera plug and lamp plug off (read
  back), thermostat Heat 21 °C, host idle with the owner's settings (marks 55760 / 56780, step 8,
  highlight ladder, subject 22642, error correction on (2), managed power). The camera at ISO 100, 1/4 s,
  f/8, four-shot: as found that night (day 3 had left it at ISO 800; night 4 read ISO 100). Holds: none
  held, no alert. Only the owner's receiver runs. The owner's settings files and restoration store are
  byte-equal to what the session found.
- **Before the next Pi deploy.** The host still lists the last standing hold as `released` (`ended:
  by_hand`). It is not a hold, but `pi-install.py` refuses while any entry is listed, so the next
  `deploy-pi.py install` refuses until a new stand or a restart of the idle host clears it (MEASURED at
  02:26 on night 4; `rig-night4.md`, Part 1 and Part 4).
- **Rollbacks kept:** Pi `/root/strehl-before-deploy-1797157601` (host 2636d0d309ab); PC
  `Strehl-backup-20261213-pre-c7` (`desktop-2293450d9d4ed076`, candidate 5); the earlier backups named in
  `rig-night3.md` and `rig-day3.md`. A rollback to a build before 2026-12-11 needs both `holds.json`
  files removed first (day-2 section below).

**What was installed, and when.** Times from the rig records. `integration.md` gives "installed at
midnight" for candidate 1 and "since 03:15" for candidate 2, and the root's message gave 02:46 for
candidate 7; the rig records' times are used here and the difference is not reconciled.

| Candidate | Integration head | What it added | Installed | Identities |
| --- | --- | --- | --- | --- |
| 1 | 64f78fd68 | `capture-fixes`; `hold-state` to e775511f2 | 2026-12-11 23:22 (Pi), 23:29 (PC) (`rig-night3.md`, Part 1) | host 543d1130a7de; `desktop-9aa36e84bcc66aed` |
| 2 | 9796d168d (code 2c9605a6a) | `restore-gear`: short stacks restored on a stored fit, default on | 2026-12-12 02:35 to 02:40, PC only; the owner's store seeded with two screened fits (`rig-night3.md`, "Candidate 2 installed") | `desktop-cff2da3d9855bc28` |
| 3 | 91344ff1d | the hold fix after night 3 (892e2a1fc) | 2026-12-12 11:32 (Pi), 11:33 (PC) (`rig-day3.md`, Part 1) | host 2636d0d309ab; `desktop-5f7425b3e16f974a` |
| 4 | 5959d2f99 | `gate-windows`: windows-first the default four-shot gate | built, never installed | |
| 5 | ea02c5bf1 | `frame-blur`'s report behind its switch, off; on candidate 4 | 2026-12-12 15:52 to 15:56, PC only (`rig-day3.md`, "Candidate 5 installed") | `desktop-2293450d9d4ed076` |
| 6 | af36fbc88 | the hold rework (32d3885bb) | built, never installed | |
| 7 | 2be42c75f | the hold rework's twelfth reading (ef3d8a050) and the reviewer's 79205455e | 2026-12-13 02:26 (Pi), 02:27 (PC) (`rig-night4.md`, Part 1) | host dd3dceab09f3; `desktop-fcd97557e3ccd700` |
| 10 (added 2026-12-14) | d3ac2903f (payload) | candidates 8 and 9 (the hold lane's final head, frame-blur rounds 9 to 13, the member-1 fallback) and the dust spot tool | 2026-12-14 02:24 (Pi), 02:25 (PC) (`rig-night5.md`, Part 1) | host bc2bffff56ac; `desktop-4d02a6766be6b4b2` |

**Defaults that changed since day 2** (both installed and on main):
- **The four-shot gate measures each group from its own windows first.** `STREHL_PIXEL_SHIFT_OFFSETS`;
  off value `witness` (the gate of before). The owner's yes about 11:40 on 2026-12-12, accepting first
  renders 11 to 18 % slower on the CPU fold, the fallback path (`rig-day3.md`, "Candidate 5 installed";
  `gate-windows.md`, "The flip"). Installed with candidate 5. Effect: assembled groups 238 to 288 and
  one-shot planes 23 to 1 over six stacks; on 1 s stacks noise power halved (MEASURED,
  `gate-windows.md`).
- **A short stack is restored on a stored, screened fit of the same lens set-up.**
  `STREHL_RESTORE_STORED_WHEN_SHORT`; `=off` gives the eight-tile rule of before. The owner's yes on the
  night of 2026-12-11 (`restore-gear.md`, "R8. The flip"). Installed with candidate 2. Effect: stacks with
  1 to 7 usable tiles are restored (before: not restored); stacks with 8 or more keep today's bytes
  (VERIFIED). One subject, one lens; f/5.6 not tested against the screen (`docs/ARCHITECTURE.md`).
- **New and off:** `STREHL_FOLLOW_SMEAR=on`, a "moved while shooting" line from the capture checker;
  report only, no retake and no frame left out (`frame-blur.md`, round 5 onward).
- The desktop strips inherited `STREHL_*` variables from its renders, so a desktop render always takes
  the two defaults; their off values apply to `strehl stack` from the command line. `STREHL_FOLLOW_SMEAR`
  is the exception: a desktop started with it passes it to its checker. VERIFIED by reading
  `crates/strehl-ui/src/jobs.rs` (`remove_experimental_overrides`) and `capture-follow.rs` (`command`).

**The heating hold when the desktop that holds it is lost** (candidate 7; MEASURED on night 4,
`rig-night4.md`, "Part 2, item 1 recheck"; earlier on night 3 and day 3):
- A desktop that is closed runs the release itself on its way out, 3 to 5 s after the close (night 3,
  day 3). A desktop that is killed is released by its watchdog: about 3 s on night 4 (7 to 12 s on day 2).
- The host then shows the hold "unknown" with a notice that names Dismiss. The notice clears at the next
  confirmed release or on Dismiss.
- A stand or a Start over it puts the hold on again through the desktop now connected. A Start 1.0 s after
  the holder was killed applied a fresh hold and settled 120 s before the first frame; a Start over a
  healthy standing hold took the hold over and shot after 15.1 s (about 2 s of it the take-over, DERIVED).
- With no desktop that runs the hold, Start is refused at once (HTTP 409, 0 ms measured), and a scheduled
  stack waits up to 2 minutes for the holds, then fails with the reason (`rig-night3.md`, items 1 and 2).
- A PC that crashes outright leaves the heater at the hold's 15 °C until Strehl starts again on it (day 2;
  ARGUED).

**The furnace smears the frames** (rig night 4; independent review "stands, with stated limits",
`reviews/frame-blur.md`, "Sixth pass"): with the furnace running every frame of the beetle was deeply
soft, twice; frames read sharp again about 10 minutes after it stopped (between 8 and 12); the PC's
load and the lamp made no difference (MEASURED). What part of the furnace, and whether the stand or the
specimen moves, is not shown. The owner's hold settles 120 s; the reviewer would defend 15 minutes
after the furnace last ran. Details and limits: open item 1 below.

**Memory** (`rig-day3.md`, "The memory question"; MEASURED, one run each). A GPU render of the 52-plane
product stack peaks at about 42 GB private bytes and 24 GB working set on candidate 5, default and
`witness` alike (42.1 / 41.4 GB private). The build of 2026-12-09 (`desktop-bb08ab2446905786`) peaks at
43.2 GB private and 24.5 GB working set on the same stack: this is old behaviour. One cold GPU render
each, with other lanes possibly at work: 41.0 s on the 2026-12-09 build, 50.6 s on candidate 5. A hint,
not a timing.

**The new gate's timing** (the root's runs; the four logs are in
[gate-windows/root-timing/](gate-windows/root-timing/)). Arm A is `witness` (the gate of before), arm B
windows-first (set explicitly on the cut-4 build, which predates the flip; the default on the tip). Means
of three repeats unless marked; seconds; MEASURED. "Later render": one untimed warm-up per arm, then each
timed render reads its cache. "First render": a fresh cache for every render, as for a capture's first.

| Stack, fold | Cut 4, later render | Cut 4, first render | Tip, later render | Tip, first render |
| --- | --- | --- | --- | --- |
| Product, GPU | 19.9 -> 16.5 (-17 %) | 39.8 -> 41.5 (+4 %) | 21.8 -> 19.4 (-11 %) | 39.7 -> 42.2 (+6 %) |
| Product, CPU | 68.0 -> 64.7 (-5 %) | 89.6 -> 106.0 (+18 %) | 69.7 -> 66.1 (-5 %) | 93.5 -> 109.8 (+17 %), **one repeat each** |
| Case g, GPU | 14.5 -> 10.5 (-28 %) | 26.2 -> 22.2 (-15 %) | 15.3 -> 9.4 (-38 %) | **not run** |
| Case g, CPU | 33.4 -> 29.2 (-13 %) | 45.3 -> 50.3 (+11 %) | 34.8 -> 30.7 (-12 %) | **not run** |

- Cut 4: binary `4e3a77f19a49`, 2026-12-12 05:35 to 06:17, idle PC (`timing-gate3-warm.log`,
  `timing-gate3-cold.log`; byte-equal to `gate-windows/timing-root-2026-12-12-cut4-*.log`, which
  `gate-windows.md` cites).
- Tip: binary `6d62bff771cc` (the flip and one timing-script commit). The later-render run is complete
  (15:19 to 15:39, `timing-gate4b-warm.log`). The first-render run is **incomplete**: 8 of its 24 renders,
  stopped at 15:48 for low memory and not rerun (`timing-gate4b-cold.log`). The host load of the tip's
  runs is not recorded in the logs.
- The owner's "11 to 18 %" is the cut-4 first render on the CPU fold. The tip's one CPU pair (+17 %)
  agrees.
- **Not measured:** the week's whole cost on a capture's first render against the 2026-12-09 build, on an
  idle PC (open item below).

**Captures kept on C:** night 3 and night 4 added captures under `C:\strehl-scratch\impl\rig\caps\night3\`
(the beetle's four stacks, the survey moved off D:, the hold stacks) and `...\caps\night4\` (the most
smeared block, F-on 2, and the clean C7, plus journals). Not re-measured since day 2's 221 GB. None is a
library stack; the owner may keep or delete them.

## State of the machine and the rig at the end of 2026-12-11 (day 2)

(2026-12-13: superseded by the section above; kept as day 2's record.)

Read this first. Source: [rig-day2.md](rig-day2.md), "The owner's standing heating hold" to the end.

- **Rig, as found** (read back at 16:2x): camera plug off, lamp plug off, thermostat Heat, target
  21 °C. Host settings as the owner's: marks 55760 and 56780, step 8, error correction on (at most 2),
  managed power on, subject 22642.
- **Installed:** host `strehl-capture-headless` e899e438 (bridge `strehl-sony-ptp` fa00af42), desktop and
  receiver `desktop-1ad57166b2e10e96`. Their code is main's at 8eb96da28 (`integration.md`, "Day 2,
  closing"). The rig re-test of this build passed every step.
- **Managed power now survives a host restart** (MEASURED after the deploy and after a kill). With it
  on, a host that dies has the camera and the lamp cut: by the restarted host in about 6 s, or by the
  watchdog timer in about 19 s ([camera-safe.md](camera-safe.md), "On the real rig").
- **The owner's standing heating hold** (desktop side): during a capture it keeps the heater on Heat with
  a target of 15 °C; it settles 120 s, is capped at 90 minutes, and its release sets Heat 21 °C. If it
  fails, Start is refused. Files: `%LOCALAPPDATA%\Strehl\holds.json` with its programs in
  `%LOCALAPPDATA%\Strehl\hold-programs\` on the PC, and `/etc/strehl-capture/holds.json` on the Pi.
  It needs a desktop open: with none, a capture is refused, but only after the camera's warm-up.
- **Rollbacks kept:** host `deploy-pi.py 10.0.0.178 rollback --latest` (back to 9521f8a7; older
  backups named in `rig-day2.md`); desktop `desktop-rollback.ps1 -Backup Strehl-backup-20261211-pre-9b60`
  (or `-pre-fixed`, `-pre-acceptance`). **Before any rollback, remove both `holds.json` files**: the
  owner's hold needs this build.
- **The camera fault of day 1:** "USB write failed: -7" after a host kill. It was cleared by a power
  cycle before the morning (the plug read off at 10:15). The same fault came back on day 2 with the
  camera idle, so a download in flight is not its cause. Since `camera-safe` the host cuts the camera's
  power when it dies, and "Shut down camera" cuts a camera that does not answer.
- **Captures kept on C:** about 221 GB, the round's and the implementation's test captures, none of them
  library stacks: `C:\strehl-scratch\frontier\caps` (53 GB) and `C:\strehl-scratch\impl\rig\caps` (168
  GB, of which `day2\` is 63 GB). MEASURED at 16:27 (apparent size). The owner may keep or delete them.

## Lanes

Each lane's record is `<lane>.md` in this folder and its review is `reviews/<lane>.md`. The day-1 lanes
were copied here from `impl/integration` at 5f2e63495; the day-2 lanes and the integration's day-2
rounds are on main at 8eb96da28.

**Where the code is.** On main. The day-1 code stayed off main until the rig passed; the rig re-test of
2026-12-11 passed every step, and the root landed the code on main (8eb96da28) and left that build
installed under the owner's standing permission. Code of lanes still open (`restore-bright`,
`gate-windows`, `matched-fusion`, and `hold-state` after faa993d55) is on their branches, not on main and
not installed.

(2026-12-13.) Candidates 1 to 7 brought `capture-fixes`, `restore-gear`, `gate-windows`, `frame-blur`
and `hold-state` to its twelfth reading onto main (ad23627cc) and the installed build. Still off main:
`restore-bright` and `matched-fusion` (findings, not merged), `restore-gear` round 7 (a9954a254), and
`hold-state` after ef3d8a050 (bb1378353 and later). Rows below carry each lane's state on 2026-12-13.

| Lane | Item | Head | State |
| --- | --- | --- | --- |
| `d1` | D1 black holes in saturated lights | 7dfa11d6c | reviewed ACCEPT; on main, installed |
| `c6` | C6 storage admission | dc364b155 | reviewed, reworked by the reviewer, that rework re-reviewed (`rr-lanes`); on main, installed |
| `c5` | C5 lamp steadiness, lamp history, rung rule | f2a031db1 | reviewed ACCEPT WITH FIXES; on main, installed |
| `c8a` | C8 holds: the core | bd50bd33b | reworked, second review ACCEPT WITH FIXES; on main, installed |
| `p6` | P6 the filled blue rows | 1a0dc6162 | reviewed ACCEPT WITH FIXES; on main, installed |
| `c3c2` | C3 stillness from RAWs; C2 the measured step | e9dc36a33 | reworked, second review ACCEPT WITH FIXES; merged inside `c1`; its capture request fixed in `rr-lanes` |
| `c1` | C1 the exposure rule behind `plan.exposure` | c460a7740 | reviewed, reworked twice, re-checked (`rr-lanes`); on main, installed, off by default |
| `g1` | A run is read or removed only by its caller | d0444b072 | reviewed ACCEPT WITH FIXES; on main, installed |
| `x1` | X1 a lost graphics device; the one-plane hang (h1) | 1bff45d3c | two reviews ACCEPT WITH FIXES; on main, installed |
| `p4-proto` | P4 step 8: the prototype's failure (Python) | cf69738f7 | reviewed; merged inside `p4b` |
| `p4a` | P4 steps 1, 2, 6: group report, offsets, the rebuilt red | 396df021d | estimator reworked, second review ACCEPT WITH FIXES; merged inside `p4b` |
| `p4b` | P4 steps 3 to 5: the exact assembly | 7d72cc605 | bars 1 to 6 reviewed, guard re-checked; on main, installed, off by default |
| `c8b` | C8 steps 6 to 8 and what the reviews left | 2787e6e41 | reviewed twice; continued in `c8c`; on main, installed |
| `c8c` | C8 step 6: no unsettled baseline, held first; the trace's record name; a stale reminder | f37f66222 | reviewed inside `rr-final` (no review file of its own); on main, installed |
| `ctl` | Control operations for the new buttons, and an audit of the lanes' controls | 85a0acbd5 | reviewed inside `rr-final` (no review file of its own); on main, installed |
| `p4c` | Three group counts that disagreed in the desktop | 3c23a275b | reviewed inside `rr-final` (no review file of its own); on main, installed |
| `rr-integ` | Independent review of the integration's own code | abdaaba94 | ACCEPT WITH FIXES |
| `rr-lanes` | Independent review of reviewer-written reworks (c6, c1); the probe's capture path | 86eb3f406 | ACCEPT WITH FIXES |
| `linux` | First Linux build and tests of the host on the Pi; deploy and watchdog | 9c3b6fc84 | reviewed ACCEPT WITH FIXES; on main, deployed |
| `rr-final` | Final review of the late changes (p4b, p4c, c8c, ctl merges; the member offsets) | b70d8e2ec | ACCEPT WITH FIXES; fixes 9ace379d4, ae710d75a, 51fdee482 on main |
| `accept` | Default pixels, rule 51 timings, the desktop | 14e42d1e5 | part A PASS at 80907831b; part B done; see below |
| `pair` | The rendered equal-time pair (1 s at step 9 against 3.2 s at step 20) | 07ddeaac2 | done; NOT independently reviewed; one subject only |
| `rig` | Day sessions of 2026-12-10 | 8208094be | done |
| `rig-night` | Night session 1: the furnace at 1 s; session 2: on-rig acceptance | be8bb52d8 | session 1 done; session 2 stopped at 05:38 at d2 (`rig-session2.md`); the rest of the acceptance ran on day 2 in `rig-day2` |
| `docs` | Corrections to the research record, the plan and the specifications; the ledger rows | bfc6d01d2, then `impl/docs2` (61250d794), `impl/docs3` and `impl/docs4` | done to the evening of 2026-12-13 |
| `integrate` | One branch for every reviewed lane | d717ed2f8 (candidate 10); main ad23627cc (candidate 7) | day 1 closed at bb14d439c; day 2 below; candidates 1 to 7 in the morning's state section, 8 to 10 in the evening's |
| `camera-safe` | The host cuts the camera's power when it dies or the camera does not answer (rig failure d2) | b6bf79b5d | first review REWORK of one piece, second pass ACCEPT, third pass one case fixed (d52aa046d); rig-proven; on main, installed |
| `hold-state` | A desktop-run hold whose desktop was lost (rig failure d3): honest state, Release now, Dismiss | ba9b7af95 (final; code 576b37ee2, tests to dad1ba9c9) | DONE 2026-12-13: seventeen readings reviewed, the last "Yes: fit to install as candidate 8" (`impl/review-day2` 77c3147b0); in candidates 8 to 10, installed with candidate 10 on the night of 2026-12-14. One later-candidate item in the review's last section |
| `restore-bright` | Restoration refused on a well-exposed stack ("near clipping") | 55726ebd8 | a finding; round 1 reviewed ACCEPT WITH FIXES, round 2 (an evidence gate of mass 12) not reviewed; code not merged. `restore-gear` took the other route (a stored fit for short stacks) |
| `gate-windows` | Windows-first offsets for the default four-shot gate | 47650b6d8 (the flip); records 6b93fa99a | six review passes, the last "fit to install" (`reviews/gate-windows.md`); default on since the owner's yes of 2026-12-12; candidate 4, installed with candidate 5; on main. Final timing of 2026-12-13 (16:40 to 16:47): 12 GPU cells complete, 10 CPU cells not run for memory (state section) |
| `rig-day2` | Rig recovery, the final build, the rest of the acceptance, the settle curves, the owner's hold | 21c166ed2 (records on main from 636daf3ab and this branch) | done: every case of the acceptance run; d2 and d3 failed, were fixed in `camera-safe` and `hold-state`, and passed on re-test |
| `hold-picture` | What a heating hold is worth in a finished picture | 7e7716094 | done; NOT independently reviewed |
| `step-gap` | Whether a coarser step leaves thin structures soft between planes | 20077dd99 | done; NOT independently reviewed |
| `matched-fusion` | Plan steps 3 and 4, first round: P1, F1, F2 on green | 3dc8bcaa9 | CLOSED, "not now"; reviewed twice (`reviews/matched-fusion.md`); code not merged, record on main (`matched-fusion.md`) |
| `review-camera` | Review of `camera-safe` | d0878d38d | three passes (`reviews/camera-safe.md`) |
| `review-day2` | Review of `hold-state` | 77c3147b0 (day 2 f57e2cab0) | seventeen readings (`reviews/hold-state.md`); fixes a6453a463 and 79205455e on main; the last verdict "fit to install as candidate 8" |
| `review-restore` | Review of `restore-bright`, round 1 | ae68dee7b | ACCEPT WITH FIXES |
| `review-gate` | Review of `gate-windows`, rounds 2 to 5 | 88481bf50 (day 2 14776554e) | round 2: the gate ACCEPT, the two downstream fixes REWORK; round 3: ACCEPT; fourth to sixth passes on the one-render rework, the build identity and the flip; sixth: "the tip is fit to install" |
| `review-fusion` | Review of `matched-fusion`, two passes | f2209cb9d | the first harness not fit; the repaired harness sound with limits; F-A fails; matched fusion not worth engine work now |
| `capture-fixes` | Error correction went off on a late checker; Start refused only after the warm-ups | 58de44949 | reviewed ACCEPT WITH FIXES (fix f5183c0c7), the rework agreed (`reviews/capture-fixes.md`); candidate 1; on main, installed; rig-checked on night 3 (items 1, 2, 4) and night 4 (item 4) |
| `review-capture` | Review of `capture-fixes` | 9cbc5cd98 | ACCEPT WITH FIXES; second read "mergeable" |
| `restore-gear` | R1: the restoration without a cliff; short stacks on a stored, screened fit; then R3 | 785649051 with 883a319ed (candidate 2); lane 4625da459 | five review passes; the stored fit default on since 2026-12-11, on main, installed. Round 7 (`STREHL_RESTORE_JOINT_CHANNELS`) and R3 (`STREHL_RESTORE_TARGET=aperture`, code 0feb039fe), both off, **code on the branch, not on main**, neither reviewed. R3 parked on the owner's "i prefer today's in both crops". Records on this branch |
| `review-gear` | Review of `restore-gear`, five passes | 327727684 | fourth pass: mergeable and installable; fifth pass: the beetle (n1 the only still stack) |
| `frame-blur` | Frames smeared along one direction: a detector, the cost, the cause; a report behind a switch | 53b14a481 (rounds 9 to 13) | rounds 1 to 8 reviewed (merge behind the switch); rounds 9 to 13 (a short band, "off is nothing", stored wording) reviewed in `impl/review-blur` 256f4b936; in candidate 8; off (`STREHL_FOLLOW_SMEAR`); its default-on conditions still partly met |
| `review-blur` | Review of `frame-blur` | 256f4b936 (sixth pass 409c7a2d6 on main) | every frame of n2 to n4 smeared, not a share; merge behind the switch; the furnace result stands with stated limits; rounds 9 to 13 reviewed for candidate 8 |
| `rig-night3` | Night of 2026-12-11/12 on `impl/rig-day2`: candidates 1 and 2 installed, the hold and checker cases, the beetle's four stacks | 2f0375b28 (records) | done: items 1, 2, 4, 5 pass; item 3 not run; a stuck standing-hold record found (fixed in candidate 3); the beetle calibrated and four stacks taken |
| `rig-day3` | 2026-12-12 on `impl/rig-day2`: candidate 3 and its hold cases; candidate 5 (PC); the memory question | 2f0375b28 (records) | done: item 1 the refusal gone with one gap (fixed in candidate 7), items 2 and 3 pass; item 4 moved to night 4 |
| `rig-night4` | 2026-12-13 on `impl/rig-day2`, under the rig-day3 brief and ledger row: candidate 7, the hold recheck, the smear blocks, item 4 | 2f0375b28 (records) | done: the hold recheck passes; the smear result reviewed "stands, with stated limits" (`reviews/frame-blur.md`, sixth pass); item 4 ran with no retake |
| `expose-long` | Plan rank 3: 3.2 s at step 20 against 1 s at step 9 on today's build; a planner change behind `plan.exposure` | c7d1263f7 (reviewed 89b2e77dd, follow-up f0b5a15cf) | measured: level detail, noise power about 0.70 (the light's share); the old "third" was the old gate. Review `impl/review-expose` 8c6a7cfa7: "The answer stands, with limits." **Code on the branch, not on main** (off). The rung policy waits for the night of 2026-12-13/14 |
| `review-expose` | Review of `expose-long` | 8c6a7cfa7 | stands with limits; detail 1.02 to 1.05 corrected to 0.99 to 1.01; glint loss not visible on display |
| `finish-export` | D5 reduced exports resized in linear light; D2 measured only | ec2fbef6f (reviewed 0c916b651) | D5 stopped, D2 not built (the architect, 2026-12-13). **Code on the branch, not on main** (`STREHL_RESIZE_ORDER`, off) |
| `review-finish` | Review of `finish-export` | e0ef1a822 | "Fit to merge behind the switch: yes." "Fit to offer the owner as the new behaviour: no, not yet." The plan's 6 to 8 % luminance loss is wrong |
| `p2-hits` | P2 photosite hits and dust islands; P3 step 0 | 8624fc673 | parked: `STREHL_SITE_HITS`, `STREHL_GROUND_ISLANDS`, both off; **code on the branch, not on main**; not reviewed. P3 step 0 run; P3 not built |
| `f3-focus` | F3 red and blue at their own focus | cace97928 | parked: `STREHL_COLOUR_FOCUS`, off; **code on the branch, not on main**; not reviewed; three acceptance lines fail |
| `f4-proto` | F4 hairs crossing detail behind them: prototype and crops only | 04f03e49f | closed: F4 not built (not visible at native scale; needs F1, stopped). No engine code; Python on the branch |
| `restore-plan` | The restoration's member-1 fallback (a regression since windows-first) | d3fc5c885 (code 741fca247) | reviewed "Fit to install tonight as part of candidate 9: yes" (`impl/review-plan` 2cf52b74d); in candidates 9 and 10, installed with candidate 10 on the night of 2026-12-14; `STREHL_RESTORE_MEMBER_FALLBACK` on, `=off` for before |
| `review-plan` | Review of `restore-plan` | 2cf52b74d | fit to install; one class of stacks may change (open list) |
| `spot-tool` | A by-hand dust tool in Develop: a click clears a dust dot on the keyed ground | b85dd01e8 | reviewed three times, the last "fit to install, yes" (`impl/review-spot` 02a49a935); in candidate 10, installed on the night of 2026-12-14; no switch |
| `review-spot` | Review of `spot-tool`, three rounds | 02a49a935 | round 1 found the rollback data loss (an older build erased every edit); fixed in round 2 (the dots in their own file); round 3 fit to install |
| `rig-night5` | Night of 2026-12-13/14 on `impl/rig-day2`: candidate 10, the hold with the 900 s settle, ten beetle arms, two smear blocks | 9474e2be1 (records) | done: candidate 10 installed; hold lines passed except Stop during the settle, which released the stand (safe side); fifteen stacks kept (58.9 GB), analyses running. The settle change of 11:46 on 2026-12-13 is in `rig-night4.md`, last section |

Details, from the records:

- **`rr-final`** (`reviews/final.md`). The master is `8a3fde3a...` on the GPU fold, the CPU fold
  and after a forced device loss. On the demo host, a hold removed from the list while it is applied
  is still released: at capture end, on cancel, after a host kill (about 2 s later, by the watchdog
  helper) and in "Measure this hold" (tests 010452a63). A graceful Ctrl-C stop was not tried. The review
  covers `ctl`, `c8c` and `p4c`.
- **`accept`** (`accept.md`). With every switch off there is no measurable render cost on either fold or
  stack. Part B's first reading of +1.3 % on the scarab's GPU render pass was withdrawn on re-timing
  (before 34.20 s, after 33.97 s; the probe read-back first blamed moves 0.5 to 0.7 s between runs). The
  per-group record is written after the render pass. The desktop's update stage grew by about 0.15 ms a
  frame (flight 0.45 to 0.51 ms before, 0.61 to 0.72 ms after; plan 0.69 against 0.82 ms); the
  smoothness gate passes; the cause is not found (ruled out: the snapshot clones, the inspector's scroll
  area, the new per-frame polls, the strip's second layout); the next step is a sampling profiler. For
  information: the exact assembly costs 2.3 times the render pass and stays off.
- **`rig-night`** (`rig-night.md`, `rig-session2.md`). Session 2 passed a1, a2, b1, b2, b3, c1, c4 and
  d1; d2 failed (the camera faulted after the host kill); e was partial; the rest was not run that night.
- **`rig-day2`** (`rig-day2.md`). e, c3, g, f, c2, g2 and d4 passed; d3 and d2 failed and passed on the
  re-tests of the fixed builds (696f7c774, then 9b60eddc4). Also measured: a dense stack (151 planes at
  step 4), two settle curves after a furnace run, a held and a furnace-running stack for `hold-picture`.
- **`integrate`** (`integration.md`). Day 1 closed at bb14d439c: host tests 184 (both configurations),
  desktop 1813, the product stack's master `8a3fde3a...`; the full check set (CLI 606 passed plus the base
  line's 13 private-corpus failures) ran at 80907831b. Day 2 at 9b60eddc4 (code 9f312011b), the installed
  build: host tests 214 in both configurations (one known wall-clock test failed once at 4.05 s against
  4 s and passed on reruns), desktop 1817, clippy and fmt clean, the Pi and Linux builds without warnings;
  the engine unchanged (master `8a3fde3a...` at 625fc01b4). MEASURED.
- **`pair`** (`pair.md`). Not independently reviewed. One subject; a second is owed. Control (c) was not
  run: the quarter-shutter RAWs no longer exist.

Specification files are in `docs/proposals/2026-12-image-quality-frontier/`. Each lane's brief is in `briefs/`
(later lanes were briefed in their prompts).

## For the owner on 2026-12-13

(Evening of 2026-12-13: superseded by "For the owner on the evening of 2026-12-13" above.)

### Decided from the night of 2026-12-11 to 2026-12-13

1. **Short stacks are restored on a stored fit** (the owner's yes on the night of 2026-12-11; default on,
   installed with candidate 2).
2. **The four-shot gate reads each group's own windows first** (the owner's yes about 11:40 on
   2026-12-12, accepting first renders 11 to 18 % slower on the CPU fold; default on, installed with
   candidate 5).
3. **The hold fix on the rig and the smear test after 02:30 with the beetle left as it is** ("sure" and
   "yeah", 2026-12-12; `rig-day3.md`, `rig-night4.md`).
4. **Candidate 7 to main** (the root, 2026-12-13): installed on both machines, rig-checked, on main as
   ad23627cc.

### Open on 2026-12-13

Each with its evidence label and source.

1. **What smears the beetle's frames: the furnace, reviewed "stands, with stated limits".** Rig night 4
   shot blocks of 8 to 24 groups at one focus on the beetle (`rig-night4.md`, Part 3). The independent
   review re-measured the kept blocks from the RAWs (`reviews/frame-blur.md`, "Sixth pass", on
   `impl/review-blur` 409c7a2d6). Established, in the reviewer's words: "On night 4, turning the furnace
   on smeared every frame of the beetle badly, twice, and the frames came back sharp about 10 minutes
   after it stopped. With the furnace held off, the PC's load and the lamp made no difference." MEASURED:
   128 of 128 frames shot with the furnace running are deeply soft (Qa 0.37 to 0.40 against still
   frames); by a point measure the image moves about 7 photosites along about 87 degrees (near the
   sensor's y) during each exposure. Nothing is built on it. The review's limits:
   - Three running periods only: a one-minute natural call, one run the lane forced, and a natural call
     the lane then forced. The set-point change, burner, blower and warm air coincide: burner against
     blower against air is not shown, nor stand against pinned specimen (block R was not shot).
   - 79 of 824 frames are soft with the furnace idle for over 12 minutes, 36 of them in block A3, 53
     minutes after the last run. Unexplained (MEASURED / UNVERIFIED).
   - "Still from about 10 minutes" rests on two series and one point; the boundary lies between 8 and 12
     minutes. The reviewer would defend waiting 15 minutes after the furnace last ran. "Worst 5 to 8
     minutes after the stop" is suggestive only (one series).
   - The rig record's 72 degrees is an artefact of a spectral fit outside its range for smears this long.
     Both nights smear close to the sensor's y axis; direction does not separate their causes. This
     withdraws the disagreement with lane `frame-blur`'s 93 to 95 degrees.
   - The furnace is the leading candidate for night 3's n2 to n4, not proven: night 3's call times are
     inferred, and A3 shows a mild softness without it. Lane `frame-blur`'s last word on the cause
     ("cannot be told; the onset fits furnace activity", ARGUED) stands for night 3.
   - The rig lane's reference was C7's first group only, about 1 % low against all of C7; where "still"
     lies is uncertain by about 0.03, and the mild verdicts sit inside that.
   - The report (`STREHL_FOLLOW_SMEAR`) spoke on F-on 2 (20 of 24 planes) and was silent on C7 and F-on 1
     (8 planes each, under its 16-plane floor) and on item 4 (40 planes). The other blocks were deleted
     before a replay, block A among them. It is built for the running furnace, not for a mild post-run or
     idle softness, and does not clear one.
   - For the owner: the heating hold settles 120 s; the reviewer would defend 15 minutes after the furnace
     last ran. Which to use is the owner's choice.
2. **The beetle story as the reviews leave it** (`reviews/frame-blur.md`; `frame-blur.md`, round 3).
   Not "15 to 23 % of frames smeared in three stacks": every frame of n2 to n4 is softer along y than
   n1, 358 of 392 under the still range on an absolute measure (MEASURED); the lane's detector catches
   0.44 of them. A continuous vibration whose strength wanders, not independent events (ARGUED from
   MEASURED). Retaking the better of two whole groups recovers 0.10 / 0.03 of the loss, as a random pick
   does (MEASURED).
3. **The smear report's default.** Its conditions are only partly met (`reviews/frame-blur.md`, third to
   fifth passes; night 4): silent on one still 40-plane stack under load, not on three stacks of 16 planes
   or more on two subjects; it spoke on a 24-group furnace block at one position, not on a stack shot
   just after a furnace call; it keeps up under load (no check past 15 s live; replay 0.41 s a plane
   median, the smear measure 0.016 s). Not met: the line does not stay with the capture in the library,
   the desktop and the render use different rules, `finals` is not taken from the groups the stack uses,
   and a stored record is not checked against the capture's current planes.
4. **The live-view stillness recorder registered almost no frames**: 1 of about 125 a run on the
   beetle's setae, so it cannot tell still from shaken there (`rig-night4.md`; MEASURED).
5. **Block R, a rigid surface, was not shot.** Nothing but the beetle is reachable by focus; a slide swap
   needs the owner's hands. Stand against specimen stays open (`rig-night4.md`).
6. **The late-retake seam was not checked.** No retake happened in item 4's 40-plane stack under load,
   and a requested retake of a passing plane is skipped by design ("its newest try passed"), so no seam
   could be made (`rig-night4.md`, item 4; MEASURED).
7. **The hold, after candidate 7.** bb1378353 (a silent check puts the hold on again with a full
   settle, by its `on_fail`; and the review's four points) was reviewed "fit for a later candidate"
   (`impl/review-day2` 3249d2adb) and is not integrated; its author is on the review's open points
   (`impl/hold-state` f2a4cec86, not reviewed). The fourteenth reading's open points: a failed release
   reads as a lost desktop; 81.9 s to the first shot when the check is dead; the unconfirmed path is now
   dead code; a release can come before a later refusal.
8. **Restoration round 7** (`STREHL_RESTORE_JOINT_CHANNELS`, off by default; outcome "change nothing";
   stopped) is on `impl/restore-gear` a9954a254 only, not on main and not independently reviewed. The
   root decides on it (`integration.md`, "Candidate 7 for main").
9. **The week's cost on a capture's first render** against the 2026-12-09 build is not measured on an
   idle PC. One cold GPU render each, other lanes possibly at work, read 41.0 s and 50.6 s (state
   section). The tip's first-render timing is incomplete (8 of 24 renders).
10. **The stored restoration fit's limits** (`docs/ARCHITECTURE.md`; `restore-gear.md`): one subject and
    one lens; the screen's limits fitted to that subject; the stored value 5 to 13 % above the DERIVED
    physical cutoff; f/5.6 not tested against the screen; R1's sweeps (S1, S2) not run; the record lives
    in the engine cache, not with the capture; `strehl session` has its own empty store.
11. **Windows-first leftovers** (`gate-windows.md`; `reviews/gate-windows.md`): the capture checker
    journals the witness only, so a capture's first render pays the windows estimator; skipping the
    witness rerun where the offsets did not change (490 of 514 groups) is not done.
12. **The capture-fixes end wait** can reach about 6 minutes at a stack's end when checks are behind
    (`capture-fixes.md`, 9.4; DERIVED); not seen on the rig.

Carried from the day-2 list below, unchanged: 2 (the longer exposure), 4 (the step), 8 (a PC crash
leaves the heater at 15 °C), 9 (matched fusion, closed "not now"), 10 to 18. Item 5 (the furnace) now
has night 4's reviewed result (item 1 above). Item 3 (the restoration's eight-tile cliff on the scarab) is
softened: a stack that falls under eight tiles is now restored on a stored fit.

**Closed since day 2:** day-2 item 1 (the default gate: decided, default on); item 6 (error correction
goes off only when the checker is silent for 60 s; rig night 3, item 4, went off 86 s after the desktop
closed, and night 4's loaded 40-plane stack kept it on); item 7 (Start with no desktop is refused at once:
rig night 3, item 1); the smaller point on a takeover's restore token (the fifth to eighth hold readings).

## For the owner at the review after step 2

(2026-12-13: superseded by "For the owner on 2026-12-13" above; kept as day 2's lists.)

### Decided on 2026-12-11

1. **The heater is held during every capture.** The owner's words, relayed by the root: "definitely hold
   heater during every capture". Built as the standing hold above (`rig-day2.md`).
2. **The owner prefers the render that uses all four shots**: he preferred the windows-first side in
   the A/B crops of 2026-12-11 (relayed by the root; no record holds the owner's words; the crops are in
   `gate-windows/`).
3. **The code is on main and the build stays installed.** The root landed it (8eb96da28) and left the
   build installed under the owner's standing permission, after the rig re-test passed.

### Open

Each with its evidence label and source.

1. **The default four-shot gate.** Windows-first (the default gate reading the windows estimator) is
   sound and accepted, behind its switch, off byte-identical. On 1 s stacks, end to end with the
   restoration on: detail 1.020 / 1.059 / 1.124 of today's in the first three rings and noise power 0.39
   to 0.57. The restoration's tiles and decision equal today's on eight stacks. Lateral colour judged in
   camera colour is better on the 1 s stacks (B5 red 0.04 / 0.09 px at mid-field / corner down to 0.01
   / 0.03) and within 0.03 px elsewhere; in output colour it is a wash (worst, case g's red 0.22 px
   worse at the corner with blue 0.15 px better). MEASURED by the lane, VERIFIED by its review
   (`gate-windows.md`, round 3; `reviews/gate-windows.md`, "Second pass"). Not a default yet: (1) it
   borrows today's restoration plan by running today's whole path first, about a second render, and the
   lane is making it one render; (2) a rule 51 timing is owed; (3) then the owner's word. Today's witness
   reads 1.28 to 1.32 times too high and refuses good groups.
   - **A finding, and its own open point:** today's lateral-colour refinement measures on single-shot
     demosaiced planes, which already copy green, so it has been cancelling most of the shipped profile's
     correction (red -465 ppm; the net applied correction about -36 ppm on B5). Harmless for those planes;
     the few truly assembled planes of such stacks are left nearly uncorrected, about 1 px at mid-field
     (MEASURED by the lane and the reviewer, agreeing with the profile; the 1 px DERIVED, not
     inspected). The reviewer's earlier lateral-colour objection is withdrawn: it was measured in output
     colour, which mixes channels.
2. **The longer exposure.** At equal capture time the 3.2 s arm has level detail only with the restoration
   off on both arms (1.01 to 1.04 over both pairs). The restoration is refused on 3.2 s scarab stacks for
   lack of unclipped evidence: mass 4.5 against a threshold of 12 (`restore-bright.md`, round 2, not
   reviewed). The pair's "a third of the noise" was mostly the 1 s arm's groups folded as one shot: once
   every group is assembled the 3.2 s arm carries 0.72 to 0.77 of the noise power, about the light's 0.7
   (`pair.md`, "The exact assembly"; MEASURED). C1 as built cannot lengthen at base ISO (plan section
   14.1). A second subject is owed.
3. **The restoration's decision is fragile on the scarab.** Every 1 s render ran on exactly 8 tiles, the
   minimum, and the evidence mass of those stacks is 11.1 to 11.4, just under the proposed 12
   (`restore-bright.md`; MEASURED).
4. **The step.** Step 20 keeps thin structures within 3.4 % at the worst phase; the 5 % line is crossed
   between step 20 and step 40; the measured-step rule is about twice as careful as 5 % needs (DERIVED)
   (`step-gap.md`; not independently reviewed).
5. **The furnace.** In its first two minutes it costs 5 to 12 % of mid-band detail; in its steady phase a
   1 s frame keeps only 0.12 to 0.18 of it. After it stops the detail is back within 5 % in 2 to 5 minutes
   and within 2 % in 18 to 28 (two runs, one position; cause not established). A stack in its first two
   and a half minutes kept 96 % of mid-band and 91 % of the finest detail (`rig-day2.md` part 3,
   `hold-picture.md`; MEASURED). The hold's settle of 120 s covers the 5 % level only.
6. **Error correction goes off when the desktop's checker is late on a loaded PC**: once, by 1 to 2 s
   against the host's 15 s limit, with highlight groups queued ahead of a base group (`rig-day2.md`, step
   8; the load as the cause UNVERIFIED). Error correction is also off for a capture with no desktop open.
7. **Start with the desktop closed is refused only after the camera's warm-up** and the lamp, though the
   host knows at Start that no desktop runs the hold (`rig-day2.md`; MEASURED; VERIFIED in code).
8. **A PC crash during a capture leaves the heater at the hold's 15 °C** until Strehl is started again:
   the thermostat offers no timed hold (`rig-day2.md`; ARGUED; the thermostat's service read MEASURED).
9. **Matched fusion: not now** (lane closed). The cheap arm A8 was dropped. The full arm with the
   noise-limit gate fails criterion 0 on the repaired harness: flat 0.95 against a bar of 0.85 and an
   oracle of 0.70, rough 1.34, dim 1.09, unequal planes 3.11. On the plant, true plane variances fix the
   unequal row (3.11 to 0.88); true depth helps dim (1.09 to 0.77) and rough (1.34 to 1.20) but hurts
   flat (0.95 to 1.13). A perfect estimator takes about 30 % off the finest band's error, a third of its
   noise power, not half. P1 (one level per plane) works on both folds behind its switch. Later only
   depth-guided, after the depth product and the plane variances exist and a real subject is shown to
   hold enough noise-limited fine detail (`matched-fusion.md`, "Conclusion" and round 3;
   `reviews/matched-fusion.md`; MEASURED on a plant).
   - **The injected noise model reads about twice too high for the lifted planes**: on real stacks the
     typical lifted coefficient reads 0.43 to 0.61 of the noise unit; the in-focus mean of 32 to 70 comes
     from a tail of edges and glints (`matched-fusion.md`, round 3, question 1; MEASURED). The
     restoration's gate reads the same injected model, so it may be affected too (ARGUED, not measured).
10. **The desktop's update stage grew by about 0.15 ms a frame**, cause not found (MEASURED, `accept.md`):
    rule 51 asks for the owner's acceptance or a profiler round.
11. **The exact assembly (P4)** is off: it cuts noise but measures softer after the restoration, which
    gates on one frame's modelled noise.
12. **C1** cannot lengthen an exposure at base ISO (plan section 14.1).
13. **D1 beyond holes:** pixels on glint rims change by at most one eight-bit code, not visible
    (`accept.md`).
14. **The ground key and dim violet glints (D1):** a key by connection to the ground is a new item.
15. **The lamp check in every calibration (C5):** built, off by default; it adds twenty frames.
16. **Plug holds made in the UI** can address any plug of that model on the network, for up to 24 h.
17. **The captures kept on C:** about 221 GB (top section), to keep or delete.
18. **Five leftover demo-host processes** from the c8a review (IDs 82716, 82684, 76932, 69404, 31332) wait
    for the owner's word; two used about two thirds of a processor each on day 1 (`accept.md`).

Smaller open points: the stillness probe's text never says when the engine refused a member
(`reviews/final.md`); `demoted_noise::folded` is still a process-wide map, behind a default-off switch;
"Measure this hold" gives a false "worse" on the control's short arm in session 1's re-read
(`rig-session2.md`); the unexplained shake at 01:09 to 01:13 on 2026-12-11 (`rig-night.md`); X1's stated
limits (the heartbeat counts only CPU work, so a healthy render slowed by a slow disk can be wrongly
called stalled, and it cannot see a hang that keeps spinning; `reviews/x1.md`); on a hold takeover the
first desktop's restore token is never run (`reviews/hold-state.md`; the owner's script releases to Heat
21 °C whatever the token, ARGUED from `rig-day2.md`); an extension tube fools a probe record's "same
conditions" test; capture is about 40 % slower per plane when the PC is fully loaded (one observation);
the owner's `capture-lens-memory.json` had its lamp times rewritten by test instances on 2026-12-10 and
corrected by the root.

Closed on day 2, from the day-1 list: the rest of the on-rig acceptance (run, with d2 and d3 fixed and
re-tested); the host that left a faulted camera on (`camera-safe`); the desktop dying with a hold applied
(its watchdog releases in 7 to 12 s, MEASURED three times, and a lost hold can be released or dismissed);
managed power lost at a host restart (now kept; whether error correction, the plan step and the subject
survive was not re-checked); "the install waits for the owner" (installed). The furnace and the rendered
pair are carried forward in items 2 and 5.

## The contract for every lane

1. **Read first:** `AGENTS.md` of this repository (binding, including the list of sources never to
   open), then your item in its specification file, then the records it cites if you need them. The
   specification is the authority. Where it is wrong or cannot be met, say so in your record and take
   the conservative reading. Do not widen your scope.
2. **Your tree.** The root has made you a git worktree at `C:\strehl-scratch\impl\wt\<lane>`, on a
   branch named `impl/<lane>`. Work only there. Your shell starts in the main checkout
   (`C:\dev\blog\death-of-software\projects\strehl`) and returns to it between commands, so begin
   every shell command with `cd /c/strehl-scratch/impl/wt/<lane> &&` (or use `git -C` and absolute
   paths), and read and edit files only under your worktree's path. Never change a file in the main
   checkout. Commit with scoped commits (`git commit -F <message file> -- <paths>`; never `git add
   -A`). Never push, never merge into `main`, never touch another lane's branch. The root merges. Your
   brief is `experiments/frontier-impl-2026-12-10/briefs/<lane>.md` in your worktree.
3. **Switches.** Every new behaviour sits behind a switch that is off by default, and off is
   byte-identical to the commit you started from: prove it with the master's SHA-256 on at least one
   stack, GPU fold and CPU fold (`STREHL_GPU_FOLD=off`), wherever your change can reach the engine. The
   exceptions are the bug fixes the plan names as such (D1, C6, X1).
4. **Evidence.** Every claim comes with the command actually run and its exit code. Labels: MEASURED,
   VERIFIED, DERIVED, ARGUED, UNVERIFIED. Controls first: before a gate, a test or a metric is
   trusted, show an input that makes it fail.
5. **Builds and tests.** Never `cargo -q`. Use `--locked`. Look for "Compiling" to know the edited code
   was built. Capture the exit code before any output filter. For each crate you touch: its tests,
   `cargo clippy --locked -p <crate> --all-targets --no-deps -- -D warnings`, `cargo fmt -p <crate> --
   --check`. Set `CARGO_BUILD_JOBS=8`: other lanes are building beside you.
6. **The machine.** The owner's Strehl window is running (process `Strehl`; it is the capture
   receiver). Never close, restart or attach to it, and never kill a process you did not start. No
   installs. No performance timings: the `accept` lane runs them alone.
7. **The rig.** No lane touches the camera, the lamp, the heater or the capture host on the Pi,
   except the `rig` lane. Host code is tested with unit tests and the fixtures in the tree.
8. **The GPU.** One GPU job at a time across all lanes. Before a render or a GPU test:
   `mkdir C:\strehl-scratch\impl\locks\gpu.lock` (it succeeds only when free), write your lane's name
   into `owner.txt` inside it, and remove the folder when the job ends, also when it fails. If it is
   held, wait and try again every 30 s. If it is older than 45 minutes, report that to the root
   instead of breaking it.
9. **Data.** `D:\StrehlCaptures` is the owner's library: read only. The round's kept test stacks are in
   `C:\strehl-scratch\frontier\caps`: read only too (`captures.json` there and
   `experiments/frontier-2026-12-10/rig.md` say what each is). Isolate alignment maps with
   `STREHL_WARPMAP`; never write into a capture folder. Scratch goes in
   `C:\strehl-scratch\impl\<lane>\` and nowhere else; delete it before your final report (one explicit
   `Remove-Item -LiteralPath` per folder) and keep what the record cites inside the repository. Leave
   your worktree's `target` folder; the root removes it after the merge.
10. **Desktop work** is exercised in the real UI with the control helper (`docs/desktop-control.md`,
    `scripts/strehl-control.py`, its `screenshot` command), in an instance you start from your own
    build, never the owner's. If a second instance cannot run safely beside the owner's, say so and
    stop there. The owner's taste: square, ruled, instrument character; no generic rounded look;
    smoothness matters and is measured.
11. **Equipment features** have an automatic path, a by-hand path with no driver, and nothing that
    assumes a piece of equipment a user may not have. Nothing of this house's set-up is named in the
    product.
12. **Additive interfaces.** Journals, settings and report files gain fields; existing fields are not
    renamed or removed. Other lanes are adding fields beside yours, so keep each change small and
    local, and describe every new field, switch and public function in your record so the lanes of
    the next wave can use them.
13. **Your record:** `experiments/frontier-impl-2026-12-10/<lane>.md`, committed on your branch. What
    was built (files, switches, defaults), the commands and their results, the specification's
    acceptance lines with pass, fail or not run for each, what is not done and why, risks. Plain
    words, short sentences.
14. **Your final message to the root:** at most 200 words. Worktree path, branch and head commit;
    acceptance lines passed, failed, not run; anything that needs the architect's decision. No file
    dumps.
15. **Decisions.** A design choice inside your item: make it and record it. A choice that changes
    what the owner sees, a default, a file format or another lane's code: do not make it; put the
    question in your final message.
16. **Shell.** Windows 11, PowerShell and Git Bash. Write scripts and commit messages to files; do not
    rely on heredocs with apostrophes. `python -X faulthandler` for native crashes.
