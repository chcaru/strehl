"""C. The dark places as the owner would see them: 8 bit after Develop, today and two reads, at three displays; and light in DN by colour."""
from lib import *
for n, x, y, hx, hy, what in (('scarab', 4763, 5299, 90, 80, 'bare ground (the lane\'s)'), ('scarab', 4817, 5109, 60, 60, 'bare ground, drawn'), ('scarab', 4640, 5380, 40, 60, 'by the leg'), ('beetle', 5198, 3032, 30, 30, 'dark skin, the lane\'s +4.6'), ('beetle', 5310, 2913, 40, 40, 'bare ground (the lane\'s)'), ('dragonfly', 3330, 5000, 60, 60, 'dark cell')):
    x0, y0, *_ = frame(n); s = np.s_[max(y - y0 - OFF - hy, 0):y - y0 - OFF + hy, max(x - x0 - OFF - hx, 0):x - x0 - OFF + hx]; t, p = np.asarray(arm(n, 'today')[s]), np.asarray(arm(n, 'pits')[s]); o = '%-9s %d,%d %-28s today %s DN, two reads %s' % (n, x, y, what, t.mean((0, 1)).round(2), (p - t).mean((0, 1)).round(2))
    for d in 'nb': a, b = np.asarray(seen(n, 'today', d)[s]).astype(int), np.asarray(seen(n, 'pits', d)[s]).astype(int); o += ' | %s: mean %s to %s of 255, 99 %% %d to %d, greatest change %d' % (d, a.mean((0, 1)).round(2), b.mean((0, 1)).round(2), np.percentile(a, 99), np.percentile(b, 99), np.abs(a - b).max())
    print(o)
# all of the scarab's window under 8 DN when blurred by 6 px, 300 px in: what a viewer sees change there
for n in SUBJECTS:
    g = cv2.GaussianBlur(np.ascontiguousarray(arm(n, 'today')[..., 1]), (0, 0), 6.); m = g < 16; m[:244] = m[-244:] = False; m[:, :244] = m[:, -244:] = False
    if m.sum() > 2000:
        for d in 'nb': c = np.abs(np.asarray(seen(n, 'today', d)).astype('i2') - seen(n, 'pits', d)).max(2)[m]; print(n, 'dark px under 16 DN: %d; display %s: changed by over 2 of 255 %.2f %%, over 5 %.2f %%, 99.9 %% within %d' % (m.sum(), d, 100 * (c > 2).mean(), 100 * (c > 5).mean(), np.percentile(c, 99.9)))
