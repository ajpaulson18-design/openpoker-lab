"""One fresh independently bounded saved-policy scalar quality evaluation."""
import argparse
import json
from pathlib import Path
from tests.role_proof11_quality_phase_reference import scalar,KINDS,PHASES,POLICY_CAP
from tests.virtual_role_walk_reference import need

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('policy',type=Path);p.add_argument('kind',choices=KINDS);p.add_argument('phase',choices=PHASES)
    a=p.parse_args()
    need(a.policy.is_file() and not a.policy.is_symlink() and 0<a.policy.stat().st_size<=POLICY_CAP,
         'proof11 explicit bounded saved-policy file')
    raw=a.policy.read_bytes();result=scalar(raw,a.kind,a.phase)
    need(a.policy.read_bytes()==raw,'proof11 saved policy unchanged during independent phase')
    print(json.dumps(result,indent=2))
