"""Authenticate the prospective budget32 envelope and independently replay its exact census."""
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'benchmarks/results/role-proof9-budget32-forecast-v1'
PIN='705544f54b9a54fc43c0de719acca604d2ba579f48084b2e9f8dcafa3de8b3fe'
ORIGIN='f9c2283ac452936d761424335631ba5ce2ac2962'

def replay():
    from scripts import replay_joint_cycles_packet as base,replay_joint_two_epoch_packet as helper
    from scripts.run_opponent_action_study import closure
    from tests.role_proof9_budget32_reference import forecast,census
    need=base.need
    digest=lambda b:sha256(b).hexdigest()
    norm=lambda b:b.replace(b'\r\n',b'\n')
    prior=base.bootstrap()
    source='scripts/replay_role_proof9_budget32_forecast.py'
    need(not base.git('status','--porcelain','--untracked-files=all','--',source) and
         digest((ROOT/source).read_bytes()) in base.variants(base.git('show',prior[0]+':'+source)),
         'budget32 saved forecast replay source committed')
    raw=(PACKET/'budget32-forecast-normal.stdout').read_bytes()
    def stable():
        need(len(raw)==31656 and digest(raw)==PIN and
             raw==(PACKET/'budget32-forecast-optimized.stdout').read_bytes() and
             all((PACKET/f'budget32-forecast-{m}.exit').read_bytes().strip()==b'0' and
                 not (PACKET/f'budget32-forecast-{m}.stderr').read_bytes() for m in ('normal','optimized')),
             'budget32 exact paired original prospective forecast receipts')
    stable()
    saved=helper.decode(raw)
    need(saved['source_head']==ORIGIN and saved['native_calls']==0 and
         saved['native_T32_admitted'] is saved['quality_gate'] is False,'budget32 no training claim')
    src=closure(('scripts/forecast_role_proof9_budget32.py',))
    obj=helper.GitObjects();tree=obj.tree(ORIGIN)
    identities=saved['source_lf_sha256']
    need(set(src)==set(identities) and not base.git('status','--porcelain','--untracked-files=all','--',*src),
         'budget32 complete current prospective math source closure')
    for name,b in src.items():
        need(name in tree and digest(norm(b))==identities[name] and
             digest(norm(obj.body(ORIGIN,name)))==identities[name],
             'budget32 exact earlier committed mathematical source '+name)
    result,observed=forecast(),census()
    need(result==saved['proposal'] and observed==saved['observed_independent_trajectories'] and
         base.bootstrap()==prior and all((ROOT/n).read_bytes()==b for n,b in src.items()),
         'budget32 exact independently recomputed forecast and census')
    stable()
    return {'status':'saved-budget32-prospective-envelope-replay-pass','proposal':result,
            'observed':[{k:v for k,v in x.items() if k!='epochs'} for x in observed],
            'native_calls':0,'native_T32_admitted':False,'quality_gate':False}

if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
