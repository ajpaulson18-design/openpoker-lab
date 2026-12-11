"""Source-frozen matched full52 sequential T16 walk diagnostic."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_full52_durable_sequential_timing as direct
from scripts import build_role_full52_durable_sequential_walk_profile as observer
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from scripts.run_role_full52_durable_training import storage,preserve
from tests.role_full52_durable_sequential_reference import OUTPUT_CAP
from tests.role_full52_durable_walk_profile_reference import matrix
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def run(direct_exe,observer_exe,output):
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'walk observer fresh sibling evidence')
    targets={'direct':(direct,Path(direct_exe).resolve()),
             'observer':(observer,Path(observer_exe).resolve())}
    names=closure(('scripts/run_role_full52_durable_walk_profile.py',))
    for builder,_ in targets.values():
        builder.register()
        names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),
         'walk observer committed source closure')
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2]
          for s in git('ls-tree','-r',head).decode().splitlines()}
    native={key:authenticate(exe,ROOT,builder.TARGET) for key,(builder,exe) in targets.items()}
    need(set(names)<=set(tree),'walk observer complete source membership')
    output.mkdir(exist_ok=False)
    for name,raw in names.items():
        path=output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(raw) for n,raw in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    for key,(manifest,_) in native.items():
        (output/(key+'-native-build.json')).write_bytes(manifest)
    labels=[]
    retained={}
    def observe(label,given,before,mode,flag,status):
        key='direct' if mode=='direct' else 'observer'
        _,exe=targets[key]
        manifest,meta=native[key]
        scratch=output/(label+'-storage')
        preserve(scratch,before)
        need(storage(scratch)==before,'walk observer exact copied predecessor')
        preserve(output/(label+'-before'),before)
        request=output/(label+'-request.bin')
        request.write_bytes(given)
        argv=[str(exe),str(request),str(scratch)]+([flag] if flag else [])
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),
            'source_head':head,'build_manifest_sha256':sha(manifest),'executable_sha256':meta['executable_sha256'],
            'stdin_bytes':0,'automatic_retries':0,'request_sha256':sha(given),'expected_exit':status}))
        child=output/label
        receipt=run_bounded_child(argv,b'',child,stdout_limit=OUTPUT_CAP,stderr_limit=8192,timeout=120)
        after=storage(scratch)
        preserve(output/(label+'-after'),after)
        retained[scratch.name]=after
        labels.append(label)
        print(label,flush=True)
        return (child/'stdout.bin').read_bytes(),(child/'stderr.bin').read_bytes(),after,receipt
    report=matrix(observe)
    need(len(labels)==len(set(labels))==66 and len(retained)==66 and
         all(storage(output/n)==raw for n,raw in retained.items()) and
         all(authenticate(exe,ROOT,builder.TARGET)==native[key] for key,(builder,exe) in targets.items())
         and git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==raw for n,raw in names.items()),
         'walk observer exact full source/process stability')
    (output/'result.json').write_bytes(encode({'source_head':head,'source_files':len(names),**report}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('direct',type=Path)
    p.add_argument('observer',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    run(a.direct,a.observer,a.output)
