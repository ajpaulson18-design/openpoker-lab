"""Authenticate saved finite-game policies and independently recompute quality."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'benchmarks/results/role-proof9-quality-v1'
PIN=(1565,'8ec323943ce471d218fe1979b43ee37d04d76a47093b634569f4d59d4a1ccd49')
FIRST='9f5a6a4a6c8032f23beb1ede933287753783e22c'
ORIGIN='06778cdd5832d7ce2dc863f3a128f4871e489780'
REPORTS=('8876d34e1f51a0f781fac551e69c1fd89c16bc7b19bec6161b88f679e3a7c8da',
         'ddd523f36f3f91b05d531ef167db940499bcd05ea03fb8c461bbff3d2605a545',
         '978fee162ce0a7a663b40a5fbe26c31faea264ef3a792e66f4191d371c185dd8')


def replay(packet=PACKET):
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as old
    from scripts.run_opponent_action_study import closure
    from tests.opponent_role_epoch_reference import allocate,uniform
    from tests.role_proof9_quality_reference import CHECKPOINTS,SEEDS,TARGET,Reference,forecast,integer_quality

    need=base.need
    digest=lambda b:sha256(b).hexdigest()

    def bootstrap():
        state=base.bootstrap()
        name='scripts/replay_role_proof9_quality.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',state[0]+':'+name)),'proof9 quality committed replay')
        return state,digest(raw)

    before=bootstrap()

    def load():
        return archive.load(packet,helper,pin=PIN,version='role-proof9-quality',
            labels=('observations','builds','objects'),packager='package_role_proof9_quality2.py.txt')

    manifest,archive_files,pins=load()
    files=archive_files['observations']
    obj=helper.GitObjects()
    blobs={}
    captured={}
    for attempt in (1,2):
        head=FIRST if attempt==1 else ORIGIN
        common=None
        for i in range(3):
            for mode in ('normal','optimized'):
                label=f'attempt{attempt}/{i}/{mode}'
                identity=helper.decode(files[label+'/source-identity.json'])
                hashes=identity['raw_sha256']
                members={n[len(label+'/source/'):] for n in files if n.startswith(label+'/source/')}
                need(identity['head']==head and len(hashes)==80 and identity['python_optimized']==int(mode=='optimized') and
                     set(hashes)==set(identity['committed_blobs'])==members,'proof9 exact original source inventory')
                source={}
                for n,h in hashes.items():
                    raw=files[label+'/source/'+helper.safe_name(n)]
                    blob=obj.tree(head).get(n)
                    if blob and blob not in blobs:
                        blobs[blob]=obj.body(head,n)
                    need(blob and identity['committed_blobs'][n]==blob and digest(raw)==h and
                         (helper.source_bytes_match(raw,blobs[blob],n,blob) or old.HISTORICAL_CHECKOUTS.get(n)==(h,blob)),
                         'proof9 exact original checkout and Git source')
                    source[n]=raw
                need(common is None or common==source,'proof9 paired and multiseed source closure')
                common=source
                log=f'logs/role-proof9-quality-seed{i}-{mode}{attempt}'
                need(files[log+'.exit'].strip()==b'0' and files[log+'.stderr']==b'','proof9 original completed study')
        captured[attempt]=common
    need(set(captured[1])==set(captured[2]) and
         {n for n in captured[1] if captured[1][n]!=captured[2][n]}==
         {'scripts/run_role_proof9_quality.py','tests/role_proof9_quality_reference.py'},
         'proof9 tighter accounting changed only the declared study sources')

    def current():
        names=closure(('scripts/run_role_proof9_quality.py',))
        need(set(names)==set(captured[2]) and not base.git('status','--porcelain','--untracked-files=all','--',*names),
             'proof9 current complete mathematical source')
        for n,raw in names.items():
            need(raw.replace(b'\r\n',b'\n')==captured[2][n].replace(b'\r\n',b'\n'),'proof9 current pinned math')
        return {n:digest(b) for n,b in names.items()}

    sources_before=current()
    summaries=[]
    arithmetic=[]
    for i,seed in enumerate(SEEDS):
        p=f'attempt2/{i}/normal'
        first=f'attempt1/{i}/normal'
        raw=files[p+'/result.json']
        initial=helper.decode(files[first+'/result.json'])
        report=helper.decode(raw)
        need(digest(raw)==REPORTS[i] and raw==files[p.replace('/normal','/optimized')+'/result.json'] and
             files[first+'/result.json']==files[first.replace('/normal','/optimized')+'/result.json'] and
             report['source_head']==ORIGIN and report['forecast']==forecast() and report['seed']==seed.hex() and
             report['checkpoints']==list(CHECKPOINTS) and report['quality_gate'] is False and initial['quality_gate'] is False and
             report['native_calls']==0 and initial['native_calls']==0,'proof9 exact paired report and retained quality misses')
        ref=Reference(seed)
        steps=[]
        metrics=[]
        for epoch in range(CHECKPOINTS[-1]+1):
            if epoch:
                steps.append(ref.step(epoch-1))
            if epoch not in CHECKPOINTS:
                continue
            name=f'policy-{epoch}.json'
            data=files[p+'/'+name]
            state=helper.decode(data)
            need(data==files[p.replace('/normal','/optimized')+'/'+name] and
                 files[first+'/'+name]==files[first.replace('/normal','/optimized')+'/'+name] and
                 state==helper.decode(files[first+'/'+name]) and state['epoch']==epoch and
                 state['schema']=='proof9-role-sparse-policy-v1' and state['implicit_default']=='uniform-Q52',
                 'proof9 previous and revised policies are exactly equivalent')
            f=ref.fixture
            grids=[{key:uniform(len(menu)) for key,menu in f.menus.items()} for _ in (0,1)]
            seen={}
            for public,source,r,a,u,avg in state['rows']:
                actor,holding,ordinal=public
                key=f.compact_key(ordinal,actor,holding)
                k=len(f.menus[key])
                need(key not in seen and source==f.paths[ordinal>>33][0] and
                     len(r)==len(a)==len(u)==len(avg)==k and
                     all(type(x) is int and abs(x)<=16*epoch*(1<<365) for x in r) and
                     all(type(x) is int and 0<=x for x in a) and sum(a)<=epoch*(1<<52) and
                     (any(r) or any(a)) and tuple(u)==allocate(r) and tuple(avg)==allocate(a),
                     'proof9 full saved policy row identity, numeric widths and exact allocation')
                seen[key]=tuple(r),tuple(a)
                grids[0][key]=tuple(u)
                grids[1][key]=tuple(avg)
            need(seen==ref.numeric and len(state['rows'])==len(seen),'proof9 exactly regenerate every sparse sampled strategy')
            quality={}
            for label,grid in zip(('current','average'),grids):
                result,receipt=integer_quality(f,grid)
                exploit=result['exploitability']
                quality[label]={'exploitability':str(exploit),'exploitability_bb':float(exploit),'passed_target':exploit<=TARGET,
                    'profile_sb':str(result['profile_sb']),'best_responses':[str(x) for x in result['best_responses']],
                    'quality_receipt':receipt}
                if i==0 and ((epoch==0 and label=='current') or (epoch==5 and label=='average')):
                    arithmetic.append({'epoch':epoch,'average':label=='average',
                        'metrics':{k:str(v) for k,v in result.items()},'receipt':receipt})
            snap=next(s for s in report['snapshots'] if s['epoch']==epoch)
            original=next(s for s in initial['snapshots'] if s['epoch']==epoch)
            need(snap['quality']==quality and snap['saved_policy']=={'sha256':digest(data),'bytes':len(data),'retained_rows':len(seen)} and
                 all(snap[k]==original[k] for k in original if k!='saved_policy') and
                 snap['retained_rows']==len(seen) and snap['retained_slots']==sum(len(r[0]) for r in seen.values()),
                 'proof9 independent quality recomputed from saved strategy and matching historical result')
            metrics.append({'epoch':epoch,'current_bb':quality['current']['exploitability_bb'],
                'average_bb':quality['average']['exploitability_bb'],'rows':len(seen),'slots':snap['retained_slots'],
                'regret_slots':snap['regret_family_slots'],'average_slots':snap['average_family_slots']})
        need(report['steps']==steps and
             [{k:v for k,v in x.items() if k not in ('seed_blocks','action_words')} for x in steps]==initial['steps'] and
             report['training_receipt']==ref.meter.receipt() and
             report['seed_receipt']=={'blocks':ref.seed_blocks,'action_words':ref.seed_action_words,
                 'work':1024+2048*ref.seed_blocks+16*ref.seed_action_words},
             'proof9 exact regenerated trajectory and work receipts')
        summaries.append({'seed_index':i,'checkpoints':metrics,'quality_gate':False})
    cross=helper.decode(files['logs/role-proof9-quality-fraction-crosscheck2.stdout'])
    original=[helper.decode(line) for line in files['logs/role-proof9-quality-fraction-crosscheck1.stdout'].splitlines()]
    need(cross=={'status':'two-exact-quality-arithmetic-comparisons-passed','results':arithmetic,'native_calls':0} and
         len(original)==2 and original[0]=={'uniform':arithmetic[0]['metrics'],'receipt':arithmetic[0]['receipt']} and
         original[1]=={'five_average':arithmetic[1]['metrics'],'receipt':arithmetic[1]['receipt']},
         'proof9 exact separately observed Fraction comparison')
    for attempt in (1,2):
        log=f'logs/role-proof9-quality-fraction-crosscheck{attempt}'
        need(files[log+'.exit'].strip()==b'0' and files[log+'.stderr']==b'','proof9 actual crosscheck exit')
    check_name='scripts/check_role_proof9_quality_arithmetic.py'
    check_bytes=archive_files['builds']['fraction-crosscheck/source/'+check_name]
    need(helper.source_bytes_match(check_bytes,obj.body(ORIGIN,check_name),check_name,obj.tree(ORIGIN)[check_name]),
         'proof9 exact committed arithmetic check source')
    need(bootstrap()==before and current()==sources_before and load()[2]==pins,'proof9 replay final source and packet stability')
    return {'status':'independent-sampled-proof9-quality-saved-replay-passed','source_head':ORIGIN,
            'seed_count':len(SEEDS),'original_study_exits':12,'arithmetic_crosscheck_exits':2,
            'target_bb':str(TARGET),'results':summaries,'stored_expanded_bytes':manifest['stored_expanded_bytes'],
            'native_calls':0,'archived_source_executed':False,'quality_gate':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet',nargs='?',type=Path,default=PACKET)
    print(json.dumps(replay(parser.parse_args().packet),indent=2))
