//! A rule in the fold on the card ([`GpuFold::add_rule`]) against what it must
//! give, worked out on the processor: the same merge without its last clamp,
//! clamped here to the least and the greatest of the planes that the rule
//! admits. Needs a Vulkan GPU with f64, so it is ignored by default:
//! `cargo test -p strehl-gpu --test rule -- --ignored`.
use strehl_core::evidence_slots::ContrastFloor;
use strehl_core::pyramid::{
    BandMerge, Hull, MergeConfig, OneExposure, OneExposureForm, RelativeEvidence,
};
use strehl_gpu::rule::{MOST_WORK, Rule};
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
    /// The join of a long and a short exposure.
    join: Option<OneExposureForm>,
    /// A shorter exposure's noise in a patch of each plane.
    short: bool,
}

impl Fold {
    fn config(self) -> MergeConfig {
        MergeConfig {
            bands: 5,
            hull: self.hull,
            relative_evidence: self.haze.then(|| RelativeEvidence {
                contrast: Some(ContrastFloor::new(0.002, 0.006)),
                ..RelativeEvidence::reviewed()
            }),
            one_exposure: self.join.map(|form| OneExposure {
                dark: DARK,
                gain: GAIN,
                form,
            }),
            ..Default::default()
        }
    }
}

const DARK: f32 = 7.0;
const GAIN: f32 = 0.3;

/// The noise of plane `f`. A shorter exposure's stands in a patch that moves with the
/// plane, where `how` asks for one.
fn variance(how: Fold, data: &[Vec<f32>], f: usize) -> Vec<f32> {
    let luma = data[1].iter().zip(&data[2]).map(|(a, b)| 0.5 * (a + b));
    let short = |i: usize| {
        let (x, y) = (i % W, i / W);
        how.short && (60..200).contains(&x) && (20 + 8 * f..90 + 8 * f).contains(&y)
    };
    let one = |(i, l): (usize, f32)| (GAIN * l + DARK) * if short(i) { 40.0 } else { 1.0 };
    luma.enumerate().map(one).collect()
}

/// The finished planes, and what the rule says it did. `shown` is the number under
/// which the rule is shown plane `f`.
fn fold(
    how: Fold,
    rule: Option<(&Rule, &[Handed])>,
    shown: impl Fn(usize) -> usize,
) -> (Vec<Vec<f32>>, Option<Did>) {
    let cfg = how.config();
    let new = || BandMerge::new(W, H, how.sites, cfg);
    let mut counter = [new(), new()];
    let mut gpu = new_fold(&counter[0]).expect("GPU fold");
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
        let var = variance(how, &data, f);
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

/// A fold on the card, whose own clock times what a rule does in it.
fn new_fold(merge: &BandMerge) -> Result<GpuFold, String> {
    strehl_gpu::time_rules();
    GpuFold::new(merge)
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
        join: None,
        short: false,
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

/// With the join of exposures (`STREHL_PYRAMID_ONE_EXPOSURE`), `on` and `untied`, a rule
/// does what it does without: the join weighs the planes, and `bounds` moves the last
/// clamp of what came of that. Each form is seen to weigh in another way than the last.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn bounds_beside_the_join_of_exposures() {
    let rule = Rule::read(NEAR, &["near".into()]).unwrap();
    let every = Rule::read("fn bounds(h: Here) -> vec2f { return vec2f(1.0); }", &[]).unwrap();
    let whole = [array(ALL, lead)];
    for how in [EVERY[0], EVERY[3], EVERY[5]] {
        // The same noise without a join, or a fold that forgot the join would pass.
        let how = Fold { short: true, ..how };
        let mut before = fold(how, None, number).0;
        for form in [OneExposureForm::On, OneExposureForm::Untied] {
            let how = Fold {
                join: Some(form),
                ..how
            };
            let what = format!("{}, {form:?}", what(how));
            let plain = fold(how, None, number).0;
            assert!(
                bits(&plain) != bits(&before),
                "{what}: the join did nothing"
            );
            let (ruled, _) = fold(how, Some((&every, &[])), number);
            assert!(
                bits(&plain) == bits(&ruled),
                "{what}: a rule for every plane"
            );
            let open = Fold {
                hull: Hull::Unclamped,
                ..how
            };
            let near =
                |f: usize, x: usize, y: usize| [(number(f) as f32 - lead(x, y)).abs() <= 2.0, true];
            let (got, did) = fold(how, Some((&rule, &whole)), number);
            let (want, counted) = by_hand(&fold(open, None, number).0, near);
            assert!(bits(&got) == bits(&want), "{what}");
            assert_eq!(did, Some(counted));
            assert!(counted.changed > counted.of / 100, "{counted:?}");
            before = plain;
        }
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
        let mut gpu = new_fold(&merge).expect("GPU fold");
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

/// A rule that is slow on its trial is refused before any plane is in; one whose pieces are
/// slow later is stopped after three of them, and nothing comes of its fold. The card is
/// not made slow for this: the limits are taken down to nothing, so that the lightest rule
/// there is comes under them.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn a_rule_that_holds_the_card_is_stopped() {
    let how = EVERY[1];
    {
        let text = "fn bounds(h: Here) -> vec2f { return vec2f(1.0); }";
        let rule = Rule::read(text, &[]).unwrap();
        let why = "holds the card too long";
        for limits in [(0.0, 9.0), (9.0, 0.0)] {
            let mut gpu = new_fold(&BandMerge::new(W, H, how.sites, how.config())).unwrap();
            gpu.limit_a_rule(limits.0, limits.1);
            let said = gpu.add_rule(&rule, &[], upright(how.sites)).unwrap_err();
            assert!(said.contains(why) && said.contains("trial"), "{said}");
            // Nothing of it is left: the fold is one without a rule.
            assert_eq!(gpu.rule_did(), Ok(None));
            gpu.limit_a_rule(9.0, 9.0);
            assert_eq!(gpu.add_rule(&rule, &[], upright(how.sites)), Ok(()));
        }
        let data = frame(how.sites, 0);
        let refs: Vec<&[f32]> = data.iter().map(Vec::as_slice).collect();
        let var = variance(how, &data, 0);
        for (slow, stops) in [(f64::INFINITY, false), (0.0, true)] {
            let mut merge = BandMerge::new(W, H, how.sites, how.config());
            let mut gpu = new_fold(&merge).expect("GPU fold");
            gpu.add_rule(&rule, &[], upright(how.sites)).unwrap();
            gpu.limit_a_rule(slow, 9.0);
            gpu.show_plane(40).unwrap();
            gpu.add_frame(&mut merge, &refs, &var, Some(&[0.41, 0.093, 0.021]));
            let next = gpu.show_plane(42);
            assert_eq!(next.is_err(), stops, "{text}");
            if stops {
                assert!(next.unwrap_err().contains(why));
                assert!(gpu.rule_did().unwrap_err().contains(why));
                let plan = merge.finish_plan();
                assert!(gpu.finish_planes(&plan).unwrap_err().contains(why));
            }
        }
    }
}

/// What a step of each kind takes on the card, for the numbers in `Hold`: printed, not
/// judged, for other programs share the card. On a small grid, 256 x 256 of twelve sites,
/// from a sixteenth of the most work upwards, and no further once a plane takes 0.02 s:
/// the count must hold for the time, so what is dear for its count is seen while it is
/// small.
#[test]
#[ignore = "needs a Vulkan GPU with f64; prints a ratio"]
fn what_a_step_costs() {
    let (w, h, sites) = (256usize, 256usize, 12usize);
    let numbers = |n: usize| {
        (0..n)
            .map(|i| format!("{i}.5"))
            .collect::<Vec<_>>()
            .join(", ")
    };
    let table = format!("const T = array<f32, 64>({});\n", numbers(64));
    let far = "a += field(ONE, Here(0.0, a * 7919.0 % 512.0, a * 104729.0 % 512.0, 0.0));";
    let kinds = [
        ("products and sums", "", "", "a = a * 1.0001 + 0.5;"),
        ("powers", "", "", "a = pow(a, 1.01);"),
        ("divisions", "", "", "a = 1.0 / (a + 0.7);"),
        ("reads far apart", "", "", far),
        (
            "a table of 64",
            &table,
            "",
            "a = T[i32(a * 977.0) & 63] / 64.0;",
        ),
        (
            "a variable of 32",
            "",
            "var v: array<f32, 32>;",
            "v[i32(a * 977.0) & 31] = a; a += v[i32(a * 331.0) & 31];",
        ),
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
    let up: Vec<Upright> = (0..sites)
        .map(|_| Upright {
            x: [0.0, 2.0, 0.0],
            y: [0.0, 0.0, 2.0],
        })
        .collect();
    // No two pixels go on to the same place: else every read is a near one.
    let values: Vec<f32> = (0..4 * (w * h) as u32)
        .map(|i| (i.wrapping_mul(2_654_435_761) >> 8) as f32 / 16_777_216.0)
        .collect();
    let mut nothing = 0.0;
    for (name, before, first, line) in kinds {
        let read = |n: usize| {
            let steps = format!("{line}\n").repeat(n);
            let head = "fn bounds(h: Here) -> vec2f {\nvar a = field(ONE, h);\n";
            let text = format!("{before}{head}{first}\n{steps}return vec2f(a);\n}}");
            Rule::read(&text, &["one".into()])
        };
        let [none, one] = [0, 1].map(|n| read(n).unwrap().work);
        for share in [0, 16, 8, 4, 2, 1] {
            let n = match share {
                0 => 0,
                _ => ((MOST_WORK / share - none) / (one - none)) as usize,
            };
            let rule = read(n).unwrap();
            let one = Handed {
                place: [0, 0, 2 * w as u32, 2 * h as u32],
                values: values.clone(),
            };
            let mut merge = BandMerge::new(w, h, sites, MergeConfig::default());
            let mut gpu = new_fold(&merge).expect("GPU fold");
            gpu.add_rule(&rule, &[one], up.clone()).expect("the rule");
            // The least of many: another program's work on the card only adds.
            let mut took = f64::INFINITY;
            for f in 0..40 {
                gpu.show_plane(f).expect("a quick rule");
                gpu.add_frame(&mut merge, &refs, &var, Some(&[0.41]));
                took = took.min(gpu.rule_seconds());
            }
            if share == 0 {
                nothing = took;
                continue;
            }
            let samples = (w * h * sites) as f64;
            let rate = (took - nothing).max(0.0) / samples / rule.work as f64;
            println!(
                "{name:<18} {n:>5} lines {:>5} steps: {:>6.2} ms a plane, {rate:.1e} s a step",
                rule.work,
                took * 1e3
            );
            if took > 0.02 {
                println!("{name:<18} no further");
                break;
            }
        }
    }
}

/// Not a test: the other program of the tests on a busy card, in a process of its own. It
/// holds the card for some [`OTHERS`] seconds at a time until its caller ends it, or for
/// two minutes. Without [`USES_THE_CARD`] it does nothing.
#[test]
#[ignore = "the other program of the busy card's tests"]
fn another_program_on_the_card() {
    if std::env::var_os(USES_THE_CARD).is_none() {
        return;
    }
    let mut asked = wgpu::InstanceDescriptor::new_without_display_handle();
    asked.backends = wgpu::Backends::VULKAN;
    let adapter = pollster::block_on(wgpu::Instance::new(asked).request_adapter(
        &wgpu::RequestAdapterOptions {
            power_preference: wgpu::PowerPreference::HighPerformance,
            ..Default::default()
        },
    ))
    .expect("the card");
    let (device, queue) = pollster::block_on(adapter.request_device(&Default::default())).unwrap();
    let text = "override STEPS: u32;
        @group(0) @binding(0) var<storage, read_write> v: array<f32, 65536>;
        @compute @workgroup_size(256) fn go(@builtin(global_invocation_id) id: vec3u) {
            var a = v[id.x];
            for (var i = 0u; i < STEPS; i++) { a = sin(a) + 0.5; }
            v[id.x] = a;
        }";
    let module = device.create_shader_module(wgpu::ShaderModuleDescriptor {
        label: None,
        source: wgpu::ShaderSource::Wgsl(text.into()),
    });
    let buffer = device.create_buffer(&wgpu::BufferDescriptor {
        label: None,
        size: 4 * 65536,
        usage: wgpu::BufferUsages::STORAGE,
        mapped_at_creation: false,
    });
    // Sends one dispatch of so many steps: what is cut into several, the card shares out.
    let of = |steps: f64| {
        let go = device.create_compute_pipeline(&wgpu::ComputePipelineDescriptor {
            label: None,
            layout: None,
            module: &module,
            entry_point: None,
            compilation_options: wgpu::PipelineCompilationOptions {
                constants: &[("STEPS", steps)],
                ..Default::default()
            },
            cache: None,
        });
        let bind = device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: None,
            layout: &go.get_bind_group_layout(0),
            entries: &[wgpu::BindGroupEntry {
                binding: 0,
                resource: buffer.as_entire_binding(),
            }],
        });
        let (device, queue) = (&device, &queue);
        move || {
            let mut encoder = device.create_command_encoder(&Default::default());
            {
                let mut pass = encoder.begin_compute_pass(&Default::default());
                pass.set_pipeline(&go);
                pass.set_bind_group(0, &bind, &[]);
                pass.dispatch_workgroups(256, 1, 1);
            }
            queue.submit([encoder.finish()])
        }
    };
    let wait = |index| {
        let asked = wgpu::PollType::Wait {
            submission_index: Some(index),
            timeout: None,
        };
        device.poll(asked).expect("the card");
    };
    let began = std::time::Instant::now();
    // Twice as long each time, to a quarter of what is wanted at most, and then once more.
    let mut steps = 1e5;
    loop {
        let send = of(steps);
        wait(send());
        let one = std::time::Instant::now();
        wait(send());
        let took = one.elapsed().as_secs_f64();
        if took > OTHERS / 4.0 {
            steps = (steps * OTHERS / took).floor();
            break;
        }
        steps *= 2.0;
    }
    let send = of(steps);
    // Always one more behind the one at work.
    let mut last = send();
    println!("the card is in use");
    while began.elapsed().as_secs() < 120 {
        let next = send();
        wait(last);
        last = next;
    }
    wait(last);
}

const USES_THE_CARD: &str = "A_TEST_USES_THE_CARD";
/// Seconds of each piece of the other program's.
const OTHERS: f64 = 0.4;

/// The other program at work, ended with this.
struct Busy {
    program: std::process::Child,
    /// Held open: a program that writes to nobody ends.
    _said: std::io::BufReader<std::process::ChildStdout>,
}

impl Busy {
    fn new() -> Self {
        use std::io::BufRead;
        let mut program = std::process::Command::new(std::env::current_exe().unwrap())
            .args([
                "another_program_on_the_card",
                "--exact",
                "--ignored",
                "--nocapture",
            ])
            .env(USES_THE_CARD, "1")
            .stdout(std::process::Stdio::piped())
            .spawn()
            .unwrap();
        let mut said = std::io::BufReader::new(program.stdout.take().unwrap());
        let mut line = String::new();
        while !line.contains("in use") {
            line.clear();
            let read = said.read_line(&mut line).unwrap();
            assert!(read > 0, "the other program ended");
        }
        Self {
            program,
            _said: said,
        }
    }
}

impl Drop for Busy {
    fn drop(&mut self) {
        let _ = self.program.kill();
        let _ = self.program.wait();
    }
}

/// A fold of four sites of 1024 x 1024, so that a dear text takes longer than the way to
/// the card and back, by `rule`; it is given `planes` planes. The seconds of its trial, and
/// for each plane those that the rule is said to take and those that went by.
fn seconds_a_plane(rule: &Rule, planes: usize) -> Result<(f64, Vec<(f64, f64)>), String> {
    let n = 1024;
    let mut merge = BandMerge::new(n, n, 4, MergeConfig::default());
    let mut gpu = new_fold(&merge).expect("GPU fold");
    gpu.add_rule(rule, &[], upright(4))?;
    assert!(gpu.rule_by_the_cards_clock());
    let plane: Vec<f32> = (0..n * n).map(|i| (i * 7919 % 1021) as f32).collect();
    let refs = vec![&plane[..]; 4];
    let var = vec![9.0f32; n * n];
    let one = |f| {
        gpu.show_plane(f)?;
        let began = std::time::Instant::now();
        gpu.add_frame(&mut merge, &refs, &var, Some(&[0.41]));
        let took = (gpu.rule_seconds(), began.elapsed().as_secs_f64());
        gpu.show_plane(f)?;
        Ok(took)
    };
    let all: Result<Vec<_>, String> = (0..planes).map(one).collect();
    Ok((gpu.rule_seconds_a_plane(), all?))
}

/// `bounds` with `n` steps through its own memory in a row, in `around` where it says `STEPS`.
fn dear(n: usize, around: &str) -> Rule {
    let steps =
        "v[i32(a * 977.0) & 31] = a; a = fract(a * 1.7 + v[i32(a * 331.0) & 31]);\n".repeat(n);
    let text = format!(
        "fn bounds(h: Here) -> vec2f {{\nvar a = h.x; var v: array<f32, 32>;\n{}\nreturn vec2f(a);\n}}",
        around.replace("STEPS", &steps)
    );
    Rule::read(&text, &[]).unwrap()
}

/// Another program holds the card for 0.4 s at a time. A rule that is done in an instant is
/// not stopped for that; and one that takes its time is told by its own time, not by less.
#[test]
#[ignore = "needs a Vulkan GPU with f64; keeps the card busy for half a minute"]
fn a_busy_card_neither_stops_a_good_rule_nor_hides_a_dear_one() {
    let least = |all: &[(f64, f64)]| all.iter().map(|s| s.0).fold(f64::INFINITY, f64::min);
    let dear = dear(60, "STEPS");
    let alone = least(&seconds_a_plane(&dear, 12).unwrap().1);
    let busy = Busy::new();
    let good = Rule::read("fn bounds(h: Here) -> vec2f { return vec2f(1.0); }", &[]).unwrap();
    let said = seconds_a_plane(&good, 2);
    println!("a good rule on a busy card: {said:.3?}");
    let said = said.expect("a good rule").1;
    assert!(
        said.iter().all(|s| s.1 > OTHERS),
        "the card was not busy, so nothing was tried"
    );
    let all = seconds_a_plane(&dear, 2).expect("a quick rule still").1;
    println!("a dear one, alone {alone:.4} s: {all:.4?}");
    drop(busy);
    assert!(all.iter().all(|s| s.1 > OTHERS), "the card was not busy");
    assert!(least(&all) > 0.8 * alone && least(&all) < 3.0 * alone);
}

/// A text that is dear only from a plane on, or only at a place, that the trial does not
/// come to: its trial finds it as dear as the text that is dear everywhere.
#[test]
#[ignore = "needs a Vulkan GPU with f64"]
fn the_trial_meets_what_is_dear_on_some_planes_only() {
    let trial = |rule: &Rule| {
        let one = |_| seconds_a_plane(rule, 0).unwrap().0;
        (0..5).map(one).fold(f64::INFINITY, f64::min)
    };
    let everywhere = trial(&dear(60, "STEPS"));
    let nothing = trial(&dear(0, "STEPS"));
    println!("everywhere {everywhere:.4} s a plane, nowhere {nothing:.4}");
    assert!(everywhere > 1.5 * nothing);
    for around in [
        "if h.plane > 100.0 { STEPS }",
        "if h.y == 401.0 && h.plane > 3.0 { STEPS }",
        "if h.plane < 90.0 { return vec2f(1.0); }\nSTEPS",
        "switch i32(h.plane) { case 41, 42: { STEPS } case 7: { a = 3.0; } default: { a = 2.0; } }",
    ] {
        let here = trial(&dear(60, around));
        println!("{here:.4} s a plane: {around}");
        assert!(here - nothing > 0.6 * (everywhere - nothing), "{around}");
    }
}
