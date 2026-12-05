//! Colour outside the output gamut (specular-subject plan GT3): a soft knee
//! instead of the clip for SDR output, and wider SDR spaces that keep what
//! the sRGB gamut cannot hold.
use std::sync::atomic::AtomicBool;
use strehl_edit::*;

fn baseline() -> DisplayBaseline {
    DisplayBaseline {
        black: 0.0,
        white: 1.0,
        contrast: 0.0,
        exposure_gain: 1.0,
        shoulder: None,
    }
}

fn scene(width: u32, height: u32, f: impl Fn(u32, u32) -> [f32; 3]) -> LinearImage {
    let mut pixels = Vec::with_capacity((width * height * 3) as usize);
    for y in 0..height {
        for x in 0..width {
            pixels.extend(f(x, y));
        }
    }
    LinearImage {
        width,
        height,
        pixels,
        origin: ImageOrigin::SceneLinear,
        baseline: Some(baseline()),
        baked_recipe: None,
    }
}

/// A grey ramp, an in-gamut green and an elytron whose blue runs below zero
/// (distance up to 1.4) with brightness, as the scarab's does.
fn elytron() -> LinearImage {
    scene(400, 300, |x, y| {
        let t = x as f32 / 399.0;
        match y / 100 {
            0 => [t * 0.9; 3],
            1 => [0.12 + 0.2 * t, 0.5, 0.15],
            _ => {
                let g = 0.05 + 0.6 * t;
                [0.35 * g, g, -0.4 * g * t]
            }
        }
    })
}

#[test]
fn the_knee_keeps_in_gamut_colour_and_lands_the_limit_on_the_edge() {
    assert!(GamutKnee::new(1.0).is_identity());
    assert!(GamutKnee::new(f32::NAN).is_identity());
    let knee = GamutKnee::new(1.4);
    assert!(!knee.is_identity());
    // Distances up to the threshold are untouched, bit for bit.
    for v in [[0.5f32, 0.5, 0.5], [0.2, 0.9, 0.3], [0.9, 0.2, 0.2]] {
        assert_eq!(knee.apply(v), v);
    }
    // The limit lands on the edge; the largest channel stays and every
    // distance shrinks by the same ratio (toward the neutral at the largest
    // channel, keeping the hue).
    let at_limit = knee.apply([0.35, 1.0, -0.4]);
    assert_eq!(at_limit[1], 1.0);
    assert!(at_limit[2].abs() < 1e-5, "{at_limit:?}");
    assert!(
        (at_limit[0] - (1.0 - 0.65 / 1.4)).abs() < 1e-5,
        "{at_limit:?}"
    );
    let hue = |v| hue_deg(v).unwrap();
    let inside = knee.apply([0.2275, 0.65, -0.26]);
    assert!((hue(inside) - hue([0.2275, 0.65, -0.26])).abs() < 3.0);
    // Monotonic and continuous in distance.
    let mut last = f32::INFINITY;
    for k in 0..=200 {
        let d = 0.7 + k as f32 * 0.005;
        let c = knee.apply([0.3, 1.0, 1.0 - d])[2];
        assert!(c <= last + 1e-6, "{d}: {c} after {last}");
        if d <= KNEE_THRESHOLD {
            assert_eq!(c, 1.0 - d);
        }
        last = c;
    }
}

#[test]
fn the_elytron_keeps_its_gradation_and_its_hue() {
    let image = elytron();
    let recipe = DevelopmentRecipe::default();
    let census = gamut_census(&image, &recipe, OutputColorSpace::Srgb, None, 1).unwrap();
    println!("{census:?}");
    // The elytron alone: its brightest 1 % keeps its hue; the grey blend's
    // does too (both move toward a neutral), but pins blue at zero.
    let alone = gamut_census(
        &image,
        &recipe,
        OutputColorSpace::Srgb,
        Some([0, 200, 400, 300]),
        1,
    )
    .unwrap();
    println!("{alone:?}");
    assert!(
        alone.hue_knee_deg < 3.0 && alone.hue_knee_deg > 0.0,
        "{alone:?}"
    );
    assert!(
        alone.clipped_map > 0.3 && alone.clipped_knee < 0.01,
        "{alone:?}"
    );
    assert!(census.limit > 1.2 && census.limit < 1.5, "{census:?}");
    assert!(census.outside > 0.2 && census.knee >= census.outside);
    assert!(census.clipped_knee < census.clipped_map / 5.0, "{census:?}");
    assert!(census.hue_knee_deg < 3.0, "{census:?}");
    // The view: the elytron's blue now varies along the row instead of
    // sitting at zero.
    let view = image.render_sdr16(&recipe).unwrap();
    let w = image.width as usize;
    let blue: Vec<u16> = (0..w).map(|x| view[(250 * w + x) * 3 + 2]).collect();
    let zero = blue.iter().filter(|b| **b == 0).count();
    assert!(zero < w / 10, "{zero} of {w} blue samples at zero");
    // The grey and the in-gamut green are the earlier view's.
    let plain = scene(400, 200, |x, y| {
        image.pixels[((y * 400 + x) * 3) as usize..][..3]
            .try_into()
            .unwrap()
    });
    let earlier = plain.render_sdr16(&recipe).unwrap();
    assert_eq!(&view[..earlier.len()], &earlier[..]);
}

#[test]
fn every_sdr_renderer_uses_the_same_knee() {
    let image = elytron();
    let recipe = DevelopmentRecipe::default();
    let whole = image.render_sdr8(&recipe).unwrap();
    let region = DisplayRegionRequest {
        min: [0, 0],
        max: [image.width, image.height],
        stride: 1,
    };
    let viewed = image
        .render_display_region(&recipe, region, &AtomicBool::new(false))
        .unwrap();
    assert_eq!(viewed.rgb, whole);
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("e.png");
    let settings = ExportSettings {
        format: ExportFormat::Png,
        color_space: OutputColorSpace::Srgb,
        hdr: false,
        ..Default::default()
    };
    export_image(&path, &image, &recipe, &settings, &AtomicBool::new(false)).unwrap();
    let file = image::open(&path).unwrap().into_rgb16();
    assert_eq!(file.as_raw(), &image.render_sdr16(&recipe).unwrap());
}

/// The 16-bit samples of an RGB TIFF.
fn read16(path: &std::path::Path) -> Vec<u16> {
    let file = std::io::BufReader::new(std::fs::File::open(path).unwrap());
    let mut decoder = tiff::decoder::Decoder::new(file).unwrap();
    let tiff::decoder::DecodingResult::U16(v) = decoder.read_image().unwrap() else {
        panic!("not 16-bit")
    };
    v
}

#[test]
fn a_wide_gamut_export_holds_colour_srgb_cannot() {
    let image = elytron();
    let recipe = DevelopmentRecipe::default();
    let dir = tempfile::tempdir().unwrap();
    let export = |space, linear: bool, name: &str| {
        let path = dir.path().join(name);
        let settings = ExportSettings {
            format: ExportFormat::Tiff,
            color_space: space,
            hdr: false,
            linear,
            ..Default::default()
        };
        export_image(&path, &image, &recipe, &settings, &AtomicBool::new(false)).unwrap();
        path
    };
    let decode = |v: u16| {
        let v = f32::from(v) / 65535.0;
        if v <= 0.04045 {
            v / 12.92
        } else {
            ((v + 0.055) / 1.055).powf(2.4)
        }
    };
    let srgb = read16(&export(OutputColorSpace::Srgb, false, "s.tiff"));
    let p3 = read16(&export(OutputColorSpace::DisplayP3, false, "p.tiff"));
    let wide = read16(&export(OutputColorSpace::Rec2020, true, "r.tiff"));
    let w = image.width as usize;
    // The brightest elytron sample, in xy chromaticity: P3 and Rec.2020
    // reach further from white than sRGB does.
    let i = (250 * w + w - 1) * 3;
    let to_xyz = |rgb: [f32; 3], m: [[f32; 3]; 3]| -> [f32; 2] {
        let xyz: Vec<f32> = m
            .iter()
            .map(|r| r[0] * rgb[0] + r[1] * rgb[1] + r[2] * rgb[2])
            .collect();
        let s = xyz[0] + xyz[1] + xyz[2];
        [xyz[0] / s, xyz[1] / s]
    };
    const SRGB: [[f32; 3]; 3] = [
        [0.4124, 0.3576, 0.1805],
        [0.2126, 0.7152, 0.0722],
        [0.0193, 0.1192, 0.9505],
    ];
    const P3: [[f32; 3]; 3] = [
        [0.4866, 0.2657, 0.1982],
        [0.2290, 0.6917, 0.0793],
        [0.0000, 0.0451, 1.0439],
    ];
    const BT2020: [[f32; 3]; 3] = [
        [0.6370, 0.1446, 0.1689],
        [0.2627, 0.6780, 0.0593],
        [0.0000, 0.0281, 1.0610],
    ];
    let px = |v: &[u16], f: &dyn Fn(u16) -> f32| [f(v[i]), f(v[i + 1]), f(v[i + 2])];
    let white = [0.3127f32, 0.3290];
    let reach = |xy: [f32; 2]| (xy[0] - white[0]).hypot(xy[1] - white[1]);
    let s = reach(to_xyz(px(&srgb, &decode), SRGB));
    let p = reach(to_xyz(px(&p3, &decode), P3));
    let r = reach(to_xyz(px(&wide, &|v| f32::from(v) / 65535.0), BT2020));
    println!("reach sRGB {s:.4} P3 {p:.4} Rec.2020 linear {r:.4}");
    assert!(p > s * 1.05, "P3 {p} vs sRGB {s}");
    assert!(r > p, "Rec.2020 {r} vs P3 {p}");
    // The grey ramp is the same light in every file.
    for x in [40usize, 200, 360] {
        let j = (50 * w + x) * 3;
        let a = decode(srgb[j]);
        let b = decode(p3[j]);
        let c = f32::from(wide[j]) / 65535.0;
        assert!((a - b).abs() < 2e-4 && (a - c).abs() < 2e-4, "{a} {b} {c}");
    }
}

#[test]
fn linear_transfer_is_tiff_and_sdr_only_and_says_so() {
    for (format, hdr) in [
        (ExportFormat::Png, false),
        (ExportFormat::Jpeg, false),
        (ExportFormat::Avif, true),
    ] {
        let settings = ExportSettings {
            format,
            hdr,
            linear: true,
            ..Default::default()
        };
        assert!(settings.validate().is_err(), "{format:?}");
    }
    let plain = serde_json::to_string(&ExportSettings::default()).unwrap();
    assert!(!plain.contains("linear"), "{plain}");
    let image = elytron();
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("l.tiff");
    let settings = ExportSettings {
        format: ExportFormat::Tiff,
        color_space: OutputColorSpace::Rec2020,
        hdr: false,
        linear: true,
        ..Default::default()
    };
    export_image(
        &path,
        &image,
        &DevelopmentRecipe::default(),
        &settings,
        &AtomicBool::new(false),
    )
    .unwrap();
    let bytes = std::fs::read(&path).unwrap();
    let has = |needle: &[u8]| bytes.windows(needle.len()).any(|w| w == needle);
    assert!(has(b"Rec.2020 primaries, D65, linear transfer"));
    assert!(has(b"Strehl linear Rec.2020"));
}

#[test]
fn a_preview_draws_with_the_photograph_s_knee() {
    // A preview averages samples, which narrows its distances; it must still
    // take the full photograph's limit, or its overview and the full-size
    // tiles drawn over it would disagree.
    let image = elytron();
    let full = GamutKnee::for_picture(&image, OutputColorSpace::Srgb);
    let preview = image.preview(97);
    assert_eq!(
        GamutKnee::for_picture(&preview, OutputColorSpace::Srgb),
        full
    );
    assert_eq!(preview.srgb_knee(), full);
}
