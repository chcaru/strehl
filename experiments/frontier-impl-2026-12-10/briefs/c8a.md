# Lane c8a: C8, holds (the core)

Your item is specified in `docs/proposals/2026-12-image-quality-frontier/capture.md` under "### C8." Read the whole item, including
the owner's decision at its head. You build steps 1 to 5, 9 and 10. Steps 6, 7 and 8 ("Measure this
hold", the stillness trace, holds kept through a calibration's review) belong to a later lane, `c8b`:
leave clean hooks for them and describe the hooks in your record.

The capture host (`crates/strehl-capture`, on a Raspberry Pi) sequences every capture, whether it is
started from the desktop (`crates/strehl-ui`), the phone page or a schedule.

The owner's condition is the point of the design: it is built for arbitrary set-ups. Strehl knows a
**hold**: something the user names, put into a quiet state before a capture and put back afterwards by a
route the user supplies. No product string, setting name or code path names heating, a furnace or a
thermostat; those appear only as an example in documentation.

What you build:

- The hold entry and its fields (step 1's table), any number of them, empty by default; applied in
  order, released in reverse; the settle wait in the planner's time estimate.
- Routes (step 2): `command` (two programs with arguments, run directly without a shell, on the host or
  on the desktop; a timeout; the first line `hold` prints kept as a token and handed to `release` as its
  last argument and as `STREHL_HOLD_TOKEN`; an optional `check`), `outlet` (a plug of the kind the host
  already drives, see `crates/strehl-capture/src/power.rs`), `ask` (by hand: the user's own line with a
  tick box, and a reminder at the end).
- The host owns the sequence: hold, settle, stack, release (step 3). A desktop-side command is run by
  the desktop when the host asks; with no desktop connected it fails by its `on_fail`, and the Schedule
  dialog says so when the stack is scheduled.
- Commands are defined only in a settings file on the machine that runs them and cannot be created or
  changed over the network; the host's web page and the desktop can enable, disable, test and reorder
  (step 4). Treat this as a security requirement and test it. The journal never holds arguments or
  tokens.
- Release always happens (step 5): at completion, failure and cancel; at `max_minutes` with the capture
  carrying on and the stack marked; when the owning process dies, through a hold record on disk and a
  watchdog outside the capture process (a systemd timer on Linux; a detached helper on Windows and
  macOS), plus a sweep at start-up; retries, then a standing alert with Retry.
- The journal fields (step 9); nothing shown and nothing run with no holds configured (step 10).

Prove, per the item's Acceptance, on a hold that needs no hardware (`hold` and `release` are a script
that writes a file, `check` reads it): every bullet of the first acceptance list. Run what can run on
this Windows machine; build and unit-test the Linux path as far as it compiles here; mark the rest "not
run" honestly. Show a failing input for each test first. The on-rig acceptance belongs to the `rig`
lane; write in your record how it configures a real hold.

Other lanes edit the host's journal and worker and the desktop's capture and rig-settings files beside
you: additive, small, local. Desktop parts: your own instance per the contract.

If the item cannot be finished, the order of value is: the host sequence with the `command` route and
release-always; the watchdog; `ask`; `outlet`; the desktop UI. Stop at a state that builds and passes
tests and say exactly what is left.
