"""Explicit build for the full52 compact checkpoint image validation boundary."""
import argparse
import json
from pathlib import Path

from scripts import build_frozen_role_walk as parent
from scripts.run_opponent_action_study import git

engine = parent.engine
TARGET = 'role-checkpoint-image'
SOURCES = ('tests/native/virtual_role_checkpoint_image_probe.cpp', 'native/virtual_role_checkpoint_image.hpp',
           *parent.SOURCES[parent.TARGET], 'scripts/build_role_checkpoint_image.py')


def register():
    parent.register()
    value = ('native-'+TARGET, SOURCES)
    engine._need(TARGET not in engine.TARGETS or engine.TARGETS[TARGET]==value, 'checkpoint image target registration')
    engine.TARGETS[TARGET] = value


def build(output, sanitize=False):
    register()
    output = Path(output).resolve()
    engine._need(not output.exists() and output!=engine.ROOT and engine.ROOT not in output.parents,
                 'checkpoint image fresh external build')
    names = (*SOURCES, 'scripts/build_native_exact_four_street.py',
             'third_party/boost-multiprecision-1.92.0/manifest.json',
             'third_party/boost-multiprecision-1.92.0/LICENSE_1_0.txt',
             'third_party/boost-multiprecision-1.92.0/headers.zip')
    engine._need(not git('status','--porcelain','--untracked-files=all','--',*names),
                 'checkpoint image complete committed build sources')
    head = git('rev-parse','HEAD').decode().strip()
    blobs = {s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    raw = {n:engine._bounded_read(engine.ROOT/n,2<<20) for n in names}
    output.mkdir()
    for n,b in raw.items():
        path = output/'source'/n
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    record = {'head':head,'raw_sha256':{n:engine._hash(b) for n,b in raw.items()},
              'committed_blobs':{n:blobs[n] for n in raw}}
    (output/'source-identity.json').write_bytes((json.dumps(record,indent=2)+'\n').encode())
    result = engine.build(output,target=TARGET,sanitize=sanitize)
    engine._need(git('rev-parse','HEAD').decode().strip()==head and all((engine.ROOT/n).read_bytes()==b for n,b in raw.items()),
                 'checkpoint image raw build source drift')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--sanitize',action='store_true')
    a=p.parse_args()
    print(json.dumps(build(a.output_dir,a.sanitize),indent=2))
