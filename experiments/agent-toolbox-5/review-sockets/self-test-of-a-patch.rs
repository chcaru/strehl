//! Copied into `crates/strehl-gpu/tests/` for a run and taken out again: what the card's own test says of
//! a patch, for this is what `auto` asks before a whole render. One patch a process: `REVIEW_PATCH=<file>`.
#[test]
#[ignore = "needs the card and a patch"]
fn what_the_self_test_says_of_a_patch() {
    let file = std::env::var("REVIEW_PATCH").expect("REVIEW_PATCH");
    if file != "none" {
        let text = std::fs::read_to_string(&file).expect("the patch");
        println!("REPLACES {:?}", strehl_gpu::put_shader_patch(&text));
    }
    let kept = std::env::var_os("REVIEW_KEEP").map(std::path::PathBuf::from);
    println!("FOLD {:?}", strehl_gpu::self_test(kept.as_deref()));
    println!("HAZE {:?}", strehl_gpu::self_test_relative(kept.as_deref()));
    if let Some(dir) = kept {
        for f in std::fs::read_dir(dir).expect("kept").flatten() {
            println!("KEPT {}", f.file_name().to_string_lossy());
        }
    }
}
