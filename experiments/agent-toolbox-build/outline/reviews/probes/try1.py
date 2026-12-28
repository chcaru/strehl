import pathlib, sys
p = pathlib.Path('G:/strehl-work/tb-review-outline/mut2/scripts/bench/outline.py'); s = p.read_text('utf-8'); a = "body |= smooth(new) | loose & up(cv2.dilate(new, disc(3)))"; assert s.count(a) == 1
p.write_text(s.replace(a, "k, lab, st, _ = comps(loose); hit = np.zeros(k, bool); hit[np.unique(lab[up(cv2.dilate(new, disc(3))) > 0])] = True; hit[0] = False; body |= smooth(new) | hit[lab].astype(np.uint8)"), 'utf-8')
