"""Build the explicit native continuation target from a committed source closure."""
import argparse
import json
from pathlib import Path

from scripts import build_role_seeded_checkpoint as seeded
from scripts.run_opponent_action_study import git

engine = seeded.engine
TARGET = 'role-checkpoint-resume'
SOURCES = ('tests/native/virtual_role_checkpoint_resume_probe.cpp',
           'native/virtual_role_checkpoint_resume.hpp', 'native/virtual_role_checkpoint_image.hpp',
           *seeded.SOURCES, 'scripts/build_role_checkpoint_resume.py')
DEPENDENCIES = ('scripts/build_native_exact_four_street.py',
                'third_party/boost-multiprecision-1.92.0/manifest.json',
                'third_party/boost-multiprecision-1.92.0/LICENSE_1_0.txt',
                'third_party/boost-multiprecision-1.92.0/headers.zip')


def register():
    seeded.register()
    entry = ('native-'+TARGET, SOURCES)
    engine._need(TARGET not in engine.TARGETS or engine.TARGETS[TARGET]==entry, 'role resume target registration')
    engine.TARGETS[TARGET] = entry


def build(output, sanitize=False):
    register()
    output = Path(output).resolve()
    engine._need(not output.exists() and output != engine.ROOT and engine.ROOT not in output.parents,
                 'role resume fresh external build')
    names = (*SOURCES, *DEPENDENCIES)
    engine._need(not git('status', '--porcelain', '--untracked-files=all', '--', *names),
                 'role resume complete committed build sources')
    head = git('rev-parse', 'HEAD').decode().strip()
    tree = {line.split('\t', 1)[1]: line.split('\t', 1)[0].split()[2]
            for line in git('ls-tree', '-r', head).decode().splitlines()}
    raw = {name: engine._bounded_read(engine.ROOT/name, 2<<20) for name in names}
    output.mkdir()
    for name, body in raw.items():
        path = output/'source'/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    info = {'head': head, 'raw_sha256': {name: engine._hash(body) for name, body in raw.items()},
            'committed_blobs': {name: tree[name] for name in raw}}
    (output/'source-identity.json').write_bytes((json.dumps(info, indent=2)+'\n').encode())
    result = engine.build(output, target=TARGET, sanitize=sanitize)
    engine._need(git('rev-parse', 'HEAD').decode().strip()==head and
                 all((engine.ROOT/name).read_bytes()==body for name, body in raw.items()),
                 'role resume raw build source drift')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--sanitize', action='store_true')
    options = parser.parse_args()
    print(json.dumps(build(options.output_dir, options.sanitize), indent=2))
