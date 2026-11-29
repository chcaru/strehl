"""H26 follow-up: does the pixel-shift interval set over the tether change when the members
are taken? One group at each interval in ARGS, at the current position; prints each
group's journal events with times relative to its first event, then deletes the RAWs.

  python interval-timing.py 65535 1 5
"""
import json
import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.argv, args = sys.argv[:1] + ['0', '0'], sys.argv[1:]
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location('ab', HERE / 'interval-ab.py')
ab = importlib.util.module_from_spec(spec)
source = (HERE / 'interval-ab.py').read_text(encoding='utf-8').rsplit('\nmain(', 1)[0]
exec(compile(source, 'interval-ab.py', 'exec'), ab.__dict__)

out = []
position = ab.settled()['position']
for value in map(int, args):
    ab.set_interval(value)
    folder, wall, _ = ab.burst(position, 1)
    try:
        events = [json.loads(line) for line in (folder / 'events.jsonl').read_text().splitlines()
                  if line.strip()]
        t0 = events[0]['unix_ms']
        rows = [(round((e['unix_ms'] - t0) / 1000, 2), e.get('event'),
                 {k: e[k] for k in ('member', 'shot', 'file', 'index') if k in e}) for e in events]
        out.append({'interval': value, 'wall_s': round(wall, 1), 'events': rows})
        print(json.dumps(out[-1]))
    finally:
        shutil.rmtree(folder)
ab.set_interval(ab.SHORTEST)
with (HERE / 'interval-ab.jsonl').open('a') as f:
    f.write(json.dumps({'check': 'H26 member timing by interval', 'groups': out}) + '\n')
