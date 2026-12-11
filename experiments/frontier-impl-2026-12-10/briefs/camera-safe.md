# Lane camera-safe: the camera's power is cut when the host dies or the camera stops answering

Worktree `C:\strehl-scratch\impl\wt\camera-safe`, branch `impl/camera-safe`, from e74f4a401. The contract
in `../README.md` ("The contract for every lane") applies in full. Software only: no rig, no Pi, no
owner's install.

## Why

On 2026-12-11 an acceptance line killed the capture host during a RAW download. The camera stayed
powered and faulted for five hours ("USB write failed: -7" on every connect), because nothing on the
rig could cut its power. The owner's word: "never leave the camera on like that." Read
`../rig-session2.md` (case d2) and `../reviews/final.md` first, then the hold and watchdog code that
lanes c8a, c8b and linux wrote (their records are in this folder).

## What to build

All of it is part of what "managed power" already means (the host owns the camera's plug). No new
setting. With managed power off, or no plug configured, behaviour is byte-for-byte today's and no plug
is ever called: prove that with a test.

1. **The host dies.** The same watchdog path that releases holds after the host's death (the helper
   process, and the timer unit on Linux) also switches the managed camera plug off, and the lamp's
   plug if the host manages one. State the delay you measure.
2. **The camera stops answering while the host lives.** A connect that fails, or a transfer error that
   does not clear after the retries the host already makes: the host cuts the camera's power, and its
   state says so in plain words. The next connect request powers the camera on and connects afresh.
   At most one automatic power cycle per connect request; it must never loop. A partial RAW is kept as
   today.
3. **The host starts.** With managed power on and no capture running, a camera plug that is on is
   switched off. Say what this does to a by-hand session and whether any existing flow relies on the
   camera staying on across a host restart.
4. **No managed plug.** The host cannot cut power. Check that the desktop and the phone page then say
   plainly that the camera is not answering and must be switched off and on by hand; add the words if
   they are missing.

## Proof

- Failing input first: each new test fails on e74f4a401 for the right reason, then passes.
- Demo host with the test plug fixture: host killed, plug-off call seen; a planted camera fault, power
  cut and the state text; managed power off, no plug call at all.
- A kill during a planted RAW transfer (demo), since that is the case that happened.
- Linux: the units still pass `systemd-analyze verify` the way the linux lane ran it; the Pi-config
  build and the Linux cross-build have no warnings.
- Host tests in both configurations and the desktop tests at the base line or better (184 and 184,
  1813). Clippy and fmt clean on the crates you touch.

## Limits

- Generic: nothing of this house's set-up named in the product.
- Do not change what a hold does, the deploy script's safety checks, or any default outside managed
  power.
- Record `../camera-safe.md` with evidence labels. Hand back in at most 200 words.
