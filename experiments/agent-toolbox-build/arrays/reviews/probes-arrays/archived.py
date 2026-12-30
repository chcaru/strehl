"""The drawn beetle's shots, put into Strehl's own archives (STRHARC1: a head with the SHA-256, then the file, here in chunks that are stored as they are), and opened by a bench.

    python archived.py SCRIPTS SHOTS TO STORE        BENCH_PROGRAM set; SHOTS: the folder of made_stack; TO: a new folder for the archived copy"""
import hashlib
import json
import pathlib
import shutil
import struct
import sys

scripts, shots, to, store = sys.argv[1:5]
sys.path.insert(0, scripts)
import bench as b                                                       # noqa: E402


def stored(data, step=1 << 20):
    """What stands behind an archive's head: STRHRAW1, the length, and chunks, here each as it is (method 255 of crates/strehl-raw-codec/src/lib.rs)."""
    out = [b'STRHRAW1' + struct.pack('<Q', len(data))]
    for at in range(0, len(data), step):
        part = data[at:at + step]
        out.append(struct.pack('<IIBI', len(part), len(part), 255, 0) + part)
    return b''.join(out)


m = b.made_stack(shots)
to, store = pathlib.Path(to), pathlib.Path(store)
store.mkdir(exist_ok=True)
if not to.exists():
    to.mkdir(parents=True)
    for f in sorted(pathlib.Path(m.stack).iterdir()):
        if f.suffix == '.ARW':
            data = f.read_bytes()
            (to / f'{f.name}.straw').write_bytes(b'STRHARC1' + struct.pack('<Q', len(data)) + hashlib.sha256(data).digest() + stored(data))
        elif f.is_file():
            shutil.copyfile(f, to / f.name)
w = b.window(to, at=m.places['pit'], size=200, store=store)
print('The list names', json.dumps(w.about['stack'][0])[:170])
print(repr(w))
print('marks', getattr(w, 'marks', 'this bench knows none'))
f = b.finish(w)
print('finish: marks', f.marks)
print(repr(b.fold(w)))
for name, k in {'lost(w, at)': {}, 'lost(w, at, shots=True)': {'shots': True}}.items():
    try:
        a = b.lost(w, m.places['pit'], size=96, **k)
        print(name, '->', ' '.join(repr(a).split())[:330])
    except Exception as e:
        print(name, '->', type(e).__name__, ' '.join(str(e).split())[:300])
S = b.stack('made')
print('its print in a sheet or a page:', b._filled_with(w) or 'nothing')
