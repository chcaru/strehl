"""Third reading of hold-state: the plain case on the demo host. A capture with a desktop hold (the
`hold-desktop-agent` example) and one with a host command hold run to their end: each hold is released at
the capture's end, the run is shot held, and there is no notice.

    python -I plain.py --bin <target/debug> --out <scratch>
"""
import argparse, importlib.util, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('c8a', os.path.join(HERE, '..', 'c8a', 'e2e-holds.py'))
c8a = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c8a)


def journal(h):
    out = {}
    for root, _, files in os.walk(os.path.join(h.folder, 'journals')):
        if 'events.jsonl' in files:
            for line in open(os.path.join(root, 'events.jsonl'), encoding='utf-8'):
                e = json.loads(line)
                if e['event'].startswith('hold'):
                    out.setdefault(e['event'], []).append(e['data'])
    return out


def run(bins, out, desktop):
    name = 'desktop' if desktop else 'host'
    if desktop:
        entry = dict(name='Heating', route='command', on='desktop')
        folder, st = c8a.desktop_folder(bins, out, name + '-desktop', hold='Heating')
    else:
        st = os.path.join(out, name + '-fixture')
        entry = c8a.fixture_entry(bins, 'Heating', st)
    h = c8a.Host(bins, os.path.join(out, name + '-host'), [entry], 'helper')
    h.start()
    agent = c8a.start_agent(bins, h, folder) if desktop else None
    try:
        if desktop:
            h.until('desktop', lambda s: any(x.get('desktop_connected') for x in s['holds']['entries']))
        h.plan_and_start(planes=20)
        h.until('complete', lambda s: s['phase'] == 'complete' and not s['busy'], 180)
        time.sleep(2)
        s = h.state()['holds']
        j = journal(h)
        rel = j.get('hold_released', [{}])[-1]
        held = j.get('holds', [{}])[-1].get('held')
        ok = (rel.get('ended') == 'capture_end' and held is True and not s['alerts']
              and 'hold_release_failed' not in j and 'hold_marked' not in j and c8a.read(st) == 'released'
              and all(a['state'] != 'unknown' for a in s['active']))
        return dict(scenario='plain capture, %s hold' % name, passed=ok, ended=rel.get('ended'), held=held,
                    alerts=s['alerts'], appliance=c8a.read(st), active=[a['state'] for a in s['active']])
    finally:
        if agent is not None and agent.poll() is None:
            agent.kill()
        h.kill()


def main():
    a = argparse.ArgumentParser(); a.add_argument('--bin', required=True); a.add_argument('--out', required=True)
    args = a.parse_args()
    os.makedirs(args.out, exist_ok=True)
    failed = False
    for desktop in (True, False):
        try:
            r = run(os.path.abspath(args.bin), os.path.abspath(args.out), desktop)
        except Exception as e:
            r = dict(scenario='desktop' if desktop else 'host', passed=False, error=str(e))
        failed |= not r['passed']
        print(json.dumps(r), flush=True)
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
