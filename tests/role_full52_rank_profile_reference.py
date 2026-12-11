"""Full52 saved-profile value from sparse corrections and exact rank-pattern counts.

The original native literal rank census enumerates one bounded physical
pair/prefix per process solely as an independent validation oracle.
No unrestricted whole-game expansion or best-response evaluation occurs.
"""
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
from math import comb
from random import Random
import json

from scripts import joint_evidence_archive as archive
from scripts import replay_joint_two_epoch_packet as helper
from scripts import replay_role_sparse_profile_study as prior
from tests.role_sparse_profile_study_reference import parents, Game52
from tests.role_sparse_profile_correction_reference import plan
from tests.role_rank_pattern_census_reference import census, literal
from tests.role_proof11_factored_quality_reference import Game
from tests.role_proof11_quality_phase_reference import sparse_grid, KINDS
from tests.role_proof11_sampled_reference import DECK, EPOCHS, policy_image
from tests.role_proof9_budget32_wire_reference import state_image
from tests.role_checkpoint_continuous_reference import take_world
from tests.full_deck_public_chance_reference import FULL52
from tests.role_full52_native_wire_reference import forecast
from tests.virtual_role_walk_wire_reference import Reader
from tests.virtual_role_walk_reference import need

PROTOCOL='OPENPOKER_FULL52_LITERAL_RANK_CENSUS_V1'
REFUSAL='FULL52_LITERAL_RANK_CENSUS_REFUSAL '
MULTIPLICITY={0:20,3:2,4:1,5:1}

def digest(raw):return sha256(raw).hexdigest()

def request(hands,prefix):
    return (' '.join([PROTOCOL,*map(str,(*hands[0],*hands[1],len(prefix),*prefix))])+'\n').encode()

def prepare():
    reduced,full,pins=parents()
    _,packet,prior_pins=archive.load(prior.PACKET,helper,pin=prior.PIN,version=prior.VERSION,
        labels=('observations','builds','objects'),packager='package_role_sparse_profile_study1.py.txt')
    old=packet['observations']['normal/result.json']
    need(old==packet['observations']['optimized/result.json'] and digest(old)==prior.REPORT,
         'rank study exact original paired query plan')
    projection=helper.decode(old)
    result_full=helper.decode(full['normal/result.json'])
    need(full['normal/result.json']==full['optimized/result.json'],'rank study verified full52 saved parents')
    game=Game52()
    plans=[]
    for index in range(3):
        label=f'seed{index}'
        raw=full[f'normal/{label}/stdout.bin']
        need(raw==full[f'optimized/{label}/stdout.bin']==full[f'normal/{label}-storage/wire.bin']
             ==full[f'optimized/{label}-storage/wire.bin'] and digest(raw)==result_full['training'][index]['native_sha256'],
             'rank study exact paired full52 native wire')
        reader=Reader(raw,forecast()['output_disk_bytes'])
        reader.magic(b'OPLR9E12');reader.words(20);reader.take(32)
        for epoch in range(1,EPOCHS+1):take_world(reader,epoch)
        state,checkpoint=state_image(reader);policy=policy_image(state)
        need(digest(checkpoint)==result_full['training'][index]['canonical_state_sha256']
             and digest(policy)==result_full['training'][index]['policy_sha256'],
             'rank study independently extracted exact native checkpoint policy')
        for kind in KINDS:
            grid,slots=sparse_grid(policy,kind,game)
            queries,denom,receipt=plan(game,FULL52,grid)
            mark=digest(json.dumps([[list(k),list(v)] for k,v in queries.items()],separators=(',',':')).encode())
            expected=next(x for x in projection['full52_actual_saved_policy_query_plans']
                          if x['seed_index']==index and x['kind']==kind)
            need(expected['query_plan_sha256']==mark and expected['policy_sha256']==digest(policy)
                 and expected['denominator']==denom and expected['saved_slots']==slots
                 and all(expected[k]==v for k,v in json.loads(json.dumps(receipt)).items()),
                 'rank study exact original sparse query coefficients and count')
            plans.append((index,kind,digest(policy),queries,denom,mark))
    return reduced,game,plans,{**pins,'sparse_profile_study':list(prior.PIN)}

def candidate_control(deck,hands,prefix):
    results=census(deck,hands,prefix)
    expect=literal(deck,hands,prefix)
    need((results['wins'],results['ties'],results['losses'])==(expect[1],expect[0],expect[-1]),
         'rank pattern exact independent literal comparison')
    return results

def native_expected(hands,prefix,result):
    return {'protocol':PROTOCOL,'status':'ok','pair':[list(h) for h in hands],'prefix':list(prefix),
            'board_sets':result['unordered_count'],'wins':result['wins'],'ties':result['ties'],
            'losses':result['losses'],'rank_calls':2*result['unordered_count']}

def native_compare(observe,label,hands,prefix,result):
    raw,err=observe(label,request(hands,prefix))
    need(not err and json.loads(raw)==native_expected(hands,prefix,result),
         'rank pattern complete independently native literal census '+label)
    return digest(raw)

def controls(observe):
    # These complete prefixes exercise flush, straight flush, blockers, ties
    # and suit-blind comparison separately from the actual policy queries.
    named=(
        ('mixed-flop',((45,48),(41,44)),(0,17,34)),
        ('flush-flop',((44,48),(45,49)),(0,4,8)),
        ('straight-flush-turn',((16,20),(17,21)),(0,4,8,12)),
        ('board-tie-river',((0,5),(8,13)),(32,36,40,44,48)),
        ('wheel-river',((0,48),(13,33)),(4,8,12,16,29)),
    )
    controls=[]
    for name,hands,prefix in named:
        result=candidate_control(FULL52,hands,prefix)
        mark=native_compare(observe,'control-'+name,hands,prefix,result)
        controls.append({'label':name,'hands':hands,'prefix':prefix,'literal_sha256':mark,**result})
    # Deterministically varied reduced decks and prefixes, entirely literal
    # independent 5-of-7 ranking with no use of the candidate coefficients.
    random=Random(319572)
    count=0;max_patterns=0;signs=set()
    for index in range(72):
        deck=tuple(sorted(random.sample(range(52),9+index%5)))
        private=random.sample(deck,4)
        hands=(tuple(sorted(private[:2])),tuple(sorted(private[2:])))
        available=[c for c in deck if c not in private]
        n=(0,3,4,5)[index%4]
        board=random.sample(available,n)
        prefix=tuple(sorted(board[:3])+board[3:])
        result=candidate_control(deck,hands,prefix)
        signs.update(s for s,k in ((1,'wins'),(0,'ties'),(-1,'losses')) if result[k])
        max_patterns=max(max_patterns,result['rank_patterns'])
        count+=1
    need(signs=={-1,0,1},'rank-pattern varied independent sign coverage')
    good=request(((0,1),(2,3)),(4,5,6))
    malformed=(
        ('wrong-protocol',good.replace(PROTOCOL.encode(),b'BAD'),'protocol identifier'),
        ('private-repeat',request(((0,1),(1,3)),()),'private hands overlap or repeat'),
        ('unsorted-hand',request(((1,0),(2,3)),()),'private hands must be in canonical ascending order'),
        ('bad-prefix-size',request(((0,1),(2,3)),(4,5)),'prefix length must be 0, 3, 4, or 5'),
        ('blocked-prefix',request(((0,1),(2,3)),(0,4,5)),'prefix is blocked or repeats a card'),
        ('repeat-prefix',request(((0,1),(2,3)),(4,4,5)),'prefix is blocked or repeats a card'),
        ('unsorted-flop',request(((0,1),(2,3)),(5,4,6)),'flop prefix must be in canonical ascending order'),
        ('out-of-deck',request(((0,52),(2,3)),()),'private card id'),
        ('short-prefix',good[:-2]+b'\n','incomplete visible prefix'),
        ('extra-token',good[:-1]+b' 7\n','extra request token'),
        ('second-query',good+good,'one query per process'),
        ('overlength',b'A'*257+b'\n','request line exceeds 256 bytes'),
        ('missing-newline',good[:-1],'missing request newline'),
    )
    refused=[]
    for label,data,reason in malformed:
        out,err=observe('reject-'+label,data,2)
        need(not out and err.splitlines()==[(REFUSAL+reason).encode()],'rank native closed frontdoor '+label)
        refused.append({'label':label,'reason':reason})
    return {'native_literal_controls':controls,'reduced_literal_controls':count,
            'reduced_max_rank_patterns':max_patterns,'native_refusals':refused}

def numerator(queries,deck,game,values):
    baseline=correction=0
    for key,(bf,bs,cf,cs) in queries.items():
        if bs or cs:count,sign=values[key]['ordered_count'],values[key]['ordered_sign_sum']
        else:
            length=len(key[2])
            count=comb(len(deck)-4-length,5-length)*MULTIPLICITY[length]
            sign=0
        baseline+=bf*count+bs*sign
        correction+=cf*count+cs*sign
    return baseline,correction

def reduced_profiles(reduced):
    game=Game('expanded')
    old=helper.decode(reduced['quality-normal/result.json'])
    results=[]
    values={}
    for index in range(3):
        policy=reduced[f'quality-normal/policy-{index}.json']
        need(policy==reduced[f'quality-optimized/policy-{index}.json']==reduced[f'normal/seed{index}/policy.json'],
             'rank pattern complete reduced saved policy')
        for kind in KINDS:
            grid,_=sparse_grid(policy,kind,game)
            queries,denom,_=plan(game,DECK,grid)
            for key,(_,bs,_,cs) in queries.items():
                if (bs or cs) and key not in values:
                    i,j,prefix=key
                    hands=(game.ranges[0][i][0],game.ranges[1][j][0])
                    values[key]=candidate_control(DECK,hands,prefix)
            baseline,correction=numerator(queries,DECK,game,values)
            val=Fraction(baseline+correction,denom)
            prior_row=next(r for r in old['results'] if r['seed_index']==index and r['kind']==kind)
            need(digest(policy)==prior_row['policy_sha256'] and val==Fraction(prior_row['quality']['profile_sb']),
                 'rank pattern sparse contraction reproduces original full reduced exact profile')
            results.append({'seed_index':index,'kind':kind,'value':str(val),'policy_sha256':digest(policy)})
    return {'profiles':results,'unique_rank_queries':len(values)}

def matrix(observe):
    reduced,game,plans,pins=prepare()
    union=sorted({key for _,_,_,queries,_,_ in plans for key,(_,bs,_,cs) in queries.items() if bs or cs})
    need(7<=len(union)<=128 and sum(not key[2] for key in union)==7,
         'full52 named finite rank-query inventory')
    control=controls(observe)
    small=reduced_profiles(reduced)
    values={}
    observed=[]
    for index,key in enumerate(union):
        first,second,prefix=key
        hands=(game.ranges[0][first][0],game.ranges[1][second][0])
        result=census(FULL52,hands,prefix)
        mark=native_compare(observe,f'query-{index:03}',hands,prefix,result)
        values[key]=result
        observed.append({'key':[first,second,list(prefix)],'hands':hands,'literal_stdout_sha256':mark,**result})
    profiles=[]
    for index,kind,policy,queries,denom,mark in plans:
        baseline,correction=numerator(queries,FULL52,game,values)
        val=Fraction(baseline+correction,denom)
        need(abs(val)<=8,'rank pattern exact whole-hand scoped profile payoff')
        profiles.append({'seed_index':index,'kind':kind,'policy_sha256':policy,'query_plan_sha256':mark,
            'numerator':baseline+correction,'denominator':denom,'baseline':baseline,'correction':correction,
            'profile_sb':str(val),'profile_bb':str(-val),'profile_sb_bb_units':float(val),
            'best_response_not_evaluated':True})
    counts={k:sum(row[k] for row in observed) for k in ('unordered_count','rank_patterns','pattern_nodes','suit_branches',
            'flush_adjustments','rank_binomial_factors','suit_binomial_factors','rank_only_scores','flush_scores',
            'corrected_board_assignments')}
    counts['native_literal_rank_calls']=2*counts['unordered_count']
    need(counts['rank_only_scores']+counts['flush_scores']<counts['native_literal_rank_calls'],
         'full52 actual rank-pattern score-count saving')
    return {'status':'verified-full52-exact-sparse-profile-rank-pattern-census',
            'parents':pins,'query_censuses':observed,'unique_rank_queries':len(union),
            'counts':counts,'profile_values':profiles,'controls':control,'reduced_exact':small,
            'physical_worlds_materialized':0,'ordered_world_occurrence_walks':0,
            'full52_profile_value_evaluated':True,'best_response_evaluated':False,
            'quality_gate':None,'full_nlhe_quality_claim':False}


if __name__=='__main__':
    _,_,plans,_=prepare()
    union={key for _,_,_,queries,_,_ in plans for key,(_,bs,_,cs) in queries.items() if bs or cs}
    print('rank-query union',len(union), 'root queries',sum(not row[2] for row in union))
