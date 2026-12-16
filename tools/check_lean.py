"""Run local, standalone Lean proofs, pin release and audit every printed axiom set."""
from pathlib import Path
import re,subprocess,sys


def lean(*args):
    result=subprocess.run(['lean',*args],capture_output=True,text=True,timeout=40)
    print(result.stdout,end='')
    if result.stderr:
        print(result.stderr,file=sys.stderr)
    result.check_returncode()
    return result.stdout


if 'version 4.36.0,' not in lean('--version'):
    sys.exit('expected Lean 4.36.0')
for name in ['Bounds','Finite']:
    path=Path('proof')/(name+'.lean')
    src=path.read_text()
    if re.search(r'\b(sorry|admit|axiom|native_decide)\b',src):
        sys.exit('unapproved proof token')
    text=lean(str(path))
    theorems=re.findall(r'^theorem (\w+)',src,flags=re.M)
    for theorem in theorems:
        rows=[line for line in text.splitlines() if ('.'+theorem+"' ") in line]
        if len(rows)!=1:
            sys.exit('missing audit for '+theorem)
        if 'does not depend on any axioms' in rows[0]:
            continue
        match=re.search(r'depends on axioms: \[(.*)\]',rows[0])
        if not match or set(match.group(1).split(', '))-{'propext','Quot.sound','Classical.choice'}:
            sys.exit('unexpected axiom set for '+theorem)
