"""Run a frozen native cold continuation and exact independent refusal controls."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_cold_durable_process as builder
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from tests.role_cold_durable_process_reference import cases, report, verify
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child


def storage(directory):
    if not directory.exists():
        return {}
    need(directory.is_dir() and not directory.is_symlink(),'native cold process storage directory')
    files={}
    for p in directory.iterdir():
        need(p.name in ('rows.bin','manifest32.bin','manifest48.bin') and
             p.is_file() and not p.is_symlink() and p.stat().st_size<=8<<20,
             'native cold process bounded exact storage member')
        files[p.name]=p.read_bytes()
    return files


def preserve(directory,files):
    directory.mkdir(exist_ok=False)
    for name,raw in files.items():
        with (directory/name).open('xb') as f:
            f.write(raw)


def run(trainer,output):
    trainer=Path(trainer).resolve();output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'cold process fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_cold_durable_process.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),
         'cold process committed source closure')
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2]
          for s in git('ls-tree','-r',head).decode().splitlines()}
    need(set(names)<=set(tree),'cold process exact source membership')
    manifest,meta=authenticate(trainer,ROOT,builder.TARGET)
    output.mkdir()
    preserve_sources=output/'source'
    for name,raw in names.items():
        p=preserve_sources/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(raw) for n,raw in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    (output/'native-build.json').write_bytes(manifest)
    shared=output/'storage'
    observations=[]
    for spec in cases():
        name=spec['name']
        scratch=shared if spec['shared_backing'] else output/(name+'-storage')
        if not spec['shared_backing']:
            # Verify the original native predecessor again before each isolated fault.
            need(storage(shared)==cases()[0]['after'],'native predecessor intact before isolated control')
            preserve(scratch,spec['before'])
        before=storage(scratch)
        need(before==spec['before'],'native exact predecessor before '+name)
        preserve(output/(name+'-before'),before)
        argv=[str(trainer),spec['mode'],str(scratch)]
        if spec['trusted_digest'] is not None:
            argv.append(spec['trusted_digest'])
        (output/(name+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),
            'source_head':head,'build_manifest_sha256':sha(manifest),
            'executable_sha256':meta['executable_sha256'],'stdin_bytes':0,'automatic_retries':0}))
        child=output/name
        receipt=run_bounded_child(argv,b'',child,stdout_limit=8192,stderr_limit=8192,timeout=120)
        after=storage(scratch)
        preserve(output/(name+'-after'),after)
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])
             ==('exited',True,spec['exit'],[]),'cold process observed native exit '+name)
        observations.append(verify(name,(child/'stdout.bin').read_bytes(),(child/'stderr.bin').read_bytes(),
                                   before,after,receipt['returncode']))
    need(storage(shared)==cases()[-1]['after'],'cold process exact final shared backing')
    result=report(observations)
    need(authenticate(trainer,ROOT,builder.TARGET)==(manifest,meta) and
         git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==raw for n,raw in names.items()),
         'cold process actual native exits and source stability')
    (output/'result.json').write_bytes(encode({'source_head':head,'source_files':len(names),**result}))
    print('source_head',head)
    print('source_files',len(names))
    print('report_sha256',sha((output/'result.json').read_bytes()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trainer',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args();run(a.trainer,a.output)
