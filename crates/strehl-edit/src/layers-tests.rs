//! What a layer draws, against the same laid by hand on the pixels.
use super::*;
use crate::*;
use std::sync::atomic::AtomicBool;

const SIZE: [u32; 2] = [600, 300]; // more than two tiles across, and not whole ones

fn picture() -> LinearImage {
    let [w, h] = SIZE;
    let at = |i: u32| {
        let (x, y) = ((i % w) as f32, (i / w) as f32);
        [0.02 + x / 900.0, 0.03 + y / 700.0, 0.05 + (x + y) / 2000.0]
    };
    LinearImage {
        width: w,
        height: h,
        pixels: (0..w * h).flat_map(at).collect(),
        origin: ImageOrigin::SceneLinear,
        baseline: None,
        baked_recipe: None,
    }
}

/// Light on a round place over two tiles, soft at its rim.
fn light(x: u32, y: u32) -> ([f32; 3], f32) {
    let d = (x as f32 - 256.0).hypot(y as f32 - 120.0);
    let mask = ((60.0 - d) / 20.0).clamp(0.0, 1.0);
    ([0.8, 0.1 + x as f32 / 1000.0, 0.3], mask)
}

pub(crate) fn laid(curve: LayerPlace, strength: f32) -> DevelopmentRecipe {
    let bytes = LayerPixels::encode(SIZE, curve, light).unwrap();
    let mut recipe = DevelopmentRecipe::default();
    recipe.layers.push(Layer {
        id: "3".into(),
        name: "a light".into(),
        sha256: "0".repeat(64),
        curve,
        strength,
        marks: vec!["added".into()],
        owed: Vec::new(),
        pixels: Held::Here(Arc::new(LayerPixels::parse(bytes).unwrap())),
    });
    recipe.numbered()
}

fn without(recipe: &DevelopmentRecipe) -> DevelopmentRecipe {
    let mut recipe = recipe.clone();
    recipe.layers.clear();
    recipe.numbered()
}

fn view(image: &LinearImage, recipe: &DevelopmentRecipe, stride: u32) -> DisplayRegion {
    let request = DisplayRegionRequest {
        min: [0, 0],
        max: [image.width, image.height],
        stride,
    };
    let go = AtomicBool::new(false);
    image
        .render_display_region_mode(recipe, request, &go, true)
        .unwrap()
}

/// The picture with the light laid on its samples, by hand.
fn by_hand(image: &LinearImage, strength: f32) -> LinearImage {
    let mut image = image.clone();
    let w = image.width;
    for (i, p) in image.pixels.as_chunks_mut::<3>().0.iter_mut().enumerate() {
        let (l, m) = light(i as u32 % w, i as u32 / w);
        for c in 0..3 {
            p[c] += (l[c] - p[c]) * m * strength;
        }
    }
    image
}

fn worst(a: &[u8], b: &[u8]) -> u8 {
    assert_eq!(a.len(), b.len());
    a.iter().zip(b).map(|(a, b)| a.abs_diff(*b)).max().unwrap()
}

#[test]
fn a_layer_before_the_curve_is_light_on_the_master() {
    let image = picture();
    let mut recipe = laid(LayerPlace::Before, 0.7);
    recipe.global.exposure = 0.4;
    let hand = by_hand(&image, 0.7);
    for stride in [1, 4] {
        let drawn = view(&image, &recipe, stride);
        let wanted = view(&hand, &without(&recipe), stride);
        assert!(
            worst(&drawn.rgb, &wanted.rgb) <= 1,
            "at a stride of {stride}"
        );
        let far = drawn.rgba_linear.iter().zip(&wanted.rgba_linear);
        assert!(far.map(|(a, b)| (a - b).abs()).fold(0.0, f32::max) < 2e-3);
    }
    // A small copy of the picture shows it at the same place.
    let (small, wanted) = (image.preview(150), hand.preview(150));
    let drawn = small.render_sdr8(&recipe).unwrap();
    assert!(worst(&drawn, &wanted.render_sdr8(&without(&recipe)).unwrap()) <= 1);
}

#[test]
fn a_layer_after_the_curve_is_the_picture_as_shown() {
    let image = picture();
    let mut recipe = laid(LayerPlace::After, 1.0);
    recipe.global.exposure = 1.0;
    let (full, plain) = (view(&image, &recipe, 1), view(&image, &without(&recipe), 1));
    for (i, (got, was)) in full
        .rgb
        .as_chunks::<3>()
        .0
        .iter()
        .zip(plain.rgb.as_chunks::<3>().0.iter())
        .enumerate()
    {
        let (l, m) = light(i as u32 % SIZE[0], i as u32 / SIZE[0]);
        for c in 0..3 {
            let was = f32::from(was[c]);
            let want = was + (l[c] * 255.0 - was) * m;
            assert!((f32::from(got[c]) - want).abs() <= 1.6, "pixel {i}");
        }
    }
    // HDR has no shown value: its light is as without the layer.
    assert_eq!(full.rgba_linear, plain.rgba_linear);
    let direct = image.render_sdr8(&recipe).unwrap();
    assert!(worst(&direct, &full.rgb) <= 1);
    let (w, h, region) = image
        .render_region_sdr8(&recipe, [0.0; 2], [1.0; 2], 4000)
        .unwrap();
    assert_eq!([w, h], SIZE);
    assert!(worst(&region, &full.rgb) <= 1);
}

#[test]
fn outside_its_mask_no_byte_changes_and_none_at_strength_0() {
    let image = picture();
    for curve in [LayerPlace::Before, LayerPlace::After] {
        for (strength, stride) in [(1.0, 1), (1.0, 2), (0.0, 1)] {
            let recipe = laid(curve, strength);
            let drawn = view(&image, &recipe, stride);
            let plain = view(&image, &without(&recipe), stride);
            let mut changed = 0;
            for (i, (a, b)) in drawn
                .rgb
                .as_chunks::<3>()
                .0
                .iter()
                .zip(plain.rgb.as_chunks::<3>().0.iter())
                .enumerate()
            {
                let (x, y) = (i as u32 % drawn.size[0], i as u32 / drawn.size[0]);
                let near = |x, y| light(x * stride, y * stride).1 > 0.0;
                let near = near(x, y) || near(x + 1, y + 1) || near(x + 1, y) || near(x, y + 1);
                assert!(near || a == b, "{curve:?} at {x}, {y}");
                changed += usize::from(a != b);
            }
            assert_eq!(changed > 0, strength > 0.0);
        }
    }
}

/// The ground renders black whatever is laid on it before the curve.
#[test]
fn the_black_key_sees_a_layer_as_it_sees_a_heal() {
    let mut image = picture();
    for p in image.pixels.as_chunks_mut::<3>().0.iter_mut() {
        p.fill(0.002);
    }
    let bytes = LayerPixels::encode(SIZE, LayerPlace::Before, |x, y| ([0.003; 3], light(x, y).1));
    let mut recipe = laid(LayerPlace::Before, 1.0);
    recipe.layers[0].pixels = Held::Here(Arc::new(LayerPixels::parse(bytes.unwrap()).unwrap()));
    recipe.backdrop = Some(Backdrop {
        enabled: true,
        threshold: 0.01,
        softness: 0.0,
        key: BackdropKey::Dark,
        pedestal: 0.0,
    });
    assert!(
        view(&image, &without(&recipe), 1)
            .rgb
            .iter()
            .all(|v| *v == 0)
    );
    assert!(view(&image, &recipe, 1).rgb.iter().all(|v| *v == 0));
}

/// A bright layer on a ground that the black key makes black: the key measures the light round
/// each pixel, so the layer opened it for the ground beside itself, whose own light came out
/// (17 pixels wide on a photograph of 9504). What is not the layer's own is as without it.
#[test]
fn a_layer_does_not_open_the_black_key_beside_itself() {
    let mut image = picture();
    for (i, p) in image.pixels.as_chunks_mut::<3>().0.iter_mut().enumerate() {
        // Under the threshold, and more than black: it shows where the key lets it through.
        p.fill(if i % 7 == 0 { 0.004 } else { 0.002 });
    }
    let on = |x: u32, y: u32| (250..320).contains(&x) && (100..160).contains(&y);
    let bytes = LayerPixels::encode(SIZE, LayerPlace::Before, |x, y| {
        ([0.05, 0.3, 0.6], if on(x, y) { 1.0 } else { 0.0 })
    });
    let mut recipe = laid(LayerPlace::Before, 1.0);
    recipe.layers[0].pixels = Held::Here(Arc::new(LayerPixels::parse(bytes.unwrap()).unwrap()));
    for key in [BackdropKey::Ground, BackdropKey::Dark, BackdropKey::Light] {
        recipe.backdrop = Some(Backdrop {
            enabled: true,
            threshold: if key == BackdropKey::Light {
                0.001
            } else {
                0.01
            },
            softness: 0.5,
            key,
            pedestal: 0.0,
        });
        let plain = without(&recipe);
        let stage = crate::Neighbourhood::new(&image, &recipe);
        let bare = crate::Neighbourhood::new(&image, &plain);
        let all = [0, 0, SIZE[0], SIZE[1]];
        let (lit, was) = (stage.region(all), bare.region(all));
        let mut beside = 0;
        for (i, (a, b)) in lit
            .as_chunks::<3>()
            .0
            .iter()
            .zip(was.as_chunks::<3>().0)
            .enumerate()
        {
            let (x, y) = (i as u32 % SIZE[0], i as u32 / SIZE[0]);
            match on(x, y) {
                true => assert_ne!(a, b, "{key:?} at {x}, {y}"),
                false => beside += usize::from(a != b),
            }
        }
        assert_eq!(
            beside, 0,
            "{key:?}: pixels beside the layer that it changed"
        );
        // A piece is what it is in the whole.
        let part = stage.region([240, 90, 260, 110]);
        for (row, line) in part.as_chunks::<60>().0.iter().enumerate() {
            let at = ((90 + row) * SIZE[0] as usize + 240) * 3;
            assert_eq!(line, &lit[at..at + 60], "{key:?}, row {row}");
        }
        for stride in [1, 2, 4] {
            let (drawn, black) = (view(&image, &recipe, stride), view(&image, &plain, stride));
            let pixels = drawn
                .rgb
                .as_chunks::<3>()
                .0
                .iter()
                .zip(black.rgb.as_chunks::<3>().0);
            for (i, (a, b)) in pixels.enumerate() {
                let (x, y) = (i as u32 % drawn.size[0], i as u32 / drawn.size[0]);
                let far =
                    |v: u32, from: u32, to: u32| v * stride + stride < from || v * stride > to;
                let far = far(x, 250, 320) || far(y, 100, 160);
                assert!(!far || a == b, "{key:?}, 1 of {stride}, at {x}, {y}");
            }
        }
        let kept = |s: &crate::Neighbourhood| s.kept([0, 0], SIZE.map(|n| n as usize));
        for (i, (a, b)) in kept(&stage).into_iter().zip(kept(&bare)).enumerate() {
            let (x, y) = (i as u32 % SIZE[0], i as u32 / SIZE[0]);
            assert!(on(x, y) || a == b, "{key:?}: kept at {x}, {y}");
        }
    }
}

/// The farthest pixel that a key reads counts too. The light key draws the ground smooth from
/// the ground around, so what a dark layer takes from it shows as far as the key reads, and no
/// farther. The box that is mended must hold that last pixel. It is drawn round whole tiles,
/// so the layers here end where a tile does: elsewhere the box is wider than it need be.
#[test]
fn a_layer_is_left_out_of_the_last_pixel_that_a_key_reads() {
    let mut image = picture();
    for (i, p) in image.pixels.as_chunks_mut::<3>().0.iter_mut().enumerate() {
        p.fill([0.3, 0.4, 0.5][i % 7 % 3]);
    }
    let backdrop = Some(Backdrop {
        enabled: true,
        threshold: 0.3,
        softness: 0.5,
        key: BackdropKey::Light,
        pedestal: 0.0,
    });
    let all = [0, 0, SIZE[0], SIZE[1]];
    let mut sides = 0;
    // A tile of the upper row, and the one below it, which the picture cuts short.
    for [x0, y0, x1, y1] in [[256u32, 0, 512, 256], [256, 256, 512, SIZE[1]]] {
        let on = |x: u32, y: u32| (x0..x1).contains(&x) && (y0..y1).contains(&y);
        let bytes = LayerPixels::encode(SIZE, LayerPlace::Before, |x, y| {
            ([0.0; 3], if on(x, y) { 1.0 } else { 0.0 })
        });
        let mut recipe = laid(LayerPlace::Before, 1.0);
        let pixels = LayerPixels::parse(bytes.unwrap()).unwrap();
        recipe.layers[0].pixels = Held::Here(Arc::new(pixels));
        recipe.backdrop = backdrop;
        let plain = without(&recipe);
        // The same light in the photograph itself: what the key makes of it unmended.
        let mut burnt = image.clone();
        for (i, p) in burnt.pixels.as_chunks_mut::<3>().0.iter_mut().enumerate() {
            if on(i as u32 % SIZE[0], i as u32 / SIZE[0]) {
                p.fill(0.0);
            }
        }
        let stage = crate::Neighbourhood::new(&image, &recipe);
        let mended = stage.region(all);
        let was = crate::Neighbourhood::new(&image, &plain).region(all);
        let open = crate::Neighbourhood::new(&burnt, &plain).region(all);
        let differ = |a: &[f32], b: &[f32], x: u32, y: u32| {
            let at = ((y * SIZE[0] + x) * 3) as usize;
            a[at..at + 3] != b[at..at + 3]
        };
        let (halo, mid) = (stage.halo(), [(x0 + x1) / 2, (y0 + y1) / 2]);
        // The last pixel that is read on each side, and the next one.
        for (side, last, next) in [
            ("left", [x0 - halo, mid[1]], [x0 - halo - 1, mid[1]]),
            ("right", [x1 - 1 + halo, mid[1]], [x1 + halo, mid[1]]),
            (
                "above",
                [mid[0], y0.wrapping_sub(halo)],
                [mid[0], y0.wrapping_sub(halo + 1)],
            ),
            ("below", [mid[0], y1 - 1 + halo], [mid[0], y1 + halo]),
        ] {
            if last[1] >= SIZE[1] {
                continue; // the picture ends there
            }
            sides += 1;
            assert!(differ(&open, &was, last[0], last[1]), "{side}: it is read");
            assert!(!differ(&open, &was, next[0], next[1]), "{side}: no farther");
            assert!(!differ(&mended, &was, last[0], last[1]), "{side}: mended");
        }
        for (x, y) in (0..SIZE[1]).flat_map(|y| (0..SIZE[0]).map(move |x| (x, y))) {
            assert!(on(x, y) || !differ(&mended, &was, x, y), "at {x}, {y}");
        }
    }
    assert_eq!(sides, 6, "left and right twice, above and below once");
}

#[test]
fn a_file_is_read_as_it_was_written_or_not_at_all() {
    for curve in [LayerPlace::Before, LayerPlace::After] {
        // Before the curve light may be under 0 and over 1.
        let wide = |x: u32, y: u32| {
            let (l, m) = light(x, y);
            match curve {
                LayerPlace::Before => (l.map(|v| v * 6.0 - 0.7), m),
                LayerPlace::After => (l, m),
            }
        };
        let bytes = LayerPixels::encode(SIZE, curve, wide).unwrap();
        let pixels = LayerPixels::parse(bytes.clone()).unwrap();
        assert!(
            pixels.boxes().count() < 6,
            "tiles without light are not kept"
        );
        for (x, y) in [(256, 120), (255, 120), (230, 90), (0, 0), (599, 299)] {
            let (want, mask) = wide(x, y);
            match pixels.at(x, y) {
                None => assert_eq!(mask, 0.0),
                Some((got, m)) => {
                    assert!((m - mask).abs() < 1e-4);
                    let off = |c: usize| (got[c] - want[c]).abs();
                    assert!((0..3).all(|c| off(c) < 1.5e-4), "{got:?} {want:?}");
                }
            }
        }
        for spoiled in [
            bytes[..bytes.len() - 1].to_vec(),
            [&bytes[..], b"0"].concat(),
            bytes[1..].to_vec(),
            Vec::new(),
        ] {
            LayerPixels::parse(spoiled).unwrap_err();
        }
    }
    let hole = |_, _| ([f32::NAN; 3], 1.0);
    LayerPixels::encode(SIZE, LayerPlace::Before, hole).unwrap_err();
    // Heads that lie about their picture.
    for head in [
        r#"{"size":[0,0],"curve":"before","tiles":[]}"#,
        r#"{"size":[4000000000,4000000000],"curve":"before","tiles":[]}"#,
        r#"{"size":[9,9],"curve":"before","tiles":[[1,0,0.0,1.0,false]]}"#,
        r#"{"size":[9,9],"curve":"before","tiles":[[0,0,1.0,0.0,false]]}"#,
        r#"{"size":[9,9],"curve":"before","tiles":[],"turned":1}"#,
    ] {
        let bytes = [FIRST_LINE, head.as_bytes(), b"\n"].concat();
        LayerPixels::parse(bytes).unwrap_err();
    }
}

#[test]
fn the_settings_number_is_2_with_a_layer_alone() {
    let recipe = laid(LayerPlace::Before, 1.0);
    recipe.validate().unwrap();
    assert_eq!(recipe.version, 2);
    let mut one = recipe.clone();
    one.version = 1;
    one.validate().unwrap_err();
    let mut owes = recipe.clone();
    owes.layers[0].owed = vec!["NOT TIMED".into()];
    owes.validate().unwrap_err();
    let owes = owes.numbered();
    owes.validate().unwrap();
    assert_eq!(
        (owes.version, owes.layer_debts(FileLight::Hdr)),
        (3, vec!["NOT TIMED".into()])
    );
    assert_eq!(
        owes.layer_words(FileLight::Sdr).last().unwrap(),
        "NOT TIMED"
    );
    let mut none = without(&recipe);
    assert_eq!(none.version, 1);
    none.version = 2;
    none.validate().unwrap_err();
    let plain = serde_json::to_string(&DevelopmentRecipe::default()).unwrap();
    assert!(!plain.contains("\"layers\""), "{plain}");
    let back: DevelopmentRecipe =
        serde_json::from_slice(&serde_json::to_vec(&recipe).unwrap()).unwrap();
    assert!(back != recipe, "its pixels are not in the settings");
    assert_eq!(back.layers_not_shown().len(), 1);
}

fn settings(format: ExportFormat) -> ExportSettings {
    ExportSettings {
        format,
        hdr: false,
        color_space: OutputColorSpace::Srgb,
        ..Default::default()
    }
}

/// Every way through the exporter, each against the picture with the light laid
/// by hand: fused, sized, turned, on a plate, and in a wide colour space.
#[test]
fn every_export_has_the_layer_where_the_view_has_it() {
    let dir = tempfile::tempdir().unwrap();
    let image = picture();
    let turned = Crop {
        min: [0.2, 0.2],
        max: [0.7, 0.8],
        angle_deg: 3.0,
    };
    let small = Some(Resize {
        long_edge: 300,
        filter: Default::default(),
    });
    let cases = [
        (None, None, OutputColorSpace::Srgb),
        (None, small, OutputColorSpace::Srgb),
        (Some(turned), None, OutputColorSpace::Srgb),
        (None, None, OutputColorSpace::DisplayP3),
    ];
    for (n, (crop, resize, color_space)) in cases.into_iter().enumerate() {
        let settings = ExportSettings {
            resize,
            color_space,
            ..settings(ExportFormat::Tiff)
        };
        let export = |name: &str, image: &LinearImage, recipe: &DevelopmentRecipe| {
            let path = dir.path().join(format!("{n}-{name}.tiff"));
            let mut recipe = recipe.clone();
            recipe.crop = crop;
            export_image(&path, image, &recipe, &settings, &AtomicBool::new(false)).unwrap();
            load_tiff(&path).unwrap()
        };
        let before = laid(LayerPlace::Before, 0.6);
        let got = export("before", &image, &before);
        let want = export("hand", &by_hand(&image, 0.6), &without(&before));
        let off = got.pixels.iter().zip(&want.pixels);
        let off = off.map(|(a, b)| (a - b).abs()).fold(0.0, f32::max);
        // A turned frame samples the light with its mask, not their product.
        assert!(off < 0.02, "case {n}: {off}");
        let after = laid(LayerPlace::After, 1.0);
        let got = export("after", &image, &after);
        let plain = export("plain", &image, &without(&after));
        let mut changed = 0;
        let mut near = f32::MAX;
        for (a, b) in got
            .pixels
            .as_chunks::<3>()
            .0
            .iter()
            .zip(plain.pixels.as_chunks::<3>().0.iter())
        {
            changed += usize::from(a != b);
            let want = [0.8, 0.356, 0.3].map(crate::color::decode_srgb);
            near = near.min((0..3).map(|c| (a[c] - want[c]).abs()).fold(0.0, f32::max));
        }
        assert!(
            changed > 1000 && changed < got.pixels.len() / 3,
            "case {n}: {changed}"
        );
        assert!(near < 0.01, "case {n}: the light itself is there ({near})");
    }
}

fn bytes_of(path: &std::path::Path) -> Vec<u8> {
    std::fs::read(path).unwrap()
}

fn holds(bytes: &[u8], text: &str) -> bool {
    bytes.windows(text.len()).any(|w| w == text.as_bytes())
}

/// Every kind of file says the marks, also when nothing else was to be said.
#[test]
fn every_file_says_the_marks() {
    let dir = tempfile::tempdir().unwrap();
    let image = picture().preview(60);
    let mut recipe = laid(LayerPlace::After, 1.0);
    recipe.layers[0].pixels = {
        let bytes = LayerPixels::encode([60, 30], LayerPlace::After, |_, _| ([0.5; 3], 1.0));
        Held::Here(Arc::new(LayerPixels::parse(bytes.unwrap()).unwrap()))
    };
    recipe.layers[0].marks = vec!["drawn".into(), "added".into()];
    // One before the curve is in every file; a pure HDR one has no place for the other. The
    // SDR picture of a file with a gain map has it, and most programs show that one.
    let mut before = recipe.layers[0].clone();
    before.id = "2".into();
    before.curve = LayerPlace::Before;
    before.marks = vec!["toned".into()];
    before.pixels = {
        let bytes = LayerPixels::encode([60, 30], LayerPlace::Before, |_, _| ([0.2; 3], 0.5));
        Held::Here(Arc::new(LayerPixels::parse(bytes.unwrap()).unwrap()))
    };
    recipe.layers.push(before);
    let go = AtomicBool::new(false);
    for (name, hdr, gain_map, embed) in [
        ("a.tiff", false, false, true),
        ("b.tiff", false, false, false),
        ("a.png", false, false, false),
        ("a.jpg", false, false, false),
        ("a.avif", false, false, false),
        ("b.avif", true, false, false),
        ("c.avif", true, true, false),
    ] {
        let format = match name.rsplit('.').next().unwrap() {
            "tiff" => ExportFormat::Tiff,
            "png" => ExportFormat::Png,
            "jpg" => ExportFormat::Jpeg,
            _ => ExportFormat::Avif,
        };
        let settings = ExportSettings {
            hdr,
            gain_map,
            embed_recipe: embed,
            speed: 10,
            ..settings(format)
        };
        let path = dir.path().join(name);
        let report = export_image(&path, &image, &recipe, &settings, &go).unwrap();
        let only_hdr = hdr && !gain_map;
        let (marks, said) = match only_hdr {
            true => (&["toned"][..], "Marked by Strehl: toned"),
            false => (
                &["drawn", "added", "toned"][..],
                "Marked by Strehl: drawn, added, toned",
            ),
        };
        assert_eq!(report.marks, marks);
        assert_eq!(
            report.layers_left_out.len(),
            usize::from(only_hdr),
            "{name}"
        );
        assert_eq!(recipe.left_out_in_words(settings.light()).is_some(), hdr);
        assert_eq!(
            report.layers_only_in_sdr.len(),
            usize::from(hdr && gain_map)
        );
        let bytes = bytes_of(&path);
        assert!(holds(&bytes, said), "{name}");
        assert!(
            !only_hdr || !holds(&bytes, "drawn"),
            "{name} names what is not in it"
        );
        if embed {
            // Settings in a file are read by every build, and name what is not there.
            assert!(!holds(&bytes, "\"layers\":"), "{name}");
            assert!(holds(&bytes, "Strehl Layers: "), "{name}");
        }
        let plain = dir.path().join(format!("plain-{name}"));
        let report = export_image(&plain, &image, &without(&recipe), &settings, &go).unwrap();
        assert!(report.marks.is_empty() && !holds(&bytes_of(&plain), "Marked by"));
        assert!(
            !serde_json::to_string(&report)
                .unwrap()
                .contains("layers_left_out")
        );
    }
}

#[test]
fn nothing_is_exported_without_a_layer_that_is_named() {
    let dir = tempfile::tempdir().unwrap();
    let image = picture();
    let whole = laid(LayerPlace::Before, 1.0);
    let go = AtomicBool::new(false);
    let mut gone = whole.clone();
    gone.layers[0].pixels = Held::Gone("its pixels are not as they were kept".into());
    let mut unread = whole.clone();
    unread.layers[0].pixels = Held::Unread;
    for (recipe, image, word) in [
        (&gone, &image, "not as they were kept"),
        (&unread, &image, "were not read"),
        (&whole, &image.preview(100), "another size"),
    ] {
        let path = dir.path().join("a.tiff");
        let settings = settings(ExportFormat::Tiff);
        let why = export_image(&path, image, recipe, &settings, &go).unwrap_err();
        let why = format!("{why:#}");
        assert!(why.contains(word) && why.contains("step 3"), "{why}");
        assert!(!path.exists());
    }
}

/// The file beside the history is the one that is named, or nothing is drawn.
#[test]
fn a_changed_or_missing_file_is_noticed_after_it_was_read() {
    let dir = tempfile::tempdir().unwrap();
    let bytes = LayerPixels::encode(SIZE, LayerPlace::Before, light).unwrap();
    let sha: String = Sha256::digest(&bytes)
        .iter()
        .map(|b| format!("{b:02x}"))
        .collect();
    let path = dir.path().join(&sha);
    std::fs::write(&path, &bytes).unwrap();
    let mut recipe = laid(LayerPlace::Before, 1.0);
    recipe.layers[0].sha256 = sha.clone();
    recipe.read_layers(dir.path(), SIZE);
    assert!(recipe.layers_not_shown().is_empty());
    let same = read_layer(dir.path(), &sha).unwrap();
    assert!(
        Arc::ptr_eq(&same, recipe.layers[0].here().unwrap()),
        "read once"
    );
    // Another picture's size, and the other side of the curve.
    let mut other = recipe.clone();
    other.read_layers(dir.path(), [300, 600]);
    assert!(other.layers_not_shown()[0].1.contains("600 by 300"));
    other.layers[0].curve = LayerPlace::After;
    other.read_layers(dir.path(), SIZE);
    assert_eq!(other.layers_not_shown().len(), 1);
    // One bit of it, at the same length.
    let mut spoiled = bytes.clone();
    *spoiled.last_mut().unwrap() ^= 1;
    std::thread::sleep(std::time::Duration::from_millis(20));
    std::fs::write(&path, spoiled).unwrap();
    recipe.read_layers(dir.path(), SIZE);
    assert!(
        recipe.layers_not_shown()[0]
            .1
            .contains("not as they were kept")
    );
    let image = picture();
    assert_eq!(
        view(&image, &recipe, 1).rgb,
        view(&image, &without(&recipe), 1).rgb
    );
    std::fs::remove_file(&path).unwrap();
    recipe.read_layers(dir.path(), SIZE);
    assert!(recipe.layers_not_shown()[0].1.contains("gone"));
    std::fs::write(&path, &bytes).unwrap();
    recipe.read_layers(dir.path(), SIZE);
    assert!(recipe.layers_not_shown().is_empty(), "and it comes back");
}

/// A picture that is handed out another way says the marks in its own text too.
#[test]
fn a_png_that_is_no_export_says_the_marks() {
    let mut png = std::io::Cursor::new(Vec::new());
    ::image::RgbImage::from_pixel(3, 2, ::image::Rgb([9, 8, 7]))
        .write_to(&mut png, ::image::ImageFormat::Png)
        .unwrap();
    let png = png.into_inner();
    assert_eq!(crate::png_with_marks(png.clone(), &[]).unwrap(), png);
    let marked = crate::png_with_marks(png.clone(), &["drawn".into(), "added".into()]).unwrap();
    assert!(holds(&marked, "Marked by Strehl: drawn, added"));
    let read = |bytes: &[u8]| ::image::load_from_memory(bytes).unwrap().to_rgb8();
    assert_eq!(read(&marked), read(&png));
}

/// O1: one file for both screens has a layer after the curve in its SDR picture, which most programs show. So it says the
/// marks, and that the HDR picture has not got it.
#[test]
fn a_file_for_both_screens_names_the_layer_that_only_its_sdr_picture_has() {
    let both = ExportSettings {
        format: ExportFormat::Avif,
        hdr: true,
        gain_map: true,
        ..Default::default()
    };
    let mut recipe = DevelopmentRecipe::default();
    assert_eq!(
        (both.light(), recipe.left_out_in_words(both.light())),
        (FileLight::Both, None)
    );
    let pixels = LayerPixels::encode([4, 4], LayerPlace::After, |_, _| ([0.5; 3], 1.0)).unwrap();
    recipe.layers.push(Layer {
        id: "3".into(),
        name: "a leg".into(),
        sha256: "0".repeat(64),
        curve: LayerPlace::After,
        strength: 1.0,
        marks: vec!["drawn".into()],
        owed: vec!["NOT TIMED".into()],
        pixels: Held::Here(Arc::new(LayerPixels::parse(pixels).unwrap())),
    });
    assert_eq!(recipe.layer_words(FileLight::Both), ["drawn", "NOT TIMED"]);
    assert_eq!(
        recipe.layers_left_out(FileLight::Both),
        Vec::<String>::new()
    );
    assert_eq!(recipe.layers_only_in_sdr(FileLight::Both).len(), 1);
    let said = recipe.left_out_in_words(FileLight::Both).unwrap();
    assert!(
        said.contains("in the SDR picture of this file and not in its HDR one"),
        "{said}"
    );
    assert!(recipe.layer_words(FileLight::Hdr).is_empty());
}

/// The same where the layer ends with one of its tiles, on a picture so long that the key
/// reaches some pixels further, also in a smaller view.
#[test]
fn a_layer_that_ends_with_its_tile_does_not_open_the_key_either() {
    let size = [4800u32, 40];
    let mut image = LinearImage {
        width: size[0],
        height: size[1],
        pixels: vec![0.002; (size[0] * size[1] * 3) as usize],
        ..picture()
    };
    for p in image.pixels.as_chunks_mut::<3>().0.iter_mut().step_by(7) {
        p.fill(0.004);
    }
    let on = LAYER_TILE * 2..LAYER_TILE * 3;
    let bytes = LayerPixels::encode(size, LayerPlace::Before, |x, _| {
        ([0.05, 0.3, 0.6], f32::from(u8::from(on.contains(&x))))
    });
    let mut recipe = laid(LayerPlace::Before, 1.0);
    recipe.layers[0].pixels = Held::Here(Arc::new(LayerPixels::parse(bytes.unwrap()).unwrap()));
    recipe.backdrop = Some(Backdrop {
        enabled: true,
        threshold: 0.01,
        softness: 0.5,
        key: BackdropKey::Ground,
        pedestal: 0.0,
    });
    let plain = without(&recipe);
    // Whole, and as the small copy that is shown first.
    for part in [1, 2] {
        let image = image.preview(size[0] / part);
        let all = [0, 0, image.width, image.height];
        let lit = crate::Neighbourhood::new(&image, &recipe).region(all);
        let was = crate::Neighbourhood::new(&image, &plain).region(all);
        let two = lit.as_chunks::<3>().0.iter().zip(was.as_chunks::<3>().0);
        let beside = two.enumerate().filter(|(i, (a, b))| {
            let x = *i as u32 % image.width * part;
            !on.contains(&x) && a != b
        });
        assert_eq!(
            beside.count(),
            0,
            "1 of {part}: pixels beside that it changed"
        );
    }
    for stride in [2, 4] {
        let (drawn, black) = (view(&image, &recipe, stride), view(&image, &plain, stride));
        let two = drawn.rgb.as_chunks::<3>().0.iter();
        for (i, (a, b)) in two.zip(black.rgb.as_chunks::<3>().0).enumerate() {
            let x = i as u32 % drawn.size[0] * stride;
            let far = x + stride < on.start || x > on.end;
            assert!(!far || a == b, "1 of {stride}, at {x}");
        }
    }
}
