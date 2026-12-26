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

/// What acts after the merge is named as that, stands in the register, and is no
/// switch of a fold.
#[test]
fn a_switch_after_the_merge_is_sent_to_the_finish() {
    for (names, says) in [
        (&finish::AFTER[..], "--finish."),
        (&finish::MEASURES, "--alone."),
    ] {
        for name in names {
            assert!(crate::switches::find(name).is_some(), "{name}");
            assert!(
                !FOLDABLE.contains(name) && why_not(name).ends_with(says),
                "{name}"
            );
        }
    }
    let head = json!({"switches": {"STREHL_GLINT_LAYER_RING": "layer", "STREHL_DETAIL": "crisp",
        "STREHL_HULL": "input-range"}});
    let kept = |of: &[&str]| merge_switches(&head, of).into_keys().collect::<Vec<_>>();
    assert_eq!(kept(&FOLDABLE), ["STREHL_HULL"]);
    assert_eq!(kept(&finish::AFTER), ["STREHL_GLINT_LAYER_RING"]);
    assert_eq!(kept(&finish::MEASURES), ["STREHL_DETAIL"]);
}

/// The second read of the fine sizes says why it cannot be done, and what to do.
#[test]
fn the_second_read_is_refused_in_words() {
    #[derive(clap::Parser)]
    struct Line {
        #[command(flatten)]
        args: WindowArgs,
    }
    let args = |more: &[&str]| {
        let line = ["window", "kept", "--out", "out"].iter().chain(more);
        <Line as clap::Parser>::parse_from(line).args
    };
    let floor = MergeConfig {
        relative_evidence: Some(strehl_core::pyramid::RelativeEvidence::with_floor()),
        ..MergeConfig::default()
    };
    let here = ["--on", "processor"];
    for line in [&here[..], &[], &["--on", "both"]] {
        pits_preflight(&args(line), floor, 12).unwrap();
    }
    for (line, cfg, planes, says) in [
        (
            &["--pits-check", "sums-64"][..],
            floor,
            12,
            "--on processor",
        ),
        (
            &["--on", "both", "--pits-check", "placebo"][..],
            floor,
            12,
            "--on processor",
        ),
        (
            &["--on", "processor", "--winner"][..],
            floor,
            12,
            "--winner",
        ),
        (
            &here[..],
            MergeConfig::default(),
            12,
            "COARSE_EVIDENCE=relative-contrast",
        ),
        (&here[..], floor, 4, "four shots a plane"),
    ] {
        let why = pits_preflight(&args(line), cfg, planes).expect_err(says);
        let why = why.to_string();
        assert!(why.contains(says) && why.starts_with(PITS_ENV), "{why}");
    }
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

/// A fill of four-plane frames begun in a folder of its own, as [`begin`] does.
fn filling(name: &str, rect: [usize; 4], cfg: MergeConfig) -> Fill {
    let dir = std::env::temp_dir().join(format!("strehl-window-{name}-{}", std::process::id()));
    let part = dir.join("part");
    std::fs::create_dir_all(&part).unwrap();
    Fill {
        rect,
        planes: 4,
        per_chunk: 4,
        out: std::io::BufWriter::new(std::fs::File::create(part.join("planes.bin")).unwrap()),
        part,
        kept: dir.join("kept"),
        at: 0,
        frames: Vec::new(),
        head: json!({
            "form": FORM, "build": "0123456789abcdef", "rect": rect, "planes": 4, "halves": false,
            "switches": {}, "merge": {
                "bands": cfg.bands, "gate": cfg.gate, "exponent": cfg.exponent,
                "sharpen": cfg.sharpen_per_octave,
                "select": format!("{:?}", cfg.select), "base": format!("{:?}", cfg.base),
            },
        }),
    }
}

#[test]
fn a_plane_changed_on_disk_is_refused() {
    let (w, h) = (64, 64);
    let kept = small("disk");
    let head = read_head(&kept).unwrap();
    let read = |f: usize| {
        let mut open = Kept::open(&kept, &head, None).unwrap();
        let mut prep = open.prep();
        open.read(f, &mut prep).map(|()| prep.planes[0][5])
    };
    assert_eq!(read(1).unwrap(), made(1, w, h)[0][5]);
    // What a power cut leaves: the right length, and noughts.
    let bin = kept.join("planes.bin");
    let mut all = std::fs::read(&bin).unwrap();
    let from = |f: usize| head["frames"][f]["blocks"][0][0].as_u64().unwrap() as usize;
    all[from(1)..from(2)].fill(0);
    std::fs::write(&bin, all).unwrap();
    let said = read(1).unwrap_err().to_string();
    assert!(said.contains("plane 1 is not as it was kept"), "{said}");
    assert!(read(0).is_ok() && read(2).is_ok());
    std::fs::remove_dir_all(kept.parent().unwrap()).unwrap();
}

/// A kept window of three planes of 64 x 64 samples.
fn small(name: &str) -> PathBuf {
    let (w, h, cfg) = (64, 64, MergeConfig::default());
    let mut fill = filling(name, [0, 0, w, h], cfg);
    let kept = fill.kept.clone();
    for j in 0..3 {
        let planes = made(j, w, h);
        fill.add(j, &cut(&planes, &planes[1], w, [0, 0, w, h]), &[])
            .unwrap();
    }
    let whole = BandMerge::new(w, h, 4, cfg);
    fill.seal(&whole.gate_thresholds(), &made(0, w, h), w)
        .unwrap();
    kept
}

#[test]
fn an_edited_list_is_refused() {
    let kept = small("list");
    let path = kept.join("window.json");
    let sound = std::fs::read_to_string(&path).unwrap();
    let list: Value = serde_json::from_str(&sound).unwrap();
    let edited = |change: &dyn Fn(&mut Value)| {
        let mut list = list.clone();
        change(&mut list);
        std::fs::write(&path, list.to_string()).unwrap();
        read_head(&kept).map(|_| ()).unwrap_err().to_string()
    };
    // A plane dropped, two changed over, a noise list, a threshold.
    for change in [
        &(|l: &mut Value| drop(l["frames"].as_array_mut().unwrap().pop())) as &dyn Fn(&mut Value),
        &|l| l["frames"].as_array_mut().unwrap().swap(0, 1),
        &|l| l["frames"][1]["beta"] = json!([0.5]),
        &|l| l["thresholds"] = json!([3.0]),
    ] {
        let said = edited(change);
        assert!(said.contains("window.json is not as it was kept"), "{said}");
    }
    std::fs::write(&path, sound).unwrap();
    assert!(read_head(&kept).is_ok());
    std::fs::remove_file(kept.join(LIST)).unwrap();
    assert!(read_head(&kept).is_err());
    std::fs::remove_dir_all(kept.parent().unwrap()).unwrap();
}

#[test]
fn a_plane_file_cut_short_says_which_planes_are_gone() {
    let kept = small("short");
    let head = read_head(&kept).unwrap();
    let bin = kept.join("planes.bin");
    let all = std::fs::read(&bin).unwrap();
    let from = |f: usize| head["frames"][f]["blocks"][0][0].as_u64().unwrap() as usize;
    std::fs::write(&bin, &all[..from(1) + 9]).unwrap();
    let said = Kept::open(&kept, &head, None)
        .map(|_| ())
        .unwrap_err()
        .to_string();
    assert!(
        said.contains("2 of 3 planes are cut off, from plane 1 on"),
        "{said}"
    );
    std::fs::remove_dir_all(kept.parent().unwrap()).unwrap();
}

#[test]
fn a_fill_takes_the_place_of_a_damaged_window() {
    let kept = small("mend");
    assert!(check(&kept).is_ok());
    let bin = kept.join("planes.bin");
    let mut all = std::fs::read(&bin).unwrap();
    let last = all.len() - 1;
    all[last] ^= 1;
    std::fs::write(&bin, all).unwrap();
    // So a fill does not say "kept already".
    let said = check(&kept).unwrap_err().to_string();
    assert!(said.contains("plane 2 is not as it was kept"), "{said}");
    assert_eq!(small("mend"), kept);
    assert!(check(&kept).is_ok());
    let left = std::fs::read_dir(kept.parent().unwrap()).unwrap().count();
    assert_eq!(
        left, 1,
        "the damaged one is gone, and nothing else lies there"
    );
    std::fs::remove_dir_all(kept.parent().unwrap()).unwrap();
}

#[test]
fn another_builds_window_is_folded_only_when_that_build_is_named() {
    let head = json!({"build": "0123456789abcdef"});
    let ask = |running, named| another_build(&head, running, named);
    assert!(!ask(Some("0123456789abcdef"), None).unwrap());
    for running in [Some("fedcba9876543210"), None] {
        let said = ask(running, None).unwrap_err().to_string();
        assert!(said.contains("--filled-by 0123456789ab"), "{said}");
        assert!(ask(running, Some("01234567")).unwrap());
        assert!(ask(running, Some("0123456")).is_err(), "too short");
        assert!(ask(running, Some("fedcba98")).is_err());
    }
}

#[test]
fn a_window_folds_to_what_the_whole_fold_made_there() {
    // Bright ground begins short of the cut on the right and runs on past it.
    let (w, h, frames, bright) = (2432, 960, 7, 1700);
    let g = geometry(w, h);
    let cfg = MergeConfig::default();
    let place = [1800, 0, 800, 1920];
    let rect = rect_round(place, g).unwrap();
    let mut fill = filling("fold", rect, cfg);
    let kept = fill.kept.clone();
    let made = |j: usize| -> Vec<Vec<f32>> {
        let mut planes = made(j, w, h);
        for p in &mut planes {
            for row in p.chunks_mut(w) {
                for v in &mut row[bright..] {
                    *v += 30_000.0 / (1.0 + j as f32);
                }
            }
        }
        planes
    };
    let new = || BandMerge::new(w, h, 4, cfg);
    let (mut whole, mut chunk) = (None::<BandMerge>, new());
    let mut fws = FrameWorkspace::new(chunk.sizes(), 4);
    for j in 0..frames {
        let planes = made(j);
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
    fill.seal(&whole.gate_thresholds(), &light, g.width)
        .unwrap();

    let head = read_head(&kept).unwrap();
    // The worst difference on the place asked for.
    let worst = |leave_out: Option<LeaveOut>| {
        let mut open = Kept::open(&kept, &head, leave_out).unwrap();
        let folded = open.fold(false, true, None, None).unwrap();
        let [dx, dy, fw, fh] = open.part;
        let mut worst = 0.0f32;
        for (a, b) in folded.light.iter().zip(&light) {
            for y in dy..fh {
                for x in place[0] / 2 - rect[0]..(place[0] + place[2]) / 2 - rect[0] {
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
    // Frame j is in focus at x = j / 6 of the width. Read well above the bright
    // edge, which lies on every frame alike.
    let across = folded.sizes[1].width;
    let named = |frame: i32| {
        let x = frame as usize * w / 6 - rect[0];
        let at = |i: usize| (100 + i / 40) * across + x / 2 - 20 + i % 40;
        let right = (0..1600).filter(|i| watch.winner()[1][at(*i)] == frame);
        right.count() as f32 / 1600.0
    };
    let (three, two) = (named(3), named(2));
    assert!(three > 0.9 && two > 0.9, "{three} and {two} of the samples");
    // What this comparison is for: a corner off the rule is seen.
    let (off, _) = worst(Some(LeaveOut::Corner));
    assert!(off > 5.0 * near.max(0.2), "{off} DN against {near} DN");
    std::fs::remove_dir_all(kept.parent().unwrap()).unwrap();
}

/// The noise of a window's camera: kept in its list to the bit, or, for an older
/// window, the engine's own model of the camera that the caller names.
#[test]
fn a_window_has_the_noise_of_its_camera() {
    let levels = Levels {
        black: 512.0,
        white: 15360.0,
    };
    let model = strehl_core::profile::noise_model_for("ILCE-7CR", Some(100.0), levels);
    let own = SiteNoise::of(&model);
    let text = serde_json::to_vec(&json!({"noise": own.0})).unwrap();
    assert_eq!(noise_in(&serde_json::from_slice(&text).unwrap()), Some(own));
    let old = json!({"black": 512.0, "white": 15360.0});
    assert_eq!(noise_in(&old), None);
    let named = |camera| SiteNoise::of(&noise_of(camera, &old).unwrap());
    assert_eq!(named("ILCE-7CR:100"), own);
    assert_ne!(named("ILCE-7CR:400"), own);
    for wrong in ["ILCE-7CR", "ILCE-7CR:low", "no such camera:100"] {
        assert!(noise_of(wrong, &old).is_err(), "{wrong}");
    }
}

/// A fold that ran a hidden check says which, so that a control is never taken for
/// the form; the form's own fold names none. It says too whose noise the caller named.
#[test]
fn a_fold_names_its_hidden_check() {
    let dir = std::env::temp_dir().join(format!("strehl-check-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let said = |pits: Pits, camera: Option<&str>| {
        let folded = Folded {
            light: vec![vec![1.0; 4]],
            blends: Vec::new(),
            sizes: Vec::new(),
            watch: None,
            halves: None,
            did: None,
            mended: Some(Mended {
                from_today: [0.0; 4],
                plain: (1.0, 1.0),
                check: pits.check(),
                camera: camera.map(String::from),
                written: [0.1, 0.4],
                mask: vec![0.0, 0.5, 1.0, 1.0],
                by_clamp: vec![0; 4],
                held: 0,
                seconds: 0.0,
            }),
            seconds: 0.0,
            reading: 0.0,
        };
        folded.write(&dir, "processor").unwrap()["pits"].clone()
    };
    let told = |pits: Pits| said(pits, None)["check"].clone();
    let named = said(Pits::AsAsked, Some("ILCE-7CR:100"));
    assert_eq!(named["camera"], "ILCE-7CR:100");
    assert_eq!(said(Pits::AsAsked, None)["camera"], Value::Null);
    assert_eq!(told(Pits::AsAsked), Value::Null);
    assert_eq!(told(Pits::Placebo), "placebo");
    assert_eq!(told(Pits::Sums64), "sums-64");
    assert_eq!(told(Pits::HandNoise), "hand-noise");
    assert_eq!(told(Pits::Neutral), "neutral");
    assert_eq!(told(Pits::Once), "once");
    std::fs::remove_dir_all(dir).unwrap();
}
