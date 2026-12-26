"""Lines 1 and 2: card = processor in every value, and with the form off the bytes of main's program.
    python -B mine.py same <subject>              the three windows
"""
import hashlib
import json
from common import *
name, *arms = sys.argv[1:]
OURS, MAIN = PROGRAM, PROGRAM.parent / 'main.exe'
FINEST = {'STREHL_PYRAMID_COARSE_EVIDENCE_FINEST': '1'}
SETS = {'pits': ARMS['pits'], 'pits from 1': ARMS['pits from 1'], 'off': {}, 'haze': HAZE, 'haze from 1': HAZE | FINEST}
w = opened(name)
root = G / 'same' / name


def fold(program, what):
    """The window's folder of numbers, folded on both by `program`."""
    to = root / (program.stem + '-' + what.replace(' ', '-'))
    if (to / 'said.txt').exists() and (to / 'light-card.f32').exists():
        return to
    shutil.rmtree(to, ignore_errors=True)
    line = [str(program), 'window', str(w.folder), '--on', 'both', '--out', str(to), '--filled-by', w.build]
    line += ['--camera', 'ILCE-7CR:100'] if 'pits' in what else []
    for k, v in SETS[what].items():
        line += ['--set', k + '=' + v]
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_') or k in ('STREHL_DECODE_THREADS', 'STREHL_READ_AHEAD_MB', 'STREHL_PYRAMID_WORKERS')}
    r = subprocess.run(line, capture_output=True, text=True, env=env)
    if r.returncode:
        print(name, what, program.stem, 'FAILED', r.stderr[-1500:], flush=True)
        return None
    (to / 'said.txt').write_text(r.stderr)
    return to


digest = lambda f: hashlib.file_digest(open(f, 'rb'), 'sha256').hexdigest()[:16]
with contextlib.nullcontext() if os.environ.get('SLOT_IS_HELD') else held('card = processor, ' + name):
    for what in arms or SETS:
        d = fold(OURS, what)
        if d is None:
            continue
        told = json.loads((d / 'fold.json').read_text())
        ours = [digest(d / ('light-%s.f32' % on)) for on in ('card', 'processor')]
        print(name, what, 'card against processor', json.dumps(told['differ']), ours, flush=True)
        if 'pits' not in what:
            m = fold(MAIN, what)
            theirs = [digest(m / ('light-%s.f32' % on)) for on in ('card', 'processor')]
            print(name, what, "main's program", 'THE SAME BYTES' if theirs == ours else 'OTHER BYTES', theirs, flush=True)
            for f in m.glob('light-*'):
                f.unlink()
        for f in d.glob('light-*'):
            f.unlink()
