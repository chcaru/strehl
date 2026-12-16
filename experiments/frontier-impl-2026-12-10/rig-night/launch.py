"""Lane rig-night4 (made safe after night 7): launch a headless test desktop on scratch everything.

    python launch.py NAME --scratch-local DIR [--source CAPTURE]   (CAPTURE: one of ours, read only, imported)

- Capture settings: <scratch>/settings/capture.json (with the copies of holds.json and the lens memory beside it).
- Library: <scratch>/desk/projects-NAME.json. Results: <scratch>/out. Session file <scratch>/desk/NAME.json.
- Cache, restoration store and warp maps: DIR/strehl/warpmaps. The desktop finds them from its own LOCALAPPDATA
  (`strehl_cli::default_cache_root`; it removes every inherited STREHL_* and sets STREHL_CACHE_DIR to that root), so
  the desktop is started with LOCALAPPDATA=DIR. The cache is seeded with a copy of the owner's restoration store and
  choices, read only, so its renders restore as installed.

Refuses (exit 2, nothing started) when --scratch-local is left out, or any of these locations is missing or lies
inside the owner's areas (scratchguard.py): night 7's test desktop, launched without it, wrote into the owner's
cache and store.
"""
import os
import subprocess
import sys

import scratchguard as G

args = sys.argv[1:]
name = args[0] if args and not args[0].startswith('--') else None
local = None
if '--scratch-local' in args:
    i = args.index('--scratch-local')
    local = args[i + 1] if i + 1 < len(args) else None
try:
    if not name:
        raise G.Refused('REFUSED: usage: launch.py NAME --scratch-local DIR')
    S = G.check('scratch folder (STREHL_RIG_SCR)', os.environ.get('STREHL_RIG_SCR'))
    settings = G.check('scratch Capture settings', S / 'settings' / 'capture.json', kind='file')
    desk = S / 'desk'
    out = S / 'out'
    desk.mkdir(exist_ok=True)
    out.mkdir(exist_ok=True)
    G.check('scratch desk folder', desk)
    G.check('scratch output folder', out)
    local, cache = G.scratch_local(local)
    source = None
    if '--source' in args:   # read only: a capture of ours to import (never the owner's)
        source = G.check('source capture (read only)', args[args.index('--source') + 1])
except G.Refused as e:
    print(e, flush=True)
    sys.exit(2)
exe = G.REAL_LOCAL / 'Programs' / 'Strehl' / 'Strehl.exe'
session = desk / (name + '.json')
session.unlink(missing_ok=True)
env = dict(os.environ)
env['LOCALAPPDATA'] = str(local)   # the owner's hold programs find their files from their own path, not from this
r = subprocess.run([sys.executable, 'C:/strehl-scratch/impl/wt/rig-day2/scripts/strehl-control.py', '--exe', str(exe),
                    '--session-file', str(session), 'launch', '--capture', '--capture-settings', str(settings),
                    '--output-dir', str(out), '--catalog', str(desk / ('projects-%s.json' % name))]
                   + (['--source', str(source)] if source else []),
                   capture_output=True, text=True, env=env)
print((r.stdout.strip().splitlines() or [''])[-1][:160])
print('launch', name, 'exit', r.returncode, 'LOCALAPPDATA', local, 'cache', cache, r.stderr[-300:] if r.returncode else '')
