"""Run exact shared-read native controls and T56 parity matrix."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_proof11_t56_shared_reads as builder
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from scripts.run_role_proof11_t56_stage_study import parent
from tests.role_proof11_t56_native_shared_reads_reference import matrix,forecast
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def run(trainer,controls,output):
    paths={'trainer':Path(trainer).resolve(),'controls':Path(controls).resolve()}
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'shared read fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_proof11_t56_shared_reads.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.sources('trainer'),*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'shared read exact committed sources')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    builds={mode:authenticate(p,ROOT,builder.TARGETS[mode]) for mode,p in paths.items()}
    data,pins,fixture=parent()
    output.mkdir()
    for name,raw in names.items():
        path=output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(raw) for n,raw in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    for mode,(raw,_) in builds.items():
        (output/(mode+'-native-build.json')).write_bytes(raw)
    calls=[]
    def observe(mode,label,given,flag=None,status=0):
        scratch=output/(label+'-storage')
        if label=='existing-scratch':
            scratch.mkdir()
            (scratch/'sentinel.bin').write_bytes(b'preserved existing scratch')
        manifest,meta=builds[mode]
        argv=[str(paths[mode])]
        if flag:
            argv.append(flag)
        if given is not None:
            query=output/(label+'-request.bin')
            query.write_bytes(given)
            argv.append(str(query))
        argv.append(str(scratch))
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
            'build_manifest_sha256':sha(manifest),'executable_sha256':meta['executable_sha256'],
            'stdin_bytes':0,'automatic_retries':0,'request_sha256':sha(given or b''),'mode':mode}))
        child=output/label
        receipt=run_bounded_child(argv,b'',child,stdout_limit=forecast()['output_disk_bytes'],
                                  stderr_limit=8192,timeout=120)
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])
             ==('exited',True,status,[]),'shared read actual native exit '+label)
        calls.append(label)
        print(label,flush=True)
        return ((child/'stdout.bin').read_bytes(),(child/'stderr.bin').read_bytes(),
                {p.name:p.read_bytes() for p in scratch.iterdir()} if scratch.exists() else {})
    result=matrix(observe,data,fixture)
    need(len(calls)==len(set(calls))==17 and parent()[1]==pins and
         all(authenticate(p,ROOT,builder.TARGETS[mode])==builds[mode] for mode,p in paths.items())
         and git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==raw for n,raw in names.items()),
         'shared read source, independent parent and native exit stability')
    (output/'result.json').write_bytes(encode({'status':'verified-native-t56-shared-read-reservation',
        'source_head':head,'source_files':len(names),'native_calls':len(calls),**result}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('trainer','controls','output'):
        parser.add_argument(name,type=Path)
    a=parser.parse_args()
    run(a.trainer,a.controls,a.output)
