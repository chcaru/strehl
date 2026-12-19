"""Reviewer qf-review-hdrneg: exports for the byte proofs and the audit.

usage: python exports.py <job> [<job> ...]; a job is arm:picture:setting, arm one
of base, unset, pass, odd. Appends to logs/exports-ledger.tsv.
"""
import datetime
import hashlib
import os
import subprocess
import sys

S = 'C:/strehl-scratch/impl/qf-review-hdrneg'
L = 'C:/Users/chris/Pictures/Strehl'
MASTERS = {
    'lycorma': L + '/strehl-1795436071822-21884-0/master.tiff',
    'dfly-pub': L + '/strehl-1795715293316-42828-0/master.tiff',
    'dfly-restack': 'C:/strehl-scratch/impl/restack/dragonfly/master.tiff',
    'moth': L + '/strehl-1796662060204-26336-0/master.tiff',
    'harlequin': L + '/strehl-1795373067952-16708-0/master.tiff',
}
RECIPES = {'lycorma': 'lycorma', 'dfly-pub': 'dragonfly', 'dfly-restack': 'dragonfly', 'moth': 'moth',
           'harlequin': 'harlequin'}
EXT = {'hdr': 'avif', 'web': 'avif', 'sdr-web': 'avif', 'web-gainmap': 'avif', 'sdr-full': 'tiff',
       'p3-tiff': 'tiff'}


def probe():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        'C:/strehl-scratch/impl/root/idle.ps1'], capture_output=True, text=True)
    return r.stdout.strip()


def main():
    for job in sys.argv[1:]:
        arm, pic, setting = job.split(':')
        p = probe()
        if 'wow=0' not in p or os.path.exists('C:/strehl-scratch/impl/locks/quiet.flag'):
            print(f'{job}: not run ({p})')
            continue
        exe = f'{S}/bin/{"base" if arm == "base" else "head"}-export.exe'
        env = dict(os.environ)
        env.pop('STREHL_HDR_CURVE_NEGATIVE', None)
        if arm in ('pass', 'odd'):
            env['STREHL_HDR_CURVE_NEGATIVE'] = arm
        os.makedirs(f'{S}/exports/{arm}', exist_ok=True)
        out = f'{S}/exports/{arm}/{pic}-{setting}.{EXT[setting]}'
        t = datetime.datetime.now()
        r = subprocess.run([exe, 'export', MASTERS[pic], f'{S}/recipes/{RECIPES[pic]}.json',
                            f'{S}/settings/{setting}.json', out], env=env, capture_output=True, text=True)
        dt = (datetime.datetime.now() - t).seconds
        h = hashlib.sha256(open(out, 'rb').read()).hexdigest() if r.returncode == 0 else '-'
        line = f'{t.isoformat(timespec="seconds")}\t{arm}\t{pic}\t{setting}\texit {r.returncode}\t{dt} s\t{h}\t{p}\t{exe}'
        with open(f'{S}/logs/exports-ledger.tsv', 'a') as f:
            f.write(line + '\n')
        if r.returncode != 0:
            print(r.stderr[-2000:])
        print(line)


if __name__ == '__main__':
    main()
