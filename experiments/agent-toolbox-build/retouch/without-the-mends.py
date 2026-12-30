"""Each mend of `retouch` taken out by itself, and the test that asks for it: green with it, red without.
    git archive HEAD scripts | tar -x -C COPY
    python -B without-the-mends.py COPY/scripts
It writes nothing into the copy: the mended text is run in memory. It never runs on a checkout by mistake: name the copy."""
import contextlib
import importlib.util
import inspect
import io
import os
import pathlib
import sys
import unittest

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
root = pathlib.Path(sys.argv[1]).resolve()
src = root / 'bench/retouch.py'
sys.path.insert(0, str(root))
good = src.read_text('utf-8')
spec = importlib.util.spec_from_file_location('T', root / 'test-bench-retouch.py')
T = sys.modules['T'] = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)
RT = T.RT
assert str(root).lower() in RT.__file__.lower(), RT.__file__
M = [
 ('along .27', ' if new <= NEW and (', ' if (', ['test_skin_that_brings_a_thing_of_its_own_is_refused_along_a_line_too']),
 ('along KeyError', "new = _brings(tool, a, c, hole, all_, to, top)", "new = tool._lay(a, step['box'], m, all_, 'skin', to, step['why'])['new']", ['test_a_band_runs_on_under_a_cover']),
 ('master', "if out.parent.is_dir() and any(", "if False and any(", ['test_each_closed_place_is_tried_once_and_refused']),
 ('depth', "    if light.dtype == dtype:", "    if True:", ['test_light_of_another_depth_is_brought_to_the_codes_of_the_picture']),
 ('page', "    _stays_on_the_page(a, step, ground)\n", "", ['test_a_part_that_would_leave_the_page_is_refused']),
 ('idle', "    if some := [k for k, on in asked.items() if on]:", "    if some := []:", ['test_what_would_do_nothing_is_refused_and_not_dropped']),
 ('untouched', "    if not found.asked: ", "    if False: ", ['test_a_step_that_changes_nothing_claims_no_look']),
 ('stale', "s if s['n'] < first else s | stale", "s", ['test_a_count_does_not_outlive_the_picture_that_it_was_made_on']),
 ('order', "under = above if ask['under'] is None", "under = [] if ask['under'] is None", ['test_a_limb_is_laid_by_the_order_of_the_body', 'test_what_hangs_on_a_part_keeps_its_own_place_in_the_order']),
 ('order, each piece', "[k for k, g in enumerate(goes) if names.index(g) < names.index(n)]", "list(range(len(goes)))", ['test_what_hangs_on_a_part_keeps_its_own_place_in_the_order']),
 ('order, hidden px stay', "            kept = cv2.erode(", "            kept = 0 * cv2.erode(", ['test_a_limb_is_laid_by_the_order_of_the_body']),
 ('hidden px do not travel', "    if not (on & over).any():", "    if True:", ['test_px_that_an_upper_part_hides_do_not_travel', 'test_a_leg_under_another_takes_no_skin_of_it_along']),
 ('they are drawn and marked so', "np.where(new, MARKS.index('drawn'), MARKS.index(step['mark']))", "MARKS.index(step['mark'])", ['test_px_that_an_upper_part_hides_do_not_travel']),
 ('light of both at the edge', "disc(2)) > 0 ", "disc(0)) > 0 ", ['test_px_that_an_upper_part_hides_do_not_travel']),
 ('turned twice', "    place = whole if others else lies", "    place = lies", ['test_a_leg_that_was_turned_goes_on_from_there']),
 ('gate, no list to paste', "Look at each place. One that may stay goes into accept= by its x and y, and the record keeps it", "accept={[(e.x, e.y) for e in made]}", ['test_the_refusal_gives_no_list_to_paste']),
 ('gate, cut ends first', "(f'Skin was cut and ends in the open at {say(cut)}. ' if cut else '')\n", "f'At {say(some)}. '\n", ['test_the_refusal_gives_no_list_to_paste']),
 ('gate', "        raise no\n", "", ['test_a_made_edge_is_accepted_or_nothing_is_written']),
 ('gate, every made edge', "    made, places = _made_edges(found) or []", "    made, places = ends or []", ['test_a_made_edge_that_is_no_cut_end_stops_the_call_too']),
 ('gate, a wrong place', "    if wrong := [p for p in places if not any(at(e, p) for e in made)]:", "    if wrong := []:", ['test_a_made_edge_is_accepted_or_nothing_is_written']),
 ('no ground', "if off <= NOISE * top / 255 else", "if True else", ['test_skin_that_fills_the_frame_is_no_ground']),
 ('black in a full frame', "    if black.mean() > .05: ", "    if False: ", ['test_a_frame_that_is_mostly_skin_still_has_its_black_ground']),
 ('given light too small', "raise ValueError(f'the given light covers", "str(f'the given light covers", ['test_given_light_that_is_smaller_than_the_part_is_refused']),
 ('named too wide', "        if wide > 1 and", "        if False and", ['test_a_leg_that_is_named_too_wide_is_told']),
 ('squeezed', ".max() >= SQUEEZE:", ".max() >= 999:", ['test_a_joint_that_squeezes_its_skin_is_told']),
 ('tip first', "            if lies == [False, True]:", "            if False:", ['test_joints_from_the_tip_to_the_root_are_told']),
 ('many places', "    if X.ndim == 2 and max(X.shape) < 32000:", "    if True:", ['test_places_are_read_however_many_there_are']),
 ('glow', "    if len(i):  ", "    if False:  ", ['test_the_glow_of_a_leg_goes_with_it']),
 ('counts', "MARKS.index(step['mark'])), fill), 0)", "MARKS.index(step['mark'])), MARKS.index(step['mark'])), 0)", ['test_the_marks_are_counted_from_the_two_files']),
 ('cut ends', "    return [e for e in made if beside(e.box)]", "    return []", ['test_a_cut_end_in_the_open_is_named']),
 ('cut ends, all', "    return [e for e in made if beside(e.box)]", "    return made", ['test_a_cut_end_in_the_open_is_named']),
 ('proof', "after[r.marks == 0])", "after[r.marks >= 0])", ['test_what_is_drawn_stays_inside_its_mask_and_the_page_says_how_to_prove_it']),
 # what the review found that no test held, and a second door
 ('gate, each edge', "if some := [e for e in made if not any(at(e, p) for p in places)]:", "if some := [e for e in made if not places]:", ['test_each_made_edge_must_be_named']),
 ('first picture, without', "        if not base['path'].is_file() or ph.fingerprint(base['path']) != base['sha256']:", "        if False:", ['test_a_first_picture_that_changed_is_refused_at_every_door']),
 ('first picture, a step more', "if not first.is_file() or ph.fingerprint(first) != note['first']['sha256']:", "if False:", ['test_a_first_picture_that_changed_is_refused_at_every_door']),
 ('changed by a hand', "if not note or note.get('sha256') != sha:", "if not note:", ['test_a_file_that_a_hand_changed_is_a_first_picture']),
 ('read again', "if (np.asarray(Covering._read(part, tiff)) != a).any():", "if False:", ['test_nothing_is_written_over_and_what_was_written_is_read_again']),
 ('a master itself', "if _kind(path) and ph.is_master(path):", "if False:", ['test_nothing_is_written_over_and_what_was_written_is_read_again']),
 ('another rule', "if note.get('rule') != RULE and not (", "if False and not (", ['test_steps_of_another_rule_are_refused']),
 ('masks go through steps', "big[at[1] - t:", "return m, at\n        big[at[1] - t:", ['test_a_fault_is_covered_where_an_earlier_step_took_it']),
 ('the shot goes along', "    out = np.array(shot[c])\n", "    return here\n", ['test_the_shot_goes_along_with_the_light']),
 ('earlier steps move the shot', "shot = _along(s, shot, (0, 0))", "pass", ['test_the_shot_goes_along_with_the_light']),
 ('marks that came back', "self.marks[~differs] = 0", "pass", ['test_px_that_came_back_carry_no_mark']),
 ('wholly hidden', "if not got.any() and not k:", "if False:", ['test_what_lies_wholly_under_another_part_has_no_light']),
 ('a hidden lender', "        if not got.any():\n            raise ValueError(f'{lender[\"name\"]!r}", "        if False:\n            raise ValueError(f'{lender[\"name\"]!r}", ['test_what_lies_wholly_under_another_part_has_no_light']),
 ('a lender brings its own', "got, way = _took(*m, ups, p)", "got, way = m[0], None", ['test_a_lender_brings_nothing_of_what_lies_on_it']),
 ('under=, no body', "if not others and ask['under']:", "if False:", ['test_an_upper_part_of_no_body_keeps_its_skin']),
 ('under=, no body, ends where it is named', "for u in others or above]", "for u in others]", ['test_an_upper_part_of_no_body_keeps_its_skin']),
 ('light=place', "if step['light'] == 'place':", "if False:", ['test_light_place_brings_the_part_to_the_light_that_stands_there']),
 ('light from elsewhere over the old picture', "    if step['by'] != 'itself':  ", "    if False:  ", ['test_every_px_is_the_mix_that_the_mask_says', 'test_a_small_light_under_the_rim_keeps_its_height', 'test_the_call_says_nothing_that_nobody_expected']),
 ('what is replaced goes', "keep = np.clip(2 * (show + 1 / 64) / np.maximum(left, 1 / 64) - 1, 0, 1)", "keep = np.ones_like(show)", ['test_a_slim_part_leaves_nothing_of_the_broad_one_that_it_replaces']),
 ('given ground is told', "        if step['by'] != 'itself':\n            step['told']", "        if False:\n            step['told']", ['test_given_light_that_is_ground_is_told']),
 ('lent ground is told', "        if step['by'] != 'itself':\n            step['told']", "        if step['by'] == 'given':\n            step['told']", ['test_lent_light_that_is_ground_is_told_too']),
 ('the older rule', " and not (note.get('rule') == 'arcs 1' and all(", " and not (False and all(", ['test_the_older_rule_is_taken_where_it_drew_the_same']),
 ('the older rule, lent light', "all(s['kind'] == 'cover' or s['by'] == 'itself' and (s.get('others') or not s.get('under')) for s in note['steps'])", "True", ['test_the_older_rule_is_taken_where_it_drew_the_same']),
 ('marks, the record', "            _say_record(base['path'], part, was, lent)\n", "", ['test_a_marked_picture_keeps_each_of_its_marks', 'test_a_record_of_other_pixels_is_not_made_true']),
 ('marks, the file\'s words', "            _say_words(base['path'], part, [*was, *(m for one in lent for m in one['marks'])], tiff)\n", "", ['test_a_marked_picture_keeps_each_of_its_marks', 'test_a_png_keeps_what_it_says_of_its_colours']),
 ('marks, a record that does not fit', "    elif old.is_file():\n", "    elif False:\n", ['test_a_record_of_other_pixels_is_not_made_true']),
 ('marks, a record of other pixels', "return said if str(said.get('picture_sha256', '')).lower() == closed.sha(picture) else None", "return said", ['test_a_record_of_other_pixels_is_not_made_true']),
 ('marks, a line of what nobody knows', "    if said is not None:\n        top", "    if said is not None and not was.unknown:\n        top", ['test_a_copy_with_its_record_keeps_what_was_lent_to_it', 'test_each_reader_of_a_record_says_what_was_lent']),
 ('marks, lent twice, one line', '["picture", "picture_sha256", *more]', '["picture", "picture_sha256"]', ['test_a_copy_with_its_record_keeps_what_was_lent_to_it']),
 ('marks, lent twice, both', "        more = {k: said.get(k, []) + v for k, v in more.items()}\n", "", ['test_a_copy_with_its_record_keeps_what_was_lent_to_it']),
 ('marks, a table of its own', "maxsplit=1, flags=re.M)", "maxsplit=0, flags=0) if False else (old.read_text('utf-8-sig'), '', '')", ['test_a_marked_picture_keeps_each_of_its_marks']),
 ('marks, a word in a sentence', "return [m for m in marks if m not in said]", "return [m for m in marks if m not in words]", ['test_a_marked_picture_keeps_each_of_its_marks']),
 ('marks, a record is there', ", out.with_name(out.name + '.made.toml')):", "):", ['test_a_record_that_lies_there_already_is_not_written_over']),
 ('the older rule, under= of no body', "s['by'] == 'itself' and (s.get('others') or not s.get('under'))", "s['by'] == 'itself'", ['test_an_older_file_that_would_come_out_otherwise_is_refused']),
 ('a place for words', "                _place_for_words(part, words.encode())\n", "                tifffile.imwrite(part, tifffile.imread(part), photometric='rgb', description=words.encode(), metadata=None)\n", ['test_a_file_without_words_keeps_all_else_that_it_says']),
 ('marks of lent light', "lent = [ask['lent'] for ask in asked if ask.get('lent')]", "lent = []", ['test_light_that_another_file_lends_brings_its_marks']),
 ('nobody knows the first one', "unknown=[] if old.is_file() else was.unknown)", "unknown=[])", ['test_light_that_another_file_lends_brings_its_marks']),
 ('a pattern is measured', "bool(said['kind'] == 'skin' and band.std() > PATTERN)", "False", ['test_a_pattern_is_seen_without_being_told']),
 ('a ground of its own', "if (mid == 0).all() and not v[bare].any():", "if True:", ['test_a_ground_that_is_not_black_is_laid_again_with_its_own_grain']),
 *[(name, a, b, ['test_words_that_mean_nothing_are_refused']) for name, a, b in (
     ('another size, part', "if part.S is not None and tuple(part.S.size) != (W, H):", "if False:"), ('another size, shot', "if a.shape[1::-1] != size:", "if False:"),
     ('three colours', "if by.light.ndim != 3 or by.light.shape[2] != 3:", "if False:"), ('strength', "if not 0 < strength <= 1:", "if False:"),
     ('as many joints', "if len(lender.joints) != len(joints if joints is not None else where.joints):", "if False:"), ('a lender without joints', "if getattr(lender, 'joints', None) is None:", "if False:"),
     ('one colour', "if a.dtype not in (np.uint8, np.uint16) or a.ndim != 3:", "if False:"), ('who', "    if not str(who).strip():", "    if False:"), ('another mark', "if mark not in ('drawn', 'chosen'):", "if False:"),
     ('no part there', "raise LookupError(f'no part {part!r} lies at ({x}, {y}) by any step')", "pass"))],
]
def run(text, tests):
    # the module is run anew in place, and the call registry keeps its page
    ns = RT.__dict__
    sys.modules['bench.help'].CALLS.pop('retouch', None)
    exec(compile(text, str(src), 'exec'), ns)
    T.retouch = T.bench.retouch = ns['retouch']
    out = io.StringIO()
    with contextlib.redirect_stdout(io.StringIO()):
        r = unittest.TextTestRunner(out).run(unittest.TestSuite(next(c for c in (T.Moves, T.SoftRims, T.CarriedMarks) if hasattr(c, t))(t) for t in tests))
    return r, [e[1].strip().splitlines()[-1][:170] for e in r.failures + r.errors]
for name, a, b, tests in M:
    assert good.count(a) == 1, (name, good.count(a))
    ok, why0 = run(good, tests); bad, why = run(good.replace(a, b), tests)
    print(f'{name}: with it {"green" if ok.wasSuccessful() else "RED " + str(why0)}; without {"GREEN, asks nothing" if bad.wasSuccessful() else f"red, {len(bad.failures)+len(bad.errors)} of {len(tests)}: {why}"}', flush=True)
# the lines of two other modules that read the record beside a file: one function at a time, run anew in its module
TEXTS = {name: inspect.getsource(getattr(of, name)) for of, name in ((T.DV, 'marks_of'), (T.history, '_record_beside'))}
for of, name, a, b in ((T.DV, 'marks_of', " + _told_beside(p.path, 'lent')", ''), (T.DV, 'marks_of', " + _told_beside(p.path, 'handed')", ''),
                       (T.history, '_record_beside', " + said.get('lent', [])", ''), (T.history, '_record_beside', " + said.get('lent_owed', [])", ''), (T.history, '_record_beside', "unknown=said.get('unknown', [])", 'unknown=[]')):
    text = TEXTS[name]
    assert text.count(a) == 1, (name, a, text.count(a))
    answers = []
    for its in (text, text.replace(a, b)):
        exec(its, of.__dict__)
        answers.append(run(good, ['test_each_reader_of_a_record_says_what_was_lent']))
    exec(text, of.__dict__)
    (ok, why0), (bad, why) = answers
    print(f'{of.__name__}.{name},{a}: with it {"green" if ok.wasSuccessful() else "RED " + str(why0)}; without {"GREEN, asks nothing" if bad.wasSuccessful() else f"red: {why}"}', flush=True)
