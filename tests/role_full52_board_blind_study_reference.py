"""Exact restricted response lower bounds for actual full52 saved policies.

The responder may use its own private holding and literal betting history
but ignores every revealed card. The opponent uses the exact saved policy
and uniform fallback. This is a legal strategy subset, never a full BR.
"""
from fractions import Fraction
from hashlib import sha256
from math import comb
import json

from scripts import joint_evidence_archive as archive
from scripts import replay_joint_two_epoch_packet as helper
from scripts import replay_role_full52_rank_profile_study as prior
from tests.role_sparse_profile_study_reference import parents,Game52
from tests.role_full52_rank_profile_reference import native_compare,native_expected
from tests.role_rank_pattern_census_reference import census,literal as literal_rank
from tests.role_board_blind_response_reference import plan,contract,evaluate,literal,validate_witness
from tests.role_restricted_response_plan_reference import evaluate as fixed_response, plan as witness_plan
from tests.role_proof11_factored_quality_reference import Game
from tests.role_proof11_quality_phase_reference import sparse_grid,KINDS
from tests.role_proof11_sampled_reference import DECK,EPOCHS,policy_image
from tests.role_proof9_budget32_wire_reference import state_image
from tests.role_checkpoint_continuous_reference import take_world
from tests.full_deck_public_chance_reference import FULL52
from tests.role_full52_native_wire_reference import forecast
from tests.virtual_role_walk_wire_reference import Reader
from tests.virtual_role_walk_reference import need,Q
from tests.role_proof9_quality_reference import TARGET
from tests.role_sparse_profile_correction_reference import ordinal
from tests.opponent_role_epoch_reference import uniform


def digest(raw):return sha256(raw).hexdigest()

def prepare():
    reduced,full,pins=parents()
    _,packet,prior_pins=archive.load(prior.PACKET,helper,pin=prior.PIN,version=prior.VERSION,
        labels=('observations','builds','objects'),packager='package_role_full52_rank_profile_study1.py.txt')
    observations=packet['observations']
    raw=observations['normal/result.json']
    need(raw==observations['optimized/result.json'] and digest(raw)==prior.REPORT,
         'board-blind exact prior full52 profile packet')
    prior_report=helper.decode(raw)
    processes,_=helper.process_receipts(observations)
    held={}
    for index,row in enumerate(prior_report['query_censuses']):
        first,second,prefix=row['key'];prefix=tuple(prefix);hands=tuple(map(tuple,row['hands']))
        label=f'query-{index:03}'
        original=observations[f'normal/{label}/stdout.bin']
        need(original==observations[f'optimized/{label}/stdout.bin'] and
             json.loads(original)==native_expected(hands,prefix,row) and
             all(processes[f'{mode}/{label}']['exit']==0 for mode in ('normal','optimized'))
             and digest(original)==row['literal_stdout_sha256'],
             'board-blind exact archived independently validated rank query')
        held[first,second,prefix]=row
    parent=helper.decode(full['normal/result.json'])
    game=Game52()
    plans=[]
    for index in range(3):
        name=f'seed{index}'
        raw=full[f'normal/{name}/stdout.bin']
        need(raw==full[f'optimized/{name}/stdout.bin']==full[f'normal/{name}-storage/wire.bin']
             and digest(raw)==parent['training'][index]['native_sha256'],
             'board-blind exact saved native wire')
        reader=Reader(raw,forecast()['output_disk_bytes'])
        reader.magic(b'OPLR9E12');reader.words(20);reader.take(32)
        for epoch in range(1,EPOCHS+1):take_world(reader,epoch)
        state,checkpoint=state_image(reader);policy=policy_image(state)
        need(digest(checkpoint)==parent['training'][index]['canonical_state_sha256']
             and digest(policy)==parent['training'][index]['policy_sha256'],
             'board-blind exact saved state and policy')
        for kind in KINDS:
            grid,_=sparse_grid(policy,kind,game)
            profile=next(row for row in prior_report['profile_values'] if row['seed_index']==index and row['kind']==kind)
            need(profile['policy_sha256']==digest(policy),'board-blind exact same policy profile value')
            for target in (0,1):
                queries,denom,receipt=plan(game,FULL52,grid,target)
                need(denom==profile['denominator'],'board-blind unchanged global chance/value denominator')
                # A complete leaf-query hash binds each own-holding,
                # betting occurrence, pair and sorted rank key and integer.
                mark=digest(json.dumps([[list(k),list(v)] for k,v in queries.items()],separators=(',',':')).encode())
                plans.append((index,kind,target,digest(policy),Fraction(profile['profile_sb']),queries,denom,receipt,mark,grid))
    return reduced,game,plans,held,{**pins,'full52_rank_profile_study':list(prior.PIN)}

def rank_keys(queries):
    return {(first,second,prefix) for (_,_,first,second,prefix),(_,showdown) in queries.items() if showdown}

def synthetic():
    game=Game('expanded');deck=tuple(c for c in DECK if c!=35)
    paths=game.occurrences;nodes=game.nodes;children=game.children
    parents={child:(i,a) for i,edges in enumerate(children) for a,child in enumerate(edges)}
    first,second,_=game.pairs[0]
    choices=(first,second)
    hands=(game.ranges[0][first][0],game.ranges[1][second][0])
    board=tuple(c for c in deck if c not in (*hands[0],*hands[1]))[:5]
    # A path to a river decision with interacting preflop/flop/turn rows.
    path=next(i for i,node_id in enumerate(paths) if nodes[node_id].phase=='decision' and nodes[node_id].street==5)
    chain=[]
    at=path
    while at:
        parent,action=parents[at]
        if nodes[paths[parent]].phase=='decision':chain.append((parent,action))
        at=parent
    def row(at,public,action):
        node=nodes[paths[at]];actor=node.state.player
        return (actor,choices[actor],ordinal(at,public)),tuple(Q if i==action else 0 for i in range(len(children[at])))
    grid=dict(row(p,board[:nodes[paths[p]].street],a) for p,a in chain)
    grid.update((row(path,board,0),row(path,(*board[:3],board[4],board[3]),1)))
    dead=dict(grid)
    root_action=next(a for p,a in chain if p==0)
    dead.update((row(0,(),(root_action+1)%len(children[0])),))
    results=[]
    for label,g in (('nested-and-swapped-river',grid),('changed-root-zero-reach',dead)):
        for target in (0,1):
            actual=evaluate(game,deck,g,target)
            literal_value=literal(game,deck,g,target)
            witness_value=literal(game,deck,g,target,actual['witnesses'])
            need(actual['value']==literal_value==witness_value,
                 'board-blind exact independent ordered-world and chosen witness '+label)
            # The card-blind maximization must dominate legal named fixed rules.
            fixed=[]
            for rule in ('first','last','holding_parity'):
                value=fixed_response(game,deck,g,target,rule)['response_value']
                need(actual['value']>=value,'board-blind dominates fixed response')
                fixed.append([rule,str(value)])
            refusals=[]
            key=next(iter(actual['witnesses']))
            for bad,description in ((*key,1),'hidden-opponent-holding'),((*key,board),'future-card-board'):
                corrupted=dict(actual['witnesses'])
                corrupted[bad]=corrupted.pop(key)
                try:validate_witness(game,target,corrupted)
                except ValueError as error:refusals.append([description,str(error)])
                else:raise ValueError('illegal hidden-information witness admitted')
            results.append({'case':label,'target':target,'value':str(actual['value']),
                            'literal_witness_value':str(witness_value),'fixed_response_values':fixed,
                            'illegal_key_refusals':refusals,
                            'maxima':actual['maxima'],'empty_reach_subtrees':actual['empty_reach_subtrees'],
                            'peak_prefix_terms':actual['peak_prefix_terms'],'prefix_tests':actual['prefix_tests']})
    need(any(row['empty_reach_subtrees']>0 for row in results),'board-blind distinguishes zero reach')
    return results

def reduced_checks(reduced):
    game=Game('expanded')
    old=helper.decode(reduced['quality-normal/result.json'])
    results=[]
    values={}
    for index in range(3):
        policy=reduced[f'quality-normal/policy-{index}.json']
        for kind in KINDS:
            ref=next(r for r in old['results'] if r['seed_index']==index and r['kind']==kind)
            need(ref['policy_sha256']==digest(policy),'board-blind reduced original policy')
            grid,_=sparse_grid(policy,kind,game)
            exact_br=list(map(Fraction,ref['quality']['best_responses']))
            bounded=[]
            for target in (0,1):
                queries,denom,receipt=plan(game,DECK,grid,target)
                for key in rank_keys(queries)-values.keys():
                    i,j,prefix=key
                    hands=(game.ranges[0][i][0],game.ranges[1][j][0])
                    row=census(DECK,hands,prefix)
                    independent=literal_rank(DECK,hands,prefix)
                    need((row['wins'],row['ties'],row['losses'])==
                         (independent[1],independent[0],independent[-1]),'board-blind reduced literal rank parity')
                    values[key]=row
                actual=contract(game,DECK,target,queries,denom,values)
                need(actual['value']<=exact_br[target],'restricted lower bound below exact legal reduced BR')
                bounded.append(str(actual['value']))
            results.append({'seed_index':index,'kind':kind,'restricted':bounded,
                            'exact_legal':list(map(str,exact_br))})
    return {'profiles':results,'unique_rank_queries':len(values)}

def full_study(observe):
    reduced,game,plans,held,pins=prepare()
    union=sorted(set().union(*(rank_keys(q) for _,_,_,_,_,q,_,_,_,_ in plans)))
    new=sorted(set(union)-held.keys())
    # The named union is prospectively inspected before an actual run.
    need(len(union)==108 and len(new)==34 and sum(not key[2] for key in union)==7
         and {n:sum(len(key[2])==n for key in new) for n in (0,3,4,5)}=={0:0,3:24,4:7,5:3},
         'board-blind closed independently verified new prefix inventory')
    values={};censuses=[]
    for index,key in enumerate(union):
        i,j,prefix=key;hands=(game.ranges[0][i][0],game.ranges[1][j][0])
        result=census(FULL52,hands,prefix)
        if key in held:
            need(all(result[k]==held[key][k] for k in result),
                 'board-blind reused exact matched native rank census')
            mark=held[key]['literal_stdout_sha256']
            source='archived'
        else:
            mark=native_compare(observe,f'new-query-{new.index(key):03}',hands,prefix,result)
            source='new-native'
        values[key]=result
        censuses.append({'key':[i,j,list(prefix)],'source':source,'literal_stdout_sha256':mark,**result})
    rows=[]
    bounds=[]
    for index,kind,target,p,profile,queries,denom,receipt,mark,grid in plans:
        actual=contract(game,FULL52,target,queries,denom,values)
        # Independently contract the chosen witness by the profile
        # telescoping route, with deterministic target choices included in
        # actual prior reach and default successor coefficients.
        wq,wd,wr=witness_plan(game,FULL52,grid,target,'witness',actual['witnesses'])
        need(wd==denom,'board-blind witness independent denominator')
        witness_numerator=0
        for key,(fold,showdown) in wq.items():
            n=len(key[2]);count=comb(48-n,5-n)*{0:20,3:2,4:1,5:1}[n]
            sign=values[key]['ordered_sign_sum'] if showdown else 0
            witness_numerator+=fold*count+showdown*sign
        oriented=witness_numerator if target==0 else -witness_numerator
        need(oriented==actual['numerator'],'board-blind independent complete sparse-profile witness value')
        # Same orientation as the independent full legal BR certificates.
        current=profile if target==0 else -profile
        lower_gain=max(Fraction(0),actual['value']-current)
        rows.append({'seed_index':index,'kind':kind,'target':target,'policy_sha256':p,
                     'profile_sb':str(profile),'restricted_response':str(actual['value']),
                     'restricted_response_bb':float(actual['value']),'gain_lower_bound':str(lower_gain),
                      'numerator':actual['numerator'],'denominator':denom,'own_holding_numerators':actual['own_holding_numerators'],
                     'independent_witness_numerator':oriented,'independent_witness_query_count':len(wq),
                     'independent_witness_receipt':wr,
                     'witnesses':[[own,path,action] for (own,path),action in sorted(actual['witnesses'].items())],
                     'witness_maxima':actual['maxima'],'query_plan_sha256':mark,**receipt})
    for index in range(3):
        for kind in KINDS:
            pair=[r for r in rows if r['seed_index']==index and r['kind']==kind]
            need(len(pair)==2 and pair[0]['target']==0 and pair[1]['target']==1,'board-blind two oriented legal responses')
            gains=[Fraction(r['gain_lower_bound']) for r in pair]
            value=sum(gains)/2
            bounds.append({'seed_index':index,'kind':kind,'lower_bound':str(value),'lower_bound_bb':float(value),
                           'target_bb':str(TARGET),'exact_miss_proved':value>TARGET})
    return {'status':'verified-full52-board-blind-response-lower-bounds',
            'parents':pins,'rank_censuses':censuses,'unique_rank_queries':len(union),'new_native_queries':len(new),
            'reused_native_rank_queries':len(union)-len(new),'responses':rows,'exploitability_lower_bounds':bounds,
            'reduced_exact_upper_controls':reduced_checks(reduced),'synthetic':synthetic(),
            'full52_profile_value_evaluated':True,'full52_best_response_evaluated':False,
            'exploitability_exact':False,'quality_pass_claim':False,'full_nlhe_quality_claim':False}

if __name__=='__main__':
    _,game,plans,held,_=prepare()
    union=set().union(*(rank_keys(q) for _,_,_,_,_,q,_,_,_,_ in plans))
    new=union-held.keys()
    print('rank queries',len(union),'new',len(new),'prefix counts',
          {n:sum(len(key[2])==n for key in new) for n in (0,3,4,5)})
