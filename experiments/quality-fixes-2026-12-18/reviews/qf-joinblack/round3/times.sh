R=/g/strehl-work/qf-review-joinblack/r3; T=/g/strehl-work/qf-review-joinblack/target; B=/g/strehl-work/qf-review-joinblack/bin3; cd /g/strehl-work/qf-review-joinblack/src3
python -B - <<'E'
p='G:/strehl-work/qf-review-joinblack/src3/crates/strehl-core/src/pyramid-one-exposure.rs'; s=open(p,newline='').read()
s=s.replace('pub(super) const TIMES: f32 = 6.0;','pub(super) static TIMES: std::sync::LazyLock<f32> = std::sync::LazyLock::new(|| std::env::var("PROBE_TIMES").map_or(6.0, |v| v.parse().unwrap()));').replace('        TIMES\n','        *TIMES\n').replace('        TIMES\r\n','        *TIMES\r\n'); open(p,'w',newline='').write(s)
p='G:/strehl-work/qf-review-joinblack/src3/crates/strehl-core/src/pyramid.rs'; s=open(p,newline='').read(); s=s.replace('(sq[i] - ONE_EXPOSURE_TIMES *','(sq[i] - *ONE_EXPOSURE_TIMES *'); open(p,'w',newline='').write(s)
E
cargo test --locked --jobs 4 --release --no-run -p strehl-core --lib > $R/build-times.log 2>&1; echo "build $?"; cp $T/release/deps/$(grep -oE "strehl_core-[0-9a-f]+\.exe" $R/build-times.log | tail -1) $B/core-times.exe
for t in 6 0 2; do echo "TIMES $t"; PROBE_TIMES=$t $B/core-times.exe one_exposure --skip probe 2>&1 | grep -E "^test |panicked|DN"; done
