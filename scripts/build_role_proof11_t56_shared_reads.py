"""Build proof11 T56 shared-read native trainer and controls."""
import argparse
import json
from pathlib import Path

from scripts import build_role_proof11_t56 as prior
from scripts.run_opponent_action_study import git,need

engine=prior.engine
VARIANTS=('trainer','controls')
TARGETS={m:'role-proof11-t56-shared-reads-'+m for m in VARIANTS}
PROBES={'trainer':'tests/native/virtual_role_proof11_t56_shared_reads_probe.cpp', 'controls':'tests/native/virtual_role_proof11_t56_shared_reads_controls_probe.cpp'}
COMMON=(*prior.SOURCES,'native/virtual_role_cold_compact_frame.hpp','tests/native/virtual_role_proof11_t56_append_controls_probe.cpp','scripts/build_role_proof11_t56_shared_reads.py')
DEPENDENCIES=prior.DEPENDENCIES

def sources(mode):
    return (PROBES[mode],*(PROBES[m] for m in VARIANTS if m!=mode),*COMMON)

def register():
    prior.register()
    for mode in VARIANTS:
        target=TARGETS[mode];entry=('native-'+target,sources(mode))
        need(target not in engine.TARGETS or engine.TARGETS[target]==entry,'proof11 T56 shared reads target identity')
        engine.TARGETS[target]=entry

def build(output,mode,sanitize=False):
    register()
    root=engine.ROOT;output=Path(output).resolve()
    names=(*sources(mode),*DEPENDENCIES)
    need(not output.exists() and output!=root and root not in output.parents and
         not git('status','--porcelain','--untracked-files=all','--',*names),'proof11 T56 compact append fresh committed build')
    head=git('rev-parse','HEAD').decode().strip()
    tree={line.split('\t',1)[1]:line.split('\t',1)[0].split()[2] for line in git('ls-tree','-r',head).decode().splitlines()}
    code={name:engine._bounded_read(root/name,2<<20) for name in names}
    output.mkdir()
    for name,raw in code.items():
        path=output/'source'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    (output/'source-identity.json').write_bytes((json.dumps({'head':head,
        'raw_sha256':{n:engine._hash(b) for n,b in code.items()},'committed_blobs':{n:tree[n] for n in code}},indent=2)+'\n').encode())
    result=engine.build(output,target=TARGETS[mode],sanitize=sanitize)
    need(git('rev-parse','HEAD').decode().strip()==head and all((root/n).read_bytes()==b for n,b in code.items()),
         'proof11 T56 compact append exact source stability')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--variant',choices=VARIANTS,required=True)
    p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--sanitize',action='store_true')
    a=p.parse_args();print(json.dumps(build(a.output_dir,a.variant,a.sanitize),indent=2))
