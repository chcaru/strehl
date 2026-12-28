"""Where main's failing test opens a door: the same hook, the whole trace. python -B door.py <scripts folder>"""
import sys, traceback
def shut(event, given):
    if event.startswith('socket.'):
        print('DOOR', event); traceback.print_stack(limit=14); raise RuntimeError('a door: ' + event)
sys.path.insert(0, sys.argv[1])
import bench
sys.addaudithook(shut)
bench.peek('made'); bench.ask(bench.stack('made'), 'Is it dirt?')
