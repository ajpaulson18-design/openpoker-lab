"""Authenticate the paired factored certificates and cross-check the expanded scalar values."""
from hashlib import sha256
from pathlib import Path, PureWindowsPath
import json

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'role-proof11-own-holding-quality'
PACKET = ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN = (1560, 'aef4e6a15b49da1b0b0f5310a80ed5d21272d3921a7790f4eec85dc71eada49c')
ORIGIN = 'c7e6c5220173cbe367098c780517429720cff8c5'
SOURCE_COUNT = 144

def replay():
    from scripts import joint_evidence_archive as archive
    from scripts import replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper
    from scripts import replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_proof11_factored_quality import SOURCES, LAUNCH, MODULE, case_label, inputs, inventory, report
    from tests.role_proof11_factored_literal_crosscheck import literal_part
    from tests.role_proof11_quality_phase_reference import PHASES

    need = base.need

    def digest(raw):
        return sha256(raw).hexdigest()

    def bootstrap():
        prior = base.bootstrap()
        names = ('scripts/replay_role_proof11_own_holding_quality.py',
                 'tests/role_proof11_factored_literal_crosscheck.py')
        need(not base.git('status', '--porcelain', '--untracked-files=all', '--', *names),
             'factored committed saved replay and literal cross-check')
        hashes = []
        for name in names:
            mark = digest(archive.read(ROOT/name))
            need(mark in base.variants(base.git('show', prior[0]+':'+name)), 'factored committed replay source bytes')
            hashes.append(mark)
        return prior, hashes

    before = bootstrap()

    def packet_load():
        return archive.load(PACKET, helper, pin=PIN, version=VERSION,
                            labels=('observations', 'builds', 'objects'),
                            packager='package_role_proof11_own_holding_quality1.py.txt')

    _, packet, pins = packet_load()
    files = packet['observations']
    git_objects = helper.GitObjects()
    tree = git_objects.tree(ORIGIN)
    identity = helper.decode(files['normal/source-identity.json'])
    normal = {}
    for mode in ('normal', 'optimized'):
        source_id = helper.decode(files[mode+'/source-identity.json'])
        hashes = source_id['raw_sha256']
        need(source_id['head'] == ORIGIN and source_id['python_optimized'] == int(mode == 'optimized')
             and hashes == identity['raw_sha256'] and len(hashes) == SOURCE_COUNT
             and set(hashes) == set(source_id['committed_blobs']) ==
             {name[len(mode+'/source/'):] for name in files if name.startswith(mode+'/source/')},
             'factored exact captured committed source inventory')
        for name, mark in hashes.items():
            raw = files[mode+'/source/'+helper.safe_name(name)]
            blob = tree.get(name)
            need(blob and source_id['committed_blobs'][name] == blob and digest(raw) == mark,
                 'factored exact captured raw and committed blob identities')
            if mode == 'normal':
                canonical = git_objects.body(ORIGIN, name)
                need(helper.source_bytes_match(raw, canonical, name, blob) or
                     historical.HISTORICAL_CHECKOUTS.get(name) == (mark, blob),
                     'factored captured source corresponds to Git '+name)
                normal[name] = raw
            else:
                need(raw == normal[name], 'factored exact paired original source bytes')

    def current():
        names = closure(SOURCES)
        need(set(names) == set(normal) and not base.git('status', '--porcelain', '--untracked-files=all', '--', *names)
             and all(raw.replace(b'\r\n', b'\n') == normal[name].replace(b'\r\n', b'\n')
                     for name, raw in names.items()), 'factored identical current arithmetic closure')
        return {name: digest(raw) for name, raw in names.items()}

    math_before = current()
    policies, original, parent_pin = inputs()
    processes, _ = helper.process_receipts(files)
    parts = {}
    expected = set()
    for mode in ('normal', 'optimized'):
        for index, policy in enumerate(policies):
            need(files[f'{mode}/policy-{index}.json'] == policy, 'factored exact original native policy file')
        for case in inventory():
            index, domain, kind, phase, holding = case
            label = case_label(*case)
            run = mode+'/'+label
            inv = helper.decode(files[run+'-invocation.json'])
            flags = ['-I', '-S', '-B'] + (['-O'] if mode == 'optimized' else [])
            root = PureWindowsPath(inv['cwd']).parent/f'proof11-factored-{mode}1'
            argv = [inv['argv'][0], *flags, '-c', LAUNCH, inv['cwd'], MODULE, str(root/f'policy-{index}.json'),
                    kind, domain, phase, str(holding)]
            need(inv['argv'] == argv and inv['source_head'] == ORIGIN and
                 inv['python_optimized'] == int(mode == 'optimized') and
                 inv['policy_sha256'] == digest(policies[index]) and inv['stdin_bytes'] == inv['automatic_retries'] == 0
                 and processes[run]['exit'] == 0 and not files[run+'/request.bin'] and not files[run+'/stderr.bin'],
                 'factored exact actual isolated original process '+run)
            raw = files[run+'/stdout.bin']
            if mode == 'normal':
                parts[case] = helper.decode(raw)
            else:
                need(raw == files['normal/'+label+'/stdout.bin'], 'factored exact paired scalar bytes '+label)
            expected.add(run)
        log = f'logs/proof11-factored-{mode}1'
        need(files[log+'.exit'].strip() == b'0' and not files[log+'.stderr'] and
             files[log+'.stdout'].decode().splitlines() == [case_label(*case) for case in inventory()],
             'factored complete actual controller output')
    computed = report(policies, original, parts, ORIGIN, SOURCE_COUNT)
    need(len(expected) == 180 and set(processes) == expected and
         computed == helper.decode(files['normal/result.json']) == helper.decode(files['optimized/result.json']),
         'factored exact paired recombination and original archived narrow matches')

    crosscheck = []
    for phase in PHASES:
        for holding in range(3):
            literal = literal_part(policies[0], 'average', phase, holding)
            primary = parts[0, 'expanded', 'average', phase, holding]
            need(literal['numerator'] == primary['numerator']
                 and literal['world_occurrence_visits'] == primary['receipt']['world_occurrence_visits']
                 and literal['ordered_worlds_ranked'] == primary['admission']['worlds'],
                 'factored literal visible-token and ordered-world comparison '+phase)
            crosscheck.append({'phase': phase, 'holding': holding, **literal})
    need(bootstrap() == before and current() == math_before and packet_load()[2] == pins and
         inputs() == (policies, original, parent_pin), 'factored immutable replay sources, packet and parents')
    return {'status': 'saved-exact-own-holding-factored-quality-replay-pass', 'source_head': ORIGIN,
            'original_python_part_exits': 180, 'native_calls_during_replay': 0,
            'literal_crosscheck': crosscheck, 'certificate': computed}

if __name__ == '__main__':
    print(json.dumps(replay(), indent=2))
