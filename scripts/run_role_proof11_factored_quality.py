"""Fresh per-holding processes and exact recombination on two physical domains."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

from scripts import replay_role_proof11_native_quality as parent_packet
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from scripts.run_role_proof9_scheduled_matrix import retained
from tests.role_proof11_factored_quality_reference import DOMAINS, Game, combine
from tests.role_proof11_quality_phase_reference import KINDS, PHASES, POLICY_CAP
from tests.virtual_frozen_run_control import run_bounded_child

MODULE = 'scripts.evaluate_role_proof11_factored_quality_part'
LAUNCH = "import runpy,sys;sys.path.insert(0,sys.argv.pop(1));runpy.run_module(sys.argv.pop(1),run_name='__main__')"
SOURCES = ('scripts/run_role_proof11_factored_quality.py', 'scripts/evaluate_role_proof11_factored_quality_part.py')
STDOUT_LIMIT = 8192

def inputs():
    files, pin = retained(parent_packet, parent_packet.VERSION, 'package_role_proof11_native_quality1.py.txt')
    parent = json.loads(files['quality/result.json'])
    need(parent['quality_evaluated'] is True and parent['actual_python_phase_exits'] == 36 and
         len(parent['results']) == 3, 'factored exact archived narrow quality parent')
    policies = []
    for index, item in enumerate(parent['results']):
        raw = files[f'normal/seed{index}/policy.json']
        need(raw == files[f'optimized/seed{index}/policy.json'] == files[f'quality/policy-{index}.json']
             and 0 < len(raw) <= POLICY_CAP and sha(raw) == item['policy_sha256'],
             'factored same archived narrow native policy bytes')
        policies.append(raw)
    return policies, parent, pin

def inventory():
    for index in range(3):
        for domain in DOMAINS:
            for kind in KINDS:
                for phase in PHASES:
                    seat = 1 if phase == 'br1' else 0
                    for holding in range(len(DOMAINS[domain][seat])):
                        yield index, domain, kind, phase, holding

def case_label(index, domain, kind, phase, holding):
    return f'seed{index}-{domain}-{kind}-{phase}-h{holding}'

def combine_controls(policy, game, complete):
    def missing(parts):
        parts['br0'].pop()

    def duplicate(parts):
        parts['br0'][1] = parts['br0'][0]

    def denominator(parts):
        parts['br0'][0]['admission']['chance_denominator'] = parts['br0'][0]['admission']['chance_mass']

    def wrong_policy(parts):
        parts['profile'][0]['policy_sha256'] = '0' * 64

    def wrong_phase(parts):
        parts['br1'][0]['phase'] = 'br0'

    def excessive_payoff(parts):
        parts['br0'][0]['numerator'] = 1 << 1000

    rejected = []
    for alter in (missing, duplicate, denominator, wrong_policy, wrong_phase, excessive_payoff):
        altered = deepcopy(complete)
        alter(altered)
        try:
            combine(policy, 'current', game, altered)
        except ValueError:
            rejected.append(alter.__name__)
        else:
            raise ValueError('factored inadmissible recombination accepted: ' + alter.__name__)
    return rejected

def report(policies, original, parts, head, source_count):
    games = {domain: Game(domain) for domain in DOMAINS}
    need(set(parts) == set(inventory()), 'factored complete exact scalar part census')
    results = []
    maxima = {domain: {'work': 0, 'created_bits': 0, 'entries': 0, 'worlds': 0, 'observed_visits': 0}
              for domain in DOMAINS}
    for index, policy in enumerate(policies):
        for domain, game in games.items():
            for kind in KINDS:
                quality_parts = {}
                for phase in PHASES:
                    seat = 1 if phase == 'br1' else 0
                    quality_parts[phase] = [parts[index, domain, kind, phase, h] for h in range(len(game.ranges[seat]))]
                quality = combine(policy, kind, game, quality_parts)
                if domain == 'narrow':
                    archived = original['results'][index]['quality'][kind]
                    need(all(archived[name] == value for name, value in quality.items()),
                         'factored narrow recombination equals original independent whole-game certificate')
                for partition in (v for values in quality_parts.values() for v in values):
                    admission = partition['admission']
                    receipt = partition['receipt']
                    need(0 < receipt['world_occurrence_visits'] <= admission['visit_bound']
                         and 0 < receipt['largest_integer_bits'] <= 832
                         and receipt['ranked_board_sets'] * 20 == admission['worlds']
                         and receipt['rank_seven_card_calls'] == 2 * receipt['ranked_board_sets']
                         and 0 <= receipt['implicit_default_lookups'] <= receipt['policy_lookups']
                         <= receipt['world_occurrence_visits']
                         and all(0 < receipt['bound_on_observed_visits'][name] <= reservation
                                 for name, reservation in admission['reservation'].items()),
                         'factored actual scalar receipt inside its closed admission')
                    for name, value in admission['reservation'].items():
                        maxima[domain][name] = max(maxima[domain][name], value)
                    maxima[domain]['worlds'] = max(maxima[domain]['worlds'], admission['worlds'])
                    maxima[domain]['observed_visits'] = max(maxima[domain]['observed_visits'], receipt['world_occurrence_visits'])
                results.append({'seed_index': index, 'policy_sha256': sha(policy), 'domain': domain,
                                'kind': kind, 'quality': quality, 'parts': quality_parts})
    valid = {phase: [parts[0, 'expanded', 'current', phase, h] for h in range(3)] for phase in PHASES}
    controls = combine_controls(policies[0], games['expanded'], valid)
    return {
        'status': 'verified-exact-own-holding-factored-quality', 'source_head': head, 'source_files': source_count,
        'actual_python_partition_exits': len(parts), 'native_calls': 0, 'narrow_exact_quality_certificates': 6,
        'expanded_inherited_policy_certificates': 6, 'expanded_range_native_training': False,
        'full_nlhe_quality_claim': False, 'max_partition_reservations': maxima, 'controls': controls, 'results': results,
    }

def run(output):
    output = Path(output).resolve()
    need(Path.cwd().resolve() == ROOT and output.parent == ROOT.parent.resolve() and not output.exists(),
         'factored fresh sibling evidence')
    names = closure(SOURCES)
    need(not git('status', '--porcelain', '--untracked-files=all', '--', *names), 'factored closed committed source')
    head = git('rev-parse', 'HEAD').decode().strip()
    tree = {s.split('\t', 1)[1]: s.split('\t', 1)[0].split()[2] for s in git('ls-tree', '-r', head).decode().splitlines()}
    policies, original, pin = inputs()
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
            'policy_sha256': sha(policies[index]), 'stdin_bytes': 0, 'automatic_retries': 0,
        }))
        child = output/label
        receipt = run_bounded_child(argv, b'', child, stdout_limit=STDOUT_LIMIT, timeout=120)
        need((receipt['status'], receipt['actual_exit_observed'], receipt['returncode'], receipt['failures']) ==
             ('exited', True, 0, []) and not (child/'stderr.bin').read_bytes(), 'actual factored scalar exit '+label)
        parts[case] = json.loads((child/'stdout.bin').read_bytes())
        print(label, flush=True)
    need(inputs() == (policies, original, pin) and git('rev-parse', 'HEAD').decode().strip() == head
         and all((ROOT/name).read_bytes() == raw for name, raw in names.items())
         and all((output/f'policy-{i}.json').read_bytes() == raw for i, raw in enumerate(policies)),
         'factored immutable source, parent and native input policy bytes')
    (output/'result.json').write_bytes(encode(report(policies, original, parts, head, len(names))))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    run(parser.parse_args().output)
