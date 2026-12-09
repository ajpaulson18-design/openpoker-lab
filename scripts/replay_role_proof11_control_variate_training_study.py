"""Authenticate matched exact proof11 control-variate training and response studies."""
import argparse
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-proof11-control-variate-training-study'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1769,'9d279b1e43ca6f88c42cfa4f349f75c209881342d8d65f987f4d57990c4e981c')
ORIGIN='b39b8f680cb2932614a24366ea38808577522312'
REPORT='eae90f6790223c07ee43f1e80d1ad2cd5a0e888a8cae5c38c2adbec1b379cb88'
SOURCE_COUNT=188


def replay(*,full=False):
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.replay_role_full52_sampled_native import MIXED
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_proof11_control_variate_training_reference import (
        report,Fixture,Geometry,SEEDS,PHASES,train,pinned,combine,correction_controls,
        AVERAGE_MEDIAN_RATIO_MAX,AVERAGE_PER_SEED_RATIO_MAX,MIN_IMPROVED)
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_proof11_control_variate_training_study.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name)
             and digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'control variate training committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof11_control_variate_training_study1.py.txt')
    before=bootstrap()
    _,packet,pins=load();files=packet['observations']
    objects=helper.GitObjects();tree=objects.tree(ORIGIN);blobs={}
    def sources(mode,optimized):
        identity=helper.decode(files[mode+'/source-identity.json'])
        hashes=identity['raw_sha256'];prefix=mode+'/source/'
        need(identity['head']==ORIGIN and identity['python_optimized']==optimized and len(hashes)==SOURCE_COUNT
             and set(hashes)==set(identity['committed_blobs'])=={n[len(prefix):] for n in files if n.startswith(prefix)},
             'control variate training complete source inventory')
        output={}
        for name,mark in hashes.items():
            raw=files[prefix+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'control variate training exact committed source '+name)
            output[name]=raw
        return output
    capture=sources('normal',0)
    need(sources('optimized',1)==capture,'control variate training exact paired source closure')
    def current():
        names=closure(('scripts/run_role_proof11_control_variate_training_study.py',))
        need(set(names)==set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all(v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'control variate training exact current mathematical closure')
        return {n:digest(v) for n,v in names.items()}
    math=current()
    def original(mode):
        index=helper.decode(files[mode+'/result-index.json'])
        need(set(index)=={'bytes','sha256','chunks'} and 0<index['bytes']<=32<<20 and
             0<len(index['chunks'])<=16 and index['sha256']==REPORT,
             'control variate training bounded exact original report index')
        pieces=[]
        for i,chunk in enumerate(index['chunks']):
            name=f'{mode}/result-chunk-{i:02d}.bin'
            raw=files[name]
            need(set(chunk)=={'member','bytes','sha256'} and chunk['member']==name and
                 0<len(raw)<=2<<20 and (i+1==len(index['chunks']) or len(raw)==2<<20) and
                 chunk['bytes']==len(raw) and chunk['sha256']==digest(raw),
                 'control variate training exact content-addressed original report chunk')
            pieces.append(raw)
        need(set(n for n in files if n.startswith(mode+'/result-chunk-'))==
             {r['member'] for r in index['chunks']},'control variate training complete original chunk inventory')
        payload=b''.join(pieces)
        need(len(payload)==index['bytes'] and digest(payload)==REPORT,'control variate training exact original report bytes')
        return payload
    actual=original('normal')
    need(actual==original('optimized'),'control variate training exact paired original reports')
    result=helper.decode(actual)
    fixture=Fixture()
    geometry=Geometry()
    physical,pin=pinned()
    need(result['parent_actual_native_quality_report_sha256']==pin and result['native_calls']==0 and
         result['native_admission_verified'] is False and result['native_timing_claim'] is False and
         result['full_nlhe_quality_claim'] is False and result['changed_learning_trajectory'] is True and
         result['controls']==correction_controls(fixture,geometry),
         'control variate training exact original controls and scope')
    summaries=[]
    log_labels=[]
    ratios=[]
    need(len(result['observations'])==3,'control variate training fixed three-seed inventory')
    for i,(item,seed) in enumerate(zip(result['observations'],SEEDS)):
        base_row,bwire=train(seed,fixture,geometry,False)
        log_labels.append(f'seed{i}-physical-training')
        candidate,cwire=train(seed,fixture,geometry,True)
        log_labels.append(f'seed{i}-control-training')
        need(item['seed_index']==i and item['seed']==seed.hex() and bwire==physical[i][0] and
             [x['world'] for x in base_row['epochs']]==[x['world'] for x in candidate['epochs']],
             'control variate training exact actual physical anchor and matched chance streams')
        for name,expected in (('baseline',base_row),('candidate',candidate)):
            saved=item[name]
            need(all(saved[key]==json.loads(encode(value)) for key,value in expected.items()),
                 'control variate training exact independent raw stage and retained policy '+name)
        a,b=base_row['epochs'][0],candidate['epochs'][0]
        need(a['choices']==b['choices'] and
             [(r['descriptor'],r['units'],r['averages']) for r in a['raw_rows']]==
             [(r['descriptor'],r['units'],r['averages']) for r in b['raw_rows']],
             'control variate training exact first frozen observation trajectory')
        got_base=item['baseline']['quality']
        need(got_base=={kind:{'quality':q,'pinned_actual_native_quality':True}
                       for kind,q in physical[i][1].items()},
             'control variate training original verified physical quality')
        got=item['candidate']['quality']
        exceeded=candidate['first_quota_excess'] is not None or candidate['final_rows']>1600 or candidate['final_slots']>4200
        if exceeded:
            need(got is None and item['candidate']['quality_not_evaluated_reason']=='existing finite training/policy extent gate missed',
                 'control variate training explicitly retained nonadmission')
            ratios.append(None)
        else:
            need(set(got)=={'current','average'},'control variate training complete exact saved quality kinds')
            for kind in ('current','average'):
                bundle=got[kind]
                parts=bundle['parts']
                need(bundle['quality']==combine(cwire,kind,fixture.game,parts),
                     'control variate training exact recorded legal-response recombination')
                for phase in PHASES:
                    seat=1 if phase=='br1' else 0
                    count=len(fixture.game.ranges[seat])
                    literal=bundle['literal_controls'][phase]
                    need(len(literal)==(count if i==0 and kind=='average' else 0),
                         'control variate training exact literal control inventory')
                    for holding in range(count):
                        p=parts[phase][holding]
                        log_labels.append(f'seed{i}-control-{kind}-{phase}-{holding}-packed')
                        if literal:
                            check=literal[holding]
                            need(check['numerator']==p['numerator'] and check['ordered_worlds_ranked']==p['admission']['worlds'] and
                                 0<check['world_occurrence_visits']<=p['admission']['visit_bound'],
                                 'control variate training exact independently recorded literal scalar parity')
                            log_labels.append(f'seed{i}-control-{kind}-{phase}-{holding}-literal')
                        receipt=p['receipt'];admission=p['admission']
                        need(p['retained_rows']==candidate['final_rows'] and p['retained_slots']==candidate['final_slots'] and
                             0<receipt['world_occurrence_visits']<=admission['visit_bound'] and
                             0<=receipt['implicit_default_lookups']<=receipt['policy_lookups']<=receipt['world_occurrence_visits'] and
                             0<receipt['largest_integer_bits']<=832 and receipt['rank_seven_card_calls']*10==admission['worlds'],
                             'control variate training exact original bounded scalar receipt')
            old=F(got_base['average']['quality']['exploitability'])
            new=F(got['average']['quality']['exploitability'])
            need(old>0 and new>=0,'control variate training exact improvement ratio')
            ratios.append(new/old)
        summaries.append({'seed':i,'baseline_rows':base_row['final_rows'],'candidate_rows':candidate['final_rows'],
                          'baseline_quality':got_base,'candidate_quality':None if got is None else
                          {k:got[k]['quality'] for k in ('current','average')}})
    complete=all(x is not None for x in ratios)
    gate=complete and sorted(ratios)[1]<=AVERAGE_MEDIAN_RATIO_MAX and max(ratios)<=AVERAGE_PER_SEED_RATIO_MAX and sum(x<1 for x in ratios)>=MIN_IMPROVED
    need(result['quality_evaluated_all_candidates']==complete and result['average_quality_improvement_gate']==bool(gate) and
         result['average_quality_ratios']==[str(x) if x is not None else None for x in ratios] and
         result['gate']=={'median_ratio_max':str(AVERAGE_MEDIAN_RATIO_MAX),
                          'per_seed_ratio_max':str(AVERAGE_PER_SEED_RATIO_MAX),'minimum_improved_seeds':MIN_IMPROVED},
         'control variate training exact original predeclared matched quality gate')
    log_labels.extend(('source_head '+ORIGIN,'source_files '+str(SOURCE_COUNT),'report_sha256 '+REPORT))
    for mode in ('normal','optimized'):
        log='logs/proof11-control-variate-training-'+mode+'1'
        need(files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'] and
             files[log+'.stdout'].decode().splitlines()==log_labels,
             'control variate training exact original paired execution log and exit')
    if full:
        need(encode(report())==actual,'control variate training complete fresh exact response recomputation')
    need(bootstrap()==before and current()==math and load()[2]==pins,
         'control variate training immutable original evidence and source')
    return {'status':'saved-control-variate-training-source-and-trajectory-audit-pass',
            'original_study_exits':2,'original_full_response_studies_authenticated':2,
            'all_raw_training_updates_recomputed':True,'recorded_quality_scalars_recombined':True,
            'quality_scalars_freshly_recomputed':full,'source_report_sha256':REPORT,
            'native_calls_during_replay':0,'average_quality_improvement_gate':bool(gate),'summaries':summaries}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full",action="store_true",help="Recompute all independent visible-information responses, not just exact saved scalar recombination")
    print(json.dumps(replay(full=parser.parse_args().full),indent=2))
