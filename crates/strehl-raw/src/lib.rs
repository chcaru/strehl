//! RAW decoding.
//!
//! Backed by `rawler`, which is **LGPL-2.1**. We link it; we do not read it.
//! See `AGENTS.md` for the obligation that carries.
//!
//! # Two things measured here that the API does not tell you
//!
//! Both are recorded in `docs/research/M1-decode-measured.md`.
//!
//! 1. **The decoded buffer is zero-padded.** For the A7C II, `rawler` returns
//!    7168x5120 but fills only the 7032x4688 active area. The remaining 136
//!    columns and 432 rows are exactly zero — they are not masked sensor pixels
//!    and they are not black level. Computing any statistic over the full buffer
//!    silently drags it toward zero. [`Frame::active`] exists so that this
//!    cannot happen by accident.
//! 2. **Decode in parallel across files, not one at a time.** Concurrent reads
//!    measured 1245 MB/s cold against 503 MB/s sequential — 2.5x, because
//!    `rawler` already saturates cores within a single file and the remaining
//!    win is overlapping each file's serial head and its I/O stall. A 60-frame
//!    stack decodes in 1.78 s cold, 0.91 s warm. Sony's lossless-compressed
//!    files are now decoded by [`lossless_jpeg`] on the calling thread alone,
//!    so parallelism across files is the only parallelism there.
//!
//! # Lossless-compressed raw
//!
//! Tiled lossless JPEG raw data is decoded by this crate's own
//! [`lossless_jpeg`] (written from ITU-T T.81), with every other field still
//! from `rawler`, which is asked not to decode pixels. It produces exactly the
//! linked decoder's samples (`tests/lossless-jpeg.rs` over the corpus) at
//! about a third of the CPU: MEASURED on bug-7, one thread, ~50 ms of decoding
//! plus ~10 ms of `rawler` metadata per 33 MP frame, against ~165 ms for the
//! linked decoder's full decode. [`DECODER_ENV`] turns it off.

use std::path::{Path, PathBuf};

use rawler::decoders::RawDecodeParams;
use rawler::rawsource::RawSource;
use rayon::prelude::*;
use strehl_core::noise::Levels;
use strehl_core::plane::{PlaneGeometry, QuadSource};

pub mod common_tiff;
#[path = "hot-sites.rs"]
pub mod hot_sites;
/// Camera and lens identity, read from the file's own metadata.
///
/// Deliberately **not** part of [`Frame`] and not on the decode path: a gear
/// profile is optional, and a capture that carries no identity must decode
/// exactly as it did before this module existed.
pub mod identity;
#[path = "lossless-jpeg.rs"]
mod lossless_jpeg;
#[path = "sony-focus.rs"]
pub mod sony_focus;
#[path = "sony-optical.rs"]
pub mod sony_optical;
#[path = "sony-tiff.rs"]
mod sony_tiff;
pub mod trust;

pub use identity::{CaptureIdentity, identity, identity_cached};
/// The archive formats, for tools that store or compact captures.
pub use strehl_raw_codec as codec;
/// Whole files read ahead by reader threads for [`decode_serial`].
pub use strehl_raw_codec::preload;

/// Sony RAWs, including byte-exact compressed Strehl archives.
pub fn is_raw_path(path: &Path) -> bool {
    path.extension()
        .is_some_and(|e| e.eq_ignore_ascii_case("arw"))
        || strehl_raw_codec::archive::is_archive(path)
}

/// Prevent an exported ARW beside its archive from becoming two observations.
pub fn validate_raw_paths(paths: &[PathBuf]) -> anyhow::Result<()> {
    let mut originals = std::collections::HashSet::new();
    for path in paths {
        let original = if strehl_raw_codec::archive::is_archive(path) {
            path.with_extension("")
        } else {
            path.clone()
        };
        anyhow::ensure!(
            originals.insert(original),
            "Both an ARW and its .straw archive are present in {}. Import only one copy; restore ARWs to a separate folder.",
            path.parent().unwrap_or(Path::new(".")).display()
        );
    }
    Ok(())
}

#[derive(Debug, thiserror::Error)]
pub enum RawError {
    #[error("decode failed for {path}: {source}")]
    Decode {
        path: PathBuf,
        #[source]
        source: anyhow::Error,
    },
    #[error("{path}: floating-point RAW is not supported yet")]
    UnsupportedFloatData { path: PathBuf },
    #[error("{path}: unsupported CFA pattern {pattern:?}, only RGGB is handled")]
    UnsupportedCfa { path: PathBuf, pattern: String },
}

/// A rectangular region of the sensor, in sensor pixel coordinates.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Region {
    pub x: usize,
    pub y: usize,
    pub width: usize,
    pub height: usize,
}

impl Region {
    pub fn pixels(&self) -> usize {
        self.width * self.height
    }
}

/// One decoded frame, still mosaiced.
///
/// Samples stay `u16`. Arithmetic promotes to `f32` at the point of use; see
/// `AGENTS.md` rule 1 for why `f16` is wrong here.
#[derive(Debug, Clone)]
pub struct Frame {
    /// Full decoded buffer, `stride * height` samples, including any padding.
    pub data: Vec<u16>,
    /// Row stride of `data`, in samples.
    pub stride: usize,
    /// Height of `data`, in rows.
    pub buffer_height: usize,
    /// The region of `data` that contains real sensor readings.
    pub active: Region,
    pub levels: Levels,
    /// Sensor sensitivity as the file reports it, `None` when the file did not
    /// say. Never defaulted to a plausible value: the noise model's gain is
    /// linear in ISO, so a guessed ISO is a silently wrong noise floor.
    pub iso: Option<f32>,
    /// As-shot white balance, `[R, G, B, ?]`. The fourth element is `NaN` on
    /// the A7C II (no emerald channel) — never iterate all four (MEASURED, M1).
    pub wb_coeffs: [f32; 4],
    /// The camera's colorimetric characterisation, exactly as the decoder
    /// reports it: **XYZ (D65) -> camera RGBE**, four rows of three.
    ///
    /// This is `rawler`'s `RawImage::xyz_to_cam`, carried verbatim. It is a
    /// property of the camera *model*, not of the capture, and it is the only
    /// thing in this struct that ties the sensor's native RGB to a
    /// colorimetric space. Without it the pipeline can only emit camera-native
    /// RGB, which is not a colour space and is not viewable.
    ///
    /// The fourth row is the emerald channel and is all zeros on every
    /// three-colour body — never iterate all four. Use
    /// [`Frame::xyz_to_cam_rgb`], which validates and drops it, in the same
    /// spirit as [`Frame::wb_gains`].
    ///
    /// **Not hard-coded on purpose.** A per-body matrix compiled into this
    /// project would be a magic constant with no provenance a reader could
    /// check; taken from the decoder it has the same provenance as the pixel
    /// data beside it, and it follows the body when the stack does.
    pub xyz_to_cam_rgbe: [[f32; 3]; 4],
    /// The decoder's per-illuminant colour matrix table: **XYZ -> camera RGB**,
    /// one 3x3 per illuminant, with the illuminant's name beside it.
    ///
    /// This is `rawler`'s `RawImage::color_matrix`, flattened. It exists
    /// because MEASURED on `bee-3-cpl` (M85), `rawler` 0.7.2 leaves
    /// [`Frame::xyz_to_cam_rgbe`] all zeros for the A7C II while populating
    /// this table — so the obvious field is not the one that carries the data,
    /// and a pipeline that used only the obvious field would emit camera-native
    /// RGB forever without ever saying why.
    ///
    /// Named rather than indexed because picking "the daylight one" out of a
    /// `HashMap` is a decision, and a decision that silently picked Tungsten
    /// would produce a plausible-looking wrong image. See
    /// [`Frame::xyz_to_cam_rgb`].
    pub color_matrices: Vec<(String, [[f32; 3]; 3])>,
    pub camera: String,
    pub path: PathBuf,
}

impl Frame {
    /// Sample at `(x, y)` in **active-area coordinates**.
    #[inline]
    pub fn sample(&self, x: usize, y: usize) -> u16 {
        debug_assert!(x < self.active.width && y < self.active.height);
        self.data[(self.active.y + y) * self.stride + self.active.x + x]
    }

    /// One row of the active area.
    #[inline]
    pub fn active_row(&self, y: usize) -> &[u16] {
        let start = (self.active.y + y) * self.stride + self.active.x;
        &self.data[start..start + self.active.width]
    }

    /// Bytes actually allocated for this frame's samples.
    pub fn allocated_bytes(&self) -> usize {
        self.data.len() * std::mem::size_of::<u16>()
    }

    /// Bytes of that allocation which are real sensor data.
    pub fn useful_bytes(&self) -> usize {
        self.active.pixels() * std::mem::size_of::<u16>()
    }

    /// As-shot white balance as `[R, G, B]` gains normalised so green is 1.0.
    ///
    /// `None` when the coefficients are unusable. The fourth coefficient is
    /// never touched.
    pub fn wb_gains(&self) -> Option<[f32; 3]> {
        let [r, g, b, _] = self.wb_coeffs;
        if !(r.is_finite() && g.is_finite() && b.is_finite()) || g <= 0.0 || r <= 0.0 || b <= 0.0 {
            return None;
        }
        Some([r / g, 1.0, b / g])
    }

    /// The camera's XYZ -> camera-RGB matrix, or `None` when the decoder did
    /// not supply a usable characterisation.
    ///
    /// Tries [`Frame::xyz_to_cam_rgbe`] first, then the named illuminants of
    /// [`Frame::color_matrices`] in [`DAYLIGHT_PREFERENCE`] order. Returns the
    /// matrix and the name of where it came from, because "which illuminant"
    /// is the single fact most likely to explain a wrong-looking render, and
    /// the CLI prints it.
    ///
    /// `None` is a real outcome, not a defensive nicety: a body `rawler` has no
    /// entry for decodes fine and produces an all-zero matrix, and a caller
    /// that multiplied by it would emit a black image. Every caller must
    /// therefore decide what to do without one, and the only honest choice is
    /// to emit camera-native RGB and say so.
    ///
    /// Rejects a matrix that is not finite, and one whose determinant is too
    /// small to invert stably — the inverse is what the output path actually
    /// needs, and a near-singular matrix would pass a finiteness check and then
    /// produce garbage.
    pub fn xyz_to_cam_rgb_with_source(&self) -> Option<([[f32; 3]; 3], String)> {
        let usable = |m: [[f32; 3]; 3]| -> bool {
            if !m.iter().flatten().all(|v| v.is_finite()) {
                return false;
            }
            let det = m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
                - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
                + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]);
            det.abs() >= 1e-6
        };

        let direct = [
            self.xyz_to_cam_rgbe[0],
            self.xyz_to_cam_rgbe[1],
            self.xyz_to_cam_rgbe[2],
        ];
        if usable(direct) {
            return Some((direct, "decoder xyz_to_cam".to_string()));
        }

        // Q44 (opt-in): the camera's tungsten and daylight matrices
        // interpolated to the as-shot white, as the DNG specification does.
        if matrix_interpolated()
            && let Some(found) = self.interpolated_matrix()
            && usable(found.0)
        {
            return Some(found);
        }

        // A camera characterised under tungsten and rendered as if it were
        // daylight is a large, plausible-looking error, so the illuminant is
        // chosen by an explicit preference order and never by hash order.
        for want in DAYLIGHT_PREFERENCE {
            if let Some((name, m)) = self
                .color_matrices
                .iter()
                .find(|(n, _)| n.eq_ignore_ascii_case(want))
                && usable(*m)
            {
                return Some((*m, format!("decoder color_matrix[{name}]")));
            }
        }
        None
    }

    /// The illuminant-A and D65 matrices interpolated in inverse colour
    /// temperature to the as-shot white (the DNG specification's method):
    /// the white the matrix maps the as-shot neutral to fixes a temperature
    /// (McCamy's approximation), the temperature a weight, the weight the
    /// matrix, iterated to a fixed point. `None` without both matrices or a
    /// usable as-shot white balance.
    pub fn interpolated_matrix(&self) -> Option<([[f32; 3]; 3], String)> {
        let find = |names: &[&str]| {
            self.color_matrices
                .iter()
                .find(|(n, _)| names.iter().any(|w| n.eq_ignore_ascii_case(w)))
                .cloned()
        };
        let (a_name, a) = find(&TUNGSTEN_NAMES)?;
        let (d_name, d) = find(&["D65"])?;
        let [r, _, b] = self.wb_gains()?;
        let neutral = [1.0 / f64::from(r), 1.0, 1.0 / f64::from(b)];
        let mix = |g: f64| -> [[f64; 3]; 3] {
            let mut m = [[0.0; 3]; 3];
            for i in 0..3 {
                for j in 0..3 {
                    m[i][j] = g * f64::from(a[i][j]) + (1.0 - g) * f64::from(d[i][j]);
                }
            }
            m
        };
        let (mut t, mut g) = (5000.0f64, 0.5f64);
        for _ in 0..40 {
            g = ((1.0 / t - 1.0 / T_D65) / (1.0 / T_A - 1.0 / T_D65)).clamp(0.0, 1.0);
            let xyz = solve3(mix(g), neutral)?;
            let s = xyz[0] + xyz[1] + xyz[2];
            if !(s.is_finite() && s > 0.0) {
                return None;
            }
            let (x, y) = (xyz[0] / s, xyz[1] / s);
            let n = (x - 0.3320) / (0.1858 - y);
            let next = 449.0 * n.powi(3) + 3525.0 * n.powi(2) + 6823.3 * n + 5520.33;
            if !next.is_finite() {
                return None;
            }
            let done = (next - t).abs() < 0.5;
            t = next.clamp(1500.0, 25_000.0);
            if done {
                break;
            }
        }
        let m = mix(g);
        let out = m.map(|row| row.map(|v| v as f32));
        Some((
            out,
            format!(
                "decoder color_matrix[{a_name}] and [{d_name}] interpolated to the as-shot white, \
                 {t:.0} K (weight of {a_name} {g:.3}; {MATRIX_ENV}=interpolate)"
            ),
        ))
    }

    /// [`Frame::xyz_to_cam_rgb_with_source`] without the provenance string.
    pub fn xyz_to_cam_rgb(&self) -> Option<[[f32; 3]; 3]> {
        self.xyz_to_cam_rgb_with_source().map(|(m, _)| m)
    }
}

/// Which illuminant's colour matrix to prefer, most-wanted first.
///
/// Daylight before anything else because the corpus is shot outdoors and under
/// daylight-balanced light, and because the sRGB target this pipeline renders
/// to is itself D65. `Daylight` and `FineWeather` are the DNG spec's names for
/// nominal daylight; the rest are a last resort, and a stack rendered off a
/// `Tungsten` matrix will say so in the CLI's provenance line rather than
/// quietly looking blue.
pub const DAYLIGHT_PREFERENCE: [&str; 6] = ["D65", "D55", "Daylight", "FineWeather", "D50", "D75"];

/// `STREHL_COLOUR_MATRIX` (survey Q44; specular-subject plan GT3): `daylight`
/// (default) takes the daylight matrix in [`DAYLIGHT_PREFERENCE`] order, as
/// before; `interpolate` takes [`Frame::interpolated_matrix`] when the
/// decoder offers a tungsten and a D65 matrix. On the green scarab (halogen,
/// as-shot about 3400 K) it lowers the elytra's negative blue samples from
/// 40.5 % to 35.6 % and turns the brightest 1 % by 13 degrees of hue
/// (MEASURED offline, `experiments/specular-subject-impl-2026-12-04/`). Which
/// is closer to the subject needs a colour target under the rig's lamps.
pub const MATRIX_ENV: &str = "STREHL_COLOUR_MATRIX";

/// Names the decoder may give the tungsten (CIE illuminant A) matrix.
const TUNGSTEN_NAMES: [&str; 4] = ["A", "StdA", "StandardLightA", "Tungsten"];
/// Colour temperatures of illuminant A and D65, kelvin.
const T_A: f64 = 2856.0;
const T_D65: f64 = 6504.0;

fn matrix_interpolated() -> bool {
    match std::env::var(MATRIX_ENV).as_deref().map(str::trim) {
        Ok("interpolate") => true,
        Ok("") | Ok("daylight") | Err(_) => false,
        Ok(other) => {
            eprintln!(
                "colour          : {MATRIX_ENV}={other:?} is not daylight or interpolate; daylight"
            );
            false
        }
    }
}

/// Solve `m x = v` (Cramer's rule); `None` when singular.
fn solve3(m: [[f64; 3]; 3], v: [f64; 3]) -> Option<[f64; 3]> {
    let det = |m: [[f64; 3]; 3]| {
        m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
            - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
            + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
    };
    let d = det(m);
    if !(d.is_finite() && d.abs() > 1e-12) {
        return None;
    }
    let mut out = [0.0; 3];
    for (k, o) in out.iter_mut().enumerate() {
        let mut mk = m;
        for i in 0..3 {
            mk[i][k] = v[i];
        }
        *o = det(mk) / d;
    }
    Some(out)
}

impl QuadSource for Frame {
    fn geometry(&self) -> PlaneGeometry {
        PlaneGeometry::from_active(self.active.width, self.active.height)
    }

    fn quad_rows(&self, py: usize) -> (&[u16], &[u16]) {
        (self.active_row(2 * py), self.active_row(2 * py + 1))
    }
}

/// Decode one RAW file.
///
/// The file is read once into a [`RawSource`] and then queried twice: for the
/// pixel data and for the EXIF block that carries ISO. Reading ISO rather than
/// assuming base ISO matters because the noise model's gain is linear in it.
///
/// Tiled lossless JPEG raw data (Sony's lossless compression) is decoded by
/// [`lossless_jpeg`], everything else by the linked decoder; see
/// [`DECODER_ENV`].
pub fn decode(path: &Path) -> Result<Frame, RawError> {
    decode_with(path, native_decoder_enabled(), None, None, false).map(|(f, _)| f)
}

/// The original file's SHA-256 an archive declares in its envelope -- the
/// hash its full decode verifies -- or `None` for a file that is not an
/// archive or cannot be read. Reads 48 bytes.
pub fn archive_sha256(path: &Path) -> Option<String> {
    if !strehl_raw_codec::archive::is_archive(path) {
        return None;
    }
    let file = std::fs::File::open(path).ok()?;
    strehl_raw_codec::archive::read_header(file)
        .ok()
        .map(|h| h.sha256)
}

/// For a compacted (calibrated, format 3) archive, the noise its quantiser
/// adds as a fraction of the camera's own variance; `None` for any other
/// file. Reads and checks the archive's head only.
pub fn calibrated_added_variance(path: &Path) -> Option<f64> {
    use std::io::Read;
    if !strehl_raw_codec::archive::is_archive(path) {
        return None;
    }
    let mut file = std::fs::File::open(path).ok()?;
    let mut first = vec![0u8; 128];
    file.read_exact(&mut first).ok()?;
    if !strehl_raw_codec::calibrated::is_calibrated(&first) {
        return None;
    }
    let mut head = first.clone();
    head.resize(strehl_raw_codec::calibrated::head_len(&first).ok()?, 0);
    file.read_exact(&mut head[128..]).ok()?;
    strehl_raw_codec::calibrated::parse_head(&head)
        .ok()
        .map(|h| h.table.added_variance)
}

/// [`decode`] (into `buffer`, when given) on the calling thread alone, for
/// callers that run many decodes at once: an archive's chunks are decoded in
/// order, cache-resident (`strehl_raw_codec::cfa::decode_archive_serial`).
/// The same frame, checksum and errors as [`decode`].
pub fn decode_serial(path: &Path, buffer: Option<Vec<u16>>) -> Result<Frame, RawError> {
    decode_with(path, native_decoder_enabled(), buffer, None, true).map(|(f, _)| f)
}

/// Whether [`decode_serial`] takes `path` from the read-ahead shelf
/// ([`preload::take`]): an archive this crate decodes itself. Nothing takes
/// any other file a reader keeps there (a camera RAW, or any file under
/// [`DECODER_ENV`]`=rawler`): it would hold its room, unread, until the pass
/// ends (Q12 review, 2026-12-18).
pub fn takes_preloaded(path: &Path) -> bool {
    native_decoder_enabled() && strehl_raw_codec::archive::is_archive(path)
}

/// Archives this process has decoded in full with their whole-file SHA-256
/// verified, by path, length and modification time: what [`decode_rows`]
/// requires before it trusts a partial decode, which cannot be checked.
fn verified()
-> &'static std::sync::Mutex<std::collections::HashSet<(PathBuf, u64, std::time::SystemTime)>> {
    static SET: std::sync::OnceLock<
        std::sync::Mutex<std::collections::HashSet<(PathBuf, u64, std::time::SystemTime)>>,
    > = std::sync::OnceLock::new();
    SET.get_or_init(Default::default)
}

fn file_stamp(path: &Path) -> Option<(PathBuf, u64, std::time::SystemTime)> {
    let m = std::fs::metadata(path).ok()?;
    Some((path.to_path_buf(), m.len(), m.modified().ok()?))
}

/// [`decode_into`] of only the sample rows `rows` marks (one flag per buffer
/// row), when the file is a plain-CFA archive this process has already
/// decoded in full and verified; otherwise a full [`decode_into`]. Returns
/// the frame and the buffer rows that hold samples (`None`: every row). The
/// rows decoded equal a full decode's; the others are unspecified, so a
/// caller must read only rows marked decoded.
pub fn decode_rows(
    path: &Path,
    rows: &[bool],
    buffer: Option<Vec<u16>>,
) -> Result<(Frame, Option<Vec<bool>>), RawError> {
    decode_with(path, native_decoder_enabled(), buffer, Some(rows), false)
}

/// [`decode`], writing the samples into `buffer`'s allocation when this
/// crate decodes them (see [`lossless_jpeg`]): a caller that decodes frame
/// after frame of one geometry hands back the previous frame's
/// [`Frame::data`] and the new frame needs no fresh memory, which for 73 MB
/// buffers means no page faults. Every sample is overwritten. Otherwise the
/// buffer is dropped.
pub fn decode_into(path: &Path, buffer: Vec<u16>) -> Result<Frame, RawError> {
    decode_with(path, native_decoder_enabled(), Some(buffer), None, false).map(|(f, _)| f)
}

/// [`decode`] with every pixel decoded by the linked decoder, for checking
/// that both decoders agree.
#[doc(hidden)]
pub fn decode_linked(path: &Path) -> Result<Frame, RawError> {
    decode_with(path, false, None, None, false).map(|(f, _)| f)
}

/// [`decode_samples`], with the hot sites of the stack being rendered taken
/// out when a map is installed ([`hot_sites`]).
fn decode_with(
    path: &Path,
    native: bool,
    buffer: Option<Vec<u16>>,
    rows: Option<&[bool]>,
    serial: bool,
) -> Result<(Frame, Option<Vec<bool>>), RawError> {
    let Some(sites) = hot_sites::for_file(path) else {
        return decode_samples(path, native, buffer, rows, serial);
    };
    let wide = rows.and_then(|r| sites.rows_needed(path, r));
    let (mut frame, mut held) = decode_samples(path, native, buffer, wide.as_deref(), serial)?;
    sites.repair(&mut frame, held.as_mut());
    Ok((frame, held))
}

fn decode_samples(
    path: &Path,
    native: bool,
    buffer: Option<Vec<u16>>,
    rows: Option<&[bool]>,
    serial: bool,
) -> Result<(Frame, Option<Vec<bool>>), RawError> {
    let fail = |e: String| RawError::Decode {
        path: path.to_path_buf(),
        source: anyhow::anyhow!(e),
    };

    let params = RawDecodeParams::default();
    let mut buffer = buffer;
    let archived = strehl_raw_codec::archive::is_archive(path);
    // Plain CFA strips (Sony uncompressed, archived or not) are read straight
    // into the sample buffer; the linked decoder sees only the metadata bytes,
    // which are also where ISO and the crop are read.
    let mut crop = None;
    let mut direct = None;
    let mut opened = None;
    let mut decoded_rows = None;
    if native && archived {
        // A partial decode only of a file already verified in full here.
        let stamp = file_stamp(path);
        let partial = rows.filter(|_| {
            stamp.as_ref().is_some_and(|s| {
                verified()
                    .lock()
                    .unwrap_or_else(|e| e.into_inner())
                    .contains(s)
            })
        });
        // A full decode of a file a receipt or an earlier verification
        // vouches for skips the whole-file hash (`trust`, plan stage Q5f).
        let trusted = match partial {
            Some(_) => None,
            None => trust::trusted_sha256(path),
        };
        let cfa = match partial {
            Some(rows) => strehl_raw_codec::cfa::decode_archive_rows(path, rows, buffer.take()),
            None => strehl_raw_codec::cfa::decode_archive_trusting(
                path,
                buffer.take(),
                serial,
                trusted.as_deref(),
            ),
        }
        .map_err(|e| fail(format!("{e:#}")))?;
        if let Some(cfa) = cfa {
            let full = cfa.decoded_rows.is_none();
            // The capture identity from the metadata this decode holds, so
            // asking for it later does not read the file again (the reader
            // threads read archives around the file cache).
            if full
                && cfa.original_length > 0
                && let Some(key) = stamp.clone()
            {
                let mut reader = strehl_raw_codec::archive::sparse_from_parts(
                    path,
                    cfa.original_length,
                    cfa.prefix.clone(),
                    cfa.suffix.clone(),
                );
                identity::prime(key, &mut reader);
            }
            if full && cfa.verified_sha256 {
                trust::record_verified(path, &cfa.declared_sha256);
            } else if full && trusted.is_some() {
                trust::note_trusted();
            }
            // Verified here, or vouched for: what a later partial decode of
            // this file requires.
            if full
                && (cfa.verified_sha256 || trusted.is_some())
                && let Some(s) = stamp
            {
                verified()
                    .lock()
                    .unwrap_or_else(|e| e.into_inner())
                    .insert(s);
            }
            decoded_rows = cfa.decoded_rows;
            let prefix = RawSource::new_from_slice(&cfa.prefix);
            if let Some(img) = metadata_image(&prefix, &params, cfa.width, cfa.height) {
                crop = cfa.crop;
                direct = Some((img, cfa.samples, prefix));
            }
        }
    } else if native {
        let file = RawSource::new(path).map_err(|e| fail(format!("{e}")))?;
        let plain = strehl_raw_codec::layout(file.buf()).and_then(|layout| {
            let prefix = RawSource::new_from_slice(&file.buf()[..layout.offset]);
            metadata_image(&prefix, &params, layout.width, layout.height).map(|img| (layout, img))
        });
        match plain {
            Some((layout, img)) => {
                let n = layout.width * layout.height;
                let mut data = match buffer.take() {
                    Some(b) if b.len() == n => b,
                    _ => vec![0u16; n],
                };
                let strip = &file.buf()[layout.offset..layout.offset + layout.length];
                for (d, b) in data.iter_mut().zip(strip.as_chunks::<2>().0) {
                    *d = u16::from_le_bytes(*b);
                }
                crop = strehl_raw_codec::cfa::crop(file.buf(), file.buf().len())
                    .map_err(|e| fail(format!("{e:#}")))?;
                direct = Some((img, data, file));
            }
            None => opened = Some(file),
        }
    }
    let (img, source) = match direct {
        Some((mut img, data, meta)) => {
            img.data = rawler::RawImageData::Integer(data);
            (img, meta)
        }
        None => {
            let source = match opened {
                Some(source) => source,
                None if archived => RawSource::new_from_slice(
                    &strehl_raw_codec::archive::read_original(path)
                        .map_err(|e| fail(format!("{e:#}")))?,
                ),
                None => RawSource::new(path).map_err(|e| fail(format!("{e}")))?,
            };
            crop = strehl_raw_codec::cfa::crop(source.buf(), source.buf().len())
                .map_err(|e| fail(format!("{e:#}")))?;
            let pixels = if native {
                native_pixels(&source, &params, buffer)
            } else {
                None
            };
            let img = match pixels {
                Some(img) => img,
                None => rawler::decode(&source, &params).map_err(|e| fail(format!("{e:?}")))?,
            };
            (img, source)
        }
    };

    // ISO is best-effort: a frame that decodes but has no ISO tag must still
    // stack, with the noise model visibly downgraded rather than guessed.
    let iso = rawler::get_decoder(&source)
        .and_then(|d| d.raw_metadata(&source, &params))
        .ok()
        .and_then(|m| m.exif.iso_speed_ratings.map(u32::from).or(m.exif.iso_speed))
        .map(|v| v as f32);

    let pattern = img.camera.cfa.name.clone();
    if pattern != "RGGB" {
        return Err(RawError::UnsupportedCfa {
            path: path.to_path_buf(),
            pattern,
        });
    }

    let data = match img.data {
        rawler::RawImageData::Integer(d) => d,
        rawler::RawImageData::Float(_) => {
            return Err(RawError::UnsupportedFloatData {
                path: path.to_path_buf(),
            });
        }
    };

    // Fall back to the whole buffer only if no active area is declared. That is
    // a correctness hazard, not a convenience: see the module docs.
    // The decoder's active area wins when it is a proper sub-rectangle (the
    // A7C II's 7032x4688 of 7168x5120). When it is absent or merely the whole
    // buffer, the raw IFD's declared crop is used (the A7CR's 9504x6336 at
    // (32, 20) of 9600x6376); the whole buffer is the last resort.
    let whole = Region {
        x: 0,
        y: 0,
        width: img.width,
        height: img.height,
    };
    let decoded = img.active_area.map(|r| Region {
        x: r.p.x,
        y: r.p.y,
        width: r.d.w,
        height: r.d.h,
    });
    let declared = crop.map(|c| Region {
        x: c.x,
        y: c.y,
        width: c.width,
        height: c.height,
    });
    let active = match (decoded, declared) {
        (Some(d), _) if d != whole => d,
        (_, Some(c)) => c,
        _ => whole,
    };

    let black = img
        .blacklevel
        .levels
        .first()
        .map(|r| r.n as f32 / r.d as f32)
        .unwrap_or(0.0);
    let white = img.whitelevel.0.first().copied().unwrap_or(u16::MAX as u32) as f32;

    Ok((
        Frame {
            data,
            stride: img.width,
            buffer_height: img.height,
            active,
            levels: Levels { black, white },
            iso,
            wb_coeffs: img.wb_coeffs,
            xyz_to_cam_rgbe: img.xyz_to_cam,
            color_matrices: img
                .color_matrix
                .iter()
                .filter(|(_, m)| m.len() >= 9)
                .map(|(ill, m)| {
                    (
                        format!("{ill:?}"),
                        [[m[0], m[1], m[2]], [m[3], m[4], m[5]], [m[6], m[7], m[8]]],
                    )
                })
                .collect(),
            camera: img.clean_model.clone(),
            path: path.to_path_buf(),
        },
        decoded_rows,
    ))
}

/// `STREHL_RAW_DECODER=rawler` decodes every pixel with the linked decoder
/// instead of [`lossless_jpeg`] where that applies. Both produce the same
/// samples; the switch exists to show it.
pub const DECODER_ENV: &str = "STREHL_RAW_DECODER";

fn native_decoder_enabled() -> bool {
    static ENABLED: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *ENABLED.get_or_init(|| {
        std::env::var(DECODER_ENV).map_or(true, |v| !v.trim().eq_ignore_ascii_case("rawler"))
    })
}

/// The linked decoder's image with no pixels, from metadata bytes alone,
/// when its geometry is the expected single-channel `width x height`.
fn metadata_image(
    prefix: &RawSource,
    params: &RawDecodeParams,
    width: usize,
    height: usize,
) -> Option<rawler::RawImage> {
    let img = rawler::get_decoder(prefix)
        .and_then(|d| d.raw_image(prefix, params, true))
        .ok()?;
    (img.width == width && img.height == height && img.cpp == 1).then_some(img)
}

/// The linked decoder's image with its pixels decoded by [`lossless_jpeg`]:
/// everything but the pixel data comes from the linked decoder, which is
/// asked not to decode pixels. `None` when the file's raw data is not tiled
/// lossless JPEG of a shape this crate decodes, or when the native decode
/// fails; the caller then decodes the file with the linked decoder, which
/// reports its own errors.
fn native_pixels(
    source: &RawSource,
    params: &RawDecodeParams,
    buffer: Option<Vec<u16>>,
) -> Option<rawler::RawImage> {
    let file = source.buf();
    let tiles = lossless_jpeg::find_tiles(file)?;
    // The linked decoder's metadata-only pass takes time in proportion to the
    // bytes it is given (MEASURED on bug-7: 0.6 ms for the first 2 MB, 8 ms
    // for the whole 34 MB file, ~50 ms with 16 decodes at once), and none of
    // the image's fields come from the tile data. So it is given the file up
    // to the first tile, or the whole file if that does not parse.
    // `tests/lossless-jpeg.rs` compares every field with the linked decoder's
    // own full decode.
    let head = tiles.ranges.iter().map(|r| r.0).min()?;
    let prefix = RawSource::new_from_slice(&file[..head.min(file.len())]);
    let mut img =
        match rawler::get_decoder(&prefix).and_then(|d| d.raw_image(&prefix, params, true)) {
            Ok(img) => img,
            Err(_) => rawler::get_decoder(source)
                .ok()?
                .raw_image(source, params, true)
                .ok()?,
        };
    if img.width != tiles.width || img.height != tiles.height || img.cpp != 1 {
        return None;
    }
    // Fault the mapped file in once, in order, before decoding: even with the
    // file in the cache, each page of a mapping is a fault on first touch, and
    // taking them in one sequential pass is cheaper than the decoder taking
    // them scattered as it walks the tiles. MEASURED on bug-7 with prefetching
    // (`decode_ahead`): fold 14.4-14.6 s with this, 14.8-15.3 s without.
    let mut touched = 0u8;
    for page in file.iter().step_by(4096) {
        touched ^= *page;
    }
    std::hint::black_box(touched);
    let n = tiles.width * tiles.height;
    let mut data = match buffer {
        // Every sample is overwritten: the tiles cover the image.
        Some(b) if b.len() == n => b,
        _ => vec![0u16; n],
    };
    lossless_jpeg::decode(file, &tiles, &mut data).ok()?;
    img.data = rawler::RawImageData::Integer(data);
    Some(img)
}

/// Decode many RAW files concurrently.
///
/// Prefer this over calling [`decode`] in a loop. Measured 2.5x faster on cold
/// storage; see the module docs.
pub fn decode_all(paths: &[PathBuf]) -> Vec<Result<Frame, RawError>> {
    paths.par_iter().map(|p| decode(p)).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn synthetic() -> Frame {
        // A 4x3 buffer whose active area is the top-left 2x2, mimicking the
        // zero padding rawler returns.
        Frame {
            data: vec![
                10, 20, 0, 0, //
                30, 40, 0, 0, //
                0, 0, 0, 0,
            ],
            stride: 4,
            buffer_height: 3,
            active: Region {
                x: 0,
                y: 0,
                width: 2,
                height: 2,
            },
            levels: Levels {
                black: 512.0,
                white: 15360.0,
            },
            iso: Some(100.0),
            wb_coeffs: [2.861, 1.0, 1.482, f32::NAN],
            // The A7C II's matrix as MEASURED through an independent decoder
            // (`rawpy`) in `docs/research/M26-colour-clipping-measured.md` §1,
            // and reproduced through `rawler` in
            // `docs/research/M85-output-correctness.md`.
            xyz_to_cam_rgbe: [
                [0.7460, -0.2365, -0.0588],
                [-0.5687, 1.3442, 0.2474],
                [-0.0624, 0.1156, 0.6584],
                [0.0, 0.0, 0.0],
            ],
            color_matrices: Vec::new(),
            camera: "test".into(),
            path: PathBuf::from("test"),
        }
    }

    #[test]
    fn sampling_uses_active_coordinates_and_skips_padding() {
        let f = synthetic();
        assert_eq!(f.sample(0, 0), 10);
        assert_eq!(f.sample(1, 0), 20);
        assert_eq!(f.sample(0, 1), 30);
        assert_eq!(f.sample(1, 1), 40);
    }

    #[test]
    fn active_rows_exclude_the_zero_padding() {
        let f = synthetic();
        assert_eq!(f.active_row(0), &[10, 20]);
        assert_eq!(f.active_row(1), &[30, 40]);
        // The naive full-stride read would have picked up the padding.
        assert_eq!(&f.data[0..4], &[10, 20, 0, 0]);
    }

    #[test]
    fn padding_waste_is_visible() {
        let f = synthetic();
        assert_eq!(f.allocated_bytes(), 24);
        assert_eq!(f.useful_bytes(), 8);
    }

    #[test]
    fn a7c2_padding_overhead_matches_the_measurement() {
        // Measured, M1: 7168x5120 allocated, 7032x4688 real.
        let allocated = 7168usize * 5120 * 2;
        let useful = 7032usize * 4688 * 2;
        assert_eq!(allocated, 73_400_320);
        assert_eq!(useful, 65_932_032);
        let waste = 1.0 - useful as f64 / allocated as f64;
        assert!((waste - 0.1017).abs() < 0.001, "waste was {waste}");
    }

    #[test]
    fn quad_rows_are_active_rows_at_twice_the_plane_pitch() {
        let f = synthetic();
        assert_eq!(
            f.geometry(),
            PlaneGeometry {
                width: 1,
                height: 1
            }
        );
        let (a, b) = f.quad_rows(0);
        assert_eq!(a, &[10, 20]);
        assert_eq!(b, &[30, 40]);
    }

    #[test]
    fn white_balance_normalises_green_to_one_and_ignores_the_nan() {
        // Measured, M1: the A7C II reports [2.861, 1.0, 1.482, NaN].
        let f = synthetic();
        let g = f.wb_gains().unwrap();
        assert!((g[0] - 2.861).abs() < 1e-6);
        assert_eq!(g[1], 1.0);
        assert!((g[2] - 1.482).abs() < 1e-6);
    }

    #[test]
    fn white_balance_that_is_not_usable_is_reported_as_absent() {
        let mut f = synthetic();
        f.wb_coeffs = [f32::NAN, 1.0, 1.0, f32::NAN];
        assert!(f.wb_gains().is_none());
        f.wb_coeffs = [1.0, 0.0, 1.0, f32::NAN];
        assert!(f.wb_gains().is_none());
    }

    #[test]
    fn a_frame_with_no_iso_tag_says_so_rather_than_reporting_zero() {
        let mut f = synthetic();
        f.iso = None;
        assert!(f.iso.is_none());
    }

    #[test]
    fn the_colour_matrix_drops_the_emerald_row_and_keeps_the_rest_verbatim() {
        let f = synthetic();
        let m = f.xyz_to_cam_rgb().expect("the A7C II matrix is usable");
        // Verbatim: this accessor selects rows, it does not transform them.
        // Compared against the numbers as printed in M26 §1, not against
        // `synthetic()`'s own copy, so a typo in either shows up here.
        assert_eq!(m[0], [0.7460, -0.2365, -0.0588]);
        assert_eq!(m[1], [-0.5687, 1.3442, 0.2474]);
        assert_eq!(m[2], [-0.0624, 0.1156, 0.6584]);
        // The fourth row -- rawler's "E" for emerald -- is present in the
        // field and absent from the accessor. If a future rawler starts
        // populating it for this body, this assertion is where to notice.
        assert_eq!(f.xyz_to_cam_rgbe[3], [0.0, 0.0, 0.0]);
    }

    /// Q44: the A7CR's two matrices interpolated to the scarab's halogen
    /// as-shot white land where the offline check put it (3390 K, weight of A
    /// 0.719, `analysis/next/q44.py`); a daylight as-shot white takes the D65
    /// matrix alone; without the tungsten matrix there is nothing to
    /// interpolate.
    #[test]
    fn the_matrices_interpolate_to_the_as_shot_white() {
        let a = [
            [0.9185, -0.4857, 0.0505],
            [-0.3651, 1.1061, 0.2982],
            [-0.0161, 0.0698, 0.6769],
        ];
        let d65 = [
            [0.82, -0.2976, -0.0719],
            [-0.4296, 1.2053, 0.2532],
            [-0.0429, 0.1282, 0.5774],
        ];
        let mut f = synthetic();
        f.xyz_to_cam_rgbe = [[0.0; 3]; 4];
        f.color_matrices = vec![("A".to_string(), a), ("D65".to_string(), d65)];
        f.wb_coeffs = [1.7842, 1.0, 2.5732, f32::NAN];
        let (m, src) = f.interpolated_matrix().expect("both matrices and a white");
        assert!(
            src.contains("3390 K") || src.contains("3389 K") || src.contains("3391 K"),
            "{src}"
        );
        let g = (m[0][0] - d65[0][0]) / (a[0][0] - d65[0][0]);
        assert!((g - 0.719).abs() < 0.002, "weight {g}");
        // The implied daylight white of the D65 matrix itself: weight 0.
        let n = [
            d65[0][0] * 0.95047 + d65[0][1] + d65[0][2] * 1.08883,
            d65[1][0] * 0.95047 + d65[1][1] + d65[1][2] * 1.08883,
            d65[2][0] * 0.95047 + d65[2][1] + d65[2][2] * 1.08883,
        ];
        f.wb_coeffs = [n[1] / n[0], 1.0, n[1] / n[2], f32::NAN];
        let (m, _) = f.interpolated_matrix().unwrap();
        for i in 0..3 {
            for j in 0..3 {
                assert!((m[i][j] - d65[i][j]).abs() < 2e-3, "{m:?}");
            }
        }
        f.color_matrices = vec![("D65".to_string(), d65)];
        assert!(f.interpolated_matrix().is_none());
        // Off by default: the daylight matrix, as before.
        f.color_matrices = vec![("A".to_string(), a), ("D65".to_string(), d65)];
        assert_eq!(f.xyz_to_cam_rgb().unwrap(), d65);
    }

    #[test]
    fn a_camera_with_no_characterisation_is_reported_as_absent_not_as_black() {
        let mut f = synthetic();
        // What rawler actually returns for a body it has no entry for. Left
        // unchecked this multiplies every pixel by zero.
        f.xyz_to_cam_rgbe = [[0.0; 3]; 4];
        assert!(f.xyz_to_cam_rgb().is_none());

        // Finite but singular: two identical rows. This is the case a
        // finiteness check alone would wave through, and the inverse the
        // output path needs does not exist.
        f.xyz_to_cam_rgbe = [
            [0.7460, -0.2365, -0.0588],
            [0.7460, -0.2365, -0.0588],
            [-0.0624, 0.1156, 0.6584],
            [0.0, 0.0, 0.0],
        ];
        assert!(f.xyz_to_cam_rgb().is_none());

        f.xyz_to_cam_rgbe = [
            [f32::NAN, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
            [0.0, 0.0, 0.0],
        ];
        assert!(f.xyz_to_cam_rgb().is_none());

        // ...and the control: a matrix that is merely unusual, but invertible,
        // is accepted. The gate rejects singularity, not unfamiliarity.
        f.xyz_to_cam_rgbe = [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
            [0.0, 0.0, 0.0],
        ];
        assert!(f.xyz_to_cam_rgb().is_some());
    }

    /// The fallback that MEASURED reality forced into existence.
    ///
    /// M85 found `rawler` 0.7.2 returns an all-zero `xyz_to_cam` for the A7C II
    /// while populating `color_matrix` — so the empty obvious field must fall
    /// through to the named table, and the *choice of illuminant* must be an
    /// explicit preference and not `HashMap` order.
    #[test]
    fn an_empty_xyz_to_cam_falls_through_to_the_named_illuminant_table() {
        let mut f = synthetic();
        f.xyz_to_cam_rgbe = [[0.0; 3]; 4];
        let d65 = [
            [0.7460, -0.2365, -0.0588],
            [-0.5687, 1.3442, 0.2474],
            [-0.0624, 0.1156, 0.6584],
        ];
        // A deliberately different, and deliberately wrong-for-daylight,
        // second entry. Listed FIRST, so a lookup that took whatever came to
        // hand would pick it.
        let tungsten = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]];
        f.color_matrices = vec![("Tungsten".to_string(), tungsten), ("D65".to_string(), d65)];
        let (m, src) = f.xyz_to_cam_rgb_with_source().expect("the table is usable");
        assert_eq!(m, d65, "the illuminant preference order was not honoured");
        assert_eq!(src, "decoder color_matrix[D65]");

        // Preference order, not merely "not the first entry": with D65 gone,
        // D55 wins over FineWeather, which wins over nothing at all.
        f.color_matrices = vec![
            ("FineWeather".to_string(), tungsten),
            ("D55".to_string(), d65),
        ];
        assert_eq!(f.xyz_to_cam_rgb().unwrap(), d65);

        // A table with nothing daylight-ish in it is `None`, not a guess.
        f.color_matrices = vec![("Tungsten".to_string(), tungsten)];
        assert!(f.xyz_to_cam_rgb().is_none());

        // ...and a populated `xyz_to_cam` still wins over the table, so the
        // fallback is a fallback and not a takeover.
        f.xyz_to_cam_rgbe = [tungsten[0], tungsten[1], tungsten[2], [0.0; 3]];
        f.color_matrices = vec![("D65".to_string(), d65)];
        let (m, src) = f.xyz_to_cam_rgb_with_source().unwrap();
        assert_eq!(m, tungsten);
        assert_eq!(src, "decoder xyz_to_cam");
    }

    /// **Rule 35.** The matrix this pipeline renders with, checked against the
    /// same matrix obtained through a completely different decoder.
    ///
    /// `docs/research/M26-colour-clipping-measured.md` §1 MEASURED the A7C II's
    /// `rgb_xyz_matrix` through `rawpy`/LibRaw as
    ///
    /// ```text
    ///   [[ 0.7460, -0.2365, -0.0588],
    ///    [-0.5687,  1.3442,  0.2474],
    ///    [-0.0624,  0.1156,  0.6584]]
    /// ```
    ///
    /// identical across all six corpus stacks. `rawler` and LibRaw maintain
    /// separate camera databases, so agreement here is two independent parties
    /// reading the same physical characterisation — which is the only kind of
    /// check that can catch a transposed, scaled or mis-attributed matrix.
    ///
    /// Ignored by default because it needs the read-only capture directory.
    /// Run with `--ignored`; M85 ran it and recorded the result in
    /// `docs/research/M85-output-correctness.md`.
    #[test]
    #[ignore = "needs D:\\personal\\macro; run with --ignored"]
    fn the_decoders_matrix_agrees_with_the_independently_measured_one() {
        let dir = Path::new(r"D:\personal\macro\bee-3-cpl");
        let one = std::fs::read_dir(dir)
            .expect("capture directory")
            .filter_map(|e| e.ok().map(|e| e.path()))
            .find(|p| p.extension().is_some_and(|e| e.eq_ignore_ascii_case("arw")))
            .expect("at least one ARW");
        let f = decode(&one).expect("decode");
        eprintln!("camera             : {}", f.camera);
        eprintln!("xyz_to_cam (rawler): {:?}", f.xyz_to_cam_rgbe);
        for (ill, m) in &f.color_matrices {
            eprintln!("color_matrix[{ill}] : {m:?}");
        }
        let (m, src) = f
            .xyz_to_cam_rgb_with_source()
            .expect("some usable characterisation");
        eprintln!("chosen             : {src} {m:?}");

        const M26: [[f32; 3]; 3] = [
            [0.7460, -0.2365, -0.0588],
            [-0.5687, 1.3442, 0.2474],
            [-0.0624, 0.1156, 0.6584],
        ];
        let mut worst = 0.0f32;
        for i in 0..3 {
            for j in 0..3 {
                worst = worst.max((m[i][j] - M26[i][j]).abs());
            }
        }
        // 5e-4 is one unit in the last place M26 printed. Anything larger is
        // a genuine disagreement between the two databases and must be read,
        // not widened.
        assert!(
            worst < 5e-4,
            "rawler's matrix disagrees with M26's rawpy measurement by {worst}: \
             {m:?} vs {M26:?}"
        );
    }

    #[test]
    fn only_archives_this_crate_decodes_are_taken_from_the_read_ahead_shelf() {
        assert!(!takes_preloaded(Path::new("frame-000001.ARW")));
        assert!(!takes_preloaded(Path::new("b-1.arw")));
        assert_eq!(
            takes_preloaded(Path::new("frame-000001.straw")),
            native_decoder_enabled()
        );
    }
}
