"""The new whole-run tests on the code of 2cb552a1a, in a scratch checkout.
Only test support is added there: the stand-in bridge, the PC and camera
stand-ins without the limits (that code has none to shorten, so lengths are
the host's own: N = 1), and exposures of 1.5 s so that a group is longer than
the 5 s after which the free space is read again."""
import re, sys
new, old = (a + '/crates/strehl-capture/src/' for a in sys.argv[1:3])
def read(p): return open(p, encoding='utf-8', newline='').read().replace('\r\n', '\n')
def write(p, s): open(p, 'w', encoding='utf-8', newline='\n').write(s)
def rep(s, o, n, c=1):
    assert s.count(o) == c, (s.count(o), o[:80])
    return s.replace(o, n)

b, nb = read(old + 'backend.rs'), read(new + 'backend.rs')
a = nb.index('    /// Test support (qf-pcread): a four-shot bridge')
stand = nb[a:nb.index('    fn connect_mode(', a)]
write(old + 'backend.rs', rep(b, '    fn connect_mode(executable', stand + '    fn connect_mode(executable'))

f = read(new + 'pc-fixture.rs')
f = f[:f.index("/// The host's limits, `n` times shorter.")] + f[f.index('/// One exposure: its plane'):]
f = f[:f.index('    pub(crate) fn sink(')] + f[f.index('    fn config(&self'):]
f = rep(f, '        limits: Limits,\n', '')
f = rep(f, '        let mut sink = PcCamera', '        let sink = PcCamera')
f = rep(f, '        sink.limits = limits;\n', '')
f = rep(f, 'pc: PcCamera::with(Native::stand_in(), sink, uploads),', '''pc: PcCamera {
                inner: Native::stand_in(), sink, uploads, run: None, ordinal: 0, planes: 0,
                repeat: false, retake: None, planned_frames: 0, raw_limit: MAX_RAW,
                capacity_at: Instant::now(), run_capacity_at: None, model: None, iso: None, run_free: None,
            },''')
f = re.sub(r'    fn pc_absence.*?\n    }\n', '', f, flags=re.S)
f = re.sub(r'    fn finish_run.*?\n    }\n', '', f, flags=re.S)
f = rep(f, 'self.pc.finish_run()?', 'self.pc.uploads.finish()?')
write(old + 'pc-fixture.rs', f)
write(old + 'transfer.rs', rep(read(old + 'transfer.rs'), '#[cfg(test)]\nmod tests {', '#[cfg(test)]\n#[path = "pc-fixture.rs"]\npub(crate) mod fixture;\n\n#[cfg(test)]\nmod tests {'))

t = read(new + 'worker-pcread-tests.rs')
t = rep(t, 'const N: u32 = 20;', 'const N: u32 = 1;')
t = rep(t, 'Self::with(N, false)', 'Self::with(false)')
t = rep(t, 'fn with(n: u32, checks: bool)', 'fn with(checks: bool)')
t = rep(t, '        let limits = crate::transfer::fixture::shorter(n);\n', '')
t = rep(t, '60 + 400 / u64::from(n)', '330')
t = t.replace('Rig::with(N, true)', 'Rig::with(true)')
t = re.sub(r'\n +limits,', '', t)
t = rep(t, 'Duration::from_millis(60)', 'Duration::from_millis(1500)')
for name in ['the_light_kept_for', 'a_reconnect_keeps', 'absences_at_the_hosts_real', 'the_next_start_sends']:
    i = t.index('fn ' + name)
    a = t.rindex('\n\n///', 0, i)
    e = t.index('\n}\n', i) + 3
    t = t[:a] + '\n' + t[e:]
write(old + 'worker-pcread-tests.rs', t)
write(old + 'worker.rs', rep(read(old + 'worker.rs'), '#[cfg(test)]\n#[path = "worker-plugretry-tests.rs"]', '#[cfg(test)]\n#[path = "worker-pcread-tests.rs"]\nmod pcread_tests;\n#[cfg(test)]\n#[path = "worker-plugretry-tests.rs"]'))
