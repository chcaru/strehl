//! A damaged line is shut out by a person, and the rest of the history goes on.
use super::file_tests::every_word;
use super::layer_tests::{Laid, file, laid, new, of, photo as with_a_file};
use super::*;
use crate::LayerPlace;

pub(super) fn save(edits: &Path, settings: &Recipe) {
    std::fs::write(edits, serde_json::to_vec_pretty(settings).unwrap()).unwrap();
    let beside = |path: PathBuf, bytes: Vec<u8>| std::fs::write(path, bytes).unwrap();
    beside(
        crate::key_areas_path(edits),
        serde_json::to_vec(&crate::KeyAreasFile::of(settings)).unwrap(),
    );
    beside(
        crate::relief_path(edits),
        serde_json::to_vec(&crate::ReliefFile::of(settings)).unwrap(),
    );
    let spots = json!({"format": 1, "ground_spots": settings.ground_spots});
    beside(
        crate::ground_spots_path(edits),
        serde_json::to_vec(&spots).unwrap(),
    );
    assert!(same_settings(
        &read_settings(edits).unwrap().unwrap(),
        settings
    ));
}

pub(super) fn shut(history: &mut History, edits: &Path) -> Result<ShutOut> {
    history.shut_out(&me(), || read_settings(edits))
}

/// The lines of a file, each with its line end.
pub(super) fn lines(text: &[u8]) -> Vec<Vec<u8>> {
    text.split_inclusive(|b| *b == b'\n')
        .map(<[u8]>::to_vec)
        .collect()
}

/// The ways in which a line is spoilt.
fn spoilt(line: &[u8]) -> Vec<(&'static str, Vec<u8>)> {
    let half = line.len() / 2;
    let end = |bytes: &[u8]| [bytes, b"\n"].concat();
    let mut flipped = line.to_vec();
    flipped[line.len() - 40] = 0xff;
    let mut split = line.to_vec();
    split[half] = b'\n';
    let text = String::from_utf8(line.to_vec()).unwrap();
    let at = text.find("\"do\":\"").unwrap() + 6;
    let mut word = line.to_vec();
    word[at] = b'?';
    vec![
        ("cut in half", end(&line[..half])),
        ("its first half gone", line[half..].to_vec()),
        ("no line at all", b"what is this\n".to_vec()),
        ("one letter", flipped),
        ("zeros in it", {
            let mut zeros = line.to_vec();
            zeros[half..half + 20].fill(0);
            zeros
        }),
        ("a line end in it", split),
        ("another word", word),
    ]
}

/// Every line of a history that has every word, spoilt in seven ways: it is closed; shut
/// out, it goes on; what stands is what the settings file has; every other line is as it
/// was, byte for byte; and the file as it was is kept.
#[test]
fn one_bad_line_of_any_kind_does_not_lose_the_rest() {
    let made = Photo::new();
    let mut history = every_word(&made);
    history.saved().unwrap();
    let stands = history.settings(0).unwrap();
    let whole = lines(made.text().as_bytes());
    let mut seen = HashSet::new();
    for n in 1..whole.len() {
        for (how, bad) in spoilt(&whole[n]) {
            let mut text = whole.clone();
            text[n] = bad;
            let text = text.concat();
            let (photo, mut history) = made.with(&text);
            save(&photo.edits(), &stands);
            let called = format!("line {n}, {how}");
            assert!(history.read_only().is_some(), "{called}");
            assert!(history.can_shut_out(), "{called}");
            if how == "another word" {
                let why = history.read_only().unwrap();
                assert!(why.contains(&format!("line {n} is damaged")), "{why}");
            }
            let done = shut(&mut history, &photo.edits());
            let done = done.unwrap_or_else(|e| panic!("{called}: {e:#}"));
            assert_eq!(done.lines, [n as u64], "{called}");
            seen.extend(
                done.said
                    .iter()
                    .filter_map(|s| s.split("it was: ").nth(1).map(str::to_owned)),
            );
            // What is on the disk is what the caller holds, and it reads clean.
            let again = photo.open();
            assert_eq!(again.read_only(), None, "{called}");
            assert_eq!(again.noticed(), &[] as &[String], "{called}");
            assert_eq!(again.lines(), history.lines(), "{called}");
            assert!(
                same_settings(&again.settings(0).unwrap(), &stands),
                "{called}"
            );
            let now = lines(photo.text().as_bytes());
            for (i, line) in whole.iter().enumerate().filter(|(i, _)| *i != n) {
                assert!(now[i] == *line, "{called}: line {i} was touched");
            }
            assert_eq!(again.lines()[n].act, "cut", "{called}");
            assert!(again.lines()[n].words().contains("is shut out"), "{called}");
            let kept = photo.dir.path().join(&done.kept_as);
            assert_eq!(std::fs::read(kept).unwrap(), text, "{called}");
            // Work goes on, and the next look finds nothing to take in.
            let mut again = again;
            assert_eq!(again.found(&stands).unwrap(), None, "{called}");
            slide_on(&mut again);
            assert_eq!(photo.open().noticed(), &[] as &[String], "{called}");
        }
    }
    let said = seen.iter().map(String::as_str).collect::<String>();
    for act in ["step", "undo", "hold", "limit", "keep", "try", "saved"] {
        assert!(said.contains(act), "{act} was never said: {seen:?}");
    }
    for act in ["hold", "limit"] {
        let told = format!("{act}. It holds nothing now: set it again");
        assert!(seen.contains(&told), "{seen:?}");
    }
}

/// Two whole lines with one number: the one that is shut out held something, or did
/// something, and that is said by its name. Only what is left of a line that stands whole is
/// a piece.
#[test]
fn a_second_line_that_is_shut_out_is_called_what_it_was() {
    let made = Photo::new();
    every_word(&made).saved().unwrap();
    let stood = made.open().lines().to_vec();
    let whole = lines(made.text().as_bytes());
    let settings = made.open().settings(0).unwrap();
    let again = ". It holds nothing now: set it again";
    let end = whole.len() - 1;
    for (act, told) in [
        ("hold", again),
        ("limit", again),
        ("keep", ""),
        ("undo", ""),
    ] {
        let line = stood.iter().find(|l| l.is(act)).unwrap();
        // At the end, where the first of two counts; and in the middle, where the one that
        // the next line was written after counts, though it stands second.
        for (n, first) in [(end, false), (3, true), (3, false)] {
            let mut second = line.clone();
            (second.n, second.prev) = (n as u64, stood[n].prev.clone());
            (second.of, second.pins) = (Vec::new(), Vec::new());
            let mut second = written(&mut second).unwrap();
            second.push(b'\n');
            let mut text = whole.clone();
            text.insert(if first { n } else { n + 1 }, second.clone());
            let (photo, mut history) = made.with(&text.concat());
            save(&photo.edits(), &settings);
            let why = history.read_only().unwrap();
            assert!(
                why.contains(&format!("two lines have the number {n}")),
                "{why}"
            );
            let done = shut(&mut history, &photo.edits()).unwrap();
            let said = format!("a second line {n} was shut out; it was: {act}{told}");
            assert_eq!(done.said, [said], "{act} at {n}");
            assert_eq!((&done.lines[..], &done.put_back[..]), (&[][..], &[][..]));
            assert!(photo.text().into_bytes() == whole.concat());

            // Cut short it is no piece of the line that stands either.
            if n == end {
                let half = second.len() - 30;
                let mut cut = second[..half].to_vec();
                cut.push(b'\n');
                let mut text = whole.clone();
                text.insert(n + 1, cut);
                let (photo, mut history) = made.with(&text.concat());
                save(&photo.edits(), &settings);
                let said = match shut(&mut history, &photo.edits()) {
                    Ok(done) => done.said.join("; "),
                    Err(why) => format!("{why:#}"),
                };
                assert!(!said.contains("stands whole"), "{act}: {said}");
                assert!(said.contains(act), "{act}: {said}");
            }
        }
    }
}

/// The line end between two lines is gone, or both ends of the one in the middle: every line
/// stands there whole, or in the second copy, and comes back as it was. A hold still holds.
#[test]
fn a_line_end_that_is_lost_loses_no_line() {
    let made = Photo::new();
    every_word(&made).saved().unwrap();
    let settings = made.open().settings(0).unwrap();
    let whole = lines(made.text().as_bytes());
    let hold = made.open().lines().iter().find(|l| l.is("hold")).unwrap().n;
    let joined = |text: &mut Vec<u8>| assert_eq!(text.pop(), Some(b'\n'));
    for second_copy in [true, false] {
        for (first, many) in (0..whole.len() - 1)
            .map(|n| (n, 2))
            .chain([(hold as usize - 1, 3), (hold as usize, 3)])
        {
            let called = format!("{many} lines from {first} on, second copy {second_copy}");
            let mut text = whole.clone();
            text[first..first + many - 1].iter_mut().for_each(joined);
            let (photo, mut history) = made.with(&text.concat());
            save(&photo.edits(), &settings);
            if second_copy {
                std::fs::write(history_spare_path(&photo.edits()), whole.concat()).unwrap();
            }
            assert!(photo.open().can_shut_out(), "{called}");
            let done = shut(&mut history, &photo.edits());
            let done = done.unwrap_or_else(|e| panic!("{called}: {e:#}"));
            let all: Vec<u64> = (first..first + many).map(|n| n as u64).collect();
            assert_eq!(
                (&done.put_back, &done.lines[..]),
                (&all, &[][..]),
                "{called}"
            );
            assert!(photo.text().into_bytes() == whole.concat(), "{called}");
            assert_eq!(photo.open().noticed(), &[] as &[String], "{called}");
            for n in all {
                let back = format!("line {n} is back as it was");
                assert_eq!(done.said.join("; ").matches(&back).count(), 1, "{called}");
            }
        }
    }
}

/// Whole lines glued to one that is cut short at the very end of the file are no line that a
/// power cut left: they are not passed over without a word. The hold comes back where it
/// stands whole in either file, and is named where it does not.
#[test]
fn a_whole_line_before_a_piece_at_the_end_is_not_passed_over() {
    let made = Photo::new();
    every_word(&made).saved().unwrap();
    let settings = made.open().settings(0).unwrap();
    let whole = lines(made.text().as_bytes());
    let hold = made.open().lines().iter().find(|l| l.is("hold")).unwrap().n;
    let h = hold as usize;
    let bare = |n: usize| whole[n][..whole[n].len() - 1].to_vec();
    let half = |n: usize| whole[n][..whole[n].len() / 2].to_vec();
    let before = whole[..h - 1].concat();
    let next = |lines: Vec<u8>| {
        let (photo, mut history) = made.with(&lines);
        made_a_step(&mut history);
        photo.text().into_bytes()[lines.len()..].to_vec()
    };
    let cases: Vec<(&str, Vec<u8>, bool)> = vec![
        (
            "the hold whole, the next one cut short",
            [&before[..], &bare(h - 1), &bare(h), &half(h + 1)].concat(),
            true,
        ),
        (
            "the hold itself cut short",
            [&before[..], &bare(h - 1), &half(h)].concat(),
            false,
        ),
        (
            "the hold first of the two",
            [&before[..], &whole[h - 1], &bare(h), &half(h + 1)].concat(),
            true,
        ),
        (
            "zeros behind it",
            [&before[..], &bare(h - 1), &bare(h), &half(h + 1), &[0; 90]].concat(),
            true,
        ),
        (
            "all of it on one line",
            [(0..=h).flat_map(bare).collect(), half(h + 1)].concat(),
            true,
        ),
        (
            "somebody wrote after it",
            {
                let glued = [bare(h - 1), bare(h), half(h + 1), b"\n".to_vec()].concat();
                [&before[..], &glued, &next(before.clone())].concat()
            },
            false,
        ),
    ];
    for (case, text, stands) in &cases {
        for second in ["none", "the same", "whole"] {
            let called = format!("{case}, second copy: {second}");
            let (photo, _) = made.with(text);
            save(&photo.edits(), &settings);
            let spare = match second {
                "whole" => Some(whole.concat()),
                "the same" => Some(text.clone()),
                _ => None,
            };
            if let Some(spare) = spare {
                std::fs::write(history_spare_path(&photo.edits()), spare).unwrap();
            }
            let mut history = photo.open();
            assert!(history.read_only().is_some(), "{called}: passed over");
            let done = shut(&mut history, &photo.edits());
            let done = done.unwrap_or_else(|e| panic!("{called}: {e:#}"));
            let said = done.said.join("; ");
            let stands = *stands || (second == "whole" && *case != "somebody wrote after it");
            assert_eq!(done.put_back.contains(&hold), stands, "{called}: {said}");
            assert!(
                stands || said.contains("it was: hold. It holds nothing now: set it again"),
                "{called}: {said}"
            );
            assert_eq!(photo.open().read_only(), None, "{called}");
            if second == "whole" && *case != "somebody wrote after it" {
                // The text had no line end at its end, and has none.
                let now = photo.text();
                let now = now.trim_end_matches(['\n', '\0']);
                assert!(
                    now.as_bytes() == whole.concat().trim_ascii_end(),
                    "{called}: {said}"
                );
            }
        }
    }
}

fn made_a_step(history: &mut History) {
    let mut settings = history.settings(0).unwrap();
    settings.global.tint += 3.0;
    history.step(&me(), &settings, &Say::default()).unwrap();
}

/// The same glued lines in the second copy, where the first file has lost its end: all that is
/// there still comes, and what does not read closes the history until its person has seen it.
#[test]
fn glued_lines_in_the_second_copy_are_not_passed_over() {
    let made = Photo::new();
    every_word(&made).saved().unwrap();
    let settings = made.open().settings(0).unwrap();
    let whole = lines(made.text().as_bytes());
    let hold = made.open().lines().iter().find(|l| l.is("hold")).unwrap().n as usize;
    // Where a line end is gone in the second, and how many lines the first has.
    for (at, left) in [
        (hold - 1, hold - 1),
        (hold - 1, hold - 2),
        (hold - 1, 0),
        (0, 0),
    ] {
        for (away, asked) in [(false, false), (true, false), (false, true)] {
            let called = format!("{at} {left} {away} {asked}");
            let mut glued = whole.clone();
            assert_eq!(glued[at].pop(), Some(b'\n'));
            let (photo, _) = made.with(&whole.concat());
            save(&photo.edits(), &settings);
            std::fs::write(history_path(&photo.edits()), whole[..left].concat()).unwrap();
            std::fs::write(history_spare_path(&photo.edits()), glued.concat()).unwrap();
            if away {
                std::fs::remove_file(history_path(&photo.edits())).unwrap();
            }
            let mut history = photo.open();
            assert!(history.read_only().is_some(), "{called}: passed over");
            assert!(history.can_shut_out(), "{called}");
            if asked {
                // An agent is refused, though the end is put back by then.
                let step = history.step(&agent(), &settings, &Say::default());
                assert!(step.is_err(), "{called}");
            }
            let done = shut(&mut history, &photo.edits()).unwrap();
            assert!(
                asked || done.said[0].contains("back from its second copy"),
                "{done:?}"
            );
            assert_eq!(
                done.put_back,
                [at as u64, at as u64 + 1],
                "{called}: {done:?}"
            );
            assert!(
                photo.text().into_bytes() == whole.concat(),
                "{called}: {done:?}"
            );
        }
    }
}

/// The first file lost its end and went on. The second copy has the lines that were there,
/// glued: they do not count any more, and each is named.
#[test]
fn glued_lines_that_the_first_file_lost_are_named() {
    let made = Photo::new();
    every_word(&made).saved().unwrap();
    let settings = made.open().settings(0).unwrap();
    let whole = lines(made.text().as_bytes());
    let kept = whole.len() - 2;
    let (photo, _) = made.with(&whole[..kept].concat());
    save(&photo.edits(), &settings);
    made_a_step(&mut photo.open());
    let mut glued = whole.clone();
    assert_eq!(glued[kept].pop(), Some(b'\n'));
    std::fs::write(history_spare_path(&photo.edits()), glued.concat()).unwrap();
    let history = photo.open();
    assert_eq!(history.read_only(), None);
    let said = history.noticed().join("\n");
    let gone = format!(
        "has lines that it has not any more (lines {kept}, {}",
        kept + 1
    );
    assert!(said.contains(&gone), "{said}");
}

/// A line that is spoilt in both files, and an end that only the second has still: the end
/// comes back before the line is shut out, and is not put aside.
#[test]
fn an_end_that_is_gone_is_back_before_a_line_is_shut_out() {
    let made = Photo::new();
    every_word(&made).saved().unwrap();
    let settings = made.open().settings(0).unwrap();
    let mut text = lines(made.text().as_bytes());
    let hold = made.open().lines().iter().find(|l| l.is("hold")).unwrap().n;
    text[2] = b"spoilt\n".to_vec();
    let (photo, _) = made.with(&text.concat());
    save(&photo.edits(), &settings);
    std::fs::write(history_spare_path(&photo.edits()), text.concat()).unwrap();
    let left = text[..hold as usize].concat();
    std::fs::write(history_path(&photo.edits()), left).unwrap();
    let done = shut(&mut photo.open(), &photo.edits()).unwrap();
    assert_eq!(done.lines, [2]);
    let said = done.said.join("; ");
    assert!(said.contains("back from its second copy: lines"), "{said}");
    assert!(!said.contains("does not count"), "{said}");
    assert!(photo.open().line(hold).unwrap().is("hold"));
}

/// Two damaged lines together, also where an editor has written the file with other line ends:
/// both stand in their order, and no empty line is left.
#[test]
fn two_damaged_lines_together_leave_no_empty_line() {
    let made = Photo::new();
    every_word(&made).saved().unwrap();
    let settings = made.open().settings(0).unwrap();
    for end in ["\n", "\r\n"] {
        let mut text = lines(made.text().as_bytes());
        (text[3], text[4]) = (b"spoilt\n".to_vec(), b"{\"n\":4,spoilt\n".to_vec());
        let text = String::from_utf8(text.concat()).unwrap();
        let (photo, mut history) = made.with(text.replace('\n', end).as_bytes());
        save(&photo.edits(), &settings);
        let done = shut(&mut history, &photo.edits()).unwrap();
        assert_eq!(done.lines, [3, 4]);
        let now = photo.text();
        for (n, line) in now.lines().enumerate() {
            assert!(
                line.starts_with(&format!("{{\"n\":{n},")),
                "{end:?}: {line}"
            );
        }
        assert_eq!(photo.open().noticed(), &[] as &[String]);
    }
}

/// A line that was shut out once keeps the check that it had, and comes back as the others do.
#[test]
fn a_line_that_was_shut_out_comes_back_too() {
    let made = Photo::new();
    every_word(&made).saved().unwrap();
    let settings = made.open().settings(0).unwrap();
    let mut text = lines(made.text().as_bytes());
    text[4] = b"spoilt\n".to_vec();
    let (photo, mut history) = made.with(&text.concat());
    save(&photo.edits(), &settings);
    shut(&mut history, &photo.edits()).unwrap();
    let whole = lines(photo.text().as_bytes());
    let both = [whole[3].clone(), whole[4].clone()].concat();
    let front = both[..20].iter().chain(&both[both.len() - 9..]);
    let front: Vec<u8> = front.copied().collect();
    for text in [
        [&whole[..4], &[b"#### ####\n".to_vec()], &whole[5..]].concat(),
        [&whole[..3], &[front], &whole[5..]].concat(),
    ] {
        std::fs::write(history_path(&photo.edits()), text.concat()).unwrap();
        std::fs::write(history_spare_path(&photo.edits()), whole.concat()).unwrap();
        let done = shut(&mut photo.open(), &photo.edits()).unwrap();
        assert!(done.lines.is_empty(), "{:?}", done.said);
        let back = |s: &String| s.contains("is back as it was, from the second copy");
        assert!(done.said.iter().all(back), "{:?}", done.said);
        assert!(photo.text().into_bytes() == whole.concat());
    }
}

/// Two whole lines of one number behind a lost line end: the one stays that the next line was
/// written after, wherever it stands, and the other is named.
#[test]
fn of_two_lines_on_one_the_right_one_stays() {
    let made = Photo::new();
    every_word(&made).saved().unwrap();
    let settings = made.open().settings(0).unwrap();
    let stood = made.open().lines().to_vec();
    let whole = lines(made.text().as_bytes());
    let mut other = stood.iter().find(|l| l.is("hold")).unwrap().clone();
    (other.n, other.prev) = (3, stood[3].prev.clone());
    (other.of, other.pins) = (Vec::new(), Vec::new());
    let other = written(&mut other).unwrap();
    let three = whole[3].trim_ascii_end().to_vec();
    for both in [[other.clone(), three.clone()], [three, other]] {
        let mut text = whole.clone();
        text[3] = [both.concat(), b"\n".to_vec()].concat();
        let (photo, mut history) = made.with(&text.concat());
        save(&photo.edits(), &settings);
        let done = shut(&mut history, &photo.edits()).unwrap();
        assert!(photo.text().into_bytes() == whole.concat());
        let second =
            "a second line 3 was shut out; it was: hold. It holds nothing now: set it again";
        assert_eq!(done.said[1], second);
    }
}

/// What a text is taken apart at, and what counts as a line's: each way by itself.
#[test]
fn a_damaged_text_is_taken_apart_at_each_line_in_it() {
    let made = Photo::new();
    every_word(&made).saved().unwrap();
    let settings = made.open().settings(0).unwrap();
    let whole = lines(made.text().as_bytes());
    let end = whole.len();
    let hold = made.open().lines().iter().find(|l| l.is("hold")).unwrap().n as usize;
    // The lines `from..to` are away, `text` stands there, and `second` is the second copy.
    let now = std::cell::RefCell::new(String::new());
    let try_it = |(from, to): (usize, usize), text: &[u8], second: Option<&[Vec<u8>]>| {
        let all = [&whole[..from], &[text.to_vec()], &whole[to..]].concat();
        let (photo, mut history) = made.with(&all.concat());
        save(&photo.edits(), &settings);
        if let Some(second) = second {
            std::fs::write(history_spare_path(&photo.edits()), second.concat()).unwrap();
        }
        let done = shut(&mut history, &photo.edits()).unwrap();
        now.replace(photo.text());
        (
            done.put_back.clone(),
            done.lines.clone(),
            done.said.join("; "),
        )
    };
    let first = |n: usize, long: usize| whole[n][..long].to_vec();
    let (put_back, cut, said) = try_it((4, 6), &[first(4, 60), whole[5].clone()].concat(), None);
    assert_eq!((&put_back[..], &cut[..]), (&[5][..], &[4][..]), "{said}");
    let four = whole[4].trim_ascii_end();
    let (put_back, cut, said) = try_it((4, 5), &[four, b"####\n"].concat(), None);
    assert_eq!((&put_back[..], &cut[..]), (&[4][..], &[][..]), "{said}");
    // Of two with the number 3, the one that line 4 names, on the same line.
    let mut other = made.open().lines()[3].clone();
    other.name = "another".into();
    let other = written(&mut other).unwrap();
    let three = whole[3].trim_ascii_end();
    let (put_back, _, said) = try_it((3, 5), &[&other[..], three, &whole[4]].concat(), None);
    assert_eq!(put_back, [3, 4]);
    assert!(said.contains("a second line 3 was shut out"), "{said}");
    assert!(now.borrow().as_bytes() == whole.concat());
    // The second copy has another line 4, and leads to line 6 all the same.
    let mut another = made.open().lines()[4].clone();
    another.prev = "another".into();
    let mut second = whole.clone();
    second[4] = [written(&mut another).unwrap(), b"\n".to_vec()].concat();
    let (put_back, cut, said) = try_it((4, 6), b"####\n", Some(&second));
    assert_eq!((&put_back[..], &cut[..]), (&[5][..], &[][..]), "{said}");
    assert!(said.contains("line 4 is gone as well"), "{said}");
    // A line in two pieces, and the second begins with another letter.
    let two = [&whole[5][..80], b"\n#", &whole[5][81..]].concat();
    let (put_back, _, said) = try_it((5, 6), &two, Some(&whole));
    assert_eq!(
        (&put_back[..], said.contains("piece")),
        (&[5][..], false),
        "{said}"
    );
    // What is left of a hold stands where a step was: that is no piece of the step.
    let left = [b"#", &whole[hold][30..]].concat();
    let (put_back, _, said) = try_it((4, 5), &left, Some(&whole));
    assert_eq!(put_back, [4]);
    assert!(
        said.contains("it was: hold. It holds nothing now"),
        "{said}"
    );
    // The last two are away, and the first of them was shut out once.
    let mut text = whole.clone();
    text[end - 2] = b"####\n".to_vec();
    let (photo, mut history) = made.with(&text.concat());
    save(&photo.edits(), &settings);
    shut(&mut history, &photo.edits()).unwrap();
    let whole = lines(photo.text().as_bytes());
    std::fs::write(history_spare_path(&photo.edits()), whole.concat()).unwrap();
    let text = [&whole[..end - 2], &[b"####\n".to_vec()]].concat();
    std::fs::write(history_path(&photo.edits()), text.concat()).unwrap();
    let done = shut(&mut photo.open(), &photo.edits()).unwrap();
    assert!(done.lines.is_empty(), "{:?}", done.said);
    assert!(photo.text().into_bytes() == whole.concat());
}

/// What comes back from neither is named, and a hold by what it was; also where nothing of
/// it is left but its number.
#[test]
fn a_line_that_is_lost_beside_a_damaged_one_is_named() {
    let made = Photo::new();
    every_word(&made).saved().unwrap();
    let settings = made.open().settings(0).unwrap();
    let whole = lines(made.text().as_bytes());
    let hold = made.open().lines().iter().find(|l| l.is("hold")).unwrap().n;
    let h = hold as usize;
    let try_it = |text: Vec<Vec<u8>>, second: Option<Vec<u8>>| {
        let (photo, mut history) = made.with(&text.concat());
        save(&photo.edits(), &settings);
        if let Some(second) = second {
            std::fs::write(history_spare_path(&photo.edits()), second).unwrap();
        }
        let done = shut(&mut history, &photo.edits()).unwrap();
        assert_eq!(photo.open().read_only(), None);
        (done.said.join("; "), done, photo)
    };
    let half = |n: usize| whole[n][..whole[n].len() - 30].to_vec();
    let end = b"\n".to_vec();
    // The line before stands whole in front of what is left of the hold.
    let mut text = whole.clone();
    text[h - 1].pop();
    text[h] = [half(h), end.clone()].concat();
    let (said, done, _) = try_it(text.clone(), None);
    assert_eq!(
        (&done.put_back[..], &done.lines[..]),
        (&[hold - 1][..], &[hold][..])
    );
    let was =
        format!("line {hold} was damaged and is shut out; it was: hold. It holds nothing now");
    assert!(said.contains(&was), "{said}");
    // The same, and the second copy has the hold.
    let (said, done, photo) = try_it(text, Some(whole.concat()));
    assert_eq!(done.put_back, [hold - 1, hold], "{said}");
    assert!(photo.text().into_bytes() == whole.concat());
    // Nothing is left of the hold, and of the line before a half.
    let mut text = whole.clone();
    text[h - 1] = [half(h - 1), end.clone()].concat();
    text.remove(h);
    let (said, done, _) = try_it(text, None);
    assert_eq!(done.lines, [hold - 1]);
    let gone = format!(
        "line {hold} is gone as well, and nothing says what it was. If it was a hold or a limit of \
         yours, set it again"
    );
    assert!(said.contains(&gone), "{said}");
    // Two are gone so.
    let mut text = whole.clone();
    text[h - 1] = [half(h - 1), end.clone()].concat();
    text.drain(h..h + 2);
    let (said, ..) = try_it(text, None);
    let gone = format!("lines {hold} to {} are gone as well", hold + 1);
    assert!(said.contains(&gone), "{said}");
    // The hold's line was cut out, and another one far from it is damaged: the second copy
    // has it still, and it is said what is kept there.
    let mut text = whole.clone();
    text[2] = b"spoilt\n".to_vec();
    text.remove(h);
    let (said, _, photo) = try_it(text, Some(whole.concat()));
    let kept = format!("(line {hold}, a hold or a limit of the person's among them)");
    assert!(said.contains(&kept), "{said}");
    assert!(!photo.open().can_shut_out());
    // Something without a number, far from a line that came back.
    let mut hold_of_another = whole[h].clone();
    hold_of_another.drain(..30);
    let mut text = whole.clone();
    text[2] = b"spoilt\n".to_vec();
    text.insert(h + 2, [b"other ".to_vec(), hold_of_another].concat());
    let (said, done, _) = try_it(text, Some(whole.concat()));
    assert_eq!(done.put_back, [2]);
    assert!(
        said.contains("it was: hold. It holds nothing now"),
        "{said}"
    );
}

/// A line of a newer Strehl that lost the line end before it is not shut out either.
#[test]
fn a_newer_line_behind_a_lost_line_end_is_not_shut_out() {
    let made = Photo::new();
    let mut history = every_word(&made);
    history.saved().unwrap();
    let mut text = lines(made.text().as_bytes());
    let mut newer = history.lines().last().unwrap().clone();
    (newer.needs, newer.act) = (Some(HISTORY_FORMAT + 1), "a new act".into());
    let last = text.len() - 1;
    text[last] = written(&mut newer).unwrap();
    text[last - 1].pop();
    let (photo, mut history) = made.with(&text.concat());
    let was = photo.text();
    assert!(!history.can_shut_out());
    let why = shut(&mut history, &photo.edits()).unwrap_err();
    assert!(
        format!("{why:#}").contains("A newer Strehl wrote a line"),
        "{why:#}"
    );
    assert_eq!(photo.text(), was);
}

fn slide_on(history: &mut History) {
    made(history, &me(), &turn(|r| r.global.whites = 9.0));
}

/// An undo that is gone would give back what the person took off, and nobody would see
/// why. What stands is what the settings file has.
#[test]
fn an_undo_that_is_lost_brings_nothing_back() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    made(&mut history, &agent(), &turn(|r| r.global.contrast = 5.0));
    made(&mut history, &me(), &turn(|r| r.global.tint = 3.0));
    let undo = history.undo(&me(), &number(1)).unwrap().lines[0] as usize;
    history.saved().unwrap();
    let stands = history.settings(0).unwrap();
    save(&photo.edits(), &stands);
    let mut text = lines(photo.text().as_bytes());
    text[undo] = b"{\"n\":3,spoilt\n".to_vec();
    photo.put(&text.concat());
    let mut history = photo.open();
    // As far as it reads, the step is on again: that is what would have stood.
    assert_eq!(history.settings(0).unwrap().global.contrast, 5.0);
    let done = shut(&mut history, &photo.edits()).unwrap();
    assert_eq!(history.settings(0).unwrap(), stands);
    assert!(
        done.said.iter().any(|s| s.contains("step 5 puts back")),
        "{:?}",
        done.said
    );
    // It is a step like others: switched off, the lost undo is undone.
    history.undo(&me(), &number(5)).unwrap();
    assert_eq!(history.settings(0).unwrap().global.contrast, 5.0);
}

/// Steps that were not saved yet are no difference to be put back.
#[test]
fn a_step_that_is_not_saved_yet_stands() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    made(&mut history, &me(), &turn(|r| r.global.tint = 3.0));
    history.keep(&me(), "deep", &Say::default()).unwrap();
    history.saved().unwrap();
    save(&photo.edits(), &history.settings(0).unwrap());
    made(&mut history, &agent(), &turn(|r| r.global.contrast = 5.0));
    let stands = history.settings(0).unwrap();
    let mut text = lines(photo.text().as_bytes());
    text[2] = b"spoilt\n".to_vec();
    photo.put(&text.concat());
    let mut history = photo.open();
    shut(&mut history, &photo.edits()).unwrap();
    assert_eq!(history.settings(0).unwrap(), stands);
    assert_eq!(history.last(), 4, "and no step was added");

    // Saved between two steps, and no line says so yet: nothing is to be put back either.
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    history.keep(&me(), "deep", &Say::default()).unwrap();
    made(&mut history, &me(), &turn(|r| r.global.tint = 3.0));
    save(&photo.edits(), &history.settings(0).unwrap());
    made(&mut history, &agent(), &turn(|r| r.global.contrast = 5.0));
    let stands = history.settings(0).unwrap();
    let mut text = lines(photo.text().as_bytes());
    text[1] = b"spoilt\n".to_vec();
    photo.put(&text.concat());
    let mut history = photo.open();
    shut(&mut history, &photo.edits()).unwrap();
    assert_eq!(history.settings(0).unwrap(), stands);
    assert_eq!(history.last(), 3);
}

/// Two lines with one number: the one that the rest was written after stays, whichever
/// comes first. Several damaged lines go in one act, also two that lie together.
#[test]
fn two_lines_of_one_number_and_several_at_once() {
    let made_of = Photo::new();
    let mut history = made_of.begin(&worked_on());
    for i in 1..=6 {
        made(
            &mut history,
            &me(),
            &turn(move |r| r.global.tint = i as f32),
        );
    }
    let stands = history.settings(0).unwrap();
    let whole = lines(made_of.text().as_bytes());
    let mut other = history.lines()[3].clone();
    other.name = "of another program at the same moment".into();
    let other = [written(&mut other).unwrap(), b"\n".to_vec()].concat();
    for first in [true, false] {
        let mut text = whole.clone();
        text.insert(if first { 3 } else { 4 }, other.clone());
        let (photo, mut history) = made_of.with(&text.concat());
        save(&photo.edits(), &stands);
        assert!(
            history
                .read_only()
                .unwrap()
                .contains("two lines have the number 3")
        );
        let done = shut(&mut history, &photo.edits()).unwrap();
        assert_eq!(done.lines, [] as [u64; 0]);
        assert_eq!(photo.text().as_bytes(), whole.concat(), "{first}");
    }
    let mut text = whole.clone();
    for n in [2, 3, 6] {
        text[n] = b"\x01\x02 spoilt\n".to_vec();
    }
    let (photo, mut history) = made_of.with(&text.concat());
    save(&photo.edits(), &stands);
    let done = shut(&mut history, &photo.edits()).unwrap();
    assert_eq!(done.lines, [2, 3, 6]);
    assert_eq!(history.noticed(), &[] as &[String]);
    assert_eq!(history.settings(0).unwrap(), stands);
    assert_eq!(photo.open().lines(), history.lines());
}

/// The right line of its number stands there twice, behind another one: the other one goes
/// once.
#[test]
fn a_line_that_is_wrong_by_two_others_goes_once() {
    let made_of = Photo::new();
    let mut history = made_of.begin(&worked_on());
    for i in 1..=4 {
        made(
            &mut history,
            &me(),
            &turn(move |r| r.global.tint = i as f32),
        );
    }
    let whole = lines(made_of.text().as_bytes());
    let mut other = history.lines()[2].clone();
    other.name = "of another program at the same moment".into();
    let other = [written(&mut other).unwrap(), b"\n".to_vec()].concat();
    let mut text = whole.clone();
    text.insert(2, other);
    text.insert(3, whole[2].clone());
    let (photo, mut there) = made_of.with(&text.concat());
    save(&photo.edits(), &history.settings(0).unwrap());
    let done = shut(&mut there, &photo.edits()).unwrap();
    assert_eq!(done.said.len(), 1, "{:?}", done.said);
    text.remove(2);
    assert_eq!(photo.text().as_bytes(), text.concat());
    assert_eq!(photo.open().noticed(), ["line 2 stands twice"]);
}

/// The file ends without a line end, and lines are added: the last one is not run into.
#[test]
fn a_file_without_a_last_line_end_gets_one() {
    let photo = Photo::new();
    let mut history = photo.begin(&worked_on());
    made(&mut history, &agent(), &turn(|r| r.global.contrast = 5.0));
    made(&mut history, &me(), &turn(|r| r.global.tint = 3.0));
    history.undo(&me(), &number(1)).unwrap();
    history.saved().unwrap();
    let stands = history.settings(0).unwrap();
    save(&photo.edits(), &stands);
    let mut text = lines(photo.text().as_bytes());
    text[3] = b"{\"n\":3,spoilt\n".to_vec();
    let text = text.concat();
    photo.put(text.trim_ascii_end());
    let mut history = photo.open();
    shut(&mut history, &photo.edits()).unwrap();
    let again = photo.open();
    assert_eq!(again.read_only(), None);
    assert_eq!((again.last(), again.settings(0).unwrap()), (5, stands));
}

/// A layer whose line is whole is not laid a second time when another line is shut out.
#[test]
fn a_layer_that_is_there_is_not_laid_twice() {
    let Laid { photo, mut history } = laid();
    made(&mut history, &me(), &turn(|r| r.global.tint = 3.0));
    made(&mut history, &me(), &turn(|r| r.global.tint = 4.0));
    let on_disk = read_settings(&photo.edits()).unwrap().unwrap();
    let mut now = history.settings(0).unwrap();
    now.layers = on_disk.layers;
    save(&photo.edits(), &now);
    let mut text = lines(photo.text().as_bytes());
    text[2] = b"spoilt\n".to_vec();
    photo.put(&text.concat());
    let mut history = photo.open();
    let done = shut(&mut history, &photo.edits()).unwrap();
    assert_eq!(of(&history), ["1"], "{:?}", done.said);
    assert!(
        !done.said.iter().any(|s| s.contains("laid again")),
        "{:?}",
        done.said
    );
}

/// Who may, and what is never shut out. Nothing is written then.
#[test]
fn it_is_a_persons_act_and_only_for_what_is_damaged() {
    let made_of = Photo::new();
    let mut history = made_of.begin(&worked_on());
    made(&mut history, &me(), &turn(|r| r.global.tint = 3.0));
    made(&mut history, &me(), &turn(|r| r.global.tint = 4.0));
    let whole = lines(made_of.text().as_bytes());
    let mut newer = history.lines()[1].clone();
    newer.needs = Some(HISTORY_FORMAT + 1);
    let newer = [written(&mut newer).unwrap(), b"\n".to_vec()].concat();
    let mut unknown = history.lines()[1].clone();
    unknown.act = "dance".into();
    let unknown = [written(&mut unknown).unwrap(), b"\n".to_vec()].concat();
    let spoil = |n: usize, with: &[u8]| {
        let mut text = whole.clone();
        text[n] = with.to_vec();
        text.concat()
    };
    for (text, by, says) in [
        (whole.concat(), me(), "No line of this history is damaged"),
        (spoil(1, b"spoilt\n"), agent(), "only a person"),
        (spoil(1, &newer), me(), "A newer Strehl wrote a line"),
        // It does not say so itself: it is whole, and does what nobody here knows.
        (spoil(1, &unknown), me(), "A newer Strehl wrote a line"),
        (spoil(0, b"spoilt\n"), me(), "(line 0)"),
        (whole[1..].concat(), me(), "(line 0)"),
    ] {
        let (photo, mut history) = made_of.with(&text);
        assert_eq!(
            history.can_shut_out(),
            by.is_agent(),
            "the window offers it only where it can be done"
        );
        let before = std::fs::read_dir(photo.dir.path()).unwrap().count();
        let why = history.shut_out(&by, || Ok(None)).unwrap_err();
        assert!(format!("{why:#}").contains(says), "{why:#}");
        assert_eq!(photo.text().as_bytes(), text);
        let after = std::fs::read_dir(photo.dir.path()).unwrap().count();
        assert_eq!(before, after);
    }
    // Through the door the same, and there an agent can sign as no person.
    let (photo, _) = made_of.with(&spoil(1, b"spoilt\n"));
    let ask = json!({"call": "shut out", "edits": photo.edits()});
    let why = history_answer(&ask, false).unwrap_err();
    assert!(format!("{why:#}").contains("only a person"), "{why:#}");
    let said = history_answer(&ask, true).unwrap();
    assert_eq!(said["shut_out"]["lines"], json!([1]));
    assert_eq!(said["read_only"], Value::Null);
    assert_eq!(photo.open().read_only(), None);
}

/// A first step that is refused begins no history; the next one does.
#[test]
fn a_refused_first_step_leaves_no_history_begun() {
    let photo = Photo::new();
    save(&photo.edits(), &worked_on());
    let ask = |settings: Value| {
        json!({"call": "step", "edits": photo.edits(), "settings": settings,
               "by": {"kind": "agent", "name": "a"}, "seen": 0, "seen_check": "wrong",
               "from": 0, "from_check": "wrong"})
    };
    let mut settings = all_settings(&worked_on()).unwrap();
    settings["global"]["tint"] = json!(4.0);
    history_answer(&ask(settings.clone()), false).unwrap_err();
    assert_eq!(photo.text(), "");
    assert!(History::open(&photo.edits()).unwrap().is_none());
    // One that somebody else has worked in stays.
    let mut history = photo.begin(&worked_on());
    made(&mut history, &me(), &turn(|r| r.global.tint = 3.0));
    let text = photo.text();
    history_answer(&ask(settings), false).unwrap_err();
    assert_eq!(photo.text(), text);
    // Nor when somebody was quicker, between the beginning and the refusal.
    History::take_back_a_beginning(&photo.edits()).unwrap();
    assert_eq!(photo.text(), text);
    assert_eq!(photo.open().last(), 1);
}

/// The line of a layer is spoilt: the settings file and the layer's own pixels are there,
/// so it is laid again. The line that took one off is spoilt: it stays off.
#[test]
fn a_layer_whose_line_is_spoilt_is_laid_again_and_one_taken_off_stays_off() {
    let mut start = laid();
    start.history.saved().unwrap();
    let edits = start.photo.edits();
    let was = read_settings(&edits).unwrap().unwrap().layers;
    let mut text = lines(start.photo.text().as_bytes());
    text[1] = b"spoilt\n".to_vec();
    start.photo.put(&text.concat());
    let mut history = start.photo.open();
    assert!(of(&history).is_empty());
    let done = shut(&mut history, &edits).unwrap();
    let now = history.settings(0).unwrap().layers;
    assert_eq!(now.len(), 1, "{:?}", done.said);
    let what = |l: &crate::Layer| (l.sha256.clone(), l.strength.to_bits(), l.marks.clone());
    assert_eq!(what(&now[0]), what(&was[0]));
    let on_disk = read_settings(&edits).unwrap().unwrap();
    assert_eq!(on_disk.layers[0].id, now[0].id, "the file names it too");

    let Laid { photo, mut history } = with_a_file();
    let far = file(&photo, "l", [600, 300], LayerPlace::Before, [0, 0, 60, 60]);
    history.layer(&agent(), &new(far), &say("")).unwrap();
    history.saved().unwrap();
    history.undo(&me(), &number(1)).unwrap();
    history.saved().unwrap();
    let last = history.lines().iter().rposition(|l| l.is("undo")).unwrap();
    let mut text = lines(photo.text().as_bytes());
    text[last] = b"spoilt\n".to_vec();
    photo.put(&text.concat());
    let mut history = photo.open();
    assert_eq!(of(&history), ["1"]);
    let done = shut(&mut history, &photo.edits()).unwrap();
    assert!(of(&history).is_empty(), "{:?}", done.said);
    assert!(done.said.iter().any(|s| s.contains("Switch it on")));
}

/// Up to four wounds at once, taken by chance: lines that are spoilt, cut in half, gone, or
/// there a second time. Whatever is offered to the person as damage that can be shut out is
/// shut out, and what stands is what the settings file has. Some take a second look.
#[test]
fn wounds_by_chance_are_shut_out_too() {
    let made_of = Photo::new();
    let mut history = every_word(&made_of);
    history.saved().unwrap();
    let stands = history.settings(0).unwrap();
    save(&made_of.edits(), &stands);
    let whole = lines(made_of.text().as_bytes());
    let (mut seed, mut mended, mut twice) = (7, 0, 0);
    for round in 0..500 {
        let mut pick = |n: usize| (random(&mut seed) * n as f32) as usize % n;
        let mut text = whole.clone();
        for _ in 0..1 + pick(4) {
            let n = 1 + pick(text.len() - 1);
            match pick(4) {
                0 => text.insert(n, whole[1 + pick(whole.len() - 1)].clone()),
                1 => {
                    text[n] = spoilt(&whole[1 + pick(whole.len() - 1)])
                        .swap_remove(pick(7))
                        .1
                }
                2 => drop(text.remove(n)),
                _ => {
                    let half = text[n].len() / 2;
                    text[n].truncate(half);
                }
            }
        }
        let text = text.concat();
        made_of.put(&text);
        let mut history = made_of.open();
        if !history.can_shut_out() {
            continue;
        }
        let once = history.without_damage(&text, &me(), &mut ShutOut::default());
        twice += usize::from(
            History::read(&made_of.edits(), &once.unwrap())
                .closed
                .is_some(),
        );
        let done = shut(&mut history, &made_of.edits());
        let done = done.unwrap_or_else(|e| panic!("{round}: {e:#}"));
        assert_eq!(made_of.open().read_only(), None, "{round}");
        let now = made_of.open().settings(0).unwrap();
        assert!(same_settings(&now, &stands), "{round}: {:?}", done.said);
        std::fs::remove_file(made_of.dir.path().join(done.kept_as)).unwrap();
        mended += 1;
    }
    assert!(mended > 300 && twice > 3, "{mended} {twice}");
}
