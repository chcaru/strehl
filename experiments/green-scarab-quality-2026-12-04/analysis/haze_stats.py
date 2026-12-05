"""How much light sits between the glints? Percentiles of master green in fixed crops, per arm, and the share of crop
light carried by the brightest sites. usage: haze_stats.py <crop> <tag>...
"""
import sys
import numpy as np

crop = sys.argv[1]
for tag in sys.argv[2:]:
    c = np.load(f"C:/strehl-scratch/gs-quality/bench/out/{tag}/crops.npz")[crop][..., 1]
    q = np.percentile(c, [5, 25, 50, 75, 95, 99, 99.9])
    srt = np.sort(c.ravel())[::-1]
    tot = np.maximum(srt, 0).sum()
    top1 = np.maximum(srt[: len(srt) // 100], 0).sum() / tot
    top10 = np.maximum(srt[: len(srt) // 10], 0).sum() / tot
    area1 = (c > 1.0).mean()
    area025 = (c > 0.25).mean()
    print(f"{tag:10s} p5 {q[0]:.4f} p25 {q[1]:.4f} p50 {q[2]:.4f} p75 {q[3]:.4f} p95 {q[4]:.3f} p99 {q[5]:.3f} p99.9 {q[6]:.2f}  mean {c.mean():.4f}  "
          f"light in top 1% {top1:.2f} top 10% {top10:.2f}  area above 0.25 {area025 * 100:.1f}% above 1.0 {area1 * 100:.1f}%")
