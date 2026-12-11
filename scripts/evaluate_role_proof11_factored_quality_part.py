"""Run one resource-admitted exact own-holding scalar in a fresh process."""
import argparse
import json
from pathlib import Path

from tests.role_proof11_factored_quality_reference import DOMAINS, scalar_part
from tests.role_proof11_quality_phase_reference import KINDS, PHASES, POLICY_CAP
from tests.virtual_role_walk_reference import need

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('policy', type=Path)
    parser.add_argument('kind', choices=KINDS)
    parser.add_argument('domain', choices=DOMAINS)
    parser.add_argument('phase', choices=PHASES)
    parser.add_argument('holding', type=int)
    args = parser.parse_args()
    need(args.policy.is_file() and not args.policy.is_symlink() and 0 < args.policy.stat().st_size <= POLICY_CAP,
         'factored bounded immutable policy input')
    policy = args.policy.read_bytes()
    result = scalar_part(policy, args.kind, args.domain, args.phase, args.holding)
    need(args.policy.read_bytes() == policy, 'factored policy unchanged during scalar evaluation')
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    main()
