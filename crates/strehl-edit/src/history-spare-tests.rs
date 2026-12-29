//! The end of a history's file is gone, or the whole of it: that is said, and what was
//! written is there all the same. And a new render, to which the history goes along.
use super::file_tests::{chained, every_word};
use super::layer_tests::{Laid, file, laid, new, of};
use super::mend_tests::{lines, save, shut};
use super::*;
use crate::LayerPlace;

fn spare(photo: &Photo) -> PathBuf {
    history_spare_path(&photo.edits())
}

fn write(photo: &Photo, text: &[u8]) {
    std::fs::write(history_path(&photo.edits()), text).unwrap();
}

fn aside(photo: &Photo) -> Vec<PathBuf> {
    let files = std::fs::read_dir(photo.dir.path()).unwrap();
    let files = files.map(|f| f.unwrap().path());
    files
        .filter(|f| {
            let name = f.file_name().unwrap().to_string_lossy();
            name.contains(".spare.") && *f != spare(photo)
        })
        .collect()
}

/// An agent's step over the place that the person holds in [`every_word`].
fn over_the_hold(history: &mut History) -> Result<Done> {
    let mut settings = history.settings(0).unwrap();
    settings.heals.push(heal(0.5, 0.5));
    history.step(&agent(), &settings, &say("over it"))
}

/// Cut off after every line and in the middle of every line, emptied, filled with zeros,
/// and taken away: what stood stands, the person's hold holds, and it is said, until the
/// person has done something here.
#[test]
fn an_end_that_is_gone_is_said_and_comes_back() {
    let made_of = Photo::new();
    every_word(&made_of).saved().unwrap();
    let whole = made_of.text().into_bytes();
    let text = lines(&whole);
    assert_eq!(std::fs::read(spare(&made_of)).unwrap(), whole);
    let stood = made_of.open();
    let hold = stood
        .lines()
        .iter()
        .rfind(|l| l.is("hold") || l.is("limit"));
    let hold = hold.unwrap().n as usize;
    // What was done, the first line that is lost by it, and what is left.
    let mut cuts: Vec<(String, Option<usize>, Option<Vec<u8>>)> = vec![
        ("emptied".into(), None, Some(Vec::new())),
        ("only zeros".into(), None, Some(vec![0; 4000])),
        (
            "more zeros than it had bytes".into(),
            None,
            Some(vec![0; 2 * whole.len()]),
        ),
        ("taken away".into(), None, None),
    ];
    for n in 0..text.len() - 1 {
        let upto = text[..=n].concat();
        let half = [&upto[..], &text[n + 1][..text[n + 1].len() / 2]].concat();
        let zeros = [&half[..], &[0; 300]].concat();
        let lost = Some(n + 1);
        cuts.push((format!("after line {n}"), lost, Some(upto)));
        cuts.push((format!("in line {}", n + 1), lost, Some(half)));
        cuts.push((format!("zeros in line {}", n + 1), lost, Some(zeros)));
    }
    for (how, lost, first) in cuts {
        let photo = Photo::new();
        std::fs::write(spare(&photo), &whole).unwrap();
        if let Some(first) = &first {
            write(&photo, first);
        }
        let mut history = photo.open();
        assert_eq!(history.lines(), stood.lines(), "{how}");
        assert_eq!(history.read_only(), None, "{how}");
        let said = history.noticed().join("; ");
        assert!(
            said.contains("the end of this history's file was gone"),
            "{how}: {said}"
        );
        let held = said.contains("a hold or a limit of the person's among them");
        assert_eq!(held, lost.is_none_or(|n| n <= hold), "{how}: {said}");
        // Looking writes nothing.
        let now = std::fs::read(history_path(&photo.edits())).ok();
        assert_eq!(now, first, "{how}");
        // Nobody goes over the hold, and with that the file is whole again.
        let why = over_the_hold(&mut history).unwrap_err();
        assert!(
            format!("{why:#}").contains("a place that the person holds"),
            "{how}: {why:#}"
        );
        assert!(photo.text().as_bytes().starts_with(&whole), "{how}");
        assert!(
            !photo.text().contains('\0'),
            "{how}: zeros behind what is back"
        );
        assert_eq!(
            std::fs::read(spare(&photo)).unwrap(),
            photo.text().as_bytes(),
            "{how}"
        );
        let mut again = photo.open();
        assert_eq!(
            again.settings(0).unwrap(),
            stood.settings(0).unwrap(),
            "{how}"
        );
        let said = again.noticed().join("; ");
        assert!(
            said.contains("is back from its second copy"),
            "{how}: {said}"
        );
        made(&mut again, &me(), &turn(|r| r.global.whites = 9.0));
        let last = photo.open();
        assert_eq!(last.noticed(), &[] as &[String], "{how}");
        let told = last
            .lines()
            .iter()
            .filter(|l| l.name.contains("second copy"));
        assert_eq!(told.count(), 1, "{how}: the list keeps it");
    }
}

/// The second copy was cut off too, in its last line or at the very end of it: every line
/// that it has whole is back, and what is added stands on a line of its own.
#[test]
fn a_second_copy_that_was_cut_itself_gives_what_it_has() {
    let made_of = Photo::new();
    every_word(&made_of).saved().unwrap();
    let whole = made_of.text().into_bytes();
    let last = lines(&whole).pop().unwrap().len();
    for (how, gone, lost) in [
        ("no last line end", 1, 0),
        ("half a line", last / 2, 1),
        ("a letter of the last line", last - 1, 1),
    ] {
        let photo = Photo::new();
        write(&photo, &lines(&whole)[..3].concat());
        std::fs::write(spare(&photo), &whole[..whole.len() - gone]).unwrap();
        let mut history = photo.open();
        assert_eq!(history.last() + lost, made_of.open().last(), "{how}");
        made(&mut history, &me(), &turn(|r| r.global.whites = 9.0));
        let again = photo.open();
        assert_eq!(again.read_only(), None, "{how}");
        assert_eq!((again.last(), again.torn), (history.last(), 0), "{how}");
        for (n, line) in lines(photo.text().as_bytes()).iter().enumerate() {
            let line: Line = serde_json::from_slice(line).unwrap_or_else(|e| panic!("{how}: {e}"));
            assert_eq!(line.n, n as u64, "{how}");
        }
        assert_eq!(
            std::fs::read(spare(&photo)).unwrap(),
            photo.text().as_bytes(),
            "{how}"
        );
    }
}

/// The first file was not there when it was looked for, and another program began it
/// before the second copy was read: nothing is gone.
#[test]
fn a_history_that_was_begun_in_between_has_lost_nothing() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    made(&mut history, &me(), &turn(|r| r.global.tint = 1.0));
    let read = History::read_beside(&photo.edits(), None).unwrap().unwrap();
    assert!(!read.lost_its_end());
    assert_eq!((read.noticed(), read.last()), (&[] as &[String], 1));
}

/// Both files are gone and nobody looked on: where something else that a history left lies
/// there still, the next opening says it, and what is begun then says it for good.
#[test]
fn both_files_gone_is_said_where_something_of_it_lies_there_still() {
    let gone = |photo: &Photo, emptied: bool| {
        for file in [history_path(&photo.edits()), spare(photo)] {
            match emptied {
                true => std::fs::write(file, b"").unwrap(),
                false => std::fs::remove_file(file).unwrap(),
            }
        }
        assert!(History::open(&photo.edits()).unwrap().is_none());
    };
    for emptied in [false, true] {
        // The pixels of a layer.
        let Laid { photo, .. } = laid();
        assert_eq!(history_is_gone(&photo.edits()), None);
        save(&photo.edits(), &worked_on());
        gone(&photo, emptied);
        let said = history_is_gone(&photo.edits()).unwrap();
        assert!(
            said.contains("The history of this photograph is gone"),
            "{said}"
        );
        assert!(said.contains("made.strehl-history lies there."), "{said}");
        let ask = json!({"call": "report", "edits": photo.edits()});
        let got = door::no_history(&photo.edits(), false);
        assert_eq!(
            (&got["none"], &got["noticed"][0]),
            (&json!(true), &json!(said))
        );
        assert_eq!(
            history_answer(&ask, true).unwrap(),
            json!({"none": true}),
            "off"
        );
        let mut history = photo.begin(&worked_on());
        made(&mut history, &me(), &turn(|r| r.global.tint = 1.0));
        assert_eq!(photo.open().noticed(), [said]);
        assert_eq!(history_is_gone(&photo.edits()), None, "it has one");
    }
    // Emptied, the second file shows it by itself.
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    made(&mut history, &me(), &turn(|r| r.global.tint = 1.0));
    let whole = photo.text();
    gone(&photo, true);
    let said = history_is_gone(&photo.edits()).unwrap();
    assert!(
        said.contains("made.strehl-history.spare.jsonl lies there."),
        "{said}"
    );
    write(&photo, whole.as_bytes());
    // What a person's shutting out kept.
    let mut text = lines(photo.text().as_bytes());
    text[1] = b"spoilt\n".to_vec();
    write(&photo, &text.concat());
    let kept = shut(&mut photo.open(), &photo.edits()).unwrap().kept_as;
    gone(&photo, false);
    let said = history_is_gone(&photo.edits()).unwrap();
    assert!(said.contains(&kept), "{said}");
}

/// The files are there, and no line in them is whole: a piece of the first line, the zeros of
/// a power cut, or blank lines. An agent went in then, and nobody was told.
#[test]
fn files_without_a_whole_line_are_a_history_that_is_gone() {
    let piece = |photo: &Photo| {
        let first = lines(photo.text().as_bytes())[0].clone();
        first[..first.len() / 2].to_vec()
    };
    for (what, text) in [
        ("a piece", None),
        ("a tiny piece", Some(&b"{\"n\":0,"[..])),
        ("zeros", Some(&[0; 500][..])),
        ("blank lines", Some(&b"\n\n"[..])),
    ] {
        // What the first file has, and what the second.
        for (first, second) in [
            (true, Some(true)),
            (true, Some(false)),
            (true, None),
            (false, Some(true)),
        ] {
            let how = format!("{what}, {first}, {second:?}");
            let Laid { photo, .. } = laid();
            save(&photo.edits(), &worked_on());
            let text = text.map_or_else(|| piece(&photo), <[u8]>::to_vec);
            match first {
                true => write(&photo, &text),
                false => std::fs::remove_file(history_path(&photo.edits())).unwrap(),
            }
            match second {
                Some(full) => {
                    std::fs::write(spare(&photo), if full { &text[..] } else { b"" }).unwrap();
                }
                None => std::fs::remove_file(spare(&photo)).unwrap(),
            }
            assert!(History::open(&photo.edits()).unwrap().is_none(), "{how}");
            let said = history_is_gone(&photo.edits()).expect(&how);
            let open = "gone, or was cut off as it began: its file has no whole line";
            assert_eq!(said.contains(open), second.is_none(), "{how}: {said}");
            assert!(
                said.starts_with("The history of this photograph is gone")
                    && said.contains("no whole line") | said.contains("neither of its two files")
                    && said.contains("made.strehl-history lies there."),
                "{how}: {said}"
            );
            let got = door::no_history(&photo.edits(), false);
            assert_eq!(got["noticed"][0], json!(said), "{how}");
            // What is begun then says it for good, also when its first step is refused.
            photo.begin(&worked_on());
            History::take_back_a_beginning(&photo.edits()).unwrap();
            let mut history = photo.begin(&worked_on());
            made(&mut history, &agent(), &turn(|r| r.global.tint = 1.0));
            assert_eq!(photo.open().noticed(), [said], "{how}");
            assert_eq!(history_is_gone(&photo.edits()), None, "{how}: it has one");
        }
    }
    // A beginning that was broken off, and nothing else that a history leaves.
    let begun = Photo::new();
    begun.begin(&worked_on());
    write(&begun, &piece(&begun));
    std::fs::remove_file(spare(&begun)).unwrap();
    assert_eq!(history_is_gone(&begun.edits()), None);
    // One that cannot be read whole is there, and says so itself.
    let Laid { photo, .. } = laid();
    let text = lines(photo.text().as_bytes());
    write(&photo, &[&b"spoilt\n"[..], &text[1]].concat());
    assert!(photo.open().read_only().is_some());
    assert_eq!(history_is_gone(&photo.edits()), None);
}

/// And where nothing was lost it is never said.
#[test]
fn a_photograph_that_lost_nothing_is_never_told_that_its_history_is_gone() {
    // One that never had any, beside another that has.
    let Laid { photo, .. } = laid();
    save(&photo.edits(), &worked_on());
    let beside = photo.edits().with_file_name("another.strehl-edits.json");
    assert_ne!(beside, photo.edits());
    save(&beside, &worked_on());
    assert_eq!(history_is_gone(&beside), None);
    // A copy of the picture and its settings alone.
    let copy = Photo::new();
    std::fs::copy(photo.edits(), copy.edits()).unwrap();
    assert_eq!(history_is_gone(&copy.edits()), None);
    // A first step that was refused: its file was kept already, and the beginning was taken
    // back.
    let refused = Photo::new();
    let history = refused.begin(&worked_on());
    history.freeze(&photo.edits()).unwrap();
    History::take_back_a_beginning(&refused.edits()).unwrap();
    assert!(history_files_path(&refused.edits()).is_dir());
    assert_eq!(history_is_gone(&refused.edits()), None);
    let mut begun = refused.begin(&worked_on());
    made(&mut begun, &me(), &turn(|r| r.global.tint = 1.0));
    assert_eq!(refused.open().noticed(), &[] as &[String]);
    // Where the setting is off a history begins as it did.
    std::fs::remove_file(history_path(&photo.edits())).unwrap();
    std::fs::remove_file(spare(&photo)).unwrap();
    let off = History::begin_as(&photo.edits(), &worked_on(), true, "").unwrap();
    assert_eq!(off.lines()[0].why, "");
}

/// Through the door, where an agent asks: it is told, and goes on from what stands.
#[test]
fn whoever_asks_for_an_emptied_history_is_told() {
    let photo = Photo::new();
    save(&photo.edits(), &worked_on());
    let mut history = photo.begin(&worked_on());
    made(&mut history, &me(), &turn(|r| r.global.tint = 3.0));
    save(&photo.edits(), &history.settings(0).unwrap());
    write(&photo, b"");
    let ask =
        json!({"call": "begin", "edits": photo.edits(), "by": {"kind": "agent", "name": "a"}});
    let got = history_answer(&ask, false).unwrap();
    assert_eq!(got["settings"]["global"]["tint"], json!(3.0));
    assert!(got["noticed"].to_string().contains("second copy"), "{got}");
}

/// The first went on after the loss, by a program that knows no second copy. It counts;
/// what was lost is kept beside it, and that is said.
#[test]
fn lines_that_were_written_over_are_kept_aside() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    made(&mut history, &agent(), &turn(|r| r.global.contrast = 5.0));
    let short = photo.text();
    let place = Some(Place::Shape(ellipse(0.5, 0.5, 0.1)));
    history.hold(&me(), place, &[], &say("the pits")).unwrap();
    made(&mut history, &me(), &turn(|r| r.global.tint = 5.0));
    let long = photo.text();
    let (other, mut elsewhere) = photo.with(short.as_bytes());
    made(&mut elsewhere, &agent(), &turn(|r| r.global.whites = 7.0));
    write(&photo, other.text().as_bytes());

    let mut history = photo.open();
    let said = history.noticed().join("; ");
    assert!(said.contains("lines 2, 3, a hold or a limit"), "{said}");
    assert_eq!(history.settings(0).unwrap().global.whites, 7.0);
    assert!(aside(&photo).is_empty(), "looking moves nothing");
    made(&mut history, &agent(), &turn(|r| r.global.shadows = 4.0));
    let [kept] = &aside(&photo)[..] else {
        panic!("{:?}", aside(&photo))
    };
    assert_eq!(std::fs::read_to_string(kept).unwrap(), long);
    let again = photo.open();
    let said = again.noticed().join("; ");
    assert!(
        said.contains("were written over, and are kept in"),
        "{said}"
    );
    assert!(
        said.contains(&*kept.file_name().unwrap().to_string_lossy()),
        "{said}"
    );
    assert_eq!(
        std::fs::read(spare(&photo)).unwrap(),
        photo.text().as_bytes()
    );

    // Where the setting is off, both stay as they are.
    let (off, mut there) = photo.with(other.text().as_bytes());
    std::fs::write(spare(&off), &long).unwrap();
    there.as_before = true;
    made(&mut there, &agent(), &turn(|r| r.global.shadows = 4.0));
    assert_eq!((there.last(), aside(&off).len()), (3, 0));
    assert_eq!(std::fs::read_to_string(spare(&off)).unwrap(), long);
    // Nor is the second one moved while the first is damaged: its person sees to that first.
    let mut text = lines(other.text().as_bytes());
    text[1] = b"spoilt\n".to_vec();
    write(&off, &text.concat());
    let mut there = off.open();
    let settings = there.settings(0).unwrap();
    assert!(there.read_only().is_some());
    there.step(&agent(), &settings, &say("")).unwrap_err();
    assert!(aside(&off).is_empty());

    // A line that a hand has changed is no loss: the first counts, and nothing is said of
    // a second copy.
    let changed = photo.text().replacen("\"contrast\"", "\"contrast\" ", 1);
    write(&photo, changed.as_bytes());
    let mut history = photo.open();
    let copies = |h: &History| {
        h.noticed()
            .iter()
            .filter(|n| n.contains("second copy of"))
            .count()
    };
    assert_eq!(copies(&history), 0, "{:?}", history.noticed());
    made(&mut history, &me(), &turn(|r| r.global.tint = 1.0));
    assert_eq!(aside(&photo).len(), 1);
    assert_eq!(
        std::fs::read(spare(&photo)).unwrap(),
        photo.text().as_bytes()
    );
}

/// A second copy that is behind, cut off or not there is made good by the next line. Where
/// the setting is off none is begun, and one that is there is kept as it should be.
#[test]
fn the_second_copy_follows() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    made(&mut history, &me(), &turn(|r| r.global.tint = 1.0));
    let text = photo.text().into_bytes();
    let behind = [&text[..text.len() / 2], &text[..text.len() - 7], b""];
    for behind in behind {
        std::fs::write(spare(&photo), behind).unwrap();
        assert_eq!(photo.open().noticed(), &[] as &[String]);
        made(&mut history, &me(), &turn(|r| r.global.tint += 1.0));
        assert_eq!(
            std::fs::read(spare(&photo)).unwrap(),
            photo.text().as_bytes()
        );
    }
    std::fs::remove_file(spare(&photo)).unwrap();
    history.as_before = true;
    made(&mut history, &me(), &turn(|r| r.global.tint = 9.0));
    assert!(!spare(&photo).exists(), "off, none is begun");
    std::fs::write(spare(&photo), photo.text()).unwrap();
    made(&mut history, &me(), &turn(|r| r.global.tint = 8.0));
    assert_eq!(
        std::fs::read(spare(&photo)).unwrap(),
        photo.text().as_bytes()
    );

    // Through the door, as the bench asks: a test runs without the setting.
    let photo = Photo::new();
    save(&photo.edits(), &worked_on());
    let ask = json!({"call": "keep", "name": "deep", "edits": photo.edits()});
    history_answer(&ask, true).unwrap();
    assert!(photo.open().last() == 1 && !spare(&photo).exists());
    // Nor by a person who shuts out a damaged line there.
    let more = json!({"call": "keep", "name": "deeper", "edits": photo.edits()});
    history_answer(&more, true).unwrap();
    let mut text = lines(photo.text().as_bytes());
    let half = text[1].len() / 2;
    text[1][half] = b'\n';
    write(&photo, &text.concat());
    let shut_out = json!({"call": "shut out", "edits": photo.edits()});
    let done = history_answer(&shut_out, true).unwrap();
    assert_eq!(done["shut_out"]["lines"], json!([1]));
    assert!(photo.open().read_only().is_none() && !spare(&photo).exists());
    // And a beginning that is taken back takes its second copy along.
    let photo = Photo::new();
    photo.begin(&worked_on());
    assert!(spare(&photo).exists());
    History::take_back_a_beginning(&photo.edits()).unwrap();
    assert!(!spare(&photo).exists() && History::open(&photo.edits()).unwrap().is_none());
}

/// A damaged line that the second copy has is put back as it was, a hold with it; the one
/// that it has not is shut out, and what it had besides is kept.
#[test]
fn a_damaged_line_comes_back_from_the_second_copy() {
    let photo = Photo::new();
    let mut history = every_word(&photo);
    history.saved().unwrap();
    let stands = history.settings(0).unwrap();
    save(&photo.edits(), &stands);
    let whole = photo.text().into_bytes();
    let stood = history.lines().to_vec();
    let hold = history.lines().iter().find(|l| l.is("hold")).unwrap().n;
    let mut text = lines(&whole);
    for n in [hold, 2] {
        let line = &mut text[n as usize];
        let half = line.len() / 2;
        line[half] = b'\n';
    }
    write(&photo, &text.concat());
    let mut history = photo.open();
    assert!(history.read_only().is_some() && over_the_hold(&mut history).is_err());
    let done = shut(&mut history, &photo.edits()).unwrap();
    assert_eq!(
        (&done.put_back[..], &done.lines[..]),
        (&[2, hold][..], &[][..])
    );
    assert!(
        done.said[1].contains("is back as it was"),
        "{:?}",
        done.said
    );
    assert_eq!(photo.text().as_bytes(), whole);
    let why = over_the_hold(&mut photo.open()).unwrap_err();
    assert!(format!("{why:#}").contains("the person holds"), "{why:#}");

    // A piece of the hold before or after the whole line is no loss, where another line is
    // damaged.
    for at in [hold, hold + 1] {
        for long in [60, 100, 150] {
            let mut text = lines(&whole);
            text[2] = b"spoilt\n".to_vec();
            let mut piece = text[hold as usize][..long].to_vec();
            piece.push(b'\n');
            text.insert(at as usize, piece);
            write(&photo, &text.concat());
            std::fs::remove_file(spare(&photo)).unwrap();
            let done = shut(&mut photo.open(), &photo.edits()).unwrap();
            assert_eq!((&done.put_back[..], &done.lines[..]), (&[][..], &[2][..]));
            let said = done.said.join("; ");
            let piece = said.contains("a piece of line 17, which stands whole");
            assert_eq!(piece, at > hold, "{long} {said}");
            assert_eq!(said.matches("set it again").count(), 1, "line 2: {said}");
            assert!(over_the_hold(&mut photo.open()).is_err());
        }
    }
    std::fs::write(spare(&photo), &whole).unwrap();

    // Nor one that only one of its neighbours was written with. First, the line before is
    // another than it was written after; then the line after is another's.
    let mut before = stood.clone();
    before[1].name = "another".into();
    let mut text = lines(&whole);
    text[1] = lines(chained(&before).as_bytes())[1].clone();
    text[2] = b"spoilt\n".to_vec();
    let mut itself = stood.clone();
    itself[2].name = "another".into();
    let mut spoilt = lines(&whole);
    spoilt[2] = b"spoilt\n".to_vec();
    let another = chained(&itself).into_bytes();
    for (how, first, second) in [("before", &text, &whole), ("after", &spoilt, &another)] {
        write(&photo, &first.concat());
        std::fs::write(spare(&photo), second).unwrap();
        let done = shut(&mut photo.open(), &photo.edits()).unwrap();
        assert_eq!(
            (&done.put_back[..], &done.lines[..]),
            (&[][..], &[2][..]),
            "{how}"
        );
        for file in aside(&photo) {
            std::fs::remove_file(file).unwrap();
        }
    }
    std::fs::write(spare(&photo), &whole).unwrap();

    // One that was shut out where no second copy was kept is not missed afterwards.
    let mut text = lines(&whole);
    text[2] = b"spoilt\n".to_vec();
    write(&photo, &text.concat());
    let kept = std::fs::read(spare(&photo)).unwrap();
    std::fs::remove_file(spare(&photo)).unwrap();
    shut(&mut photo.open(), &photo.edits()).unwrap();
    std::fs::write(spare(&photo), kept).unwrap();
    let said = photo.open().noticed().join("; ");
    assert!(!said.contains("second copy of"), "{said}");

    // Another line of that number in the second copy is not this one.
    let mut other = photo.open().lines().to_vec();
    other[1].name = "another".into();
    let mut text = lines(&whole);
    text[2] = b"spoilt\n".to_vec();
    write(&photo, &text.concat());
    std::fs::write(spare(&photo), chained(&other)).unwrap();
    let mut history = photo.open();
    let done = shut(&mut history, &photo.edits()).unwrap();
    assert_eq!((&done.put_back[..], &done.lines[..]), (&[][..], &[2][..]));
    assert_eq!(aside(&photo).len(), 1);
    assert!(
        done.said.last().unwrap().contains("is kept in"),
        "{:?}",
        done.said
    );
    assert_eq!(
        std::fs::read(spare(&photo)).unwrap(),
        photo.text().as_bytes()
    );
    assert_eq!(photo.open().noticed(), &[] as &[String]);
}

/// The program ended after the settings file named the layer and before its line: the layer
/// was asked for, and it is laid. One that was refused, or taken off, is not.
#[test]
fn a_layer_that_was_not_written_down_is_laid() {
    let Laid { photo, history } = laid();
    let named = read_settings(&photo.edits()).unwrap().unwrap();
    assert_eq!(named.layers.len(), 1);
    let first = lines(photo.text().as_bytes())[0].clone();
    write(&photo, &first);
    std::fs::write(spare(&photo), &first).unwrap();
    let mut again = photo.open();
    assert!(of(&again).is_empty());
    again.found(&named).unwrap();
    let said = again.noticed().join("; ");
    assert!(said.contains("names a layer that no line has"), "{said}");
    let now = photo.open().settings(0).unwrap().layers;
    let (was, now) = (&history.settings(0).unwrap().layers[0], &now[0]);
    assert_eq!((&was.sha256, &was.marks), (&now.sha256, &now.marks));
    assert_eq!(photo.open().found(&named).unwrap(), None);
    assert_eq!(photo.open().last(), 1, "once");

    // Off: the settings that still name it lay nothing.
    again.undo(&me(), &number(1)).unwrap();
    again.found(&named).unwrap();
    assert!(of(&again).is_empty() && of(&photo.open()).is_empty());
    // Nor does a history of a place where the setting is off.
    write(&photo, &first);
    std::fs::write(spare(&photo), &first).unwrap();
    let mut off = photo.open();
    off.as_before = true;
    off.found(&named).unwrap();
    assert!(of(&off).is_empty());
}

/// A new render in a place of its own: holds, limits and versions go along, the layers are
/// off, and the settings are what it was asked for with.
#[test]
fn a_new_render_takes_the_history_along() {
    let Laid { photo, mut history } = laid();
    let place = Some(Place::Shape(ellipse(0.5, 0.5, 0.1)));
    history.hold(&me(), place, &[], &say("the pits")).unwrap();
    history.keep(&me(), "deep", &Say::default()).unwrap();
    history.saved().unwrap();
    let mut asked = history.settings(0).unwrap();
    asked.layers.clear();
    let asked = asked.numbered();
    // While it runs, the person goes on.
    made(&mut history, &me(), &turn(|r| r.global.tint = 8.0));
    let before = photo.text();
    let new_place = || {
        let new = Photo::new();
        crate::save_linear_tiff(&new.dir.path().join("made.tiff"), &layer_tests::plain(0.2))
            .unwrap();
        save(&new.edits(), &asked);
        new
    };
    let new = new_place();
    history_for_a_new_render(&photo.edits(), &new.edits()).unwrap();
    assert_eq!(photo.text(), before, "the old place is as it was");
    let mut there = new.open();
    assert_eq!((there.read_only(), there.noticed()), (None, &[][..]));
    assert_eq!(there.settings(0).unwrap(), asked);
    assert_eq!(there.found(&asked).unwrap(), None);
    let why = over_the_hold(&mut there).unwrap_err();
    assert!(format!("{why:#}").contains("the person holds"), "{why:#}");
    assert!(there.version("deep").is_ok());
    assert_eq!(std::fs::read(spare(&new)).unwrap(), new.text().as_bytes());
    // A Strehl without a history puts back there what stood in the old place: a change.
    let mut back = asked.clone();
    back.global.tint = 8.0;
    assert!(new.open().found(&back).unwrap().is_some());
    there = new.open();
    // The person may switch the layer on: its pixels are there, and it is said of what
    // picture they are.
    let undo = there.lines().iter().rfind(|l| l.is("undo")).unwrap().n;
    there.undo(&me(), &number(undo)).unwrap();
    let mut now = there.settings(0).unwrap();
    assert_eq!(now.layers.len(), 1);
    there.read_layers(&mut now);
    assert!(now.layers_not_shown().is_empty());
    assert_eq!(there.layers_of_an_earlier_master(), [1]);
    // It has one now, and nobody writes over it.
    let text = new.text();
    history_for_a_new_render(&photo.edits(), &new.edits()).unwrap_err();
    assert_eq!(new.text(), text);

    // One that has lost its end goes along whole.
    let short = lines(before.as_bytes())[..2].concat();
    write(&photo, &short);
    let new = new_place();
    history_for_a_new_render(&photo.edits(), &new.edits()).unwrap();
    assert!(over_the_hold(&mut new.open()).is_err());
    write(&photo, before.as_bytes());

    // Its files find no place: what is held is held all the same.
    let new = new_place();
    let files = photo.open().files.file_name().unwrap().to_owned();
    std::fs::write(new.dir.path().join(files), "in the way").unwrap();
    history_for_a_new_render(&photo.edits(), &new.edits()).unwrap();
    assert!(over_the_hold(&mut new.open()).is_err());
    let said = new.open().noticed().join("; ");
    assert!(said.contains("(step 1) did not come along"), "{said}");

    // One that cannot be read whole stays, and the new place says so for good.
    let mut text = lines(photo.text().as_bytes());
    text[2] = b"spoilt\n".to_vec();
    write(&photo, &text.concat());
    let new = new_place();
    history_for_a_new_render(&photo.edits(), &new.edits()).unwrap();
    let mut there = new.open();
    made(&mut there, &me(), &turn(|r| r.global.tint = 1.0));
    let said = new.open().noticed().join("; ");
    assert!(
        said.contains("did not come along") && said.contains("cannot be read whole"),
        "{said}"
    );
    // And without a history there is none.
    let (none, new) = (Photo::new(), new_place());
    history_for_a_new_render(&none.edits(), &new.edits()).unwrap();
    assert!(!history_path(&new.edits()).exists() && !spare(&new).exists());
}

/// The new place's picture comes from an agent's file as well as from the desktop: a layer
/// that is laid there is of that picture.
#[test]
fn a_layer_of_the_new_place_is_of_its_own_picture() {
    let Laid { photo, history: _ } = laid();
    let new_one = Photo::new();
    crate::save_linear_tiff(
        &new_one.dir.path().join("made.tiff"),
        &layer_tests::plain(0.2),
    )
    .unwrap();
    crate::allow_layers(new_one.dir.path(), true).unwrap();
    save(&new_one.edits(), &worked_on());
    history_for_a_new_render(&photo.edits(), &new_one.edits()).unwrap();
    let mut there = new_one.open();
    let light = file(
        &new_one,
        "m",
        [600, 300],
        LayerPlace::Before,
        [300, 0, 360, 60],
    );
    let laid = there.layer(&agent(), &new(light), &say("")).unwrap().lines[0];
    assert_eq!(of(&there), [laid.to_string()]);
    assert_eq!(there.layers_of_an_earlier_master(), [] as [u64; 0]);
}

/// A line lands in both files while somebody reads: that is no loss, and nobody says so.
#[test]
fn a_reader_beside_a_writer_never_says_that_lines_are_gone() {
    let photo = Photo::new();
    photo.begin(&worked_on());
    let edits = photo.edits();
    let writer = std::thread::spawn(move || {
        let mut history = History::open(&edits).unwrap().unwrap();
        for i in 0..150 {
            made(
                &mut history,
                &agent(),
                &turn(move |r| r.global.contrast = i as f32 / 2.0),
            );
        }
    });
    let mut looks = 0;
    while !writer.is_finished() {
        let Ok(Some(history)) = History::open(&photo.edits()) else {
            continue; // it waited for the lock in vain
        };
        assert!(!history.lost_its_end(), "{:?}", history.noticed());
        looks += 1;
    }
    writer.join().unwrap();
    assert!(looks > 20, "{looks}");
}

/// That is so because the reader has the first file until it has looked into the second one
/// too. A long file, so that this takes a while: somebody else gets the file near its end,
/// and not when only its text is read. A busy machine may blur that once, not three times.
#[test]
fn a_reader_has_the_file_until_it_has_read_both() {
    let photo = Photo::new();
    photo.begin(&worked_on());
    let mut text = photo.text();
    text.push_str(&"{\"strange\":1}\n".repeat(20_000));
    std::fs::write(history_path(&photo.edits()), text).unwrap();
    let tried = || {
        let other = File::open(history_path(&photo.edits())).unwrap();
        let begun = std::time::Instant::now();
        std::thread::scope(|all| {
            let reads = all.spawn(|| {
                photo.open();
                begun.elapsed()
            });
            let mut kept_out = false;
            let free = loop {
                match other.try_lock() {
                    Ok(()) if kept_out => break begun.elapsed(),
                    Ok(()) => other.unlock().unwrap(),
                    Err(_) => kept_out = true,
                }
                assert!(kept_out || !reads.is_finished(), "it was never locked");
            };
            drop(other);
            (free, reads.join().unwrap())
        })
    };
    let all: Vec<_> = (0..3).map(|_| tried()).collect();
    assert!(all.iter().any(|(free, read)| *free * 2 > *read), "{all:?}");
}

/// Both files were lost, and an agent goes on from the line that it saw last: it is refused,
/// and what it began is not taken back, for that begins with the word of the loss.
#[test]
fn a_refused_first_step_does_not_wipe_out_that_the_history_is_gone() {
    for steps in 1..3 {
        let Laid { photo, .. } = laid();
        save(&photo.edits(), &worked_on());
        std::fs::remove_file(history_path(&photo.edits())).unwrap();
        std::fs::remove_file(spare(&photo)).unwrap();
        let said = history_is_gone(&photo.edits()).unwrap();
        for _ in 0..steps {
            photo.begin(&worked_on());
            History::take_back_a_beginning(&photo.edits()).unwrap();
        }
        let word = |photo: &Photo| match History::open(&photo.edits()).unwrap() {
            Some(history) => history.noticed().to_vec(),
            None => history_is_gone(&photo.edits()).into_iter().collect(),
        };
        assert_eq!(word(&photo), std::slice::from_ref(&said));
        // It stays, also when an agent's step went in and a person has gone on.
        let mut history = photo.begin(&worked_on());
        made(&mut history, &agent(), &turn(|r| r.global.tint = 1.0));
        made(&mut history, &me(), &turn(|r| r.global.tint = 2.0));
        assert_eq!(word(&photo), [said]);
    }
    // Nor what a new render says of the history that did not come along.
    let photo = Photo::new();
    let said = format!("{} did not come along", render::NOT_ALONG);
    History::begin_as(&photo.edits(), &worked_on(), false, &said).unwrap();
    History::take_back_a_beginning(&photo.edits()).unwrap();
    assert_eq!(photo.open().noticed(), [said]);
}

/// A beginning that is broken off before its first line is there leaves the word as well:
/// from the moment that the first file is there, the second is.
#[test]
fn a_beginning_that_is_broken_off_does_not_wipe_out_that_the_history_is_gone() {
    let Laid { photo, .. } = laid();
    save(&photo.edits(), &worked_on());
    for _ in 0..20 {
        for file in [history_path(&photo.edits()), spare(&photo)] {
            std::fs::remove_file(file).unwrap();
        }
        let (first, second) = (history_path(&photo.edits()), spare(&photo));
        let looks = std::thread::spawn(move || {
            while !first.exists() {
                std::hint::spin_loop();
            }
            second.exists()
        });
        photo.begin(&worked_on());
        assert!(looks.join().unwrap());
    }
}

/// A new render to which the pixels of one layer came and those of the other did not: the
/// history came along, so what is held is held, and it says which.
#[test]
fn a_new_render_says_which_layers_came_along() {
    let Laid { photo, mut history } = laid();
    let second = file(
        &photo,
        "m",
        [600, 300],
        LayerPlace::Before,
        [90, 0, 160, 60],
    );
    history
        .layer(&agent(), &new(second), &say("one more"))
        .unwrap();
    let place = Some(Place::Shape(ellipse(0.5, 0.5, 0.1)));
    history.hold(&me(), place, &[], &say("the pits")).unwrap();
    // The same pixels once more: they come once, and are named once.
    let again = history_files_path(&photo.edits());
    let again = again.join(&history.line(1).unwrap().files[0].sha256);
    let twice = history.layer(&agent(), &new(again), &say("the same again"));
    twice.unwrap();
    let named: Vec<String> = history
        .lines()
        .iter()
        .flat_map(|l| &l.files)
        .map(|f| f.sha256.clone())
        .collect();
    let old = history_files_path(&photo.edits());
    for how in [
        "it finds no place",
        "none finds a place",
        "it was gone before",
    ] {
        let to = Photo::new();
        save(&to.edits(), &worked_on());
        let folder = history_files_path(&to.edits());
        match how {
            "it finds no place" => std::fs::create_dir_all(folder.join(&named[1])).unwrap(),
            "none finds a place" => std::fs::write(&folder, "in the way").unwrap(),
            _ => std::fs::remove_file(old.join(&named[1])).unwrap(),
        }
        history_for_a_new_render(&photo.edits(), &to.edits()).unwrap();
        let mut there = to.open();
        assert!(there.last() > 3 && there.read_only().is_none(), "{how}");
        assert!(over_the_hold(&mut there).is_err(), "{how}");
        let said = there.noticed().join("; ");
        assert!(
            !said.contains("The history of this photograph is gone"),
            "{how}: {said}"
        );
        let came = "the layer \u{201c}a light\u{201d} (step 1) came along";
        assert_eq!(
            said.contains(came),
            how != "none finds a place",
            "{how}: {said}"
        );
        assert!(
            said.contains("the layer \u{201c}one more\u{201d} (step 2) did not come along"),
            "{how}: {said}"
        );
        assert!(!said.contains("the same again"), "{how}: {said}");
        assert_eq!(
            folder.join(&named[0]).is_file(),
            how != "none finds a place"
        );
    }
}

/// Where the history cannot come along, nothing of it stays there, and it says that no layer
/// came, also where the settings name them: never that this photograph lost a history.
#[test]
fn a_new_render_without_the_history_does_not_say_that_it_lost_one() {
    let Laid { photo, history } = laid();
    let asked = history.settings(0).unwrap();
    let kept = history.line(1).unwrap().files[0].sha256.clone();
    let mut text = lines(photo.text().as_bytes());
    text.push(b"spoilt\n".to_vec());
    write(&photo, &text.concat());
    let to = Photo::new();
    save(&to.edits(), &asked);
    // As a copy that was broken off leaves it.
    let folder = history_files_path(&to.edits());
    std::fs::create_dir_all(&folder).unwrap();
    std::fs::copy(photo.open().files.join(&kept), folder.join(&kept)).unwrap();
    std::fs::write(spare(&to), &lines(photo.text().as_bytes())[0]).unwrap();
    history_for_a_new_render(&photo.edits(), &to.edits()).unwrap();
    let there = to.open();
    let said = there.noticed().join("; ");
    assert!(
        !said.contains("The history of this photograph is gone"),
        "{said}"
    );
    assert!(
        said.contains("did not come along, so what you held"),
        "{said}"
    );
    let none = "None of its layers came along: \u{201c}a light\u{201d} (step 1).";
    assert!(said.contains(none), "{said}");
    assert!(of(&there).is_empty() && !folder.exists());
    assert_eq!(std::fs::read(spare(&to)).unwrap(), to.text().as_bytes());
}
