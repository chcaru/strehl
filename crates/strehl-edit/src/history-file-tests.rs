//! What a history says of its file, of the hands in it, and of its photograph.
use super::*;

/// A slider moved from what the settings are now.
fn slide(history: &mut History, by: &Author, to: impl Fn(&mut Recipe) + 'static) -> u64 {
    made(history, by, &turn(to)).lines[0]
}

/// Lines written as the model writes them, one on the other, whoever made them.
pub(super) fn chained(lines: &[Line]) -> String {
    let (mut prev, mut text) = (String::new(), String::new());
    for line in lines {
        let mut line = line.clone();
        line.prev = prev;
        let one = written(&mut line).unwrap();
        prev = link(&line, &one);
        text += &(String::from_utf8(one).unwrap() + "\n");
    }
    text
}

/// Twelve steps, two of them held, tried, kept, limited, undone: every word.
pub(super) fn every_word(photo: &Photo) -> History {
    let mut history = photo.begin(&worked_on());
    for (i, t) in twelve().iter().enumerate() {
        made(&mut history, &if i % 3 == 0 { me() } else { agent() }, t);
    }
    let what = Other {
        kind: "engine switch".into(),
        what: json!({"haze": "relative-contrast"}),
        marks: vec!["captured".into()],
        reaches: Some(Place::Cells(vec![[3, 4, 9]])),
        ..Other::default()
    };
    history.record(&agent(), &what, &say("haze")).unwrap();
    let tried = history.tried(&agent(), &what, &say("more")).unwrap();
    history.undo(&agent(), &number(tried.lines[0])).unwrap();
    history.keep(&me(), "deep", &Say::default()).unwrap();
    let place = Some(Place::Shape(ellipse(0.5, 0.5, 0.1)));
    history.hold(&me(), place, &[], &say("the pits")).unwrap();
    history
        .limit(&me(), "toned", None, &Say::default())
        .unwrap();
    history.undo(&me(), &number(4)).unwrap();
    history.saved().unwrap();
    history.branch(&agent(), "deep").unwrap();
    history.belongs(&me(), "made anew").unwrap();
    history
}

// Ruling 1
#[test]
fn a_slider_put_back_in_an_older_strehl_is_found() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    slide(&mut history, &agent(), |r| r.global.contrast = 5.0);
    let mut disk = worked_on();
    disk.global.shadows = 20.0;
    assert_eq!(history.found(&disk).unwrap(), Some(2));
    disk.global.shadows = 0.0;
    assert_eq!(history.found(&disk).unwrap(), Some(3));
    let now = history.settings(0).unwrap().global;
    assert_eq!((now.shadows, now.contrast), (0.0, 5.0));
    // A build that knows the history writes the file and says so. What it
    // wrote is no change; going back to what lay there before is one.
    history.saved().unwrap();
    history.saved().unwrap();
    assert_eq!(history.last(), 4, "said once");
    let written = history.settings(0).unwrap();
    assert_eq!(history.found(&written).unwrap(), None);
    assert_eq!(history.found(&worked_on()).unwrap(), Some(5));
    assert_eq!(history.settings(0).unwrap(), worked_on());
}

// Ruling 2
#[test]
fn an_undo_is_a_word_and_every_answer_says_what_was_not_seen() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    let step = slide(&mut history, &agent(), |r| r.global.exposure = 0.8);
    let seen = Some(history.last());
    let check = history.check(history.last()).unwrap().to_owned();
    let undo = history.undo(&me(), &number(step)).unwrap().lines[0];
    let after = Say {
        seen,
        seen_check: check.clone(),
        ..Say::default()
    };
    let other = Other {
        kind: "rule".into(),
        reaches: Some(Place::Cells(vec![[1, 1, 2]])),
        ..Other::default()
    };
    let take = Take {
        seen,
        seen_check: check,
        ..Take::default()
    };
    // Whatever the agent does, it is told of the undo.
    let answers = [
        history.keep(&agent(), "so far", &after).unwrap(),
        history.tried(&agent(), &other, &after).unwrap(),
        history.record(&agent(), &other, &after).unwrap(),
        history.undo(&agent(), &take).unwrap(),
        history
            .hold(&agent(), other.reaches.clone(), &[], &after)
            .unwrap(),
        history.let_go(&agent(), &after).unwrap(),
        history.limit(&agent(), "drawn", None, &after).unwrap(),
    ];
    for done in &answers {
        assert_eq!(done.unseen, [undo], "{done:?}");
    }
    // And its next word on the same slider waits, through an undo of the undo
    // too: that brought a value which the agent has not seen.
    let mut settings = history.settings(0).unwrap();
    settings.global.exposure = 0.9;
    let done = history.step(&agent(), &settings, &after).unwrap();
    assert!(done.aside.unwrap().contains("took the same thing back"));
    assert_eq!(history.settings(0).unwrap().global.exposure, 0.3);
    let seen = Say {
        seen: Some(history.last()),
        seen_check: history.check(history.last()).unwrap().into(),
        ..Say::default()
    };
    history.undo(&me(), &number(undo)).unwrap();
    let done = history.step(&agent(), &settings, &seen).unwrap();
    assert!(done.aside.is_some());
    assert_eq!(history.settings(0).unwrap().global.exposure, 0.8);
    // Another slider is free, and the same one too once it has looked.
    settings.global = history.settings(0).unwrap().global;
    settings.global.tint = 4.0;
    let seen = Say {
        from: Some(history.last()),
        from_check: history.check(history.last()).unwrap().into(),
        ..seen
    };
    assert_eq!(
        history.step(&agent(), &settings, &seen).unwrap().aside,
        None
    );
    settings.global.exposure = 0.9;
    let done = history.step(&agent(), &settings, &Say::default());
    assert_eq!(done.unwrap().aside, None);
}

/// The settings that a step was made from, and what its author had been told,
/// are two things.
#[test]
fn a_step_is_measured_from_the_settings_it_was_made_from() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    let seen = Some(history.last());
    let seen_check = history.check(history.last()).unwrap().into();
    slide(&mut history, &me(), |r| r.global.shadows = 7.0);
    let mut settings = history.settings(0).unwrap();
    settings.global.contrast = 3.0;
    let say = Say {
        seen,
        seen_check,
        from: Some(history.last()),
        from_check: history.check(history.last()).unwrap().into(),
        ..Say::default()
    };
    let done = history.step(&agent(), &settings, &say).unwrap();
    assert_eq!((done.aside, done.unseen), (None, vec![1]));
    assert_eq!(history.lines()[2].changes.len(), 1);
    assert_eq!(history.settings(0).unwrap(), settings);
}

// Ruling 3
#[test]
fn a_damaged_line_costs_itself_and_nothing_is_offered() {
    let photo = Photo::new();
    let whole = every_word(&photo);
    let text = photo.text();
    let lines: Vec<&str> = text.lines().collect();
    for spoilt in 0..lines.len() {
        for how in 0..3 {
            let mut other = lines.clone();
            let half = &lines[spoilt][..lines[spoilt].len() / 2];
            other[spoilt] = match how {
                0 => half,
                1 => "not a line",
                _ => "{\"n\":3,\"do\":\"weave\"}",
            };
            let text = other.join("\n") + "\n";
            let (at, mut hurt) = photo.with(text.as_bytes());
            // The last line, cut short, is a power cut only without its line
            // end: then nobody was told of it. With it, it was spoilt later.
            if how == 0 && spoilt + 1 == lines.len() {
                let (_at, torn) = photo.with(text.trim_end().as_bytes());
                assert_eq!((torn.read_only(), torn.torn), (None, 1));
                assert_eq!(hurt.torn, 0);
                // Whole up to its check, it was no power cut either; cut off in
                // its check, or cut and the next write cut too, it was one.
                let spoil = lines[spoilt].replacen("\"by\"", "\"by", 1);
                let before = lines[..spoilt].join("\n");
                let (_at, whole) = photo.with(format!("{before}\n{spoil}").as_bytes());
                assert!(whole.read_only().unwrap().contains("is damaged"));
                let cut = &spoil[..spoil.len() - 1];
                for end in [
                    cut.to_owned(),
                    format!("{half}\n{cut}"),
                    format!("{half}\n\0\0"),
                ] {
                    let (at, mut torn) = photo.with(format!("{before}\n{end}").as_bytes());
                    assert_eq!(torn.read_only(), None, "{end:?}");
                    slide(&mut torn, &me(), |r| r.global.whites = 9.0);
                    assert_eq!(at.open().read_only(), None, "and goes on");
                }
            }
            assert_eq!(hurt.lines().len(), lines.len() - 1, "{spoilt} {how}");
            let why = hurt.read_only().unwrap().to_owned();
            if how == 0 {
                assert!(why.contains(&format!("line {spoilt} is damaged")), "{why}");
            }
            assert!(hurt.offered(0).is_err());
            assert_eq!(hurt.settings(0).is_err(), spoilt == 0, "never made up");
            assert!(hurt.report(0).is_ok());
            assert!(hurt.keep(&me(), "x", &Say::default()).is_err());
            assert_eq!(hurt.found(&Recipe::default()).unwrap(), None);
            // A kept version is whole, or it is refused: never something else.
            match hurt.version("deep") {
                Ok(version) => assert_eq!(version, whole.version("deep").unwrap()),
                Err(_) => assert!(spoilt <= 12 || spoilt == 16, "{spoilt}"),
            }
            assert_eq!(at.text(), text);
        }
    }
}

// Ruling 4
#[test]
fn a_version_outlives_a_new_slider() {
    // A build that had no Tint began this history and kept a version in it.
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    slide(&mut history, &agent(), |r| r.global.contrast = 5.0);
    history.keep(&me(), "deep", &Say::default()).unwrap();
    assert!(history.new_here().is_empty());
    let mut lines = history.lines().to_vec();
    let settings = lines[0].settings.as_mut().unwrap();
    let sliders = settings["global"].as_object_mut().unwrap();
    assert!(sliders.remove("tint").is_some());
    let (_other, older) = photo.with(chained(&lines).as_bytes());
    assert_eq!((older.read_only(), older.noticed()), (None, &[][..]));
    assert_eq!(older.new_here(), ["tint"], "said, and once");
    assert_eq!(older.report(0).unwrap()["new_here"], json!(["tint"]));
    assert_eq!(
        older.version("deep").unwrap(),
        history.version("deep").unwrap()
    );
    let trimmed = whole_settings(&older.version("deep").unwrap()).unwrap();
    let kept = older.lines().iter().find(|l| l.is("keep")).unwrap();
    assert_eq!(kept.state, print(&serde_json::to_vec(&trimmed).unwrap()));

    // The fingerprint is over what differs from neutral, and nothing else is
    // written at its neutral value. Whoever adds a field that is, gives it a
    // `skip_serializing_if`, or this fails: see `NEWER`.
    let mut one = Recipe {
        glints: Some(0.5),
        ..Recipe::default()
    };
    one.regions.push(region("a", ellipse(0.5, 0.5, 0.1)));
    one.heals.push(heal(0.5, 0.5));
    one.key_areas.push(KeyArea::new("a", KeyChoice::Keep));
    one.ground_spots.push(GroundSpot {
        frame: [6, 4],
        origin: [5, 3],
        lit: vec![[0, 0, 1]],
        edge: Vec::new(),
        enabled: true,
    });
    let whole = whole_settings(&one).unwrap();
    let names = |v: &Value| v.as_object().unwrap().keys().cloned().collect::<Vec<_>>();
    assert_eq!(
        names(&whole),
        [
            "glints",
            "global",
            "ground_spots",
            "hdr",
            "heals",
            "key_areas",
            "regions",
            "version"
        ]
    );
    let shape = [
        "adjustments",
        "enabled",
        "feather",
        "id",
        "name",
        "note",
        "shape",
    ];
    assert_eq!(names(&whole["regions"][0]), shape);
    assert_eq!(
        names(&whole["heals"][0]),
        ["center", "radius", "source_offset"]
    );
    assert_eq!(names(&whole["ground_spots"][0]), ["frame", "lit", "origin"]);
    assert_eq!(names(&whole["key_areas"][0]), ["choice", "region"]);
    assert_eq!(settings_from(&whole).unwrap(), one);
}

// Ruling 5
#[test]
fn an_order_reaches_what_it_changes() {
    let mut before = worked_on();
    before.heals = vec![
        heal(0.1, 0.1),
        heal(0.3, 0.3),
        heal(0.305, 0.3),
        heal(0.9, 0.9),
    ];
    let at = |x: f32, y: f32| Place::Shape(ellipse(x, y, 0.001)).cells();
    let mut after = before.clone();
    after.heals.swap(1, 2);
    let far = reach(&before, &after);
    assert!(far.touches(&at(0.3, 0.3)));
    assert!(!far.touches(&at(0.1, 0.1)) && !far.touches(&at(0.9, 0.9)));
    // One taken from between leaves the order of the others.
    after = before.clone();
    after.heals.remove(1);
    assert!(!reach(&before, &after).touches(&at(0.9, 0.9)));

    before.spatial = vec![treatment(Some("shell")), treatment(Some("leg"))];
    after = before.clone();
    after.spatial.reverse();
    assert!(reach(&before, &after).touches(&at(0.5, 0.5)));
    // One of the whole picture changes it everywhere.
    before.spatial = vec![treatment(None), treatment(Some("leg"))];
    after = before.clone();
    after.spatial.reverse();
    assert_eq!(reach(&before, &after), Reach::Everywhere);
    assert_eq!(reach(&before, &before), Reach::Nowhere);
}

// Ruling 6
#[test]
fn a_history_knows_its_photograph() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    slide(&mut history, &agent(), |r| r.global.contrast = 5.0);
    let file = photo.dir.path().join("mask.bin");
    std::fs::write(&file, b"a mask").unwrap();
    let layer = Other {
        kind: "rule".into(),
        files: vec![history.freeze(&file).unwrap()],
        ..Other::default()
    };
    history.record(&agent(), &layer, &Say::default()).unwrap();
    assert!(!photo.text().contains(&*photo.dir.path().to_string_lossy()));
    let put = |name: &str, picture: Option<&[u8]>| {
        let dir = tempfile::tempdir().unwrap();
        let edits = dir.path().join(format!("{name}.strehl-edits.json"));
        if let Some(picture) = picture {
            std::fs::write(dir.path().join(format!("{name}.tiff")), picture).unwrap();
        }
        std::fs::copy(history_path(&photo.edits()), history_path(&edits)).unwrap();
        (dir, edits)
    };
    // Copied and moved with its photograph, also under another name.
    for name in ["made", "beetle"] {
        let (_dir, edits) = put(name, Some(b"a made photograph"));
        let copy = History::open(&edits).unwrap().unwrap();
        assert_eq!((copy.read_only(), copy.noticed()), (None, &[][..]));
    }
    // Alone: nobody can tell, and it says so.
    let (_dir, edits) = put("made", None);
    let alone = History::open(&edits).unwrap().unwrap();
    assert_eq!(alone.read_only(), None);
    assert!(alone.noticed()[0].contains("made.tiff"));

    // Beside another photograph, also one of the same size and name.
    let (_dir, edits) = put("made", Some(b"a made photogravh"));
    let mut strange = History::open(&edits).unwrap().unwrap();
    let says = |h: &History, what: &str| {
        let why = h.read_only().unwrap();
        assert!(why.contains(what), "{why}");
    };
    says(&strange, "made.tiff is not the file that this history was");
    says(&strange, "it has changed since, as by a new render");
    let (_dir, other) = put("beetle", Some(b"a made photogravh"));
    let other = History::open(&other).unwrap().unwrap();
    says(
        &other,
        "written for made.tiff, and the photograph beside it is",
    );
    let own = Recipe::default();
    assert_eq!(strange.found(&own).unwrap(), None);
    assert!(strange.offered(0).is_err() && strange.version("deep").is_err());
    assert!(strange.step(&agent(), &own, &Say::default()).is_err());
    assert!(strange.belongs(&agent(), "").is_err(), "a person's word");
    strange
        .belongs(&me(), "the same frames, merged again")
        .unwrap();
    assert_eq!(strange.read_only(), None);
    slide(&mut strange, &agent(), |r| r.global.contrast = 6.0);
    assert_eq!(History::open(&edits).unwrap().unwrap().read_only(), None);

    // Made anew: a copy that says whose it is now, with the frozen files.
    let new = Photo::new();
    std::fs::write(new.dir.path().join("made.tiff"), b"merged again").unwrap();
    let mut copy = history
        .copy_to(&me(), &new.edits(), "a new render")
        .unwrap();
    assert_eq!(copy.settings(0).unwrap(), history.settings(0).unwrap());
    assert!(copy.thawed(&layer.files[0]).is_ok());
    slide(&mut copy, &me(), |r| r.global.tint = 6.0);
    assert_eq!(new.open().read_only(), None);
    assert!(
        history.copy_to(&me(), &new.edits(), "").is_err(),
        "it has one"
    );
    // A frozen file that is gone here does not keep the steps from going along.
    std::fs::remove_file(history.thawed(&layer.files[0]).unwrap()).unwrap();
    let third = Photo::new();
    let copy = history.copy_to(&me(), &third.edits(), "").unwrap();
    assert_eq!(copy.settings(0).unwrap(), history.settings(0).unwrap());
    assert!(copy.thawed(&layer.files[0]).is_err());

    // Begun without a photograph: here before it came, or somewhere else.
    let (dir, edits) = put("late", None);
    std::fs::remove_file(history_path(&edits)).unwrap();
    History::begin(&edits, &worked_on()).unwrap();
    let open = |edits: &Path| History::open(edits).unwrap().unwrap();
    assert_eq!(open(&edits).read_only(), None);
    std::fs::write(dir.path().join("late.tiff"), b"it came").unwrap();
    says(&open(&edits), "begun here before there was a photograph");
    says(&open(&edits), "whether it is late.tiff's");
    let (_away, moved) = put("late", None);
    std::fs::copy(history_path(&edits), history_path(&moved)).unwrap();
    says(&open(&moved), "begun in another place");

    // A large file is known by pieces of it: also the first and the last bytes.
    let (_dir, edits) = put("made", None);
    let master = edits.with_file_name("made.tiff");
    let mut big = vec![7u8; 3 << 20];
    std::fs::write(&master, &big).unwrap();
    let whose = Whose::of(&edits);
    assert_eq!((whose.name.as_str(), whose.bytes), ("made.tiff", 3 << 20));
    let end = big.len() - 1;
    for at in [0, end] {
        big[at] = 8;
        std::fs::write(&master, &big).unwrap();
        assert_ne!(Whose::of(&edits), whose, "byte {at}");
        big[at] = 7;
    }
}

// Ruling 7
#[test]
fn a_hand_in_the_file_is_noticed_wherever_it_was() {
    let photo = Photo::new();
    let history = every_word(&photo);
    assert_eq!((history.read_only(), history.noticed()), (None, &[][..]));
    let text = photo.text();
    let lines: Vec<String> = text.lines().map(Into::into).collect();
    let last = lines.len() - 1;
    let said = |lines: &[String], wanted: &str| {
        let (other, mut hand) = photo.with((lines.join("\n") + "\n").as_bytes());
        assert_eq!(hand.read_only(), None, "it is its person's: {wanted}");
        let noticed = hand.noticed().join("; ");
        assert!(noticed.contains(wanted), "{noticed:?} for {wanted}");
        assert!(!noticed.contains(';'), "one thing, said once: {noticed}");
        // Work goes on, and it stays said.
        slide(&mut hand, &me(), |r| r.global.whites = 9.0);
        assert_eq!(other.open().noticed(), hand.noticed());
        assert!(hand.offered(0).is_ok());
    };
    for n in 0..=last {
        // One digit of the time: the last line like any other.
        let mut other = lines.clone();
        other[n] = other[n].replacen("\"at\":1", "\"at\":2", 1);
        assert_ne!(other[n], lines[n]);
        said(&other, &format!("line {n}: changed by hand"));
        if (1..last).contains(&n) {
            other = lines.clone();
            other.remove(n);
            said(&other, &format!("line {n} is gone"));
        }
    }
    let mut other = lines.clone();
    other.swap(4, 6);
    said(&other, "another order");
    other = lines.clone();
    other.insert(5, lines[5].clone());
    said(&other, "line 5 stands twice");
    // Written by hand, at the end.
    other = lines.clone();
    other.push(format!(
        "{{\"n\":{},\"at\":1,\"by\":{{\"kind\":\"person\",\"name\":\"me\"}},\"do\":\"step\",\
         \"kind\":\"settings\",\"changes\":[{{\"at\":\"/global/blacks\",\"now\":3.0}}]}}",
        last + 1
    ));
    said(&other, "put in by hand");
    // A line that is whole in itself, from another history of the same length.
    let twin = Photo::new();
    let mut twin_history = twin.begin(&worked_on());
    for _ in 1..5 {
        slide(&mut twin_history, &me(), |r| r.global.tint += 1.0);
    }
    other = lines.clone();
    other[4] = twin.text().lines().nth(4).unwrap().into();
    let (_o, hand) = photo.with((other.join("\n") + "\n").as_bytes());
    assert!(
        hand.noticed()
            .join("; ")
            .contains("written after another line")
    );

    // Not noticed, and the record says so: whole lines gone from the very end.
    let (_o, hand) = photo.with((lines[..last].join("\n") + "\n").as_bytes());
    assert!(hand.noticed().is_empty());
}

/// The form in which part h will cut a line for good.
#[test]
fn a_line_that_was_cut_for_good_keeps_the_chain() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    slide(&mut history, &agent(), |r| r.global.contrast = 5.0);
    slide(&mut history, &agent(), |r| r.global.tint = 3.0);
    history.keep(&me(), "deep", &Say::default()).unwrap();
    let undo = history.undo(&me(), &number(1)).unwrap().lines[0];
    let mut lines: Vec<String> = photo.text().lines().map(Into::into).collect();
    let mut stub = Line::new(&me(), "cut");
    stub.n = 1;
    stub.at = 5;
    stub.stood = history.lines()[1].check.clone();
    stub.prev = history.lines()[1].prev.clone();
    lines[1] = String::from_utf8(written(&mut stub).unwrap()).unwrap();
    let (other, mut cut) = photo.with((lines.join("\n") + "\n").as_bytes());
    assert_eq!((cut.read_only(), cut.noticed()), (None, &[][..]));
    assert!(
        !other.text().contains("contrast\",\"was"),
        "nothing of it is left"
    );
    assert_eq!(cut.settings(0).unwrap(), history.settings(0).unwrap());
    let why = cut.version("deep").unwrap_err().to_string();
    assert!(why.contains("rests on 1, cut out for good"), "{why}");
    let why = cut.undo(&me(), &number(1)).unwrap_err().to_string();
    assert!(why.contains("cut out for good"), "{why}");
    // The undo that named it does nothing more, and work goes on.
    cut.undo(&me(), &number(undo)).unwrap();
    assert_eq!(cut.settings(0).unwrap(), history.settings(0).unwrap());
    slide(&mut cut, &me(), |r| r.global.whites = 9.0);
    assert_eq!(other.open().noticed(), &[][..] as &[String]);
    // A stub that somebody changes is noticed as any other line.
    lines[1] = lines[1].replace("\"at\":5", "\"at\":6");
    let (_o, cut) = photo.with((lines.join("\n") + "\n").as_bytes());
    assert!(cut.noticed()[0].contains("line 1: changed"));
}

/// Thousands of damaged files: none makes the program fall, none is written
/// over, and none that differs is passed over in silence.
#[test]
fn no_damaged_file_makes_it_fall_or_goes_unsaid() {
    let photo = Photo::new();
    let history = every_word(&photo);
    let whole = photo.text().into_bytes();
    let lines: Vec<&[u8]> = whole.split_inclusive(|b| *b == b'\n').collect();
    let starts: Vec<usize> = lines
        .iter()
        .scan(0, |at, l| {
            *at += l.len();
            Some(*at)
        })
        .collect();
    let numbers = [
        "0",
        "1",
        "77",
        "4294967296",
        "9007199254740993",
        "18446744073709551615",
        "-1",
        "1e400",
        "null",
        "[]",
    ];
    let mut seed = 5;
    let (mut closed, mut said, mut same) = (0, 0, 0);
    for round in 0..4000 {
        let mut text = whole.clone();
        let mut r = |n: usize| ((random(&mut seed) * n as f32) as usize).min(n - 1);
        let mut relinked = false;
        match round % 8 {
            // Bytes, one to four of them.
            0 => (0..1 + r(4)).for_each(|_| {
                let at = r(text.len());
                text[at] = r(256) as u8;
            }),
            1 => text.truncate(r(text.len())),
            2 => {
                let (a, b) = (r(text.len()), r(200));
                text.drain(a..(a + b).min(whole.len()));
            }
            3 => {
                let mut other = lines.clone();
                let (a, b) = (r(other.len()), r(other.len()));
                other.swap(a, b);
                other.remove(r(lines.len()));
                text = other.concat();
            }
            4 => {
                let (a, b, at) = (r(text.len()), r(300), r(text.len()));
                let piece = whole[a..(a + b).min(whole.len())].to_vec();
                text.splice(at..at, piece);
            }
            // A number that is another, in a line whose checks fit again: what
            // another build, or a program with a fault, may write.
            _ => {
                relinked = round % 8 > 5;
                let line = r(lines.len());
                let one = String::from_utf8(lines[line].to_vec()).unwrap();
                let digits: Vec<usize> = one
                    .match_indices(|c: char| c.is_ascii_digit())
                    .map(|(i, _)| i)
                    .filter(|i| !one.as_bytes()[i - 1].is_ascii_alphanumeric())
                    .collect();
                let at = digits[r(digits.len())];
                let end = at + one[at..].find(|c: char| !c.is_ascii_digit()).unwrap();
                let number = numbers[r(numbers.len())];
                let mut one = format!("{}{number}{}", &one[..at], &one[end..]);
                if relinked && let Ok(mut line) = serde_json::from_str::<Line>(&one) {
                    one = String::from_utf8(written(&mut line).unwrap()).unwrap() + "\n";
                }
                let mut other: Vec<&[u8]> = lines.clone();
                other[line] = one.as_bytes();
                text = other.concat();
            }
        }
        let other = Photo::new();
        std::fs::write(history_path(&other.edits()), &text).unwrap();
        let Some(mut hurt) = History::open(&other.edits()).unwrap() else {
            assert!(
                !text.contains(&b'\n') || text.trim_ascii().is_empty(),
                "round {round}"
            );
            continue;
        };
        for on in [0, 21, 3, u64::MAX] {
            let _ = (hurt.settings(on), hurt.offered(on), hurt.report(on));
        }
        assert!(hurt.report(0).is_ok(), "round {round}: it can be looked at");
        let _ = (hurt.version("deep"), hurt.new_here());
        // Lines cut off whole at the end cannot be known; all else is said.
        let quiet = hurt.read_only().is_none() && hurt.noticed().is_empty() && hurt.torn == 0;
        let shorter = starts
            .iter()
            .any(|end| whole[..*end].trim_ascii_end() == text.trim_ascii_end());
        assert!(!quiet || shorter || relinked, "round {round} goes unsaid");
        closed += usize::from(hurt.read_only().is_some());
        said += usize::from(!hurt.noticed().is_empty());
        same += usize::from(quiet);
        // Writing waits for the disk each time, so it is tried on some.
        if round % 7 > 0 {
            continue;
        }
        let mut disk = worked_on();
        disk.global.whites = 3.0;
        let _ = hurt.found(&disk);
        let _ = hurt.step(&agent(), &disk, &Say::default());
        let _ = hurt.undo(&me(), &Take::default());
        let _ = hurt.undo(&me(), &number(17));
        let _ = hurt.redo(&me(), 0);
        let _ = hurt.keep(&me(), "after", &Say::default());
        let after = std::fs::read(history_path(&other.edits())).unwrap();
        assert!(after.starts_with(&text), "round {round}: only added to");
    }
    println!("4000 files: {closed} not read whole, {said} with a hand in them, {same} quiet");
    assert!(closed > 1000 && said > 500 && same < 800);
    drop(history);
}

/// `was` is what stood there, not what the author had seen.
#[test]
fn was_is_what_stood_there() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    let seen = Some(history.last());
    let late = Say {
        seen,
        seen_check: history.check(0).unwrap().into(),
        ..Say::default()
    };
    slide(&mut history, &Author::agent("day"), |r| {
        r.global.exposure = 0.5
    });
    let mut settings = worked_on();
    settings.global.exposure = 0.8;
    history
        .step(&Author::agent("night"), &settings, &late)
        .unwrap();
    let change = &history.lines()[2].changes[0];
    let value = |v: &Option<Value>| v.as_ref().unwrap().as_f64().unwrap();
    assert_eq!((value(&change.was), value(&change.now)), (0.5, 0.8));
    assert_eq!(history.lines()[2].words(), "exposure 0.8 (was 0.5)");
    // Found on disk, and set aside, the same.
    let mut disk = worked_on();
    disk.global.exposure = -1.0;
    history.found(&disk).unwrap();
    history
        .step(&Author::agent("night"), &worked_on(), &late)
        .unwrap();
    settings.global.exposure = 0.9;
    let done = history
        .step(&Author::agent("night"), &settings, &late)
        .unwrap();
    assert!(done.aside.is_some());
    for (n, was) in [(3, 0.8), (4, -1.0)] {
        assert_eq!(value(&history.lines()[n].changes[0].was), was, "line {n}");
    }
}

/// The person's undo of a value that an agent's later step sets anyway.
#[test]
fn an_undo_that_shows_nothing_says_why() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    made(
        &mut history,
        &me(),
        &turn(|r| {
            r.global.exposure = 0.5;
            r.global.contrast = 4.0;
        }),
    );
    let step = slide(&mut history, &agent(), |r| r.global.exposure = 0.8);
    let done = history.undo(&me(), &Take::default()).unwrap();
    assert_eq!((done.took, done.same), (vec![1], false));
    let still = Still {
        at: "/global/exposure".into(),
        value: Some(json!(0.8)),
        step,
        by: "agent 1".into(),
    };
    assert_eq!(done.still, [still], "contrast went back, exposure did not");
    let done = history.undo(&me(), &number(step)).unwrap();
    assert!(done.still.is_empty());
}

/// A limit of *toned* leaves the ground black, and what is drawn out.
#[test]
fn what_is_offered_as_toned_keeps_its_black_ground() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    let clear = turn(|r| {
        r.backdrop = Some(Backdrop {
            threshold: 0.05,
            softness: 0.5,
            key: BackdropKey::Dark,
            enabled: true,
            pedestal: 0.0,
        });
        r.ground_spots.push(GroundSpot {
            frame: [600, 400],
            origin: [500, 300],
            lit: vec![[0, 0, 4]],
            edge: Vec::new(),
            enabled: true,
        });
    });
    made(&mut history, &agent(), &clear);
    assert_eq!(history.lines()[1].marks, ["cut to black"]);
    let cover = made(
        &mut history,
        &agent(),
        &turn(|r| r.heals.push(heal(0.6, 0.6))),
    )
    .lines[0];
    history
        .limit(&me(), "toned", None, &Say::default())
        .unwrap();
    let (offered, beyond) = history.offered(0).unwrap();
    assert_eq!(beyond, [cover]);
    assert!(offered.backdrop.is_some() && offered.ground_spots.len() == 1);
    // Every other limit keeps to its own word and those before it.
    for (i, limit) in Mark::ALL.into_iter().enumerate() {
        for (k, mark) in Mark::ALL.into_iter().enumerate() {
            let black = limit == Mark::Toned && mark == Mark::CutToBlack;
            assert_eq!(limit.allows(mark), k <= i || black, "{limit:?} {mark:?}");
        }
    }
}

/// Ten times the lines cost about ten times the look, not fifty.
#[test]
fn the_report_grows_as_the_file_does() {
    let cost = |n: u64| {
        let mut lines = vec![];
        let photo = Photo::new();
        lines.extend(photo.begin(&worked_on()).lines().to_vec());
        for i in 1..=n {
            let mut line = Line::new(&agent(), if i % 5 == 0 { "undo" } else { "step" });
            line.n = i;
            if i % 5 == 0 {
                line.of = vec![i - 1];
            } else {
                line.kind = SETTINGS.into();
                line.took = None;
                line.changes = vec![Change {
                    at: "/global/tint".into(),
                    was: Some(json!(0.0)),
                    now: Some(json!((i % 70) as f64)),
                }];
            }
            lines.push(line);
        }
        let (_other, history) = photo.with(chained(&lines).as_bytes());
        assert_eq!((history.read_only(), history.noticed()), (None, &[][..]));
        let one = |_| {
            let begun = std::time::Instant::now();
            history.report(0).unwrap();
            begun.elapsed()
        };
        (0..3).map(one).min().unwrap()
    };
    let (small, large) = (cost(600), cost(6000));
    let times = large.as_secs_f64() / small.as_secs_f64();
    println!("ten times the lines, {times:.1} times the cost");
    assert!(times < 30.0, "{times}");
}

/// Everything is in the report that a person or an agent asks of it.
#[test]
fn the_report_says_where_what_and_whether_it_is_still_on() {
    let photo = Photo::new();
    let mut history = photo.begin(&Recipe::default());
    slide(&mut history, &agent(), |r| r.global.contrast = 8.0);
    slide(&mut history, &agent(), |r| r.global.tint = 2.0);
    history.keep(&me(), "evening", &Say::default()).unwrap();
    history.undo(&agent(), &Take::default()).unwrap();
    let place = Place::Cells(vec![[128, 64, 128], [129, 64, 192]]);
    history
        .hold(&me(), Some(place), &[], &say("the pits"))
        .unwrap();
    let mut settings = history.settings(0).unwrap();
    settings.global.exposure = 1.0;
    let error = history
        .step(&agent(), &settings, &Say::default())
        .unwrap_err();
    let place = json!([0.125, 0.25, 0.375, 0.25390625]);
    let refusal = history_refusal(&error);
    assert_eq!((&refusal["hold"], &refusal["box"]), (&json!(5), &place));
    let haze = Other {
        kind: "engine switch".into(),
        what: json!({"haze": "relative-contrast"}),
        marks: vec!["captured".into()],
        ..Other::default()
    };
    history.record(&me(), &haze, &say("haze rule")).unwrap();
    let report = history.report(0).unwrap();
    let line = |n: usize| &report["lines"][n];
    assert_eq!((&line(5)["box"], &line(6)["box"]), (&place, &place));
    assert_eq!(line(6)["held"], 5);
    assert_eq!(
        (&line(3)["holds"], &line(3)["off_now"]),
        (&json!([1, 2]), &json!([2]))
    );
    let stands = json!([
        "contrast 8.0",
        "\u{201c}haze rule\u{201d}: engine switch haze relative-contrast"
    ]);
    assert_eq!(report["stands"], stands);
    // The words for settings of every kind.
    let words = |r: &Recipe| {
        let photo = Photo::new();
        photo.begin(r).report(0).unwrap()["stands"].to_string()
    };
    let all = words(&without(&twelve(), None));
    for word in [
        "region eye",
        "cut to black",
        "shadows 25",
        "3 covers",
        "1 cleared dot",
        "glints 0.8",
        "relief 0.4",
        "a frame",
    ] {
        assert!(all.contains(word), "{word}: {all}");
    }
    assert_eq!(words(&Recipe::default()), "[]");
}

/// Also when its checks fit, as those of a program with a fault in it would.
#[test]
fn a_line_names_only_what_was_there_before_it() {
    type Set = fn(&mut Line, u64);
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    for contrast in 1..5 {
        slide(&mut history, &agent(), move |r| {
            r.global.contrast = contrast as f32;
        });
    }
    let ahead: [(&str, Set); 7] = [
        ("from", |l, n| l.from = Some(n)),
        ("group", |l, n| l.group = Some(n)),
        ("took", |l, n| l.took = Some(n)),
        ("held", |l, n| l.held = Some(n)),
        ("on", |l, n| l.on = n),
        ("of", |l, n| l.of = vec![1, n]),
        ("pins", |l, n| l.pins = vec![[1, n]]),
    ];
    for (what, set) in ahead {
        for n in [2, 4, 1 << 50] {
            let mut lines = history.lines().to_vec();
            set(&mut lines[2], n);
            let (_other, read) = photo.with(chained(&lines).as_bytes());
            let why = read.read_only().unwrap_or("nothing");
            assert!(why.contains("line 2"), "{what} {n}: {why}");
            assert!(read.offered(0).is_err(), "{what} {n}");
        }
    }
}

/// Lines gone from the end, and their numbers used again by another hand:
/// whoever saw the old ones is refused, whatever they ask for.
#[test]
fn a_number_that_was_used_again_is_refused() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    for tint in 1..4 {
        slide(&mut history, &agent(), move |r| r.global.tint = tint as f32);
    }
    let (n, handed) = (history.last(), history.settings(0).unwrap());
    let check = history.check(n).unwrap().to_owned();
    let short = photo.text().lines().take(2).collect::<Vec<_>>().join("\n") + "\n";
    let layer = Other {
        kind: "rule".into(),
        ..Other::default()
    };
    for (used, says) in [
        (true, "line 3, the last you knew, is another one now"),
        (false, "is gone"),
    ] {
        let (at, mut now) = photo.with(short.as_bytes());
        if used {
            slide(&mut now, &me(), |r| r.global.exposure = 0.5);
            slide(&mut now, &me(), |r| r.global.whites = 4.0);
        }
        let stands = (now.settings(0).unwrap(), at.text());
        let say = Say {
            seen: Some(n),
            seen_check: check.clone(),
            ..Say::default()
        };
        let from = Say {
            from: say.seen,
            from_check: check.clone(),
            ..Say::default()
        };
        let take = Take {
            seen: say.seen,
            seen_check: check.clone(),
            ..Take::default()
        };
        let mut after = handed.clone();
        after.global.contrast = 7.0;
        let by = agent();
        let refused = [
            now.step(&by, &after, &say),
            now.step(&by, &after, &from),
            now.step(&me(), &after, &say),
            now.record(&by, &layer, &say),
            now.tried(&by, &layer, &say),
            now.undo(&by, &take),
            now.keep(&by, "so far", &say),
            now.hold(&by, Some(Place::Cells(vec![[1, 1, 2]])), &[], &say),
            now.limit(&by, "drawn", None, &say),
        ];
        for (i, refused) in refused.into_iter().enumerate() {
            let why = refused.unwrap_err();
            assert!(why.is::<LookAgain>(), "{i}: {why}");
            assert!(why.to_string().contains(says), "{i}: {why}");
        }
        // Through the door as well, also where nothing would be written.
        for (call, knows) in ["begin", "step", "undo", "keep", "branch", "redo"]
            .into_iter()
            .flat_map(|c| [(c, "seen"), (c, "from")])
        {
            let mut ask = json!({"call": call, "edits": at.edits(), "name": "deep", "by": by,
                "settings": all_settings(&after).unwrap()});
            ask[knows] = n.into();
            ask[format!("{knows}_check")] = check.as_str().into();
            let why = history_refusal(&history_answer(&ask, false).unwrap_err());
            assert_eq!(why["look_again"], true, "{call}: {why}");
        }
        assert_eq!((now.settings(0).unwrap(), at.text()), stands);
        // Whoever looks again goes on, from what stands there.
        let look = history_answer(&json!({"call": "report", "edits": at.edits()}), false).unwrap();
        let mut after = now.settings(0).unwrap();
        after.global.contrast = 7.0;
        let say = Say {
            seen: look["last"].as_u64(),
            seen_check: look["check"].as_str().unwrap().into(),
            ..Say::default()
        };
        assert_eq!(now.step(&by, &after, &say).unwrap().aside, None);
        assert_eq!(now.settings(0).unwrap(), after);
    }
    // Half of it says nothing, whoever gives it and whatever stands there.
    for (n, check) in [(Some(n), ""), (Some(0), ""), (None, check.as_str())] {
        let why = history.saw(n, check).unwrap_err().to_string();
        assert!(
            why.contains("last line you saw and its check, both"),
            "{why}"
        );
    }
    for person in [false, true] {
        let by = if person { me() } else { agent() };
        for call in ["begin", "step", "undo", "keep"] {
            for (knows, value) in [
                ("seen", json!(n)),
                ("from", json!(n)),
                ("seen_check", json!(check)),
            ] {
                let mut ask = json!({"call": call, "edits": photo.edits(), "name": "deep", "by": by,
                    "settings": all_settings(&handed).unwrap()});
                ask[knows] = value;
                let why = history_answer(&ask, person).unwrap_err().to_string();
                assert!(
                    why.contains("last line you saw and its check, both"),
                    "{call} {knows}: {why}"
                );
            }
        }
    }
    // An agent's step without any is refused by the door, of either kind.
    let whole = photo.text();
    let mut ask = json!({"call": "step", "edits": photo.edits(), "by": agent(),
        "settings": all_settings(&worked_on()).unwrap()});
    assert!(history_answer(&ask, false).is_err());
    ask["call"] = "record".into();
    ask["kind"] = "rule".into();
    assert!(history_answer(&ask, false).is_err());
    // Nor does it begin a history where there is none.
    let new = Photo::new();
    ask["edits"] = json!(new.edits());
    assert!(history_answer(&ask, false).is_err());
    assert!(!history_path(&new.edits()).exists());
    assert_eq!(photo.text(), whole);
}
