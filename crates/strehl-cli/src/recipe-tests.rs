use super::*;

const WHOLE: &str = r#"# A beetle.
format = 0

[stack]
label = "a beetle"   # any words
files = "aa"
placement = "bb"
planes = 131
frame = "upright, x y"

[engine]
program = "cc"
arguments = ["--merge", "pyramid", "--srgb"]
[engine.settings]
pixel_shift = "remosaic"

[merge]
haze = "relative-contrast"
strikes = "reject"
glint_layer_core = 8.0

[merge.why]
haze = { reason = "hairs back on the skin", at = [[1745, 5280], [1794, 5325]] }
strikes = { reason = "a blue speck", at = [8744, 5203] }
glint_layer_core = "tried"

[develop]
program = "lacquer.py"
numbers = { colour = 1.75 }

[[hand]]
what = "fill"
at = [2862, 1285]
hangs_on = "master"
why = "a crumb"

[made]
master = "dd"

[owed]
haze = "a check"
"#;

#[test]
fn a_whole_recipe_is_read() {
    let r = Recipe::parse(WHOLE).unwrap();
    assert_eq!(
        (r.label.as_str(), r.files.as_deref()),
        ("a beetle", Some("aa"))
    );
    assert_eq!(r.arguments, ["--merge", "pyramid", "--srgb"]);
    assert_eq!(r.settings[0].key, "pixel_shift");
    assert_eq!(r.merge[0].places, [[1745.0, 5280.0], [1794.0, 5325.0]]);
    assert_eq!(r.merge[1].places, [[8744.0, 5203.0]]);
    assert_eq!(
        (r.merge[2].value.as_str(), r.merge[2].why.as_deref()),
        ("8", Some("tried"))
    );
    assert_eq!(r.hands, 1);
    assert_eq!(r.steps, ["[develop]"]);
    assert!(r.unknown.is_empty() && r.loose_reasons.is_empty(), "{r:?}");
}

/// Rule 56: a recipe of a later program is read, what is new is reported, and the text comes back equal.
#[test]
fn a_recipe_from_the_future_is_kept_and_reported() {
    let future = WHOLE.replace("format = 0", "format = 7\nmood = \"dark\"")
        + "\n[shelf]\ntools = [{ name = \"x\", sha = \"y\" }]\n[[hand]]\nwhat = \"glow\"\nhangs_on = \"master\"\nlamp = 3\n";
    for text in [future.clone(), future.replace('\n', "\r\n"), WHOLE.into()] {
        let r = Recipe::parse(&text).unwrap();
        assert_eq!(r.to_text(), text, "written back equal");
        assert_eq!(r.merge.len(), 3);
        if r.format == 7 {
            assert_eq!(r.unknown, ["mood", "[hand 2] lamp", "[shelf]"]);
        }
    }
}

#[test]
fn a_wrong_form_is_refused_with_its_place() {
    let said = |from: &str, to: &str| {
        assert!(WHOLE.contains(from), "{from}");
        format!("{:#}", Recipe::parse(&WHOLE.replace(from, to)).unwrap_err())
    };
    assert!(said("hangs_on = \"master\"\n", "").contains("[hand 1] needs hangs_on"));
    assert!(
        said("hangs_on = \"master\"", "hangs_on = \"wall\"").contains("[hand 1] needs hangs_on")
    );
    assert!(said("[2862, 1285]", "[2862]").contains("[hand 1] at takes a place"));
    assert!(said("[8744, 5203]", "[-1, 5203]").contains("[merge.why.strikes] at"));
    assert!(said("\"reject\"", "true").contains("write \"on\" or \"off\""));
    assert!(said("program = \"lacquer.py\"", "program = 3").contains("[develop] program"));
    assert!(said("[stack]", "[stack").contains("not a TOML file"));
}

/// One wrong letter must not drop every merge switch and render on.
#[test]
fn a_misspelt_section_or_key_stops_a_recipe_of_this_format_by_name() {
    let said = |from: &str, to: &str| {
        assert!(WHOLE.contains(from), "{from}");
        format!(
            "{:#}",
            Recipe::parse(&WHOLE.replacen(from, to, 1)).unwrap_err()
        )
    };
    for (from, to, name) in [
        ("[merge]", "[merges]", "[merges]"),
        ("[engine.settings]", "[engine.setting]", "[engine] setting"),
        ("arguments =", "argument =", "[engine] argument"),
        (
            "reason = \"a blue",
            "reasons = \"x\", reason = \"a blue",
            "[merge.why.strikes] reasons",
        ),
        ("hangs_on =", "size_px = 3\nhangs_on =", "[hand 1] size_px"),
        ("# A beetle.\n", "mood = \"dark\"\n", "mood"),
    ] {
        let error = said(from, to);
        assert!(
            error.contains(&format!("has no {name}")) && error.contains("check the spelling"),
            "{error}"
        );
    }
    assert!(said("format = 0\n", "").contains("does not say its format"));
}
