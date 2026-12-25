"""The reviewer's second tries through the bench and the program; it prints what came and asserts nothing.

    BENCH_HISTORY=<strehl-history> python -B breaking-bench-2.py [<the first round's strehl-history>] [<one with one
    slider more, `clarity`>]

Every photograph is a made one in a scratch folder."""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import warnings

ROOT = pathlib.Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('th', ROOT / 'scripts/test-history.py')
th = importlib.util.module_from_spec(spec)
spec.loader.exec_module(th)
h, NOW = th.h, os.environ['BENCH_HISTORY']


def said(what):
    """What a call gives, with every warning that came with it."""
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter('always')
        try:
            got = what()
        except h.Refused as e:
            got = f'REFUSED {e}'
    return f'{str(got)[:330]}' + ''.join(f'\n      WARNED {str(x.message)[:200]}' for x in w)


def ask(program, S, call, **more):
    run = subprocess.run([program], input=json.dumps({'call': call, 'edits': h._edits(S)} | more), capture_output=True,
                         text=True, encoding='utf-8')
    return json.loads(run.stdout)


def room(name):
    folder = pathlib.Path(top) / name
    folder.mkdir()
    return folder


with tempfile.TemporaryDirectory() as top:
    print('1. A line in the middle changed by hand, or damaged: S.steps(), and what is said after it')
    for name, spoil in (('changed', lambda x: x.replace('"now":3', '"now":33')), ('damaged', lambda x: x[:60])):
        S = th.Photograph(room(name), 'a')
        for i in range(1, 6):
            h.record(S, {'contrast': i})
        text = S.file.read_text('utf-8').splitlines()
        text[3] = spoil(text[3])
        S.file.write_text('\n'.join(text) + '\n', 'utf-8')
        T, U = th.Photograph(S.folder, 'b'), th.Photograph(S.folder, 'c')
        print(f'   {name}: S.steps():', said(lambda: [r.n for r in T.steps()]))
        print('      then offered(S):', said(lambda: h.offered(T)[1]))
        print('      a fresh S, offered(S) first:', said(lambda: h.offered(U)[1]))
        print('      the end of S.history():', repr(T.history()).splitlines()[-1][:300])

    print('2. The newest line spoilt after it was written: a person\'s limit')
    S = th.Photograph(room('newest'), 'a')
    h.record(S, {'contrast': 5})
    th.person(S, 'hold', place={'shape': {'kind': 'rectangle', 'min': [0.1, 0.1], 'max': [0.9, 0.9]}})
    text = S.file.read_text('utf-8').splitlines()
    text[2] = text[2].replace('"by"', '"by')
    S.file.write_text('\n'.join(text) + '\n', 'utf-8')
    T = th.Photograph(S.folder, 'b')
    print('   a step in the held place:', said(lambda: h.record(T, {'contrast': 9})))
    print('   the end of S.history():', repr(T.history()).splitlines()[-1][:300])

    print('3. What S.history() costs')
    for n in (1000, 10000):
        S = th.Photograph(room(f'n{n}'), 'a')
        h.record(S, {'contrast': 5})
        # The same program writes them, by one question each; so the lines are copied with their checks made again.
        import hashlib
        lines = S.file.read_text('utf-8').splitlines()
        prev, model = json.loads(lines[-1])['check'], json.loads(lines[-1])
        with S.file.open('a', encoding='utf-8', newline='\n') as f:
            for k in range(len(lines), n):
                line = {**model, 'n': k, 'changes': [{'at': '/global/contrast', 'now': float(k % 90) + 1}], 'prev': prev}
                line.pop('check')
                text = json.dumps(line, separators=(',', ':'))[:-1]
                prev = hashlib.sha256(text.encode()).hexdigest()[:16]
                f.write(f'{text},"check":"{prev}"}}\n')
        t = [0] * 3
        for i in range(3):
            began = time.perf_counter()
            got = S.history()
            t[i] = time.perf_counter() - began
        print(f'   {n} lines: {len(got)} rows, best of three {min(t) * 1000:.0f} ms; noticed {got.noticed}')

    if len(sys.argv) > 1:
        print('4. The first round\'s build and this one on one file')
        first = sys.argv[1]
        S = th.Photograph(room('first'), 'a')
        os.environ['BENCH_HISTORY'] = first
        plain = S.settings_file.read_bytes()
        ask(first, S, 'begin')
        now = ask(first, S, 'begin')['settings']
        now['global']['exposure'] = 0.5
        ask(first, S, 'step', settings=now, by={'kind': 'agent', 'name': 'a'})
        os.environ['BENCH_HISTORY'] = NOW
        print('   this one reads it:', said(lambda: h.offered(S)[0]['global']['exposure']))
        print('   and adds to it:', said(lambda: h.record(S, {'contrast': 4})))
        print('   the first one then:', str(ask(first, S, 'begin').get('refused', 'reads it'))[:250])
        print('   the settings file is the same bytes:', S.settings_file.read_bytes() == plain,
              '; beside it lie', sorted(p.name for p in S.folder.iterdir()))

    if len(sys.argv) > 2:
        print('5. One slider more')
        newer = sys.argv[2]
        S = th.Photograph(room('newer'), 'a')
        h.record(S, {'contrast': 5})
        h.keep(S, 'deep')
        got = ask(newer, S, 'version', name='deep')
        print('   the newer one opens a version of this one:', got.get('refused') or
              {k: got['settings']['global'][k] for k in ('contrast', 'clarity')}, 'new here', got.get('new_here'))
        os.environ['BENCH_HISTORY'] = newer
        T = th.Photograph(S.folder, 'b')
        h.record(T, {'contrast': 6})
        h.keep(T, 'theirs too')
        os.environ['BENCH_HISTORY'] = NOW
        print('   the newer one added a step and a version, the new slider neutral; this one:',
              said(lambda: ask(NOW, S, 'version', name='theirs too').get('settings', {}).get('global', 'refused')))
        os.environ['BENCH_HISTORY'] = newer
        V = th.Photograph(room('begun-newer'), 'b')
        h.record(V, {'contrast': 6})
        print('   a history that the newer one began, opened by this one:', str(ask(NOW, V, 'begin'))[:330])
        whole = h._stands(T)
        whole['global']['clarity'] = 0.5
        h._ask(T, 'step', settings=whole)
        os.environ['BENCH_HISTORY'] = NOW
        print('   after a step of the new slider, this one:', said(lambda: h.offered(th.Photograph(S.folder, 'c'))[1]))
        old = json.loads(S.settings_file.read_text('utf-8'))
        old['global']['clarity'] = 0.0
        S.settings_file.write_text(json.dumps(old), 'utf-8')
        print('   a settings file with the new slider in it, whatever the history:', str(ask(NOW, S, 'begin'))[:200])
