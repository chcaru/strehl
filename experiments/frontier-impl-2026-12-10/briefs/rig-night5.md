# Brief: rig session 5, the night of 2026-12-13 to 14 (rig lane)

The owner said "yep" on 2026-12-13 to: "Run tonight's rig session after 02:30 (install the next build
with the ladder fix, the short hold check, about 57 minutes of beetle captures, the furnace forced on
briefly, heater put back to 21 C at the end)?" The house is still from about 02:30. The beetle is on the
stage as it was left. Record: `experiments/frontier-impl-2026-12-10/rig-night5.md` on `impl/rig-day2`.

Standing rules, unchanged: the timed restore armed before anything is switched and able to cut the
camera's plug; the camera never left on, on any path; lamp off when done; heater as found (Heat 21) and
no hold at the end; never print the hold's commands or anything from the pairing file; the owner's
settings, hold files, lens memory and store of fits byte-equal at the end (the Pi's `holds.json` now
carries `settle_s` 900, which is the owner's choice and stays); stop only processes you started, plus the
receiver restart and desktop close that an install needs.

## 1. Install

Install the candidate the root names in its message, on the Pi and the PC, by candidate 7's steps unless
the integration record (`integration.md` on `impl/integration`) says a step differs. As of the evening of
2026-12-13 that is candidate 10: the desktop package in `C:\strehl-scratch\impl\integration\c10\package\`
and the Pi payload in `...\c8\pi\` (the capture host is the same in candidates 8, 9 and 10). The
fallbacks are candidate 9 (`...\c9\package\`) and candidate 8 (`...\c8\package\`), with the same Pi
payload. Keep the rollbacks. First connect, one smoke plane received and deleted by id. If the install
fails, roll back to candidate 7 on both machines, restore, and stop.

Candidate 10 adds a tool to Develop that stores cleared dust dots in a file of its own beside a
photograph's edits. Do not open, edit or export any photograph of the owner's library to try it; the
reviews exercised it on scratch copies.

## 2. The hold, checked as the owner will use it (short)

What the reviews left to the rig, and nothing more:
- The deploy is not blocked by a stale released standing record (night 4's trap), and is refused while
  a stand is applied or being applied. A refused deploy changes nothing.
- A stand goes on and the state shows the 900 s settle counting down. A Start pressed during the settle
  takes the stand over and waits the remainder; Pause does not count; Stop during the settle stops at
  once and leaves the stand as it was.
- The real thermostat's check times, over at least six reads.
- At the end of section 3, the stand is released and the thermostat reads Heat 21.
- If time allows at the very end (section 5): one Start with no stand, the owner's ordinary path.

Anything that could leave the heater held, or a stack called held that was not: stop the captures,
restore, and report. Other oddities are noted and the session goes on.

## 3. The captures, under one standing hold (about 45 minutes after the settle)

Every frame is kept (rule 55): no stack is deleted, scored-and-deleted or thinned tonight. Captures go
under `C:\strehl-scratch\impl\rig\caps\night5\`, each named in `captures.json` with its arm (A1 and so
on). The cap is 90 minutes from hold-on, so with the 15 minute settle there are 75 minutes: watch it.

All: f/8, ISO 100, four shots, the owner's error correction, the beetle's span 62 599 to 62 878, back to
back.

1. A1: 1 s, step 9, 32 planes, no rungs (3.8 min)
2. B1: 3.2 s, step 20, 15 planes, no rungs (4.0)
3. C1: 3.2 s, step 23, 13 planes, 4 x 0.4 s rung on every second plane (4.0)
4. D1: 5 s, step 20, 8 planes 62 669 to 62 809, 4 x 1.6 s rung on every plane (4.4)
5. C2: as C1
6. B2: as B1
7. A2: as A1
8. D3: 5 s, step 20, the same 8 planes, 4 x 1.6 s rung on planes 1, 3, 5, 7 (3.7)
9. A3: as A1
10. B3: as B1

If the night is short, drop 9 and 10 first, then 5, then 8. The least that answers is 1, 2, 3, 6, 7.
Note the furnace's state before and after each stack from the thermostat (it should be off throughout),
and anything else that moved (PC load, doors, the lamp's time on).

## 4. The smear report's two blocks (about 15 minutes, after the stand is released)

For the default-on case of the "moved while shooting" report, as on night 4 and by night 4's method:
- one 8-plane stack at 1 s, step 9, with the furnace forced on while it is shot (on for under 6 minutes);
- one 8-plane stack of the same plan started 5 to 8 minutes after the furnace stops.
Frames kept. Replay both afterwards with `STREHL_FOLLOW_SMEAR=on` and quote the lines; a live switch is
not needed.

## 5. If time allows: the owner's ordinary Start

One capture (A's plan, 8 planes) with no stand: the hold goes on, the 15 minute settle is shown and
counted, the first shot follows it, the hold is released at the end, Heat 21 reads back. Skip this if it
would run past 05:00.

## 6. Read-back and hand-back

Plugs off, camera off, lamp off, Heat 21 and idle, no hold, no alert, camera settings as found, the
owner's files byte-equal, the timed restore stopped, only the owner's receiver running, the candidate
left installed. Do not analyse the captures: the lanes read them tomorrow. Reply with SendMessage to
main, at most 200 words: what was installed, each hold line passed or failed, which captures exist with
sizes, what was dropped and why, the read-back, and the free space on C:.
