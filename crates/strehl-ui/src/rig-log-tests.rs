use super::*;

fn setup(shutter: &str, correction: bool) -> Setup {
    Setup {
        camera: "ILCE-7CR".into(),
        lens: Some("FE 100mm F2.8 Macro GM OSS + 2X Teleconverter".into()),
        shots: 4,
        aperture: Some(56),
        base_shutter: Some(shutter.into()),
        highlight_shutter: None,
        error_correction: correction,
    }
}

fn point(unix: u64, setup: Setup, base: Option<f64>) -> RigPoint {
    RigPoint {
        stack: unix,
        name: format!("stack {unix}"),
        unix,
        setup,
        planes: 100,
        retakes: 5,
        planes_per_minute: Some(8.0),
        record: base.map(|b| RecordFigures {
            base: Some(b),
            ..RecordFigures::default()
        }),
    }
}

#[test]
fn stillness_is_compared_only_within_its_shutter() {
    let points = vec![
        point(10, setup("0.4 s", true), Some(0.10)),
        point(20, setup("0.4 s", true), Some(0.12)),
        point(30, setup("1/20 s", true), Some(0.50)),
        point(110, setup("0.4 s", true), Some(0.05)),
        point(120, setup("0.4 s", true), Some(0.07)),
        point(130, setup("1/20 s", true), Some(0.40)),
    ];
    let c: Vec<_> = compare(&points, 100)
        .into_iter()
        .filter(|c| c.metric == Metric::BaseStillness)
        .collect();
    assert_eq!(c.len(), 2);
    let slow = c.iter().find(|c| c.key.ends_with("base 0.4 s")).unwrap();
    assert!(slow.comparable());
    assert!((slow.before.as_ref().unwrap().median - 0.11).abs() < 1e-9);
    assert!((slow.after.as_ref().unwrap().median - 0.06).abs() < 1e-9);
    // The failing control: one stack a side is not compared.
    let fast = c.iter().find(|c| c.key.ends_with("base 1/20 s")).unwrap();
    assert!(!fast.comparable());
    assert!(
        fast.words()
            .starts_with("not compared: 1 stack before, 1 stack after")
    );
}

#[test]
fn retakes_without_error_correction_are_not_a_value() {
    let off = point(10, setup("0.4 s", false), None);
    assert_eq!(off.value(Metric::Retakes), None);
    assert_eq!(Metric::Retakes.key(&off.setup), None);
    let on = point(10, setup("0.4 s", true), None);
    assert_eq!(on.value(Metric::Retakes), Some(0.05));
}

#[test]
fn drift_is_never_a_number() {
    let p = point(10, setup("0.4 s", true), Some(0.1));
    assert_eq!(p.value(Metric::Drift), None);
    assert!(
        compare(&[p.clone(), p], 5)
            .iter()
            .all(|c| c.metric != Metric::Drift)
    );
}

#[test]
fn a_side_takes_the_nearest_stacks_only() {
    let mut points: Vec<RigPoint> = (0..8)
        .map(|i| point(i, setup("0.4 s", true), Some(i as f64)))
        .collect();
    points.push(point(100, setup("0.4 s", true), Some(1.0)));
    points.push(point(101, setup("0.4 s", true), Some(1.0)));
    let c = compare(&points, 50)
        .into_iter()
        .find(|c| c.metric == Metric::BaseStillness)
        .unwrap();
    let before = c.before.unwrap();
    assert_eq!(before.n, SIDE);
    // Stacks 3..=7, the five nearest the change.
    assert_eq!((before.min, before.max, before.median), (3.0, 7.0, 5.0));
}

#[test]
fn notes_round_trip_in_time_order() {
    let dir = std::env::temp_dir().join(format!("strehl-rig-log-{}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let path = dir.join(FILE_NAME);
    assert!(load(&path).unwrap().is_empty());
    let entries = vec![
        RigEntry {
            unix: 20,
            text: "new lamp".into(),
        },
        RigEntry {
            unix: 10,
            text: "rigid frame".into(),
        },
    ];
    save(&path, &entries).unwrap();
    let back = load(&path).unwrap();
    std::fs::remove_dir_all(&dir).unwrap();
    assert_eq!(back.iter().map(|e| e.unix).collect::<Vec<_>>(), [10, 20]);
}

#[test]
fn numbers_keep_three_figures() {
    assert_eq!(number(0.0573), "0.0573");
    assert_eq!(number(0.41), "0.410");
    assert_eq!(number(8.0), "8.00");
    assert_eq!(number(123.4), "123");
    assert_eq!(number(0.0), "0");
}
