"""Exact own-holding certificate for the expanded native trainer's committed policies."""
import argparse
import json
from pathlib import Path
import sys

from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from scripts.run_role_proof11_expanded_matrix import parents, verify_seed
from scripts.run_role_proof11_factored_quality import LAUNCH, MODULE, STDOUT_LIMIT, case_label, combine_controls
from tests.role_proof11_factored_quality_reference import Game, combine
from tests.role_proof11_quality_phase_reference import KINDS, PHASES, POLICY_CAP
from tests.virtual_frozen_run_control import run_bounded_child

SOURCE = ('scripts/run_role_proof11_expanded_quality.py', 'scripts/evaluate_role_proof11_factored_quality_part.py')

def training_policies(normal, optimized):
    normal, optimized = Path(normal), Path(optimized)
    native = (normal/'result.json').read_bytes()
    need(native == (optimized/'result.json').read_bytes(), 'expanded quality identical paired native parents')
    result = json.loads(native)
    need(result['status'] == 'verified-native-proof11-expanded-training-completed'
         and result['range'] == 'expanded' and result['wire_domain'] == 4
         and result['native_T32_admitted'] is True and result['native_calls'] == 14
         and result['complete_unique_training_epochs'] == 96 and len(result['results']) == 3,
         'expanded quality exact native training domain and scope')
    fixture, prior, _, _ = parents()
    policies = []
    for index, row in enumerate(result['results']):
        label = f'seed{index}'
        paths = (label+'/stdout.bin', label+'-storage/rows.bin', label+'-storage/wire.bin',
                 label+'/canonical-state.bin', label+'/policy.json', label+'/result.json')
        files = [(normal/path).read_bytes() for path in paths]
        need(all(raw == (optimized/path).read_bytes() for path, raw in zip(paths, files)),
             'expanded quality paired native raw, backing, checkpoint and policy identity')
        computed, checkpoint, policy = verify_seed(index, *files[:3], fixture, prior)
        need(json.loads(json.dumps(computed)) == row == json.loads(files[-1]) and
             checkpoint == files[3] and policy == files[4] and 0 < len(policy) <= POLICY_CAP,
             'expanded quality independently reconstructed expanded native policy')
        policies.append(policy)
    return native, policies

def inventory():
    for index in range(3):
        for kind in KINDS:
            for phase in PHASES:
                for holding in range(3):
                    yield index, 'expanded', kind, phase, holding

def report(native, policies, parts, source_head, source_count):
    game = Game('expanded')
    need(len(policies) == 3 and set(parts) == set(inventory()), 'expanded native complete quality coverage')
    results = []
    max_reservation = {'work': 0, 'created_bits': 0, 'entries': 0}
    max_visits = 0
    for index, policy in enumerate(policies):
        for kind in KINDS:
            scalar_parts = {phase: [parts[index, 'expanded', kind, phase, h] for h in range(3)] for phase in PHASES}
            quality = combine(policy, kind, game, scalar_parts)
            for partition in (part for family in scalar_parts.values() for part in family):
                admission = partition['admission']
                receipt = partition['receipt']
                visits = receipt['world_occurrence_visits']
                need(0 < visits <= admission['visit_bound'] and 0 < receipt['largest_integer_bits'] <= 832
                     and receipt['rank_seven_card_calls'] * 10 == admission['worlds']
                     and 0 <= receipt['implicit_default_lookups'] <= receipt['policy_lookups'] <= visits
                     and all(0 < receipt['bound_on_observed_visits'][name] <= value
                             for name, value in admission['reservation'].items()),
                     'expanded native quality exact visited partition extent')
                max_visits = max(max_visits, visits)
                for name, value in admission['reservation'].items():
                    max_reservation[name] = max(max_reservation[name], value)
            results.append({'seed_index': index, 'kind': kind, 'policy_sha256': sha(policy),
                            'quality': quality, 'parts': scalar_parts})
    controls = combine_controls(policies[0], game, results[0]['parts'])
    return {
        'status': 'verified-exact-expanded-native-saved-policy-quality', 'source_head': source_head,
        'source_files': source_count, 'native_parent_sha256': sha(native), 'joint_worlds': 2940,
        'quality_gate': all(item['quality']['passed_target'] for item in results if item['kind'] == 'average'),
        'actual_python_partition_exits': len(parts), 'native_calls': 0, 'controls': controls,
        'max_partition_reservation': max_reservation, 'max_observed_world_visits': max_visits,
        'full_nlhe_quality_claim': False, 'results': results,
    }

def run(normal, optimized, output):
    output = Path(output).resolve()
    need(Path.cwd().resolve() == ROOT and output.parent == ROOT.parent.resolve() and not output.exists(),
         'expanded native quality fresh sibling output')
    names = closure(SOURCE)
    need(not git('status', '--porcelain', '--untracked-files=all', '--', *names), 'expanded quality committed source')
    head = git('rev-parse', 'HEAD').decode().strip()
    tree = {s.split('\t', 1)[1]: s.split('\t', 1)[0].split()[2] for s in git('ls-tree', '-r', head).decode().splitlines()}
    native, policies = training_policies(normal, optimized)
    output.mkdir()
    for name, raw in names.items():
        dest = output/'source'/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({
        'head': head, 'python_optimized': sys.flags.optimize, 'python_version': sys.version,
        'raw_sha256': {name: sha(raw) for name, raw in names.items()},
        'committed_blobs': {name: tree[name] for name in names},
    }))
    (output/'native-parent-result.json').write_bytes(native)
    for index, policy in enumerate(policies):
        (output/f'policy-{index}.json').write_bytes(policy)
    parts = {}
    for case in inventory():
        index, domain, kind, phase, holding = case
        label = case_label(*case)
        query = output/f'policy-{index}.json'
        flags = ['-I', '-S', '-B'] + (['-O'] if sys.flags.optimize else [])
        argv = [sys.executable, *flags, '-c', LAUNCH, str(ROOT), MODULE, str(query), kind, domain, phase, str(holding)]
        (output/(label+'-invocation.json')).write_bytes(encode({
            'argv': argv, 'cwd': str(ROOT), 'source_head': head, 'python_optimized': sys.flags.optimize,
            'policy_sha256': sha(policies[index]), 'native_parent_sha256': sha(native),
            'stdin_bytes': 0, 'automatic_retries': 0,
        }))
        child = output/label
        receipt = run_bounded_child(argv, b'', child, stdout_limit=STDOUT_LIMIT, timeout=120)
        need((receipt['status'], receipt['actual_exit_observed'], receipt['returncode'], receipt['failures']) ==
             ('exited', True, 0, []) and not (child/'stderr.bin').read_bytes(), 'actual expanded native quality scalar '+label)
        parts[case] = json.loads((child/'stdout.bin').read_bytes())
        print(label, flush=True)
    need(training_policies(normal, optimized) == (native, policies) and git('rev-parse', 'HEAD').decode().strip() == head
         and all((ROOT/name).read_bytes() == raw for name, raw in names.items())
         and all((output/f'policy-{i}.json').read_bytes() == raw for i, raw in enumerate(policies)),
         'expanded native quality immutable sources, paired parent and policies')
    (output/'result.json').write_bytes(encode(report(native, policies, parts, head, len(names))))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('normal', type=Path)
    parser.add_argument('optimized', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    run(args.normal, args.optimized, args.output)
