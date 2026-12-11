"""Run exact native compact backing, independent fault controls and paired timings."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_proof11_t56_compact_append as builder
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from scripts.run_role_proof11_t56_stage_study import parent
from tests.role_proof11_t56_native_compact_append_reference import study
from tests.role_proof11_t56_wire_reference import forecast
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def run(fixed, compact, controls, output):
    paths={mode:Path(path).resolve() for mode,path in zip(builder.VARIANTS,(fixed,compact,controls))}
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'compact append requires fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_proof11_t56_compact_append.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.sources('fixed'),*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names), 'compact exact committed sources')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    builds={mode:authenticate(p,ROOT,builder.TARGETS[mode]) for mode,p in paths.items()}
    data,pins,fixture=parent()
    output.mkdir()
    for name, raw in names.items():
        path=output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(data) for n,data in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    for mode,(raw,_) in builds.items():
        (output/(mode+'-native-build.json')).write_bytes(raw)
    calls=[]
    output_limit=forecast()['output_disk_bytes']

    def observe(mode,label,given,flag=None,status=0):
        scratch=output/(label+'-storage')
        if label.endswith('-existing-scratch'):
            scratch.mkdir()
            (scratch/'sentinel.bin').write_bytes(b'preserved existing scratch')
        manifest,meta=builds[mode]
        argv=[str(paths[mode])]
        if flag:
            argv.append(flag)
        if given is not None:
            request_file=output/(label+'-request.bin')
            request_file.write_bytes(given)
            argv.append(str(request_file))
        argv.append(str(scratch))
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
            'build_manifest_sha256':sha(manifest),'executable_sha256':meta['executable_sha256'],
            'stdin_bytes':0,'automatic_retries':0,'request_sha256':sha(given or b''),'mode':mode}))
        child=output/label
        outcome=run_bounded_child(argv,b'',child,stdout_limit=output_limit,stderr_limit=8192,timeout=120)
        need((outcome['status'],outcome['actual_exit_observed'],outcome['returncode'],outcome['failures'])
             ==('exited',True,status,[]), 'compact actual native termination '+label)
        calls.append(label)
        print(label,flush=True)
        return ((child/'stdout.bin').read_bytes(),(child/'stderr.bin').read_bytes(),
                {p.name:p.read_bytes() for p in scratch.iterdir()} if scratch.exists() else {})

    result=study(observe,data,fixture)
    need(len(calls)==len(set(calls))==103 and parent()[1]==pins and
         all(authenticate(p,ROOT,builder.TARGETS[mode])==builds[mode] for mode,p in paths.items())
         and git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==raw for n,raw in names.items()),
         'compact complete exact sources, observed calls and independent parent')
    (output/'result.json').write_bytes(encode({'status':'verified-proof11-t56-native-compact-append',
        'source_head':head,'source_files':len(names),'native_calls':len(calls),**result}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for kind in ('fixed','compact','controls','output'):
        parser.add_argument(kind,type=Path)
    args=parser.parse_args()
    run(args.fixed,args.compact,args.controls,args.output)
