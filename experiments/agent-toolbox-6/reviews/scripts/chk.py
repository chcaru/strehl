import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import runpy; sys.argv=['studies.py','--check']+['G:/strehl-work/tb-review-wild2/src/experiments/agent-toolbox-6/'+n for n in 'coast eyes-again cenotaph country crumb brushes falls-through unstirred two-hands road only-moving saint-elmo'.split()]
runpy.run_path('C:/dev/blog/death-of-software/projects/strehl/scripts/studies.py',run_name='__main__')
