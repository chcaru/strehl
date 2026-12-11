"""C8 step 6, end to end against a host: "Measure this hold" gets its frames
from the stillness probe (`capture-workspace.rs`, `measure_stillness`, then
`send_probe_run`). Since `impl/rr-lanes` the probe asks the host for two runs,
each a test shot of one focus position with one shutter (the long, then the
short): `capture_positions {positions: [at], kind: "test", shutters: [s]}`.
Its first form, one run of two positions, is refused by every host ("A test
shot is one focus position"): kept here as the control.

Passes when the control is refused and both runs are accepted and complete,
each with one journal, `capture_kind: test`, the one focus position and one
group.

The demo host keeps its RAWs on the simulated card, so this checks the
requests and the runs, not the frames' arrival on a PC or the desktop's
reading of them (the frames reach a desktop only from a real camera saving to
the PC; that is the rig's part of step 6).

    python -I e2e-measure.py --bin <target/debug> --out <scratch folder>

Prints one JSON line; exit 0 when it passes, 2 otherwise. (Edited in the
integration's round 3 for the fixed request; the lane's first form expected
exit 1, the refusal.)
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
    scenario = 'hold measure: the probe asks the host for its frames'
    try:
        h.command({'op': 'connect'})
        s = h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'])
        at = s['position']
        exposure = s.get('exposure') or {}
        allowed = exposure.get('shutter_options') or []
        plan = exposure.get('shutter')
        # The probe's shutters: the plan's and a second one the camera offers
        # (the desktop picks one an eighth as long; the host's rules under test
        # do not depend on which).
        shorter = [v for v in allowed if v != plan]
        short = shorter[-1] if shorter else plan
        # Control: the request the probe used to send (one run of two
        # positions) is still refused by every host.
        control = {'op': 'capture_positions', 'positions': [at, at], 'kind': 'test',
                   'shutters': [plan, short], 'keep_power_on': True}
        try:
            h.command(control)
            control_refused = None
        except RuntimeError as e:
            control_refused = str(e).split(': ', 1)[-1]
        # The probe's path since impl/rr-lanes (`send_probe_run`): two runs,
        # each a test shot of one position with one shutter, the long first.
        runs = []
        journals = os.path.join(h.folder, 'journals')
        for shutter in (plan, short):
            before = set(os.listdir(journals)) if os.path.isdir(journals) else set()
            request = {'op': 'capture_positions', 'positions': [at], 'kind': 'test',
                       'shutters': [shutter], 'keep_power_on': True}
            try:
                h.command(request)
            except RuntimeError as e:
                runs.append(dict(shutter=shutter, refused=str(e).split(': ', 1)[-1]))
                break
            s = h.until('run ends', lambda s: s['phase'] in ('complete', 'stopped', 'fault') and not s['busy'], 120)
            new = sorted(set(os.listdir(journals)) - before)
            run = dict(shutter=shutter, phase=s['phase'], message=s.get('message'), journals=len(new))
            if new:
                folder = os.path.join(journals, new[-1])
                manifest = json.load(open(os.path.join(folder, 'manifest.json'), encoding='utf-8'))
                events = [json.loads(l) for l in open(os.path.join(folder, 'events.jsonl'), encoding='utf-8')]
                shots = [e for e in events if e['event'] in ('capture_complete', 'capture_buffered')]
                files = [f for e in shots for f in e['data']['response'].get('files', [])]
                run.update(capture_kind=manifest.get('capture_kind'),
                           focus_positions=manifest.get('focus_positions'),
                           pixel_shift_shots=manifest.get('pixel_shift_shots'),
                           groups=len(shots), frames=len(files),
                           raw_destination=manifest.get('raw_destination'))
            runs.append(run)
            h.until('ready again', lambda s: not s['busy'], 60)
        ok = (control_refused is not None and len(runs) == 2 and all(
            r.get('phase') == 'complete' and r.get('journals') == 1 and r.get('capture_kind') == 'test'
            and r.get('focus_positions') == [at] and r.get('groups') == 1 for r in runs))
        print(json.dumps(dict(scenario=scenario, passed=ok, control_refused=control_refused, runs=runs)))
        return 0 if ok else 2
    finally:
        h.kill()

if __name__ == '__main__':
    sys.exit(main())
