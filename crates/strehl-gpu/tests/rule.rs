//! A rule in the fold on the card ([`GpuFold::add_rule`]) against what it must
//! give, worked out on the processor: the same merge without its last clamp,
//! clamped here to the least and the greatest of the planes that the rule
//! admits. Needs a Vulkan GPU with f64, so it is ignored by default:
//! `cargo test -p strehl-gpu --test rule -- --ignored`.
use strehl_core::evidence_slots::ContrastFloor;
use strehl_core::pyramid::{BandMerge, Hull, MergeConfig, RelativeEvidence};
use strehl_gpu::rule::Rule;
use strehl_gpu::{Did, GpuFold, Handed, Upright};

const W: usize = 257;
const H: usize = 190;
const PLANES: usize = 9;
/// The design's own example, a little narrower.
const NEAR: &str = "fn bounds(h: Here) -> vec2f {
    let off = abs(h.plane - field(NEAR, h));
    return vec2f(step(off, 2.0), 1.0);
}";

/// Whole numbers whose sharp stretch moves with the plane, dark holes among them.
fn frame(sites: usize, f: usize) -> Vec<Vec<f32>> {
    let draw = |i: usize, c: usize| ((i * 7919 + c * 104_729 + f * 31_337) % 1_021) as f32;
    let one = |c: usize| {
        let at = |i: usize| {
            let sharp = ((i % W) * PLANES / W).abs_diff(f) < 2;
            let light = 900.0 + 300.0 * ((i / W) as f32 / 23.0).sin() + 40.0 * f as f32;
            let grain = draw(i, c) - 510.0;
            (light + grain * if sharp { 1.2 } else { 0.05 })
                .round()
                .max(0.0)
        };
        (0..W * H).map(at).collect()
    };
    (0..sites).map(one).collect()
}

/// The numbers of the planes in their stack: neither from 0 nor without gaps.
fn number(f: usize) -> usize {
    40 + 2 * f
}

/// Plane `c`'s samples in the upright picture, a quarter turned as a camera on its
/// side is: sites of 2 x 2 pixels, the grid's corner at (64, 128) of 400 x 300 sites.
fn upright(sites: usize) -> Vec<Upright> {
    let one = |c: usize| {
        let (dx, dy) = ((c % 2) as f32, (c / 2 % 2) as f32);
        Upright {
            x: [2.0 * 128.0 + dy, 0.0, 2.0],
            y: [799.0 - 2.0 * 64.0 - dx, -2.0, 0.0],
        }
    };
    (0..sites).map(one).collect()
}

/// The leading plane's number at pixel (x, y) of the upright picture.
fn lead(x: usize, y: usize) -> f32 {
    number((x * 31 + y * 17) / 97 % PLANES) as f32
}

fn array(place: [u32; 4], value: impl Fn(usize, usize) -> f32) -> Handed {
    let [x0, y0, w, h] = place.map(|v| v as usize);
    let rows = (y0..y0 + h).flat_map(|y| (x0..x0 + w).map(move |x| (x, y)));
    Handed {
        place,
        values: rows.map(|(x, y)| value(x, y)).collect(),
    }
}

/// All that the grid covers, upright: 380 x 514 pixels.
const ALL: [u32; 4] = [256, 158, 380, 514];

/// How the planes are laid together: in one, as two half-stacks, or in three pieces
/// of which the later ones are added to the first.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Parts {
    One,
    Halves,
    Pieces,
}

#[derive(Clone, Copy)]
struct Fold {
    sites: usize,
    haze: bool,
    parts: Parts,
    hull: Hull,
}

/// The finished planes, and what the rule says it did. `shown` is the number under
/// which the rule is shown plane `f`.
fn fold(
    how: Fold,
    rule: Option<(&Rule, &[Handed])>,
    shown: impl Fn(usize) -> usize,
) -> (Vec<Vec<f32>>, Option<Did>) {
    let cfg = MergeConfig {
        bands: 5,
        hull: how.hull,
        relative_evidence: how.haze.then(|| RelativeEvidence {
            contrast: Some(ContrastFloor::new(0.002, 0.006)),
            ..RelativeEvidence::reviewed()
        }),
        ..Default::default()
    };
    let new = || BandMerge::new(W, H, how.sites, cfg);
    let mut counter = [new(), new()];
    let mut gpu = GpuFold::new(&counter[0]).expect("GPU fold");
    if how.parts != Parts::One {
        gpu.add_second_accumulator().expect("another accumulator");
    }
    if let Some((rule, arrays)) = rule {
        gpu.add_rule(rule, arrays, upright(how.sites))
            .expect("the rule");
    }
    let part = |gpu: &mut GpuFold, at: usize, counter: &BandMerge| {
        let mut m = BandMerge::new_device_finish(W, H, how.sites, cfg, false);
        gpu.select_accumulator(at);
        gpu.finish_chunk_partial(&mut m).expect("read back");
        m.absorb_external_remainder(counter, &gpu.null_levels(), true);
        m
    };
    let piece = PLANES / 3;
    let mut whole: Option<BandMerge> = None;
    for f in 0..PLANES {
        let data = frame(how.sites, f);
        let luma = data[1].iter().zip(&data[2]).map(|(a, b)| 0.5 * (a + b));
        let var: Vec<f32> = luma.map(|l| 0.3 * l + 7.0).collect();
        let refs: Vec<&[f32]> = data.iter().map(Vec::as_slice).collect();
        let at = match how.parts {
            Parts::One => 0,
            Parts::Halves => f % 2,
            Parts::Pieces => usize::from(f >= piece),
        };
        gpu.select_accumulator(at);
        gpu.show_plane(shown(f)).expect("few planes");
        gpu.add_frame(&mut counter[at], &refs, &var, Some(&[0.41, 0.093, 0.021]));
        // As the program ends a piece: the first stays, a later one is added to it.
        if how.parts == Parts::Pieces && (f + 1) % piece == 0 {
            let m = part(&mut gpu, at, &counter[at]);
            counter[at] = new();
            match whole.as_mut() {
                None => whole = Some(m),
                Some(whole) => {
                    whole.absorb_device_finish(&m);
                    gpu.absorb_second_accumulator().expect("one more piece");
                }
            }
        }
    }
    let whole = whole.unwrap_or_else(|| {
        let mut even = part(&mut gpu, 0, &counter[0]);
        if how.parts == Parts::Halves {
            let odd = part(&mut gpu, 1, &counter[1]);
            gpu.share_relative_evidence().expect("one evidence");
            gpu.absorb_second_accumulator().expect("both halves");
            even.absorb_device_finish(&odd);
        }
        even
    });
    gpu.select_accumulator(0);
    let planes = gpu.finish_planes(&whole.finish_plan()).expect("the finish");
    (planes, gpu.rule_did().expect("the counts"))
}

fn bits(v: &[Vec<f32>]) -> Vec<Vec<u32>> {
    let one = |p: &Vec<f32>| p.iter().map(|x| x.to_bits()).collect();
    v.iter().map(one).collect()
}

/// `open`, the merge without a clamp, clamped to the planes that `admits` names for
/// (plane, x, y); and what the card should have counted.
fn by_hand(
    open: &[Vec<f32>],
    admits: impl Fn(usize, usize, usize) -> [bool; 2],
) -> (Vec<Vec<f32>>, Did) {
    let sites = open.len();
    let frames: Vec<_> = (0..PLANES).map(|f| frame(sites, f)).collect();
    let mut did = Did {
        of: (sites * W * H) as u64,
        planes: PLANES as u64,
        ..Default::default()
    };
    let mut out = open.to_vec();
    for (c, (out, up)) in out.iter_mut().zip(upright(sites)).enumerate() {
        for (i, v) in out.iter_mut().enumerate() {
            let (gi, gj) = ((i % W) as f32, (i / W) as f32);
            let x = (up.x[0] + up.x[1] * gi + up.x[2] * gj) as usize;
            let y = (up.y[0] + up.y[1] * gi + up.y[2] * gj) as usize;
            let mut all = [f32::INFINITY, f32::NEG_INFINITY];
            let mut some = all;
            for (f, frame) in frames.iter().enumerate() {
                let (p, may) = (frame[c][i], admits(f, x, y));
                all = [all[0].min(p), all[1].max(p)];
                if may[0] {
                    some[0] = some[0].min(p);
                }
                if may[1] {
                    some[1] = some[1].max(p);
                }
                did.kept_from[0] += u64::from(!may[0]);
                did.kept_from[1] += u64::from(!may[1]);
            }
            for k in 0..2 {
                if some[k].is_infinite() {
                    some[k] = all[k];
                    did.nobody[k] += 1;
                }
            }
            let to = |v: f32, [lo, hi]: [f32; 2]| {
                let v = if v < lo { lo } else { v };
                if v > hi { hi } else { v }
            };
            let today = to(*v, all);
            *v = to(*v, some);
            did.changed += u64::from(v.to_bits() != today.to_bits());
        }
    }
    (out, did)
}

const EVERY: [Fold; 8] = {
    let one = Fold {
        sites: 12,
        haze: false,
        parts: Parts::One,
        hull: Hull::InputRange,
    };
    [
        one,
        Fold { haze: true, ..one },
        Fold {
            parts: Parts::Halves,
            ..one
        },
        Fold {
            haze: true,
            parts: Parts::Halves,
            ..one
        },
        Fold {
            parts: Parts::Pieces,
            ..one
        },
        Fold {
            haze: true,
            parts: Parts::Pieces,
            ..one
        },
        Fold {
            sites: 4,
            haze: true,
            parts: Parts::Halves,
            ..one
        },
        Fold { sites: 4, ..one },
    ]
};

fn what(how: Fold) -> String {
    format!("{} sites, haze {}, {:?}", how.sites, how.haze, how.parts)
}

#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn a_rule_that_admits_every_plane_gives_the_bytes_of_no_rule() {
    let empty = Rule::read("fn bounds(h: Here) -> vec2f { return vec2f(1.0); }", &[]).unwrap();
    for how in EVERY {
        let (plain, none) = fold(how, None, number);
        assert!(none.is_none());
        let (ruled, did) = fold(how, Some((&empty, &[])), number);
        assert!(bits(&plain) == bits(&ruled), "{}", what(how));
        let did = did.expect("a rule");
        assert_eq!(
            (did.kept_from, did.nobody, did.changed),
            ([0; 2], [0; 2], 0)
        );
        assert_eq!(did.planes, PLANES as u64);
        // The comparison sees a rule that differs by one plane of nine.
        let one = "fn bounds(h: Here) -> vec2f { return vec2f(step(h.plane, 55.0), 1.0); }";
        let (other, did) = fold(how, Some((&Rule::read(one, &[]).unwrap(), &[])), number);
        assert!(bits(&plain) != bits(&other), "{}", what(how));
        assert!(did.expect("a rule").changed > 0);
    }
}

#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn bounds_by_an_array_are_the_admitted_planes_own() {
    let rule = Rule::read(NEAR, &["near".into()]).unwrap();
    // The array over all of it, and one over a part, whose edges hold outside.
    let part = [300, 250, 101, 77];
    let held = |x: usize, y: usize| lead(x.clamp(300, 400), y.clamp(250, 326));
    for how in EVERY {
        let open = fold(
            Fold {
                hull: Hull::Unclamped,
                ..how
            },
            None,
            number,
        )
        .0;
        let near = |lead: f32, f: usize| (number(f) as f32 - lead).abs() <= 2.0;
        let whole = [array(ALL, lead)];
        let (got, did) = fold(how, Some((&rule, &whole)), number);
        let (want, counted) = by_hand(&open, |f, x, y| [near(lead(x, y), f), true]);
        assert!(bits(&got) == bits(&want), "{}", what(how));
        assert_eq!(did, Some(counted));
        assert!(counted.changed > counted.of / 100, "{counted:?}");
        let (got, _) = fold(how, Some((&rule, &[array(part, lead)])), number);
        let (want, _) = by_hand(&open, |f, x, y| [near(held(x, y), f), true]);
        assert!(bits(&got) == bits(&want), "{}, a part", what(how));
        // Each of these must be seen: another array, one pixel off, another number.
        let off = |x: usize, y: usize| lead(x + 1, y);
        let (other, _) = fold(how, Some((&rule, &[array(ALL, off)])), number);
        let (want, _) = by_hand(&open, |f, x, y| [near(lead(x, y), f), true]);
        assert!(bits(&other) != bits(&want), "{}, one pixel off", what(how));
        let placebo = |f: usize| (f + 4) % PLANES;
        let (other, did) = fold(how, Some((&rule, &whole)), |f| number(placebo(f)));
        assert!(bits(&other) != bits(&want), "{}, the placebo", what(how));
        let (want, counted) = by_hand(&open, |f, x, y| [near(lead(x, y), placebo(f)), true]);
        assert!(
            bits(&other) == bits(&want),
            "{}, the placebo by hand",
            what(how)
        );
        assert_eq!(did, Some(counted));
    }
}

#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn two_arrays_place_and_both_bounds() {
    let text = "fn bounds(h: Here) -> vec2f {
        if h.x < 300.0 { return vec2f(0.0); }
        let here = field(LOW, h) <= h.plane && h.plane < field(HIGH, h);
        let odd = i32(h.y) % 2 == 1;
        return vec2f(select(0.0, 1.0, here), select(1.0, 0.0 / (h.x - h.x), odd));
    }";
    let rule = Rule::read(text, &["low".into(), "high".into()]).unwrap();
    assert!(rule.reads_plane);
    let low = |x: usize, _: usize| number(x / 40 % 5) as f32;
    let part = [320, 200, 60, 90];
    let high = |x: usize, y: usize| number(4 + (x.clamp(320, 379) + y.clamp(200, 289)) % 5) as f32;
    let how = EVERY[3];
    let open = fold(
        Fold {
            hull: Hull::Unclamped,
            ..how
        },
        None,
        number,
    )
    .0;
    for places in [[ALL, part], [part, ALL]] {
        // The place of an array is told by the array, not by its turn in the list.
        let swap = places[0] == part;
        let (first, second) = match swap {
            false => (array(ALL, low), array(part, high)),
            true => (array(part, high), array(ALL, low)),
        };
        let rule = match swap {
            false => rule.clone(),
            true => Rule::read(text, &["high".into(), "low".into()]).unwrap(),
        };
        let (got, did) = fold(how, Some((&rule, &[first, second])), number);
        let (want, counted) = by_hand(&open, |f, x, y| {
            let n = number(f) as f32;
            // What is no number admits nobody.
            let inside = x >= 300;
            [
                inside && low(x, y) <= n && n < high(x, y),
                inside && y % 2 == 0,
            ]
        });
        assert!(bits(&got) == bits(&want));
        assert_eq!(did, Some(counted));
        assert!(counted.nobody[0] > 0 && counted.nobody[1] > 0);
    }
}

#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn what_does_not_fit_the_fold_is_refused() {
    let rule = Rule::read(NEAR, &["near".into()]).unwrap();
    let with = |cfg: MergeConfig, arrays: &[Handed], sites: usize| {
        let merge = BandMerge::new(W, H, 12, cfg);
        let mut gpu = GpuFold::new(&merge).expect("GPU fold");
        gpu.add_rule(&rule, arrays, upright(sites))
    };
    let clamped = MergeConfig::default();
    let open = MergeConfig {
        hull: Hull::Unclamped,
        ..clamped
    };
    let good = || array(ALL, lead);
    assert_eq!(with(clamped, &[good()], 12), Ok(()));
    assert!(
        with(open, &[good()], 12)
            .unwrap_err()
            .contains("no last clamp")
    );
    assert!(with(clamped, &[good()], 4).is_err());
    assert!(with(clamped, &[], 12).is_err());
    let mut short = good();
    short.values.pop();
    assert!(
        with(clamped, &[short], 12)
            .unwrap_err()
            .contains("not as large")
    );
    let mut wrong = good();
    wrong.values[77] = f32::NAN;
    assert!(
        with(clamped, &[wrong], 12)
            .unwrap_err()
            .contains("no number")
    );
}

/// The card's time a plane with rules at the most work that one may ask for, as a
/// ratio to no rule: printed, not judged, for other programs share the card. On a
/// grid of a real window, 1296 x 1296 of twelve sites.
#[test]
#[ignore = "needs a Vulkan GPU with f64; prints a ratio"]
fn what_the_most_work_costs() {
    let (w, h, sites) = (1296usize, 1296usize, 12usize);
    let steps = |line: &str| {
        // As many as fit under the most.
        let text = |n: usize| {
            let steps = format!("{line}\n").repeat(n);
            format!(
                "fn bounds(h: Here) -> vec2f {{\nvar a = field(ONE, h);\n{steps}return vec2f(a);\n}}"
            )
        };
        let mut n = 4096;
        while n > 0 && Rule::read(&text(n), &["one".into()]).is_err() {
            n = n * 7 / 8;
        }
        (n, Rule::read(&text(n), &["one".into()]).unwrap())
    };
    let near = Rule::read(NEAR, &["near".into()]).unwrap();
    let far = "a += field(ONE, Here(0.0, a * 7919.0 % 2592.0, a * 104729.0 % 2592.0, 0.0));";
    let kinds = [
        ("no rule", None),
        ("the design's example", Some((1, near))),
        ("products and sums", Some(steps("a = a * 1.0001 + 0.5;"))),
        ("powers", Some(steps("a = pow(a, 1.01);"))),
        ("reads far apart", Some(steps(far))),
        ("divisions", Some(steps("a = 1.0 / (a + 0.7);"))),
    ];
    let planes: Vec<Vec<f32>> = (0..sites)
        .map(|c| {
            (0..w * h)
                .map(|i| ((i * 7919 + c * 31) % 1021) as f32)
                .collect()
        })
        .collect();
    let refs: Vec<&[f32]> = planes.iter().map(Vec::as_slice).collect();
    let var = vec![9.0f32; w * h];
    let place = [0, 0, 2 * w as u32, 2 * h as u32];
    let up: Vec<Upright> = (0..sites)
        .map(|_| Upright {
            x: [0.0, 2.0, 0.0],
            y: [0.0, 0.0, 2.0],
        })
        .collect();
    let mut first = 0.0;
    for (name, rule) in kinds {
        let mut merge = BandMerge::new(w, h, sites, MergeConfig::default());
        let mut gpu = GpuFold::new(&merge).expect("GPU fold");
        let (n, work) = rule.as_ref().map_or((0, 0), |(n, r)| (*n, r.work));
        if let Some((_, rule)) = &rule {
            let one = Handed {
                place,
                // No two pixels go on to the same place: else every read is a near one.
                values: (0..4 * (w * h) as u32)
                    .map(|i| (i.wrapping_mul(2_654_435_761) >> 8) as f32 / 16_777_216.0)
                    .collect(),
            };
            gpu.add_rule(rule, &[one], up.clone()).expect("the rule");
        }
        let mut each = Vec::new();
        for f in 0..12 {
            gpu.show_plane(f).expect("few planes");
            gpu.wait_idle();
            let t = std::time::Instant::now();
            gpu.add_frame(&mut merge, &refs, &var, Some(&[0.41]));
            gpu.wait_idle();
            each.push(t.elapsed().as_secs_f64() * 1e3);
        }
        each.sort_by(f64::total_cmp);
        let ms = each[each.len() / 2];
        if rule.is_none() {
            first = ms;
        }
        println!(
            "{name:<22} {n:>5} lines {work:>5} steps: {ms:>8.1} ms a plane, {:.2} of no rule",
            ms / first
        );
        if let Some(report) = gpu.profile_report() {
            println!("{report}");
        }
    }
}
