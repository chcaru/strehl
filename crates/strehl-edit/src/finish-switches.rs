//! The finish fixes of 2026-12-09 (`experiments/fixes-2026-12-09/finish.md`),
//! each behind a default-off environment switch until its default is flipped:
//!
//! - [`GROUND_REGION`] `robust`: the ground region a key is measured on
//!   survives an under-black rim beside the subject and a ground split into
//!   pockets ([`crate::ground_key`]; the engine's `tone-subject.rs` too).
//! - [`DITHER`] `tpdf`: triangular dither before every 8-bit code of the
//!   desktop's view and of a JPEG export ([`crate::dither`]).
//! - [`HDR_GAMUT`] `blend`: the HDR export brings out-of-range light into
//!   range by blending toward the grey of the same luminance, not by
//!   clamping each channel ([`crate::avif`]).
//! - [`LANCZOS_CLAMP`] `on`: the Lanczos 3 export resize is held inside the
//!   range of the samples under its main lobe ([`crate::resample`]).
//!
//! Each is read once per process.
use std::sync::OnceLock;

pub const GROUND_REGION: &str = "STREHL_GROUND_REGION";
pub const DITHER: &str = "STREHL_DITHER";
pub const HDR_GAMUT: &str = "STREHL_HDR_GAMUT";
pub const LANCZOS_CLAMP: &str = "STREHL_LANCZOS_CLAMP";

/// `name` is on when it holds `on` (or the word `on`) and off when it holds
/// `off`; unset or empty is `default`. Any other value is reported once and
/// read as `default`.
fn read(name: &str, on: &str, default: bool) -> bool {
    match std::env::var(name) {
        Err(_) => default,
        Ok(v) => match v.trim() {
            "" => default,
            "off" => false,
            x if x == on || x == "on" => true,
            other => {
                eprintln!("{name}={other}: expected `{on}` or `off`; using the default");
                default
            }
        },
    }
}

macro_rules! switch {
    ($fn:ident, $name:expr, $on:expr, $default:expr) => {
        pub fn $fn() -> bool {
            static ON: OnceLock<bool> = OnceLock::new();
            *ON.get_or_init(|| read($name, $on, $default))
        }
    };
}

// The defaults: flipping one is its `false` to `true` here (and its
// declaration in scripts/check-defaults.py).
switch!(ground_region_robust, GROUND_REGION, "robust", false);
switch!(dither_on, DITHER, "tpdf", false);
switch!(hdr_gamut_blend, HDR_GAMUT, "blend", false);
switch!(lanczos_clamp, LANCZOS_CLAMP, "on", false);
