"""Strict source-frozen execution of the synthetic cold durable batch controls."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_cold_durable_batch as builder
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from tests.role_cold_durable_batch_reference import verify
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def run(trainer,output):
    trainer=Path(trainer).resolve();output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'cold durable fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_cold_durable_batch.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),
         'cold durable committed source closure')
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2]
          for s in git('ls-tree','-r',head).decode().splitlines()}
    manifest,meta=authenticate(trainer,ROOT,builder.TARGET)
    output.mkdir()
    for name,raw in names.items():
        p=output/'source'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(raw) for n,raw in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    (output/'native-build.json').write_bytes(manifest)
    scratch=output/'storage'
    argv=[str(trainer),str(scratch)]
    (output/'invocation.json').write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
        'build_manifest_sha256':sha(manifest),'executable_sha256':meta['executable_sha256'],
        'stdin_bytes':0,'automatic_retries':0}))
    child=output/'probe'
    receipt=run_bounded_child(argv,b'',child,stdout_limit=8192,stderr_limit=8192,timeout=120)
    need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])
         ==('exited',True,0,[]),'cold durable actual successful native exit')
    need(scratch.is_dir() and all(p.is_file() for p in scratch.iterdir()),
         'cold durable exact scratch files')
    files={p.name:p.read_bytes() for p in scratch.iterdir()}
    result=verify((child/'stdout.bin').read_bytes(),(child/'stderr.bin').read_bytes(),files)
    need(authenticate(trainer,ROOT,builder.TARGET)==(manifest,meta) and
         git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==raw for n,raw in names.items()),
         'cold durable complete actual native exit and source stability')
    (output/'result.json').write_bytes(encode({'source_head':head,'source_files':len(names),'native_calls':1,**result}))
    print('source_head',head)
    print('source_files',len(names))
    print('report_sha256',sha((output/'result.json').read_bytes()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trainer',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args();run(a.trainer,a.output)
