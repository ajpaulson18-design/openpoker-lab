"""Execute the source-frozen read-only authenticated page-index matrix."""
import argparse
from pathlib import Path
import sys
import re

from scripts import build_role_authenticated_page_reader as builder
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from tests.role_authenticated_page_reader_reference import matrix,OUTPUT_CAP
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


MAX_FILES=1024
MAX_BYTES=4<<20
NAME=re.compile(r"(?:pages/[0-9a-f]{64}\.bin|generation(?:3[2-9]|4[0-8])\.bin|rows(?:32|48)\.bin|lookup-plan\.json)")


def check_files(files):
    need(len(files)<=MAX_FILES and sum(map(len,files.values()))<=MAX_BYTES,
         'authenticated page reader bounded complete storage')
    for name,raw in files.items():
        need(NAME.fullmatch(name) and len(raw)<=8<<20,
             'authenticated page reader legal bounded storage member')


def storage(directory):
    need(directory.is_dir() and not directory.is_symlink(),
         'authenticated page reader nonsymlink storage directory')
    result={}
    total=0
    for base in directory.iterdir():
        if base.name=='pages':
            need(base.is_dir() and not base.is_symlink(),
                 'authenticated page reader nonsymlink page directory')
            members=base.iterdir()
        else:
            members=(base,)
        for path in members:
            name=path.relative_to(directory).as_posix()
            need(NAME.fullmatch(name) and path.is_file() and not path.is_symlink(),
                 'authenticated page reader exact regular storage member')
            size=path.stat().st_size
            need(size<=8<<20 and len(result)<MAX_FILES and total+size<=MAX_BYTES,
                 'authenticated page reader storage inventory and size before read')
            raw=path.read_bytes()
            need(len(raw)==size,'authenticated page reader stable raw size')
            result[name]=raw
            total+=size
    check_files(result)
    return result


def preserve(directory,files):
    check_files(files)
    directory.mkdir(exist_ok=False)
    for name,raw in files.items():
        path=directory/name
        path.parent.mkdir(exist_ok=True)
        with path.open('xb') as f:
            f.write(raw)


def run(trainer,output):
    trainer=Path(trainer).resolve();output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'authenticated page reader fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_authenticated_page_reader.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),
         'authenticated page reader committed source closure')
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2]
          for s in git('ls-tree','-r',head).decode().splitlines()}
    need(set(names)<=set(tree),'authenticated page reader exact source membership')
    manifest,meta=authenticate(trainer,ROOT,builder.TARGET)
    output.mkdir(exist_ok=False)
    for name,raw in names.items():
        path=output/'source'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(raw) for n,raw in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    (output/'native-build.json').write_bytes(manifest)
    calls=[];retained={}
    def observe(label,given,before,status):
        need(all(storage(output/name)==files for name,files in retained.items()),
             'sequential all prior actual results unchanged')
        scratch=output/(label+'-storage')
        preserve(scratch,before)
        need(storage(scratch)==before,'sequential exact generation copied before '+label)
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
             ==('exited',True,status,[]),'authenticated page reader exact observed exit '+label)
        retained[scratch.name]=after
        calls.append(label)
        print(label,flush=True)
        return (child/'stdout.bin').read_bytes(),(child/'stderr.bin').read_bytes(),after,receipt['returncode']
    result=matrix(observe)
    need(len(calls)==len(set(calls))==18 and len(retained)==18 and
         all(storage(output/name)==files for name,files in retained.items()) and
         authenticate(trainer,ROOT,builder.TARGET)==(manifest,meta) and
         git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==raw for n,raw in names.items()),
         'sequential complete exact process evidence and source stability')
    (output/'result.json').write_bytes(encode({'source_head':head,'source_files':len(names),**result}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trainer',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    run(a.trainer,a.output)
