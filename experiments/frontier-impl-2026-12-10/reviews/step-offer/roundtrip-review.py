"""Review of lane step-offer, rule 56, repeated by the reviewer with files the
lane did not try: a file from a NEWER build (unknown fields, one of them
beside `offer`), a damaged file and a file whose `offer` has the wrong type.
Each case uses its own scratch Capture settings folder (controller a closed
local port, scratch receiver config, catalog and LOCALAPPDATA). The installed
build is a scratch copy of the c16 package's `Strehl.exe`.

    python -I roundtrip-review.py --lane EXE --installed EXE --out DIR

Prints one JSON line per case and a final line; exits 1 if an expectation
fails. Expectations are written before the run, below each case.
"""
import argparse, hashlib, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
CTL = os.path.join(REPO, 'scripts', 'strehl-control.py')
QUIET = r'C:\strehl-scratch\impl\locks\quiet.flag'


def sha(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def read(path):
    with open(path, 'rb') as f:
        return f.read()


class Desk:
    def __init__(self, exe, out, tag, settings):
        self.exe, self.tag = exe, tag
        self.dir = os.path.join(out, tag)
        os.makedirs(os.path.join(self.dir, 'local'), exist_ok=True)
        self.env = dict(os.environ, LOCALAPPDATA=os.path.join(self.dir, 'local'))
        for k in list(self.env):
            if k.startswith('STREHL_'):
                del self.env[k]
        self.session = os.path.join(self.dir, 'session.json')
        self.settings = settings
        self.proc = None

    def ctl(self, *args):
        p = subprocess.run([sys.executable, '-I', CTL, '--exe', self.exe, '--session-file', self.session,
                            *args], capture_output=True, text=True, env=self.env)
        out = (p.stdout or '').strip().splitlines()
        try:
            reply = json.loads(out[-1]) if out else {}
        except ValueError:
            reply = {'raw': p.stdout[-400:]}
        return p.returncode, reply

    def start(self):
        if os.path.exists(QUIET):
            raise SystemExit('quiet.flag present: start nothing')
        self.proc = subprocess.Popen([sys.executable, '-I', CTL, '--exe', self.exe, '--session-file',
                                      self.session, '--timeout', '120', 'launch', '--capture',
                                      '--capture-settings', self.settings,
                                      '--catalog', os.path.join(self.dir, 'catalog.json'), '--wait'],
                                     env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        end = time.time() + 120
        while not os.path.exists(self.session) and time.time() < end:
            time.sleep(0.5)
        time.sleep(2)

    def snapshot(self):
        code, reply = self.ctl('snapshot')
        return code, ((reply.get('data') or {}).get('result') or {})

    def stop(self):
        code, _ = self.ctl('shutdown')
        try:
            self.proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        return code


def folder_for(out, case):
    folder = os.path.join(out, case, 'settings')
    os.makedirs(folder, exist_ok=True)
    settings = os.path.join(folder, 'capture.json')
    with open(settings, 'w') as f:
        json.dump({'controller': 'http://127.0.0.1:9', 'pairing_key': '5e17' * 12,
                   'receiver_config': os.path.join(folder, 'receiver.json')}, f)
    with open(os.path.join(folder, 'capture-plan.json'), 'w') as f:
        json.dump({'plan': {'stillness_probe': True}}, f)
    return folder, settings


def notices(snap):
    return [n for n in (snap.get('notices') or []) if 'step-offer' in json.dumps(n)]


def lane_state(snap):
    return ((snap.get('capture') or {}).get('tools') or {}).get('step_offer')


def run_case(args, out, case, text):
    folder, settings = folder_for(out, case)
    offer = os.path.join(folder, 'capture-step-offer.json')
    with open(offer, 'wb') as f:
        f.write(text)
    r = {'case': case}
    # 1. The installed build: must start, read its own planner file, and leave
    #    the option file byte for byte.
    d = Desk(args.installed, out, case + '-installed', settings)
    d.start()
    code, snap = d.snapshot()
    cap = snap.get('capture') or {}
    r['installed'] = {'snapshot_exit': code,
                      'stillness_probe': ((((cap.get('tools') or {}).get('calibration') or {})
                                           .get('plan_settings') or {}).get('plan') or {}).get('stillness_probe'),
                      'notices_naming_file': notices(snap)}
    r['installed']['shutdown'] = d.stop()
    r['installed']['file_unchanged'] = read(offer) == text
    # 2. The lane: reads it, says so, then the option is turned on through the
    #    interface; what is written.
    d = Desk(args.lane, out, case + '-lane', settings)
    d.start()
    code, snap = d.snapshot()
    r['lane_read'] = {'snapshot_exit': code, 'step_offer': lane_state(snap),
                      'notices_naming_file': notices(snap),
                      'all_notices': snap.get('notices')}
    code, reply = d.ctl('step-offer', 'on')
    r['lane_on'] = {'exit': code, 'error': reply.get('error')}
    r['lane_shutdown'] = d.stop()
    r['after_on'] = read(offer).decode('utf-8', 'replace')
    return r


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--lane', required=True)
    a.add_argument('--installed', required=True)
    a.add_argument('--out', required=True)
    args = a.parse_args()
    out = os.path.abspath(args.out)
    ok = True
    # Newer build: offer on, an unknown field beside it and a nested one.
    # Expect: installed leaves it; lane reads on, no notice; turning on keeps
    # both unknown fields.
    r = run_case(args, out, 'newer', b'{"offer": true, "offer_rule": "v2", "later": {"x": 1}}')
    after = json.loads(r['after_on'])
    r['expect'] = (r['installed']['file_unchanged'] and r['installed']['snapshot_exit'] == 0
                   and (r['lane_read']['step_offer'] or {}).get('on') is True
                   and not r['lane_read']['notices_naming_file']
                   and after == {'offer': True, 'offer_rule': 'v2', 'later': {'x': 1}})
    ok &= r['expect']
    print(json.dumps(r), flush=True)
    # Damaged: expect installed leaves it; lane reads off and names the file
    # in a notice; turning on replaces it with {"offer": true}.
    r = run_case(args, out, 'damaged', b'{"offer": tru')
    r['expect'] = (r['installed']['file_unchanged'] and r['installed']['snapshot_exit'] == 0
                   and (r['lane_read']['step_offer'] or {}).get('on') is False
                   and bool(r['lane_read']['notices_naming_file']))
    ok &= r['expect']
    print(json.dumps(r), flush=True)
    # Wrong type with an unknown field: expect lane off and a notice; what
    # turning on writes is recorded (the unknown field is or is not kept).
    r = run_case(args, out, 'wrong-type', b'{"offer": "yes", "later": 1}')
    r['expect'] = (r['installed']['file_unchanged']
                   and (r['lane_read']['step_offer'] or {}).get('on') is False
                   and bool(r['lane_read']['notices_naming_file']))
    ok &= r['expect']
    print(json.dumps(r), flush=True)
    print(json.dumps({'passed': bool(ok)}), flush=True)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
