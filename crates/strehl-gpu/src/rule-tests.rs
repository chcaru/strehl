//! What a text for a rule is refused for, and what is said of it. No card.
use super::*;

const NEAR: &str = "// a pit's floor from the planes near the leading one
fn bounds(h: Here) -> vec2f {
    let off = abs(f32(h.plane) - field(NEAR, h));
    return vec2f(step(off, 4.0), 1.0);
}
";

fn near() -> Vec<String> {
    vec!["near".to_owned()]
}

/// The message that `text` is refused with, which names `line` where it is over 0.
fn refused(text: &str, arrays: &[String], line: usize, says: &str) {
    let why = match Rule::read(text, arrays) {
        Ok(rule) => panic!("taken, {} steps:\n{text}", rule.work),
        Err(why) => why,
    };
    assert!(why.contains(says), "{why:?} does not say {says:?}");
    if line > 0 {
        assert!(why.starts_with(&format!("line {line}: ")), "{why:?}");
    }
}

/// `body` as the inside of `bounds`, which begins on line 2.
fn inside(body: &str) -> String {
    format!("fn bounds(h: Here) -> vec2f {{\n{body}\nreturn vec2f(1.0);\n}}\n")
}

#[test]
fn the_rule_of_the_design_is_taken_as_it_is_written_there() {
    let rule = Rule::read(NEAR, &near()).expect("the design's own example");
    assert_eq!(rule.functions, ["bounds"]);
    assert!(rule.reads_plane);
    assert!((5..60).contains(&rule.work), "{} steps", rule.work);
    // Words of its own, with a table, a branch and a helper; the plane read by way of
    // a copy; no array; a comment in a comment.
    let own = "/* a /* nested */ note */
const LEVELS = array<f32, 3>(1.0, 2.0, 3.0);
struct Span { low: f32, high: f32 }
fn holds(s: Span, v: f32) -> bool { return v >= s.low && v < s.high; }
fn bounds(h: Here) -> vec2f {
    var g = h;
    g.x += 3.0;
    var out = vec2f(0.0, 1.0);
    if holds(Span(3.0, 40.0), g.plane) { out.x = 1.0; } else if h.plane > 60 { return vec2f(1); }
    switch i32(h.x) % 3 { case 0: { out.y = LEVELS[i32(h.y) % 3]; } default: {} }
    return out;
}";
    assert!(Rule::read(own, &[]).expect("a longer rule").reads_plane);
    let place_only = inside("if h.x > 4300 { return vec2f(0.0); }");
    assert!(
        !Rule::read(&place_only, &[])
            .expect("a rule of place")
            .reads_plane
    );
    // The array `near` with the plane never asked for.
    let array_only = inside("if field(NEAR, h) > 3.0 { return vec2f(0.0); }");
    assert!(
        !Rule::read(&array_only, &near())
            .expect("a rule of an array")
            .reads_plane
    );
}

#[test]
fn a_wrong_text_is_refused_with_its_line() {
    refused("", &[], 0, "no `bounds`");
    refused(
        "fn bound(h: Here) -> vec2f { return vec2f(1.0); }",
        &[],
        0,
        "It has `bound`",
    );
    refused(&inside("let a = 1.0 +;"), &[], 2, "expected");
    refused(&inside("\n\nlet a = b;"), &[], 4, "b");
    refused(
        "fn bounds(h: Here) -> vec2f {\n return vec2f(1.0);",
        &[],
        0,
        "at the end of the text",
    );
    refused(&inside("let a: u32 = 1.5;"), &[], 2, "");
    refused(
        "\nfn bounds(h: Here) -> f32 { return 1.0; }",
        &[],
        2,
        "fn bounds(h: Here) -> vec2f",
    );
    refused(
        "fn bounds(x: f32) -> vec2f { return vec2f(x); }",
        &[],
        1,
        "fn bounds(h: Here) -> vec2f",
    );
    refused(&inside("/* never closed"), &[], 2, "never closed");
    // A mistyped function would never run, and nobody would know.
    let two = format!("{NEAR}fn bouns(h: Here) -> vec2f {{ return vec2f(0.0); }}\n");
    refused(&two, &near(), 6, "nothing calls `bouns`");
    refused(
        "fn vote(h: Here) -> f32 { return 1.0; }",
        &[],
        1,
        "not built yet",
    );
}

#[test]
fn an_array_is_read_by_its_name_or_not_at_all() {
    refused(NEAR, &[], 3, "no array was handed in");
    refused(&NEAR.replace("NEAR", "NAER"), &near(), 3, "handed in: NEAR");
    refused(
        &inside("let a = field(0u, h);"),
        &near(),
        2,
        "handed in: NEAR",
    );
    refused(&inside(""), &near(), 0, "never reads it");
    refused(
        &inside("// NEAR in a note is no reading"),
        &near(),
        0,
        "never reads it",
    );
    for bad in [
        "Near", "1st", "", "a b", "a\u{e9}", "p", "comp", "acc_bank", "x__y", "x_",
    ] {
        assert!(Rule::read(NEAR, &[bad.to_owned()]).is_err(), "{bad:?}");
    }
    // A name of the text's own in its place, and `field(NEAR, h)` would read another array.
    for (own, line) in [
        ("let NEAR = 1u;", 2),
        ("var NEAR = 1u;", 2),
        ("\nlet NEAR: u32 = 1u;", 3),
        ("const NEAR = 1u;", 2),
    ] {
        let text = inside(&format!("{own}\nlet a = field(NEAR, h);"));
        refused(&text, &near(), line, "the name of an array");
    }
    let given = "fn of(NEAR: u32, h: Here) -> f32 { return field(NEAR, h); }\n";
    let text = format!("{given}{}", inside("let a = of(1u, h);"));
    refused(&text, &near(), 1, "the name of an array");
    refused(NEAR, &["near".into(), "near".into()], 0, "twice");
    let nine: Vec<String> = (0..9).map(|i| format!("a{i}")).collect();
    refused(NEAR, &nine, 0, "8 are the most");
}

#[test]
fn nothing_but_an_answer_for_one_pixel_is_taken() {
    // The engine's own buffers are no words of a rule's.
    refused(&inside("let a = work[7];"), &[], 2, "work");
    refused(&inside("let a = acc_ld(7u);"), &[], 2, "acc_ld");
    refused(&inside("let a = p.a.x;"), &[], 2, "p");
    // Nor can it bring one, or a program, or change what the engine's lines mean.
    let after = |line: &str| format!("{}{line}\n", inside(""));
    refused(
        &after("@group(0) @binding(1) var<storage, read_write> w: array<f32>;"),
        &[],
        5,
        "@",
    );
    refused(
        &after("@compute @workgroup_size(1) fn main() {}"),
        &[],
        5,
        "@",
    );
    refused(&after("var<private> kept: f32;"), &[], 5, "keeps nothing");
    refused(&after("var<workgroup> kept: f32;"), &[], 5, "keeps nothing");
    refused(&after("override n: u32 = 3;"), &[], 5, "override");
    refused("enable f16;\n", &[], 1, "enable");
    for word in [
        "min", "max", "f32", "clamp", "work", "field", "Here", "rule_yes",
    ] {
        let own = format!("fn {word}(a: f32) -> f32 {{ return a; }}\n{NEAR}");
        refused(&own, &near(), 1, "the engine has a word");
    }
    refused(
        &format!("alias f32 = i32;\n{NEAR}"),
        &near(),
        1,
        "the engine has a word",
    );
    refused(
        &format!("const NEAR = 3u;\n{NEAR}"),
        &near(),
        1,
        "handed in",
    );
    refused(
        &inside("workgroupBarrier();"),
        &[],
        2,
        "touches nothing else",
    );
    refused(&inside("let a = fma(h.x, h.y, 1.0);"), &[], 2, "not fma");
    refused(&inside("let a = dpdx(h.x);"), &[], 2, "");
    refused(&inside("let a = f64(h.x);"), &[], 0, "");
}

#[test]
fn every_rule_ends_and_asks_for_no_more_than_the_most() {
    refused(&inside("loop { }"), &[], 2, "no loop");
    refused(&inside("while h.x > 0 { }"), &[], 2, "no loop");
    refused(
        &inside("for (var i = 0; i < 3; i++) { }"),
        &[],
        2,
        "no loop",
    );
    refused(&inside("if h.x > 3 { loop { break; } }"), &[], 2, "no loop");
    let round = "fn a(x: f32) -> f32 { return b(x); }\nfn b(x: f32) -> f32 { return a(x); }\n";
    refused(&format!("{round}{}", inside("let y = a(h.x);")), &[], 0, "");
    // Twenty helpers, each calling the one before twice: a million calls in forty lines.
    let mut deep = "fn f0(x: f32) -> f32 { return x * x; }\n".to_owned();
    for i in 1..=20 {
        deep += &format!(
            "fn f{i}(x: f32) -> f32 {{ return f{0}(x) + f{0}(x + 1.0); }}\n",
            i - 1
        );
    }
    refused(
        &format!("{deep}{}", inside("let y = f20(h.x);")),
        &[],
        0,
        "are the most",
    );
    // As many steps as a rule may have, and a few more.
    let long = |n: usize| {
        let steps = "a = a * 1.5 + 1.0;\n".repeat(n);
        format!("fn bounds(h: Here) -> vec2f {{\nvar a = h.x;\n{steps}return vec2f(a);\n}}\n")
    };
    let one = Rule::read(&long(101), &[]).unwrap().work - Rule::read(&long(100), &[]).unwrap().work;
    let most = (MOST_WORK / one) as usize;
    assert!(Rule::read(&long(most - 5), &[]).is_ok());
    refused(&long(most + 5), &[], 0, "are the most");
    refused(
        &inside("var t: array<f32, 2000>; t[0] = 1.0;"),
        &[],
        0,
        "bytes at most",
    );
    refused(&"// \n".repeat(20_000), &[], 0, "are the most");
    // Deeper than the compiler goes: a refusal, not the end of the program.
    let nest = format!("let a = {}1.0{};", "(".repeat(5000), ")".repeat(5000));
    assert!(Rule::read(&inside(&nest), &[]).is_err());
    let nest = format!("let a = {}h.x;", "-".repeat(20_000));
    let _ = Rule::read(&inside(&nest), &[]);
}

#[test]
fn the_engines_part_of_the_text_is_what_the_kernels_need() {
    // The head of fold.wgsl ends where its helpers begin: were it cut elsewhere, a
    // rule would be compiled against other buffers.
    let head = head();
    assert!(head.contains("struct P {") && head.contains("fn acc_st("));
    assert!(head.contains("@binding(8) var<storage, read_write> rgbw: array<f32>;"));
    assert!(head.contains("@binding(9) var<storage, read> comp: array<u32>;"));
    assert!(!head.contains("@compute"));
    let kernels = KERNELS.matches("@compute").count();
    assert_eq!(kernels, ENTRY_POINTS.len());
    assert!(
        ENTRY_POINTS
            .iter()
            .all(|e| KERNELS.contains(&format!("fn {e}(")))
    );
}
