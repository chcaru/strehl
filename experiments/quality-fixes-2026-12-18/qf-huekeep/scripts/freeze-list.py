"""Lane qf-huekeep, P6: make a temporary copy of tests/export-freeze.rs that lists every case whose
bytes differ from the freeze, instead of stopping at the first. The copy is written into the worktree
as tests/qf-huekeep-freeze-list.rs for one run and removed afterwards (a copy is kept in scratch).

usage: python freeze-list.py make | remove
"""
import os
import shutil
import sys

WT = 'C:/strehl-scratch/impl/wt/qf-huekeep/crates/strehl-edit/tests/'
SRC = WT + 'export-freeze.rs'
DST = WT + 'qf-huekeep-freeze-list.rs'
KEEP = 'C:/strehl-scratch/impl/qf-huekeep/scripts/qf-huekeep-freeze-list.rs'

OLD = '''    for ((name, bytes), (frozen_name, frozen)) in actual.iter().zip(FROZEN) {
        assert_eq!(name, frozen_name);
        assert_eq!(
            &hex(&unstamped(name, bytes)),
            frozen,
            "{name} changed bytes"
        );
    }
}'''
NEW = '''    let mut differ = 0;
    for ((name, bytes), (frozen_name, frozen)) in actual.iter().zip(FROZEN) {
        assert_eq!(name, frozen_name);
        let same = &hex(&unstamped(name, bytes)) == frozen;
        if !same {
            differ += 1;
        }
        println!("QFK-FREEZE {name} {}", if same { "same" } else { "DIFFERS" });
    }
    println!("QFK-FREEZE cases {} differ {differ}", actual.len());
}'''

if sys.argv[1] == 'make':
    s = open(SRC, encoding='utf-8').read()
    assert s.count(OLD) == 1, 'the freeze loop was not found once'
    s = s.replace(OLD, NEW)
    s = s.replace('//! Byte freeze for exports', '//! TEMPORARY COPY (lane qf-huekeep, P6): lists differing cases.\n//! Byte freeze for exports', 1)
    open(DST, 'w', encoding='utf-8', newline='\n').write(s)
    shutil.copyfile(DST, KEEP)
    print('written', DST)
else:
    os.remove(DST)
    print('removed', DST)
