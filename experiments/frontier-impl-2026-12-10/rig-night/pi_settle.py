"""Lane rig, 2026-12-13: the owner's yes to "Change the heating hold's settle time in your Strehl settings from 2
minutes to 15 minutes?". Runs ON THE PI as root (through pi.run). Mode in MODE: 'read' prints the file's SHA-256,
size, mode, owner, line-ending counts and the settle field's occurrences; 'change' copies the file beside itself as
holds.json.before-settle-900 (copy2: bytes, mode, times) and replaces the one byte string '"settle_s": 120' with
'"settle_s": 900' (exactly one occurrence required), writing in place so the owner and mode stay; then prints the
same read-out for both files. Prints nothing else of the file.
"""
import hashlib
import os
import shutil

P = '/etc/strehl-capture/holds.json'
B = P + '.before-settle-900'
OLD, NEW = b'"settle_s": 120', b'"settle_s": 900'


def info(path):
    b = open(path, 'rb').read()
    st = os.stat(path)
    return dict(path=path, sha256=hashlib.sha256(b).hexdigest(), bytes=len(b), mode=oct(st.st_mode), uid=st.st_uid,
                gid=st.st_gid, crlf=b.count(b'\r\n'), lf=b.count(b'\n'), old=b.count(OLD), new=b.count(NEW))


if MODE == 'read':  # noqa: F821 - set by the caller
    print(info(P))
elif MODE == 'change':  # noqa: F821
    b = open(P, 'rb').read()
    assert b.count(OLD) == 1 and b.count(NEW) == 0, 'not exactly one settle of 120'
    assert not os.path.exists(B), 'backup already exists'
    shutil.copy2(P, B)
    with open(P, 'r+b') as f:   # in place: inode, owner and mode kept
        f.write(b.replace(OLD, NEW))
        f.truncate()
    print('backup', info(B))
    print('now', info(P))
