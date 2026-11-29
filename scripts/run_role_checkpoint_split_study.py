"""Source-frozen four-epoch reference comparison from retained native images."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from scripts.run_opponent_action_study import ROOT, closure, git, need


def enc(value):
    return (json.dumps(value,indent=2)+'\n').encode()


def compute(output):
    output=Path(output).resolve()
    need(output.parent.parent==ROOT.parent.resolve() and not output.exists(),'split proof fresh result directory')
    output.mkdir()
    from scripts import joint_evidence_archive as archive, replay_joint_two_epoch_packet as helper
    from scripts import replay_role_checkpoint_image as validated, replay_role_seeded_checkpoint as original
    from scripts.run_role_seeded_checkpoint_matrix import cases
    from tests.role_checkpoint_image_reference import extract
    from tests.role_checkpoint_split_reference import MAX_START, compare

    def load():
        seeded=archive.load(original.PACKET,helper,pin=original.PIN,version='role-seeded-checkpoint',
                           labels=('observations','builds','objects'),packager='package_role_seeded_checkpoint1.py.txt')
        checked=archive.load(validated.PACKET,helper,pin=validated.PIN,version='role-checkpoint-image',
                            labels=('observations','builds','objects'),packager='package_role_checkpoint_image1.py.txt')
        return seeded,checked
    seeded,checked=load()
    old=seeded[1]['observations']; proof=checked[1]['observations']
    records=[]
    refused=[]
    for label,profile,seed,start in cases():
        at='normal/'+label
        wire=old[at+'/seeded/stdout.bin']
        image=extract(wire)
        claim=helper.decode(proof[at+'/result.json'])
        need(image==proof[at+'/validated-image.bin'] and claim['parent_pin']==list(original.PIN) and
             claim['parent_sha256']==sha256(wire).hexdigest(),'split proof authenticated prior native and checked image linkage')
        if start>MAX_START:
            try: compare(profile,seed,start,image)
            except ValueError as error:
                need(str(error)=='split reference four-epoch start domain','split proof exact early epoch bound')
                refused.append(label)
            else: raise ValueError('split proof unsupported absolute start accepted')
            continue
        result,policies=compare(profile,seed,start,image)
        raw=enc({'case':label,'profile':profile,'seed':seed.hex(),'start_epoch':start,'result':result,'continuation':policies})
        need(len(raw)<=1<<20,'split proof retained result ceiling')
        (output/(label+'.json')).write_bytes(raw)
        records.append({'case':label,'output_sha256':sha256(raw).hexdigest(),**result})
    end=load()
    need((end[0][2],end[1][2])==(seeded[2],checked[2]) and len(records)==10 and len(refused)==2,
         'split proof stable evidence and closed case inventory')
    summary={'status':'four-epoch-split-reference-passed','cases':records,'domain_refusals':refused,
             'coordinates':sum(x['continued_numeric_coordinates'] for x in records),'native_calls':0,'quality_gate':None}
    (output/'result.json').write_bytes(enc(summary))
    return {'status':summary['status'],'cases':len(records),'coordinates':summary['coordinates'],'domain_refusals':refused,
            'result_sha256':sha256(enc(summary)).hexdigest()}


def study(output):
    output=Path(output).resolve()
    need(output.parent==ROOT.parent.resolve() and not output.exists() and Path.cwd().resolve()==ROOT,
         'split proof fresh external study')
    names=closure(('scripts/run_role_checkpoint_split_study.py','tests/role_checkpoint_split_reference.py',
                   'tests/virtual_frozen_run_control.py'))
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'split proof complete committed sources')
    head=git('rev-parse','HEAD').decode().strip()
    blobs={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    exe=Path(sys.executable).resolve()
    digest=lambda raw:sha256(raw).hexdigest()
    executable_sha=digest(exe.read_bytes())
    output.mkdir()
    for name,raw in names.items():
        path=output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    (output/'source-identity.json').write_bytes(enc({'head':head,'python_version':sys.version,
          'python_executable':str(exe),'python_executable_sha256':executable_sha,
          'committed_blobs':{n:blobs[n] for n in names},'raw_sha256':{n:digest(b) for n,b in names.items()}}))
    from tests.virtual_frozen_run_control import run_bounded_child
    bootstrap="import runpy,sys;sys.path.insert(0,sys.argv.pop(1));runpy.run_module(sys.argv.pop(1),run_name='__main__')"
    children=[]
    for mode,flag in (('normal',[]),('optimized',['-O'])):
        command=[sys.executable,'-I','-S','-B',*flag,'-c',bootstrap,str(ROOT),'scripts.run_role_checkpoint_split_study',
                 '--compute',str(output/(mode+'-results'))]
        (output/(mode+'-invocation.json')).write_bytes(enc({'argv':command,'cwd':str(ROOT),'source_head':head,
            'python_executable_sha256':executable_sha,'inherited_environment_captured':False}))
        receipt=run_bounded_child(command,b'',output/mode,stdout_limit=65536,timeout=300)
        children.append(receipt)
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
             ('exited',True,0,[]) and (output/mode/'stderr.bin').read_bytes()==b'','split proof actual child exit '+mode)
    first,second=output/'normal-results',output/'optimized-results'
    names_seen={p.name for p in first.iterdir()}
    need(names_seen=={p.name for p in second.iterdir()} and len(names_seen)==11 and
         all((first/n).read_bytes()==(second/n).read_bytes() for n in names_seen),'split proof identical complete paired saved outputs')
    need(git('rev-parse','HEAD').decode().strip()==head and digest(exe.read_bytes())==executable_sha and
         all((ROOT/n).read_bytes()==b for n,b in names.items()),'split proof final full source and executable drift')
    result={'status':'four-epoch-split-reference-study-passed','source_head':head,'source_files':len(names),
            'children':children,'original_python_children':2,'native_calls':0,
            'paired_outputs_sha256':{n:digest((first/n).read_bytes()) for n in sorted(names_seen)}}
    (output/'result.json').write_bytes(enc(result))
    return {k:result[k] for k in ('status','source_head','source_files','original_python_children','paired_outputs_sha256')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    options=p.add_mutually_exclusive_group(required=True)
    options.add_argument('--study',type=Path)
    options.add_argument('--compute',type=Path)
    a=p.parse_args()
    print(json.dumps(compute(a.compute) if a.compute else study(a.study),indent=2))
