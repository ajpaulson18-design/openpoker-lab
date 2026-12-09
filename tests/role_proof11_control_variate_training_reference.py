"""Prospective exact control-variate training on the weighted proof11 game.

The existing independent literal sampler supplies the exact frozen visits and
action tickets; the corrected value walk re-evaluates that same sampled tree,
not a changed policy information set or a second sample. This is not a native
admission or unrestricted full-game quality claim.
"""
from collections import Counter
from copy import copy,deepcopy
from fractions import Fraction as F
from hashlib import sha256
import json

from tests.role_full52_bounded_control_variate_reference import Geometry,choose,dyadic_bits,N
from tests.role_proof11_expanded_sampled_reference import Fixture,TraceExpanded
from tests.role_proof11_sampled_reference import EPOCHS,SEEDS,policy_image
from tests.role_proof11_shared_policy_reference import pinned
from tests.role_proof11_factored_quality_reference import scalar_part,combine,PHASES
from tests.role_proof11_factored_literal_crosscheck import literal_part
from tests.role_proof9_budget32_reference import forecast
from tests.opponent_role_epoch_reference import allocate,uniform
from tests.virtual_role_walk_reference import D,Q,need,scaled

AVERAGE_MEDIAN_RATIO_MAX=F(19,20)
AVERAGE_PER_SEED_RATIO_MAX=F(21,20)
MIN_IMPROVED=2


def encode(value):
    return json.dumps(value,sort_keys=True,separators=(',',':')).encode()


def digest(raw):
    return sha256(raw).hexdigest()


def corrected_sample(fixture,geometry,world,target,original):
    sign=world.showdown_sign
    _,env,proposals=geometry.tables[sign,target]
    observed={}
    for key,(meta,units) in original['observed'].items():
        occurrence=meta[2]>>33
        literal,source,k=fixture.compact_key(meta[2],meta[0],meta[1])
        need(occurrence not in observed and meta[3:]==(source,k) and literal==key and
             geometry.actors[occurrence]==meta[0] and len(units)==k and sum(units)==Q,
             'corrected sampled value exact original visible key and menu')
        observed[occurrence]=(key,meta,tuple(units))
    choices={}
    for choice in original['choices']:
        owner,actor,holding,ordinal,source,action,ticket,unit=choice
        occurrence=ordinal>>33
        key,meta,units=observed[occurrence]
        need(owner==target and actor==1-target and meta[:4]==(actor,holding,ordinal,source) and
             occurrence not in choices and 0<=action<len(units) and unit==units[action]>0 and
             sum(units[:action])<=ticket<sum(units[:action+1]),
             'corrected sampled value independently checks actual frozen CDF choice')
        choices[occurrence]=action
    direct_regrets={}
    corrected_regrets={}
    visited=set()
    used_choices=set()
    corrections=[]
    max_bits=0
    max_regret_bits=0
    changed=0
    counts=Counter()

    def visit(i):
        nonlocal max_bits,max_regret_bits,changed
        counts['visits']+=1
        node=geometry.nodes[i]
        children=geometry.children[i]
        actor=geometry.actors[i]
        cap=geometry.caps[target][i]
        if not children:
            counts['terminals']+=1
            stake,fold=fixture.game.payoffs[geometry.tree.paths[i]]
            value=F(stake,2)*(sign if fold is None else fold)*(1 if target==0 else -1)
            need(env[i]==(value,value),'corrected sampled value independent exact terminal payoff')
            direct=corrected=value
        elif actor is None:
            counts['reveals']+=1
            direct,corrected=visit(children[0])
        else:
            need(i in observed and i not in visited,'corrected sampled value exact original sampled row inventory')
            visited.add(i)
            counts['decisions']+=1
            key,meta,units=observed[i]
            probs=tuple(F(u,Q) for u in units)
            if actor==target:
                counts['own_rows']+=1
                counts['actions']+=len(children)
                values=tuple(visit(child) for child in children)
                direct=sum(p*value[0] for p,value in zip(probs,values))
                corrected=sum(p*value[1] for p,value in zip(probs,values))
                direct_rr=tuple(v[0]-direct for v in values)
                rr=tuple(v[1]-corrected for v in values)
                need(direct_rr==original['regrets'][key] and
                     sum(p*r for p,r in zip(probs,rr))==0 and all(abs(r)<=16 and dyadic_bits(r)<=cap for r in rr),
                     'corrected sampled value exact direct parity and centered bounded corrected regrets')
                direct_regrets[key]=direct_rr
                corrected_regrets[key]=rr
                changed+=sum(a!=b for a,b in zip(direct_rr,rr))
                max_regret_bits=max(max_regret_bits,*(abs(scaled(r,D)).bit_length() for r in rr))
            else:
                counts['tickets']+=1
                counts['actions']+=1
                need(i in choices and i not in used_choices,'corrected sampled value exact one sampled opposing action')
                used_choices.add(i)
                chosen=choices[i]
                shift,scale,attempts=choose(units,children,env[i],env,proposals[i],cap)
                direct,child_value=visit(children[chosen])
                corrected=child_value+shift[chosen]
                corrections.append({'occurrence':i,'action':chosen,'scale':str(scale),
                                    'shift':str(shift[chosen]),'proposal_tests':attempts,
                                    'baseline_nonzero_on_support':any(s and p for s,p in zip(shift,probs))})
        need(env[i][0]<=direct<=env[i][1] and env[i][0]<=corrected<=env[i][1] and
             dyadic_bits(direct)<=cap and dyadic_bits(corrected)<=cap,
             'corrected sampled value exact unchanged local envelope and D365 exponent')
        max_bits=max(max_bits,abs(scaled(corrected,D)).bit_length())
        return direct,corrected

    direct,corrected=visit(0)
    need(scaled(direct,D)==original['root'] and direct_regrets==original['regrets'] and
         visited==set(observed) and used_choices==set(choices) and
         tuple(counts[k] for k in ('visits','actions','reveals','terminals','decisions','own_rows','tickets'))==original['counts'] and
         corrected_regrets.keys()==direct_regrets.keys() and max_bits<=369 and max_regret_bits<=370,
         'corrected sampled value complete independent direct trajectory and unchanged arithmetic')
    actual={**original,'root':scaled(corrected,D),'regrets':corrected_regrets}
    audit={'target':target,'direct_root':original['root'],'corrected_root':actual['root'],
           'corrected_value_max_bits':max_bits,'corrected_regret_max_bits':max_regret_bits,
           'changed_regret_coordinates':changed,'opposing_corrections':corrections,
           'all_original_frozen_visits_choices_and_averages_preserved':True}
    return actual,audit


class TraceCV(TraceExpanded):
    def __init__(self,seed,fixture,geometry):
        super().__init__(seed,fixture)
        self.geometry=geometry
        self.audits=[]

    def sample(self,epoch):
        world=super().sample(epoch)
        self.audits=[]
        return world

    def transcript(self,world,target,epoch,frozen):
        original=super().transcript(world,target,epoch,frozen)
        actual,audit=corrected_sample(self.fixture,self.geometry,world,target,original)
        self.latest_samples[-1]=actual
        self.audits.append(audit)
        return actual


def train(seed,fixture,geometry,corrected):
    trace=TraceCV(seed,fixture,geometry) if corrected else TraceExpanded(seed,fixture)
    owned={}
    descriptors={}
    raw_epochs=[]
    totals=Counter()
    quota=forecast()['quotas']
    first_excess=None
    for epoch in range(EPOCHS):
        summary=trace.step(epoch)
        samples=trace.latest_samples
        world=trace.latest_world
        observed={}
        for sample in samples:
            for literal,value in sample['observed'].items():
                need(literal not in observed or observed[literal]==value,'corrected training exact two-role frozen row')
                observed[literal]=value
        raw=[]
        stage_keys=set()
        visits=Counter(encounters=sum(len(s['observed']) for s in samples))
        for literal,(meta,units) in sorted(observed.items()):
            key=meta[:3];actor=meta[0];k=meta[4]
            rr=tuple(scaled(x,D) for x in samples[actor]['regrets'].get(literal,())) or (0,)*k
            aa=tuple(scaled(x,Q) for x in samples[1-actor]['averages'].get(literal,())) or (0,)*k
            need(key not in stage_keys and descriptors.setdefault(key,meta)==meta and
                 sum(r*u for r,u in zip(rr,units))==0 and (not any(aa) or aa==units),
                 'corrected training independent exact centered row and stage authorization')
            stage_keys.add(key)
            _,old_r,old_a,old_p=owned.get(key,(meta,(0,)*k,(0,)*k,uniform(k)))
            need(units==old_p,'corrected training exact prior frozen policy')
            new_r=tuple(r+d for r,d in zip(old_r,rr))
            new_a=tuple(a+d for a,d in zip(old_a,aa))
            need(all(abs(r)<=16*(epoch+1)*D for r in new_r) and all(a>=0 for a in new_a) and sum(new_a)<=(epoch+1)*Q,
                 'corrected training unchanged exact cumulative width')
            policy=tuple(allocate(new_r)) if any(rr) else old_p
            if any(new_r) or any(new_a):
                owned[key]=(meta,new_r,new_a,policy)
            else:
                need(key not in owned,'corrected training retained numeric row never vanishes')
            visits['rows']+=1;visits['slots']+=k;visits['quantized']+=int(any(rr))
            raw.append({'descriptor':meta,'units':units,'regrets':rr,'averages':aa})
        need(visits['rows']==summary['rows'] and visits['slots']==summary['slots'] and
             tuple(x['root'] for x in samples)==tuple(summary['roots']) and trace.final_state()==owned,
             'corrected training independently reconstructed exact integer Stage at every epoch')
        totals.update(visits)
        if first_excess is None and any(totals[k]>limit for k,limit in quota.items()):
            first_excess={'epoch':epoch+1,'exceeded':[k for k,limit in quota.items() if totals[k]>limit],
                          'totals':dict(totals)}
        raw_epochs.append({'epoch':epoch+1,'world':[world.private_ticket,world.board_rank,world.holding_indices,
                                                   world.board,world.showdown_sign],
                           'summary':summary,'choices':[s['choices'] for s in samples],
                           'raw_rows':raw,'visits':dict(visits),'audits':trace.audits if corrected else []})
    policy=policy_image(owned)
    return {'mode':'bounded-control-variate' if corrected else 'physical','epochs':raw_epochs,'visits':dict(totals),
            'first_quota_excess':first_excess,'final_rows':len(owned),'final_slots':sum(v[0][4] for v in owned.values()),
            'policy_sha256':digest(policy),'retained_policy':json.loads(policy),
            'raw_epochs_sha256':digest(encode(raw_epochs))},policy


def quality(policy,fixture,seed,progress=lambda _:None):
    result={}
    for kind in ('current','average'):
        parts={}
        literal={}
        for phase in PHASES:
            seat=1 if phase=='br1' else 0
            rows=[]
            checks=[]
            for holding in range(len(fixture.game.ranges[seat])):
                part=scalar_part(policy,kind,'expanded',phase,holding)
                rows.append(part)
                progress(f'{kind}-{phase}-{holding}-packed')
                if seed==0 and kind=='average':
                    check=literal_part(policy,kind,phase,holding)
                    need(check['numerator']==part['numerator'],'corrected training full legal response independent literal scalar')
                    checks.append(check)
                    progress(f'{kind}-{phase}-{holding}-literal')
            parts[phase]=rows
            literal[phase]=checks
        result[kind]={'quality':combine(policy,kind,fixture.game,parts),'parts':parts,'literal_controls':literal}
    return result


def correction_controls(fixture,geometry):
    trace=TraceExpanded(SEEDS[0],fixture)
    world=trace.sample(0)
    target=0
    original=trace.transcript(world,target,0,{})
    need(original['choices'] and original['regrets'] and original['observed'],
         'corrected sampled value nontrivial original control')
    zero=copy(geometry)
    zero.tables=dict(geometry.tables)
    values,envelopes,proposals=zero.tables[world.showdown_sign,target]
    zero.tables[world.showdown_sign,target]=(values,envelopes,{
        i:((F(0),tuple(F(0) for _ in geometry.children[i])),) for i in proposals})
    actual,audit=corrected_sample(fixture,zero,world,target,original)
    need(actual==original and audit['changed_regret_coordinates']==0 and
         all(F(row['shift'])==0 for row in audit['opposing_corrections']),
         'corrected sampled value exact zero-correction reduction')
    mutations={}
    bad=deepcopy(original)
    bad['root']+=1
    mutations['changed-direct-root']=bad
    bad=deepcopy(original)
    k=next(iter(bad['regrets']))
    regrets=list(bad['regrets'][k]);regrets[0]+=1;bad['regrets'][k]=tuple(regrets)
    mutations['changed-direct-regret']=bad
    bad=deepcopy(original)
    first=list(bad['choices'][0]);first[6]=Q;bad['choices'][0]=tuple(first)
    mutations['out-of-support-ticket']=bad
    bad=deepcopy(original)
    bad['choices'].pop(0)
    mutations['missing-opponent-choice']=bad
    bad=deepcopy(original)
    k=next(iter(bad['observed']))
    meta,units=bad['observed'][k];bad['observed'][k]=(meta,(units[0]+1,*units[1:]))
    mutations['changed-frozen-partition']=bad
    bad=deepcopy(original)
    k=next(iter(bad['observed']))
    meta,units=bad['observed'][k];bad['observed'][k]=((meta[0],99,*meta[2:]),units)
    mutations['illegal-hidden-holding-index']=bad
    refused=[]
    for name,sample in mutations.items():
        try:
            corrected_sample(fixture,geometry,world,target,sample)
        except (ValueError,KeyError):
            refused.append(name)
        else:
            raise ValueError('corrected sampled value mutation accepted '+name)
    return {'zero_correction_complete_exact_sample_parity':True,'adverse_sample_refusals':refused}


def report(progress=lambda _:None):
    fixture=Fixture()
    geometry=Geometry()
    need(geometry.tree.paths==fixture.paths and all(tuple(geometry.children[i])==
         tuple(fixture.children[i,a] for a in range(len(geometry.children[i]))) for i in range(N)),
         'corrected training exact common complete public betting menu')
    physical,pin=pinned()
    result=[]
    ratios=[]
    for i,seed in enumerate(SEEDS):
        baseline,bwire=train(seed,fixture,geometry,False)
        progress(f'seed{i}-physical-training')
        changed,cwire=train(seed,fixture,geometry,True)
        progress(f'seed{i}-control-training')
        need(bwire==physical[i][0],'corrected training exact native physical anchor')
        need([x['world'] for x in baseline['epochs']]==[x['world'] for x in changed['epochs']],
             'corrected training exact matched physical chance streams')
        a,b=baseline['epochs'][0],changed['epochs'][0]
        need(a['choices']==b['choices'] and
             [(x['descriptor'],x['units'],x['averages']) for x in a['raw_rows']]==
             [(x['descriptor'],x['units'],x['averages']) for x in b['raw_rows']],
             'corrected training identical first frozen-policy action visits and average increments')
        baseline['quality']={kind:{'quality':q,'pinned_actual_native_quality':True}
                             for kind,q in physical[i][1].items()}
        if changed['first_quota_excess'] is not None or changed['final_rows']>1600 or changed['final_slots']>4200:
            changed['quality']=None
            changed['quality_not_evaluated_reason']='existing finite training/policy extent gate missed'
            ratios.append(None)
        else:
            changed['quality']=quality(cwire,fixture,i,lambda label:progress(f'seed{i}-control-{label}'))
            old=F(baseline['quality']['average']['quality']['exploitability'])
            new=F(changed['quality']['average']['quality']['exploitability'])
            need(old>0 and new>=0,'corrected training exact positive baseline quality')
            ratios.append(new/old)
        result.append({'seed_index':i,'seed':seed.hex(),'baseline':baseline,'candidate':changed})
    complete=all(v is not None for v in ratios)
    improvement=complete and sorted(ratios)[1]<=AVERAGE_MEDIAN_RATIO_MAX and max(ratios)<=AVERAGE_PER_SEED_RATIO_MAX and sum(v<1 for v in ratios)>=MIN_IMPROVED
    return {'status':'prospective-matched-proof11-bounded-control-variate-training',
            'scope':'same physical weighted eleven-card game and full visible information policy; corrected sampled value estimates',
            'parent_actual_native_quality_report_sha256':pin,'native_calls':0,'native_admission_verified':False,
            'native_timing_claim':False,'full_nlhe_quality_claim':False,'changed_learning_trajectory':True,
            'quality_evaluated_all_candidates':complete,'average_quality_improvement_gate':bool(improvement),
            'average_quality_ratios':[str(v) if v is not None else None for v in ratios],
            'controls':correction_controls(fixture,geometry),
            'gate':{'median_ratio_max':str(AVERAGE_MEDIAN_RATIO_MAX),'per_seed_ratio_max':str(AVERAGE_PER_SEED_RATIO_MAX),
                    'minimum_improved_seeds':MIN_IMPROVED},
            'observations':result}
