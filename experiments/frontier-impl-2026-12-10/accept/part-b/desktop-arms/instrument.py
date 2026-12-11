"""Experiment only (never committed): time every Connection::snapshot clone in the desktop.

    python instrument.py <tree>

With STREHL_EXPERIMENT_SNAPSHOT_TIMING set, each call adds its clone time to two process-wide counters, and every
2000th call prints `snapshot-timing calls=N total_us=T` to stderr (the offscreen log). Unset, one relaxed load.
"""
import pathlib
import sys

p = pathlib.Path(sys.argv[1]) / 'crates/strehl-ui/src/capture-client.rs'
t = p.read_text(encoding='utf-8')
old = """    pub fn snapshot(&self) -> Snapshot {
        let mut s = self.shared.lock().unwrap().clone();"""
new = """    pub fn snapshot(&self) -> Snapshot {
        static ON: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
        static CALLS: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
        static NANOS: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
        let on = *ON.get_or_init(|| std::env::var_os("STREHL_EXPERIMENT_SNAPSHOT_TIMING").is_some());
        let t0 = std::time::Instant::now();
        let mut s = self.shared.lock().unwrap().clone();
        if on {
            use std::sync::atomic::Ordering::Relaxed;
            let n = NANOS.fetch_add(t0.elapsed().as_nanos() as u64, Relaxed);
            let c = CALLS.fetch_add(1, Relaxed) + 1;
            if c % 2000 == 0 {
                eprintln!("snapshot-timing calls={c} total_us={}", n / 1000);
            }
        }"""
assert t.count(old) == 1, p
p.write_text(t.replace(old, new), encoding='utf-8')
print('patched', p)
