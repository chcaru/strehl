"""Review only: a variant of relief.rs with two environment switches, to measure alternatives to the lane's two
departures. Never for the lane's branch.

- REVIEW_EDGE_STOPS: the ease's width in stops (the lane's 2).
- REVIEW_HOLD_Q: the quantile of today's subject light at or over which the hold's mean is taken (the lane's 0.5).
  0 holds the whole subject; 0.75 the brightest quarter.

  python variant_patch.py <relief.rs>
"""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding='utf-8')
a = """    let t = ((light / MATTE_LIGHT).log2() / EDGE_STOPS).clamp(0.0, 1.0);"""
b = """    static STOPS: std::sync::OnceLock<f32> = std::sync::OnceLock::new();
    let stops = *STOPS.get_or_init(|| {
        std::env::var("REVIEW_EDGE_STOPS")
            .ok()
            .and_then(|v| v.parse().ok())
            .unwrap_or(EDGE_STOPS)
    });
    let t = ((light / MATTE_LIGHT).log2() / stops).clamp(0.0, 1.0);"""
assert s.count(a) == 1
s = s.replace(a, b)
a = """        let mid = sorted.len() / 2;
        let median = *sorted.select_nth_unstable_by(mid, f32::total_cmp).1;"""
b = """        let q: f64 = std::env::var("REVIEW_HOLD_Q")
            .ok()
            .and_then(|v| v.parse().ok())
            .unwrap_or(0.5);
        let mid = ((sorted.len() as f64 * q) as usize).min(sorted.len() - 1);
        let median = *sorted.select_nth_unstable_by(mid, f32::total_cmp).1;"""
assert s.count(a) == 1
s = s.replace(a, b)
p.write_text(s, encoding='utf-8')
print('patched')
