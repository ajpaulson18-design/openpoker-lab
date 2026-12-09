"""Prospective perfect-recall restricted policy sharing on the fixed proof11 game.

The physical world, payoff, action sequence and full visible information BR
remain unchanged. The shared actor rows are deliberately a strict restricted
policy class, not an exact quotient or a native admission.
"""
from collections import Counter,OrderedDict
from fractions import Fraction as F
from hashlib import sha256
from itertools import product
from types import FunctionType
import json

from scripts import joint_evidence_archive as archive
from scripts import replay_joint_two_epoch_packet as helper
from scripts import replay_role_proof11_expanded_native_quality as parent
from scripts.preflop_validation import independent_rank
from tests.full_deck_public_chance_reference import card_name
from tests.role_proof11_expanded_sampled_reference import Fixture,TraceExpanded
from tests.role_proof11_sampled_reference import DECK,EPOCHS,SEEDS,policy_image
from tests.role_proof11_factored_quality_reference import scalar_part,combine,PHASES
from tests.role_proof11_factored_literal_crosscheck import literal_part
from tests.role_proof9_budget32_reference import forecast
from tests.opponent_role_epoch_reference import allocate,uniform
from tests.virtual_role_walk_reference import D,Q,need,scaled

MODES=('physical','board-blind','rank-history')
DEPTHS=(0,3,4,5)
CARD_IDS={card_name(c):c for c in DECK}
HISTORY_CACHE_CAP=4096
# Six physical own holdings, each with at most C(9,3)*6*5 river carriers.
FEATURE_CACHE_CAP=6*(1+84+504+2520)


def digest(raw):
    return sha256(raw).hexdigest()


def encode(obj):
    return (json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n').encode()


class CarrierMap:
    """A stored key includes literal betting occurrence and complete feature recall."""
    def __init__(self,fixture,mode):
        need(mode in MODES,'shared proof11 named representation')
        self.fixture=fixture
        self.game=fixture.game
        self.mode=mode
        self.rank_cache={}
        self.history_cache=OrderedDict()
        self.peak_history_cache=0
        # Independently derive complete generic action/reveal occurrence
        # routes. Keep exactly the 1,105 public template occurrences; no
        # expanded visible row map.
        routes=[None]*len(self.game.occurrences)
        routes[0]=()
        self.routes={}
        for occurrence,node_id in enumerate(self.game.occurrences):
            path=routes[occurrence]
            need(path is not None and path not in self.routes,'shared unique complete generic route')
            self.routes[path]=occurrence
            node=self.game.nodes[node_id]
            for i,child in enumerate(self.game.children[occurrence]):
                token=( {3:'flop@',4:'turn@',5:'river@'}[node.state.board_length]
                       if node.phase=='reveal' else node.edges[i].token )
                need(routes[child] is None,'shared one literal parent')
                routes[child]=(*path,token)
        need(len(self.routes)==1105,'shared complete generic occurrence inventory')

    def feature(self,actor,holding,visible):
        if self.mode=='physical':
            return visible
        if self.mode=='board-blind':
            return ()
        cache=(actor,holding,visible)
        if cache not in self.rank_cache:
            if not visible:
                features=()
            else:
                own=self.fixture.holdings[actor][holding]
                features=tuple(independent_rank(tuple(card_name(c) for c in (*own,*visible[:d])))[0]
                               for d in (3,4,5) if d<=len(visible))
            need(all(0<=v<=8 for v in features),'shared exact visible rank category')
            need(len(self.rank_cache)<FEATURE_CACHE_CAP,
                 'shared bounded visible feature cache')
            self.rank_cache[cache]=features
        return self.rank_cache[cache]

    def packed(self,key):
        actor,holding,ordinal=key
        occurrence,depth=ordinal>>33,(ordinal>>30)&7
        need(depth in DEPTHS and occurrence<len(self.game.occurrences),'shared packed visible extent')
        if self.mode=='board-blind':
            return actor,holding,occurrence,()
        visible=tuple((ordinal>>(6*i))&63 for i in range(depth))
        return actor,holding,occurrence,self.feature(actor,holding,visible)

    def literal(self,key):
        if key not in self.history_cache:
            actor,holding,history=key
            generic=[]
            visible=()
            for token in history:
                reveal=next((label for label in ('flop@','turn@','river@') if token.startswith(label)),None)
                if reveal is None:
                    generic.append(token)
                    continue
                depth={'flop@':3,'turn@':4,'river@':5}[reveal]
                need((len(visible),depth) in ((0,3),(3,4),(4,5)),'shared exact ordered reveal event')
                cards=token[len(reveal):]
                need(len(cards)==(6 if depth==3 else 2),'shared exact reveal token extent')
                visible+=tuple(CARD_IDS[cards[i:i+2]] for i in range(0,len(cards),2))
                need(len(visible)==depth,'shared literal feature history')
                generic.append(reveal)
            occurrence=self.routes[tuple(generic)]
            node=self.game.nodes[self.game.occurrences[occurrence]]
            own=self.fixture.holdings[actor][holding]
            need(node.phase=='decision' and node.street==len(visible) and node.state.player==actor and
                 len(set((*own,*visible)))==2+len(visible) and tuple(sorted(visible[:3]))==visible[:3],
                 'shared legal own-information observation')
            if len(self.history_cache)==HISTORY_CACHE_CAP:
                self.history_cache.popitem(last=False)
            self.history_cache[key]=(actor,holding,occurrence,self.feature(actor,holding,visible))
            self.peak_history_cache=max(self.peak_history_cache,len(self.history_cache))
        self.history_cache.move_to_end(key)
        return self.history_cache[key]


class Lift:
    def __init__(self,grid,key):
        self.grid,self.key=grid,key

    def get(self,physical,default=None):
        return self.grid.get(self.key(physical),default)

    def __len__(self):
        return len(self.grid)


def shared_policy(state,mode):
    rows=[]
    for key,(r,a) in sorted(state.items()):
        actor,holding,occurrence,features=key
        rows.append([[actor,holding,occurrence,list(features)],list(r),list(a),list(allocate(r)),list(allocate(a))])
    return encode({'schema':'proof11-restricted-visible-policy-v1','mode':mode,'epoch':EPOCHS,
                   'implicit_default':'uniform-Q52','rows':rows})


def train(seed,fixture,mode):
    mapping=CarrierMap(fixture,mode)
    trace=TraceExpanded(seed,fixture)
    state={}
    shapes={}
    physical_rows=set()
    raw_records=[]
    totals=Counter()
    seen_by_street=Counter()
    retained_hits=Counter()
    quota=forecast()['quotas']
    first_excess=None
    for epoch in range(EPOCHS):
        prior=dict(state)
        world=trace.sample(epoch)
        frozen={k:tuple(allocate(r)) for k,(r,_) in prior.items()}
        samples=tuple(trace.transcript(world,t,epoch,Lift(frozen,mapping.literal)) for t in (0,1))
        observed={}
        pending={}
        visits=Counter(encounters=sum(len(s['observed']) for s in samples))
        for sample in samples:
            for literal,data in sample['observed'].items():
                need(literal not in observed or observed[literal]==data,'shared same frozen physical row')
                observed[literal]=data
        for literal,(meta,units) in sorted(observed.items()):
            actor,holding,ordinal,source,k=meta
            physical=meta[:3]
            _,actual_source,actual_actions=fixture.game.compact_key(ordinal,actor,holding)
            physical_literal,s2,k2=fixture.compact_key(ordinal,actor,holding)
            key=mapping.packed(physical)
            need(physical_literal==literal and (source,k)==(actual_source,actual_actions)==(s2,k2)
                 and key==mapping.literal(literal) and key not in pending,
                 'shared independent literal/packed maps with no within-world collision')
            node=fixture.game.nodes[source]
            need(shapes.setdefault(key,(source,k))==(source,k) and node.street==(ordinal>>30)&7,
                 'shared exact action menu/occurrence identity')
            physical_rows.add(physical)
            rr=tuple(scaled(x,D) for x in samples[actor]['regrets'].get(literal,())) or (0,)*k
            aa=tuple(scaled(x,Q) for x in samples[1-actor]['averages'].get(literal,())) or (0,)*k
            need(units==frozen.get(key,uniform(k)) and sum(r*u for r,u in zip(rr,units))==0 and
                 (not any(aa) or tuple(aa)==tuple(units)),'shared exact frozen centered sampled update')
            need(key not in prior or len(prior[key][0])==k,'shared stable numerical width')
            old_r,old_a=prior.get(key,((0,)*k,(0,)*k))
            r=tuple(a+b for a,b in zip(old_r,rr))
            a=tuple(x+y for x,y in zip(old_a,aa))
            need(all(abs(x)<=16*(epoch+1)*D for x in r) and sum(a)<=(epoch+1)*Q and all(x>=0 for x in a),
                 'shared unchanged cumulative exact width')
            trace.meter.charge('shared_proof11_state',64*k+64*k*k)
            trace.meter._reserve((704,704,1408,1408,1408,1408,704,704)*4,'shared exact stage')
            pending[key]=(r,a)
            seen_by_street[node.street]+=1
            retained_hits[node.street]+=int(key in prior)
            visits['rows']+=1
            visits['slots']+=k
            visits['quantized']+=int(any(rr))
            raw_records.append((epoch+1,meta,key,units,rr,aa))
        for key,(r,a) in pending.items():
            if any(r) or any(a):
                state[key]=r,a
            else:
                need(key not in state,'shared retained nonzero state does not vanish')
        totals.update(visits)
        if first_excess is None and any(totals[k]>limit for k,limit in quota.items()):
            first_excess={'epoch':epoch+1,'exceeded':[k for k,limit in quota.items() if totals[k]>limit],
                          'totals':dict(totals)}
        need(len(pending)<=203 and visits['slots']<=546,'shared literal maximum distinct world rows')
        if epoch==0:
            need(len(state)<=len(physical_rows),'shared first update transmits all distinct physical rows')
        yield_world=(world.private_ticket,world.board_rank,tuple(world.holding_indices),tuple(world.board),world.showdown_sign)
        if epoch==0:
            worlds=[]
        worlds.append(yield_world)
    if mode=='physical':
        physical={}
        for key,(r,a) in state.items():
            actor,holding,occurrence,visible=key
            ordinal=(occurrence<<33)|(len(visible)<<30)|sum(c<<(6*i) for i,c in enumerate(visible))
            source,k=shapes[key]
            public=(actor,holding,ordinal)
            physical[public]=((*public,source,k),r,a,tuple(allocate(r)))
        wire=policy_image(physical)
    else:
        wire=shared_policy(state,mode)
    return {'mode':mode,'physical_worlds':worlds,'complete_update_sha256':digest(encode(raw_records)),'raw_updates':raw_records,
            'observed_physical_rows':len(physical_rows),'observed_shared_rows':len(shapes),
            'retained_rows':len(state),'retained_slots':sum(len(r) for r,_ in state.values()),
            'visits':dict(totals),'visits_by_street':dict(seen_by_street),
            'prior_retained_hits_by_street':dict(retained_hits),'first_quota_excess':first_excess,
            'policy_sha256':digest(wire),'rank_feature_cached':len(mapping.rank_cache),'peak_literal_cache_entries':mapping.peak_history_cache,
            'quality_evaluated':False},state,wire


def quality(fixture,mode,state,wire,*,literal_crosscheck=False,progress=lambda _msg:None):
    mapping=CarrierMap(fixture,mode)
    results={}
    for kind in ('current','average'):
        grid={k:tuple(allocate(r if kind=='current' else a)) for k,(r,a) in state.items()}
        slots=sum(map(len,grid.values()))
        def supply(policy,requested,game):
            need(policy==wire and requested==kind,'shared immutable exact saved evaluation input')
            return Lift(grid,mapping.packed),slots
        evaluate=FunctionType(scalar_part.__code__,{**scalar_part.__globals__,'sparse_grid':supply})
        parts={}
        controls=0
        for phase in PHASES:
            seat=1 if phase=='br1' else 0
            rows=[]
            for holding in range(len(fixture.game.ranges[seat])):
                part=evaluate(wire,kind,'expanded',phase,holding)
                rows.append(part)
                progress(f'{kind}-{phase}-{holding}-packed')
                if literal_crosscheck and kind=='average':
                    def supply_literal(policy,requested,game):
                        need(policy==wire and requested==kind,'shared literal saved evaluation input')
                        return Lift(grid,mapping.literal),slots
                    check=FunctionType(literal_part.__code__,{**literal_part.__globals__,'sparse_grid':supply_literal})
                    literal=check(wire,kind,phase,holding)
                    need(literal['numerator']==part['numerator'],'shared packed/full-literally visible BR equality')
                    controls+=1
                    progress(f'{kind}-{phase}-{holding}-literal')
            parts[phase]=rows
        results[kind]={'quality':combine(wire,kind,fixture.game,parts),'parts':parts,
                       'independent_literal_scalar_crosschecks':controls}
    return results


def expectation_controls():
    # Exact small chance/hidden-observation example. Three physical states
    # intentionally share one target row, but have distinct chance mass,
    # opponent entry probabilities and terminal action utilities. Enumerate
    # every joint chance/opponent branch independently of the pooled
    # counterfactual sum. No multiplier for the number of concrete members.
    payoffs=((F(1),F(-2)),(F(-3,2),F(4)),(F(0),F(3,2)))
    chance=(F(1,6),F(1,3),F(1,2))
    controls=0
    wrong_unweighted=0
    for p in (F(0),F(1,4),F(1,2),F(1)):
        for enters in product((F(0),F(1,3),F(1)),repeat=3):
            mix=(p,1-p)
            literal=tuple(sum(c*e*(u[a]-sum(x*v for x,v in zip(mix,u)))
                              for c,e,u in zip(chance,enters,payoffs)) for a in (0,1))
            expected=[F(0),F(0)]
            for i,c in enumerate(chance):
                for enter in (False,True):
                    mass=c*(enters[i] if enter else 1-enters[i])
                    if enter:
                        for a in (0,1):
                            expected[a]+=mass*(payoffs[i][a]-sum(m*v for m,v in zip(mix,payoffs[i])))
            need(tuple(expected)==literal and sum(x*y for x,y in zip(literal,mix))==0,
                 'shared independent pooled sampled-regret exact expectation')
            incorrect=tuple(sum(e*(u[a]-sum(x*v for x,v in zip(mix,u)))
                                for e,u in zip(enters,payoffs)) for a in (0,1))
            wrong_unweighted+=int(incorrect!=literal)
            controls+=1
    need(wrong_unweighted>0,'shared chance weight omission mutation differs')
    return {'exact_regret_expectation_cases':controls,'unweighted_counterexamples':wrong_unweighted}


def feature_controls(fixture):
    rank=CarrierMap(fixture,'rank-history')
    blind=CarrierMap(fixture,'board-blind')
    prefixes=0
    omission=None
    recall=None
    for seat in (0,1):
        for holding in range(len(fixture.game.ranges[seat])):
            pairs,admission=fixture.game.partition('br0' if seat==0 else 'br1',holding)
            worlds,_=fixture.game.worlds(pairs,admission)
            current_only={}
            previous=None
            for (holdings,public,_),weight in worlds:
                need(weight>0 and holdings[seat]==holding,'shared exact legal feature control world')
                board=tuple((public>>(6*i))&63 for i in range(5))
                seq=rank.feature(seat,holding,board)
                for depth in DEPTHS:
                    visible=board[:depth]
                    features=rank.feature(seat,holding,visible)
                    need(features==seq[:max(0,depth-2)] and not blind.feature(seat,holding,visible),
                         'shared exact nested prefix and no future-dependent feature')
                    prefixes+=1
                    if len(features)>1:
                        key=(depth,features[-1])
                        seen=current_only.setdefault(key,(visible,features))
                        if recall is None and seen[1]!=features:
                            recall={'seat':seat,'holding':holding,'depth':depth,
                                    'first_visible':seen[0],'second_visible':visible,
                                    'first_feature_history':seen[1],'second_feature_history':features}
                if previous is not None and previous!=board and omission is None:
                    omission={'seat':seat,'holding':holding,'first_board':previous,'second_board':board}
                previous=board
    need(recall is not None and omission is not None,'shared abstraction collision and recall controls')
    return {'legal_prefix_checks':prefixes,'current_category_only_would_merge_distinct_past_features':recall,
            'board_blind_intentionally_ignores_different_public_boards':omission,
            'hidden_future_excluded':True,'complete_betting_history_preserved':True}


def pinned():
    _,packet,_=archive.load(parent.PACKET,helper,pin=parent.PIN,version=parent.VERSION,
        labels=('observations','builds','objects'),packager='package_role_proof11_expanded_native_quality2.py.txt')
    files=packet['observations']
    raw=files['quality-normal/result.json']
    need(raw==files['quality-optimized/result.json'],'shared pinned paired independent physical quality parent')
    quality_report=helper.decode(raw)
    candidates=[]
    for index in range(3):
        policy=files[f'normal/seed{index}/policy.json']
        need(policy==files[f'optimized/seed{index}/policy.json']==files[f'quality-normal/policy-{index}.json'],
             'shared pinned paired independent actual physical seed policy')
        rows={x['kind']:x['quality'] for x in quality_report['results'] if x['seed_index']==index}
        need(set(rows)=={'current','average'},'shared complete paired exact physical quality')
        candidates.append((policy,rows))
    return candidates,digest(raw)


def report(progress=lambda _msg:None):
    fixture=Fixture()
    physical,parent_pin=pinned()
    observations=[]
    for index,seed in enumerate(SEEDS):
        anchor=None
        for mode in MODES:
            result,state,wire=train(seed,fixture,mode)
            progress(f'seed{index}-{mode}-training')
            if mode=='physical':
                need(wire==physical[index][0],'shared independent exact physical baseline reconstructs actual native policy')
                anchor=result['physical_worlds']
                result['quality']={kind:{'quality':values,'pinned_actual_native_quality':True}
                                   for kind,values in physical[index][1].items()}
            else:
                need(result['physical_worlds']==anchor,'shared all modes use exact same physical world stream')
                result['quality']=quality(fixture,mode,state,wire,literal_crosscheck=index==0,
                    progress=lambda label:progress(f'seed{index}-{mode}-{label}'))
            result['quality_evaluated']=True
            result['seed_index']=index
            result['retained_policy']=json.loads(wire)
            observations.append(result)
    return {'scope':'prospective restricted policy sharing, same proof11 weighted game and full visible best responses',
            'status':'verified-prospective-proof11-shared-policy-variants','quality_evaluated':True,
            'native_calls':0,'native_admission_verified':False,'full_game_equivalence_claim':False,
            'epochs':EPOCHS,'paired_actual_native_quality_report_sha256':parent_pin,
            'feature_controls':feature_controls(fixture),'expectation_controls':expectation_controls(),
            'history_cache_cap':HISTORY_CACHE_CAP,
            'visible_feature_cache_cap':FEATURE_CACHE_CAP,
            'upper_full52_board_blind_rows':169*434,
            'upper_full52_nested_rank_category_rows':169*(6+32*9+116*81+280*729),
            'observations':observations}
