"""Run the exact bounded cold-training matrix with observed process exits and retained raw files."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_proof9_cold_training as builder,replay_role_proof9_direct_stage as direct
from scripts import replay_role_proof9_quality as reference
from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from scripts.replay_joint_two_epoch_packet import decode
from scripts.run_role_proof9_direct_stage_matrix import parents as prior_parents
from scripts.run_role_proof9_scheduled_matrix import retained
from tests.role_proof9_cold_training_reference import forecast,request,verify
from tests.role_proof9_quality_reference import SEEDS
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

def parents():
    return (retained(direct,direct.VERSION,'package_role_proof9_direct_stage1.py.txt'),*prior_parents())

def verify_seed(i,wire,physical,data):
    (direct_files,_),(leased,_),(scheduled,_),(older,_),(saved,_)=data
    label=f'seed{i}';prefix=f'attempt2/{i}/normal'
    ref=saved[prefix+'/result.json'];policy=saved[prefix+'/policy-5.json']
    need(sha(ref)==reference.REPORTS[i] and ref==saved[prefix.replace('/normal','/optimized')+'/result.json'] and
         policy==saved[prefix.replace('/normal','/optimized')+'/policy-5.json'],
         'cold training exact prior independent reference')
    previous=[]
    for files in (direct_files,leased,scheduled,older):
        a=files['normal/'+label+'/stdout.bin']
        need(a==files['optimized/'+label+'/stdout.bin'],'cold training exact retained historical native wire')
        previous.append(a)
    result,canonical=verify(wire,physical,SEEDS[i],*previous,decode(ref),policy)
    result['seed_index']=i
    return result,canonical

def controls():
    reason='cold proof9 bounded lifetime and start'
    return (
        ('wrong-profile',request(SEEDS[0],profile=0),reason),
        ('wrong-count',request(SEEDS[0],count=32),reason),
        ('wrong-start',request(SEEDS[0],start=1),reason),
        ('unknown-seed',request(bytes([1])*32),'cold proof9 fixed study seed'),
        ('trailing',request(SEEDS[0])+b'\0','role input trailing bytes'),
        ('wrong-magic',b'OPLR9I04'+request(SEEDS[0])[8:],'role input version magic'),
        ('existing-scratch',request(SEEDS[0]),'cold proof9 fresh scratch directory'),
    )

def run(executable,output):
    executable,output=Path(executable).resolve(),Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'cold training fresh sibling evidence')
    builder.register()
    names=closure(('scripts/run_role_proof9_cold_training_matrix.py',))
    names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'cold training exact committed source')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    built=authenticate(executable,ROOT,builder.TARGET)
    output.mkdir()
    for n,b in names.items():
        path=output/'source'/n;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in names.items()},
        'committed_blobs':{n:tree[n] for n in names}}))
    (output/'native-build-manifest.json').write_bytes(built[0])
    data=parents();actions=[]
    def execute(label,given,reason=None):
        query=output/(label+'-request.bin');query.write_bytes(given)
        scratch=output/(label+'-storage')
        if label=='existing-scratch':
            scratch.mkdir();(scratch/'sentinel.bin').write_bytes(b'preserved existing scratch')
        argv=[str(executable),str(query),str(scratch)]
        (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),'source_head':head,
            'build_manifest_sha256':sha(built[0]),'executable_sha256':built[1]['executable_sha256'],
            'stdin_bytes':0,'automatic_retries':0,'request_sha256':sha(given)}))
        receipt=run_bounded_child(argv,b'',output/label,stdout_limit=forecast()[3],timeout=120)
        raw=(output/label/'stdout.bin').read_bytes();err=(output/label/'stderr.bin').read_bytes()
        code=0 if reason is None else 2
        need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
             ('exited',True,code,[]) and (bool(raw),bool(err))==(code==0,code==2) and
             (reason is None or reason.encode() in err),'cold training exact native exit and refusal '+label)
        physical=b''
        if reason is None:
            need({p.name for p in scratch.iterdir()}=={'rows.bin'},'cold training one owned backing file')
            physical=(scratch/'rows.bin').read_bytes()
        elif label=='existing-scratch':
            need({p.name for p in scratch.iterdir()}=={'sentinel.bin'} and
                 (scratch/'sentinel.bin').read_bytes()==b'preserved existing scratch','cold training preserved supplied scratch')
        else:need(not scratch.exists(),'cold training admission refusal before scratch creation')
        actions.append({'label':label,'expected_exit':code,'diagnostic':reason})
        return raw,physical

    results=[]
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}'
        result,canonical=verify_seed(i,*execute(label,request(seed)),data)
        (output/label/'canonical-state.bin').write_bytes(canonical)
        (output/label/'result.json').write_bytes(encode(result));results.append(result)
        print(encode(result).decode(),end='',flush=True)
    for label,given,diagnostic in controls():execute(label,given,diagnostic)
    need(len(results)==3 and len(actions)==10 and all(x['quality_gate'] is False for x in results) and
         authenticate(executable,ROOT,builder.TARGET)==built and git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==b for n,b in names.items()) and tuple(x[1] for x in parents())==tuple(x[1] for x in data),
         'cold training complete source and unchanged historical evidence')
    report={'status':'verified-native-proof9-cold-training-five-worlds','source_head':head,'source_files':len(names),
            'forecast':forecast(),'results':results,'actions':actions,'native_calls':len(actions),
            'complete_training_epochs':15,'quality_gate':False,'thirty_two_epoch_training_admitted':False}
    (output/'result.json').write_bytes(encode(report))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('executable',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.executable,a.output)
