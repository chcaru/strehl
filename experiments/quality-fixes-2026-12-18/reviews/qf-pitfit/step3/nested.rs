// The fault of member-plan.rs by itself: frames prepared in a rayon loop, each of which runs rayon
// loops of its own while it holds its thread's buffers. No build of the engine; compiled by hand with
//   rustc -O nested.rs -L dependency=<deps> --extern rayon=<librayon-*.rlib>
use rayon::prelude::*;
use std::cell::RefCell;
type Buffers = (Option<u32>, Vec<Vec<f32>>, Vec<f32>);
thread_local! { static CPU: RefCell<Buffers> = RefCell::new(Default::default()); }

fn borrowed<R>(f: impl FnOnce(&mut Buffers) -> R) -> R {
    CPU.with(|c| f(&mut c.borrow_mut()))
}
fn taken<R>(f: impl FnOnce(&mut Buffers) -> R) -> R {
    let mut buffers = CPU.take();
    let done = f(&mut buffers);
    CPU.set(buffers);
    done
}
// The shape of `values`: a parallel fill of the planes, then of the luma, then a sum.
fn measure(frame: usize, (_, planes, luma): &mut Buffers) -> f64 {
    let n = 60_000;
    planes.resize_with(4, Vec::new);
    for (k, p) in planes.iter_mut().enumerate() {
        p.resize(n, 0.0);
        p.par_iter_mut().enumerate().for_each(|(i, v)| *v = ((i * (k + 1) + frame) % 977) as f32);
    }
    luma.resize(n, 0.0);
    luma.par_iter_mut().zip(planes[1].par_iter().zip(planes[2].par_iter())).for_each(|(l, (a, b))| *l = 0.5 * (*a + *b));
    luma.par_iter().map(|v| *v as f64).sum()
}
fn round(take: bool) -> Vec<f64> {
    let mut out = vec![0.0; 24];
    out.par_iter_mut().enumerate().for_each(|(f, o)| *o = if take { taken(|b| measure(f, b)) } else { borrowed(|b| measure(f, b)) });
    out
}
fn main() {
    std::panic::set_hook(Box::new(|_| {}));
    let alone: Vec<f64> = (0..24).map(|f| measure(f, &mut Default::default())).collect();
    for take in [false, true] {
        let (mut ended, mut wrong, mut words) = (0, 0, String::new());
        for _ in 0..300 {
            match std::panic::catch_unwind(|| round(take)) {
                Ok(v) => wrong += usize::from(v != alone),
                Err(e) => { ended += 1; words = e.downcast_ref::<String>().cloned().or(e.downcast_ref::<&str>().map(|s| s.to_string())).unwrap_or_default(); }
            }
        }
        println!("{}: {ended} of 300 rounds of 24 frames ended in a panic {words:?}; {wrong} rounds with another value", if take { "taken   " } else { "borrowed" });
    }
}
#[cfg(test)]
mod tests {
    // The lane's own test, over both bodies.
    macro_rules! inside { ($name:ident, $with:path) => { #[test] fn $name() {
        let inner = $with(|outer: &mut super::Buffers| {
            outer.2 = vec![1.0; 3];
            let inner = $with(|inner: &mut super::Buffers| std::mem::replace(&mut inner.2, vec![2.0]).len());
            assert_eq!(outer.2, [1.0; 3]);
            inner
        });
        assert_eq!((inner, $with(|b: &mut super::Buffers| b.2.len())), (0, 3));
    } } }
    inside!(with_the_mend, super::taken);
    inside!(with_mains_borrow, super::borrowed);
}
