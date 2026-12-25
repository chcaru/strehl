// The counting slots of `measured-assembly.rs` (AssemblySlot) and `pixel-shift-exact.rs` (Slot) by themselves: at most two groups are assembled at
// once, and a slot is held while the assembly runs rayon loops of its own. Where the groups are themselves items of a rayon loop on the same pool, a
// thread that waits in such a loop may begin the next group and wait for a slot that its own stack holds. No build of the engine; compiled by hand with
//   rustc -O nested-slots.rs -L dependency=<deps> --extern rayon=<librayon-*.rlib>
// `nested-slots <pool threads> <items at once> <groups> <held 0|1> <rounds>` prints `done`, or is still there when the caller stops it (nested-slots.sh).
use rayon::prelude::*;
use std::sync::{atomic::{AtomicUsize, Ordering::Relaxed}, Condvar, Mutex};
static N: Mutex<usize> = Mutex::new(0);
static FREE: Condvar = Condvar::new();
struct Slot;
impl Slot {
    fn take() -> Self {
        let mut n = N.lock().unwrap();
        while *n >= 2 { n = FREE.wait(n).unwrap(); }
        *n += 1;
        Self
    }
}
impl Drop for Slot {
    fn drop(&mut self) { *N.lock().unwrap() -= 1; FREE.notify_one(); }
}
fn work(v: &mut [f32], k: usize) {
    v.par_chunks_mut(512).enumerate().for_each(|(i, c)| for x in c { *x = (*x + (i * k % 977) as f32).sqrt(); });
}
fn main() {
    let a: Vec<usize> = std::env::args().skip(1).map(|v| v.parse().unwrap()).collect();
    let pool = rayon::ThreadPoolBuilder::new().num_threads(a[0]).build().unwrap();
    for _ in 0..a[4] {
        let next = AtomicUsize::new(0);
        // As `gather_restoration_references`: so many at once, each takes the next group when it is free.
        pool.install(|| (0..a[1]).into_par_iter().for_each(|_| {
            let mut v = vec![1f32; 400_000];
            loop {
                let k = next.fetch_add(1, Relaxed);
                if k >= a[2] { break; }
                work(&mut v, k);
                let slot = (a[3] == 1).then(Slot::take);
                for i in 0..4 { work(&mut v, k + i); }
                drop(slot);
                work(&mut v, k);
            }
        }));
    }
    println!("done");
}
