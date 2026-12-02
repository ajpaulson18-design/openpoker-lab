"""Build the integrated cold-backed five-world native proof fixture."""
import argparse
import json
from pathlib import Path

from scripts import build_role_proof9_direct_stage as prior
from scripts.run_opponent_action_study import git, need

engine=prior.engine
TARGET='role-proof9-cold-training-five-worlds'
SOURCES=('tests/native/virtual_role_proof9_cold_training_probe.cpp',*prior.SOURCES,
         'native/virtual_role_cold_rows.hpp','scripts/build_role_proof9_cold_training.py')
DEPENDENCIES=prior.DEPENDENCIES

def register():
    prior.register()
    entry=('native-'+TARGET,SOURCES)
    need(TARGET not in engine.TARGETS or engine.TARGETS[TARGET]==entry,'cold training native target identity')
    engine.TARGETS[TARGET]=entry

def build(output,sanitize=False):
    register()
    root=engine.ROOT
    output=Path(output).resolve()
    names=(*SOURCES,*DEPENDENCIES)
    need(not output.exists() and output!=root and root not in output.parents and
         not git('status','--porcelain','--untracked-files=all','--',*names),'cold training fresh committed build')
    head=git('rev-parse','HEAD').decode().strip()
    tree={line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]
          for line in git('ls-tree','-r',head).decode().splitlines()}
    sources={name:engine._bounded_read(root/name,2<<20) for name in names}
    output.mkdir()
    for name,raw in sources.items():
        path=output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    identity={'head':head,'raw_sha256':{n:engine._hash(b) for n,b in sources.items()},
              'committed_blobs':{n:tree[n] for n in sources}}
    (output/'source-identity.json').write_bytes((json.dumps(identity,indent=2)+'\n').encode())
    result=engine.build(output,target=TARGET,sanitize=sanitize)
    need(git('rev-parse','HEAD').decode().strip()==head and all((root/n).read_bytes()==b for n,b in sources.items()),
         'cold training exact source stability')
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--sanitize',action='store_true')
    opts=parser.parse_args()
    print(json.dumps(build(opts.output_dir,opts.sanitize),indent=2))
