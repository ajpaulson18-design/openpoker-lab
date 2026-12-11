"""Build the fixed native ticket component in an external evidence directory."""
import argparse
import json
from pathlib import Path

from scripts import build_native_exact_four_street as engine
from scripts.run_opponent_action_study import git

TARGET = 'role-ticket-stream-controls'
SOURCES = ('tests/native/role_ticket_stream_controls.cpp', 'native/role_ticket_stream.hpp',
           'scripts/build_role_ticket_stream.py', 'scripts/run_opponent_action_study.py')


def register():
    record = ('native-'+TARGET, SOURCES)
    engine._need(TARGET not in engine.TARGETS or engine.TARGETS[TARGET] == record, 'role ticket target registration')
    engine.TARGETS[TARGET] = record


def build(output, sanitize=False):
    register()
    output = Path(output).resolve()
    engine._need(not output.exists() and output != engine.ROOT and engine.ROOT not in output.parents,
                 'role ticket fresh external build')
    names = (*SOURCES, 'scripts/build_native_exact_four_street.py', 'third_party/boost-multiprecision-1.92.0/manifest.json',
             'third_party/boost-multiprecision-1.92.0/LICENSE_1_0.txt', 'third_party/boost-multiprecision-1.92.0/headers.zip')
    engine._need(not git('status', '--porcelain', '--untracked-files=all', '--', *names), 'role ticket committed build closure')
    head = git('rev-parse', 'HEAD').decode().strip()
    tree = {s.split('\t', 1)[1]: s.split('\t', 1)[0].split()[2] for s in git('ls-tree', '-r', head).decode().splitlines()}
    raw = {n: engine._bounded_read(engine.ROOT/n, 2<<20) for n in names}
    output.mkdir()
    for name, body in raw.items():
        path = output/'source'/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    (output/'source-identity.json').write_bytes((json.dumps({'head': head,
        'raw_sha256': {n: engine._hash(b) for n, b in raw.items()},
        'committed_blobs': {n: tree[n] for n in raw}}, indent=2)+'\n').encode())
    receipt = engine.build(output, target=TARGET, sanitize=sanitize)
    engine._need(git('rev-parse', 'HEAD').decode().strip() == head and
                 all((engine.ROOT/n).read_bytes() == b for n, b in raw.items()), 'role ticket build source drift')
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--sanitize', action='store_true')
    args = parser.parse_args()
    print(json.dumps(build(args.output_dir, args.sanitize), indent=2))
