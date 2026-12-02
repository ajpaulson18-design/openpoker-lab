"""Source-frozen actual bounded T32 native training and independent refusal matrix."""
import argparse
import json
from pathlib import Path
import sys

from scripts import build_role_proof9_budget32 as builder
from scripts.replay_role_proof9_budget32_forecast import PACKET,PIN
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from tests.role_proof9_budget32_reference import forecast
from tests.role_proof9_budget32_wire_reference import request,verify,refusal,CONTROL_QUOTAS,CONTROL_ERRORS,frontdoor
from tests.role_proof9_cold_rows_reference import historical_inputs
from tests.role_proof9_quality_reference import SEEDS
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

def parents():
    raw=(PACKET/'budget32-forecast-normal.stdout').read_bytes()
    need(sha(raw)==PIN and raw==(PACKET/'budget32-forecast-optimized.stdout').read_bytes(),
         'budget32 exact retained prospective forecast')
    proposal=json.loads(raw)
    need(proposal['proposal']==forecast() and proposal['native_T32_admitted'] is False,
         'budget32 exact prospective scope and unchanged caps')
    saved,_,pins=historical_inputs()
    rows=[]
    for i in range(3):
        p=f'attempt2/{i}/normal';paired=p.replace('/normal','/optimized')
        raw_report=saved[p+'/result.json'];policy=saved[p+'/policy-32.json']
        need(raw_report==saved[paired+'/result.json'] and policy==saved[paired+'/policy-32.json'],
             'budget32 exact paired independent T32 benchmark')
        rows.append((json.loads(raw_report),policy,proposal['observed_independent_trajectories'][i]))
    return rows,(PIN,pins)

def verify_seed(i,raw,physical,spool,prior):
    result,canonical=verify(raw,physical,spool,SEEDS[i],*prior[i])
    result['seed_index']=i
    return result,canonical

def run(executable,output):
    executable,output=Path(executable).resolve(),Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'budget32 fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_proof9_budget32_matrix.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'budget32 complete committed source')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    built=authenticate(executable,ROOT,builder.TARGET)
    prior,pins=parents()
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
             'budget32 actual native exit '+label)
        raw,err=((output/label/n).read_bytes() for n in ('stdout.bin','stderr.bin'))
        need(bool(raw)==(code==0) and (not err if code==0 else reason.encode() in err),
             'budget32 native stdout or diagnostic '+label)
        files={p.name:p.read_bytes() for p in scratch.iterdir()} if scratch.exists() else {}
        return raw,err,files

    results=[];refusals=[]
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}'
        raw,err,files=execute(label,request(seed))
        need(set(files)=={'rows.bin','wire.bin'},'budget32 exact bounded private files')
        result,canonical=verify_seed(i,raw,files['rows.bin'],files['wire.bin'],prior)
        results.append(result);(output/label/'canonical-state.bin').write_bytes(canonical)
        (output/label/'result.json').write_bytes(encode(result))
        print(encode(result).decode(),end='',flush=True)
    for label in CONTROL_QUOTAS:
        raw,err,files=execute(label,request(SEEDS[1]),CONTROL_ERRORS[label],'--'+label)
        need(set(files)=={'rows.bin','wire.bin'},'budget32 rejected private spool and log preserved')
        result=refusal(raw,err,files['rows.bin'],files['wire.bin'],label,SEEDS[1])
        refusals.append(result);(output/label/'result.json').write_bytes(encode(result))
        print(encode(result).decode(),end='',flush=True)
    for label,query,reason in frontdoor():
        raw,err,files=execute(label,query,reason)
        need(files==({'sentinel.bin':b'preserved existing scratch'} if label=='existing-scratch' else {}) and
             (label=='existing-scratch' or not (output/(label+'-storage')).exists()),
             'budget32 refused request before scratch mutation')
        refusals.append({'label':label,'diagnostic':reason,'native_stdout_bytes':0})
    need(len(results)==3 and len(refusals)==11 and all(r['quality_gate'] is False for r in results) and
         authenticate(executable,ROOT,builder.TARGET)==built and parents()[1]==pins and
         git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==b for n,b in names.items()),
         'budget32 exact committed source, earlier evidence and all process exits')
    report={'status':'verified-native-budget32-training-completed','source_head':head,'source_files':len(names),
            'forecast':forecast(),'results':results,'refusals':refusals,
            'native_calls':14,'complete_unique_training_epochs':96,'native_T32_admitted':True,
            'quality_gate':False,'full_nlhe_quality_claim':False}
    (output/'result.json').write_bytes(encode(report))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('executable',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.executable,a.output)
