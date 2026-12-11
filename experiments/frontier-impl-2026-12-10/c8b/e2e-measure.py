"""C8 step 6, end to end against a host: "Measure this hold" gets its frames
from the stillness probe, which asks the host for one run of two four-shot
test groups at the same focus position (the long and the short shutter):
`capture_positions {positions: [at, at], kind: "test", shutters: [long, short]}`
(`capture-workspace.rs`, `measure_stillness`).

EXPECTED TO FAIL TODAY, for one reason only: the host refuses that request
("A test shot is one focus position"; `session.rs`, the `PositionsKind::Test`
rule). Every hold measure, and the calibration's stillness probe, is refused
the same way, so neither has ever taken a frame from a host; their tests
read kept RAWs. The probe's request is being fixed on `impl/rr-lanes`. Once
that is merged this script must pass: the run is accepted, completes with
two groups of four frames on the host's journal, and the demo host's
manifest says `capture_kind: test`.

The demo host keeps its RAWs on the simulated card, so this checks the
request and the run, not the desktop's reading of the frames (the frames
reach a desktop only from a real camera saving to the PC; that is the rig's
part of step 6).

    python -I e2e-measure.py --bin <target/debug> --out <scratch folder>

Prints one JSON line; exit 0 when the run is accepted and completes, 1 when
refused (today), 2 on any other failure.
"""
import argparse, importlib.util, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('c8a', os.path.join(HERE, '..', 'c8a', 'e2e-holds.py'))
c8a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c8a)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--bin', required=True)
    a.add_argument('--out', required=True)
    args = a.parse_args()
    bins, out = os.path.abspath(args.bin), os.path.abspath(args.out)
    h = c8a.Host(bins, os.path.join(out, 'measure-host'), [], 'helper')
    os.remove(os.path.join(h.folder, 'holds.json'))
    h.start()
    try:
        h.command({'op': 'connect'})
        s = h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'])
        at = s['position']
        exposure = s.get('exposure') or {}
        allowed = exposure.get('shutter_options') or []
        plan = exposure.get('shutter')
        # The probe's shape: the plan's shutter and a second one the camera
        # offers (the desktop picks one an eighth as long; the host's rule
        # under test does not depend on which).
        shorter = [v for v in allowed if v != plan]
        short = shorter[-1] if shorter else plan
        request = {'op': 'capture_positions', 'positions': [at, at], 'kind': 'test',
                   'shutters': [plan, short], 'keep_power_on': True}
        try:
            h.command(request)
        except RuntimeError as e:
            refused = str(e)
            print(json.dumps(dict(scenario='hold measure: the probe asks the host for its frames',
                                  passed=False, refused=refused.split(': ', 1)[-1],
                                  expected_today='A test shot is one focus position' in refused)))
            return 1
        s = h.until('run ends', lambda s: s['phase'] in ('complete', 'stopped', 'fault') and not s['busy'], 120)
        journals = os.path.join(h.folder, 'journals')
        runs = sorted(os.listdir(journals))
        manifest = json.load(open(os.path.join(journals, runs[-1], 'manifest.json'), encoding='utf-8'))
        events = [json.loads(l) for l in open(os.path.join(journals, runs[-1], 'events.jsonl'), encoding='utf-8')]
        shots = [e for e in events if e['event'] in ('capture_complete', 'capture_buffered')]
        ok = s['phase'] == 'complete' and len(shots) == 2 and manifest.get('capture_kind') == 'test'
        print(json.dumps(dict(scenario='hold measure: the probe asks the host for its frames', passed=ok,
                              phase=s['phase'], message=s.get('message'), groups=len(shots),
                              capture_kind=manifest.get('capture_kind'))))
        return 0 if ok else 2
    finally:
        h.kill()


if __name__ == '__main__':
    sys.exit(main())
