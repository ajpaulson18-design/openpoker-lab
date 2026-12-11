"""Authenticate exact matched proof11 shared-policy studies and replay their mathematics."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-proof11-shared-policy-study'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1702,'b646050088882f9a053f086291ce75d8e2b50b570fcc148e3197facc1eebc60d')
ORIGIN='a9a423d74e91af360aadcac2954d3171c7b9523f'
REPORT='7dcf9bebb1214e51434cc81d27ce9c868e2c99a821f70b3a1002eea2fefbff68'
SOURCE_COUNT=152


def replay(*,full=False):
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.replay_role_full52_sampled_native import MIXED
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_proof11_shared_policy_reference import (report,Fixture,SEEDS,MODES,PHASES,train,pinned,
        combine,feature_controls,expectation_controls,HISTORY_CACHE_CAP,FEATURE_CACHE_CAP)
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_proof11_shared_policy_study.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name)
             and digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'shared policy committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof11_shared_policy_study1.py.txt')
    before=bootstrap()
    _,packet,pins=load();files=packet['observations']
    objects=helper.GitObjects();tree=objects.tree(ORIGIN);blobs={}
    def sources(mode,optimized):
        identity=helper.decode(files[mode+'/source-identity.json'])
        hashes=identity['raw_sha256'];prefix=mode+'/source/'
        need(identity['head']==ORIGIN and identity['python_optimized']==optimized and len(hashes)==SOURCE_COUNT
             and set(hashes)==set(identity['committed_blobs'])=={n[len(prefix):] for n in files if n.startswith(prefix)},
             'shared policy complete source inventory')
        output={}
        for name,mark in hashes.items():
            raw=files[prefix+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'shared policy exact committed source '+name)
            output[name]=raw
        return output
    capture=sources('normal',0)
    need(sources('optimized',1)==capture,'shared policy exact paired source closure')
    def current():
        names=closure(('scripts/run_role_proof11_shared_policy_study.py',))
        need(set(names)==set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all(v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'shared policy exact current mathematical closure')
        return {n:digest(v) for n,v in names.items()}
    math=current()
    def original(mode):
        index=helper.decode(files[mode+'/result-index.json'])
        need(set(index)=={'bytes','sha256','chunks'} and 0<index['bytes']<=32<<20 and
             0<len(index['chunks'])<=16 and index['sha256']==REPORT,
             'shared policy bounded exact original report index')
        pieces=[]
        for i,chunk in enumerate(index['chunks']):
            name=f'{mode}/result-chunk-{i:02d}.bin'
            raw=files[name]
            need(set(chunk)=={'member','bytes','sha256'} and chunk['member']==name and
                 0<len(raw)<=2<<20 and (i+1==len(index['chunks']) or len(raw)==2<<20) and
                 chunk['bytes']==len(raw) and chunk['sha256']==digest(raw),
                 'shared policy exact content-addressed original report chunk')
            pieces.append(raw)
        need(set(n for n in files if n.startswith(mode+'/result-chunk-'))==
             {r['member'] for r in index['chunks']},'shared policy complete original chunk inventory')
        payload=b''.join(pieces)
        need(len(payload)==index['bytes'] and digest(payload)==REPORT,'shared policy exact original report bytes')
        return payload
    actual=original('normal')
    need(actual==original('optimized'),'shared policy exact paired original reports')
    result=helper.decode(actual)
    fixture=Fixture()
    physical,pin=pinned()
    need(result['paired_actual_native_quality_report_sha256']==pin and result['epochs']==32 and
         result['native_calls']==0 and result['native_admission_verified'] is False and
         result['quality_evaluated'] is True and result['full_game_equivalence_claim'] is False and
         result['feature_controls']==json.loads(encode(feature_controls(fixture))) and
         result['expectation_controls']==expectation_controls() and
         result['history_cache_cap']==HISTORY_CACHE_CAP and result['visible_feature_cache_cap']==FEATURE_CACHE_CAP,
         'shared policy exact controls and approximation scope')
    anchors={}
    summaries=[]
    log_labels=[]
    need(len(result['observations'])==9,'shared policy original fixed three-by-three inventory')
    for item,(i,mode) in zip(result['observations'],((i,m) for i in range(3) for m in MODES)):
        observed,state,wire=train(SEEDS[i],fixture,mode)
        log_labels.append(f'seed{i}-{mode}-training')
        need(item['seed_index']==i and item['mode']==mode and item['quality_evaluated'] is True and
             item['retained_policy']==json.loads(wire) and
             all(item[name]==json.loads(encode(value)) for name,value in observed.items() if name!='quality_evaluated'),
             'shared policy all original raw updates and exact saved numeric state')
        if mode=='physical':
            need(wire==physical[i][0],'shared policy exact original actual physical anchor')
            anchors[i]=observed['physical_worlds']
            need(item['quality']=={k:{'quality':v,'pinned_actual_native_quality':True}
                                  for k,v in physical[i][1].items()},'shared policy exact pinned native quality')
        else:
            need(observed['physical_worlds']==anchors[i],'shared policy actual matched world stream')
            for kind in ('current','average'):
                bundle=item['quality'][kind]
                parts=bundle['parts']
                need(bundle['quality']==combine(wire,kind,fixture.game,parts),
                     'shared policy exact recorded scalar recombination')
                expected_literal=0
                for phase in PHASES:
                    seat=1 if phase=='br1' else 0
                    for holding in range(len(fixture.game.ranges[seat])):
                        p=parts[phase][holding]
                        log_labels.append(f'seed{i}-{mode}-{kind}-{phase}-{holding}-packed')
                        if i==0 and kind=='average':
                            expected_literal+=1
                            log_labels.append(f'seed{i}-{mode}-{kind}-{phase}-{holding}-literal')
                        receipt=p['receipt']
                        admission=p['admission']
                        need(p['retained_rows']==len(state) and p['retained_slots']==sum(len(r) for r,_ in state.values()) and
                             0<receipt['world_occurrence_visits']<=admission['visit_bound'] and
                             0<=receipt['implicit_default_lookups']<=receipt['policy_lookups']<=receipt['world_occurrence_visits'] and
                             0<receipt['largest_integer_bits']<=832 and receipt['rank_seven_card_calls']*10==admission['worlds'],
                             'shared policy exact bounded original scalar receipt')
                need(bundle['independent_literal_scalar_crosschecks']==expected_literal,
                     'shared policy original literal scalar check census')
        summaries.append({'seed_index':i,'mode':mode,'retained_rows':item['retained_rows'],
                          'current':item['quality']['current']['quality'],
                          'average':item['quality']['average']['quality']})
    log_labels.extend(('source_head '+ORIGIN,'source_files '+str(SOURCE_COUNT),'report_sha256 '+REPORT))
    for mode in ('normal','optimized'):
        log='logs/proof11-shared-policy-'+mode+'1'
        need(files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'] and
             files[log+'.stdout'].decode().splitlines()==log_labels,
             'shared policy exact original paired execution log and exit')
    if full:
        need(encode(report())==actual,'shared policy complete fresh exact response recomputation')
    need(bootstrap()==before and current()==math and load()[2]==pins,
         'shared policy immutable original evidence and source')
    return {'status':'saved-shared-policy-source-and-trajectory-audit-pass',
            'original_study_exits':2,'original_full_response_studies_authenticated':2,
            'all_raw_training_updates_recomputed':True,'recorded_quality_scalars_recombined':True,
            'quality_scalars_freshly_recomputed':full,'source_report_sha256':REPORT,
            'native_calls_during_replay':0,'summaries':summaries}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full",action="store_true",help="Recompute all independent visible-information responses, not just exact saved scalar recombination")
    print(json.dumps(replay(full=parser.parse_args().full),indent=2))
