"""Frozen expanded eleven-card T56 and independent quota/domain controls."""
import argparse
import json
from pathlib import Path
import sys

from scripts import build_role_proof11_t56 as builder
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from tests.role_proof11_expanded_sampled_reference import Fixture, trajectory
from tests.role_proof11_t56_wire_reference import expected_training, EPOCHS
from tests.role_proof11_sampled_reference import DECK, SEEDS
from tests.role_private_support_geometry_reference import check
from tests.role_proof11_t56_wire_reference import forecast,request,verify_training,refusal,CONTROL_QUOTAS,CONTROL_ERRORS,frontdoor
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

def parents():
    fixture = Fixture()
    census = check(DECK, fixture.game.ranges, fixture.game.source)
    need(census['joint_worlds'] == 2940 and census['normalizer'] == 82 and
         census['full_information_rows'] == 850866 and census['full_action_slots'] == 1997617,
         'expanded exact independent physical census')
    data = [expected_training(seed, fixture, trajectory(seed, fixture)[0]) for seed in SEEDS]
    need(all(item[0]['first_quota_excess'] is None for item in data),
         'expanded prospective sampled training quotas')
    pins = tuple((item['policy_sha256'], item['append_sha256']) for item, _ in data)
    return fixture, data, pins, census

def verify_seed(i,raw,physical,spool,fixture,prior):
    result,canonical,policy=verify_training(raw,physical,spool,SEEDS[i],*prior[i],fixture)
    result['seed_index']=i
    return result,canonical,policy

def run(executable,output):
    executable,output=Path(executable).resolve(),Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'expanded proof11 fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_proof11_t56_matrix.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'expanded proof11 complete committed source')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    built=authenticate(executable,ROOT,builder.TARGET)
    fixture,prior,pins,census=parents()
    output.mkdir()
    for n,b in names.items():
        path=output/'source'/n;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in names.items()},'committed_blobs':{n:tree[n] for n in names}}))
    (output/'native-build-manifest.json').write_bytes(built[0])

    def execute(label,given,reason=None,flag=None):
        query=output/(label+'-request.bin');query.write_bytes(given)
        scratch=output/(label+'-storage')
        if label=='existing-scratch':
            scratch.mkdir();(scratch/'sentinel.bin').write_bytes(b'preserved existing scratch')
        argv=[str(executable),*([flag] if flag else []),str(query),str(scratch)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
            'build_manifest_sha256':sha(built[0]),'executable_sha256':built[1]['executable_sha256'],
            'stdin_bytes':0,'automatic_retries':0,'request_sha256':sha(given)}))
        rc=run_bounded_child(argv,b'',output/label,stdout_limit=forecast()['output_disk_bytes'],timeout=120)
        code=0 if reason is None else 2
        need((rc['status'],rc['actual_exit_observed'],rc['returncode'],rc['failures'])==('exited',True,code,[]),
             'expanded proof11 actual native exit '+label)
        raw,err=((output/label/n).read_bytes() for n in ('stdout.bin','stderr.bin'))
        need(bool(raw)==(code==0) and (not err if code==0 else reason.encode() in err),
             'expanded proof11 actual native output or diagnostic '+label)
        files={p.name:p.read_bytes() for p in scratch.iterdir()} if scratch.exists() else {}
        return raw,err,files

    results=[];refusals=[]
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}';raw,err,files=execute(label,request(seed))
        need(set(files)=={'rows.bin','wire.bin'},'expanded proof11 exact native numerical and spool files')
        result,canonical,policy=verify_seed(i,raw,files['rows.bin'],files['wire.bin'],fixture,prior)
        results.append(result);(output/label/'canonical-state.bin').write_bytes(canonical)
        (output/label/'policy.json').write_bytes(policy)
        (output/label/'result.json').write_bytes(encode(result));print(encode(result).decode(),end='',flush=True)
    for label in CONTROL_QUOTAS:
        raw,err,files=execute(label,request(SEEDS[1]),CONTROL_ERRORS[label],'--'+label)
        need(set(files)=={'rows.bin','wire.bin'},'expanded proof11 private failed-quota bytes')
        result=refusal(raw,err,files['rows.bin'],files['wire.bin'],label,SEEDS[1],fixture)
        refusals.append(result);(output/label/'result.json').write_bytes(encode(result))
        print(encode(result).decode(),end='',flush=True)
    for label,given,reason in frontdoor():
        raw,err,files=execute(label,given,reason)
        need(files==({'sentinel.bin':b'preserved existing scratch'} if label=='existing-scratch' else {}) and
             (label=='existing-scratch' or not (output/(label+'-storage')).exists()),
             'expanded proof11 domain/request guard before scratch mutation')
        refusals.append({'label':label,'diagnostic':reason,'native_stdout_bytes':0})
    need(len(results)==3 and len(refusals)==11 and all(r['quality_evaluated'] is False for r in results) and
         authenticate(executable,ROOT,builder.TARGET)==built and parents()[2]==pins and
         git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==b for n,b in names.items()),
         'expanded proof11 complete immutable source, parent and independent actual exits')
    report={'status':'verified-native-proof11-expanded-t56-training-completed','source_head':head,'source_files':len(names),
            'physical_census':census,'forecast':forecast(),'results':results,'refusals':refusals,
            'native_calls':14,'complete_unique_training_epochs':3*EPOCHS,'native_T56_admitted':True,'range':'expanded','wire_domain':4,
            'quality_evaluated':False,'quality_gate':None,'exhaustive_eleven_card_admitted':False,
            'full_nlhe_quality_claim':False}
    (output/'result.json').write_bytes(encode(report))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('executable',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.executable,a.output)
