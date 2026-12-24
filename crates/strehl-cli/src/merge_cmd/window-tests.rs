//! A kept window against the whole fold it was cut from, on a made stack; the
//! form on disk; and where the rectangle is put.

use super::*;

fn geometry(width: usize, height: usize) -> PlaneGeometry {
    PlaneGeometry { width, height }
}

#[test]
fn a_kept_plane_comes_back_bit_for_bit() {
    let mut p: Vec<f32> = (0..5000).map(|i| (i * 13 % 65536) as f32).collect();
    for (at, v) in [
        (3, 0.5),
        (4, -0.0),
        (5, -7.0),
        (6, 65536.0),
        (7, f32::NAN),
        (4999, 1e9),
    ] {
        p[at] = v;
    }
    let same = |p: &[f32]| {
        let (listed, bytes) = pack(p);
        assert_eq!(bytes.len(), packed_len(p.len(), listed));
        let back = unpack(&bytes, p.len(), listed);
        assert!(p.iter().zip(&back).all(|(a, b)| a.to_bits() == b.to_bits()));
        listed
    };
    assert_eq!(same(&p), 6);
    // Too many that are not whole: kept as they are.
    let fine: Vec<f32> = (0..999).map(|i| i as f32 + 0.25).collect();
    assert_eq!(same(&fine), fine.len() + 1);
}

#[test]
fn the_rectangle_holds_the_place_its_border_and_the_corner_rule() {
    let g = geometry(4752, 3168);
    for place in [
        [0, 0, 10, 10],
        [5000, 4000, 800, 800],
        [9494, 6326, 10, 10],
        [1, 6335, 1, 1],
        [0, 0, 9504, 6336],
    ] {
        let [x, y, w, h] = rect_round(place, g).unwrap();
        assert_eq!((x % STEP, y % STEP), (0, 0), "{place:?}");
        assert!(x + w <= g.width && y + h <= g.height && w >= LEAST && h >= LEAST);
        let round = |at: usize, len: usize, from: usize, size: usize, whole: usize| {
            let left = from == 0 || from + BORDER <= at / 2;
            let right = from + size == whole || from + size >= (at + len).div_ceil(2) + BORDER;
            left && right
        };
        assert!(
            round(place[0], place[2], x, w, g.width),
            "{place:?} {x} {w}"
        );
        assert!(
            round(place[1], place[3], y, h, g.height),
            "{place:?} {y} {h}"
        );
    }
    assert!(rect_round([9500, 0, 10, 10], g).is_err());
}

#[test]
fn a_turned_place_lies_where_the_picture_shows_it() {
    let g = geometry(4752, 3168);
    let at = [4368, 3295, 800, 700];
    assert_eq!(lying(at, 0, g), Some(at));
    // Upright pixel (x, y) is the file's (9503 - y, x), one turn to the left.
    assert_eq!(lying(at, 1, g), Some([9504 - 3295 - 700, 4368, 700, 800]));
    assert_eq!(
        lying(at, 2, g),
        Some([9504 - 4368 - 800, 6336 - 3295 - 700, 800, 700])
    );
    assert_eq!(lying(at, 3, g), Some([3295, 6336 - 4368 - 800, 700, 800]));
    assert_eq!(lying([0, 9000, 800, 800], 1, g), None);
}

#[test]
fn every_stage_is_a_switch_a_window_takes() {
    use clap::ValueEnum as _;
    for stage in Stage::value_variants() {
        assert!(FOLDABLE.contains(&stage.off().0));
    }
    assert!(!FOLDABLE.iter().any(|n| QUIET.contains(n)));
}

/// Frame `j` of a made stack: texture in focus at a depth that runs across the
/// picture, over a ground with a bright edge, whole numbers as a gather leaves.
fn made(j: usize, w: usize, h: usize) -> Vec<Vec<f32>> {
    let draw = |x: usize, y: usize, s: usize| {
        let mut v = (x.wrapping_mul(73_856_093))
            ^ (y.wrapping_mul(19_349_663))
            ^ (s.wrapping_mul(83_492_791));
        v = (v ^ (v >> 13)).wrapping_mul(2_654_435_761) & 0xffff_ffff;
        ((v >> 7) % 1024) as f32 / 1024.0 - 0.5
    };
    (0..4)
        .map(|c| {
            (0..w * h)
                .map(|i| {
                    let (x, y) = (i % w, i / w);
                    let off = (j as f32 - 6.0 * x as f32 / w as f32).abs();
                    let ground = if y > h / 2 { 4000.0 } else { 600.0 };
                    let detail = 900.0 * draw(x / 2, y / 2, 7) / (1.0 + 4.0 * off * off);
                    let grain = 60.0 * draw(x, y, 100 + 4 * j + c);
                    (ground + detail + grain).max(0.0).round()
                })
                .collect()
        })
        .collect()
}

#[test]
fn a_window_folds_to_what_the_whole_fold_made_there() {
    let (w, h, frames) = (1500, 960, 7);
    let g = geometry(w, h);
    let cfg = MergeConfig {
        bands: 5,
        ..MergeConfig::default()
    };
    let rect = [256, 0, 1000, 960];
    let dir = std::env::temp_dir().join(format!("strehl-window-test-{}", std::process::id()));
    let (part, kept) = (dir.join("part"), dir.join("kept"));
    std::fs::create_dir_all(&part).unwrap();
    let mut fill = Fill {
        rect,
        planes: 4,
        per_chunk: 4,
        out: std::io::BufWriter::new(std::fs::File::create(part.join("planes.bin")).unwrap()),
        part,
        kept: kept.clone(),
        at: 0,
        frames: Vec::new(),
        head: json!({
            "form": FORM, "rect": rect, "planes": 4, "halves": false,
            "switches": {}, "merge": {
                "bands": cfg.bands, "gate": cfg.gate, "exponent": cfg.exponent,
                "sharpen": cfg.sharpen_per_octave,
                "select": format!("{:?}", cfg.select), "base": format!("{:?}", cfg.base),
            },
        }),
    };
    let new = || BandMerge::new(w, h, 4, cfg);
    let (mut whole, mut chunk) = (None::<BandMerge>, new());
    let mut fws = FrameWorkspace::new(chunk.sizes(), 4);
    for j in 0..frames {
        let planes = made(j, w, h);
        let luma: Vec<f32> = planes[1]
            .iter()
            .zip(&planes[2])
            .map(|(a, b)| 0.5 * (a + b))
            .collect();
        let var: Vec<f32> = luma.iter().map(|v| 3.0 + v / 9.0).collect();
        let beta = [0.4 + 0.01 * j as f32, 0.1];
        let refs: Vec<&[f32]> = planes.iter().map(Vec::as_slice).collect();
        fws.next_frame();
        chunk.add_frame_with_gain(&refs, &luma, &var, Some(&beta), &mut fws);
        fill.add(j, &cut(&planes, &var, w, rect), &beta).unwrap();
        if j == 3 || j + 1 == frames {
            let done = std::mem::replace(&mut chunk, new());
            match whole.as_mut() {
                Some(whole) => whole.absorb(&done),
                None => whole = Some(done),
            }
        }
    }
    let whole = whole.unwrap();
    let light = whole.finish(&mut Workspace::new(whole.sizes()));
    fill.seal(&whole, &light, g.width).unwrap();

    let head = read_head(&kept).unwrap();
    // The worst difference at least `BORDER` from a cut edge.
    let worst = |leave_out: Option<LeaveOut>| {
        let mut open = Kept::open(&kept, &head, leave_out).unwrap();
        let folded = open.fold(false, true).unwrap();
        let [dx, dy, fw, fh] = open.part;
        let mut worst = 0.0f32;
        for (a, b) in folded.light.iter().zip(&light) {
            for y in dy..fh {
                for x in BORDER..fw - BORDER {
                    let there = b[(y + rect[1] + dy) * w + x + rect[0] + dx];
                    worst = worst.max((a[y * fw + x] - there).abs());
                }
            }
        }
        (worst, folded)
    };
    let (near, folded) = worst(None);
    assert!(near < 1.0, "{near} DN");
    let watch = folded.watch.expect("asked for");
    // In focus at x 256 + 500 of 1500 is frame 3, at x 256 + 250 frame 2. Read
    // well above the bright edge, which lies on every frame alike.
    let named = |x: usize, frame: i32| {
        let at = |i: usize| (100 + i / 40) * 500 + x / 2 - 20 + i % 40;
        let right = (0..1600).filter(|i| watch.winner()[1][at(*i)] == frame);
        right.count() as f32 / 1600.0
    };
    let (three, two) = (named(500, 3), named(250, 2));
    assert!(three > 0.9 && two > 0.9, "{three} and {two} of the samples");
    // What this comparison is for: a corner off the rule is seen.
    let (off, _) = worst(Some(LeaveOut::Corner));
    assert!(off > 5.0 * near.max(0.2), "{off} DN against {near} DN");
    std::fs::remove_dir_all(&dir).unwrap();
}
