"""Build the committed uninterrupted four-epoch native target."""
import argparse
import json
from pathlib import Path

from scripts import build_role_checkpoint_resume as resume
from scripts.run_opponent_action_study import git, need

engine = resume.engine
TARGET = 'role-checkpoint-continuous'
SOURCES = ('tests/native/virtual_role_checkpoint_continuous_probe.cpp',*resume.SOURCES,
           'scripts/build_role_checkpoint_continuous.py')
DEPENDENCIES = resume.DEPENDENCIES


def register():
    resume.register()
    entry = ('native-'+TARGET,SOURCES)
    need(TARGET not in engine.TARGETS or engine.TARGETS[TARGET]==entry,'continuous role target identity')
    engine.TARGETS[TARGET] = entry


def build(output, sanitize=False):
    register()
    root = engine.ROOT
    output = Path(output).resolve()
    names = (*SOURCES,*DEPENDENCIES)
    need(not output.exists() and output!=root and root not in output.parents and
         not git('status','--porcelain','--untracked-files=all','--',*names),'continuous role fresh build and committed sources')
    head = git('rev-parse','HEAD').decode().strip()
    tree = {line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]
            for line in git('ls-tree','-r',head).decode().splitlines()}
    sources = {name:engine._bounded_read(root/name,2<<20) for name in names}
    output.mkdir()
    for name,raw in sources.items():
        path = output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    record = {'head':head,'raw_sha256':{n:engine._hash(b) for n,b in sources.items()},
              'committed_blobs':{n:tree[n] for n in sources}}
    (output/'source-identity.json').write_bytes((json.dumps(record,indent=2)+'\n').encode())
    manifest = engine.build(output,target=TARGET,sanitize=sanitize)
    need(git('rev-parse','HEAD').decode().strip()==head and all((root/n).read_bytes()==b for n,b in sources.items()),
         'continuous role exact source drift')
    return manifest


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--sanitize',action='store_true')
    options = parser.parse_args()
    print(json.dumps(build(options.output_dir,options.sanitize),indent=2))
