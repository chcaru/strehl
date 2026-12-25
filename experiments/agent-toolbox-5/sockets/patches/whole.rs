//! A vote of one's own, for the socket on the processor (`sockets.md`, routes B and C).
//! This one is the engine's own vote written out, so it must change nothing: the null.
//! Built with `rustc` alone, as a WebAssembly module or as a library.
#[path = "../../../../crates/strehl-core/src/portable-math.rs"]
#[allow(dead_code)]
mod portable_math;

/// Where the votes asked for lie. The engine fills it; its form is the socket's.
#[repr(C)]
pub struct At {
    pub plane: u32,
    pub level: u32,
    pub width: u32,
    pub first: u32,
    pub beta: f32,
    pub gate: f32,
    pub p: f32,
    pub levels: f32,
    pub unit_min: f32,
}

#[inline]
fn vote_of(at: &At, ev: f32, vv: f32) -> f32 {
    let v = vv.max(0.0);
    let eff = (at.beta * v).max(at.unit_min) * ev / at.levels;
    let floor = at.gate * at.beta * v;
    let excess = (eff - floor).max(0.0);
    if excess <= 0.0 {
        return 0.0;
    }
    let r = excess / floor.max(1.0) / 64.0;
    if at.p == 1.0 {
        r
    } else if at.p == 2.0 {
        r * r
    } else {
        portable_math::exp((at.p * portable_math::ln(r)).clamp(-60.0, 80.0))
    }
}

/// # Safety
/// The engine passes `n` readable `ev` and `vv` and `n` writable `w`.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn vote(at: *const At, n: u32, ev: *const f32, vv: *const f32, w: *mut f32) {
    let n = n as usize;
    let (at, ev, vv, w) = unsafe {
        (
            &*at,
            std::slice::from_raw_parts(ev, n),
            std::slice::from_raw_parts(vv, n),
            std::slice::from_raw_parts_mut(w, n),
        )
    };
    for ((w, ev), vv) in w.iter_mut().zip(ev).zip(vv) {
        *w = vote_of(at, *ev, *vv);
    }
}

/// Room for the engine to write into, when this is a module with a memory of its own.
#[cfg(target_arch = "wasm32")]
#[unsafe(no_mangle)]
pub extern "C" fn room(bytes: u32) -> *mut u8 {
    Vec::leak(vec![0u64; bytes as usize / 8 + 1])
        .as_mut_ptr()
        .cast()
}
