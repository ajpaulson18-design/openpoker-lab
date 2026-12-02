"""Explicit final-checkpoint target, using the unchanged shared native owners."""
import argparse
import json
from pathlib import Path
from scripts import build_compact_role_storage as prior
from scripts.run_opponent_action_study import git

engine = prior.engine
TARGET = 'role-final-checkpoint'
SOURCES = ('tests/native/virtual_role_final_checkpoint_probe.cpp', *prior.SOURCES[prior.COMPACT],
           'scripts/build_role_final_checkpoint.py')


def register():
    prior.register(); record = ('native-'+TARGET, SOURCES)
    engine._need(TARGET not in engine.TARGETS or engine.TARGETS[TARGET] == record, 'checkpoint explicit target registration')
    engine.TARGETS[TARGET] = record


def build(output, sanitize=False):
    register(); output = Path(output).resolve()
    engine._need(not output.exists() and output != engine.ROOT and engine.ROOT not in output.parents, 'checkpoint fresh external build')
    names = (*SOURCES, 'scripts/build_native_exact_four_street.py', 'third_party/boost-multiprecision-1.92.0/manifest.json',
             'third_party/boost-multiprecision-1.92.0/LICENSE_1_0.txt', 'third_party/boost-multiprecision-1.92.0/headers.zip')
    engine._need(not git('status', '--porcelain', '--untracked-files=all', '--', *names), 'checkpoint complete committed build closure')
    head = git('rev-parse', 'HEAD').decode().strip()
    tree = {s.split('\t', 1)[1]: s.split('\t', 1)[0].split()[2] for s in git('ls-tree', '-r', head).decode().splitlines()}
    raw = {n: engine._bounded_read(engine.ROOT/n, 2<<20) for n in names}; output.mkdir()
    for name, body in raw.items():
        path = output/'source'/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
    (output/'source-identity.json').write_text(json.dumps({'head': head, 'raw_sha256': {n: engine._hash(b) for n, b in raw.items()},
        'committed_blobs': {n: tree[n] for n in raw}}, indent=2)+'\n')
    result = engine.build(output, target=TARGET, sanitize=sanitize)
    engine._need(git('rev-parse', 'HEAD').decode().strip() == head and all((engine.ROOT/n).read_bytes() == b for n, b in raw.items()),
                 'checkpoint complete raw source/HEAD drift')
    result['scope'] = ('Explicit fixed full52 deterministic T2 shared-role traversal; both original raw transcripts and one final compact checkpoint. '
                       'Same private Store, full-history identity and old conservative complete envelope. No import/resume, RNG, longer lifetime, CPU/RSS or quality claim.')
    path = Path(result.pop('manifest_path')); path.write_text(json.dumps(result, sort_keys=True, indent=2)+'\n')
    return {**result, 'manifest_path': str(path)}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); p.add_argument('--output-dir', type=Path, required=True); p.add_argument('--sanitize', action='store_true')
    a = p.parse_args(); print(json.dumps(build(a.output_dir, a.sanitize), indent=2))
