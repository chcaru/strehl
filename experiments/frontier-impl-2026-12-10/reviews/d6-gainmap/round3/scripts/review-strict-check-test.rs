// Appended by the review to a scratch worktree of 53f19a312 (crates/strehl-edit/src/avif-gainmap-tests.rs), run with
// cargo test --locked -p strehl-edit --lib review_round3 -- --nocapture (exit 0, 1 passed; every case refused).
/// Review of round 3 (not part of the lane's tree): the strict checker against
/// malformed payloads the review chose: wrong version, wrong minimum version,
/// a three-channel payload flagged single-channel, a single-channel flag with
/// a one-channel payload (valid, must pass), reserved bits set, a negative
/// offset, an offset with a zero denominator, min above max, equal headrooms.
#[test]
fn review_round3_strict_check_negative_cases() {
    let good = GainMapMetadata {
        min: [-100, -100, -100],
        max: [100, 100, 100],
        gamma: [1; 3],
        offset: 1 << 18,
        base_headroom: 0,
        alternate_headroom: 1 << 24,
    }
    .payload();
    check_tmap(&good);
    let mut cases: Vec<(&str, Vec<u8>)> = Vec::new();
    let mut v = good.clone();
    v[0] = 1;
    cases.push(("version 1", v));
    let mut v = good.clone();
    v[1..3].copy_from_slice(&1u16.to_be_bytes());
    cases.push(("minimum version 1", v));
    let mut v = good.clone();
    v[5] &= 0x7f;
    cases.push(("three channels flagged as one", v));
    let mut v = good.clone();
    v[5] |= 0x01;
    cases.push(("reserved bit set", v));
    let mut v = good.clone();
    v[22 + 24..22 + 28].copy_from_slice(&(-(1i32 << 18)).to_be_bytes());
    cases.push(("negative base offset", v));
    let mut v = good.clone();
    v[22 + 36..22 + 40].copy_from_slice(&0u32.to_be_bytes());
    cases.push(("alternate offset denominator 0", v));
    let mut v = good.clone();
    v[22..22 + 4].copy_from_slice(&200i32.to_be_bytes());
    cases.push(("min above max", v));
    let mut v = good.clone();
    v[6..10].copy_from_slice(&(1u32 << 24).to_be_bytes());
    v[10..14].copy_from_slice(&(1u32 << 24).to_be_bytes());
    cases.push(("equal headrooms", v));
    for (name, bad) in &cases {
        let refused = std::panic::catch_unwind(|| check_tmap(bad)).is_err();
        println!("review case {name}: refused {refused}");
        assert!(refused, "{name} passed the strict check");
    }
    let mut one = good[..6 + 16 + 40].to_vec();
    one[5] &= 0x7f;
    let ok = std::panic::catch_unwind(|| check_tmap(&one)).is_ok();
    println!("review case one-channel payload, flagged one channel: accepted {ok}");
    assert!(ok);
}
