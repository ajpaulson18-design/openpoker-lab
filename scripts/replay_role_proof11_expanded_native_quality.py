"""Authenticate and replay expanded native training, regressions and exact saved-policy quality."""
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'role-proof11-expanded-native-quality'
PACKET = ROOT/'benchmarks/results'/(VERSION+'-v2')
FIRST_PACKET = ROOT/'benchmarks/results'/(VERSION+'-v1')
FIRST_PIN = (1647, '5fb79775106233f1481d14091d7ab098beccde5f8cff53bf91767d1c9d8bf9b2')
PIN = (1732, '5a7bdf29876c6a66117af25163a53b983fb4c4ccaeaa3ebefe03655c6e667180')
BUILD = 'd3a382a532a24b5d2a341a4ad1d2353a6b7758bc'
NATIVE = 'a6c903306687f4e76d0dfe9ef6d567013787c519'
QUALITY = NATIVE
REGRESSION = '7514b075908f45156dab80cb471a4f04f6dd28f9'
# Exact source closure sizes are bound to the original execution receipts.
SOURCE_COUNTS = {
    'proof11-ci-fix-expanded-build1': 66,
    'proof11-expanded-regression-proof9-build1': 62,
    'proof11-expanded-regression-proof11-build1': 64,
    'normal': 178, 'optimized': 178, 'proof9': 167, 'proof11': 172,
    'quality-normal': 149, 'quality-optimized': 149,
}

def replay():
    from scripts import joint_evidence_archive as archive
    from scripts import replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper
    from scripts import replay_single_pass_packet as historical
    from scripts import replay_role_proof9_budget32_native as original9
    from scripts import replay_role_proof11_native_quality as original11
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_proof9_scheduled_matrix import retained
    from scripts.run_role_proof11_expanded_matrix import parents, verify_seed
    from scripts.run_role_proof11_expanded_quality import SOURCE, inventory, report
    from scripts.run_role_proof11_factored_quality import LAUNCH, MODULE, case_label
    from tests.role_proof11_expanded_wire_reference import forecast, request, refusal, frontdoor, CONTROL_QUOTAS, CONTROL_ERRORS
    from tests.role_proof11_factored_literal_crosscheck import literal_part
    from tests.role_proof11_quality_phase_reference import PHASES
    from tests.role_proof11_sampled_reference import SEEDS
    from tests import role_proof9_budget32_wire_reference as wire9
    from tests import role_proof11_budget32_wire_reference as wire11

    need = base.need

    def digest(raw):
        return sha256(raw).hexdigest()

    def normalized(value):
        return json.loads(json.dumps(value))

    def bootstrap():
        prior = base.bootstrap()
        name = 'scripts/replay_role_proof11_expanded_native_quality.py'
        raw = archive.read(ROOT/name)
        need(not base.git('status', '--porcelain', '--untracked-files=all', '--', name) and
             digest(raw) in base.variants(base.git('show', prior[0]+':'+name)), 'expanded committed replay bootstrap')
        return prior, digest(raw)

    before = bootstrap()

    def load():
        return archive.load(PACKET, helper, pin=PIN, version=VERSION,
                            labels=('observations', 'builds', 'objects'),
                            packager='package_role_proof11_expanded_native_quality2.py.txt')

    def first_load():
        return archive.load(FIRST_PACKET, helper, pin=FIRST_PIN, version=VERSION,
                            labels=('observations', 'builds', 'objects'),
                            packager='package_role_proof11_expanded_native_quality1.py.txt')

    _, first, first_pins = first_load()
    first_files = first['observations']
    failure_dir = ROOT/'benchmarks/results'/(VERSION+'-replay-v1')/'first-refusal'
    for mode in ('normal', 'optimized'):
        label = f'proof11-expanded-native-quality-saved-{mode}'
        need(archive.read(failure_dir/(label+'.exit')).strip() == b'1' and
             not archive.read(failure_dir/(label+'.stdout')) and
             b'expanded same committed numerical source closure' in archive.read(failure_dir/(label+'.stderr')),
             'expanded preserved source-incomplete first saved replay refusal')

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
             'expanded complete original source '+prefix)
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
                 'expanded exact archived Git source '+name)
            captured[name] = raw
        return captured

    build_data = {}
    for label, prefix, head, target in (
        ('expanded', 'proof11-ci-fix-expanded-build1', BUILD, 'role-proof11-expanded'),
        ('proof9', 'proof11-expanded-regression-proof9-build1', REGRESSION, 'role-proof9-budget32'),
        ('proof11', 'proof11-expanded-regression-proof11-build1', REGRESSION, 'role-proof11-budget32'),
    ):
        captured = source(builds, prefix, head)
        raw = builds[prefix+'/native-exact-build-manifest.json']
        manifest = helper.decode(raw)
        need(manifest['target'] == target and manifest['source_sha256'] == {name: digest(v) for name, v in captured.items()}
             and builds['logs/'+prefix+'.exit'].strip() == b'0' and not builds['logs/'+prefix+'.stderr'],
             'expanded exact original strict build '+prefix)
        build_data[label] = captured, raw, manifest
    runs = {}
    for prefix, folder, head, build, optimized in (
        ('normal', 'proof11-expanded-native-normal2', NATIVE, 'expanded', 0),
        ('optimized', 'proof11-expanded-native-optimized2', NATIVE, 'expanded', 1),
        ('proof9', 'proof11-expanded-regression-proof91', REGRESSION, 'proof9', 0),
        ('proof11', 'proof11-expanded-regression-proof111', REGRESSION, 'proof11', 0),
    ):
        captured = source(files, prefix, head, optimized)
        code, raw, build_manifest = build_data[build]
        need(raw == files[prefix+'/native-build-manifest.json'] and all(captured[name] == value for name, value in code.items()),
             'expanded complete original run/build source identity '+prefix)
        runs[prefix] = captured, folder, head, raw, build_manifest
    quality_sources = {mode: source(files, 'quality-'+mode, QUALITY, int(mode == 'optimized'))
                       for mode in ('normal', 'optimized')}
    need(runs['normal'][0] == runs['optimized'][0] and quality_sources['normal'] == quality_sources['optimized'],
         'expanded exact paired mathematical sources')

    def current():
        closures = (
            (('scripts/run_role_proof11_expanded_matrix.py',), runs['normal'][0]),
            (SOURCE, quality_sources['normal']),
        )
        result = []
        for names, captured in closures:
            code = closure(names)
            need(set(code) <= set(captured) and not base.git('status', '--porcelain', '--untracked-files=all', '--', *code)
                 and all(raw.replace(b'\r\n', b'\n') == captured[name].replace(b'\r\n', b'\n')
                         for name, raw in code.items()), 'expanded same committed numerical source closure')
            result.append({name: digest(raw) for name, raw in code.items()})
        return result

    math_before = current()
    processes, _ = helper.process_receipts(files)
    expected_processes = set()

    def observe(prefix, label, query, reason=None, flag=None):
        run = prefix+'/'+label
        _, folder, head, raw, manifest = runs[prefix]
        inv = helper.decode(files[run+'-invocation.json'])
        root = PureWindowsPath(inv['cwd']).parent/folder
        argv = [manifest['executable'], *([flag] if flag else []), str(root/(label+'-request.bin')),
                str(root/(label+'-storage'))]
        code = 0 if reason is None else 2
        need(inv['argv'] == argv and inv['source_head'] == head and inv['build_manifest_sha256'] == digest(raw)
             and inv['executable_sha256'] == manifest['executable_sha256']
             and inv['stdin_bytes'] == inv['automatic_retries'] == 0 and inv['request_sha256'] == digest(query)
             and files[run+'-request.bin'] == query and not files[run+'/request.bin'] and processes[run]['exit'] == code,
             'expanded exact original native invocation and exit '+run)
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
        need(a == b and set(a[2]) == {'rows.bin', 'wire.bin'} and
             all(files['normal/'+label+name] == first_files['normal/'+label+name]
                 for name in ('/stdout.bin', '-storage/rows.bin', '-storage/wire.bin', '/policy.json')),
             'expanded paired native output and original rerun byte identity')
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
        need(a == b and set(a[2]) == {'rows.bin', 'wire.bin'}, 'expanded exact paired quota partial output')
        result = refusal(a[0], a[1], a[2]['rows.bin'], a[2]['wire.bin'], label, SEEDS[1], fixture)
        need(helper.decode(files['normal/'+label+'/result.json']) == normalized(result) ==
             helper.decode(files['optimized/'+label+'/result.json']), 'expanded exact quota first refusal')
        refusals.append(result)
    for label, query, reason in frontdoor():
        a, b = (observe(mode, label, query, reason) for mode in ('normal', 'optimized'))
        need(a == b and a[2] == ({'sentinel.bin': b'preserved existing scratch'} if label == 'existing-scratch' else {}),
             'expanded exact early refusal before scratch mutation')
        refusals.append({'label': label, 'diagnostic': reason, 'native_stdout_bytes': 0})
    native = files['normal/result.json']
    training = {
        'status': 'verified-native-proof11-expanded-training-completed', 'source_head': NATIVE,
        'source_files': SOURCE_COUNTS['normal'], 'physical_census': census, 'forecast': forecast(),
        'results': results, 'refusals': refusals, 'native_calls': 14, 'complete_unique_training_epochs': 96,
        'native_T32_admitted': True, 'range': 'expanded', 'wire_domain': 4,
        'quality_evaluated': False, 'quality_gate': None, 'exhaustive_eleven_card_admitted': False,
        'full_nlhe_quality_claim': False,
    }
    need(native == files['optimized/result.json'] and helper.decode(native) == normalized(training),
         'expanded independent exact native training report')

    old9, pin9 = retained(original9, original9.VERSION, 'package_role_proof9_budget32_native1.py.txt')
    old11, pin11 = retained(original11, original11.VERSION, 'package_role_proof11_native_quality1.py.txt')
    for prefix, old, wire in (('proof9', old9, wire9), ('proof11', old11, wire11)):
        checks = [(f'seed{i}', wire.request(seed), None, None) for i, seed in enumerate(SEEDS)]
        checks += [(label, wire.request(SEEDS[1]), wire.CONTROL_ERRORS[label], '--'+label) for label in wire.CONTROL_QUOTAS]
        checks += [(label, query, reason, None) for label, query, reason in wire.frontdoor()]
        for label, query, reason, flag in checks:
            a = observe(prefix, label, query, reason, flag)
            start = 'normal/'+label+'-storage/'
            need(a == (old['normal/'+label+'/stdout.bin'], old['normal/'+label+'/stderr.bin'],
                       {name[len(start):]: value for name, value in old.items() if name.startswith(start)}),
                 'expanded historical original native byte parity '+prefix+'/'+label)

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
            root = PureWindowsPath(inv['cwd']).parent/f'proof11-expanded-quality-{mode}2'
            argv = [inv['argv'][0], *flags, '-c', LAUNCH, inv['cwd'], MODULE,
                    str(root/f'policy-{index}.json'), kind, domain, phase, str(holding)]
            need(inv['argv'] == argv and inv['source_head'] == QUALITY and
                 inv['python_optimized'] == int(mode == 'optimized') and inv['policy_sha256'] == digest(policies[index])
                 and inv['native_parent_sha256'] == digest(native) and inv['stdin_bytes'] == inv['automatic_retries'] == 0
                 and processes[run]['exit'] == 0 and not files[run+'/request.bin'] and not files[run+'/stderr.bin'],
                 'expanded exact scalar invocation and process '+run)
            raw = files[run+'/stdout.bin']
            need(raw == first_files[run+'/stdout.bin'], 'expanded identical original and rerun quality scalar bytes')
            if mode == 'normal':
                quality_parts[case] = helper.decode(raw)
            else:
                need(raw == files['quality-normal/'+label+'/stdout.bin'], 'expanded exact paired scalar '+label)
            expected_processes.add(run)
        log = f'logs/proof11-expanded-quality-{mode}2'
        need(files[log+'.exit'].strip() == b'0' and not files[log+'.stderr'] and
             files[log+'.stdout'].decode().splitlines() == [case_label(*case) for case in inventory()],
             'expanded original quality controller receipt')
    quality = report(native, policies, quality_parts, QUALITY, SOURCE_COUNTS['quality-normal'])
    need(quality == helper.decode(files['quality-normal/result.json']) == helper.decode(files['quality-optimized/result.json'])
         and len(expected_processes) == 164 and set(processes) == expected_processes,
         'expanded complete original native and quality process census')
    crosscheck = []
    for phase in PHASES:
        for holding in range(3):
            literal = literal_part(policies[0], 'average', phase, holding)
            primary = quality_parts[0, 'expanded', 'average', phase, holding]
            need(literal['numerator'] == primary['numerator'] and
                 literal['world_occurrence_visits'] == primary['receipt']['world_occurrence_visits'] and
                 literal['ordered_worlds_ranked'] == primary['admission']['worlds'],
                 'expanded trained policy exact literal visible-token cross-check')
            crosscheck.append({'phase': phase, 'holding': holding, **literal})
    for _, folder, _, _, _ in runs.values():
        log = 'logs/'+folder
        need(files[log+'.exit'].strip() == b'0' and not files[log+'.stderr'], 'expanded original native controller receipt')
    need(files['logs/proof11-expanded-prospective1.exit'].strip() == b'1' and
         b'cold reference legal row shape' in files['logs/proof11-expanded-prospective1.stderr'] and
         files['logs/proof11-expanded-prospective2.exit'].strip() == b'0' and
         not files['logs/proof11-expanded-prospective2.stderr'],
         'expanded retained initial legacy oracle descriptor refusal and corrected prospective result')
    need(bootstrap() == before and current() == math_before and load()[2] == pins and first_load()[2] == first_pins and parents()[2] == prospective_pins and
         retained(original9, original9.VERSION, 'package_role_proof9_budget32_native1.py.txt')[1] == pin9 and
         retained(original11, original11.VERSION, 'package_role_proof11_native_quality1.py.txt')[1] == pin11,
         'expanded same committed source, evidence and audit parents')
    return {'status': 'saved-exact-expanded-native-training-and-quality-replay-pass', 'original_native_exits': 56,
            'original_python_partition_exits': 108, 'native_calls_during_replay': 0,
            'training': training, 'quality': quality, 'literal_crosscheck': crosscheck}

if __name__ == '__main__':
    print(json.dumps(replay(), indent=2))
