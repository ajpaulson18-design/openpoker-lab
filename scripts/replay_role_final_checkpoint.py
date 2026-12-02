"""Authenticate original final-checkpoint runs and replay current exact mathematics."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import sys

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT/'benchmarks/results/role-final-checkpoint-v2'
PIN = (1491, '7e8c232dc2f84c76aba22b88c94a733730029ea3435c2cb83639b1603ab49ba9')
BUILD = 'e2e92867f5d902f7b745784d2eb7b54f3a72d522'
STUDY = '312d8b1293a83c1c27cdac754a0ebbd61fcdb8d2'
REFUSALS = ('version', 'lifetime', 'selector', 'ticket-width', 'short-tape', 'trailing', 'oversize')
MUTATIONS = ('header', 'raw-root', 'regret', 'average', 'policy', 'receipt', 'parent')


def replay(packet=PACKET):
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as historical
    from scripts import replay_compact_role_storage as parent
    need = base.need
    digest = lambda raw: sha256(raw).hexdigest()

    def bootstrap():
        prior = base.bootstrap()
        name = 'scripts/replay_role_final_checkpoint.py'
        raw = archive.read(ROOT/name)
        need(not base.git('status', '--porcelain', '--untracked-files=all', '--', name) and
             digest(raw) in base.variants(base.git('show', prior[0]+':'+name)), 'checkpoint committed reader bootstrap')
        return prior, digest(raw)

    before = bootstrap()
    need(not any(n == 'tests' or n.startswith(('tests.', 'pokerlab')) for n in sys.modules), 'checkpoint fresh mathematical process')

    def load():
        return archive.load(packet, helper, pin=PIN, version='role-final-checkpoint',
                            labels=('observations', 'builds', 'objects'), packager='package_role_final_checkpoint1.py.txt')

    manifest, loaded, pins = load()
    files, builds = loaded['observations'], loaded['builds']

    class Objects(helper.GitObjects):
        def __init__(self):
            super().__init__()
            self.by_blob = {}

        def body(self, head, name):
            blob = self.tree(head).get(name)
            if blob not in self.by_blob:
                self.by_blob[blob] = super().body(head, name)
            return self.by_blob[blob]

    objects = Objects()

    def sources(members, prefix, head, count):
        record = helper.decode(members[prefix+'/source-identity.json'])
        hashes = record['raw_sha256']
        need(record['head'] == head and len(hashes) == count and set(hashes) == set(record['committed_blobs']) and
             {n[len(prefix+'/source/'):] for n in members if n.startswith(prefix+'/source/')} == set(hashes),
             'checkpoint exact original source closure')
        captured = {}
        for name, sha in hashes.items():
            raw = members[prefix+'/source/'+helper.safe_name(name)]
            blob = objects.tree(head).get(name)
            need(digest(raw) == sha and blob == record['committed_blobs'][name] and
                 (helper.source_bytes_match(raw, objects.body(head, name), name, blob) or
                  historical.HISTORICAL_CHECKOUTS.get(name) == (sha, blob)), 'checkpoint original raw/Git source identity')
            captured[name] = raw
        return captured

    build_prefix = 'role-final-checkpoint-build1'
    build_sources = sources(builds, build_prefix, BUILD, 37)
    build_bytes = builds[build_prefix+'/native-exact-build-manifest.json']
    build = helper.decode(build_bytes)
    need(build['target'] == 'role-final-checkpoint' and build['source_sha256'] ==
         {n: digest(raw) for n, raw in build_sources.items()} and builds['logs/'+build_prefix+'.exit'].strip() == b'0',
         'checkpoint exact original build closure and exit')
    captured = sources(files, 'normal', STUDY, 97)
    need(captured == sources(files, 'optimized', STUDY, 97) and
         all(captured[n] == raw for n, raw in build_sources.items()), 'checkpoint complete paired study/build closure')
    need({n for n in files if n.endswith('/source-identity.json')} == {'normal/source-identity.json', 'optimized/source-identity.json'},
         'checkpoint no extra original source inventories')

    processes, _ = helper.process_receipts(files)
    original_reports = {}
    inventory = {}
    for mode in ('normal', 'optimized'):
        report = helper.decode(files[mode+'/result.json'])
        need(report['source_head'] == STUDY and report['source_files'] == 97 and report['native_calls'] == 19 and
             len(report['cases']) == 12 and files[mode+'/native-build-manifest.json'] == build_bytes and
             files['logs/role-final-checkpoint-matrix1-'+mode+'.exit'].strip() == b'0',
             'checkpoint original matrix completion')
        original_reports[mode] = report
        for index, case in enumerate(report['cases']):
            label = case['case']
            prefix = mode+'/'+label
            need(case['native_refusals'] == (list(REFUSALS) if index == 0 else []) and
                 case['wire_mutations'] == (list(MUTATIONS) if index == 0 else []) and
                 case == helper.decode(files[prefix+'/result.json']), 'checkpoint exact original per-case receipts')
            for name in ('checkpoint', *('reject-'+x for x in case['native_refusals'])):
                proc = prefix+'/'+name
                need(proc not in inventory, 'checkpoint duplicate process')
                exit_code = 0 if name == 'checkpoint' else 2
                inventory[proc] = exit_code
                invocation = helper.decode(files[proc+'-invocation.json'])
                request = 'request.bin' if exit_code == 0 else name[7:]+'-request.bin'
                cwd = PureWindowsPath(invocation['cwd'])
                input_path = cwd.parent/('role-final-checkpoint-matrix1-'+mode)/label/request
                need(invocation['command'] == [build['executable'], str(input_path)] and
                     invocation['request_sha256'] == digest(files[prefix+'/'+request]) and
                     invocation['source_head'] == STUDY and invocation['executable_sha256'] == build['executable_sha256'] and
                     invocation['build_manifest_sha256'] == digest(build_bytes) and invocation['stdin_bytes'] == 0 and
                     invocation['automatic_retries'] == 0 and files[proc+'/request.bin'] == b'' and
                     (bool(files[proc+'/stdout.bin']), bool(files[proc+'/stderr.bin'])) == (exit_code == 0, exit_code == 2),
                     'checkpoint original exact invocation and private process streams')
    need({p: receipt['exit'] for p, receipt in processes.items()} == inventory and len(inventory) == 38,
         'checkpoint exact actual native exit census')

    from scripts.run_opponent_action_study import closure

    def current_math():
        current = closure(('scripts/run_role_final_checkpoint_matrix.py', 'tests/role_final_checkpoint_reference.py',
                           'tests/test_native_exact_reach.py', 'tests/virtual_frozen_run_control.py',
                           'scripts/replay_compact_role_storage.py'))
        need(set(current) <= set(captured) and not base.git('status', '--porcelain', '--untracked-files=all', '--', *current),
             'checkpoint complete current mathematical source')
        for name, raw in current.items():
            need(raw.replace(b'\r\n', b'\n') == captured[name].replace(b'\r\n', b'\n'),
                 'checkpoint current mathematical source identity')
        return {n: digest(raw) for n, raw in current.items()}

    math_before = current_math()
    parent_report = parent.replay()  # Fresh literal full1326/Fraction verification precedes transport comparison.

    def load_parent():
        return archive.load(parent.PACKET, helper, pin=parent.PIN, version='compact-role-storage',
                            labels=('observations', 'builds', 'objects'), packager='package_compact_role_storage1.py.txt')

    _, parent_files, parent_pins = load_parent()
    from scripts.run_frozen_role_walk_matrix import cases
    from tests.role_final_checkpoint_reference import verify

    reports = []
    for label, profile, selectors, rule in cases():
        prefix, other = 'normal/'+label, 'optimized/'+label
        old_prefix = 'matrix/normal/'+label
        previous = parent_files['observations'][old_prefix+'/compact/stdout.bin']
        request = parent_files['observations'][old_prefix+'/request.bin']
        raw = files[prefix+'/checkpoint/stdout.bin']
        need(raw == files[other+'/checkpoint/stdout.bin'] and
             request == files[prefix+'/request.bin'] == files[other+'/request.bin'], 'checkpoint exact paired historical request and native wire')
        metrics = verify(raw, previous, request, profile, selectors, rule)
        metrics = helper.decode(json.dumps(metrics).encode())
        for mode in ('normal', 'optimized'):
            name = mode+'/'+label
            old = next(r for r in original_reports[mode]['cases'] if r['case'] == label)
            protocol = helper.decode(files[name+'/protocol.json'])
            need(protocol['parent_pin'] == list(parent.PIN) and protocol['request_sha256'] == digest(request) and
                 protocol['old_compact_wire_sha256'] == digest(previous) and old['sha256'] == digest(raw) and
                 all(old[k] == v for k, v in metrics.items()), 'checkpoint independently derived complete saved metrics')
            for mutant in old['wire_mutations']:
                try:
                    verify(files[name+'/'+mutant+'-mutant.bin'], previous, request, profile, selectors, rule)
                except ValueError:
                    pass
                else:
                    raise ValueError('checkpoint saved mutation accepted: '+mutant)
        reports.append({'case': label, 'sha256': digest(raw), **metrics})
    need(bootstrap() == before and current_math() == math_before and load()[2] == pins and load_parent()[2] == parent_pins,
         'checkpoint replay source and packet drift')
    return {'status': 'role-final-checkpoint-replayed', 'source_heads': {'build': BUILD, 'study': STUDY},
            'original_native_processes': len(inventory), 'stored_expanded_bytes': manifest['stored_expanded_bytes'],
            'parent_numeric_coordinates': parent_report['numeric_coordinates_per_representation'],
            'native_calls': 0, 'archived_source_executed': False, 'quality_gate': None,
            'output_bytes': sum(r['wire_bytes'] for r in reports), 'old_output_bytes': sum(r['old_wire_bytes'] for r in reports),
            'checkpoint_numeric_coordinates': sum(r['raw_numeric_coordinates']+r['final_numeric_coordinates'] for r in reports),
            'cases': reports}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet', nargs='?', type=Path, default=PACKET)
    print(json.dumps(replay(parser.parse_args().packet), indent=2))
