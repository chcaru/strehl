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
//! the ramp may be that clip). `colour`: as `long`, but by the brightest of the
//! four photosites in the site's own colour, so a colour that the long exposure
//! holds is read from it although another one is clipped there. Where the two
//! exposures do not tell the same light of a colour that is held (apart by more
//! than the shorter one's noise and by more than 0.15 of the light: the shorter
//! one lies a little out of place, or another plane lent it), all colours go by the
//! brightest of the four again, so that no coloured rim comes of it ([`apart`]).
//! Without the eight carried colours `colour` is `long`. A frame whose own group
//! was refused blends as off, and so does the lateral-colour preview.
use super::*;

pub(crate) const EDGE_ENV: &str = "STREHL_HIGHLIGHT_EDGE";

/// What [`EDGE_ENV`] asks for.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Edge {
    Off,
    Long,
    Colour,
}

fn parse(v: Option<&str>) -> std::result::Result<Edge, String> {
    match v.map(str::trim) {
        None | Some("" | "off") => Ok(Edge::Off),
        Some("long") => Ok(Edge::Long),
        Some("colour") => Ok(Edge::Colour),
        Some(other) => Err(format!(
            "{EDGE_ENV}={other:?}: expected off, long or colour"
        )),
    }
}

/// [`EDGE_ENV`], read once.
pub(crate) fn choice() -> Result<Edge> {
    static CHOICE: std::sync::OnceLock<std::result::Result<Edge, String>> =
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
    /// The brightest raw code of each colour there.
    codes: Vec<[u16; 3]>,
}

/// What the four photosites round a site hold of its colour, black-subtracted
/// DN, and their brightest raw code: of all colours, and of its own.
#[derive(Clone, Copy, Debug)]
pub(super) struct Four {
    pub low: f32,
    pub high: f32,
    pub raw: u16,
    pub own: u16,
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
        let mut codes = vec![[0u16; 3]; data.len()];
        data.par_chunks_mut(TILE * TILE)
            .zip(codes.par_chunks_mut(TILE * TILE))
            .zip(&kept)
            .for_each(|((tile, codes), &t)| {
                let (x0, y0) = (t % tw * TILE, t / tw * TILE);
                for (i, (s, code)) in tile.iter_mut().zip(codes).enumerate() {
                    let (x, y) = (x0 + i % TILE, y0 + i / TILE);
                    if x < bright.w && y < bright.h {
                        *s = base.sample3(x as isize, y as isize);
                        *code = base.codes3(x as isize, y as isize);
                    }
                }
            });
        Self { at, data, codes }
    }

    /// Of colour `c` round the pull at floor `(fx, fy)`, each photosite clamped
    /// to the active area; `None` outside the kept tiles.
    pub(super) fn four(&self, bright: &Bright, c: usize, fx: f64, fy: f64) -> Option<Four> {
        let of = |v: f64, k: f64, n: usize| (v + k).clamp(0.0, (n - 1) as f64) as usize;
        let mut out = Four {
            low: f32::INFINITY,
            high: f32::NEG_INFINITY,
            raw: 0,
            own: 0,
        };
        for y in [of(fy, 0.0, bright.h), of(fy, 1.0, bright.h)] {
            for x in [of(fx, 0.0, bright.w), of(fx, 1.0, bright.w)] {
                let tile = self.at[y / TILE * bright.tw + x / TILE];
                if tile == u32::MAX {
                    return None;
                }
                let i = tile as usize * TILE * TILE + y % TILE * TILE + x % TILE;
                let s = self.data[i][c];
                out.own = out.own.max(self.codes[i][c]);
                out.low = out.low.min(s);
                out.high = out.high.max(s);
                out.raw = out.raw.max(bright.b[y * bright.w + x]);
            }
        }
        Some(out)
    }
}

/// From where to where the two exposures are apart, for [`apart`]: the square of
/// how many noises of the shorter one, and the part of the light.
const NOISES2: [f32; 2] = [2.5 * 2.5, 3.5 * 3.5];
const LIGHT: [f32; 2] = [0.15, 0.3];

/// How far the two exposures tell a different light of a colour that the long one
/// holds, 0 to 1: `long` its pull, `short` the shorter one's before the ratio `k`,
/// `noise` the injected model of that colour (DN of noise power a DN of light, and
/// at none). The device's `hl_apart`, operand for operand.
pub(super) fn apart(
    long: f32,
    short: f32,
    four: Four,
    noise: [f32; 2],
    k: f32,
    black: f32,
    full: f32,
) -> f32 {
    if ramp(four.own, black, full) >= 0.5 {
        return 0.0;
    }
    let (low, high) = (four.low.max(0.0), four.high.max(0.0));
    let l = long.max(low).min(high);
    let s = (k * short).max(low);
    let top = l.max(s).max(1.0);
    let d = (l - s).abs();
    let step = |v: f32, [a, b]: [f32; 2]| ((v - a) / (b - a)).clamp(0.0, 1.0);
    let power = k * k * (noise[0] * (top / k) + noise[1]);
    step(d * d / power, NOISES2).min(step(d / top, LIGHT))
}

/// A site's value and the shorter exposure's weight in it, from the long
/// exposure's pull and the shorter one's times the ratio (`None` where it has
/// none). `apart`: under `colour`, how far the exposures disagree at the
/// photosite. `pins`: a sample at the container's top lies in the site's window.
/// The device's `hl_blend` (flag 32), operand for operand.
pub(super) fn held(
    long: f32,
    short: Option<f32>,
    four: Four,
    apart: Option<f32>,
    pins: bool,
    black: f32,
    full: f32,
) -> (f32, f32) {
    let (low, high) = (four.low.max(0.0), four.high.max(0.0));
    let long = long.max(low).min(high);
    let all = ramp(four.raw, black, full);
    let (raw, w) = match apart {
        None => (four.raw, all),
        Some(u) => {
            let own = ramp(four.own, black, full);
            (four.own, own + (all - own) * u)
        }
    };
    match short {
        Some(s) if w > 0.0 => {
            let s = s.max(low);
            let open = w >= 1.0 && !(pins && raw < CONTAINER_MAX_DN - 2);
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
        assert_eq!(parse(None), Ok(Edge::Off));
        assert_eq!(parse(Some("")), Ok(Edge::Off));
        assert_eq!(parse(Some("off")), Ok(Edge::Off));
        assert_eq!(parse(Some(" long ")), Ok(Edge::Long));
        assert_eq!(parse(Some("colour")), Ok(Edge::Colour));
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
            own: 600,
        };
        assert_eq!(
            held(55.0, Some(0.0), dark, None, false, black, full),
            (55.0, 0.0)
        );
        assert_eq!(
            held(-300.0, Some(243.0), dark, None, false, black, full),
            (40.0, 0.0)
        );
        let clipped = Four {
            low: 900.0,
            high: 15869.0,
            raw: 16383,
            own: 16383,
        };
        let (v, w) = held(9000.0, Some(60_000.0), clipped, None, false, black, full);
        assert_eq!((v, w), (60_000.0, 1.0));
        assert_eq!(
            held(9000.0, Some(0.0), clipped, None, false, black, full).0,
            900.0
        );
        // On the ramp the four still hold the light: the most of them bounds it.
        // Past it they may be a clip under the container's top, and do not.
        let ramped = Four {
            low: 5000.0,
            high: 8000.0,
            raw: 13_600,
            own: 13_600,
        };
        let (v, w) = held(7000.0, Some(9100.0), ramped, None, false, black, full);
        assert!(w > 0.0 && w < 1.0 && v > 7000.0 && v < 8000.0, "{v} {w}");
        let past = Four {
            raw: 15_360,
            own: 15_360,
            ..ramped
        };
        assert_eq!(
            held(7000.0, Some(40_000.0), past, None, false, black, full).0,
            40_000.0
        );
        // Beside a sample at the container's top it is no clip, and bounds.
        assert_eq!(
            held(7000.0, Some(40_000.0), past, None, true, black, full).0,
            8000.0
        );
        // Without the four, today's blend would have given the first site black.
        assert_eq!(
            held(55.0, None, clipped, None, false, black, full),
            (900.0, 0.0)
        );
    }

    /// A held colour beside another one's clip keeps the long exposure while the
    /// two exposures agree, and goes with the others where they do not.
    #[test]
    fn a_held_colour_goes_by_its_own_clip_unless_the_exposures_disagree() {
        let (black, full, k, noise) = (512.0, 15871.0, 80.0, [0.404, 1.78]);
        let blue = Four {
            low: 3000.0,
            high: 3400.0,
            raw: 16383,
            own: 3900,
        };
        let told = |short: f32| apart(3200.0, short, blue, noise, k, black, full);
        // Two steps of the shorter one off is its noise; half the light is not.
        assert_eq!(told(42.0), 0.0);
        assert_eq!(told(80.0), 1.0);
        let at = |u| held(3200.0, Some(42.0 * k), blue, u, true, black, full);
        assert_eq!(at(Some(0.0)), (3200.0, 0.0));
        assert_eq!(at(Some(1.0)), at(None));
        assert_eq!(at(None), (3360.0, 1.0));
        // A clipped colour is no witness.
        let green = Four { own: 16383, ..blue };
        assert_eq!(apart(3200.0, 80.0, green, noise, k, black, full), 0.0);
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
                    let codes =
                        [(0, 0), (1, 0), (0, 1), (1, 1)].map(|(i, j)| base.codes3(x + i, y + j)[c]);
                    assert_eq!(Some(four.own), codes.into_iter().max());
                }
            }
        }
        assert!(kept.four(&bright, 0, 3.0, 3.0).is_none());
    }
}
