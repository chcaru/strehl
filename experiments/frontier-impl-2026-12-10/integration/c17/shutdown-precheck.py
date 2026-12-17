"""Candidate 17, install pre-check: does the control helper's `shutdown` behave on candidate 17 as on candidate 16?

  python -I shutdown-precheck.py <c16 Strehl.exe> <c17 Strehl.exe> <scratch folder>

For each build, headless desktops launched by scripts/strehl-control.py (`launch --capture`), each with a scratch
LOCALAPPDATA, catalog and Capture settings (a dead-end controller, 127.0.0.1:9; no host, no receiver, no hold):
  a  plain `shutdown` on an idle desktop;
  b  a stale shutdown: one snapshot (revision R), then a workspace change through the control interface
     (`create_project`, at R, so the revision moves on), then `call` with {"expected_revision": R, shutdown};
  c  right after that change, the helper's own `shutdown` (it reads a fresh snapshot first).
Prints one JSON line per case and build with the exit code, the helper's printed text and whether the process
ended. Every STREHL_* variable is stripped. Exits 0 when it ran to the end (the verdict is read from the lines).
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
CTL = os.path.join(REPO, 'scripts', 'strehl-control.py')


class Desk:
    def __init__(self, exe, folder):
        self.exe, self.folder = exe, folder
        os.makedirs(os.path.join(folder, 'local'), exist_ok=True)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
        self.env['LOCALAPPDATA'] = os.path.join(folder, 'local')
        self.session = os.path.join(folder, 'session.json')
        self.settings = os.path.join(folder, 'capture.json')
        with open(self.settings, 'w') as f:
            json.dump({'controller': 'http://127.0.0.1:9', 'pairing_key': '5e17' * 12,
                       'receiver_config': os.path.join(folder, 'receiver.json')}, f)
        self.pid = None

    def ctl(self, *args, stdin=None):
        p = subprocess.run([sys.executable, '-I', CTL, '--exe', self.exe, '--session-file', self.session,
                            '--timeout', '120', *args], capture_output=True, text=True, env=self.env, input=stdin)
        return p.returncode, (p.stdout + p.stderr).strip()

    def launch(self):
        code, out = self.ctl('launch', '--capture', '--capture-settings', self.settings,
                             '--catalog', os.path.join(self.folder, 'catalog.json'))
        if code != 0:
            raise RuntimeError(f'launch exit {code}: {out[-400:]}')
        self.pid = json.loads(out.splitlines()[-1])['data']['pid']
        time.sleep(3.0)

    def alive(self):
        out = subprocess.run(['tasklist', '/FI', f'PID eq {self.pid}', '/NH'], capture_output=True, text=True).stdout
        return str(self.pid) in out

    def gone_within(self, seconds):
        end = time.time() + seconds
        while time.time() < end:
            if not self.alive():
                return True
            time.sleep(0.25)
        return False

    def revision(self):
        code, out = self.ctl('snapshot')
        return json.loads(out.splitlines()[-1])['data']['revision']

    def call(self, request):
        return self.ctl('call', '--request', '-', stdin=json.dumps(request))

    def stop_by_pid(self):
        if self.pid and self.alive():
            subprocess.run(['taskkill', '/PID', str(self.pid), '/F'], capture_output=True)


def main():
    builds = {'c16': os.path.abspath(sys.argv[1]), 'c17': os.path.abspath(sys.argv[2])}
    out = os.path.abspath(sys.argv[3])
    for name, exe in builds.items():
        # a: an idle desktop, plain shutdown.
        d = Desk(exe, os.path.join(out, name, 'a'))
        try:
            d.launch()
            code, text = d.ctl('shutdown')
            print(json.dumps({'build': name, 'case': 'a', 'exit': code, 'text': text[-300:],
                              'process_ended': d.gone_within(30)}), flush=True)
        finally:
            d.stop_by_pid()
        # b and c: a stale shutdown, then a fresh one.
        d = Desk(exe, os.path.join(out, name, 'bc'))
        try:
            d.launch()
            r = d.revision()
            code, text = d.call({'expected_revision': r, 'command': {'operation': 'create_project',
                                                                     'name': 'precheck'}})
            r2 = d.revision()
            print(json.dumps({'build': name, 'case': 'change', 'exit': code, 'revision_before': r,
                              'revision_after': r2, 'text': text[-200:]}), flush=True)
            code, text = d.call({'expected_revision': r, 'command': {'operation': 'shutdown'}})
            print(json.dumps({'build': name, 'case': 'b', 'exit': code, 'text': text[-300:],
                              'process_alive_after': d.alive()}), flush=True)
            code, text = d.ctl('shutdown')
            print(json.dumps({'build': name, 'case': 'c', 'exit': code, 'text': text[-300:],
                              'process_ended': d.gone_within(30)}), flush=True)
        finally:
            d.stop_by_pid()


if __name__ == '__main__':
    main()
