"""Exercise exact final-only transport on all established full52 role cases."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
from scripts.build_role_final_checkpoint import TARGET, SOURCES, register
from scripts.run_opponent_action_study import ROOT, closure, git, need


def run(executable, output):
    executable, output = Path(executable).resolve(), Path(output).resolve()
    need(Path.cwd().resolve() == ROOT and output.parent == ROOT.parent.resolve() and
         not output.exists(), 'checkpoint fresh external evidence')
    register()
    from scripts import replay_compact_role_storage as saved, joint_evidence_archive as archive
    from scripts import replay_joint_two_epoch_packet as helper
    from scripts.run_frozen_role_walk_matrix import cases
    names = closure(('scripts/run_role_final_checkpoint_matrix.py', 'tests/role_final_checkpoint_reference.py',
                     'tests/test_native_exact_reach.py', 'tests/virtual_frozen_run_control.py',
                     'scripts/replay_compact_role_storage.py'))
    for name in (*SOURCES, 'scripts/build_native_exact_four_street.py',
                 'third_party/boost-multiprecision-1.92.0/manifest.json',
                 'third_party/boost-multiprecision-1.92.0/LICENSE_1_0.txt',
                 'third_party/boost-multiprecision-1.92.0/headers.zip'):
        names[name] = (ROOT/name).read_bytes()
    need(not git('status', '--porcelain', '--untracked-files=all', '--', *names), 'checkpoint complete committed study closure')
    head = git('rev-parse', 'HEAD').decode().strip()
    tree = {s.split('\t', 1)[1]: s.split('\t', 1)[0].split()[2] for s in git('ls-tree', '-r', head).decode().splitlines()}
    output.mkdir()

    def write(path, value):
        (output/path).write_bytes((json.dumps(value, indent=2)+'\n').encode())

    for name, raw in names.items():
        path = output/'source'/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    digest = lambda raw: sha256(raw).hexdigest()
    write('source-identity.json', {'head': head, 'python_optimized': sys.flags.optimize, 'python_version': sys.version,
        'raw_sha256': {n: digest(b) for n, b in names.items()}, 'committed_blobs': {n: tree[n] for n in names}})
    from tests.test_native_exact_reach import authenticate
    from tests.virtual_frozen_run_control import run_bounded_child
    from tests.virtual_role_walk_reference import Context
    from tests.virtual_role_walk_wire_reference import compare
    from tests.compact_role_storage_reference import unwrap
    from tests.role_final_checkpoint_reference import verify, OUTPUT

    identity = authenticate(executable, ROOT, TARGET)
    (output/'native-build-manifest.json').write_bytes(identity[0])

    def load():
        return archive.load(saved.PACKET, helper, pin=saved.PIN, version='compact-role-storage',
                            labels=('observations', 'builds', 'objects'), packager='package_compact_role_storage1.py.txt')
    _, packet, pins = load()

    def invoke(case_path, label, request_path, expected_exit):
        args = [str(executable), str(request_path)]
        write(case_path/(label+'-invocation.json'), {'command': args, 'cwd': str(ROOT), 'source_head': head,
            'build_manifest_sha256': digest(identity[0]), 'executable_sha256': identity[1]['executable_sha256'],
            'request_sha256': digest(request_path.read_bytes()), 'stdin_bytes': 0, 'automatic_retries': 0})
        receipt = run_bounded_child(args, b'', output/case_path/label, stdout_limit=OUTPUT, timeout=180)
        need((receipt['status'], receipt['actual_exit_observed'], receipt['returncode'], receipt['failures']) ==
             ('exited', True, expected_exit, []), 'checkpoint actual process exit: '+label)
        raw = (output/case_path/label/'stdout.bin').read_bytes()
        error = (output/case_path/label/'stderr.bin').read_bytes()
        need((bool(raw), bool(error)) == (expected_exit == 0, expected_exit != 0), 'checkpoint private output/refusal: '+label)
        return raw

    reports = []
    for index, (label, profile, selectors, rule) in enumerate(cases()):
        path = Path(label)
        (output/path).mkdir()
        original = packet['observations']
        prefix = 'matrix/normal/'+label
        request = original[prefix+'/request.bin']
        previous = original[prefix+'/compact/stdout.bin']
        request_path = output/path/'request.bin'
        request_path.write_bytes(request)
        write(path/'protocol.json', {'case': label, 'profile': profile, 'selectors': selectors, 'rule': rule,
              'request_sha256': digest(request), 'old_compact_wire_sha256': digest(previous), 'parent_pin': saved.PIN})
        raw = invoke(path, 'checkpoint', request_path, 0)
        report = verify(raw, previous, request, profile, selectors, rule)
        records, normalized, _storage, admission = unwrap(previous, request, profile, selectors, rule, 1)
        ctx = Context(profile, selectors, rule)
        ctx.run()
        math = compare(records, request, ctx, admission, len(normalized))
        refusals, wire_mutations = [], []
        if index == 0:
            def change(data, offset, value):
                changed = bytearray(data)
                struct.pack_into('<Q', changed, offset, value)
                return bytes(changed)

            count, = struct.unpack_from('<Q', request, 64)
            need(count > 0, 'checkpoint named short ticket control')
            shorter = change(request, 64, count-1)
            shorter = shorter[:96+8*(count-1)] + shorter[96+8*count:]
            for name, bad in (('version', change(request, 8, 2)), ('lifetime', change(request, 24, 3)),
                              ('selector', change(request, 32, 1624350)), ('ticket-width', change(request, 96, 1<<52)),
                              ('short-tape', shorter), ('trailing', request+b'\0'), ('oversize', bytes(4097))):
                bad_path = output/path/(name+'-request.bin')
                bad_path.write_bytes(bad)
                invoke(path, 'reject-'+name, bad_path, 2)
                refusals.append(name)
            at = report['first_coordinate_offset']
            for name, offset in (('header', 8), ('raw-root', 480), ('regret', at), ('average', at+48), ('policy', at+56),
                                 ('receipt', len(raw)-32), ('parent', len(raw)-16)):
                bad = bytearray(raw)
                bad[offset] ^= 1
                (output/path/(name+'-mutant.bin')).write_bytes(bad)
                try:
                    verify(bytes(bad), previous, request, profile, selectors, rule)
                except ValueError:
                    wire_mutations.append(name)
                else:
                    raise ValueError('checkpoint altered frame accepted: '+name)
        result = {'case': label, 'sha256': digest(raw), 'exact_parent_reference_coordinates': math['all_numeric_coordinates'],
                  'native_refusals': refusals, 'wire_mutations': wire_mutations, **report}
        write(path/'result.json', result)
        reports.append(result)
        print(json.dumps({k: result[k] for k in ('case', 'wire_bytes', 'wire_bytes_saved', 'final_rows', 'sha256')}), flush=True)
    need(authenticate(executable, ROOT, TARGET) == identity and load()[2] == pins and
         head == git('rev-parse', 'HEAD').decode().strip() and all((ROOT/n).read_bytes() == b for n,b in names.items()),
         'checkpoint final source, executable and parent drift')
    result = {'status': 'role-final-checkpoint-matrix-complete', 'source_head': head, 'source_files': len(names),
              'cases': reports, 'native_calls': 12+sum(len(x['native_refusals']) for x in reports),
              'output_bytes': sum(x['wire_bytes'] for x in reports), 'old_output_bytes': sum(x['old_wire_bytes'] for x in reports),
              'coordinates': sum(x['raw_numeric_coordinates']+x['final_numeric_coordinates'] for x in reports),
              'quality_gate': None}
    write('result.json', result)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('executable', type=Path)
    p.add_argument('output', type=Path)
    a = p.parse_args()
    run(a.executable, a.output)
