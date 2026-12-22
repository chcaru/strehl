"""Reviewer's sweep build: a scratch copy of 424552f9e whose RANK_GROWTH is read from REVIEW_RANK_GROWTH (unset 4.0).
The code under review is not touched."""
import pathlib

S = pathlib.Path('C:/strehl-scratch/impl/qf-review-flakeline/sweep-src/crates')


def sub(f, a, b):
    p = S / f
    t = p.read_bytes().decode('utf-8')
    assert t.count(a) == 1, (f, a, t.count(a))
    p.write_bytes(t.replace(a, b).encode('utf-8'))


sub('strehl-core/src/pyramid.rs', 'const RANK_GROWTH: f32 = 4.0;', '''pub fn review_rank_growth() -> f32 {
    static G: std::sync::OnceLock<f32> = std::sync::OnceLock::new();
    *G.get_or_init(|| {
        std::env::var("REVIEW_RANK_GROWTH").map_or(4.0, |v| {
            let g = v.trim().parse().expect("REVIEW_RANK_GROWTH");
            eprintln!("REVIEW BUILD: rank growth {g}");
            g
        })
    })
}''')
sub('strehl-core/src/pyramid.rs', '(1.0 + RANK_GROWTH * (over - 1.0))', '(1.0 + review_rank_growth() * (over - 1.0))')
sub('strehl-gpu/src/context.rs', 'strict::compile(SHADER)?;', '''strict::compile(&{
        let old = "(1.0 + 4.0 * (over - 1.0))";
        assert_eq!(SHADER.matches(old).count(), 1);
        SHADER.replace(
            old,
            &format!("(1.0 + {:?} * (over - 1.0))", strehl_core::pyramid::review_rank_growth()),
        )
    })?;''')
print('patched')
