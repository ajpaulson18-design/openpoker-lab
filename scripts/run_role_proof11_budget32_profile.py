"""Exact original proof11 parity and separately timed closed native walk/cold diagnostics."""
import argparse
import json
from pathlib import Path
import sys

from scripts import build_role_proof11_budget32_profile as builder,replay_role_proof11_native_quality as old
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from scripts.run_role_proof9_scheduled_matrix import retained
from scripts.run_role_proof11_budget32_matrix import parents,verify_seed
from tests.role_proof11_budget32_wire_reference import request
from tests.role_proof11_sampled_reference import SEEDS
from tests.role_proof11_budget32_profile_reference import MODES,TRIPLETS,WARMUPS,STDERR_CAP,receipt,parse,order,controls,summarize,reservation
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

def parent():
    old_files,pin=retained(old,old.VERSION,'package_role_proof11_native_quality1.py.txt')
    fixture,prior,parent_pins=parents()
    data=[]
    for i in range(3):
        label=f'normal/seed{i}'
        raw=old_files[label+'/stdout.bin'];physical=old_files[label+'-storage/rows.bin'];spool=old_files[label+'-storage/wire.bin']
        r,checkpoint,policy=verify_seed(i,raw,physical,spool,fixture,prior)
        need(json.loads(json.dumps(r))==json.loads(old_files[label+'/result.json']) and checkpoint==old_files[label+'/canonical-state.bin'] and
             policy==old_files[label+'/policy.json'],'proof11 T32 exact independently reconstructed timing parent')
        data.append((raw,physical,spool,receipt(raw)))
    return data,(pin,parent_pins)

def run(timed,profile,output):
    executables={'timed':Path(timed).resolve(),'profile':Path(profile).resolve()}
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),'T32 diagnostic new sibling evidence')
    builder.register();names=closure(('scripts/run_role_proof11_budget32_profile.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.sources('timed'),*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'T32 diagnostic complete committed source')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    built={m:authenticate(path,ROOT,builder.TARGETS[m]) for m,path in executables.items()}
    data,pins=parent();reserve=reservation();control_labels=controls(data[0][3])
    output.mkdir()
    for n,b in names.items():
        p=output/'source'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,'python_version':sys.version,
        'raw_sha256':{n:sha(b) for n,b in names.items()},'committed_blobs':{n:tree[n] for n in names}}))
    for m,built_info in built.items():(output/(m+'-native-build.json')).write_bytes(built_info[0])

    records=[]
    for i,seed in enumerate(SEEDS):
        query=request(seed);query_path=output/f'seed{i}-request.bin';query_path.write_bytes(query)
        raw,physical,spool,cold=data[i]
        for rep in range(TRIPLETS+WARMUPS):
            modes=order(i,rep);row={'seed_index':i,'rep':rep,'warmup':rep<WARMUPS,'order':list(modes)}
            for mode in modes:
                label=f's{i}-r{rep:02d}-{mode}'
                variant='timed' if mode=='direct' else 'profile'
                flag={'direct':'--timed','disabled':'--timed','walk':'--profile-walk','cold':'--profile-cold'}[mode]
                scratch=output/(label+'-storage');exe=executables[variant];b=built[variant]
                argv=[str(exe),flag,str(query_path),str(scratch)]
                (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
                    'build_manifest_sha256':sha(b[0]),'executable_sha256':b[1]['executable_sha256'],'stdin_bytes':0,
                    'automatic_retries':0,'request_sha256':sha(query),'mode':mode}))
                rc=run_bounded_child(argv,b'',output/label,stdout_limit=reserve['native']['output_disk_bytes'],stderr_limit=STDERR_CAP,timeout=120)
                need((rc['status'],rc['actual_exit_observed'],rc['returncode'],rc['failures'])==('exited',True,0,[]),
                     'proof11 actual bounded timed native exit '+label)
                body=(output/label/'stdout.bin').read_bytes();err=(output/label/'stderr.bin').read_bytes()
                need(body==raw and {p.name:p.read_bytes() for p in scratch.iterdir()}=={'rows.bin':physical,'wire.bin':spool},
                     'proof11 every timing invocation has exact original raw/physical parity '+label)
                row[mode]=parse(err,mode,cold)
            records.append(row);(output/f's{i}-r{rep:02d}.json').write_bytes(encode(row))
            print(encode({'seed_index':i,'rep':rep,'warmup':row['warmup'],'order':row['order'],
                          'walk_ns':{m:row[m]['walk_ns'] for m in MODES}}).decode(),end='',flush=True)
    need(parent()[1]==pins and all(authenticate(x,ROOT,builder.TARGETS[m])==built[m] for m,x in executables.items()) and
         git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==b for n,b in names.items()),
         'T32 exact immutable source, parent and original builds')
    report={'status':'verified-proof11-native-T32-diagnostic-study','source_head':head,'source_files':len(names),
            'reservation':reserve,'malformed_timing_controls':control_labels,'results':summarize(records),
            'native_calls':3*(TRIPLETS+WARMUPS)*len(MODES),'unique_training_trajectories':3,'unique_training_epochs':96,
            'numerical_parity':True,'new_native_quality_claim':False}
    (output/'result.json').write_bytes(encode(report))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('timed',type=Path);p.add_argument('profile',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.timed,a.profile,a.output)
