"""The mends proposed in round four, in a scratch copy."""
import shutil; from pathlib import Path
B = Path(r'G:\strehl-work\tb-review-stackrecipe\mend4\scripts\bench')
def put(f, old, new):
    t = (B / f).read_text('utf-8'); assert t.count(old) == 1, (f, old, t.count(old)); (B / f).write_text(t.replace(old, new), 'utf-8', newline='\n')
L, M, W = 'withstack_lay.py', 'withstack_make.py', 'withstack.py'
put(L, "    part = file.with_suffix('.part')\n    with open(part, 'w', encoding='utf-8') as f:", "    part = file.with_name(f'laying-{uuid.uuid4().hex[:12]}.part')\n    with open(part, 'x', encoding='utf-8') as f:")
put(L, "             'first': not root.exists(), 'stack':", "             'folder': key, 'first': not root.exists(), 'stack':")
put(L, "{'name', 'part', 'files',", "{'folder', 'name', 'part', 'files',"); put(L, "    whole = isinstance(entry, dict) and entry == _sealed(entry)", "    whole = isinstance(entry, dict) and entry.get('folder') == _key(real) and entry == _sealed(entry)")
put(M, "    rooms = [os.path.realpath(r) for r in (os.environ.get('BENCH_HOME'), os.environ.get('BENCH_STORE'), tempfile.gettempdir()) if r]", "    rooms = [os.path.realpath(r) for r in map(os.environ.get, ('BENCH_HOME', 'BENCH_STORE', 'TMPDIR', 'TEMP', 'TMP')) if r]")
put(M, "    top = fresh(pathlib.Path(os.path.realpath(tempfile.gettempdir()), f'", "    temp = next((os.environ[n] for n in ('TMPDIR', 'TEMP', 'TMP') if os.environ.get(n)), None)\n    if not temp:\n        raise Refused('TEMP names no folder for temporary files')\n    top = fresh(pathlib.Path(os.path.realpath(temp), f'")
put(M, "    try:\n        os.link(source, _own(to))\n    except OSError:\n        shutil.copyfile(source, to)\n", "    shutil.copyfile(source, _own(to))\n")
put(W, "            shutil.rmtree(made, ignore_errors=True)\n", "            print(f'{made.name} in BENCH_HOME holds copies alone, and may be deleted')\n")
