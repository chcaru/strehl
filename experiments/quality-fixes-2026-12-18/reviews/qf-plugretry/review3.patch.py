"""Second delta review: installs the review's tests in a scratch copy of the lane's head.

    python -I review3.patch.py COPY TESTDIR DESKTOP_CAPTURE_HOST_RS

- a gate (a loopback forwarder) in front of the stand-in PC, so that its port can be closed ("refuse") or
  accept and drop connections ("reset"), and a new receiver on the same folder and settings ("restart");
- `REVIEW_ARCHIVE=1` makes the stand-in PC store RAWs as archives, as a receiver with compression on does;
- the test module, and main's desktop state reader as a module, without its own tests.
"""
import os, sys
COPY, TESTS, DESKTOP = sys.argv[1:4]
SRC = os.path.join(COPY, 'crates', 'strehl-capture', 'src')
def read(p): return open(p, encoding='utf-8', newline='').read().replace('\r\n', '\n')
def write(p, t): open(p, 'w', encoding='utf-8', newline='\n').write(t)
def sub(t, old, new):
    assert t.count(old) == 1, (t.count(old), old)
    return t.replace(old, new)

p = os.path.join(SRC, 'pc-fixture.rs')
t = read(p)
t = sub(t, "    runtime: Option<tokio::runtime::Runtime>,\n}\nimpl Drop for Pc {",
"""    runtime: Option<tokio::runtime::Runtime>,
    gate: Arc<std::sync::atomic::AtomicU8>,
    upstream: Arc<Mutex<SocketAddr>>,
    settings: PathBuf,
    second: Mutex<Option<tokio::runtime::Runtime>>,
}
pub(crate) const GATE_PASS: u8 = 0;
pub(crate) const GATE_REFUSE: u8 = 1;
pub(crate) const GATE_RESET: u8 = 2;
/// The review's gate: passes bytes to `upstream`, or closes its port, or
/// accepts and drops.
fn gate(mode: Arc<std::sync::atomic::AtomicU8>, upstream: Arc<Mutex<SocketAddr>>) -> SocketAddr {
    let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
    let address = listener.local_addr().unwrap();
    listener.set_nonblocking(true).unwrap();
    std::thread::spawn(move || {
        let mut listener = Some(listener);
        let mut open: Vec<std::net::TcpStream> = Vec::new();
        loop {
            // The test is over: nobody else holds the gate.
            if Arc::strong_count(&mode) == 1 {
                return;
            }
            let now = mode.load(Ordering::SeqCst);
            if now != GATE_PASS {
                for s in open.drain(..) {
                    let _ = s.shutdown(std::net::Shutdown::Both);
                }
            }
            if now == GATE_REFUSE {
                listener = None;
            } else if listener.is_none() {
                match std::net::TcpListener::bind(address) {
                    Ok(l) => {
                        l.set_nonblocking(true).unwrap();
                        listener = Some(l);
                    }
                    Err(_) => {
                        std::thread::sleep(Duration::from_millis(5));
                        continue;
                    }
                }
            }
            match listener.as_ref().map(|l| l.accept()) {
                Some(Ok((s, _))) if now == GATE_PASS => {
                    s.set_nonblocking(false).unwrap();
                    let Ok(up) = std::net::TcpStream::connect(*upstream.lock().unwrap()) else {
                        continue;
                    };
                    for (mut a, mut b) in [
                        (s.try_clone().unwrap(), up.try_clone().unwrap()),
                        (up.try_clone().unwrap(), s.try_clone().unwrap()),
                    ] {
                        std::thread::spawn(move || {
                            let _ = std::io::copy(&mut a, &mut b);
                            let _ = b.shutdown(std::net::Shutdown::Both);
                            let _ = a.shutdown(std::net::Shutdown::Both);
                        });
                    }
                    open.push(s);
                    open.push(up);
                }
                Some(Ok((s, _))) => drop(s),
                _ => std::thread::sleep(Duration::from_millis(2)),
            }
        }
    });
    address
}
impl Pc {
    pub(crate) fn gate(&self, mode: u8) {
        self.gate.store(mode, Ordering::SeqCst);
    }
    pub(crate) fn gated(&self) -> u8 {
        self.gate.load(Ordering::SeqCst)
    }
    /// A new receiver process on the same settings and folder, unscripted.
    pub(crate) fn restart(&self) {
        let receiver = Receiver::open(self.settings.clone()).unwrap();
        let listener = std::net::TcpListener::bind("127.0.0.1:0").unwrap();
        listener.set_nonblocking(true).unwrap();
        *self.upstream.lock().unwrap() = listener.local_addr().unwrap();
        let runtime = tokio::runtime::Builder::new_multi_thread()
            .worker_threads(2)
            .enable_all()
            .build()
            .unwrap();
        let router = receiver.router();
        runtime.spawn(async move {
            axum::serve(
                tokio::net::TcpListener::from_std(listener).unwrap(),
                router.into_make_service_with_connect_info::<SocketAddr>(),
            )
            .await
            .unwrap();
        });
        *self.second.lock().unwrap() = Some(runtime);
    }
}
impl Drop for Pc {""")
t = sub(t, "        self.runtime.take().unwrap().shutdown_background();\n",
"""        self.runtime.take().unwrap().shutdown_background();
        if let Some(r) = self.second.lock().unwrap().take() {
            r.shutdown_background();
        }
""")
t = sub(t, "                compress_raw: false,\n", "                compress_raw: std::env::var_os(\"REVIEW_ARCHIVE\").is_some(),\n")
t = sub(t, "        let receiver = Receiver::open(config).unwrap();\n        let script", "        let settings = config.clone();\n        let receiver = Receiver::open(config).unwrap();\n        let script")
t = sub(t, "        Self {\n            address,\n            folder,\n            asked,\n            script,\n            runtime: Some(runtime),\n        }\n",
"""        let mode = Arc::new(std::sync::atomic::AtomicU8::new(GATE_PASS));
        let upstream = Arc::new(Mutex::new(address));
        let address = gate(mode.clone(), upstream.clone());
        Self {
            address,
            folder,
            asked,
            script,
            runtime: Some(runtime),
            gate: mode,
            upstream,
            settings,
            second: Mutex::new(None),
        }
""")
write(p, t)

# Main's reader of the host's state, as a module of this crate.
d = read(DESKTOP)
d = d[:d.index("#[cfg(test)]\n#[path = \"capture-host-tests.rs\"]")].replace("strehl_capture::", "crate::")
d = d.replace("//!", "//")
write(os.path.join(SRC, 'review3-desktop-state.rs'), d)
write(os.path.join(SRC, 'review3-worker-tests.rs'), read(os.path.join(TESTS, 'review3-worker-tests.rs')))
p = os.path.join(SRC, 'worker.rs')
t = read(p)
t += """
#[cfg(test)]
#[path = "review3-desktop-state.rs"]
#[allow(dead_code, unused_imports)]
mod review3_desktop;
#[cfg(test)]
#[path = "review3-worker-tests.rs"]
mod review3_worker_tests;
"""
write(p, t)
print('installed')
