"""Execute the bounded full52 uniform suit-orbit native witness and retain original exits."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_full52_suit_orbit as builder
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from tests.role_full52_orbit_native_wire_reference import matrix, forecast
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def run(trainer, output):
    trainer=Path(trainer).resolve()
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'full52 fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_full52_suit_orbit.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),
         'full52 committed source closure')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2]
          for s in git('ls-tree','-r',head).decode().splitlines()}
    manifest,meta=authenticate(trainer,ROOT,builder.TARGET)
    output.mkdir()
    for name,raw in names.items():
        p=output/'source'/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(raw) for n,raw in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    (output/'native-build.json').write_bytes(manifest)
    calls=[]
    def observe(label,given,flag=None,status=0):
        scratch=output/(label+'-storage')
        if label=='existing-scratch':
            scratch.mkdir()
            (scratch/'sentinel.bin').write_bytes(b'preserved existing scratch')
        query=output/(label+'-request.bin')
        query.write_bytes(given)
        argv=[str(trainer)]
        if flag:
            argv.append(flag)
        argv += [str(query),str(scratch)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),
            'source_head':head,'build_manifest_sha256':sha(manifest),
            'executable_sha256':meta['executable_sha256'],'stdin_bytes':0,'automatic_retries':0,
            'request_sha256':sha(given)}))
        child=output/label
        receipt=run_bounded_child(argv,b'',child,stdout_limit=forecast()['output_disk_bytes'],
                                  stderr_limit=8192,timeout=120)
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])
             ==('exited',True,status,[]),'full52 actual native exit '+label)
        calls.append(label)
        print(label,flush=True)
        return ((child/'stdout.bin').read_bytes(),(child/'stderr.bin').read_bytes(),
                {p.name:p.read_bytes() for p in scratch.iterdir()} if scratch.exists() else {})
    result=matrix(observe)
    need(len(calls)==len(set(calls))==22 and authenticate(trainer,ROOT,builder.TARGET)==(manifest,meta)
         and git('rev-parse','HEAD').decode().strip()==head
         and all((ROOT/n).read_bytes()==raw for n,raw in names.items()),
         'full52 complete actual exits and committed source stability')
    (output/'result.json').write_bytes(encode({'status':'verified-native-full52-uniform-suit-orbit-T32',
        'source_head':head,'source_files':len(names),'native_calls':len(calls),**result}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trainer',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    run(a.trainer,a.output)
