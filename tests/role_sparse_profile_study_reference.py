"""Source-bound profile correction study using actual saved policies.

Only small-card profile arithmetic is executed. Full-deck inputs are parsed
from previously verified native output and used for query geometry, never
for full52 rank enumeration or a best-response/quality claim.
"""
from fractions import Fraction
from hashlib import sha256
from math import comb
import json

from scripts import joint_evidence_archive as archive
from scripts import replay_joint_two_epoch_packet as helper
from scripts import replay_role_proof11_expanded_native_quality as reduced
from scripts import replay_role_full52_sampled_native as full
from scripts.private_support_geometry import geometry
from tests.role_proof11_factored_quality_reference import Game, PARTITION_OVERHEAD
from tests.role_proof11_quality_phase_reference import sparse_grid, KINDS
from tests.role_proof11_sampled_reference import DECK, EPOCHS, OCCURRENCES, QUALITY_BITS, BASE_SOURCE_WORK, policy_image, resource_forecast
from tests.role_proof9_budget32_wire_reference import state_image
from tests.role_checkpoint_continuous_reference import take_world
from tests.full_deck_public_chance_reference import FULL52
from tests.role_full52_sampled_reference import Fixture52
from tests.role_full52_native_wire_reference import forecast as training_forecast
from tests.role_sparse_profile_correction_reference import evaluate, literal, ordinal, plan
from tests.opponent_role_epoch_reference import uniform
from tests.virtual_role_walk_wire_reference import Reader
from tests.virtual_role_walk_reference import need, Q


class Game52(Game):
    def __init__(self):
        super().__init__('expanded')
        self.fixture = Fixture52()

    def compact_key(self, packed, actor, holding):
        _,source,actions = self.fixture.compact_key(packed,actor,holding)
        return (actor,holding,packed),source,actions


def digest(raw): return sha256(raw).hexdigest()


def parents():
    _,a,pins_a=archive.load(reduced.PACKET,helper,pin=reduced.PIN,version=reduced.VERSION,
        labels=('observations','builds','objects'),packager='package_role_proof11_expanded_native_quality2.py.txt')
    _,b,pins_b=archive.load(full.PACKET,helper,pin=full.PIN,version=full.VERSION,
        labels=('observations','builds','objects'),packager='package_role_full52_sampled_native1.py.txt')
    return a['observations'],b['observations'],{'expanded11':list(reduced.PIN),'full52':list(full.PIN)}


def old_projection(census, partition=False):
    """Existing scalar accounting with corrected unordered final-set rank count."""
    w=census['joint_worlds'];rows=census['full_information_rows'];slots=census['full_action_slots']
    ranks=2*census['compatible_pairs']*comb(48,5)
    visits=w*OCCURRENCES
    wire=1024*(EPOCHS*203+1)
    source_work=BASE_SOURCE_WORK+2048*ranks+4096*w
    source_bits=1_000_000_000+4096*ranks+4096*w
    costs={'work':source_work+64*visits+4*rows+4*slots+16*wire,
           'created_bits':source_bits+8*visits*QUALITY_BITS+12*rows*704+8*wire,
           'entries':600_000+64*w+wire+131_072}
    if partition:
        costs={k:v+PARTITION_OVERHEAD[k] for k,v in costs.items()}
    caps=resource_forecast()['caps']
    return {'rank_seven_card_calls':ranks,'world_occurrence_visits':visits,
            'source_work':source_work,'visit_work':64*visits,'reference_cost':costs,
            'unchanged_caps':caps,'fits':{k:costs[k]<=v for k,v in caps.items()},
            'admitted':False}


def synthetic_controls(game):
    deck=tuple(c for c in DECK if c!=35)
    paths,children=game.occurrences,game.children
    parents={child:(i,a) for i,edges in enumerate(children) for a,child in enumerate(edges)}
    root=game.nodes[paths[0]]
    # Select a complete path to one river decision. Use deterministic
    # actual ancestors to create both reachable and unreachable deviations.
    target=next(i for i,node_id in enumerate(paths)
                if game.nodes[node_id].phase=='decision' and game.nodes[node_id].street==5)
    at=target;chain=[]
    while at:
        parent,action=parents[at]
        if game.nodes[paths[parent]].phase=='decision':
            chain.append((parent,action))
        at=parent
    chain.reverse()
    first,second,_=game.pairs[0]
    indices=(first,second)
    hands=(game.ranges[0][first][0],game.ranges[1][second][0])
    board=tuple(c for c in deck if c not in (*hands[0],*hands[1]))[:5]

    def row(path,public,action):
        node=game.nodes[paths[path]]
        actor=node.state.player
        return (actor,indices[actor],ordinal(path,public)),tuple(Q if a==action else 0 for a in range(len(children[path])))
    grid=dict(row(path,board[:game.nodes[paths[path]].street],action) for path,action in chain)
    river_item=row(target,board,0)
    swapped=row(target,(*board[:3],board[4],board[3]),1)
    grid.update((river_item,swapped))
    root_action=chain[0][1]
    other_root=(root_action+1)%len(children[0])
    dead=dict(grid)
    dead.update((row(0,(),other_root),))
    uniform_key=(root.state.player,(indices[root.state.player]+1)%3,ordinal(0,()))
    explicit=dict(grid)
    explicit[uniform_key]=uniform(len(children[0]))
    results=[]
    values={}
    for label,policy in (('uniform',{}),('nested-swapped-river',grid),('zero-ancestor-reach',dead),
                         ('explicit-default',explicit)):
        actual=evaluate(game,deck,policy)
        value=actual['value']
        need(value==literal(game,deck,policy),'exact ordered-world synthetic '+label)
        need(plan(game,deck,policy)==plan(game,deck,dict(reversed(tuple(policy.items())))),
             'exact correction row-order invariance')
        values[label]=value
        results.append({'label':label,**{k:str(v) if isinstance(v,Fraction) else v for k,v in actual.items()}})
    need(values['nested-swapped-river']==values['explicit-default']
         and values['nested-swapped-river']!=values['zero-ancestor-reach']
         and results[2]['zero_reach_pair_rows']>0 and results[3]['explicit_uniform_rows']==1,
         'exact reachable/dead/explicit-default distinguishing controls')
    malformed=[]
    def reject(label,given,reason):
        try:
            plan(game,deck,given)
        except ValueError as error:
            need(reason in str(error),'expected sparse validation '+label)
            malformed.append([label,str(error)])
        else:
            raise ValueError('unexpected sparse validation success '+label)
    good_key,good_units=row(0,(),root_action)
    reject('hidden-unused-bit',{(good_key[0],good_key[1],good_key[2]|1):good_units},'canonical')
    reject('wrong-actor',{(1-good_key[0],good_key[1],good_key[2]):good_units},'row')
    reject('wrong-grid-sum',{good_key:tuple(0 for _ in good_units)},'row')
    # Find a visible row whose own hand is unblocked but every compatible
    # hidden opponent is blocked. Never confuse a zero policy reach with
    # zero physical support.
    from itertools import combinations
    found=None
    for i,node_id in enumerate(paths):
        node=game.nodes[node_id]
        if node.phase!='decision' or node.street!=3:continue
        actor=node.state.player
        for h,(own,_) in enumerate(game.ranges[actor]):
            compatible=[other for other,_ in game.ranges[1-actor] if set(own).isdisjoint(other)]
            for flop in combinations((c for c in deck if c not in own),3):
                if compatible and all(set(flop).intersection(other) for other in compatible):
                    found={(actor,h,ordinal(i,flop)):uniform(len(children[i]))}
                    break
            if found:break
        if found:break
    need(found is not None,'orphan physical control fixture')
    reject('all-hidden-holdings-blocked',found,'board support')
    try:
        evaluate(game,FULL52,{})
    except ValueError as error:
        need('no admitted reference envelope' in str(error),'full52 execution guard')
        malformed.append(['full52-rank-execution',str(error)])
    else:
        raise ValueError('full52 unadmitted execution occurred')
    return {'results':results,'refusals':malformed}


def report():
    a,b,pins=parents()
    game=Game('expanded')
    result_a=helper.decode(a['quality-normal/result.json'])
    result_b=helper.decode(b['normal/result.json'])
    need(a['quality-normal/result.json']==a['quality-optimized/result.json']
         and b['normal/result.json']==b['optimized/result.json'], 'matching original paired policy results')
    verified=[]
    planned=[]
    full_game=Game52()
    for index in range(3):
        policy=a[f'quality-normal/policy-{index}.json']
        need(policy==a[f'quality-optimized/policy-{index}.json']==a[f'normal/seed{index}/policy.json']
             ==a[f'optimized/seed{index}/policy.json'], 'paired expanded actual saved policy')
        for kind in KINDS:
            grid,slots=sparse_grid(policy,kind,game)
            actual=evaluate(game,DECK,grid)
            previous=next(item for item in result_a['results'] if item['seed_index']==index and item['kind']==kind)
            need(previous['policy_sha256']==digest(policy) and actual['value']==Fraction(previous['quality']['profile_sb']),
                 'exact sparse correction matches original independent full profile')
            prior_visits=sum(r['receipt']['world_occurrence_visits'] for r in previous['parts']['profile'])
            prior_rank_calls=sum(r['receipt']['rank_seven_card_calls'] for r in previous['parts']['profile'])
            verified.append({'seed_index':index,'kind':kind,'policy_sha256':digest(policy),'saved_slots':slots,
                'prior_world_occurrence_visits':prior_visits,'prior_rank_calls':prior_rank_calls,
                'prior_quality_gate':previous['quality']['passed_target'],
                **{k:str(v) if isinstance(v,Fraction) else v for k,v in actual.items()}})
        label=f'seed{index}'
        raw=b[f'normal/{label}/stdout.bin']
        need(raw==b[f'optimized/{label}/stdout.bin']==b[f'normal/{label}-storage/wire.bin']
             ==b[f'optimized/{label}-storage/wire.bin']
             and digest(raw)==result_b['training'][index]['native_sha256'], 'paired full52 actual saved wire')
        reader=Reader(raw,training_forecast()['output_disk_bytes'])
        reader.magic(b'OPLR9E12')
        reader.words(20);reader.take(32)
        for epoch in range(1,EPOCHS+1):take_world(reader,epoch)
        state,checkpoint=state_image(reader)
        policy=policy_image(state)
        need(digest(policy)==result_b['training'][index]['policy_sha256']
             and digest(checkpoint)==result_b['training'][index]['canonical_state_sha256'],
             'full52 exact original saved checkpoint and policy')
        for kind in KINDS:
            grid,slots=sparse_grid(policy,kind,full_game)
            queries,denominator,receipt=plan(full_game,FULL52,grid)
            planned.append({'seed_index':index,'kind':kind,'policy_sha256':digest(policy),'saved_slots':slots,
                'query_plan_sha256':digest(json.dumps([[list(k),list(v)] for k,v in queries.items()],
                                                      separators=(',',':')).encode()),
                'denominator':denominator,'executed_rank_calls':0,'profile_value':None,**receipt})
    geo=geometry(FULL52,game.ranges,game.source)
    need((geo['joint_worlds'],geo['full_information_rows'],geo['full_action_slots'])==
         (239722560,34105632242,79465539423), 'exact full52 independent support geometry')
    legacy=old_projection(geo)
    need(legacy['world_occurrence_visits']==264893428800 and
         legacy['reference_cost']=={'work':18438612362756,'created_bits':2052336190462976,'entries':15349627840},
         'corrected full52 old scalar resource forecast')
    partitions=[]
    for seat in (0,1):
        for holding in range(3):
            ranges=list(game.ranges)
            ranges[seat]=(ranges[seat][holding],)
            g=geometry(FULL52,ranges,game.source)
            parts={'seat':seat,'holding':holding,'joint_worlds':g['joint_worlds'],
                   'rows':g['full_information_rows'],'slots':g['full_action_slots'],**old_projection(g,True)}
            need(not any(parts['fits'].values()),'full52 old partition cannot be admitted')
            partitions.append(parts)
    return {'status':'verified-sparse-profile-preserving-correction-and-full52-query-plan',
            'parents':pins,'synthetic':synthetic_controls(game),'expanded11_exact_profiles':verified,
            'full52_geometry':geo,'full52_old_scalar_projection':legacy,'full52_old_partitions':partitions,
            'full52_actual_saved_policy_query_plans':planned,'full52_rank_calls_executed':0,
            'full52_profile_value_evaluated':False,'best_response_evaluated':False,
            'quality_gate':None,'full_nlhe_quality_claim':False,'native_calls':0}


if __name__=='__main__':
    print(json.dumps(report(),indent=2))
