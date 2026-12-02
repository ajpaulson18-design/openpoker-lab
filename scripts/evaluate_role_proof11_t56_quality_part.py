"""Exact quality scalar evaluation for a T56 expanded saved policy."""
import argparse
import json
from pathlib import Path

from tests.role_proof11_expanded_continuation_reference import method_with
from tests.role_proof11_factored_literal_crosscheck import literal_part as historical_literal
from tests.role_proof11_factored_quality_reference import scalar_part as historical_scalar
from tests.role_proof11_quality_phase_reference import KINDS, PHASES, POLICY_CAP, sparse_grid
from tests.role_proof11_t56_wire_reference import EPOCHS, stage_policy
from tests.virtual_role_walk_reference import need

policy_grid = method_with(sparse_grid, EPOCHS=EPOCHS, policy_image=stage_policy)
scalar_part = method_with(historical_scalar, sparse_grid=policy_grid)
literal_part = method_with(historical_literal, sparse_grid=policy_grid)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('policy', type=Path)
    parser.add_argument('kind', choices=KINDS)
    parser.add_argument('domain', choices=('expanded',))
    parser.add_argument('phase', choices=PHASES)
    parser.add_argument('holding', type=int)
    args = parser.parse_args()
    need(args.policy.is_file() and not args.policy.is_symlink() and 0 < args.policy.stat().st_size <= POLICY_CAP,
         'T56 factored bounded immutable policy input')
    policy = args.policy.read_bytes()
    result = scalar_part(policy, args.kind, args.domain, args.phase, args.holding)
    need(args.policy.read_bytes() == policy, 'T56 policy unchanged during scalar evaluation')
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    main()
