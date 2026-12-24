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
            "stack",
            &stack.to_string_lossy(),
            "--srgb",
            "--out",
            "x.tif",
        ]
        .map(str::to_string);
        check(
            &path,
            Here {
                stack: &stack,
                limit: None,
                arguments: &words,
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
        .replace("format = 0", "format = 3");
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
    assert!(marks("LAYER_RING").contains("NOT TIMED") && !marks("LAYER_RING").contains("CLEARED"));
    assert_eq!(row("LAYER_RING")["why"].as_str(), Some("square glints"));
    assert!(marks("PIXEL_SHIFT").contains("default"));
    assert_eq!(row("DETAIL")["from"].as_str(), Some("the command"));
    let owed = doc["owed"].to_string();
    assert!(
        owed.contains("processor fold of a stack with short exposures"),
        "{owed}"
    );
    assert!(
        doc["ignored_inherited"]
            .to_string()
            .contains("STREHL_HULL=x")
    );
}

#[test]
fn the_options_are_told_from_the_paths() {
    let words = |s: &str| s.split(' ').map(str::to_string).collect::<Vec<_>>();
    let command = words(
        "stack C:/none --merge pyramid --srgb --out a.tif --linear-master=b.tif --recipe c --detail crisp",
    );
    assert_eq!(
        options(&command),
        words("--merge pyramid --srgb --detail crisp")
    );
}
