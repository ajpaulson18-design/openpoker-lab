"""Run the source-frozen full-deck sparse profile and independent rank oracle."""
import argparse
from pathlib import Path
import sys
from scripts import build_role_full52_literal_rank_census as builder
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from tests.role_full52_rank_profile_reference import matrix
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def run(executable,output):
    executable=Path(executable).resolve()
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'rank profile fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_full52_rank_profile_study.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'rank profile exact committed source')
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    manifest,metadata=authenticate(executable,ROOT,builder.TARGET)
    output.mkdir()
    for name,raw in names.items():
        path=output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(raw) for n,raw in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    (output/'native-build.json').write_bytes(manifest)
    calls=[]
    def observe(label,request,status=0):
        argv=[str(executable)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
            'build_manifest_sha256':sha(manifest),'executable_sha256':metadata['executable_sha256'],
            'stdin_bytes':len(request),'request_sha256':sha(request),'automatic_retries':0}))
        child=output/label
        receipt=run_bounded_child(argv,request,child,stdout_limit=4096,stderr_limit=2048,timeout=120)
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])
             ==('exited',True,status,[]),'rank profile actual native exit '+label)
        calls.append(label)
        print(label,flush=True)
        return (child/'stdout.bin').read_bytes(),(child/'stderr.bin').read_bytes()
    result=matrix(observe)
    need(len(calls)==len(set(calls))==92 and authenticate(executable,ROOT,builder.TARGET)==(manifest,metadata)
         and git('rev-parse','HEAD').decode().strip()==head
         and all((ROOT/n).read_bytes()==raw for n,raw in names.items()),
         'rank profile complete actual native exits and source stability')
    (output/'result.json').write_bytes(encode({'source_head':head,'source_files':len(names),
        'native_validation_calls':len(calls),**result}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('executable',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    run(a.executable,a.output)
