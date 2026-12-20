//! The finish fixes of 2026-12-09 (`experiments/fixes-2026-12-09/finish.md`),
//! each behind an environment switch. The ground region, the HDR gamut blend
//! and the Lanczos clamp are on by default since 2026-12-09 (the review
//! lane's phase 2 and the root's timings, experiments/fixes-2026-12-09);
//! `off` restores the old behaviour. The dither stays off.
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
//! - [`GAIN_MAP`] `on`: offer the gain-map AVIF export (lane d6-gainmap; on
//!   by default since lane gain-map-on, 2026-12-16): the desktop's "Both in
//!   one file" choice and the command line's `develop --gain-map`. `off`
//!   restores the build before: the command line refuses `--gain-map`, the
//!   desktop shows no gain-map choice and writes no marks file. The engine
//!   writes a gain map only when `ExportSettings::gain_map` asks, so every
//!   export that does not choose it is the same file either way.
//! - [`AVIF_EXIF`] `one-extent` (lane avif-exif, 2026-12-14; on by default,
//!   a fault repair): the plain AVIF export stores its Exif item in one
//!   piece (the 4-byte offset to the TIFF header, then the block), which
//!   ffmpeg 8.1.1 can open. `off` writes it in two pieces, the bytes of
//!   before. Only `iloc` changes (one extent fewer, 8 bytes); the AV1
//!   payload and the Exif item's bytes are the same ([`crate::avif`]). The
//!   gain-map file always wrote one piece and does not read it.
//! - [`GROUND_KEY_DISC`] `full`: the ground key keys each pixel on the
//!   maximum of the blurred light over its disc (the default, unchanged).
//!   `off` keys it on the blurred light alone ([`crate::neighbourhood`]);
//!   the key's measurement is not changed. A demonstration switch for the
//!   collar's pairs (lane qf-clidevelop, hunt log Q21), not a fix.
//!
//! Each is read once per process.
use std::sync::OnceLock;

pub const GROUND_REGION: &str = "STREHL_GROUND_REGION";
pub const DITHER: &str = "STREHL_DITHER";
pub const HDR_GAMUT: &str = "STREHL_HDR_GAMUT";
pub const LANCZOS_CLAMP: &str = "STREHL_LANCZOS_CLAMP";
pub const GAIN_MAP: &str = "STREHL_GAIN_MAP";
pub const AVIF_EXIF: &str = "STREHL_AVIF_EXIF";
pub const GROUND_KEY_DISC: &str = "STREHL_GROUND_KEY_DISC";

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
switch!(ground_region_robust, GROUND_REGION, "robust", true);
switch!(dither_on, DITHER, "tpdf", false);
switch!(hdr_gamut_blend, HDR_GAMUT, "blend", true);
switch!(lanczos_clamp, LANCZOS_CLAMP, "on", true);
switch!(gain_map_offered, GAIN_MAP, "on", true);
switch!(avif_exif_one_extent, AVIF_EXIF, "one-extent", true);
switch!(ground_key_disc, GROUND_KEY_DISC, "full", true);
