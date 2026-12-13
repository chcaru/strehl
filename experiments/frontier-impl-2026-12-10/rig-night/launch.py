"""Lane rig-night4: launch a headless test desktop on the scratch Capture settings.

    python launch.py NAME      session file <scratch>/desk/NAME.json, catalog <scratch>/desk/projects-NAME.json
"""
import os
import pathlib
import subprocess
import sys

name = sys.argv[1]
S = pathlib.Path(os.environ.get('STREHL_RIG_SCR', 'C:/strehl-scratch/impl/rig-night4/s'))
exe = pathlib.Path(os.environ['LOCALAPPDATA']) / 'Programs' / 'Strehl' / 'Strehl.exe'
session = S / 'desk' / (name + '.json')
session.unlink(missing_ok=True)
r = subprocess.run([sys.executable, 'C:/strehl-scratch/impl/wt/rig-day2/scripts/strehl-control.py', '--exe', str(exe),
                    '--session-file', str(session), 'launch', '--capture', '--capture-settings', str(S / 'settings' / 'capture.json'),
                    '--output-dir', str(S / 'out'), '--catalog', str(S / 'desk' / ('projects-%s.json' % name))],
                   capture_output=True, text=True)
print((r.stdout.strip().splitlines() or [''])[-1][:160])
print('launch', name, 'exit', r.returncode, r.stderr[-300:] if r.returncode else '')
