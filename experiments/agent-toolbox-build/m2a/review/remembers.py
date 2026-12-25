"""Third reading. Nine ways to remember the first animal. Does what `put` keeps carry it to the next one?

    python -B remembers.py SCRATCH

Each tool measures the white of the picture once. It runs on the first animal (white at 12), is put as a function, and then sees a
second animal (white at 1) in a NEW process, and in this one. EXPECTED, typed before it ran: in a new process each gives what its
text as typed gives, 1.0 at the most. A tool made by another function (`made`) has no text of its own: refused, or it says so.
Here, a second animal after a first gets the first one's white, as in the text as typed; `put` warns for the module's names only.
Pass: no number of the first animal in the text, and in a new process the same as typed.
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
T = pathlib.Path(sys.argv[1]).resolve() / 'remembers'
shutil.rmtree(T, ignore_errors=True)
(T / 'own').mkdir(parents=True)
os.environ['BENCH_SHELF'] = str(T / 'own')
sys.path.insert(0, str(T))
rng = np.random.default_rng(11)
FIRST, SECOND = (rng.uniform(0, top, (90, 80, 3)).astype(np.float32) for top in (12, 1))
TOOLS = {
    'name': 'WHITE = None\ndef tool(light):\n    global WHITE\n    if WHITE is None:\n        WHITE = float(light.max())\n    return light / WHITE\n',
    'dict': 'KNOWN = {}\ndef tool(light):\n    return light / KNOWN.setdefault("white", float(light.max()))\n',
    'array': 'HELD = np.zeros(1)\ndef tool(light):\n    if not HELD[0]:\n        HELD[0] = light.max()\n    return light / HELD[0]\n',
    'default': 'def tool(light, known={}):\n    return light / known.setdefault("white", float(light.max()))\n',
    'default-of-a-helper': 'def _white(light, known=[]):\n    known.append(float(light.max()))\n    return known[0]\ndef tool(light):\n    return light / _white(light)\n',
    'attribute': 'def tool(light):\n    if not hasattr(tool, "white"):\n        tool.white = float(light.max())\n    return light / tool.white\n',
    'cache': 'import functools\nHELD = []\n@functools.lru_cache\ndef _white():\n    return float(HELD[-1].max())\ndef tool(light):\n    HELD.append(light)\n    return light / _white()\n',
    'object': 'class Memory:\n    white = 0.\nM = Memory()\ndef tool(light):\n    M.white = M.white or float(light.max())\n    return light / M.white\n',
    'made': 'def _make():\n    known = {}\n    def tool(light):\n        return light / known.setdefault("white", float(light.max()))\n    return tool\ntool = _make()\n',
}
NEW = ('import sys, numpy as np; sys.path.insert(0, sys.argv[1]); from bench.shelf import use\n'
       'print(float(use(sys.argv[2], quiet=True)(np.load(sys.argv[3])).max()))')
np.save(T / 'second.npy', SECOND)
for title, body in TOOLS.items():
    module = 'r_' + title.replace('-', '_')
    (T / f'{module}.py').write_text('import numpy as np\n' + body, 'utf-8')
    tool = importlib.import_module(module).tool
    tool(FIRST)
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            t = S.put(tool, 'A made tool for a test.', name=title)
    except Exception as wrong:
        print(f'{title:20} refused: {type(wrong).__name__}: {str(wrong)[:150]}')
        continue
    got = subprocess.run([sys.executable, '-B', '-c', NEW, str(REPO / 'scripts'), t.name, str(T / 'second.npy')], capture_output=True, text=True, cwd=T)
    here = float(t(SECOND).max())
    print(f'{title:20} new process: {got.stdout.strip() or got.stderr.strip().splitlines()[-1][:90]:8} here, straight after put: {here:.3f}  '
          f"the first animal's white in the text: {'11.99' in t.text}  named: {'stays behind' in out.getvalue()}  warned: {'it remembers' in out.getvalue()}")
