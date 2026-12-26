//! Where a window's samples stand upright, and what `--rule` is refused for before
//! any plane is read. What a rule then does is `crates/strehl-gpu/tests/rule.rs`'s and
//! the bench's `scripts/test-bench-rule.py`.
use super::*;

#[derive(clap::Parser)]
struct Line {
    #[command(flatten)]
    args: WindowArgs,
}

/// A window of 100 x 90 samples at (64, 128) of a grid of 400 x 300, five planes.
fn head() -> Value {
    let frames: Vec<Value> = [40, 41, 43, 44, 50].map(|p| json!({"plane": p})).into();
    json!({"grid": [400, 300], "rect": [64, 128, 100, 90], "sites": sites(12), "frames": frames})
}

/// Both ways of saying where a plane's samples lie agree for every quarter turn: the
/// corners of the kept rectangle are its first and last samples.
#[test]
fn samples_stand_where_the_turned_rectangle_does() {
    let (size, rect) = ([800, 600], [128, 256, 200, 180]);
    for turn in 0..4 {
        let [x, y, w, h] = turned(rect, size, turn).map(|v| v as f32);
        let mut seen = std::collections::BTreeSet::new();
        for site in [[0, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 2]] {
            let up = stands(site, [64, 128], size, turn);
            for (i, j) in [(0.0, 0.0), (99.0, 0.0), (0.0, 89.0), (99.0, 89.0)] {
                let at = [up.x, up.y].map(|k| k[0] + k[1] * i + k[2] * j);
                assert!(at[0] >= x && at[0] < x + w, "turn {turn}: {at:?}");
                assert!(at[1] >= y && at[1] < y + h, "turn {turn}: {at:?}");
                seen.insert(at.map(|v| v as u32));
            }
        }
        for corner in [
            [x, y],
            [x + w - 1.0, y],
            [x, y + h - 1.0],
            [x + w - 1.0, y + h - 1.0],
        ] {
            assert!(
                seen.contains(&corner.map(|v| v as u32)),
                "turn {turn}: {corner:?}"
            );
        }
        assert_eq!(seen.len(), 16);
    }
    // One turn to the left puts the file's pixel (X, Y) at (Y, 799 - X), as
    // `a_turned_place_lies_where_the_picture_shows_it` has it.
    let up = stands([1, 0, 1], [64, 128], size, 1);
    assert_eq!(
        (up.x, up.y),
        ([256.0, 0.0, 2.0], [799.0 - 129.0, -2.0, 0.0])
    );
}

#[test]
fn a_rule_is_refused_before_any_plane_is_read() {
    let dir = std::env::temp_dir().join(format!("strehl-window-rule-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let file = |name: &str, bytes: &[u8]| {
        let path = dir.join(name);
        std::fs::write(&path, bytes).unwrap();
        path.to_str().unwrap().to_owned()
    };
    let near = "fn bounds(h: Here) -> vec2f {
        return vec2f(step(abs(h.plane - field(NEAR, h)), 4.0), 1.0);\n}";
    let rule = file("near.wgsl", near.as_bytes());
    let kept = file("kept.f32", &[0u8; 180 * 200 * 4]);
    let part = file("part.f32", &[0u8; 60 * 50 * 4]);
    let blind = file(
        "blind.wgsl",
        b"fn bounds(h: Here) -> vec2f { return vec2f(1.0); }",
    );
    let wrong = file(
        "wrong.wgsl",
        b"fn bounds(h: Here) -> vec2f {\n return vec2f(b);\n}",
    );
    let read = |more: &[&str]| {
        let line = ["window", "K", "--out", "O"].iter().chain(more);
        let line: Line = clap::Parser::try_parse_from(line).map_err(anyhow::Error::from)?;
        Ruled::read(&line.args, &head())
    };
    let (of_kept, of_part) = (format!("near={kept}"), format!("near={part}"));
    let good = ["--rule", &rule, "--field", &of_kept, "--turn", "1"];
    let with = |more: &[&str]| read(&[&good[..], more].concat());
    assert!(read(&[]).unwrap().is_none());
    let ruled = with(&[]).unwrap().expect("a rule");
    // The kept rectangle upright: 180 wide, from the file's rows 256 on.
    assert_eq!(ruled.arrays[0].place, [256, 800 - 128 - 200, 180, 200]);
    let line = head();
    let frames: Vec<Plane> = line["frames"]
        .as_array()
        .unwrap()
        .iter()
        .map(|f| Plane {
            index: f["plane"].as_u64().unwrap() as usize,
            chunk: 0,
            beta: Vec::new(),
            blocks: Vec::new(),
        })
        .collect();
    let all = |r: &Ruled| (0..5).map(|f| r.shown(f, &frames)).collect::<Vec<_>>();
    assert_eq!(all(&ruled), [40, 41, 43, 44, 50]);
    let placebo = with(&["--placebo", "7"]).unwrap().expect("a rule");
    assert_eq!(all(&placebo), [43, 44, 50, 40, 41]);
    let part = [
        "--rule",
        &rule,
        "--field",
        &of_part,
        "--turn",
        "1",
        "--field-place",
    ];
    let of = |place: &str| read(&[&part[..], &[place]].concat());
    assert_eq!(
        of("300,500,60,50").unwrap().unwrap().arrays[0].place,
        [300, 500, 60, 50]
    );

    for (got, says) in [
        (with(&["--on", "processor"]), "the processor cannot"),
        (with(&["--on", "both"]), "the processor cannot"),
        (with(&["--without", "clamp"]), "no such clamp"),
        (with(&["--finish"]), "finish(w, light=a)"),
        (with(&["--leave-out", "corner"]), "--leave-out"),
        (with(&["--placebo", "0"]), "shows every plane as itself"),
        (with(&["--placebo", "10"]), "shows every plane as itself"),
        (
            read(&["--rule", &blind, "--placebo", "2"]),
            "never asks for h.plane",
        ),
        (of("300,500,50,50"), "not an array"),
        (of("400,500,60,50"), "reaches past what was kept"),
        (of("4294967290,500,60,50"), "reaches past what was kept"),
        (of("300,500,60"), "is not X,Y,W,H"),
        (read(&["--rule", &rule]), "no array was handed in"),
        (read(&["--rule", &rule, "--field", "near"]), "NAME=FILE"),
        (read(&["--rule", &wrong]), "line 2"),
        (read(&["--placebo", "2"]), "--rule"),
        (read(&["--rule", "no-such-file"]), "no-such-file"),
    ] {
        let why = match got {
            Ok(_) => panic!("taken, and should say {says:?}"),
            Err(why) => format!("{why:#}"),
        };
        assert!(why.contains(says), "{why:?} does not say {says:?}");
    }
    std::fs::remove_dir_all(&dir).unwrap();
}
