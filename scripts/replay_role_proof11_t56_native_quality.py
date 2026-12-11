"""Authenticate and replay native expanded T56 training and exact saved-policy quality."""
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import struct

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'role-proof11-t56-native-quality'
PACKET = ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN = (1518, 'ae4b0768174107d1a1445ee333daa3d2f4a8f892cca00929591b5f8af831f24a')
BUILD = '81c21e2c2a39450df752acfea198825d2d389c25'
FIRST = 'e1d77e236e3ab7ac062a01cf2ca30a7cb4637d6d'
NATIVE = '7ccfe9fa19d05b1bdfc958fdedddd240768d93f9'
QUALITY = NATIVE
SOURCE_COUNTS = {
    'proof11-t56-build1': 68,
    'first-normal': 204, 'first-optimized': 204,
    'normal': 204, 'optimized': 204,
    'quality-normal': 156, 'quality-optimized': 156,
}

def replay():
    from scripts import joint_evidence_archive as archive
    from scripts import replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper
    from scripts import replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_proof11_t56_matrix import parents, verify_seed
    from scripts.run_role_proof11_t56_quality import SOURCE, MODULE, inventory, report
    from scripts.run_role_proof11_factored_quality import LAUNCH, case_label
    from tests.role_proof11_t56_wire_reference import (
        CONTROL_ERRORS, CONTROL_QUOTAS, EPOCHS, forecast, frontdoor, header_for, refusal, request,
    )
    from tests.role_proof11_expanded_continuation_reference import report as prospective_report
    from scripts.evaluate_role_proof11_t56_quality_part import literal_part
    from tests.role_proof11_quality_phase_reference import PHASES
    from tests.role_proof11_sampled_reference import SEEDS

    need = base.need

    def digest(raw):
        return sha256(raw).hexdigest()

    def normalized(value):
        return json.loads(json.dumps(value))

    def bootstrap():
        prior = base.bootstrap()
        name = 'scripts/replay_role_proof11_t56_native_quality.py'
        raw = archive.read(ROOT/name)
        need(not base.git('status', '--porcelain', '--untracked-files=all', '--', name) and
             digest(raw) in base.variants(base.git('show', prior[0]+':'+name)), 'T56 committed replay bootstrap')
        return prior, digest(raw)

    before = bootstrap()

    def load():
        return archive.load(PACKET, helper, pin=PIN, version=VERSION,
                            labels=('observations', 'builds', 'objects'),
                            packager='package_role_proof11_t56_quality1.py.txt')

    _, packet, pins = load()
    files, builds = packet['observations'], packet['builds']
    objects = helper.GitObjects()
    blobs = {}

    def source(collection, prefix, head, mode=None):
        identity = helper.decode(collection[prefix+'/source-identity.json'])
        hashes = identity['raw_sha256']
        need(identity['head'] == head and len(hashes) == SOURCE_COUNTS[prefix] and
             (mode is None or identity['python_optimized'] == mode) and
             set(hashes) == set(identity['committed_blobs']) ==
             {name[len(prefix+'/source/'):] for name in collection if name.startswith(prefix+'/source/')},
             'T56 complete original source '+prefix)
        tree = objects.tree(head)
        captured = {}
        for name, mark in hashes.items():
            raw = collection[prefix+'/source/'+helper.safe_name(name)]
            blob = tree.get(name)
            if blob and blob not in blobs:
                blobs[blob] = objects.body(head, name)
            need(blob and identity['committed_blobs'][name] == blob and digest(raw) == mark and
                 (helper.source_bytes_match(raw, blobs[blob], name, blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name) == (mark, blob)),
                 'T56 exact archived Git source '+name)
            captured[name] = raw
        return captured

    build_prefix = 'proof11-t56-build1'
    build_source = source(builds, build_prefix, BUILD)
    build_raw = builds[build_prefix+'/native-exact-build-manifest.json']
    build_manifest = helper.decode(build_raw)
    need(build_manifest['target'] == 'role-proof11-t56' and
         build_manifest['source_sha256'] == {name: digest(raw) for name, raw in build_source.items()}
         and builds['logs/'+build_prefix+'.exit'].strip() == b'0' and not builds['logs/'+build_prefix+'.stderr'],
         'T56 exact original strict build')
    runs = {}
    for prefix, folder, head, optimized in (
        ('first-normal', 'proof11-t56-native-normal1', FIRST, 0),
        ('first-optimized', 'proof11-t56-native-optimized1', FIRST, 1),
        ('normal', 'proof11-t56-native-normal2', NATIVE, 0),
        ('optimized', 'proof11-t56-native-optimized2', NATIVE, 1),
    ):
        captured = source(files, prefix, head, optimized)
        need(build_raw == files[prefix+'/native-build-manifest.json'] and
             all(captured[name] == raw for name, raw in build_source.items()),
             'T56 complete original run/build source identity '+prefix)
        runs[prefix] = captured, folder, head
    need(runs['first-normal'][0] == runs['first-optimized'][0], 'T56 same initially refused source')
    quality_sources = {mode: source(files, 'quality-'+mode, QUALITY, int(mode == 'optimized'))
                       for mode in ('normal', 'optimized')}
    need(runs['normal'][0] == runs['optimized'][0] and quality_sources['normal'] == quality_sources['optimized'],
         'T56 exact paired mathematical sources')

    def current():
        closures = (
            (('scripts/run_role_proof11_t56_matrix.py',), runs['normal'][0]),
            (SOURCE, quality_sources['normal']),
        )
        result = []
        for names, captured in closures:
            code = closure(names)
            need(set(code) <= set(captured) and not base.git('status', '--porcelain', '--untracked-files=all', '--', *code)
                 and all(raw.replace(b'\r\n', b'\n') == captured[name].replace(b'\r\n', b'\n')
                         for name, raw in code.items()), 'T56 same committed numerical source closure')
            result.append({name: digest(raw) for name, raw in code.items()})
        return result

    math_before = current()
    processes, _ = helper.process_receipts(files)
    expected_processes = set()

    def observe(prefix, label, query, reason=None, flag=None):
        run = prefix+'/'+label
        _, folder, head = runs[prefix]
        inv = helper.decode(files[run+'-invocation.json'])
        root = PureWindowsPath(inv['cwd']).parent/folder
        argv = [build_manifest['executable'], *([flag] if flag else []), str(root/(label+'-request.bin')),
                str(root/(label+'-storage'))]
        code = 0 if reason is None else 2
        need(inv['argv'] == argv and inv['source_head'] == head and inv['build_manifest_sha256'] == digest(build_raw)
             and inv['executable_sha256'] == build_manifest['executable_sha256']
             and inv['stdin_bytes'] == inv['automatic_retries'] == 0 and inv['request_sha256'] == digest(query)
             and files[run+'-request.bin'] == query and not files[run+'/request.bin'] and processes[run]['exit'] == code,
             'T56 exact original native invocation and exit '+run)
        expected_processes.add(run)
        out, err = (files[run+'/'+name+'.bin'] for name in ('stdout', 'stderr'))
        need(bool(out) == (code == 0) and (not err if code == 0 else reason.encode() in err),
             'expanded complete output or expected refusal '+run)
        start = run+'-storage/'
        physical = {name[len(start):]: value for name, value in files.items() if name.startswith(start)}
        return out, err, physical

    fixture, prior, prospective_pins, census = parents()
    results, policies, refusals = [], [], []
    for i, seed in enumerate(SEEDS):
        label = f'seed{i}'
        a, b = (observe(mode, label, request(seed)) for mode in ('normal', 'optimized'))
        need(a == b and set(a[2]) == {'rows.bin', 'wire.bin'}, 'T56 exact paired native output')
        if i == 0:
            for mode in ('normal', 'optimized'):
                prefix = 'first-'+mode
                need(observe(prefix, label, request(seed)) == a and prefix+'/result.json' not in files and
                     prefix+'/'+label+'/policy.json' not in files, 'T56 original refused output agrees byte for byte')
            actual = struct.unpack_from('<20Q', a[0], 8)
            first_expected = list(header_for())
            missing = (EPOCHS - 32) * 256
            for index in (4, 12):
                first_expected[index] -= missing
            need(actual == header_for() and
                 {i: actual[i] - word for i, word in enumerate(first_expected) if actual[i] != word}
                 == {4: missing, 12: missing}, 'T56 exact first verifier reservation disagreement')
        result, checkpoint, policy = verify_seed(i, a[0], a[2]['rows.bin'], a[2]['wire.bin'], fixture, prior)
        results.append(result)
        policies.append(policy)
        for mode in ('normal', 'optimized'):
            run = mode+'/'+label
            need(helper.decode(files[run+'/result.json']) == normalized(result)
                 and files[run+'/canonical-state.bin'] == checkpoint and files[run+'/policy.json'] == policy,
                 'expanded reconstructed raw state and saved policies')
    for label in CONTROL_QUOTAS:
        a, b = (observe(mode, label, request(SEEDS[1]), CONTROL_ERRORS[label], '--'+label)
                for mode in ('normal', 'optimized'))
        need(a == b and set(a[2]) == {'rows.bin', 'wire.bin'}, 'T56 exact paired quota partial output')
        result = refusal(a[0], a[1], a[2]['rows.bin'], a[2]['wire.bin'], label, SEEDS[1], fixture)
        need(helper.decode(files['normal/'+label+'/result.json']) == normalized(result) ==
             helper.decode(files['optimized/'+label+'/result.json']), 'T56 exact quota first refusal')
        refusals.append(result)
    for label, query, reason in frontdoor():
        a, b = (observe(mode, label, query, reason) for mode in ('normal', 'optimized'))
        need(a == b and a[2] == ({'sentinel.bin': b'preserved existing scratch'} if label == 'existing-scratch' else {}),
             'T56 exact early refusal before scratch mutation')
        refusals.append({'label': label, 'diagnostic': reason, 'native_stdout_bytes': 0})
    native = files['normal/result.json']
    training = {
        'status': 'verified-native-proof11-expanded-t56-training-completed', 'source_head': NATIVE,
        'source_files': SOURCE_COUNTS['normal'], 'physical_census': census, 'forecast': forecast(),
        'results': results, 'refusals': refusals, 'native_calls': 14, 'complete_unique_training_epochs': 3*EPOCHS,
        'native_T56_admitted': True, 'range': 'expanded', 'wire_domain': 4,
        'quality_evaluated': False, 'quality_gate': None, 'exhaustive_eleven_card_admitted': False,
        'full_nlhe_quality_claim': False,
    }
    need(native == files['optimized/result.json'] and helper.decode(native) == normalized(training),
         'expanded independent exact native training report')

    quality_parts = {}
    for mode in ('normal', 'optimized'):
        prefix = 'quality-'+mode
        need(files[prefix+'/native-parent-result.json'] == native, 'expanded quality exact native domain parent')
        for i, policy in enumerate(policies):
            need(files[f'{prefix}/policy-{i}.json'] == policy, 'expanded quality exact expanded-trained policy input')
        for case in inventory():
            index, domain, kind, phase, holding = case
            label = case_label(*case)
            run = prefix+'/'+label
            inv = helper.decode(files[run+'-invocation.json'])
            flags = ['-I', '-S', '-B'] + (['-O'] if mode == 'optimized' else [])
            root = PureWindowsPath(inv['cwd']).parent/f'proof11-t56-quality-{mode}1'
            argv = [inv['argv'][0], *flags, '-c', LAUNCH, inv['cwd'], MODULE,
                    str(root/f'policy-{index}.json'), kind, domain, phase, str(holding)]
            need(inv['argv'] == argv and inv['source_head'] == QUALITY and
                 inv['python_optimized'] == int(mode == 'optimized') and inv['policy_sha256'] == digest(policies[index])
                 and inv['native_parent_sha256'] == digest(native) and inv['stdin_bytes'] == inv['automatic_retries'] == 0
                 and processes[run]['exit'] == 0 and not files[run+'/request.bin'] and not files[run+'/stderr.bin'],
                 'T56 exact scalar invocation and process '+run)
            raw = files[run+'/stdout.bin']
            if mode == 'normal':
                quality_parts[case] = helper.decode(raw)
            else:
                need(raw == files['quality-normal/'+label+'/stdout.bin'], 'T56 exact paired scalar '+label)
            expected_processes.add(run)
        log = f'logs/proof11-t56-quality-{mode}1'
        need(files[log+'.exit'].strip() == b'0' and not files[log+'.stderr'] and
             files[log+'.stdout'].decode().splitlines() == [case_label(*case) for case in inventory()],
             'expanded original quality controller receipt')
    quality = report(native, policies, quality_parts, QUALITY, SOURCE_COUNTS['quality-normal'])
    need(quality == helper.decode(files['quality-normal/result.json']) == helper.decode(files['quality-optimized/result.json'])
         and len(expected_processes) == 138 and set(processes) == expected_processes,
         'expanded complete original native and quality process census')
    crosscheck = []
    for phase in PHASES:
        for holding in range(3):
            literal = literal_part(policies[0], 'average', phase, holding)
            primary = quality_parts[0, 'expanded', 'average', phase, holding]
            need(literal['numerator'] == primary['numerator'] and
                 literal['world_occurrence_visits'] == primary['receipt']['world_occurrence_visits'] and
                 literal['ordered_worlds_ranked'] == primary['admission']['worlds'],
                 'T56 trained policy exact literal visible-token cross-check')
            crosscheck.append({'phase': phase, 'holding': holding, **literal})
    for prefix, (_, folder, _) in runs.items():
        log = 'logs/'+folder
        if prefix.startswith('first-'):
            need(files[log+'.exit'].strip() == b'1' and not files[log+'.stdout'] and
                 b'expanded proof11 exact admitted native domain and header' in files[log+'.stderr'],
                 'T56 original controller header refusal with a successful child process')
        else:
            need(files[log+'.exit'].strip() == b'0' and not files[log+'.stderr'],
                 'T56 original successful native controller')
    pilot = 'logs/proof11-expanded-continuation-pilot'
    corrected = 'logs/proof11-expanded-continuation-reference2'
    for log in (pilot, corrected):
        need(files[log+'.exit'].strip() == b'0' and not files[log+'.stderr'],
             'T56 original prospective reference exit')
    prospective = prospective_report()
    need(helper.decode(files[corrected+'.stdout']) == prospective, 'T56 independent exact prospective continuation')
    first_prospective = helper.decode(files[pilot+'.stdout'])
    need(first_prospective['seeds'] == prospective['seeds'], 'T56 first prospective numerical trajectories')
    for first, later in zip(first_prospective['candidate_forecasts'], prospective['candidate_forecasts']):
        correction = 256 * (later['epochs'] - 32)
        need(all(later['reservation'][key] - first['reservation'][key] == correction for key in ('component', 'work')),
             'T56 prospective forecast correction')
    need(bootstrap() == before and current() == math_before and load()[2] == pins and parents()[2] == prospective_pins,
         'T56 same committed source, evidence and audit parents')
    return {'status': 'saved-exact-expanded-t56-native-training-and-quality-replay-pass',
            'original_native_exits': 30, 'original_python_partition_exits': 108,
            'native_calls_during_replay': 0, 'original_header_refusals': 2,
            'training': training, 'quality': quality, 'literal_crosscheck': crosscheck}

if __name__ == '__main__':
    print(json.dumps(replay(), indent=2))
