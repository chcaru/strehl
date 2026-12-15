"""Lane site-sdr round 3, item 1: can the site's build make Strehl's save of its history fail?

A scratch history (never the owner's) is read by each script's own strehl_history(). While that read
holds the file open, Strehl's save is done exactly as Strehl does it (strehl_save.exe: a temporary file,
then std::fs::rename over the history, built from strehl_save.rs with rustc 1.98), or the file is
deleted. The hook only delays the read until the save has run; the open is each script's own.

Cases:
  round 2 (34038912): Path.read_text, Python's own open;
  round 3: open_without_holding (read, write and delete sharing).
Then round 3's retry: a read that first meets a half-written file, and one that never gets a whole
file.

  python history_sharing.py <round-2 build_photos.py> <round-3 build_photos.py> <strehl_save.exe>
"""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys

S = pathlib.Path(r'C:\strehl-scratch\impl\site-sdr\round3\sharing')
SAVE = sys.argv[3]


def load(name, script):
    spec = importlib.util.spec_from_file_location(name, script)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def fresh_history():
    folder = S / 'Strehl'
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / 'projects.json'
    path.write_text(json.dumps({'photo_versions': [], 'photo_exports': [], 'mark': 'old'}), encoding='utf-8')
    for stray in folder.glob('projects.pending'):
        stray.unlink()
    return path


class During:
    """A file object whose first read first runs `action` (the save), then reads."""

    def __init__(self, f, action):
        self.f, self.action, self.result = f, action, None

    def read(self, *a):
        if self.result is None:
            self.result = self.action()
        return self.f.read(*a)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.f.close()

    def __getattr__(self, name):
        return getattr(self.f, name)


def save(path):
    r = subprocess.run([SAVE, str(path), json.dumps({'photo_versions': [], 'photo_exports': [], 'mark': 'new'})],
                       capture_output=True, text=True)
    return r.stdout.strip()


def delete(path):
    try:
        os.remove(path)
        return 'deleted'
    except OSError as error:
        return f'FAILED {error}'


def run(label, module, how, action):
    path = fresh_history()
    module.STREHL_DIR = path.parent
    module._STREHL_HISTORY.clear()
    seen = {}
    if how == 'round2':
        original = pathlib.Path.open

        def hooked(self, *a, **k):
            f = original(self, *a, **k)
            if self == path and 'during' not in seen:
                seen['during'] = d = During(f, lambda: action(path))
                return d
            return f
        pathlib.Path.open = hooked
        try:
            history = module.strehl_history()
        finally:
            pathlib.Path.open = original
    else:
        original = module.open_without_holding

        def hooked(p):
            f = original(p)
            if 'during' not in seen:
                seen['during'] = d = During(f, lambda: action(path))
                return d
            return f
        module.open_without_holding = hooked
        try:
            history = module.strehl_history()
        finally:
            module.open_without_holding = original
    after = json.loads(path.read_text(encoding='utf-8'))['mark'] if path.exists() else 'gone'
    print(f'{label}: Strehl side: {seen["during"].result}; the build read the history: {history is not None}; '
          f'the file now holds: {after}')


r2 = load('r2', sys.argv[1])
r3 = load('r3', sys.argv[2])
run('round 2, a save during the read', r2, 'round2', save)
run('round 3, a save during the read', r3, 'round3', save)
run('round 2, a delete during the read', r2, 'round2', delete)
run('round 3, a delete during the read', r3, 'round3', delete)

# Round 3: the file changes under the read.
path = fresh_history()
r3.STREHL_DIR = path.parent
for label, bad_reads in (('one half-written read, then a whole file', 1), ('never a whole file', 99)):
    r3._STREHL_HISTORY.clear()
    original = r3.open_without_holding
    calls = []

    class Half:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            pass

        def read(self):
            return b'{"photo_exports": [{"bytes": 1'

    def flaky(p):
        calls.append(1)
        return Half() if len(calls) <= bad_reads else original(p)
    r3.open_without_holding = flaky
    try:
        history = r3.strehl_history()
    finally:
        r3.open_without_holding = original
    print(f'round 3, {label}: reads {len(calls)}; history read: {history is not None}; '
          f'why: {r3._STREHL_HISTORY.get("why") or "-"}')
