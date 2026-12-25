"""What does `put` rewrite in a tool, and can a tool compute something else afterwards without a word? Made tools only.

    python -B put-rewrites.py SCRATCH

Each tool is put as a file and as a function. Before and after run on one made patch. A file is what an agent puts who wrote a
tool with its tests; for a file `put` itself compares nothing.
"""
import contextlib
import importlib
import importlib.util
import io
import os
import pathlib
import shutil
import sys

import numpy as np

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / 'scripts'))
sys.dont_write_bytecode = True
S = importlib.import_module('bench.shelf')
T = pathlib.Path(sys.argv[1]).resolve() / 'rewrites'
shutil.rmtree(T, ignore_errors=True)
(T / 'own').mkdir(parents=True)
os.environ['BENCH_SHELF'] = str(T / 'own')
y, x = np.mgrid[0:96, 0:96].astype(np.float32)
LIGHT = (.2 + .15 * np.sin(x / 9) * np.cos(y / 7))[..., None] * np.float32([1, .8, .6])

TESTS = '''

def small():
    a = np.full((400, 400, 3), .2, np.float32)
    a[100:300, 100:300] = .4
    assert {name}(a)[200, 200].mean() > 0
'''
TOOLS = {
    'no word in common with its test': ('def t1(light):\n    q = light[::4, ::4]\n    return light * .9 + q.mean() * 0\n' + TESTS, ''),
    'a variable called small, and a test small()': ('def t2(light):\n    small = light[::4, ::4]\n    return light * .9 + small.mean() * 0\n' + TESTS, ''),
    'y = 903.3 * v': ('def t3(light):\n    y = 903.3 * light\n    return y / 1000\n', ''),
    'an array\'s form, (256, 256)': ('import cv2\ndef t4(light):\n    q = cv2.resize(light, (256, 256))\n    return light * q.mean()\n', ''),
    'a place in a helper\'s own constant': ('EYE = (300, 500)\ndef _far(light):\n    return light * (EYE[0] / 1000)\ndef t5(light):\n    return _far(light)\n', ''),
    'a constant typed, then changed': ('K = .5\nK = K * 2\ndef t6(light):\n    return light * K\n', ''),
    'a constant typed, then changed by *=': ('K = .5\nK *= 2\ndef t7(light):\n    return light * K\n', ''),
    'a constant that a loop changes': ('TOP = .5\nfor _ in range(3):\n    TOP = TOP + .1\ndef t8(light):\n    return np.minimum(light, TOP * light.max())\n', ''),
    'a constant that its helper sets': ('K = .5\ndef _set():\n    global K\n    K = 1.\ndef t9(light):\n    _set()\n    return light * K\n', ''),
    'match with a number': ('def t10(light):\n    match light.shape[2]:\n        case 4:\n            return light * 0\n    return light\n', ''),
    'a number in a function inside': ('def t11(light):\n    def f(v):\n        k = .5\n        return v * k\n    return f(light)\n', ''),
    'three limits': ('def t12(light):\n    a = np.where(light > .3, light, 0)\n    b = np.where(light > .2, a, 0)\n    return np.where(b < .9, b, 0) + light ** 1.5 * .7\n', ''),
}


def quiet(f, *a, **k):
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            return f(*a, **k), out.getvalue()
    except Exception as wrong:
        return wrong, out.getvalue()


for n, (title, (text, _)) in enumerate(TOOLS.items(), 1):
    name = f't{n}'
    f = T / f'{name}.py'
    f.write_text('import numpy as np\n' + text.replace('{name}', name), 'utf-8')
    spec = importlib.util.spec_from_file_location(name, f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    sys.modules[name] = m
    before = getattr(m, name)(LIGHT)
    print(f'== {title}')
    for way, what in (('file', f), ('function', getattr(m, name))):
        t, out = quiet(S.put, what, 'A made tool for a test.')
        if isinstance(t, Exception):
            print(f'  {way:9} put refuses: {str(t)[:150]}')
            continue
        after = quiet(t, LIGHT)[0]
        ended = (f'refuses: {str(after)[:120]}' if isinstance(after, S.Refused) else f'ends with {type(after).__name__}: {str(after)[:90]}'
                 if isinstance(after, Exception) else 'the same numbers' if np.array_equal(before, after) else
                 f'OTHER NUMBERS: middle {np.median(before):.4f}, now {np.median(after):.4f}')
        said = [r.strip() for r in out.split('nearest to it')[0].splitlines()[1:]]
        warned = any('NOT GIVE THE SAME' in r for r in said)
        print(f'  {way:9} {ended}{"  (put said so)" if warned else ""}\n            put said: {"; ".join(said)[:330] or "nothing"}')
        if isinstance(after, S.Refused):
            asks = t.card['needs']['places']
            again = quiet(t, LIGHT, **{a: (30, 50) for a in asks})[0]
            print(f'            given {asks}: ' + (f'{type(again).__name__}: {str(again)[:100]}' if isinstance(again, Exception) else 'it runs'))
