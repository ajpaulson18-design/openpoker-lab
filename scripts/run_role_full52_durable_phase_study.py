"""Run the predeclared alternating baseline/timed full52 split-batch observation."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_full52_durable_training as baseline
from scripts import build_role_full52_durable_training_timing as timed
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from scripts.run_role_full52_durable_training import storage,preserve
from tests.role_full52_durable_native_reference import OUTPUT_CAP
from tests.role_full52_durable_phase_reference import matrix
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def run(base_exe,timed_exe,output):
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'durable phase fresh sibling evidence')
    targets={'baseline':(baseline,Path(base_exe).resolve()),'timed':(timed,Path(timed_exe).resolve())}
    names=closure(('scripts/run_role_full52_durable_phase_study.py',))
    for builder,_ in targets.values():
        builder.register()
        names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),
         'durable phase committed source closure')
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2]
          for s in git('ls-tree','-r',head).decode().splitlines()}
    native={mode:authenticate(exe,ROOT,builder.TARGET) for mode,(builder,exe) in targets.items()}
    need(set(names)<=set(tree),'durable phase exact source membership')
    output.mkdir(exist_ok=False)
    for name,raw in names.items():
        path=output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(raw) for n,raw in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    for mode,(manifest,_) in native.items():
        (output/(mode+'-native-build.json')).write_bytes(manifest)
    def observe(label,scratch_name,given,before,mode):
        _,exe=targets[mode]
        manifest,meta=native[mode]
        scratch=output/scratch_name
        need(storage(scratch)==before,'durable phase exact input generation')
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
    need(all(authenticate(exe,ROOT,builder.TARGET)==native[mode] for mode,(builder,exe) in targets.items())
         and git('rev-parse','HEAD').decode().strip()==head
         and all((ROOT/n).read_bytes()==raw for n,raw in names.items()),
         'durable phase complete exact process evidence and committed source stability')
    (output/'result.json').write_bytes(encode({'source_head':head,'source_files':len(names),**report}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline',type=Path)
    p.add_argument('timed',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    run(a.baseline,a.timed,a.output)
