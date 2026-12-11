"""Source-bound paired exact quality controller for expanded native T56 training."""
import argparse
import json
from pathlib import Path

from scripts import run_role_proof11_expanded_quality as earlier
from scripts.run_role_proof11_t56_matrix import parents, verify_seed
from tests.role_proof11_expanded_continuation_reference import method_with
from tests.role_proof11_quality_phase_reference import POLICY_CAP
from tests.role_proof11_t56_wire_reference import EPOCHS
from tests.virtual_role_walk_reference import need

SOURCE = ('scripts/run_role_proof11_t56_quality.py', 'scripts/evaluate_role_proof11_t56_quality_part.py')
MODULE = 'scripts.evaluate_role_proof11_t56_quality_part'
inventory = earlier.inventory

def training_policies(normal, optimized):
    normal, optimized = Path(normal), Path(optimized)
    native = (normal/'result.json').read_bytes()
    need(native == (optimized/'result.json').read_bytes(), 'T56 paired native source reports')
    result = json.loads(native)
    need(result['status'] == 'verified-native-proof11-expanded-t56-training-completed'
         and result['range'] == 'expanded' and result['wire_domain'] == 4
         and result['native_T56_admitted'] is True and result['native_calls'] == 14
         and result['complete_unique_training_epochs'] == 3*EPOCHS and len(result['results']) == 3,
         'T56 exact native range, seed address and lifetime')
    fixture, prior, _, _ = parents()
    policies = []
    for index, row in enumerate(result['results']):
        label = f'seed{index}'
        paths = (label+'/stdout.bin', label+'-storage/rows.bin', label+'-storage/wire.bin',
                 label+'/canonical-state.bin', label+'/policy.json', label+'/result.json')
        files = [(normal/path).read_bytes() for path in paths]
        need(all(raw == (optimized/path).read_bytes() for path, raw in zip(paths, files)), 'T56 exact paired native inputs')
        computed, checkpoint, policy = verify_seed(index, *files[:3], fixture, prior)
        need(json.loads(json.dumps(computed)) == row == json.loads(files[-1]) and
             checkpoint == files[3] and policy == files[4] and 0 < len(policy) <= POLICY_CAP,
             'T56 independently reconstructed native policy')
        policies.append(policy)
    return native, policies

def report(native, policies, parts, source_head, source_count):
    result = earlier.report(native, policies, parts, source_head, source_count)
    result['status'] = 'verified-exact-expanded-native-t56-saved-policy-quality'
    result['training_epochs_per_seed'] = EPOCHS
    return result

run = method_with(earlier.run, SOURCE=SOURCE, MODULE=MODULE, training_policies=training_policies, report=report)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('normal', type=Path)
    parser.add_argument('optimized', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    run(args.normal, args.optimized, args.output)
