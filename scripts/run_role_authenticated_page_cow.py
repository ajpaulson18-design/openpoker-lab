"""Run source-frozen native immutable COW staging and refusal matrix."""
import argparse
from pathlib import Path
import sys
import re

from scripts import build_role_authenticated_page_cow as builder
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from tests.role_authenticated_page_cow_reference import matrix,OUTPUT_CAP,inventory
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

NAME=re.compile(r'(?:pages/[0-9a-f]{64}\.bin|generation(?:3[2-9]|4[0-8])\.bin|segment(?:3[3-9]|4[0-8])\.bin|rows32\.bin|sentinel\.bin)')
MAX_FILES=1024
MAX_BYTES=4<<20


def validate(items):
    need(len(items)<=MAX_FILES and sum(map(len,items.values()))<=MAX_BYTES,
         'page COW bounded artifact inventory')
    for name,raw in items.items():
        need(NAME.fullmatch(name) and len(raw)<=MAX_BYTES,
             'page COW restricted artifact path/extent')


def storage(directory):
    if not directory.exists():
        need(not directory.is_symlink(),'page COW missing directory is not a symlink')
        return None
    need(directory.is_dir() and not directory.is_symlink(),'page COW exact regular directory')
    result={};total=0
    for base in directory.iterdir():
        if base.name=='pages':
            need(base.is_dir() and not base.is_symlink(),'page COW regular page directory')
            members=base.iterdir()
        else:members=(base,)
        for path in members:
            name=path.relative_to(directory).as_posix()
            need(NAME.fullmatch(name) and path.is_file() and not path.is_symlink(),
                 'page COW exact regular artifact')
            size=path.stat().st_size
            need(len(result)<MAX_FILES and total+size<=MAX_BYTES,'page COW bounded artifact scan')
            data=path.read_bytes()
            need(len(data)==size,'page COW exact artifact extent')
            result[name]=data;total+=size
    validate(result)
    return result


def preserve(directory,items):
    if items is None:
        need(not directory.exists() and not directory.is_symlink(),'page COW exact absent artifact directory')
        return
    validate(items)
    directory.mkdir(exist_ok=False)
    for name,raw in items.items():
        path=directory/name
        path.parent.mkdir(exist_ok=True)
        with path.open('xb') as f:f.write(raw)


def run(trainer,output):
    trainer=Path(trainer).resolve();output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'page COW fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_authenticated_page_cow.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),
         'page COW committed exact source closure')
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    need(set(names)<=set(tree),'page COW committed source membership')
    manifest,meta=authenticate(trainer,ROOT,builder.TARGET)
    output.mkdir(exist_ok=False)
    for name,raw in names.items():
        dest=output/'source'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(raw) for n,raw in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    (output/'native-build.json').write_bytes(manifest)
    calls=[];retained={}

    def observe(label,given,prior,initial,status):
        need(all(storage(output/path)==files for path,files in retained.items()),'page COW all prior observed results immutable')
        bundle=output/(label+'-storage');bundle.mkdir()
        source=bundle/'prior';stage=bundle/'staging'
        preserve(source,prior);preserve(stage,initial)
        need(storage(source)==prior and storage(stage)==initial,'page COW exact copied before storage '+label)
        preserve(output/(label+'-prior-before'),prior)
        preserve(output/(label+'-stage-before'),initial)
        query=output/(label+'-request.bin')
        with query.open('xb') as f:f.write(given)
        argv=[str(trainer),str(query),str(source),str(stage)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),
            'source_head':head,'build_manifest_sha256':sha(manifest),'executable_sha256':meta['executable_sha256'],
            'stdin_bytes':0,'automatic_retries':0,'request_sha256':sha(given),
            'initial_prior':inventory(prior),'initial_stage':inventory(initial)}))
        child=output/label
        receipt=run_bounded_child(argv,b'',child,stdout_limit=OUTPUT_CAP,stderr_limit=8192,timeout=120)
        after_prior=storage(source);after_stage=storage(stage)
        preserve(output/(label+'-prior-after'),after_prior)
        preserve(output/(label+'-stage-after'),after_stage)
        (output/(label+'-storage-result.json')).write_bytes(encode({
            'final_prior':inventory(after_prior),'final_stage':inventory(after_stage),
            'stage_directory_present':stage.is_dir(),'prior_directory_present':source.is_dir()}))
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
             ('exited',True,status,[]),'page COW exact actual terminal exit '+label)
        retained[source.relative_to(output).as_posix()]=after_prior
        retained[stage.relative_to(output).as_posix()]=after_stage
        calls.append(label);print(label,flush=True)
        return (child/'stdout.bin').read_bytes(),(child/'stderr.bin').read_bytes(),after_prior,after_stage,receipt['returncode']

    result=matrix(observe)
    need(len(calls)==len(set(calls))==17 and len(retained)==34 and
         all(storage(output/path)==files for path,files in retained.items()) and
         authenticate(trainer,ROOT,builder.TARGET)==(manifest,meta) and git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==raw for n,raw in names.items()),'page COW complete immutable exact process and source evidence')
    (output/'result.json').write_bytes(encode({'source_head':head,'source_files':len(names),**result}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trainer',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.trainer,a.output)
