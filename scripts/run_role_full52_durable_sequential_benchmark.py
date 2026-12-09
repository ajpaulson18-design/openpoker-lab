"""Source-frozen matched intermediate/sequential native continuation timing."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_full52_durable_intermediate as intermediate
from scripts import build_role_full52_durable_intermediate_timing as intermediate_timing
from scripts import build_role_full52_durable_sequential as sequential
from scripts import build_role_full52_durable_sequential_timing as sequential_timing
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from scripts.run_role_full52_durable_training import storage,preserve
from tests.role_full52_durable_sequential_reference import OUTPUT_CAP
from tests.role_full52_durable_sequential_benchmark_reference import matrix
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def run(intermediate_exe,intermediate_timed_exe,sequential_exe,sequential_timed_exe,output):
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'matched sequential fresh sibling evidence')
    targets={('intermediate',False):(intermediate,Path(intermediate_exe).resolve()),
             ('intermediate',True):(intermediate_timing,Path(intermediate_timed_exe).resolve()),
             ('sequential',False):(sequential,Path(sequential_exe).resolve()),
             ('sequential',True):(sequential_timing,Path(sequential_timed_exe).resolve())}
    names=closure(('scripts/run_role_full52_durable_sequential_benchmark.py',))
    for builder,_ in targets.values():
        builder.register()
        names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),
         'matched sequential committed source closure')
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2]
          for s in git('ls-tree','-r',head).decode().splitlines()}
    native={key:authenticate(exe,ROOT,builder.TARGET) for key,(builder,exe) in targets.items()}
    need(set(names)<=set(tree),'matched sequential exact source membership')
    output.mkdir(exist_ok=False)
    for name,raw in names.items():
        path=output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(raw) for n,raw in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    for (mode,timed),(manifest,_) in native.items():
        (output/(mode+('-timed' if timed else '-untimed')+'-native-build.json')).write_bytes(manifest)
    def observe(label,given,before,mode,timed):
        _,exe=targets[mode,timed]
        manifest,meta=native[mode,timed]
        scratch=output/(label+'-storage')
        preserve(scratch,before)
        need(storage(scratch)==before,'matched sequential exact input generation')
        preserve(output/(label+'-before'),before)
        request=output/(label+'-request.bin')
        request.write_bytes(given)
        argv=[str(exe),str(request),str(scratch)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),
            'source_head':head,'build_manifest_sha256':sha(manifest),'executable_sha256':meta['executable_sha256'],
            'stdin_bytes':0,'automatic_retries':0,'request_sha256':sha(given)}))
        child=output/label
        receipt=run_bounded_child(argv,b'',child,stdout_limit=OUTPUT_CAP,stderr_limit=8192,timeout=120)
        after=storage(scratch)
        preserve(output/(label+'-after'),after)
        print(label,flush=True)
        return (child/'stdout.bin').read_bytes(),(child/'stderr.bin').read_bytes(),after,receipt
    report=matrix(observe)
    need(all(authenticate(exe,ROOT,builder.TARGET)==native[key] for key,(builder,exe) in targets.items())
         and git('rev-parse','HEAD').decode().strip()==head
         and all((ROOT/n).read_bytes()==raw for n,raw in names.items()),
         'matched sequential exact source stability and process evidence')
    (output/'result.json').write_bytes(encode({'source_head':head,'source_files':len(names),**report}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('intermediate','intermediate_timed','sequential','sequential_timed','output'):
        p.add_argument(arg,type=Path)
    a=p.parse_args()
    run(a.intermediate,a.intermediate_timed,a.sequential,a.sequential_timed,a.output)
