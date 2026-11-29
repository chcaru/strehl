"""H1/H2 before and after on an idle PC: one small run (small-run.py) with highlight groups
every second plane, the plan's highlight groups put back as they were afterwards.

  python h1h2-ab.py LABEL [PLANES]

Run once per arm with the arm's controller installed (rig/deploy.py install|rollback);
small-run.py logs to host-checks.jsonl and deletes the run's RAWs.
"""
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent.parent / 'outputs/shelly-power-2026-11-18'))
import bench  # noqa: E402

LO, STEP = 57300, 14
HIGHLIGHT_SHUTTER = 65546  # 1/10 s, under the base 2.5 s


def settled(timeout=150):
    return bench.wait(lambda s: s['editable'] and not s['busy'], timeout)


def main(label, planes):
    s = settled()
    before = s['plan'].get('highlight')
    plan = s['plan']
    hl = {'shutter': HIGHLIGHT_SHUTTER, 'every': 2, 'first_plane': 1, 'last_plane': planes,
          'shots': s['shots_per_plane']}
    bench.cmd('highlight', highlight=hl, from_state=s)
    settled()
    try:
        hi = LO + STEP * (planes - 1)
        r = subprocess.run([sys.executable, str(HERE / 'small-run.py'), str(LO), str(hi), str(STEP), label])
        assert r.returncode == 0, f'small-run exited {r.returncode}'
    finally:
        s = settled()
        bench.cmd('highlight', highlight=before, from_state=s)
        s = settled()
        bench.cmd('settings', step=plan['step'], settle_ms=plan['settle_ms'], approach=plan['approach'],
                  capture_timeout_s=plan['capture_timeout_s'], from_state=s)
        s = settled()
        print('step put back:', s['plan']['step'])
        print('highlight put back:', json.dumps(s['plan'].get('highlight')))


main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 12)
