import json,re
m={l.split('*')[-1].strip().replace('G:/strehl-work/',''):l[:64] for l in open('log/masters.txt')}
def br(f): return [dict(zip(('break','exit','tests_failed'),(p[0].strip(),int(p[1].split()[1]),eval(re.match(r'\s*(\[.*?\])',p[3])[1])))) for p in (l.split('|') for l in open(f) if '| exit' in l)]
r=dict(lane='qf-keyarea',head='2c1af25c6',base='6db5aa103',merge_with_main_tree='48c1efc27b65cc8a2f5f7aa82b4f02ea12bc3273',
 builds=dict(new_cli='57eb77528c77c6bdfb71e9c02e905b11524877e438f73424eeb6a2f065328063',new_desktop='eb9d7a137e2e978a09971be7dd47577702be5bbf226b381bca5a8052b187613c',candidate_26_cli='fc01530b56dd074d021beb2871703dac295d09fcce94bcf841df5d491cb467a8',candidate_26_desktop='6a674cd2ca852d65f64b2a9f16467ba8a3a522a2c0c8b17135c481bcbf253c50'),
 masters=m,
 names=dict(p4='rusty scarab',p5='green scarab',p6='moth',dfly='dragonfly',stern='Sternocera'),
 no_areas_against_candidate_26={'p4 HDR':'0026276a3f6a0850','p4 Web':'f19cac9a64519072','p4 plate 7 degrees, Relief 1, TIFF':'0 pixels','p5 Relief 1 TIFF':'0 pixels','p5 Relief 1 HDR':'28e5c0d3383e883f','p5 Relief 1 Web':'1f425315d4d20c29','p6 seeded, Relief 1, TIFF':'0 pixels','desktop previews, Relief 1/0/1':['1fe7af9af99f016e','39bbfe6a37e642ad','1fe7af9af99f016e']},
 changed_outside=dict(p4_relief=0,dfly=0,dfly_relief=0,p6_seeded_relief=0,stern_inside=0,stern_careless=0,p4_plate_quarter_relief=0,p4_plate_7_relief_beyond_4px=0),
 changed_inside=dict(p4_relief=1960360,dfly=18542547,dfly_relief=18925270,p6_seeded_relief=4262306,stern_inside=1083216,stern_careless=3109864,p4_plate_quarter_relief=1748370,p4_plate_7_relief=1853899),
 inside_against_key_off_largest_code=1,
 border_extra_step_of_255_at_plus_3_stops=dict(p4_keep=.15,p4_black=94.4,p6_keep=.11,p6_black=2.2,dfly_keep=16.3,dfly_black=16.3),
 careless_ground_brightest_channel_of_255=dict(p4=[1.4,1.7],dfly=[6.6,30.0],p6=[.6,.7],stern=[.2,.4]),
 ground_rule_percent_kept_black_patch_2M_opening_0_5_20px=dict(p4_careful=[100,99.9,98.9],p4_careless=[100,99.8,99],dfly_careful=[0,0,0],dfly_careless=[81.3,81.2,81.2],p6_careless=[0,0,0],stern_careful=[39.9,9.1,.7],stern_careless=[78.6,65.9,62.9]),
 ground_rule_opening_20px_patch_2M_500k_100k=dict(p6_careless=[0,60.3,78.4],stern_careful=[.7,.7,.7],stern_careless=[62.9,64.3,64.3],dfly_careless=[81.2,81.2,81.2],p4_careless=[99,99,99]),
 peak_private_GB_dragonfly_relief_1=dict(no_area=[3.3,3.5,3.3,3.5],keep=[4.4,4.4,4.5,4.4]),
 desktop_equals_command_line=dict(Web=['6cb80fba9cdf976a',2713425],Print=['3fa676a3d17391fe',361310458]),
 reused_region_name='candidate 26 deletes region-copy-1 and makes another: the new build gives Keep to the new one, no warning',
 smooth_py=dict(corner_arms='whole region moved about 7 px after the zoom; the picture is developed once, on release',lasso='draws a region'),toggle_py='fails at max_side 2048; with 1024 three pictures, each repeated exactly',
 breaks=br('log/breaks1.txt')+br('log/breaks2.txt'),timing_test=open('log/flaky.txt').read().splitlines())
import os
r['uncaught_again_with_whole_suites']=br('log/breaks3.txt')+br('log/breaks5.txt'); r['viewport_test_alone_with_the_queue_break']=br('log/breaks4.txt')
r['timing_test']=[l for l in r['timing_test'] if l.startswith(('plain','under','pause'))]
open('C:/strehl-scratch/impl/wt/qf-review-keyarea/experiments/quality-fixes-2026-12-18/reviews/qf-keyarea/result.json','w',newline='\n').write(json.dumps(r,indent=1)+'\n'); print(len(r['breaks']))
