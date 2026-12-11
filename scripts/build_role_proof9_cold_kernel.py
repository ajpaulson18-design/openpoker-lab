"""Build the two exact cold-kernel training variants from the same captured source."""
import argparse
import json
from pathlib import Path

from scripts import build_role_proof9_cold_training as prior
from scripts.run_opponent_action_study import git,need

engine=prior.engine
VARIANTS=('baseline','limb')
TARGETS={m:'role-proof9-cold-kernel-'+m for m in VARIANTS}
PROBES={m:'tests/native/virtual_role_proof9_cold_kernel_'+m+'_probe.cpp' for m in VARIANTS}
COMMON=(*prior.SOURCES,'native/virtual_role_cold_limb_codec.hpp','native/virtual_role_cold_profile.hpp',
        'scripts/build_role_proof9_cold_kernel.py')
DEPENDENCIES=prior.DEPENDENCIES
def sources(mode):
    return (PROBES[mode],*(PROBES[m] for m in VARIANTS if m!=mode),*COMMON)

def register():
    prior.register()
    for mode in VARIANTS:
        target=TARGETS[mode]
        entry=('native-'+target,sources(mode))
        need(target not in engine.TARGETS or engine.TARGETS[target]==entry,'cold kernel native target identity')
        engine.TARGETS[target]=entry

def build(output,mode,sanitize=False):
    register()
    root=engine.ROOT;output=Path(output).resolve()
    names=(*sources(mode),*DEPENDENCIES)
    need(not output.exists() and output!=root and root not in output.parents and
         not git('status','--porcelain','--untracked-files=all','--',*names),'cold kernel fresh committed build')
    head=git('rev-parse','HEAD').decode().strip()
    tree={line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]
          for line in git('ls-tree','-r',head).decode().splitlines()}
    code={name:engine._bounded_read(root/name,2<<20) for name in names}
    output.mkdir()
    for name,raw in code.items():
        path=output/'source'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    identity={'head':head,'raw_sha256':{n:engine._hash(b) for n,b in code.items()},
              'committed_blobs':{n:tree[n] for n in code}}
    (output/'source-identity.json').write_bytes((json.dumps(identity,indent=2)+'\n').encode())
    result=engine.build(output,target=TARGETS[mode],sanitize=sanitize)
    need(git('rev-parse','HEAD').decode().strip()==head and all((root/n).read_bytes()==b for n,b in code.items()),
         'cold kernel exact source stability')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--variant',choices=VARIANTS,required=True)
    p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--sanitize',action='store_true')
    a=p.parse_args()
    print(json.dumps(build(a.output_dir,a.variant,a.sanitize),indent=2))
