"""Build the read-only full52 root-trusted snapshot probe from committed source."""
import argparse
import re
from pathlib import Path

from scripts import build_native_exact_four_street as engine
from scripts.build_role_addressed_page_publish import DEPENDENCIES
from scripts.run_opponent_action_study import ROOT, git, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha

TARGET = 'role-root-trusted-snapshot'
PROBE = 'tests/native/virtual_role_root_trusted_snapshot_probe.cpp'
BUILDER = 'scripts/build_role_root_trusted_snapshot.py'
INCLUDE = re.compile(rb'^\s*#\s*include\s*"([^"]+)"', re.MULTILINE)


def native_sources():
    pending = [PROBE]
    data = {}
    while pending:
        name = pending.pop()
        if name in data:
            continue
        path = ROOT / name
        raw = engine._bounded_read(path, 2 << 20)
        data[name] = raw
        for include in INCLUDE.findall(raw):
            child = (path.parent / include.decode('ascii')).resolve()
            need(child.is_file() and child.is_relative_to(ROOT), 'root-trusted native exact quoted include boundary')
            pending.append(child.relative_to(ROOT).as_posix())
    for name in (BUILDER, 'scripts/build_role_addressed_page_publish.py', *DEPENDENCIES):
        data[name] = engine._bounded_read(ROOT / name, 2 << 20)
    return data


def register(names):
    sources = (PROBE, *(name for name in sorted(names) if name != PROBE and name not in DEPENDENCIES))
    target = ('native-' + TARGET, sources)
    need(TARGET not in engine.TARGETS or engine.TARGETS[TARGET] == target, 'root-trusted named native target identity')
    engine.TARGETS[TARGET] = target


def build(output):
    output = Path(output).resolve()
    source = native_sources()
    register(source)
    head = git('rev-parse', 'HEAD').decode().strip()
    need(not output.exists() and output.parent == ROOT.parent and
         not git('status', '--porcelain', '--untracked-files=all', '--', *source),
         'root-trusted exact fresh committed native build')
    tree = {line.split('\t', 1)[1]: line.split('\t', 1)[0].split()[2]
            for line in git('ls-tree', '-r', head).decode().splitlines()}
    output.mkdir()
    for name, raw in source.items():
        path = output / 'source' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    (output / 'source-identity.json').write_bytes(encode({'head': head,
        'raw_sha256': {name: sha(raw) for name, raw in source.items()},
        'committed_blobs': {name: tree[name] for name in source}}))
    result = engine.build(output, target=TARGET)
    need(git('rev-parse', 'HEAD').decode().strip() == head and native_sources() == source,
         'root-trusted exact native source stability')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    print(encode(build(parser.parse_args().output_dir)).decode(), end='')
