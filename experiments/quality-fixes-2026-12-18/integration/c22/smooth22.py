"""Candidate 22: B = candidate 21's desktop (a scratch copy of c21b's Strehl.exe), N = candidate 22's (a scratch copy
of c22's). A copy of smooth21.py; its text follows.

Candidate 20, step 2 (rule 51, desktop): candidate 19 (B, a scratch copy of `c19\\package\\Strehl.exe` in
`c20\\c19copy`, the same SHA-256; the package's own desktop is never started) against candidate 20 (N,
`c20\\build\\Strehl.exe`, the test build, or C20_N_EXE), as candidate 19's part 2 measured it. Not run until the root
says go; then under the root's quiet.flag.

    python -I smooth20.py <out> --flag-is-mine [cell ...]      cells: capture develop ladder sweep (default: all)

It runs candidate 18's cells through candidate 19's driver (`c19/smooth19.py`, which runs `c18/smooth18.py`), with
only the builds changed: capture (flight fixture) and develop (the harlequin) through scripts/check-smoothness.py,
seven compared pairs and a memory run per arm; ladder (Depth step, registry8, 20 s of redraws); sweep (headless
desktop CPU per position against the stand-in's `wide` subject: the calibration's sweep is where candidate 20's
desktop code changed, `capture-sweep.rs` keeps the sweep curve's width). The start cell and candidate 19's new cells
are not run: they measured candidate 19's three switches, which candidate 20 does not change.

One change to the drivers' environment, for this round's rule on the owner's files: rig-night/launch.py (the sweep
cell's launcher) seeds a test desktop's cache with a copy of the owner's restoration store; this round allows only
the library and the two preset files to be opened. So the launcher is given STREHL_OWNER_LOCALAPPDATA, a scratch
folder holding only a copy of the library (`Strehl\\projects.json`, from c20\\r56\\owner), which its guard reads for
the owner's folders; nothing is seeded. Candidate 18's driver still copies the owner's library to a scratch catalog
for the develop cell (allowed: a copy of `projects.json`).
"""
import importlib.util
import os
import shutil
import sys

C19 = r'C:\strehl-scratch\impl\wt\integration\experiments\frontier-impl-2026-12-10\integration\c19\smooth19.py'
FAKE_OWNER = r'C:\strehl-scratch\impl\integration\c22\owner-local'
os.makedirs(os.path.join(FAKE_OWNER, 'Strehl'), exist_ok=True)
shutil.copyfile(r'C:\strehl-scratch\impl\integration\c22\r56\owner\projects.json',
                os.path.join(FAKE_OWNER, 'Strehl', 'projects.json'))

spec = importlib.util.spec_from_file_location('s19', C19)
s19 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s19)

EXE = {'B': r'C:\strehl-scratch\impl\integration\c22\desk\c21\Strehl.exe',
       'N': r'C:\strehl-scratch\impl\integration\c22\desk\c22\Strehl.exe'}
s19.EXE.clear()
s19.EXE.update(EXE)
s19.s18.EXE = s19.EXE
_env19 = s19.env_for


def env_for(base, switches_off=False, for_launcher=False):
    env = _env19(base, False, for_launcher)
    env['STREHL_OWNER_LOCALAPPDATA'] = FAKE_OWNER
    return env


s19.env_for = env_for
s19.s18.env_for = env_for


def quiet_now():
    """As candidate 19's, without its 02:20 to 06:00 clock window (an old rig session's): tonight the root's
    quiet.flag decides when this runs. The flag must be this run's; the owner must be away."""
    if os.path.exists(s19.QUIET) and not s19.FLAG_IS_MINE:
        return 'quiet.flag (not given to this run)'
    line, ok = s19.s18.idle()
    return None if ok else 'not quiet: ' + line


s19.quiet_now = quiet_now
s19.s18.quiet_now = quiet_now

if __name__ == '__main__':
    args = sys.argv[1:]
    cells = [a for a in args[1:] if not a.startswith('--')] or ['capture', 'develop', 'ladder', 'sweep']
    flags = [a for a in args[1:] if a.startswith('--')]
    sys.argv = ['smooth19.py', args[0]] + flags + cells
    sys.exit(s19.main())
