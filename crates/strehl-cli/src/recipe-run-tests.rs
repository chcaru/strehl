use super::*;

struct Bench {
    dir: PathBuf,
}

impl Bench {
    fn new(name: &str) -> Self {
        let dir = std::env::temp_dir().join(format!("strehl-recipe-{}-{name}", std::process::id()));
        let _ = std::fs::remove_dir_all(&dir);
        std::fs::create_dir_all(dir.join("stack")).unwrap();
        for (n, size) in [(1, 10), (2, 11)] {
            std::fs::write(dir.join(format!("stack/frame-{n}.ARW")), vec![0u8; size]).unwrap();
        }
        std::fs::write(dir.join("map.txt"), "a map").unwrap();
        Bench { dir }
    }

    fn stack(&self) -> PathBuf {
        self.dir.join("stack")
    }

    /// A recipe for this bench's stack with these `[merge]` lines.
    fn text(&self, merge: &str) -> String {
        format!(
            "format = 0\n[stack]\nlabel = \"b\"\nfiles = \"{}\"\nplacement = \"{}\"\n[engine]\nprogram = \"me\"\n\
             arguments = [\"--srgb\"]\n[engine.settings]\npixel_shift = \"remosaic\"\n[merge]\n{merge}\n",
            identity(&self.stack()).unwrap(),
            sha(b"a map")
        )
    }

    fn check(&self, text: &str, environment: &[(&str, &str)]) -> Result<Plan> {
        self.check_with(text, environment, &[])
    }

    fn check_with(
        &self,
        text: &str,
        environment: &[(&str, &str)],
        options: &[(&str, &str)],
    ) -> Result<Plan> {
        let path = self.dir.join("b.recipe.toml");
        std::fs::write(&path, text).unwrap();
        let mut environment: Vec<(String, String)> = environment
            .iter()
            .map(|(a, b)| (a.to_string(), b.to_string()))
            .collect();
        environment.push((
            WARPMAP.into(),
            self.dir.join("map.txt").to_string_lossy().into(),
        ));
        let stack = self.stack();
        let words = [
            "strehl",
            "stack",
            &stack.to_string_lossy(),
            "--srgb",
            "--out",
            "x.tif",
        ]
        .map(Into::into);
        let given: Vec<Given> = crate::stack_options(words)
            .unwrap()
            .into_iter()
            .chain(
                options
                    .iter()
                    .map(|(n, v)| (n.to_string(), vec![v.to_string()])),
            )
            .collect();
        check(
            &path,
            Here {
                stack: &stack,
                limit: None,
                options: &given,
                environment,
                program: "me",
            },
        )
    }
}

impl Drop for Bench {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.dir);
    }
}

// In two parts, so that the register's scan does not take it for a name the engine reads.
const TYPO: &str = concat!("STREHL", "_TYPO");
const RING: &str = "glint_ring = \"layer\"\n[merge.why]\nglint_ring = { reason = \"square glints\", at = [1745, 5280] }";

#[test]
fn a_good_recipe_runs_without_a_warning() {
    let b = Bench::new("good");
    let plan = b.check(&b.text(RING), &[("PATH", "x")]).unwrap();
    assert!(plan.warnings.is_empty(), "{:?}", plan.warnings);
    assert_eq!(plan.sets.len(), 2);
}

#[test]
fn a_bad_line_is_refused() {
    let b = Bench::new("bad");
    let said = |merge: &str| format!("{:#}", b.check(&b.text(merge), &[]).unwrap_err());
    assert!(said("no_such_thing = \"on\"").contains("knows no switch called no_such_thing"));
    assert!(said("glint_ring = \"square\"").contains("does not take \"square\""));
    assert!(said("tone_ground = \"off\"").contains("acts after the merge"));
    assert!(
        said("haze = \"relative\"\nSTREHL_PYRAMID_COARSE_EVIDENCE = \"off\"").contains("twice")
    );
    let text = b
        .text("")
        .replace("pixel_shift = \"remosaic\"", "haze = \"relative\"");
    let said = format!("{:#}", b.check(&text, &[]).unwrap_err());
    assert!(said.contains("move the line to [merge]"), "{said}");
}

#[test]
fn inherited_quality_switches_are_ignored_and_machine_switches_kept() {
    let b = Bench::new("inherited");
    let environment = [
        ("STREHL_HULL", "unclamped"),
        (TYPO, "1"),
        ("STREHL_DECODE_THREADS", "4"),
    ];
    let plan = b.check(&b.text(RING), &environment).unwrap();
    let names = |p: &[(String, String)]| p.iter().map(|(n, _)| n.clone()).collect::<Vec<_>>();
    assert_eq!(names(&plan.ignored), ["STREHL_HULL", TYPO]);
    assert_eq!(names(&plan.kept), ["STREHL_DECODE_THREADS", WARPMAP]);
    let log = plan.lines().join("\n");
    assert!(
        log.contains("ignored, inherited: STREHL_HULL=unclamped"),
        "{log}"
    );
    assert!(
        log.contains(&format!("{TYPO}=1 (this program knows no such switch)")),
        "{log}"
    );
}

#[test]
fn another_stack_is_refused_and_shown_the_way() {
    let b = Bench::new("other");
    let text = b.text(RING);
    std::fs::write(b.stack().join("frame-2.ARW"), [0u8; 12]).unwrap();
    let said = format!("{:#}", b.check(&text, &[]).unwrap_err());
    assert!(
        said.contains("belongs to another stack") && said.contains(START_FROM),
        "{said}"
    );
    assert!(said.contains(&identity(&b.stack()).unwrap()), "{said}");
}

#[test]
fn another_program_placement_or_option_is_a_warning() {
    let b = Bench::new("warn");
    let text = b
        .text(RING)
        .replace("program = \"me\"", "program = \"you\"")
        .replace(&sha(b"a map"), "0000")
        .replace("[\"--srgb\"]", "[\"--srgb\", \"--auto-exposure\"]")
        .replace("[merge.why]", "[merge.why]\nhaze = \"it is not set\"");
    let plan = b.check(&text, &[]).unwrap();
    let all = plan.warnings.join("\n");
    for part in [
        "written for program you",
        "placement 0000",
        "lacks: --auto-exposure",
        "gives a reason for haze, which [merge] does not set",
    ] {
        assert!(all.contains(part), "{part} in {all}");
    }
}

/// The form that a later program may write: this one says no before it asks which stack it is for.
#[test]
fn another_format_or_a_reason_for_no_switch_is_refused() {
    let b = Bench::new("format");
    let good = b.text(RING);
    let other = good
        .replace("format = 0", "format = 1")
        .replace(&identity(&b.stack()).unwrap(), "of another stack");
    // Also where every section in it is one that this program knows.
    for more in ["", "[[step]]\ndo = \"mix\"\n"] {
        let said = format!("{:#}", b.check(&(other.clone() + more), &[]).unwrap_err());
        assert!(
            said.contains("written in format 1, and this program runs format 0 only"),
            "{said}"
        );
        assert!(
            said.contains("program = me") && !said.contains("belongs to another stack"),
            "{said}"
        );
        assert_eq!(
            said.contains("does not know: [step]"),
            !more.is_empty(),
            "{said}"
        );
    }
    let odd = good.replace("[merge.why]", "[merge.why]\nglint_rong = \"x\"");
    let said = format!("{:#}", b.check(&odd, &[]).unwrap_err());
    assert!(
        said.contains("in [merge.why]") && said.contains("no switch called glint_rong"),
        "{said}"
    );
}

/// What a recipe may hold and `strehl stack` does not do is named in the log.
#[test]
fn a_step_left_to_others_is_said() {
    let b = Bench::new("left");
    let hand = "\n[[hand]]\nwhat = \"fill\"\nhangs_on = \"master\"\n";
    let text = b.text(RING) + "[develop]\nprogram = \"a.py\"\n" + hand + hand;
    let log = b.check(&text, &[]).unwrap().lines().join("\n");
    assert!(
        log.contains("not done here: [develop], [[hand]] (2)"),
        "{log}"
    );
    let log = b.check(&b.text(RING), &[]).unwrap().lines().join("\n");
    assert!(!log.contains("not done here"), "{log}");
}

#[test]
fn what_ran_is_written_with_its_debts() {
    let b = Bench::new("made");
    let plan = b
        .check(
            &b.text(&format!("haze = \"relative-contrast\"\n{RING}")),
            &[("STREHL_HULL", "x")],
        )
        .unwrap();
    let mut environment: Vec<(String, String)> = plan
        .sets
        .iter()
        .map(|s| (s.switch.name.clone(), s.line.value.clone()))
        .collect();
    environment.push(("STREHL_DETAIL".into(), "crisp".into()));
    environment.push(("STREHL_ENERGY_LOO".into(), "on".into()));
    environment.push(("STREHL_GLINT_LAYER_CORE".into(), "12".into()));
    let text = plan
        .made(environment, Path::new("d/master.tiff"), "ff")
        .unwrap();
    let doc: DocumentMut = text.parse().unwrap();
    let rows = doc["switch"].as_array_of_tables().unwrap();
    let row = |word: &str| {
        rows.iter()
            .find(|r| r["name"].as_str().unwrap().ends_with(word))
            .unwrap()
    };
    let marks = |word: &str| row(word)["marks"].to_string();
    assert!(
        marks("COARSE_EVIDENCE").contains("NOT CLEARED")
            && marks("COARSE_EVIDENCE").contains("NOT TIMED")
    );
    assert!(marks("LAYER_RING").contains("NOT CLEARED"));
    assert_eq!(row("LAYER_RING")["why"].as_str(), Some("square glints"));
    assert!(marks("PIXEL_SHIFT").contains("default"));
    assert_eq!(row("DETAIL")["from"].as_str(), Some("the command"));
    let owed = doc["owed"].to_string();
    assert!(
        owed.contains("processor fold of a stack with short exposures"),
        "{owed}"
    );
    // A refused switch and a knob are owed for as well, so that a reader of `owed` alone is not misled.
    assert!(
        owed.contains("energy_loo = on: REFUSED")
            && owed.contains("glint_layer_core = 12: EXPERIMENT"),
        "{owed}"
    );
    let all = doc["marks"].to_string();
    assert!(
        all.contains("NOT CLEARED") && all.contains("NOT TIMED") && !all.contains("default"),
        "{all}"
    );
    assert!(
        doc["ignored_inherited"]
            .to_string()
            .contains("STREHL_HULL=x")
    );
}

/// The file travels with the picture: a private folder must not.
#[test]
fn no_folder_is_written_into_the_record() {
    let b = Bench::new("private");
    let plan = b
        .check_with(
            &b.text(RING),
            &[("STREHL_DEFECT_MAP", "C:/private/d.json")],
            &[],
        )
        .unwrap();
    let text = plan.made(vec![], Path::new("d/master.tiff"), "ff").unwrap();
    for private in [&*b.dir.to_string_lossy(), "private", "x/", "strehl-recipe-"] {
        assert!(
            !text.contains(private) && !text.contains(&private.replace('\\', "\\\\")),
            "{private} in {text}"
        );
    }
    assert!(
        text.contains("\"--srgb\"") && text.contains("--out=x.tif"),
        "{text}"
    );
}

/// An option can change the merge as much as a switch can.
#[test]
fn an_option_that_changes_the_merge_is_marked_and_owed_for() {
    let b = Bench::new("options");
    let options = [
        ("pyramid-select", "hard-max"),
        ("merge", "pyramid"),
        ("detail", "crisp"),
    ];
    let plan = b.check_with(&b.text(RING), &[], &options).unwrap();
    let log = plan.lines().join("\n");
    assert!(
        log.contains("--pyramid-select=hard-max  [EXPERIMENT, NOT CLEARED, NOT TIMED]"),
        "{log}"
    );
    let text = plan.made(vec![], Path::new("m.tiff"), "ff").unwrap();
    let doc: DocumentMut = text.parse().unwrap();
    let owed = doc["owed"].to_string();
    assert!(
        owed.contains("--pyramid-select=hard-max: EXPERIMENT"),
        "{owed}"
    );
    assert!(
        !owed.contains("--merge") && !owed.contains("--detail"),
        "{owed}"
    );
    assert!(doc["marks"].to_string().contains("NOT CLEARED"));
}

/// Two options with their values swapped are not the same command.
#[test]
fn swapped_values_are_told_apart() {
    let given = |words: &str| {
        crate::stack_options(format!("strehl stack . {words}").split(' ').map(Into::into)).unwrap()
    };
    let (a, b) = (
        given("--pyramid-gate 1.2 --pyramid-exponent 3 --out a"),
        given("--pyramid-gate 3 --pyramid-exponent=1.2 --out b"),
    );
    assert_eq!(
        difference(&a, &b),
        ["--pyramid-gate=1.2", "--pyramid-exponent=3"]
    );
    assert!(difference(&a, &a).is_empty());
}

/// The control that moves one frame in the census can change which placement is chosen: it is no machine switch.
#[test]
fn an_inherited_census_plant_is_dropped() {
    let b = Bench::new("plant");
    let plan = b
        .check(&b.text(RING), &[("STREHL_ALIGN_CENSUS_PLANT", "3:5:0")])
        .unwrap();
    assert_eq!(plan.ignored.len(), 1);
    assert_eq!(plan.kept.len(), 1, "{:?}", plan.kept);
}

/// The mark is on the picture that is looked at, not only on the master.
#[test]
fn the_marks_go_on_beside_a_developed_picture() {
    let b = Bench::new("carried");
    let (master, picture) = (b.dir.join("master.tiff"), b.dir.join("picture.png"));
    std::fs::write(&master, "a master").unwrap();
    std::fs::write(&picture, "a picture").unwrap();
    assert!(Carried::read(&master).unwrap().is_none());
    let plan = b.check(&b.text(RING), &[]).unwrap();
    let ring = plan
        .sets
        .iter()
        .find(|s| s.switch.word == "glint_ring")
        .unwrap();
    let environment = vec![(ring.switch.name.clone(), "layer".to_string())];
    let made = plan.made(environment, &master, &sha(b"a master")).unwrap();
    std::fs::write(beside(&master, MADE), made).unwrap();
    let after = |changed: &str| -> DocumentMut {
        std::fs::write(&master, changed).unwrap();
        Carried::read(&master)
            .unwrap()
            .unwrap()
            .finish(&picture, DEVELOPED, &[])
            .unwrap();
        std::fs::read_to_string(beside(&picture, MADE))
            .unwrap()
            .parse()
            .unwrap()
    };
    let doc = after("a master");
    assert_eq!(words(&doc, "marks"), ["NOT CLEARED", "NOT TIMED"]);
    assert!(words(&doc, "owed")[0].starts_with("glint_ring = layer: NOT CLEARED"));
    assert_eq!(doc["picture"].as_str(), Some("picture.png"));
    assert_eq!(doc["picture_sha256"].as_str(), Some(&*sha(b"a picture")));
    assert_eq!(doc["developed_from"].as_str(), Some("master.tiff"));
    assert!(words(&doc, "warnings").is_empty());
    assert!(words(&after("another"), "warnings")[0].contains("master has changed"));
    std::fs::write(beside(&master, MADE), "[broken").unwrap();
    assert!(Carried::read(&master).is_err() && refuse_without_marks(&master).is_err());
}

/// The desktop asks for a linear master and a picture in one run: both get the record.
#[test]
fn every_picture_of_the_run_gets_the_record() {
    let b = Bench::new("both");
    let (master, out) = (b.dir.join("master.tiff"), b.dir.join("out.png"));
    std::fs::write(&master, "a master").unwrap();
    std::fs::write(&out, "a picture").unwrap();
    b.check(&b.text(RING), &[])
        .unwrap()
        .finish(&[&master, &out], None)
        .unwrap();
    for (picture, bytes) in [(&master, "a master"), (&out, "a picture")] {
        let text = std::fs::read_to_string(beside(picture, MADE)).unwrap();
        assert!(text.contains(&sha(bytes.as_bytes())), "{text}");
        assert!(beside(picture, ".recipe.toml").exists());
    }
}

fn settings(pairs: &[(&str, &str)]) -> Vec<(String, String)> {
    let own = |(n, v): &(&str, &str)| (format!("STREHL_{n}"), v.to_string());
    pairs.iter().map(own).collect()
}

fn options(words: &[&str]) -> Vec<Given> {
    let command = ["strehl", "stack", "x", "--out", "x.tif"];
    crate::stack_options(command.iter().chain(words).map(|w| w.into())).unwrap()
}

/// A bare command with a switch that is not cleared: its picture says so, so nothing exports it unmarked.
#[test]
fn a_bare_command_leaves_a_record_of_an_uncleared_switch() {
    let b = Bench::new("bare");
    let (master, out) = (b.dir.join("master.tiff"), b.dir.join("out.png"));
    std::fs::write(&master, "a master").unwrap();
    std::fs::write(&out, "a picture").unwrap();
    let given = settings(&[
        ("PYRAMID_COARSE_EVIDENCE", "relative-contrast"),
        ("DEFECT_MAP", "D:/a/private/place/d.json"),
        ("ALIGN_TILES", "infocus"),
        ("DECODE_THREADS", "4"),
        ("SELF_FLAT", "0"),
        ("CACHE_DIR", "D:/a/private/place"),
    ]);
    let made = ByHand::note(&options(&["--gate", "3"]), given).expect("it has debts");
    made.finish(&b.stack(), "me", &[&master, &out]).unwrap();
    for (picture, bytes) in [(&master, "a master"), (&out, "a picture")] {
        let text = std::fs::read_to_string(beside(picture, MADE)).unwrap();
        let doc: DocumentMut = text.parse().unwrap();
        assert_eq!(
            doc["picture_sha256"].as_str(),
            Some(&*sha(bytes.as_bytes()))
        );
        assert_eq!(doc["files"].as_str(), Some(&*identity(&b.stack()).unwrap()));
        assert_eq!(
            words(&doc, "marks"),
            ["EXPERIMENT", "NOT CLEARED", "NOT TIMED"]
        );
        let owed = words(&doc, "owed");
        assert_eq!(owed.len(), 3, "{owed:?}");
        assert!(
            owed.iter()
                .any(|o| o.starts_with("haze = relative-contrast: NOT CLEARED"))
        );
        assert!(!text.contains("private/place"), "{text}");
        assert!(
            !text.contains("SELF_FLAT"),
            "a nought is no setting: {text}"
        );
        assert!(text.contains("STREHL_DECODE_THREADS=4"), "{text}");
        assert!(!beside(picture, ".recipe.toml").exists());
    }
    let said = format!("{:#}", refuse_without_marks(&master).unwrap_err());
    assert!(said.contains("NOT CLEARED"), "{said}");
}

/// An ordinary render over a marked picture takes its record away, also one from before the desktop's rename. A record
/// of these very pixels stays, and so does a file that is no record.
#[test]
fn an_ordinary_render_takes_away_the_record_of_the_picture_before() {
    let b = Bench::new("stale");
    let master = b.dir.join("master.tiff");
    let marked = || {
        std::fs::write(&master, "hazy").unwrap();
        let given = settings(&[("PYRAMID_COARSE_EVIDENCE", "relative-contrast")]);
        let made = ByHand::note(&options(&[]), given).unwrap();
        made.finish(&b.stack(), "me", &[&master]).unwrap();
    };
    marked();
    forget(&master).unwrap();
    assert!(refuse_without_marks(&master).is_err(), "it is that picture");
    std::fs::write(&master, "clean").unwrap();
    assert!(refuse_without_marks(&master).is_err(), "the stale record");
    forget(&master).unwrap();
    refuse_without_marks(&master).unwrap();
    assert!(master.is_file() && !beside(&master, MADE).exists());

    marked();
    let partial = beside(&before_the_rename(&master), MADE);
    std::fs::rename(beside(&master, MADE), &partial).unwrap();
    std::fs::write(&master, "clean").unwrap();
    forget(&master).unwrap();
    assert!(!partial.exists());

    let own = beside(&master, MADE);
    std::fs::write(&own, "somebody = \"else\"\n").unwrap();
    forget(&master).unwrap();
    assert!(own.is_file());
}

/// Nothing with a debt, no file: an ordinary render leaves what it left before.
#[test]
fn a_bare_command_without_a_debt_leaves_nothing() {
    let none = |pairs: &[(&str, &str)], words: &[&str]| {
        ByHand::note(&options(words), settings(pairs)).is_none()
    };
    assert!(none(&[], &[]));
    assert!(none(
        &[
            ("PIXEL_SHIFT", "remosaic"),
            ("DECODE_THREADS", "4"),
            ("GPU_FOLD", "off"),
            ("SELF_FLAT", ""),
            ("SELF_FLAT", "0"),
            ("CACHE_DIR", "D:/x"),
        ],
        &[
            "--merge",
            "pyramid",
            "--srgb",
            "--auto-exposure",
            "--exposure=1"
        ]
    ));
    // What the desktop's own controls send needs no record there. The desktop could not export the picture after it.
    let sent = [
        ("ALIGN_TILES", "ladder"),
        ("HIGHLIGHT_SHIFT", "refuse"),
        ("TONE_GROUND", "off"),
        ("GROUND_REGION", "off"),
        ("GUIDE_ALIGN", "on"),
        ("PIXEL_SHIFT", "remosaic"),
        ("PIXEL_SHIFT_ASSEMBLY", "gated"),
        ("RESTORE_GLINTS", "guard"),
        ("TEMPORAL_ENERGY", "on"),
        ("TIFF_COMPRESS", "deflate"),
        ("DEPTH_MAP", "on"),
    ];
    let asked = [
        "--merge",
        "pyramid",
        "--limit=8",
        "--binned",
        "--pyramid-gate=3",
        "--pyramid-bands=5",
        "--pyramid-exponent=2",
        "--pyramid-sharpen=1",
        "--resampler=lanczos3",
        "--fix-ca=off",
        "--refine-ca=off",
        "--cover=crop",
        "--detail=crisp",
    ];
    let mut desktop = sent.to_vec();
    desktop.push(("UI_PROGRESS", "1"));
    assert!(none(&desktop, &asked));
    // By hand each of them is a choice that somebody made, and is marked.
    assert!(!none(&sent, &[]) && !none(&[], &asked));
    // And the desktop's sign hides nothing that its controls do not send.
    desktop.push(("HULL", "unclamped"));
    assert!(!none(&desktop, &asked));
}

/// The first stage's records have no line `marks`, gave a refused switch no debt, let an option that changes the merge
/// pass in silence and kept the census plant as the machine's. The second stage carried such a record on as unmarked.
const FIRST_STAGE: &str = r#"format = 0
picture = "master.tiff"
command = ["stack", 'D:\a\b', "--merge", "pyramid", "--srgb", "--pyramid-select", "hard-max", "--out", 'x\p.tiff']
owed = [
  "strikes = reject: NOT TIMED: timings on both folds (rule 51); one whole processor fold",
  "haze = relative-contrast: NOT CLEARED, NOT TIMED: a processor fold",
]
machine = ["STREHL_ALIGN_CENSUS_PLANT=3:5:0", "STREHL_DECODE_THREADS=4"]

[[switch]]
name = "STREHL_SITE_HITS"
value = "reject"
marks = ["NOT TIMED"]

[[switch]]
name = "STREHL_ENERGY_LOO"
value = "on"
marks = ["REFUSED AS A DEFAULT"]

[[switch]]
name = "STREHL_ALIGN_TILES"
value = "infocus"
marks = ["default"]
"#;

#[test]
fn an_older_record_does_not_lose_its_marks() {
    let doc: DocumentMut = FIRST_STAGE.parse().unwrap();
    let (marks, owed) = marks_and_debts(&doc);
    assert_eq!(
        marks,
        [
            "EXPERIMENT",
            "NOT CLEARED",
            "NOT TIMED",
            "REFUSED AS A DEFAULT"
        ]
    );
    let all = owed.join("\n");
    for words in [
        "strikes = reject",
        "haze = ",
        "energy_loo = on: REFUSED",
        "--pyramid-select=hard-max",
        "census_plant",
    ] {
        assert_eq!(all.matches(words).count(), 1, "{words} in {all}");
    }
    assert!(
        !all.contains("align_tiles") && !all.contains("--merge"),
        "{all}"
    );
    // Only what `owed` says, as in the green scarab's record; then one that a second stage develop emptied.
    let owed_only = "owed = [\"glint_ring = layer: NOT TIMED: one whole stack\"]\n";
    for text in [owed_only.to_string(), format!("marks = []\n{owed_only}")] {
        assert_eq!(marks_and_debts(&text.parse().unwrap()).0, ["NOT TIMED"]);
    }
    let odd = marks_and_debts(
        &"command = [\"stack\", \".\", \"--no-such\"]"
            .parse()
            .unwrap(),
    );
    assert_eq!(odd.0, ["NOT CLEARED"]);
    let plain = marks_and_debts(
        &"command = [\"stack\", \".\", \"--srgb\"]\nowed = []"
            .parse()
            .unwrap(),
    );
    assert!(plain.0.is_empty() && plain.1.is_empty());
}

/// A region repair keeps the pixels of a marked master, so it keeps the marks, with a recipe and without.
#[test]
fn a_region_repair_keeps_the_record_of_the_master_it_repairs() {
    let b = Bench::new("repair");
    let (old, new) = (b.dir.join("old.tiff"), b.dir.join("new.tiff"));
    std::fs::write(&old, "a master").unwrap();
    std::fs::write(&new, "a repaired master").unwrap();
    std::fs::write(beside(&old, MADE), FIRST_STAGE).unwrap();
    let record = Carried::read(&old).unwrap().unwrap();
    let read = || -> DocumentMut {
        std::fs::read_to_string(beside(&new, MADE))
            .unwrap()
            .parse()
            .unwrap()
    };
    let given = vec![(
        "region-recipe".to_string(),
        vec!["C:/private/r.json".to_string()],
    )];
    record.finish(&new, REPAIRED, &given).unwrap();
    let doc = read();
    assert_eq!(doc["repaired_from"].as_str(), Some("old.tiff"));
    assert_eq!(
        doc["picture_sha256"].as_str(),
        Some(&*sha(b"a repaired master"))
    );
    let owed = words(&doc, "owed").join("\n");
    assert!(
        owed.contains("strikes = reject")
            && owed.contains("repaired with --region-recipe=r.json: EXPERIMENT"),
        "{owed}"
    );
    let plan = b.check(&b.text(RING), &[]).unwrap();
    plan.finish(&[&new], Some(&record)).unwrap();
    let doc = read();
    assert_eq!(doc["recipe"].as_str(), Some("b.recipe.toml"));
    assert!(words(&doc, "marks").contains(&"REFUSED AS A DEFAULT".to_string()));
    assert!(
        words(&doc, "owed")
            .join("\n")
            .contains("haze = relative-contrast")
    );
}

#[test]
fn a_region_repair_that_the_recipe_does_not_name_is_refused() {
    let b = Bench::new("region");
    let given = [("region-recipe", "r.json")];
    let error = |text: &str| {
        b.check_with(text, &[], &given)
            .map(|_| ())
            .unwrap_err()
            .to_string()
    };
    assert!(
        error(&b.text(RING)).contains("--region-recipe=r.json, which the recipe does not name")
    );
    let naming = |file: &str| {
        let text = b.text(RING);
        assert_eq!(text.matches("arguments = [").count(), 1, "{text}");
        text.replace(
            "arguments = [",
            &format!("arguments = [\"--region-recipe\", \"{file}\", "),
        )
    };
    assert!(error(&naming("other.json")).contains("does not name"));
    let plan = b.check_with(&naming("r.json"), &[], &given).unwrap();
    assert!(
        plan.lines()
            .join("\n")
            .contains("--region-recipe=r.json  [EXPERIMENT, NOT CLEARED, NOT TIMED]")
    );
}

/// The desktop asks this before it exports.
#[test]
fn a_marked_master_is_not_exported_without_its_marks() {
    let b = Bench::new("refuse");
    let open = b.dir.join("result.tiff");
    refuse_without_marks(&open).unwrap();
    for name in [
        "result.tiff",
        "master.tiff",
        "master.partial.tiff",
        "result.partial.tiff",
    ] {
        let record = beside(&b.dir.join(name), MADE);
        std::fs::write(&record, FIRST_STAGE).unwrap();
        let error = refuse_without_marks(&open).unwrap_err().to_string();
        assert!(
            error.contains("NOT CLEARED") && error.contains("strehl develop result.tiff"),
            "{error}"
        );
        std::fs::write(&record, "marks = []\nowed = []\n").unwrap();
        refuse_without_marks(&open).unwrap();
    }
    std::fs::write(b.dir.join("master.tiff"), "a master").unwrap();
    std::fs::write(beside(&open, MADE), FIRST_STAGE).unwrap();
    let error = refuse_without_marks(&open).unwrap_err().to_string();
    assert!(error.contains("strehl develop master.tiff"), "{error}");
}

/// A desktop render renames its files at the end, and a record would stay under the name before that.
#[test]
fn a_record_under_the_name_before_the_rename_is_found() {
    let b = Bench::new("renamed");
    let master = b.dir.join("master.tiff");
    std::fs::write(&master, "a master").unwrap();
    let early = b.dir.join("master.partial.tiff.made.toml");
    std::fs::write(&early, FIRST_STAGE).unwrap();
    let picture = b.dir.join("picture.png");
    std::fs::write(&picture, "a picture").unwrap();
    let marks = |of: &Path| {
        let carried = Carried::read(of).unwrap().expect("a record");
        carried.finish(&picture, DEVELOPED, &[]).unwrap();
        let text = std::fs::read_to_string(beside(&picture, MADE)).unwrap();
        let doc: DocumentMut = text.parse().unwrap();
        (words(&doc, "marks"), words(&doc, "owed"))
    };
    let (alone, debts) = marks(&master);
    assert!(
        alone.contains(&"NOT CLEARED".to_string()) && !debts.is_empty(),
        "{alone:?}"
    );
    // The desktop names the file that holds the marks.
    let said = refuse_without_marks(&master).unwrap_err().to_string();
    assert!(said.contains("master.partial.tiff.made.toml"), "{said}");
    // A record under its own name does not hide the other's marks.
    let own = "marks = [\"NOT TIMED\"]\nowed = [\"a = b: NOT TIMED: a timing\"]\n";
    std::fs::write(beside(&master, MADE), own).unwrap();
    let (both, owed) = marks(&master);
    assert!(alone.iter().all(|m| both.contains(m)), "{both:?}");
    assert!(both.contains(&"NOT TIMED".to_string()));
    assert!(debts.iter().all(|d| owed.contains(d)) && owed.iter().any(|o| o.starts_with("a = b")));
}
