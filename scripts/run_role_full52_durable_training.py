"""Execute the source-frozen full52 durable training and refusal matrix."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_full52_durable_training as builder
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from tests.role_full52_durable_native_reference import OUTPUT_CAP, matrix
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


FILE_CAPS={'rows.bin':8<<20,'manifest32.bin':232+64*1600,'manifest48.bin':232+64*1600,
           'wire32.bin':OUTPUT_CAP,'wire48.bin':OUTPUT_CAP}


def storage(directory):
    if not directory.exists():
        need(not directory.is_symlink(),'durable native missing storage is not a symlink')
        return {}
    need(directory.is_dir() and not directory.is_symlink(),'durable native bounded storage directory')
    files={}
    for path in directory.iterdir():
        need(path.name in FILE_CAPS and path.is_file() and not path.is_symlink()
             and path.stat().st_size<=FILE_CAPS[path.name],'durable native bounded exact storage member')
        files[path.name]=path.read_bytes()
        need(len(files[path.name])<=FILE_CAPS[path.name],'durable native exact storage byte bound')
    return files


def preserve(directory,files):
    directory.mkdir(exist_ok=False)
    for name,raw in files.items():
        need(name in FILE_CAPS and len(raw)<=FILE_CAPS[name],'durable native exact retained file bound')
        with (directory/name).open('xb') as out:
            out.write(raw)


def run(trainer,output):
    trainer=Path(trainer).resolve();output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'durable native fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_full52_durable_training.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),
         'durable native committed source closure')
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2]
          for s in git('ls-tree','-r',head).decode().splitlines()}
    need(set(names)<=set(tree),'durable native exact source membership')
    manifest,meta=authenticate(trainer,ROOT,builder.TARGET)
    output.mkdir(exist_ok=False)
    for name,raw in names.items():
        path=output/'source'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(raw) for n,raw in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    (output/'native-build.json').write_bytes(manifest)
    calls=[]
    shared_final={}
    def observe(label,given,scratch_name,before,status):
        scratch=output/scratch_name
        if status==2:
            for name,files in shared_final.items():
                need(storage(output/name)==files,'durable native original generation intact before isolated control')
            preserve(scratch,before)
        elif not before:
            need(not scratch.exists() and not scratch.is_symlink(),'durable native fresh training storage')
        need(storage(scratch)==before,'durable native exact prior generation before '+label)
        preserve(output/(label+'-before'),before)
        query=output/(label+'-request.bin')
        with query.open('xb') as f:
            f.write(given)
        argv=[str(trainer),str(query),str(scratch)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),
            'source_head':head,'build_manifest_sha256':sha(manifest),
            'executable_sha256':meta['executable_sha256'],'stdin_bytes':0,'automatic_retries':0,
            'request_sha256':sha(given)}))
        child=output/label
        receipt=run_bounded_child(argv,b'',child,stdout_limit=OUTPUT_CAP,stderr_limit=8192,timeout=120)
        after=storage(scratch)
        preserve(output/(label+'-after'),after)
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])
             ==('exited',True,status,[]),'durable native observed actual exit '+label)
        if status==0:
            shared_final[scratch_name]=after
        calls.append(label)
        print(label,flush=True)
        return ((child/'stdout.bin').read_bytes(),(child/'stderr.bin').read_bytes(),after,receipt['returncode'])
    result=matrix(observe)
    need(len(calls)==len(set(calls))==13 and len(shared_final)==3
         and all(storage(output/name)==files for name,files in shared_final.items())
         and authenticate(trainer,ROOT,builder.TARGET)==(manifest,meta)
         and git('rev-parse','HEAD').decode().strip()==head
         and all((ROOT/n).read_bytes()==raw for n,raw in names.items()),
         'durable native complete actual process matrix and committed source stability')
    (output/'result.json').write_bytes(encode({'status':'verified-native-full52-uniform-orbit-durable-T32+16',
        'source_head':head,'source_files':len(names),'native_calls':len(calls),**result}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trainer',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    run(args.trainer,args.output)
