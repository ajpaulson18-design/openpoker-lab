"""Build the explicit full52 durable sequential walk observer target."""
import argparse
import json
from pathlib import Path

from scripts import build_role_full52_durable_sequential_timing as prior
from scripts.run_opponent_action_study import git,need

engine=prior.engine
TARGET='role-full52-durable-sequential-walk-profile'
SOURCES=('tests/native/virtual_role_full52_durable_sequential_walk_profile_probe.cpp',*prior.SOURCES,'native/virtual_role_phase_diagnostics.hpp',
         'scripts/build_role_full52_durable_sequential_walk_profile.py')
DEPENDENCIES=prior.DEPENDENCIES

def register():
    prior.register()
    entry=('native-'+TARGET,SOURCES)
    need(TARGET not in engine.TARGETS or engine.TARGETS[TARGET]==entry,'durable sequential walk observer named native target identity')
    engine.TARGETS[TARGET]=entry

def build(output,sanitize=False):
    register()
    root=engine.ROOT;output=Path(output).resolve()
    names=(*SOURCES,*DEPENDENCIES)
    need(not output.exists() and output!=root and root not in output.parents and
         not git('status','--porcelain','--untracked-files=all','--',*names),'durable sequential walk observer fresh committed build')
    head=git('rev-parse','HEAD').decode().strip()
    tree={line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]
          for line in git('ls-tree','-r',head).decode().splitlines()}
    code={name:engine._bounded_read(root/name,2<<20) for name in names}
    output.mkdir()
    for name,raw in code.items():
        path=output/'source'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    (output/'source-identity.json').write_bytes((json.dumps({'head':head,
        'raw_sha256':{n:engine._hash(b) for n,b in code.items()},'committed_blobs':{n:tree[n] for n in code}},indent=2)+'\n').encode())
    result=engine.build(output,target=TARGET,sanitize=sanitize)
    need(git('rev-parse','HEAD').decode().strip()==head and all((root/n).read_bytes()==b for n,b in code.items()),
         'durable sequential walk observer exact native source stability')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--sanitize',action='store_true')
    a=p.parse_args();print(json.dumps(build(a.output_dir,a.sanitize),indent=2))
