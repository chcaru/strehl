//! The kernel language of the probe: one trait of total, strict operations.
//!
//! A kernel is a Rust function generic over [`Val`]. Each implementation of the
//! trait is one READING of the kernel: a scalar f32, sixteen lanes of AVX-512, a
//! tape. The tape is then printed as WGSL, interpreted a block at a time without a
//! compiler, read for its reach, or mutated.
//!
//! An operation is defined by its result, never by a recipe: `div` is the f32
//! nearest to the real quotient, `ln` and `exp` are `portable_math`'s values. A
//! backend may reach that value in any way that is exact.
use std::cell::RefCell;

pub trait Val: Copy {
    type M: Copy;
    type U: Copy;
    fn k(c: f32) -> Self;
    fn add(self, o: Self) -> Self;
    fn sub(self, o: Self) -> Self;
    fn mul(self, o: Self) -> Self;
    fn div(self, o: Self) -> Self;
    fn max(self, o: Self) -> Self;
    fn min(self, o: Self) -> Self;
    fn gt(self, o: Self) -> Self::M;
    fn ge(self, o: Self) -> Self::M;
    fn le(self, o: Self) -> Self::M {
        o.ge(self)
    }
    fn sel(m: Self::M, a: Self, b: Self) -> Self;
    fn ln(self) -> Self;
    fn exp(self) -> Self;
    /// Correctly rounded.
    fn sqrt(self) -> Self;
    /// `f()` where `m` holds, `els` elsewhere; the work of `f` may be skipped
    /// where no lane needs it.
    fn when(m: Self::M, els: Self, f: impl FnOnce() -> Self) -> Self;
    /// Run `f` if any lane needs it. Its stores carry their own masks.
    fn any(m: Self::M, f: impl FnOnce());
    fn and(a: Self::M, b: Self::M) -> Self::M;
    fn not(a: Self::M) -> Self::M;
    // integers of the same width, for bit work and slots
    fn uk(c: u32) -> Self::U;
    fn bits(self) -> Self::U;
    fn of_bits(u: Self::U) -> Self;
    fn uadd(a: Self::U, b: Self::U) -> Self::U;
    fn usub(a: Self::U, b: Self::U) -> Self::U;
    fn ushr(a: Self::U, n: u32) -> Self::U;
    fn ushl(a: Self::U, n: u32) -> Self::U;
    /// `a % 6` for `a < 2^12`.
    fn umod6(a: Self::U) -> Self::U;
    fn ule(a: Self::U, b: Self::U) -> Self::M;
    fn ueq(a: Self::U, b: Self::U) -> Self::M;
    fn usel(m: Self::M, a: Self::U, b: Self::U) -> Self::U;
}

/// A place's own memory: `slot` and `term` address values that belong to it
/// alone, so no kernel can write where another place reads.
pub trait Mem<V: Val> {
    fn load(&self, slot: V::U, term: u32) -> V;
    fn store(&self, m: V::M, slot: V::U, term: u32, v: V);
}

// ------------------------------------------------------------------ scalar
impl Val for f32 {
    type M = bool;
    type U = u32;
    #[inline(always)]
    fn k(c: f32) -> f32 { c }
    #[inline(always)]
    fn add(self, o: f32) -> f32 { self + o }
    #[inline(always)]
    fn sub(self, o: f32) -> f32 { self - o }
    #[inline(always)]
    fn mul(self, o: f32) -> f32 { self * o }
    #[inline(always)]
    fn div(self, o: f32) -> f32 { self / o }
    #[inline(always)]
    fn max(self, o: f32) -> f32 { if self > o { self } else { o } }
    #[inline(always)]
    fn min(self, o: f32) -> f32 { if self < o { self } else { o } }
    #[inline(always)]
    fn gt(self, o: f32) -> bool { self > o }
    #[inline(always)]
    fn ge(self, o: f32) -> bool { self >= o }
    #[inline(always)]
    fn sel(m: bool, a: f32, b: f32) -> f32 { if m { a } else { b } }
    #[inline(always)]
    fn ln(self) -> f32 { strehl_core::portable_math::ln(self) }
    #[inline(always)]
    fn exp(self) -> f32 { strehl_core::portable_math::exp(self) }
    #[inline(always)]
    fn sqrt(self) -> f32 { f32::sqrt(self) }
    #[inline(always)]
    fn when(m: bool, els: f32, f: impl FnOnce() -> f32) -> f32 { if m { f() } else { els } }
    #[inline(always)]
    fn any(m: bool, f: impl FnOnce()) { if m { f() } }
    #[inline(always)]
    fn and(a: bool, b: bool) -> bool { a & b }
    #[inline(always)]
    fn not(a: bool) -> bool { !a }
    #[inline(always)]
    fn uk(c: u32) -> u32 { c }
    #[inline(always)]
    fn bits(self) -> u32 { self.to_bits() }
    #[inline(always)]
    fn of_bits(u: u32) -> f32 { f32::from_bits(u) }
    #[inline(always)]
    fn uadd(a: u32, b: u32) -> u32 { a.wrapping_add(b) }
    #[inline(always)]
    fn usub(a: u32, b: u32) -> u32 { a.wrapping_sub(b) }
    #[inline(always)]
    fn ushr(a: u32, n: u32) -> u32 { a >> n }
    #[inline(always)]
    fn ushl(a: u32, n: u32) -> u32 { a << n }
    #[inline(always)]
    fn umod6(a: u32) -> u32 { a % 6 }
    #[inline(always)]
    fn ule(a: u32, b: u32) -> bool { a <= b }
    #[inline(always)]
    fn ueq(a: u32, b: u32) -> bool { a == b }
    #[inline(always)]
    fn usel(m: bool, a: u32, b: u32) -> u32 { if m { a } else { b } }
}

// ------------------------------------------------------------- sixteen lanes
#[cfg(target_feature = "avx512f")]
pub mod wide {
    use super::{Mem, Val};
    use core::arch::x86_64::*;
    use strehl_core::portable_math as pm;
    #[derive(Clone, Copy)]
    pub struct F16(pub __m512);

    macro_rules! u { ($e:expr) => { unsafe { $e } }; }

    #[inline(always)]
    fn ln8(x: __m512) -> __m512 {
        // portable_math::ln, the same f64 operations in the same order, two
        // halves of eight. Zero, infinity and subnormals are put right after.
        u!({
            let sub = _mm512_cmplt_ps_mask(x, _mm512_set1_ps(f32::MIN_POSITIVE));
            let y = _mm512_mask_mul_ps(x, sub, x, _mm512_set1_ps(16_777_216.0));
            let bits = _mm512_castps_si512(y);
            let mut e = _mm512_sub_epi32(
                _mm512_and_si512(_mm512_srli_epi32::<23>(bits), _mm512_set1_epi32(255)),
                _mm512_set1_epi32(127),
            );
            e = _mm512_mask_sub_epi32(e, sub, e, _mm512_set1_epi32(24));
            let m = _mm512_castsi512_ps(_mm512_or_si512(
                _mm512_and_si512(bits, _mm512_set1_epi32(0x007f_ffff)),
                _mm512_set1_epi32(0x3f80_0000),
            ));
            let half = |m: __m256, e: __m256i| -> __m256 {
                let mut m = _mm512_cvtps_pd(m);
                let mut e = _mm512_cvtepi32_pd(e);
                let one = _mm512_set1_pd(1.0);
                let big = _mm512_cmp_pd_mask::<_CMP_GT_OQ>(m, _mm512_set1_pd(std::f64::consts::SQRT_2));
                m = _mm512_mask_mul_pd(m, big, m, _mm512_set1_pd(0.5));
                e = _mm512_mask_add_pd(e, big, e, one);
                let s = _mm512_div_pd(_mm512_sub_pd(m, one), _mm512_add_pd(m, one));
                let s2 = _mm512_mul_pd(s, s);
                let mut p = _mm512_set1_pd(pm::LN_SERIES[11]);
                let mut k = 11;
                while k > 0 {
                    k -= 1;
                    p = _mm512_add_pd(_mm512_mul_pd(p, s2), _mm512_set1_pd(pm::LN_SERIES[k]));
                }
                let lnm = _mm512_mul_pd(_mm512_mul_pd(_mm512_set1_pd(2.0), s), p);
                _mm512_cvtpd_ps(_mm512_add_pd(
                    _mm512_mul_pd(e, _mm512_set1_pd(std::f64::consts::LN_2)),
                    lnm,
                ))
            };
            let lo = half(_mm512_castps512_ps256(m), _mm512_castsi512_si256(e));
            let hi = half(_mm512_extractf32x8_ps::<1>(m), _mm512_extracti64x4_epi64::<1>(e));
            let r = _mm512_insertf32x8::<1>(_mm512_castps256_ps512(lo), hi);
            let zero = _mm512_cmp_ps_mask::<_CMP_EQ_OQ>(x, _mm512_setzero_ps());
            let inf = _mm512_cmp_ps_mask::<_CMP_EQ_OQ>(x, _mm512_set1_ps(f32::INFINITY));
            let r = _mm512_mask_mov_ps(r, zero, _mm512_set1_ps(f32::NEG_INFINITY));
            _mm512_mask_mov_ps(r, inf, x)
        })
    }

    #[inline(always)]
    fn exp8(x: __m512) -> __m512 {
        u!({
            let half = |x: __m256| -> __m256 {
                let xd = _mm512_cvtps_pd(x);
                let k = _mm512_roundscale_pd::<0x09>(_mm512_add_pd(
                    _mm512_mul_pd(xd, _mm512_set1_pd(std::f64::consts::LOG2_E)),
                    _mm512_set1_pd(0.5),
                ));
                let r = _mm512_sub_pd(xd, _mm512_mul_pd(k, _mm512_set1_pd(std::f64::consts::LN_2)));
                let mut p = _mm512_set1_pd(pm::EXP_SERIES[14]);
                let mut n = 14;
                while n > 0 {
                    n -= 1;
                    p = _mm512_add_pd(_mm512_mul_pd(p, r), _mm512_set1_pd(pm::EXP_SERIES[n]));
                }
                // Times 2^k: exact in f64 for |k| <= 151, in one step or two.
                let ki = _mm512_cvtpd_epi64(k);
                let two = _mm512_castsi512_pd(_mm512_slli_epi64::<52>(_mm512_add_epi64(ki, _mm512_set1_epi64(1023))));
                _mm512_cvtpd_ps(_mm512_mul_pd(p, two))
            };
            let y = _mm512_min_ps(_mm512_max_ps(x, _mm512_set1_ps(-104.0)), _mm512_set1_ps(89.0));
            let r = _mm512_insertf32x8::<1>(
                _mm512_castps256_ps512(half(_mm512_castps512_ps256(y))),
                half(_mm512_extractf32x8_ps::<1>(y)),
            );
            let over = _mm512_cmp_ps_mask::<_CMP_GT_OQ>(x, _mm512_set1_ps(89.0));
            let under = _mm512_cmp_ps_mask::<_CMP_LT_OQ>(x, _mm512_set1_ps(-104.0));
            let r = _mm512_mask_mov_ps(r, over, _mm512_set1_ps(f32::INFINITY));
            _mm512_mask_mov_ps(r, under, _mm512_setzero_ps())
        })
    }

    impl Val for F16 {
        type M = __mmask16;
        type U = __m512i;
        #[inline(always)]
        fn k(c: f32) -> F16 { F16(u!(_mm512_set1_ps(c))) }
        #[inline(always)]
        fn add(self, o: F16) -> F16 { F16(u!(_mm512_add_ps(self.0, o.0))) }
        #[inline(always)]
        fn sub(self, o: F16) -> F16 { F16(u!(_mm512_sub_ps(self.0, o.0))) }
        #[inline(always)]
        fn mul(self, o: F16) -> F16 { F16(u!(_mm512_mul_ps(self.0, o.0))) }
        #[inline(always)]
        fn div(self, o: F16) -> F16 { F16(u!(_mm512_div_ps(self.0, o.0))) }
        #[inline(always)]
        fn max(self, o: F16) -> F16 { F16(u!(_mm512_max_ps(self.0, o.0))) }
        #[inline(always)]
        fn min(self, o: F16) -> F16 { F16(u!(_mm512_min_ps(self.0, o.0))) }
        #[inline(always)]
        fn gt(self, o: F16) -> __mmask16 { u!(_mm512_cmp_ps_mask::<_CMP_GT_OQ>(self.0, o.0)) }
        #[inline(always)]
        fn ge(self, o: F16) -> __mmask16 { u!(_mm512_cmp_ps_mask::<_CMP_GE_OQ>(self.0, o.0)) }
        #[inline(always)]
        fn sel(m: __mmask16, a: F16, b: F16) -> F16 { F16(u!(_mm512_mask_blend_ps(m, b.0, a.0))) }
        #[inline(always)]
        fn ln(self) -> F16 { F16(ln8(self.0)) }
        #[inline(always)]
        fn exp(self) -> F16 { F16(exp8(self.0)) }
        #[inline(always)]
        fn sqrt(self) -> F16 { F16(u!(_mm512_sqrt_ps(self.0))) }
        #[inline(always)]
        fn when(m: __mmask16, els: F16, f: impl FnOnce() -> F16) -> F16 {
            if m == 0 { els } else { Self::sel(m, f(), els) }
        }
        #[inline(always)]
        fn any(m: __mmask16, f: impl FnOnce()) { if m != 0 { f() } }
        #[inline(always)]
        fn and(a: __mmask16, b: __mmask16) -> __mmask16 { a & b }
        #[inline(always)]
        fn not(a: __mmask16) -> __mmask16 { !a }
        #[inline(always)]
        fn uk(c: u32) -> __m512i { u!(_mm512_set1_epi32(c as i32)) }
        #[inline(always)]
        fn bits(self) -> __m512i { u!(_mm512_castps_si512(self.0)) }
        #[inline(always)]
        fn of_bits(u: __m512i) -> F16 { F16(u!(_mm512_castsi512_ps(u))) }
        #[inline(always)]
        fn uadd(a: __m512i, b: __m512i) -> __m512i { u!(_mm512_add_epi32(a, b)) }
        #[inline(always)]
        fn usub(a: __m512i, b: __m512i) -> __m512i { u!(_mm512_sub_epi32(a, b)) }
        #[inline(always)]
        fn ushr(a: __m512i, n: u32) -> __m512i { u!(_mm512_srl_epi32(a, _mm_cvtsi32_si128(n as i32))) }
        #[inline(always)]
        fn ushl(a: __m512i, n: u32) -> __m512i { u!(_mm512_sll_epi32(a, _mm_cvtsi32_si128(n as i32))) }
        #[inline(always)]
        fn umod6(a: __m512i) -> __m512i {
            u!({
                let q = _mm512_srli_epi32::<18>(_mm512_mullo_epi32(a, _mm512_set1_epi32(43691)));
                _mm512_sub_epi32(a, _mm512_mullo_epi32(q, _mm512_set1_epi32(6)))
            })
        }
        #[inline(always)]
        fn ule(a: __m512i, b: __m512i) -> __mmask16 { u!(_mm512_cmple_epu32_mask(a, b)) }
        #[inline(always)]
        fn ueq(a: __m512i, b: __m512i) -> __mmask16 { u!(_mm512_cmpeq_epi32_mask(a, b)) }
        #[inline(always)]
        fn usel(m: __mmask16, a: __m512i, b: __m512i) -> __m512i { u!(_mm512_mask_blend_epi32(m, b, a)) }
    }

    /// Sixteen neighbouring places of one array per slot and term.
    pub struct Planar {
        pub at: *mut f32,
        pub n: usize,
        pub i: usize,
        pub terms: usize,
    }
    impl Planar {
        #[inline(always)]
        fn index(&self, slot: __m512i, term: u32) -> __m512i {
            u!({
                let row = _mm512_add_epi32(
                    _mm512_mullo_epi32(slot, _mm512_set1_epi32(self.terms as i32)),
                    _mm512_set1_epi32(term as i32),
                );
                let lane = _mm512_setr_epi32(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15);
                _mm512_add_epi32(
                    _mm512_mullo_epi32(row, _mm512_set1_epi32(self.n as i32)),
                    _mm512_add_epi32(lane, _mm512_set1_epi32(self.i as i32)),
                )
            })
        }
    }
    impl Mem<F16> for Planar {
        #[inline(always)]
        fn load(&self, slot: __m512i, term: u32) -> F16 {
            F16(u!(_mm512_i32gather_ps::<4>(self.index(slot, term), self.at)))
        }
        #[inline(always)]
        fn store(&self, m: __mmask16, slot: __m512i, term: u32, v: F16) {
            u!(_mm512_mask_i32scatter_ps::<4>(self.at, m, self.index(slot, term), v.0))
        }
    }
}

// --------------------------------------------------------------------- tape
#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Op {
    K(f32),
    UK(u32),
    /// An array read at the place itself.
    In(u8),
    /// A number of this run.
    P(u8),
    Add(u32, u32),
    Sub(u32, u32),
    Mul(u32, u32),
    Div(u32, u32),
    Max(u32, u32),
    Min(u32, u32),
    Gt(u32, u32),
    Ge(u32, u32),
    Sel(u32, u32, u32),
    Ln(u32),
    Exp(u32),
    Sqrt(u32),
    And(u32, u32),
    Not(u32),
    Bits(u32),
    OfBits(u32),
    UAdd(u32, u32),
    USub(u32, u32),
    UShr(u32, u32),
    UShl(u32, u32),
    UMod6(u32),
    ULe(u32, u32),
    UEq(u32, u32),
    USel(u32, u32, u32),
    /// A variable that starts as the value given.
    Var(u32),
    If(u32),
    Set(u32, u32),
    End,
    Load(u32, u32),
    Store(u32, u32, u32, u32),
    Out(u8, u32),
}

thread_local!(static TAPE: RefCell<Vec<Op>> = const { RefCell::new(Vec::new()) });

fn push(o: Op) -> u32 {
    TAPE.with(|t| {
        let mut t = t.borrow_mut();
        t.push(o);
        t.len() as u32 - 1
    })
}
fn at(i: u32) -> Op {
    TAPE.with(|t| t.borrow()[i as usize])
}

/// Record what `f` does.
pub fn record(f: impl FnOnce()) -> Vec<Op> {
    TAPE.with(|t| t.borrow_mut().clear());
    f();
    TAPE.with(|t| std::mem::take(&mut *t.borrow_mut()))
}

#[derive(Clone, Copy)]
pub struct T(pub u32);
#[derive(Clone, Copy)]
pub struct TM(pub u32);
#[derive(Clone, Copy)]
pub struct TU(pub u32);

pub fn input(i: u8) -> T { T(push(Op::In(i))) }
pub fn param(i: u8) -> T { T(push(Op::P(i))) }
pub fn output(i: u8, v: T) { push(Op::Out(i, v.0)); }

impl Val for T {
    type M = TM;
    type U = TU;
    fn k(c: f32) -> T { T(push(Op::K(c))) }
    fn add(self, o: T) -> T { T(push(Op::Add(self.0, o.0))) }
    fn sub(self, o: T) -> T { T(push(Op::Sub(self.0, o.0))) }
    fn mul(self, o: T) -> T { T(push(Op::Mul(self.0, o.0))) }
    fn div(self, o: T) -> T {
        // Division by a power of two is the exact product with its inverse:
        // both are the one f32 nearest to the same real number.
        if let Op::K(c) = at(o.0)
            && c.is_normal()
            && c.to_bits() & 0x007f_ffff == 0
            && (1.0 / c).is_normal()
        {
            return if c == 1.0 { self } else { self.mul(T::k(1.0 / c)) };
        }
        T(push(Op::Div(self.0, o.0)))
    }
    fn max(self, o: T) -> T { T(push(Op::Max(self.0, o.0))) }
    fn min(self, o: T) -> T { T(push(Op::Min(self.0, o.0))) }
    fn gt(self, o: T) -> TM { TM(push(Op::Gt(self.0, o.0))) }
    fn ge(self, o: T) -> TM { TM(push(Op::Ge(self.0, o.0))) }
    fn sel(m: TM, a: T, b: T) -> T { T(push(Op::Sel(m.0, a.0, b.0))) }
    fn ln(self) -> T { T(push(Op::Ln(self.0))) }
    fn exp(self) -> T { T(push(Op::Exp(self.0))) }
    fn sqrt(self) -> T { T(push(Op::Sqrt(self.0))) }
    fn when(m: TM, els: T, f: impl FnOnce() -> T) -> T {
        let v = push(Op::Var(els.0));
        push(Op::If(m.0));
        let r = f();
        push(Op::Set(v, r.0));
        push(Op::End);
        T(v)
    }
    fn any(m: TM, f: impl FnOnce()) {
        push(Op::If(m.0));
        f();
        push(Op::End);
    }
    fn and(a: TM, b: TM) -> TM { TM(push(Op::And(a.0, b.0))) }
    fn not(a: TM) -> TM { TM(push(Op::Not(a.0))) }
    fn uk(c: u32) -> TU { TU(push(Op::UK(c))) }
    fn bits(self) -> TU { TU(push(Op::Bits(self.0))) }
    fn of_bits(u: TU) -> T { T(push(Op::OfBits(u.0))) }
    fn uadd(a: TU, b: TU) -> TU { TU(push(Op::UAdd(a.0, b.0))) }
    fn usub(a: TU, b: TU) -> TU { TU(push(Op::USub(a.0, b.0))) }
    fn ushr(a: TU, n: u32) -> TU { TU(push(Op::UShr(a.0, n))) }
    fn ushl(a: TU, n: u32) -> TU { TU(push(Op::UShl(a.0, n))) }
    fn umod6(a: TU) -> TU { TU(push(Op::UMod6(a.0))) }
    fn ule(a: TU, b: TU) -> TM { TM(push(Op::ULe(a.0, b.0))) }
    fn ueq(a: TU, b: TU) -> TM { TM(push(Op::UEq(a.0, b.0))) }
    fn usel(m: TM, a: TU, b: TU) -> TU { TU(push(Op::USel(m.0, a.0, b.0))) }
}
pub struct TapeMem;
impl Mem<T> for TapeMem {
    fn load(&self, slot: TU, term: u32) -> T { T(push(Op::Load(slot.0, term))) }
    fn store(&self, m: TM, slot: TU, term: u32, v: T) { push(Op::Store(m.0, slot.0, term, v.0)); }
}

/// The tape as WGSL statements. `input`, `param`, `out`, `cell` give the text of
/// an array read, a number of the run, an array write and a slot's address.
/// `fast_div` takes the quotient by its f32 screen and not through f64.
pub fn wgsl(
    tape: &[Op],
    fast_div: bool,
    input: impl Fn(u8) -> String,
    param: impl Fn(u8) -> String,
    out: impl Fn(u8, &str) -> String,
    cell: impl Fn(&str, u32) -> String,
) -> String {
    let mut s = String::new();
    let mut open: Vec<u32> = Vec::new();
    let f = |c: f32| format!("bitcast<f32>(0x{:08x}u)", c.to_bits());
    for (i, op) in tape.iter().enumerate() {
        let e = match *op {
            Op::K(c) => if c.is_finite() && c == c.trunc() && c.abs() < 1e6 { format!("{c:.1}f") } else { f(c) },
            Op::UK(c) => format!("{c}u"),
            Op::In(k) => input(k),
            Op::P(k) => param(k),
            Op::Add(a, b) => format!("t{a} + t{b}"),
            Op::Sub(a, b) => format!("t{a} - t{b}"),
            Op::Mul(a, b) => format!("t{a} * t{b}"),
            Op::Div(a, b) if fast_div => format!("qdiv(t{a}, t{b})"),
            Op::Div(a, b) => format!("div(t{a}, t{b})"),
            Op::Max(a, b) => format!("max(t{a}, t{b})"),
            Op::Min(a, b) => format!("min(t{a}, t{b})"),
            Op::Gt(a, b) => format!("t{a} > t{b}"),
            Op::Ge(a, b) => format!("t{a} >= t{b}"),
            Op::Sel(m, a, b) => format!("select(t{b}, t{a}, t{m})"),
            Op::Ln(a) => format!("sln(t{a})"),
            Op::Exp(a) => format!("sexp(t{a})"),
            Op::Sqrt(_) => panic!("the probe has no exact square root for the device"),
            Op::And(a, b) => format!("t{a} && t{b}"),
            Op::Not(a) => format!("!t{a}"),
            Op::Bits(a) => format!("bitcast<u32>(t{a})"),
            Op::OfBits(a) => format!("bitcast<f32>(t{a})"),
            Op::UAdd(a, b) => format!("t{a} + t{b}"),
            Op::USub(a, b) => format!("t{a} - t{b}"),
            Op::UShr(a, n) => format!("t{a} >> {n}u"),
            Op::UShl(a, n) => format!("t{a} << {n}u"),
            Op::UMod6(a) => format!("t{a} % 6u"),
            Op::ULe(a, b) => format!("t{a} <= t{b}"),
            Op::UEq(a, b) => format!("t{a} == t{b}"),
            Op::USel(m, a, b) => format!("select(t{b}, t{a}, t{m})"),
            Op::Load(slot, t) => cell(&format!("t{slot}"), t),
            Op::Var(a) => { s += &format!("var t{i} = t{a};\n"); continue }
            Op::If(m) => { s += &format!("if (t{m}) {{\n"); open.push(m); continue }
            Op::Set(v, a) => { s += &format!("t{v} = t{a};\n"); continue }
            Op::End => { open.pop(); s += "}\n"; continue }
            Op::Store(m, slot, t, v) => {
                let c = cell(&format!("t{slot}"), t);
                s += &if open.contains(&m) { format!("{c} = t{v};\n") } else { format!("if (t{m}) {{ {c} = t{v}; }}\n") };
                continue;
            }
            Op::Out(k, a) => { s += &(out(k, &format!("t{a}")) + "\n"); continue }
        };
        s += &format!("let t{i} = {e};\n");
    }
    s
}

/// The f32 quotient without f64 on the device: the driver's own quotient (within
/// 2.5 last places), its exact remainder, and the engine's test that the sum of
/// the two rounds to one f32 whatever is left out. Where the test cannot say, f64.
pub const QDIV: &str = "
fn qdiv(a: f32, b: f32) -> f32 {
    let ea = (bitcast<u32>(a) >> 23u) & 0xffu;
    let eb = (bitcast<u32>(b) >> 23u) & 0xffu;
    if (a == 0.0 && eb > 0u && eb < 255u) { return a / b; }
    if (ea < 60u || ea > 200u || eb < 60u || eb > 200u) { return div(a, b); }
    let q = a / b;
    let p = two_prod(q, b);
    let r = (a - p.x) - p.y;
    let c = r / b;
    let y = fast_two_sum(q, c);
    if (rounds_to_hi(y.x, y.y, abs(c) * 0x1p-20f)) { return y.x; }
    return div(a, b);
}
fn sln(x: f32) -> f32 {
    let s = ln_screen(x);
    if (s.ok) { return s.v; }
    return pln(x);
}
fn sexp(x: f32) -> f32 {
    if (x >= -80.0 && x <= 80.0) {
        let s = exp_screen(x);
        if (s.ok) { return s.v; }
    }
    return pexp(x);
}
";

/// The tape run without any compiler, a block of places at a time.
pub const BLOCK: usize = 512;
pub struct Interp {
    regs: Vec<[f32; BLOCK]>,
}
impl Interp {
    pub fn new(tape: &[Op]) -> Self {
        Interp { regs: vec![[0.0; BLOCK]; tape.len()] }
    }
    /// Pure kernels: no slots. `n <= BLOCK`.
    pub fn run(&mut self, tape: &[Op], n: usize, inputs: &[&[f32]], params: &[f32], outputs: &mut [&mut [f32]]) {
        let r = &mut self.regs;
        let truth = |b: bool| if b { f32::from_bits(!0) } else { 0.0 };
        let is = |x: f32| x.to_bits() != 0;
        macro_rules! bin { ($i:expr, $a:expr, $b:expr, $f:expr) => {{
            let (lo, hi) = r.split_at_mut($i);
            let (x, y, o) = (&lo[$a as usize], &lo[$b as usize], &mut hi[0]);
            for j in 0..BLOCK { o[j] = $f(x[j], y[j]); }
        }}; }
        macro_rules! un { ($i:expr, $a:expr, $f:expr) => {{
            let (lo, hi) = r.split_at_mut($i);
            let (x, o) = (&lo[$a as usize], &mut hi[0]);
            for j in 0..BLOCK { o[j] = $f(x[j]); }
        }}; }
        let mut skip = 0u32;
        let mut mask: Vec<u32> = Vec::new();
        for (i, op) in tape.iter().enumerate() {
            if skip > 0 {
                match op { Op::If(_) => skip += 1, Op::End => skip -= 1, _ => {} }
                continue;
            }
            match *op {
                Op::K(c) => r[i] = [c; BLOCK],
                Op::In(k) => r[i][..n].copy_from_slice(&inputs[k as usize][..n]),
                Op::P(k) => r[i] = [params[k as usize]; BLOCK],
                Op::Add(a, b) => bin!(i, a, b, |x: f32, y: f32| x + y),
                Op::Sub(a, b) => bin!(i, a, b, |x: f32, y: f32| x - y),
                Op::Mul(a, b) => bin!(i, a, b, |x: f32, y: f32| x * y),
                Op::Div(a, b) => bin!(i, a, b, |x: f32, y: f32| x / y),
                Op::Max(a, b) => bin!(i, a, b, |x: f32, y: f32| if x > y { x } else { y }),
                Op::Min(a, b) => bin!(i, a, b, |x: f32, y: f32| if x < y { x } else { y }),
                Op::Gt(a, b) => bin!(i, a, b, |x: f32, y: f32| truth(x > y)),
                Op::Ge(a, b) => bin!(i, a, b, |x: f32, y: f32| truth(x >= y)),
                Op::And(a, b) => bin!(i, a, b, |x: f32, y: f32| truth(is(x) & is(y))),
                Op::Not(a) => un!(i, a, |x: f32| truth(!is(x))),
                #[cfg(target_feature = "avx512f")]
                Op::Ln(a) => wide_un(r, i, a, |v| v.ln()),
                #[cfg(target_feature = "avx512f")]
                Op::Exp(a) => wide_un(r, i, a, |v| v.exp()),
                #[cfg(not(target_feature = "avx512f"))]
                Op::Ln(a) => un!(i, a, |x: f32| Val::ln(x)),
                #[cfg(not(target_feature = "avx512f"))]
                Op::Exp(a) => un!(i, a, |x: f32| Val::exp(x)),
                Op::Sqrt(a) => un!(i, a, |x: f32| x.sqrt()),
                Op::Sel(m, a, b) => {
                    for j in 0..BLOCK { r[i][j] = if is(r[m as usize][j]) { r[a as usize][j] } else { r[b as usize][j] }; }
                }
                Op::Var(a) => r[i] = r[a as usize],
                Op::If(m) => {
                    if r[m as usize][..n].iter().all(|x| !is(*x)) { skip = 1; } else { mask.push(m); }
                }
                Op::Set(v, a) => {
                    let m = *mask.last().unwrap() as usize;
                    for j in 0..BLOCK { if is(r[m][j]) { r[v as usize][j] = r[a as usize][j]; } }
                }
                Op::End => { mask.pop(); }
                Op::Out(k, a) => outputs[k as usize][..n].copy_from_slice(&r[a as usize][..n]),
                Op::Bits(a) | Op::OfBits(a) => r[i] = r[a as usize],
                Op::UK(c) => r[i] = [f32::from_bits(c); BLOCK],
                Op::UShr(a, k) => un!(i, a, |x: f32| f32::from_bits(x.to_bits() >> k)),
                Op::USub(a, b) => bin!(i, a, b, |x: f32, y: f32| f32::from_bits(x.to_bits().wrapping_sub(y.to_bits()))),
                _ => panic!("the block interpreter of the probe has no {op:?}"),
            }
        }
    }
}
#[cfg(target_feature = "avx512f")]
fn wide_un(r: &mut [[f32; BLOCK]], i: usize, a: u32, f: impl Fn(wide::F16) -> wide::F16) {
    use core::arch::x86_64::*;
    let (lo, hi) = r.split_at_mut(i);
    let (x, o) = (&lo[a as usize], &mut hi[0]);
    for j in (0..BLOCK).step_by(16) {
        unsafe { _mm512_storeu_ps(o.as_mut_ptr().add(j), f(wide::F16(_mm512_loadu_ps(x.as_ptr().add(j)))).0) }
    }
}
