"""Source-frozen independent eleven-card sampled trajectory and resource study."""
import argparse
import json
from pathlib import Path
import sys

from scripts.run_opponent_action_study import ROOT,closure,git,need
from scripts.run_role_checkpoint_resume_matrix import encode,sha
from tests.role_proof11_sampled_reference import Fixture11,trajectory,resource_forecast,SEEDS,ROWS,SLOTS,RUNOUTS
from tests.role_proof9_budget32_reference import forecast

PRIOR=ROOT/'benchmarks/results/native-dyadic-eleven-native-forecast-v1/manifest.json'

def study(output):
    output=Path(output).resolve()
    need(Path.cwd().resolve()==ROOT and output.parent==ROOT.parent.resolve() and not output.exists(),
         'proof11 fresh sibling reference evidence')
    names=closure(('scripts/run_role_proof11_sampled_reference.py',))
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'proof11 committed reference source')
    tree={s.split('\t',1)[1]:s.split('\t',1)[0].split()[2] for s in git('ls-tree','-r',head).decode().splitlines()}
    prior=PRIOR.read_bytes();old=json.loads(prior)
    need(old['failed_comparison_caps']==['state','quantizer','composed'] and
         old['forecast']['deck_cards']==11 and old['forecast']['d5']==RUNOUTS and
         old['forecast']['rows']==ROWS and old['forecast']['slots']==SLOTS and
         old['forecast']['work']['composed']==5954402351 and old['forecast']['training_admitted'] is False,
         'proof11 preserve earlier exhaustive refusal unchanged')
    output.mkdir()
    for n,b in names.items():
        p=output/'source'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'python_version':sys.version,'raw_sha256':{n:sha(b) for n,b in names.items()},'committed_blobs':{n:tree[n] for n in names}}))
    (output/'historical-eleven-manifest.json').write_bytes(prior)
    proposal=resource_forecast();fixture=Fixture11()
    results=[]
    for i,seed in enumerate(SEEDS):
        result,policy=trajectory(seed,fixture);result['seed_index']=i
        (output/f'policy-{i}.json').write_bytes(policy)
        (output/f'seed{i}.json').write_bytes(encode(result));results.append(result)
        print(encode({'seed_index':i,'totals':result['totals'],'native_quota_fits':result['native_quota_fits'],
                      'first_quota_excess':result['first_quota_excess']}).decode(),end='',flush=True)
    need(git('rev-parse','HEAD').decode().strip()==head and PRIOR.read_bytes()==prior and
         all((ROOT/n).read_bytes()==b for n,b in names.items()),'proof11 exact unchanged reference and historical source')
    report={'status':'independent-proof11-sampled-trajectory-reference-complete','source_head':head,
            'source_files':len(names),'physical_census':fixture.census,'reference_forecast':proposal,
            'unchanged_native_budget':forecast(),'results':results,'historical_exhaustive_manifest_sha256':sha(prior),
            'native_calls':0,'native_T32_admitted':False,'quality_evaluated':False,'quality_gate':None}
    (output/'result.json').write_bytes(encode(report))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=Path)
    a=p.parse_args();study(a.output)
