"""Fresh independently bounded whole-game scalar phases over exact native proof11 saved policies."""
import argparse
import json
from pathlib import Path
import sys

from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from scripts.run_role_proof9_scheduled_matrix import retained
from scripts import replay_role_proof11_sampled_reference as earlier
from tests.role_proof11_quality_phase_reference import KINDS,PHASES,combine,POLICY_CAP
from tests.role_proof11_sampled_reference import resource_forecast
from tests.virtual_frozen_run_control import run_bounded_child

LAUNCH="import runpy,sys;sys.path.insert(0,sys.argv.pop(1));runpy.run_module(sys.argv.pop(1),run_name='__main__')"
MODULE='scripts.evaluate_role_proof11_quality_phase'

def parent_policies(normal,optimized):
    normal,optimized=Path(normal),Path(optimized)
    raw=(normal/'result.json').read_bytes()
    need(raw==(optimized/'result.json').read_bytes(),'proof11 exact paired accepted native parent reports')
    report=json.loads(raw)
    need(report['native_T32_admitted'] is True and report['quality_evaluated'] is False and
         report['complete_unique_training_epochs']==96 and report['native_calls']==14 and len(report['results'])==3,
         'proof11 accepted native parent, not a quality claim')
    saved,pin=retained(earlier,earlier.VERSION,'package_role_proof11_reference1.py.txt')
    policies=[]
    for i,result in enumerate(report['results']):
        p=(normal/f'seed{i}/policy.json').read_bytes()
        need(0<len(p)<=POLICY_CAP and p==(optimized/f'seed{i}/policy.json').read_bytes()==
             saved[f'normal/policy-{i}.json']==saved[f'optimized/policy-{i}.json'] and
             sha(p)==result['policy_sha256'],'proof11 exact native-derived and independent reference policy bytes')
        policies.append(p)
    return raw,policies,pin

def run(normal,optimized,output):
    normal,optimized,output=map(lambda x:Path(x).resolve(),(normal,optimized,output))
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'proof11 fresh sibling quality evidence')
    names=closure(('scripts/run_role_proof11_quality_matrix.py','scripts/evaluate_role_proof11_quality_phase.py'))
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'proof11 committed quality source')
    head=git('rev-parse','HEAD').decode().strip()
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    native,policies,pin=parent_policies(normal,optimized)
    output.mkdir()
    for n,b in names.items():
        path=output/'source'/n;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in names.items()},'committed_blobs':{n:tree[n] for n in names.items()}}))
    (output/'native-parent-result.json').write_bytes(native)
    results=[]
    for i,policy in enumerate(policies):
        query=output/f'policy-{i}.json';query.write_bytes(policy)
        quality={}
        for kind in KINDS:
            scalars={}
            for phase in PHASES:
                paired=[]
                for mode in ('normal','optimized'):
                    label=f'seed{i}-{kind}-{phase}-{mode}'
                    flags=['-I','-S','-B']+(['-O'] if mode=='optimized' else [])
                    argv=[sys.executable,*flags,'-c',LAUNCH,str(ROOT),MODULE,str(query),kind,phase]
                    (output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,'cwd':str(ROOT),
                        'source_head':head,'python_optimized':int(mode=='optimized'),'policy_sha256':sha(policy),
                        'stdin_bytes':0,'automatic_retries':0,'native_parent_sha256':sha(native)}))
                    rc=run_bounded_child(argv,b'',output/label,stdout_limit=16384,timeout=120)
                    need((rc['status'],rc['actual_exit_observed'],rc['returncode'],rc['failures'])==('exited',True,0,[]) and
                         not (output/label/'stderr.bin').read_bytes(),'proof11 actual independent bounded quality scalar exit '+label)
                    raw=(output/label/'stdout.bin').read_bytes();paired.append(raw)
                need(paired[0]==paired[1] and query.read_bytes()==policy,'proof11 normal/optimized identical exact scalar and input')
                scalars[phase]=json.loads(paired[0])
                print(encode({'seed_index':i,'kind':kind,'phase':phase,'receipt':scalars[phase]['receipt']}).decode(),end='',flush=True)
            quality[kind]=combine(policy,kind,scalars)
        results.append({'seed_index':i,'policy_sha256':sha(policy),'quality':quality,
                        'quality_gate':quality['average']['passed_target']})
        (output/f'seed{i}-quality.json').write_bytes(encode(results[-1]))
    need(parent_policies(normal,optimized)==(native,policies,pin) and git('rev-parse','HEAD').decode().strip()==head and
         all((ROOT/n).read_bytes()==b for n,b in names.items()),'proof11 complete unchanged native inputs and quality source')
    report={'status':'verified-proof11-native-saved-policy-quality-completed','source_head':head,'source_files':len(names),
            'native_parent_sha256':sha(native),'phase_reservation':resource_forecast()['quality_per_scalar_phase'],
            'independent_scalar_phases':18,'actual_python_phase_exits':36,'native_calls':0,
            'quality_evaluated':True,'results':results,'quality_gate':all(x['quality_gate'] for x in results),
            'full_nlhe_quality_claim':False,'exhaustive_eleven_card_admitted':False}
    (output/'result.json').write_bytes(encode(report))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('normal',type=Path);p.add_argument('optimized',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.normal,a.optimized,a.output)
