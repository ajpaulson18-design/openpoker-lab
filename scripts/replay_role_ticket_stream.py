"""Replay the saved ticket comparison after verifying original source and exits."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT/'benchmarks/results/role-ticket-stream-v1'
PIN = (1455, '9df90218d94a4094bac09c78a7f3f061f189f0e5ba4708273ee28d1fb3d1d6c0')
STUDY = 'f57ce0383bd4b6ed9278a2e2042d25e6d5dcde92'
FIRST = 'ad9dddb7834483537565b20977c8ada24b10b3db'


def replay(packet=PACKET):
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as historical
    need = base.need
    digest = lambda raw: sha256(raw).hexdigest()
    head, bootstrap_hashes = base.bootstrap()
    name = 'scripts/replay_role_ticket_stream.py'
    own_source = archive.read(ROOT/name)
    need(not base.git('status', '--porcelain', '--untracked-files=all', '--', name) and
         digest(own_source) in base.variants(base.git('show', head+':'+name)), 'role ticket committed reader source')
    need(not any(n == 'tests' or n.startswith(('tests.', 'pokerlab')) for n in sys.modules), 'role ticket fresh process')

    def load():
        return archive.load(packet, helper, pin=PIN, version='role-ticket-stream',
                            labels=('observations', 'builds', 'objects'), packager='package_role_ticket_stream1.py.txt')

    manifest, loaded, pins = load()
    files, builds = loaded['observations'], loaded['builds']
    objects = helper.GitObjects()

    def authenticate(members, prefix, origin, count):
        record = helper.decode(members[prefix+'/source-identity.json'])
        captured = {}
        hashes = record['raw_sha256']
        need(record['head'] == origin and len(hashes) == count and set(hashes) == set(record['committed_blobs']) and
             {n[len(prefix+'/source/'):] for n in members if n.startswith(prefix+'/source/')} == set(hashes),
             'role ticket exact original source inventory')
        for name, sha in hashes.items():
            raw = members[prefix+'/source/'+helper.safe_name(name)]
            blob = objects.tree(origin).get(name)
            need(digest(raw) == sha and record['committed_blobs'][name] == blob and
                 (helper.source_bytes_match(raw, objects.body(origin, name), name, blob) or
                  historical.HISTORICAL_CHECKOUTS.get(name) == (sha, blob)), 'role ticket original Git and raw source')
            captured[name] = raw
        return captured

    manifests = []
    for i, origin in enumerate((FIRST, STUDY), 1):
        prefix = 'role-ticket-native-build'+str(i)
        sources = authenticate(builds, prefix, origin, 8)
        raw = builds[prefix+'/native-exact-build-manifest.json']
        build = helper.decode(raw)
        need(build['target'] == 'role-ticket-stream-controls' and
             build['source_sha256'] == {n: digest(b) for n, b in sources.items()} and
             builds['logs/'+prefix+'.exit'].strip() == b'0', 'role ticket original build closure and actual exit')
        manifests.append((raw, build, sources))
    raw_build, build, sources = manifests[1]
    captured = authenticate(files, 'normal', STUDY, 20)
    need(captured == authenticate(files, 'optimized', STUDY, 20) and all(captured[n] == raw for n, raw in sources.items()),
         'role ticket same complete builds/control source closure')

    processes, _ = helper.process_receipts(files)
    need(set(processes) == {'normal/native', 'optimized/native'} and all(p['exit'] == 0 for p in processes.values()),
         'role ticket exact original native process inventory')
    for mode in ('normal', 'optimized'):
        inv = helper.decode(files[mode+'/native-invocation.json'])
        report = helper.decode(files[mode+'/result.json'])
        need(inv['argv'] == [build['executable']] and inv['source_head'] == STUDY and
             inv['executable_sha256'] == build['executable_sha256'] and inv['build_manifest_sha256'] == digest(raw_build) and
             inv['stdin_bytes'] == 0 and inv['automatic_retries'] == 0 and
             files[mode+'/native-build-manifest.json'] == raw_build and files[mode+'/native/request.bin'] == b'' and
             files[mode+'/native/stderr.bin'] == b'' and files['logs/role-ticket-native-controls1-'+mode+'.exit'].strip() == b'0' and
             report['receipt'] == helper.decode(files[mode+'/native/process.json']) and report['source_head'] == STUDY and
             report['native_stdout_sha256'] == processes[mode+'/native']['stdout_sha256'] and
             report['expected_lf_sha256'] == digest(files[mode+'/expected-lf.bin']), 'role ticket original invocation/receipt linkage')

    from scripts.run_opponent_action_study import closure

    def current_math():
        names = closure(('scripts/run_role_ticket_stream_controls.py', 'tests/test_role_ticket_stream.py',
                         'tests/test_native_exact_reach.py', 'tests/virtual_frozen_run_control.py'))
        need(set(names) <= set(captured) and not base.git('status', '--porcelain', '--untracked-files=all', '--', *names),
             'role ticket complete committed current reference')
        for name, raw in names.items():
            need(raw.replace(b'\r\n', b'\n') == captured[name].replace(b'\r\n', b'\n'), 'role ticket current reference pin')
        return {n: digest(raw) for n, raw in names.items()}

    before = current_math()
    from scripts.run_role_ticket_stream_controls import expected_stdout
    expected = expected_stdout()
    native = files['normal/native/stdout.bin']
    need(native == files['optimized/native/stdout.bin'] and native in (expected, expected.replace(b'\n', b'\r\n')) and
         expected == files['normal/expected-lf.bin'] == files['optimized/expected-lf.bin'],
         'role ticket exact current words, guards and paired saved bytes')
    need(base.bootstrap() == (head, bootstrap_hashes) and archive.read(ROOT/name) == own_source and
         current_math() == before and load()[2] == pins, 'role ticket final packet/source drift')
    return {'status': 'native-role-ticket-reference-replayed', 'study_head': STUDY, 'first_unexecuted_build': FIRST,
            'original_native_processes': 2, 'native_calls': 0, 'archived_source_executed': False,
            'world_selectors': 48, 'action_tickets': 960, 'unused_zero_lanes': 192, 'reference_wire_sha256': digest(expected),
            'native_stdout_sha256': digest(native), 'stored_expanded_bytes': manifest['stored_expanded_bytes'],
            'seeded_native_walk_implemented': False, 'quality_gate': None}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('packet', nargs='?', type=Path, default=PACKET)
    print(json.dumps(replay(p.parse_args().packet), indent=2))
