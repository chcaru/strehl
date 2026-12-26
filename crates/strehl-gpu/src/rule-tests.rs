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
    assert!((64..120).contains(&rule.work), "{} steps", rule.work);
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
fn a_struct_of_its_own_is_not_asked_for_the_plane() {
    let own = "struct Mine { plane: f32, x: f32, y: f32, size: f32 }\n";
    let text = format!(
        "{own}{}",
        inside("let m = Mine(h.x, 2.0, 3.0, 4.0); if m.plane > 3.0 { return vec2f(0.0); }")
    );
    assert!(!Rule::read(&text, &[]).expect("its own words").reads_plane);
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
}

/// A review's rule, to the letter: it held the card until Windows reset the graphics
/// driver. It is only read here, and nothing dear is ever run to see what it does.
const LOST_THE_CARD: &str = "alias A = array<f32, 1024>;
fn bounds(h: Here) -> vec2f {
let k = u32(h.x) % 1024u; var s = h.y;
var t0: A; t0[k] = s; s += t0[(k + 7u) % 1024u];
var t1: A; t1[k] = s; s += t1[(k + 7u) % 1024u];
var t2: A; t2[k] = s; s += t2[(k + 7u) % 1024u];
var t3: A; t3[k] = s; s += t3[(k + 7u) % 1024u];
var t4: A; t4[k] = s; s += t4[(k + 7u) % 1024u];
var t5: A; t5[k] = s; s += t5[(k + 7u) % 1024u];
var t6: A; t6[k] = s; s += t6[(k + 7u) % 1024u];
var t7: A; t7[k] = s; s += t7[(k + 7u) % 1024u];
if s > 1e9 { return vec2f(0.0); }
return vec2f(1.0);
}
";

#[test]
fn the_variables_of_a_rule_have_few_bytes_in_any_shape() {
    refused(LOST_THE_CARD, &[], 1, "256 bytes at most");
    // The same with tables that are each small enough: the sum is not.
    let small = LOST_THE_CARD.replace("1024", "64");
    refused(&small, &[], 2, "more than 1024 bytes");
    // In a struct, and spread over helpers that each have little.
    let whole = "struct S { a: array<f32, 64>, b: array<f32, 64>, c: array<f32, 64>, d: vec4f,\n\
                 e: array<f32, 64> }\n";
    let text = format!("{whole}{}", inside("var s: S; s.a[1] = h.x;"));
    refused(&text, &[], 3, "more than 1024 bytes");
    let mut spread = String::new();
    for i in 0..5 {
        spread += &format!(
            "fn f{i}(x: f32) -> f32 {{ var t: array<f32, 60>; t[1] = x; return t[2]; }}\n"
        );
    }
    let all = "let y = f0(h.x) + f1(h.x) + f2(h.x) + f3(h.x)";
    refused(
        &format!("{spread}{}", inside(&format!("{all} + f4(h.x);"))),
        &[],
        5,
        "more than 1024",
    );
    let four = spread.lines().take(4).collect::<Vec<_>>().join("\n");
    assert!(Rule::read(&format!("{four}\n{}", inside(&format!("{all};"))), &[]).is_ok());
}

/// A table of nothing is written out by the compiler while it reads: its length is
/// looked at before.
#[test]
fn the_length_of_a_table_is_read_before_the_compiler_reads_it() {
    let most = "256 bytes at most";
    for (length, why) in [
        ("100000000", most),
        ("4294967295u", most),
        ("65", most),
        ("99999999999999999999", "as a number"),
        ("0x5F5E100", "as a number"),
        ("100000 * 1000", "as a number"),
        ("N", "as a number"),
    ] {
        let began = std::time::Instant::now();
        let text = format!(
            "const N = 100000000;\n{}",
            inside(&format!("let a = -array<f32, {length}>();"))
        );
        if length == "100000 * 1000" {
            refused(&text, &[], 3, most);
        } else {
            refused(&text, &[], 3, why);
        }
        refused(
            &format!("alias A = array<vec2f, {length}>;\n{}", inside("")),
            &[],
            1,
            "",
        );
        // 0.39 GB took far longer than this, and nothing here is that large.
        assert!(began.elapsed().as_secs() < 5, "{length}");
    }
    // Not in one another either, by any name.
    for inner in ["array<f32, 64>", "A", "S"] {
        let text = format!(
            "alias A = array<f32, 64>;\nstruct S {{ a: f32 }}\n{}",
            inside(&format!("var a: array<{inner}, 64>;"))
        );
        refused(&text, &[], 4, "holds numbers");
    }
    // Nor structs in structs: thirty lines of these would be 2^30 numbers.
    let mut nest = String::from("struct S0 { a: f32, b: array<vec2f, 8>, c: mat2x2f, }\n");
    assert!(Rule::read(&format!("{nest}{}", inside("var s: S0; s.a = h.x;")), &[]).is_ok());
    for i in 1..30 {
        nest += &format!("struct S{i} {{ a: S{0}, b: S{0} }}\n", i - 1);
    }
    let text = format!("{nest}{}", inside("let a = -S29();"));
    refused(&text, &[], 2, "no other struct");
    refused(
        &format!("alias F = f32; struct S {{ a: F }}\n{}", inside("")),
        &[],
        1,
        "by its own",
    );
    for name in ["mat9", "vec3i", "f32", "arrays"] {
        let text = format!("struct {name} {{ a: f32 }}\n{}", inside(""));
        refused(&text, &[], 1, "");
    }
    for right in ["f32, 8", "vec4<f32>, 8u", "vec2f,8", "bool , 3"] {
        let text = inside(&format!("var a: array<{right}>;"));
        assert!(Rule::read(&text, &[]).is_ok(), "{right}");
    }
}

/// The dear rule's smaller kin: a table is as many steps as it has numbers, through the
/// thread's own memory, each time it is read.
#[test]
fn a_table_counts_with_all_its_numbers_each_time() {
    let table = |name: &str, n: usize| {
        let numbers: Vec<_> = (0..n).map(|i| format!("{i}.5")).collect();
        format!("const {name} = array<f32, {n}>({});\n", numbers.join(", "))
    };
    let read = |tables: usize, n: usize, times: usize| {
        let all: String = (0..tables).map(|t| table(&format!("T{t}"), n)).collect();
        let reads: String = (0..tables * times)
            .map(|i| format!("a += T{}[(i + {i}) % {n}];\n", i % tables))
            .collect();
        format!(
            "{all}{}",
            inside(&format!("let i = i32(h.x); var a = 0.0;\n{reads}"))
        )
    };
    let work = |text: &str| Rule::read(text, &[]).unwrap().work;
    let (one, two) = (work(&read(1, 64, 1)), work(&read(1, 64, 2)));
    assert!(two - one >= 5 * 64, "{one} {two}");
    refused(&read(8, 64, 2), &[], 0, "are the most");
    // A table moved as a whole counts whole too.
    let moved = "var a: array<f32, 32>; var b: array<f32, 32>;\n";
    let [none, some] = [0, 10].map(|n| {
        let text = format!("{moved}{}", "a = b; b = a;\n".repeat(n));
        work(&inside(&text))
    });
    assert!(some - none >= 10 * 2 * 2 * 32, "{none} {some}");
}

#[test]
fn a_text_as_long_as_it_likes_is_refused_and_not_the_end() {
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
