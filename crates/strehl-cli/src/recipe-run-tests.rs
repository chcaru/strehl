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
        .replace("format = 0", "format = 3")
        .replace("[merge.why]", "[merges]\nhaze = \"off\"\n[merge.why]");
    let plan = b.check(&text, &[]).unwrap();
    let all = plan.warnings.join("\n");
    for part in [
        "written for program you",
        "placement 0000",
        "lacks: --auto-exposure",
        "format 3",
    ] {
        assert!(all.contains(part), "{part} in {all}");
    }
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
            .finish(&picture)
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
    assert!(Carried::read(&master).is_err());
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
        .finish(&[&master, &out])
        .unwrap();
    for (picture, bytes) in [(&master, "a master"), (&out, "a picture")] {
        let text = std::fs::read_to_string(beside(picture, MADE)).unwrap();
        assert!(text.contains(&sha(bytes.as_bytes())), "{text}");
        assert!(beside(picture, ".recipe.toml").exists());
    }
}
