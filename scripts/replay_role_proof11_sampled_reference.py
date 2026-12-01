"""Authenticate/reconstruct the original independent 11-card sampled reference."""
from hashlib import sha256
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-proof11-sampled-reference'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1543,'93a7c37618d0fe20ef02c511d08359384cd4e2a7b2d2a42d4d92ceb1ca19c0ea')
ORIGIN='8dbb9f9661777eb5a8cfdc5bde1a19cb71d64587'

def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_proof11_sampled_reference import PRIOR
    need=base.need;digest=lambda b:sha256(b).hexdigest()
    before=base.bootstrap()
    n='scripts/replay_role_proof11_sampled_reference.py'
    need(not base.git('status','--porcelain','--untracked-files=all','--',n) and
         digest((ROOT/n).read_bytes()) in base.variants(base.git('show',before[0]+':'+n)),'proof11 committed reference replay')
    def load():return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                                   packager='package_role_proof11_reference1.py.txt')
    _,packet,pins=load();files=packet['observations'];obj=helper.GitObjects();blobs={};captures={}
    for prefix,mode in (('normal',0),('optimized',1)):
        identity=helper.decode(files[prefix+'/source-identity.json']);hashes=identity['raw_sha256']
        need(identity['head']==ORIGIN and identity['python_optimized']==mode and len(hashes)==115 and
             set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in files if n.startswith(prefix+'/source/')},
             'proof11 exact captured reference closure')
        src={}
        for name,h in hashes.items():
            raw=files[prefix+'/source/'+helper.safe_name(name)];blob=obj.tree(ORIGIN).get(name)
            if blob and blob not in blobs:blobs[blob]=obj.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==h and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob) or historical.HISTORICAL_CHECKOUTS.get(name)==(h,blob)),
                 'proof11 exact captured reference Git source')
            src[name]=raw
        captures[prefix]=src
        run=f'proof11-reference-{prefix}1'
        need(files['logs/'+run+'.exit'].strip()==b'0' and not files['logs/'+run+'.stderr'],
             'proof11 actual successful paired reference controller exit')
    need(captures['normal']==captures['optimized'],'proof11 same paired reference source')
    def current():
        src=closure(('scripts/run_role_proof11_sampled_reference.py',));capture=captures['normal']
        need(set(src)==set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*src) and
             all(b.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,b in src.items()),
             'proof11 exact current independent source closure')
        return {n:digest(b) for n,b in src.items()}
    source_before=current()
    historical_manifest=PRIOR.read_bytes()
    need(historical_manifest==files['normal/historical-eleven-manifest.json']==files['optimized/historical-eleven-manifest.json'],
         'proof11 immutable earlier exhaustive refusal')
    from tests.role_proof11_sampled_reference import Fixture11,trajectory,resource_forecast,SEEDS
    from tests.role_proof9_budget32_reference import forecast
    fixture=Fixture11();results=[]
    for i,seed in enumerate(SEEDS):
        result,policy=trajectory(seed,fixture);result['seed_index']=i;results.append(result)
        need(policy==files[f'normal/policy-{i}.json']==files[f'optimized/policy-{i}.json'] and
             json.loads(json.dumps(result))==helper.decode(files[f'normal/seed{i}.json'])==
             helper.decode(files[f'optimized/seed{i}.json']),'proof11 exact independently rebuilt sampled state and trajectory')
    report={'status':'independent-proof11-sampled-trajectory-reference-complete','source_head':ORIGIN,'source_files':115,
            'physical_census':fixture.census,'reference_forecast':resource_forecast(),'unchanged_native_budget':forecast(),
            'results':results,'historical_exhaustive_manifest_sha256':digest(historical_manifest),
            'native_calls':0,'native_T32_admitted':False,'quality_evaluated':False,'quality_gate':None}
    need(files['normal/result.json']==files['optimized/result.json'] and
         json.loads(json.dumps(report))==helper.decode(files['normal/result.json']) and
         before==base.bootstrap() and current()==source_before and load()[2]==pins and PRIOR.read_bytes()==historical_manifest,
         'proof11 complete immutable independent reference evidence')
    return report

if __name__=='__main__':print(json.dumps(replay(),indent=2))
