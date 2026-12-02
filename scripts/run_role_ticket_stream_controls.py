"""Run frozen native ticket controls against the Python standard-library reference."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts.build_role_ticket_stream import SOURCES, TARGET, register
from scripts.run_opponent_action_study import ROOT, closure, git, need


def expected_stdout():
    from scripts.role_ticket_stream import MAX_ROLE_TICKETS, RoleTicketStream

    lines = []
    for seed_kind, seed in enumerate((bytes(32), bytes(range(32)), bytes([255])*32)):
        for profile in (0, 1):
            stream = RoleTicketStream(seed, profile)
            for epoch in (0, 256, 1 << 32, (1 << 64)-1):
                private, board = stream.world(epoch)
                lines.append(f'WORLD {seed_kind} {profile} {epoch} {private} {board}')
                for target in (0, 1):
                    for block in (0, 1, 25):
                        tickets = [stream.action(epoch, target, i) if i < MAX_ROLE_TICKETS else 0
                                   for i in range(8*block, 8*block+8)]
                        lines.append(f'ACTION {seed_kind} {profile} {epoch} {target} {block} ' +
                                     ' '.join(map(str, tickets)))
    lines.extend(('EXHAUSTED', 'ACTION_RANGE_REFUSED', 'PASS 24 144 8'))
    return ('\n'.join(lines)+'\n').encode()


def run(executable, output):
    executable, output = Path(executable).resolve(), Path(output).resolve()
    need(Path.cwd().resolve() == ROOT and output.parent == ROOT.parent.resolve() and
         not output.exists(), 'role ticket fresh external control evidence')
    register()
    names = closure(('scripts/run_role_ticket_stream_controls.py', 'tests/test_role_ticket_stream.py',
                     'tests/test_native_exact_reach.py', 'tests/virtual_frozen_run_control.py'))
    for name in (*SOURCES, 'scripts/build_native_exact_four_street.py',
                 'third_party/boost-multiprecision-1.92.0/manifest.json',
                 'third_party/boost-multiprecision-1.92.0/LICENSE_1_0.txt',
                 'third_party/boost-multiprecision-1.92.0/headers.zip'):
        names[name] = (ROOT/name).read_bytes()
    need(not git('status', '--porcelain', '--untracked-files=all', '--', *names), 'role ticket complete clean source closure')
    head = git('rev-parse', 'HEAD').decode().strip()
    tree = {s.split('\t', 1)[1]: s.split('\t', 1)[0].split()[2] for s in git('ls-tree', '-r', head).decode().splitlines()}
    output.mkdir()

    def record(name, value):
        (output/name).write_bytes((json.dumps(value, indent=2)+'\n').encode())

    for name, raw in names.items():
        path = output/'source'/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    digest = lambda raw: sha256(raw).hexdigest()
    record('source-identity.json', {'head': head, 'raw_sha256': {n: digest(b) for n, b in names.items()},
           'committed_blobs': {n: tree[n] for n in names}})
    from tests.test_native_exact_reach import authenticate
    from tests.virtual_frozen_run_control import run_bounded_child

    build = authenticate(executable, ROOT, TARGET)
    (output/'native-build-manifest.json').write_bytes(build[0])
    command = [str(executable)]
    record('native-invocation.json', {'argv': command, 'cwd': str(ROOT), 'source_head': head,
           'executable_sha256': build[1]['executable_sha256'], 'build_manifest_sha256': digest(build[0]),
           'stdin_bytes': 0, 'automatic_retries': 0})
    receipt = run_bounded_child(command, b'', output/'native', stdout_limit=65536, timeout=30)
    need((receipt['status'], receipt['actual_exit_observed'], receipt['returncode'], receipt['failures']) ==
         ('exited', True, 0, []) and (output/'native/stderr.bin').read_bytes() == b'', 'role ticket actual native control exit')
    expected = expected_stdout()
    (output/'expected-lf.bin').write_bytes(expected)
    actual = (output/'native/stdout.bin').read_bytes()
    need(actual in (expected, expected.replace(b'\n', b'\r\n')), 'role ticket every native world/action word matches independent reference')
    need(authenticate(executable, ROOT, TARGET) == build and git('rev-parse', 'HEAD').decode().strip() == head and
         all((ROOT/n).read_bytes() == b for n,b in names.items()), 'role ticket final build/source drift')
    result = {'status': 'native-role-ticket-reference-parity', 'source_head': head, 'source_files': len(names),
        'world_selectors': 48, 'action_values': 960, 'unused_zero_lanes': 192, 'native_calls': 1,
        'native_stdout_sha256': digest(actual), 'expected_lf_sha256': digest(expected), 'receipt': receipt,
        'quality_gate': None, 'native_training_calls': 0, 'seeded_native_walk_implemented': False}
    record('result.json', result)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.executable, args.output), indent=2))
