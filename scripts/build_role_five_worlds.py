"""Build the committed five-world native target and typed allocation control."""
import argparse
import json
from pathlib import Path

from scripts import build_role_checkpoint_continuous as prior
from scripts.run_opponent_action_study import git, need

engine = prior.engine
TARGET = 'role-five-worlds'
SOURCES = ('tests/native/virtual_role_five_worlds_probe.cpp',*prior.SOURCES,'scripts/build_role_five_worlds.py')
DEPENDENCIES = prior.DEPENDENCIES


def register():
    prior.register()
    entry = ('native-'+TARGET,SOURCES)
    need(TARGET not in engine.TARGETS or engine.TARGETS[TARGET]==entry,'five-world role target identity')
    engine.TARGETS[TARGET] = entry


def build(output, sanitize=False):
    register()
    root = engine.ROOT
    output = Path(output).resolve()
    names = (*SOURCES,*DEPENDENCIES)
    need(not output.exists() and output!=root and root not in output.parents and
         not git('status','--porcelain','--untracked-files=all','--',*names),'five-world role fresh build and committed sources')
    head = git('rev-parse','HEAD').decode().strip()
    tree = {line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]
            for line in git('ls-tree','-r',head).decode().splitlines()}
    sources = {n:engine._bounded_read(root/n,2<<20) for n in names}
    output.mkdir()
    for n,b in sources.items():
        path = output/'source'/n
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
    identity = {'head':head,'raw_sha256':{n:engine._hash(b) for n,b in sources.items()},
                'committed_blobs':{n:tree[n] for n in sources}}
    (output/'source-identity.json').write_bytes((json.dumps(identity,indent=2)+'\n').encode())
    manifest = engine.build(output,target=TARGET,sanitize=sanitize)
    need(git('rev-parse','HEAD').decode().strip()==head and all((root/n).read_bytes()==b for n,b in sources.items()),
         'five-world role complete compiler source drift')
    return manifest


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--sanitize',action='store_true')
    opts = parser.parse_args()
    print(json.dumps(build(opts.output_dir,opts.sanitize),indent=2))
