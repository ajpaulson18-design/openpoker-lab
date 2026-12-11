"""Independently test a prospective hard cumulative native proof9 T32 envelope."""
from hashlib import sha256
import json

from scripts.run_opponent_action_study import ROOT,closure,git,need
from tests.role_proof9_budget32_reference import forecast,census

def report():
    names=closure(('scripts/forecast_role_proof9_budget32.py',))
    head=git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*names),'budget32 committed forecast source')
    proposal=forecast();observed=census()
    need(git('rev-parse','HEAD').decode().strip()==head and all((ROOT/n).read_bytes()==b for n,b in names.items()),
         'budget32 forecast complete unchanged source')
    return {'status':'independent-budget32-prospective-envelope-fits','source_head':head,
            'source_lf_sha256':{n:sha256(b.replace(b'\r\n',b'\n')).hexdigest() for n,b in names.items()},
            'proposal':proposal,'observed_independent_trajectories':observed,
            'native_calls':0,'native_T32_admitted':False,'quality_gate':False,
            'contract':'prospective bounded attempt; every operation must enforce quota before allocation/work; no complete lifetime guarantee'}

if __name__=='__main__':
    print(json.dumps(report(),indent=2))
