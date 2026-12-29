"""What an audit hook hears when a tool uses the calls that pace._job() gives back, and not its own."""
from base import *
import ctypes
heard = []
on = [False]
sys.addaudithook(lambda e, a: on[0] and (e.startswith('ctypes') or 'CreateProcess' in e or e == 'subprocess.Popen') and heard.append((e, str(a)[:70], sys._getframe(1).f_globals.get('__name__'))))
on[0] = True
api, job = pace._job(); mark = len(heard)
say('by _job itself:', [h for h in heard if 'CreateProcess' in str(h)])
from ctypes import wintypes as W
si = (ctypes.c_byte * 104)(); ctypes.memmove(si, (ctypes.c_uint32 * 1)(104), 4); pi = (ctypes.c_void_p * 3)()
line = ctypes.create_unicode_buffer(f'"{sys.executable}" -c pass')
ok = api.CreateProcessW(None, line, None, None, False, 0x08000000, None, None, ctypes.byref(si), ctypes.byref(pi))
on[0] = False
if ok: api.WaitForSingleObject(W.HANDLE(pi[0]), 20000); api.CloseHandle(pi[0]); api.CloseHandle(pi[1])
api.CloseHandle(job)
say('a program was started by the tool:', bool(ok), '| heard of it:', heard[mark:])
