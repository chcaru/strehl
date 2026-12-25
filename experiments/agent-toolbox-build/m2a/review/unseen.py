"""Second reading. Tools whose telling branch the two made patches never reach: does `put` change one, and say nothing?

    python -B unseen.py SCRATCH

EXPECTED, typed before it ran:
 - branches on a value, on the size, on an argument: the same numbers. A typed number moved into the brackets keeps its value
   there, whatever branch it stands in; the patches are not what carries that.
 - a name typed in one branch only, and asked for in another (`bound`): changed in silence, since the handle gives it always.
 - a constant that is changed through `globals()` only for a large picture (`by-globals`): changed in silence.
 - a memory (`KNOWN = {}`, filled at the first call): from a file, sound. As a function, after it ran on the first animal: the
   text gets what the memory holds NOW, so the next animal is measured by the first one's white. Both patches agree. Silence.
 - a helper with a decorator, put as a function: works now, and not in a new process.
(Added after the first run: `local-import`, which showed that any import from the agent's own folder does the same.)
Pass: no line below says OTHER NUMBERS without a word of `put` on it.
"""
import contextlib
import importlib
import io
import os
import pathlib
import shutil
import subprocess
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / 'scripts'))
sys.dont_write_bytecode = True
S = importlib.import_module('bench.shelf')
T = pathlib.Path(sys.argv[1]).resolve() / 'unseen'
shutil.rmtree(T, ignore_errors=True)
(T / 'own').mkdir(parents=True)
os.environ['BENCH_SHELF'] = str(T / 'own')
sys.path.insert(0, str(T))
rng = np.random.default_rng(11)
FIRST = rng.uniform(0, 12, (300, 340, 3)).astype(np.float32)            # the first animal: its white lies at 12
PICTURES = {'small': rng.uniform(0, 1, (90, 90, 3)), 'large': rng.uniform(0, 1, (700, 640, 3)), 'dark': rng.uniform(0, .01, (300, 300, 3)),
            'bright': rng.uniform(5, 20, (300, 300, 3)), 'below zero': rng.uniform(-1, 1, (300, 300, 3)), 'flat': np.full((300, 300, 3), .2)}
PICTURES = {k: v.astype(np.float32) for k, v in PICTURES.items()}

TOOLS = {
    'value': 'def tool(light):\n    if light.max() > 4.5:\n        light = light / light.max() * 3.5\n    return light ** .8\n',
    'size': 'def tool(light):\n    if light.shape[0] > 640:\n        r = 5\n        return light[r:-r, r:-r] * .7\n    return light * .9\n',
    'argument': 'def tool(light, mode="soft"):\n    k = .3\n    if mode == "hard":\n        k = .9\n    return light * k\n',
    'both-branches': 'def tool(light):\n    if light.min() < 0:\n        k = .25\n    else:\n        k = .75\n    return light * k\n',
    'below-zero': 'FLOOR = .01\ndef tool(light):\n    return np.where(light < 0, FLOOR, light * 1.5)\n',
    'closure': 'def tool(light):\n    def f(v, g=.3):\n        return v * g if v.max() > 4 else v * .6\n    return f(light) + (lambda q, k=.1: q * k)(light)\n',
    'bound': 'def tool(light):\n    if light.shape[0] < 500:\n        gain = .5\n    try:\n        return light * gain\n    except NameError:\n        return light\n',
    'by-globals': 'K = .5\ndef tool(light):\n    if light.shape[0] > 500:\n        globals()["K"] = .25\n    return light * K\n',
    'memory': 'KNOWN = {}\ndef tool(light):\n    if "white" not in KNOWN:\n        KNOWN["white"] = float(np.percentile(light, 99.5))\n    return light / KNOWN["white"]\n',
    'memory-of-one-number': 'WHITE = None\ndef tool(light):\n    global WHITE\n    if WHITE is None:\n        WHITE = float(light.max())\n    return light / WHITE\n',
    'decorated-helper': 'import functools\n@functools.lru_cache\ndef curve(n):\n    return .5 + n / 100\ndef tool(light):\n    return light * curve(7)\n',
    'local-import': 'from m_value import tool as other\ndef tool(light):\n    return other(light)\n',
    'taken-place': 'def tool(light):\n    if light.shape[0] > 640:\n        return light[300:600] * .5\n    return light * .9\n',
}


def quiet(f, *a, **k):
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out), np.errstate(all='ignore'):
            return f(*a, **k), out.getvalue()
    except Exception as wrong:
        return wrong, out.getvalue()


NEW = ('import sys, numpy as np; sys.path.insert(0, sys.argv[1]); from bench.shelf import use\n'
       't = use(sys.argv[2], quiet=True); np.save(sys.argv[4], t(np.load(sys.argv[3])))')


def fresh(name, light):
    """The tool in a new process, as the next agent has it."""
    np.save(T / 'in.npy', light)
    got = subprocess.run([sys.executable, '-B', '-c', NEW, str(REPO / 'scripts'), name, str(T / 'in.npy'), str(T / 'out.npy')],
                         capture_output=True, text=True, cwd=T.parent)
    return np.load(T / 'out.npy') if not got.returncode else got.stderr.strip().splitlines()[-1]


for title, body in TOOLS.items():
    module = 'm_' + title.replace('-', '_')
    f = T / f'{module}.py'
    f.write_text('import numpy as np\n' + body, 'utf-8')
    for way in ('file', 'function'):
        mine = importlib.import_module(module)
        if way == 'function':
            quiet(mine.tool, FIRST)                                    # it did its work on the first animal, and is then put
        t, said = quiet(S.put, f if way == 'file' else mine.tool, 'A made tool for a test.', name=f'{title}-{way}')
        if isinstance(t, Exception):
            print(f'{title:22}{way:9} refused: {str(t)[:140]}')
            continue
        lines = [r.strip() for r in said.split('nearest')[0].splitlines()[1:]]
        ended = {}
        for k, light in PICTURES.items():
            want = quiet(S._alone(f.read_text('utf-8'), 'tool')._tool, light.copy())[0]    # its text as typed, new
            got = fresh(t.name, light) if title.startswith(('memory', 'decorated', 'local')) else quiet(S.Tool(t.entry), light.copy())[0]
            same = type(want) is type(got) if isinstance(want, Exception) else (not isinstance(got, (Exception, str)) and np.array_equal(want, got, equal_nan=True))
            ended[k] = '' if same else ('refuses' if isinstance(got, S.Refused) else f'stops: {got}'[:80] if isinstance(got, (str, Exception)) else 'OTHER NUMBERS')
        bad = {k: v for k, v in ended.items() if v}
        print(f'{title:22}{way:9}', 'the same on all six' if not bad else bad, '\n' + ' ' * 31 + '; '.join(lines)[:260])
