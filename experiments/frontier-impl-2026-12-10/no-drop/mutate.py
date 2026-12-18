"""Lane no-drop: the mutation check. Each wrong fix below is applied to the source (each snippet must occur once),
the lane's tests are run, and the file is put back byte for byte. A mutation is caught when the tests fail.

    python -I mutate.py WORKTREE CARGO_PS1 LOGDIR

Run with the switch on (the default); the tests' off branches are main's behaviour and are run by the off suite.
"""
import pathlib
import subprocess
import sys

tree, cargo, logdir = map(pathlib.Path, sys.argv[1:4])
# An optional fourth argument runs only the listed mutations (1-based, comma-separated).
ONLY = {int(x) for x in sys.argv[4].split(',')} if len(sys.argv) > 4 else None
SRC = tree / 'crates' / 'strehl-ui' / 'src'
MUTATIONS = [
    ("N1 a request made while one is pending is refused again (main's send)", 'capture-client.rs',
     "        if outbox::on() {\n            return self.send_in_order(work, None);",
     "        if false {\n            return self.send_in_order(work, None);"),
    ("N4 a Stop leaves the waiting moves to go after it", 'capture-outbox.rs',
     "        if item.kind == Kind::Stop {",
     "        if false {"),
    ("N4 Stop and releases wait behind ordinary requests", 'capture-outbox.rs',
     "                    .unwrap_or(self.waiting.len());",
     "                    .map(|_| self.waiting.len())\n                    .unwrap_or(self.waiting.len());"),
    ("N4 a stopped pass's waiting move still fires", 'capture-pass-requests.rs',
     '            .drop_owned(self.pass_requests.epoch, "the calibration ended")',
     '            .drop_owned(u64::MAX, "the calibration ended")'),
    ("N4 drop_owner takes every request, not only the pass's", 'capture-outbox.rs',
     "            if w.owner == Some(owner) && w.kind == Kind::Ordinary {",
     "            if w.kind == Kind::Ordinary {"),
    ("N1/F1 a change seen since this desktop's reply is taken as its own", 'capture-client.rs',
     "if w.behind && made == base && now == Some(caused) =>",
     "if w.behind && made == base =>"),
    ("N1 a request that waited too long is still sent", 'capture-outbox.rs',
     "            if now.duration_since(w.since) > MAX_AGE {",
     "            if false {"),
    ("N1 the line has no bound", 'capture-outbox.rs',
     "        if self.waiting.len() >= MAX_WAITING {",
     "        if false {"),
    ("the same request is queued twice in a row", 'capture-outbox.rs',
     "            .is_some_and(|w| w.key == item.key && w.owner == item.owner)",
     "            .is_some_and(|_| false)"),
    ("N2 a refused hold request does not stop the pass", 'capture-pass-requests.rs',
     "                if stop {",
     "                if false {"),
    ("N2 the pass does not follow its hold request", 'capture-pass-requests.rs',
     "        self.pass_requests.stand = Some(id);",
     "        let _ = id;"),
    ("N3 a refused move leaves the pass waiting", 'capture-pass-requests.rs',
     '                return Some(format!("The camera host did not take {words}: {why}"));',
     "                let _ = why;"),
    ("N6 a hold request of the host is logged at every poll", 'capture-outbox.rs',
     "            if self.seen_hold_requests.contains(&id) {",
     "            if false {"),
    ("N1 a refused request's answer is not kept for its caller", 'capture-outbox.rs',
     "        self.outcomes.push_back((id.to_owned(), error));",
     "        let _ = (id, error);"),
    # Second commit: the leaving heartbeat (STREHL_HOLD_LEAVING).
    ("L3 the leaving heartbeat is posted with the switch off", 'capture-hold-link.rs',
     "        if !self.leave {\n            return None;\n        }",
     "        if false {\n            return None;\n        }"),
    ("L1 the agent's heartbeats go on after the leaving one", 'capture-hold-link.rs',
     "            if left.is_some_and(|t| t.elapsed() < REVOKE_AFTER) {",
     "            if false {"),
    ("L1 the leaving heartbeat lists the holds", 'capture-hold-link.rs',
     "                        names: Vec::new(),\n                        desktop: Some(id.clone()),",
     "                        names: vec![\"Heating\".into()],\n                        desktop: Some(id.clone()),"),
    # (An earlier mutation here only set the mark without holding the lock while posting; it still waited for the
    # heartbeat under way, so it was equivalent and is replaced by this one.)
    ("L1 a heartbeat does not hold the order while it is posted", 'capture-hold-link.rs',
     "        let order = me.as_ref().map(|_| self.order.lock().unwrap());",
     "        let order = me.as_ref().map(|_| *self.order.lock().unwrap());"),
    ("L2 a second close waits for the leaving heartbeat", 'app-editing.rs',
     "        // Lane no-drop: closing again does not wait for the leaving step.\n        self.left = true;",
     "        // Lane no-drop: closing again does not wait for the leaving step.\n        let _ = self.left;"),
    ("a cancelled close never lists its holds again", 'capture-hold-link.rs',
     "            && left.take().is_some()\n            && self.log",
     "            && left.is_some()\n            && self.log"),
    # Review round: findings 1, 2, 4 and 5.
    ("F1 a poll's change is taken as this desktop's own (another controller's plan change overwritten)",
     'capture-client.rs',
     "        line.own = match (reply, line.in_flight_made) {\n            (true, Some(made)) => s",
     "        line.own = match (reply, line.in_flight_made) {\n            (_, Some(made)) => s"),
    ("F2 Stop, Pause and releases greyed while requests wait", 'capture-client.rs',
     "        self.fresh() && (outbox::on() || !self.pending)",
     "        self.fresh() && !self.pending"),
    ("F5 a calibration's tool requests are not the pass's", 'capture-pass-requests.rs',
     "    (outbox::on() && (ws.pass.running() || ws.calibration.running()))",
     "    (outbox::on() && false)"),
    ("F4 the log file is never turned over", 'capture-outbox.rs',
     "        if std::fs::metadata(path).is_ok_and(|m| m.len() > max) {",
     "        if false {"),
    # Second review: finding A and note D.
    ("A a pass's end takes out a release waiting", 'capture-outbox.rs',
     "            if w.owner == Some(owner) && w.kind == Kind::Ordinary {",
     "            if w.owner == Some(owner) {"),
    ("A an owner's request taken out is not said on the workspace's line", 'capture-pass-requests.rs',
     "        if !others.is_empty() {",
     "        if false {"),
    ("D the refused stand's words do not say what to do", 'capture-pass-requests.rs',
     "                        stand_next_step(view.as_ref())",
     "                        String::new()"),
    # Third look: T4, the first guard alone.
    ("T4 a release made during a pass carries its number", 'capture-client.rs',
     "        let owner = owner.filter(|_| kind == outbox::Kind::Ordinary);",
     "        let owner = owner;"),
]
FILTER = 'test --locked -p strehl-ui -- outbox::tests pass_requests::tests hold_link::tests hold_close flight::tests::stop_and_pause'
results = []
for i, (name, file, old, new) in enumerate(MUTATIONS, 1):
    if ONLY is not None and i not in ONLY:
        continue
    path = SRC / file
    raw = path.read_bytes()
    text = raw.decode('utf-8')
    crlf = '\r\n' in text
    norm = text.replace('\r\n', '\n')
    n = norm.count(old)
    if n != 1:
        results.append('M%d %s | snippet found %d times | NOT RUN' % (i, name, n))
        continue
    mutated = norm.replace(old, new)
    if crlf:
        mutated = mutated.replace('\n', '\r\n')
    path.write_bytes(mutated.encode('utf-8'))
    log = logdir / ('mutate-%d.log' % i)
    try:
        p = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(cargo), '-Log',
                            str(log), '-Cmd', FILTER], capture_output=True, text=True)
        code = p.returncode
    finally:
        path.write_bytes(raw)
    raw_log = log.read_bytes() if log.exists() else b''
    # Windows PowerShell writes the log as UTF-16 with a byte-order mark.
    body = (raw_log.decode('utf-16') if raw_log[:2] in (b'\xff\xfe', b'\xfe\xff')
            else raw_log.decode('utf-8', 'replace'))
    compiled = 'Compiling strehl-ui' in body
    failed = sorted({l.split('::')[-1].split(' ...')[0] for l in body.splitlines() if l.endswith('FAILED')
                     and l.startswith('test ')})
    caught = code != 0
    results.append('M%d %s | %s | exit %d | %s' % (i, name, 'compiled' if compiled else 'NOT COMPILED', code,
                                                    ('caught: ' + ', '.join(failed)) if failed else
                                                    ('caught (build)' if caught else 'NOT CAUGHT')))
    print(results[-1], flush=True)
print('\n'.join(results))
