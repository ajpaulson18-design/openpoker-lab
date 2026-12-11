"""Build the explicit seeded checkpoint target with the complete source closure."""
import argparse
import json
from pathlib import Path

from scripts import build_role_final_checkpoint as prior
from scripts.run_opponent_action_study import git

engine = prior.engine
TARGET = 'role-seeded-checkpoint'
SOURCES = ('tests/native/virtual_role_seeded_checkpoint_probe.cpp', *prior.SOURCES,
           'native/role_ticket_stream.hpp', 'native/virtual_role_seeded_tickets.hpp',
           'scripts/build_role_seeded_checkpoint.py')


def register():
    prior.register()
    entry = ('native-'+TARGET, SOURCES)
    engine._need(TARGET not in engine.TARGETS or engine.TARGETS[TARGET] == entry, 'seeded checkpoint target registration')
    engine.TARGETS[TARGET] = entry


def build(output, sanitize=False):
    register()
    output = Path(output).resolve()
    engine._need(not output.exists() and output != engine.ROOT and engine.ROOT not in output.parents,
                 'seeded checkpoint new external build required')
    names = (*SOURCES, 'scripts/build_native_exact_four_street.py', 'third_party/boost-multiprecision-1.92.0/manifest.json',
             'third_party/boost-multiprecision-1.92.0/LICENSE_1_0.txt', 'third_party/boost-multiprecision-1.92.0/headers.zip')
    engine._need(not git('status', '--porcelain', '--untracked-files=all', '--', *names), 'seeded checkpoint committed build closure')
    head = git('rev-parse', 'HEAD').decode().strip()
    tree = {s.split('\t', 1)[1]: s.split('\t', 1)[0].split()[2] for s in git('ls-tree', '-r', head).decode().splitlines()}
    raw = {name: engine._bounded_read(engine.ROOT/name, 2<<20) for name in names}
    output.mkdir()
    for name, body in raw.items():
        path = output/'source'/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    record = {'head': head, 'raw_sha256': {n: engine._hash(b) for n, b in raw.items()},
              'committed_blobs': {n: tree[n] for n in raw}}
    (output/'source-identity.json').write_bytes((json.dumps(record, indent=2)+'\n').encode())
    result = engine.build(output, target=TARGET, sanitize=sanitize)
    engine._need(git('rev-parse', 'HEAD').decode().strip()==head and all((engine.ROOT/n).read_bytes()==b for n,b in raw.items()),
                 'seeded checkpoint build source drift')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir', type=Path, required=True)
    p.add_argument('--sanitize', action='store_true')
    a = p.parse_args()
    print(json.dumps(build(a.output_dir, a.sanitize), indent=2))
