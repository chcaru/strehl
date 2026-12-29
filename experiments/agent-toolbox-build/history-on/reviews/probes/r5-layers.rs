// ---- the reader's, round five: F12. Prints "R5", asserts nothing. The same text runs on the tree before the cure.
struct R5 { name: &'static str, key: BackdropKey, layers: Vec<Box<dyn Fn(u32, u32) -> ([f32; 3], f32) + Sync>>, strength: f32, glints: f32 }
const R5_SIZE: [u32; 2] = [4752, 220]; // halo 5 + 4 = 9 px
fn r5_picture() -> LinearImage {
    let [w, h] = R5_SIZE;
    let mut n: u32 = 7;
    let mut pixels = Vec::with_capacity((w * h * 3) as usize);
    for y in 0..h {
        for x in 0..w {
            n = n.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
            let edge = 1500 + (y * 7 % 13);
            let v = if (edge..2500).contains(&x) { 0.08 + 0.05 * ((x / 9 + y / 7) % 5) as f32 } else { 0.0008 + 0.0014 * (n >> 24) as f32 / 255.0 };
            pixels.extend([v, v * 1.1, v * 0.9]);
        }
    }
    LinearImage { width: w, height: h, pixels, origin: ImageOrigin::SceneLinear, baseline: None, baked_recipe: None }
}
fn r5_cases() -> Vec<R5> {
    let square = |a: u32, b: u32, l: f32, m: f32| -> Box<dyn Fn(u32, u32) -> ([f32; 3], f32) + Sync> {
        Box::new(move |x, y| ([l * 0.2, l, l], if (a..b).contains(&x) && (60..160).contains(&y) { m } else { 0.0 }))
    };
    let soft: Box<dyn Fn(u32, u32) -> ([f32; 3], f32) + Sync> = Box::new(|x, y| {
        let d = (x as f32 - 3500.0).abs().max((y as f32 - 110.0).abs());
        ([0.1, 0.5, 0.5], ((80.0 - d) / 40.0).clamp(0.0, 1.0))
    });
    let c = |name, layers| R5 { name, key: BackdropKey::Ground, layers, strength: 1.0, glints: 1.0 };
    vec![
        c("a bright square on the ground", vec![square(3000, 3100, 0.5, 1.0)]),
        R5 { key: BackdropKey::Dark, ..c("the same, the dark key", vec![square(3000, 3100, 0.5, 1.0)]) },
        c("over the edge of the animal", vec![square(1450, 1560, 0.5, 1.0)]),
        c("two that touch, bright and black", vec![square(3000, 3100, 0.5, 1.0), square(3100, 3200, 0.0, 1.0)]),
        c("two that touch, bright and as faint as the ground", vec![square(3000, 3100, 0.5, 1.0), square(3100, 3200, 0.002, 1.0)]),
        c("two that lie on one another", vec![square(3000, 3100, 0.5, 1.0), square(3050, 3150, 0.0, 1.0)]),
        c("pure black over the edge of the animal", vec![square(1450, 1560, 0.0, 1.0)]),
        c("soft edges on the ground", vec![soft]),
        c("the mask at 0.004 on the ground", vec![square(3000, 3100, 0.5, 0.004)]),
        R5 { strength: 0.004, ..c("the strength at 0.004 on the ground", vec![square(3000, 3100, 0.5, 1.0)]) },
        c("one pixel wide", vec![square(3000, 3001, 0.5, 1.0)]),
        c("over half of the picture", vec![square(0, 2376, 0.3, 1.0)]),
        R5 { glints: 0.4, ..c("a bright square, Glints at 0.4", vec![square(3000, 3100, 0.5, 1.0)]) },
        R5 { glints: 0.4, ..c("a bright square on the animal, Glints at 0.4", vec![square(1900, 2000, 0.5, 1.0)]) },
    ]
}
#[test]
fn r5_what_a_layer_does_beside_itself_and_on_itself() {
    let image = r5_picture();
    for R5 { name, key, layers, strength, glints } in r5_cases() {
        let mut recipe = laid(LayerPlace::Before, strength);
        let first = recipe.layers[0].clone();
        recipe.layers.clear();
        for (i, l) in layers.iter().enumerate() {
            let mut layer = first.clone();
            layer.id = format!("{}", i + 3);
            layer.pixels = Held::Here(Arc::new(LayerPixels::parse(LayerPixels::encode(R5_SIZE, LayerPlace::Before, l).unwrap()).unwrap()));
            recipe.layers.push(layer);
        }
        recipe.backdrop = Some(Backdrop { enabled: true, threshold: 0.01, softness: 0.5, key, pedestal: 0.0 });
        recipe.global.exposure = 1.5;
        if glints != 1.0 { recipe.glints = Some(glints); }
        let plain = without(&recipe);
        let (a, b) = (view(&image, &recipe, 1), view(&image, &plain, 1));
        let mut free = plain.clone();
        free.backdrop = None;
        let open = view(&image, &free, 1); // the ground's own light, with no key at all
        let mask = |x: u32, y: u32| layers.iter().map(|l| l(x, y).1 * strength).fold(0.0, f32::max);
        let on: Vec<(u32, u32)> = (0..R5_SIZE[0] * R5_SIZE[1]).map(|i| (i % R5_SIZE[0], i / R5_SIZE[0])).filter(|(x, y)| mask(*x, *y) > 0.0).collect();
        let (x0, x1) = (on.iter().map(|p| p.0).min().unwrap(), on.iter().map(|p| p.0).max().unwrap());
        let (mut beside, mut far, mut most, mut hdr) = (0, 0, 0u8, 0);
        let (mut faint, mut lit, mut worst_faint, mut same_as_open) = (0, 0, 0u8, 0);
        for i in 0..(R5_SIZE[0] * R5_SIZE[1]) as usize {
            let (x, y) = (i as u32 % R5_SIZE[0], i as u32 / R5_SIZE[0]);
            let (p, q, o) = (&a.rgb[i * 3..i * 3 + 3], &b.rgb[i * 3..i * 3 + 3], &open.rgb[i * 3..i * 3 + 3]);
            let off = p.iter().zip(q).map(|(p, q)| p.abs_diff(*q)).max().unwrap();
            let m = mask(x, y);
            if m == 0.0 {
                let n = i * a.rgba_linear.len() / (a.rgb.len() / 3);
                let k = a.rgba_linear.len() / (a.rgb.len() / 3);
                hdr += usize::from(a.rgba_linear[n..n + k] != b.rgba_linear[n..n + k]);
                if off > 0 {
                    beside += 1;
                    most = most.max(off);
                    let d = (x0.saturating_sub(x)).max(x.saturating_sub(x1)).max(60u32.saturating_sub(y)).max(y.saturating_sub(159));
                    far = far.max(d);
                }
            } else if m < 0.02 && q.iter().all(|v| *v == 0) {
                faint += 1;
                lit += usize::from(off > 0);
                worst_faint = worst_faint.max(off);
                same_as_open += usize::from(p.iter().zip(o).all(|(p, o)| p.abs_diff(*o) <= 3));
            }
        }
        let own = |x: u32| { let i = ((110 * R5_SIZE[0] + x) * 3) as usize; a.rgb[i..i + 3].to_vec() };
        println!("R5 {name}: beside it {beside} px changed ({hdr} in linear light), the farthest {far} px, {most} of 255 at the most | on it, mask under 0.02 on black ground: {faint} px, {lit} lit, up to {worst_faint} of 255, {same_as_open} show the ground's own light | its middle {:?}", own((x0 + x1) / 2));
    }
}
