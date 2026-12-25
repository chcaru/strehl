//! `STREHL_HIGHLIGHT_EDGE` (lane qf-joinblack): which exposure a site beside a
//! clipped glint is read from. Unset, empty or `off`: the shorter exposure takes
//! every site within two photosites of the sixteen samples its pull reads, so a
//! dark site beside a glint gets a sample whose one step is the exposure ratio
//! (80 DN on an 80 times shorter exposure): black, or one colour alone. `long`:
//! the same sites, but the shorter exposure is let in by the brightest of the four
//! photosites round the site only, on the same ramp; the long exposure's pull is
//! kept between those four samples (a clipped sample further out can only ring),
//! and the shorter one's at the least of them or above, and at the most of them or
//! below where none of the four is clipped: while the ramp has not let it in whole,
//! or while a sample at the container's top lies in the window and none of the four
//! is one (a sensor may clip under that top, and without such a sample a value past
//! the ramp may be that clip). A frame
//! whose own group was refused blends as off, and so does the lateral-colour
//! preview.
use super::*;

pub(crate) const EDGE_ENV: &str = "STREHL_HIGHLIGHT_EDGE";

fn parse(v: Option<&str>) -> std::result::Result<bool, String> {
    match v.map(str::trim) {
        None | Some("" | "off") => Ok(false),
        Some("long") => Ok(true),
        Some(other) => Err(format!("{EDGE_ENV}={other:?}: expected off or long")),
    }
}

/// Whether [`EDGE_ENV`] is `long`; read once.
pub(crate) fn long() -> Result<bool> {
    static CHOICE: std::sync::OnceLock<std::result::Result<bool, String>> =
        std::sync::OnceLock::new();
    CHOICE
        .get_or_init(|| parse(std::env::var(EDGE_ENV).ok().as_deref()))
        .clone()
        .map_err(|e| anyhow::anyhow!(e))
}

/// The long exposure's own samples in the tiles beside a bright one, kept from
/// before the gather writes over them.
pub(super) struct LongTiles {
    /// Each tile's place in `data`, in tiles; `u32::MAX` for none.
    at: Vec<u32>,
    /// Red, green and blue of a tile's photosites, row by row.
    data: Vec<[f32; 3]>,
}

/// What the four photosites round a site hold of its colour, black-subtracted
/// DN, and their brightest raw code.
#[derive(Clone, Copy, Debug)]
pub(super) struct Four {
    pub low: f32,
    pub high: f32,
    pub raw: u16,
}

impl LongTiles {
    /// Of the tiles that touch one reaching `lo`, or a corner of it: every site
    /// whose brightness window reaches `lo` has its four photosites in them.
    pub(super) fn new(base: &Assembled<'_>, bright: &Bright, lo: u16) -> Self {
        let (tw, th) = (bright.tw, bright.h.div_ceil(TILE));
        let kept: Vec<usize> = (0..tw * th)
            .filter(|t| {
                let (tx, ty) = (t % tw, t / tw);
                (ty.saturating_sub(1)..(ty + 2).min(th)).any(|y| {
                    (tx.saturating_sub(1)..(tx + 2).min(tw)).any(|x| bright.tiles[y * tw + x] >= lo)
                })
            })
            .collect();
        let mut at = vec![u32::MAX; tw * th];
        for (k, &t) in kept.iter().enumerate() {
            at[t] = k as u32;
        }
        let mut data = vec![[0f32; 3]; kept.len() * TILE * TILE];
        data.par_chunks_mut(TILE * TILE)
            .zip(&kept)
            .for_each(|(tile, &t)| {
                let (x0, y0) = (t % tw * TILE, t / tw * TILE);
                for (i, s) in tile.iter_mut().enumerate() {
                    let (x, y) = (x0 + i % TILE, y0 + i / TILE);
                    if x < bright.w && y < bright.h {
                        *s = base.sample3(x as isize, y as isize);
                    }
                }
            });
        Self { at, data }
    }

    /// Of colour `c` round the pull at floor `(fx, fy)`, each photosite clamped
    /// to the active area; `None` outside the kept tiles.
    pub(super) fn four(&self, bright: &Bright, c: usize, fx: f64, fy: f64) -> Option<Four> {
        let of = |v: f64, k: f64, n: usize| (v + k).clamp(0.0, (n - 1) as f64) as usize;
        let mut out = Four {
            low: f32::INFINITY,
            high: f32::NEG_INFINITY,
            raw: 0,
        };
        for y in [of(fy, 0.0, bright.h), of(fy, 1.0, bright.h)] {
            for x in [of(fx, 0.0, bright.w), of(fx, 1.0, bright.w)] {
                let tile = self.at[y / TILE * bright.tw + x / TILE];
                if tile == u32::MAX {
                    return None;
                }
                let s = self.data[tile as usize * TILE * TILE + y % TILE * TILE + x % TILE][c];
                out.low = out.low.min(s);
                out.high = out.high.max(s);
                out.raw = out.raw.max(bright.b[y * bright.w + x]);
            }
        }
        Some(out)
    }
}

/// A site's value and the shorter exposure's weight in it, from the long
/// exposure's pull and the shorter one's times the ratio (`None` where it has
/// none). `pins`: a sample at the container's top lies in the site's window. The device's `hl_blend` (flag 32), operand for operand.
pub(super) fn held(
    long: f32,
    short: Option<f32>,
    four: Four,
    pins: bool,
    black: f32,
    full: f32,
) -> (f32, f32) {
    let (low, high) = (four.low.max(0.0), four.high.max(0.0));
    let long = long.max(low).min(high);
    let w = ramp(four.raw, black, full);
    match short {
        Some(s) if w > 0.0 => {
            let s = s.max(low);
            let open = w >= 1.0 && !(pins && four.raw < CONTAINER_MAX_DN - 2);
            let s = if open { s } else { s.min(high) };
            (long * (1.0 - w) + s * w, w)
        }
        _ => (long, 0.0),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_switch_is_off_unless_long_and_refuses_anything_else() {
        assert_eq!(parse(None), Ok(false));
        assert_eq!(parse(Some("")), Ok(false));
        assert_eq!(parse(Some("off")), Ok(false));
        assert_eq!(parse(Some(" long ")), Ok(true));
        assert!(parse(Some("on")).is_err());
    }

    /// A dark site beside a clipped photosite keeps the long exposure, without
    /// its ringing; one with a clipped photosite of its four takes the shorter
    /// one, never under what the long one saw there.
    #[test]
    fn a_site_takes_the_short_exposure_only_beside_its_own_clip() {
        let (black, full) = (512.0, 15871.0);
        let dark = Four {
            low: 40.0,
            high: 70.0,
            raw: 600,
        };
        assert_eq!(held(55.0, Some(0.0), dark, false, black, full), (55.0, 0.0));
        assert_eq!(
            held(-300.0, Some(243.0), dark, false, black, full),
            (40.0, 0.0)
        );
        let clipped = Four {
            low: 900.0,
            high: 15869.0,
            raw: 16383,
        };
        let (v, w) = held(9000.0, Some(60_000.0), clipped, false, black, full);
        assert_eq!((v, w), (60_000.0, 1.0));
        assert_eq!(
            held(9000.0, Some(0.0), clipped, false, black, full).0,
            900.0
        );
        // On the ramp the four still hold the light: the most of them bounds it.
        // Past it they may be a clip under the container's top, and do not.
        let ramped = Four {
            low: 5000.0,
            high: 8000.0,
            raw: 13_600,
        };
        let (v, w) = held(7000.0, Some(9100.0), ramped, false, black, full);
        assert!(w > 0.0 && w < 1.0 && v > 7000.0 && v < 8000.0, "{v} {w}");
        let past = Four {
            raw: 15_360,
            ..ramped
        };
        assert_eq!(
            held(7000.0, Some(40_000.0), past, false, black, full).0,
            40_000.0
        );
        // Beside a sample at the container's top it is no clip, and bounds.
        assert_eq!(
            held(7000.0, Some(40_000.0), past, true, black, full).0,
            8000.0
        );
        // Without the four, today's blend would have given the first site black.
        assert_eq!(held(55.0, None, clipped, false, black, full), (900.0, 0.0));
    }

    /// The four samples of a site are the group's own, wherever its brightness
    /// window reaches the ramp; a far tile is not kept.
    #[test]
    fn the_kept_tiles_hold_every_site_a_window_reaches() {
        let (w, h) = (96usize, 80usize);
        let b: Vec<u16> = (0..w * h)
            .map(|i| if i == 40 * w + 47 { 16383 } else { 600 })
            .collect();
        let tw = w.div_ceil(TILE);
        let mut tiles = vec![0u16; tw * h.div_ceil(TILE)];
        for (i, &v) in b.iter().enumerate() {
            let t = &mut tiles[i / w / TILE * tw + i % w / TILE];
            *t = (*t).max(v);
        }
        let bright = Bright { w, h, b, tw, tiles };
        let data: Vec<u16> = (0..w * h).map(|i| 512 + (i % 251) as u16).collect();
        let base = Assembled {
            sources: [&data[..]; 4],
            offsets: [(0, 0), (1, 0), (0, 1), (1, 1)],
            members_at: [(0, 0), (1, 0), (0, 1), (1, 1)].map(|(x, y)| {
                strehl_core::pixel_shift::site_members(&[(0, 0), (1, 0), (0, 1), (1, 1)], x, y)
            }),
            inv: [1.0; 4],
            single: false,
            stride: w as isize,
            bh: h as isize,
            origin: (0, 0),
            size: (w as isize, h as isize),
            black: 512.0,
        };
        let kept = LongTiles::new(&base, &bright, 12415);
        for y in 34..=46 {
            for x in 41..=53 {
                for c in 0..3 {
                    let four = kept.four(&bright, c, x as f64, y as f64).expect("kept");
                    let s =
                        [(0, 0), (1, 0), (0, 1), (1, 1)].map(|(i, j)| base.sample(c, x + i, y + j));
                    assert_eq!(four.low, s.iter().copied().fold(f32::INFINITY, f32::min));
                    assert_eq!(four.high, s.iter().copied().fold(-1.0, f32::max));
                    let own = (46..=47).contains(&x) && (39..=40).contains(&y);
                    assert_eq!(four.raw, if own { 16383 } else { 600 });
                }
            }
        }
        assert!(kept.four(&bright, 0, 3.0, 3.0).is_none());
    }
}
