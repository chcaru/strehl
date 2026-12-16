"""Lane step-offer, rule 56: the option's file round trip with the installed
build. One scratch Capture settings folder (no camera host: its controller is
a closed local port; scratch receiver config, catalog and LOCALAPPDATA):

1. the lane's desktop turns the option on through the control interface (the
   switch's own operation) and shuts down: `capture-step-offer.json` holds
   `{"offer": true}`; a later field is then added by hand, as a newer
   desktop might write;
2. the installed build (a scratch copy of its package's `Strehl.exe`) opens
   Capture with that folder: it starts, reads its own files as before (its
   planner's switches as read, no notice about the folder's files), and
   leaves the file byte for byte as it was;
3. the lane's desktop opens it again: the option reads on, the later field
   is kept when it turns the option off.

    python -I roundtrip.py --lane EXE --installed EXE --out DIR

Prints one JSON line; exits 1 if a step fails.
"""
import argparse, hashlib, json, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
CTL = os.path.join(REPO, 'scripts', 'strehl-control.py')


def sha(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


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
        code, reply = self.ctl('shutdown')
        try:
            self.proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        return code


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--lane', required=True)
    a.add_argument('--installed', required=True)
    a.add_argument('--out', required=True)
    args = a.parse_args()
    out = os.path.abspath(args.out)
    folder = os.path.join(out, 'settings')
    os.makedirs(folder, exist_ok=True)
    settings = os.path.join(folder, 'capture.json')
    with open(settings, 'w') as f:
        json.dump({'controller': 'http://127.0.0.1:9', 'pairing_key': '5e17' * 12,
                   'receiver_config': os.path.join(folder, 'receiver.json')}, f)
    # The planner's switches as an owner's folder may hold them, to show
    # the installed build still reads its own file as before.
    with open(os.path.join(folder, 'capture-plan.json'), 'w') as f:
        json.dump({'plan': {'stillness_probe': True}}, f)
    offer = os.path.join(folder, 'capture-step-offer.json')
    r = {}
    ok = True
    # 1. The lane turns the option on.
    d = Desk(args.lane, out, 'lane-1', settings)
    d.start()
    code, reply = d.ctl('step-offer', 'on')
    r['lane_on'] = {'exit': code, 'error': reply.get('error')}
    code, snap = d.snapshot()
    r['lane_on']['tools_step_offer'] = ((snap.get('capture') or {}).get('tools') or {}).get('step_offer')
    r['lane_on']['shutdown'] = d.stop()
    with open(offer) as f:
        r['written'] = json.load(f)
    ok &= r['lane_on']['exit'] == 0 and r['written'] == {'offer': True}
    written = dict(r['written'], later={'kept': 1})
    with open(offer, 'w') as f:
        json.dump(written, f)
    before = sha(offer)
    plan_before = sha(os.path.join(folder, 'capture-plan.json'))
    # 2. The installed build opens Capture with that folder.
    d = Desk(args.installed, out, 'installed', settings)
    d.start()
    code, snap = d.snapshot()
    cap = snap.get('capture') or {}
    notices = [n for n in (snap.get('notices') or []) if n.get('source') in ('capture', 'Capture')]
    r['installed'] = {'snapshot_exit': code,
                      'plan_settings': ((cap.get('tools') or {}).get('calibration') or {}).get('plan_settings'),
                      'step_offer_key': 'step_offer' in (cap.get('tools') or {}),
                      'capture_notices': notices,
                      'version': snap.get('version')}
    r['installed']['shutdown'] = d.stop()
    r['installed']['file_unchanged'] = sha(offer) == before
    r['installed']['plan_file_unchanged'] = sha(os.path.join(folder, 'capture-plan.json')) == plan_before
    ok &= (code == 0 and r['installed']['file_unchanged'] and r['installed']['plan_file_unchanged']
           and (r['installed']['plan_settings'] or {}).get('plan', {}).get('stillness_probe') is True
           and not any('step-offer' in json.dumps(n) for n in notices))
    # 3. The lane reads it back, and keeps the later field when it saves.
    d = Desk(args.lane, out, 'lane-2', settings)
    d.start()
    code, snap = d.snapshot()
    r['lane_back'] = {'tools_step_offer': ((snap.get('capture') or {}).get('tools') or {}).get('step_offer')}
    code, reply = d.ctl('step-offer', 'off')
    r['lane_back']['off_exit'] = code
    r['lane_back']['shutdown'] = d.stop()
    with open(offer) as f:
        r['after_off'] = json.load(f)
    ok &= ((r['lane_back']['tools_step_offer'] or {}).get('on') is True and code == 0
           and r['after_off'] == {'offer': False, 'later': {'kept': 1}})
    r['passed'] = bool(ok)
    print(json.dumps(r), flush=True)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
