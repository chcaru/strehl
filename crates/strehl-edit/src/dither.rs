//! Triangular (TPDF) dither before an 8-bit code (`STREHL_DITHER=tpdf`,
//! fix-finish-2026-12-09).
//!
//! The merged master is too clean to dither itself: on a smooth defocused
//! surround its float noise is 0.12 to 0.15 code rms, so rounding draws
//! one-code treads 8 px and wider over 11 to 41 % of smooth pixels
//! (`experiments/audit-2026-12-08/finish.md`, Banding). A triangular dither of
//! one code either way makes the rounding error independent of the signal.
//!
//! - **Deterministic.** The dither is a hash of the pixel's position, so the
//!   same view or export renders the same bytes, tile by tile.
//! - **Monochrome.** The three channels take the same dither, so a neutral
//!   stays neutral and no colour speckle is added.
//! - **Black stays black, white stays white.** The amplitude is zero under
//!   half a code and rises to one code at one and a half (and the same from
//!   white down), so every sample that rounds to 0 today still codes 0 and
//!   every sample that rounds to 1 or more never codes 0: a black ground
//!   stays exactly as black as it is, and a clipped white stays 255.

/// A 32-bit hash of a position (a lowbias32 finaliser over both
/// coordinates).
#[inline]
fn hash(x: u32, y: u32) -> u32 {
    let mut h = x.wrapping_mul(0x9E37_79B1) ^ y.wrapping_mul(0x85EB_CA77) ^ 0x2545_F491;
    h ^= h >> 16;
    h = h.wrapping_mul(0x7FEB_352D);
    h ^= h >> 15;
    h = h.wrapping_mul(0x846C_A68B);
    h ^= h >> 16;
    h
}

/// Triangular noise in (-1, 1) with mean zero at position `(x, y)`: the sum
/// of two uniforms from the hash's two halves.
#[inline]
pub(crate) fn tpdf(x: u32, y: u32) -> f32 {
    let h = hash(x, y);
    let a = (h & 0xFFFF) as f32;
    let b = (h >> 16) as f32;
    (a + b + 1.0) / 65536.0 - 1.0
}

/// The 8-bit code of `s`, a sample on the 0..=255 scale, at position
/// `(x, y)`; dithered when `on`, otherwise `(s + 0.5) as u8` as before.
#[inline]
pub(crate) fn code8_scaled(s: f32, x: u32, y: u32, on: bool) -> u8 {
    if !on {
        return (s + 0.5) as u8;
    }
    let amp = (s - 0.5).min(254.5 - s).clamp(0.0, 1.0);
    if amp <= 0.0 {
        return (s + 0.5) as u8;
    }
    (s + 0.5 + amp * tpdf(x, y)).floor().clamp(0.0, 255.0) as u8
}

/// [`code8_scaled`] of a coded sample on 0..=1.
#[inline]
pub(crate) fn code8(v: f32, x: u32, y: u32, on: bool) -> u8 {
    code8_scaled(v * 255.0, x, y, on)
}

/// [`code8_scaled`] of a 16-bit code: the JPEG reduction of `save_sdr`'s
/// code (`(v + 128) / 257` when off).
#[inline]
pub(crate) fn code8_from16(v: u16, x: u32, y: u32, on: bool) -> u8 {
    if !on {
        return ((u32::from(v) + 128) / 257) as u8;
    }
    code8_scaled(f32::from(v) / 257.0, x, y, on)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn off_is_the_old_rounding() {
        for i in 0..=1000 {
            let v = i as f32 / 1000.0;
            assert_eq!(code8(v, 3, 7, false), (v * 255.0 + 0.5) as u8);
        }
        for v in [0u16, 1, 128, 129, 32767, 65407, 65535] {
            assert_eq!(
                code8_from16(v, 1, 2, false),
                ((u32::from(v) + 128) / 257) as u8
            );
        }
    }

    #[test]
    fn black_and_white_are_kept_and_codes_are_deterministic() {
        for y in 0..64 {
            for x in 0..64 {
                assert_eq!(code8(0.0, x, y, true), 0);
                assert_eq!(code8(1.0, x, y, true), 255);
                assert_eq!(code8_from16(0, x, y, true), 0);
                assert_eq!(code8_from16(65535, x, y, true), 255);
                assert_eq!(code8(0.4, x, y, true), code8(0.4, x, y, true));
                // Under half a code stays 0; from half a code never 0.
                assert_eq!(code8_scaled(0.499, x, y, true), 0);
                assert!(code8_scaled(0.5, x, y, true) >= 1);
                assert!(code8_scaled(1.2, x, y, true) >= 1);
                assert_eq!(code8_scaled(254.501, x, y, true), 255);
                assert!(code8_scaled(254.49, x, y, true) <= 254);
            }
        }
    }

    /// The dither is triangular, zero-mean and keeps the level: a flat
    /// field a third of a code over 100 averages to it, and a noise-free
    /// ramp of one code per 16 px, every pixel of which sits in a 16 px tread
    /// undithered, keeps under a fifth of its pixels in treads of 8 px or
    /// more (14 % measured; the audit's simulation read 11 % at 10 px).
    #[test]
    fn the_mean_is_kept_and_a_shallow_ramp_has_no_treads() {
        let n = 256u32;
        let (mut sum, mut sum_d, mut sum_d2) = (0.0f64, 0.0f64, 0.0f64);
        for y in 0..n {
            for x in 0..n {
                sum += f64::from(code8_scaled(100.333, x, y, true));
                let d = f64::from(tpdf(x, y));
                assert!(d > -1.0 && d < 1.0);
                sum_d += d;
                sum_d2 += d * d;
            }
        }
        let count = f64::from(n * n);
        assert!((sum / count - 100.333).abs() < 0.01, "{}", sum / count);
        assert!((sum_d / count).abs() < 0.01);
        // A triangular distribution on (-1, 1) has variance 1/6.
        assert!((sum_d2 / count - 1.0 / 6.0).abs() < 0.005);
        let mut long = 0usize;
        let mut runs = 0usize;
        for y in 0..n {
            let row: Vec<u8> = (0..n)
                .map(|x| code8_scaled(50.0 + x as f32 / 16.0, x, y, true))
                .collect();
            let mut start = 0;
            for i in 1..=row.len() {
                if i == row.len() || row[i] != row[start] {
                    runs += 1;
                    if i - start >= 8 {
                        long += i - start;
                    }
                    start = i;
                }
            }
        }
        let undithered_long = (n * n) as usize; // every pixel is in a 16 px tread
        assert!(
            long * 5 < undithered_long,
            "{long} px in treads of 8 or more"
        );
        assert!(runs > (n * n) as usize / 4);
    }
}
