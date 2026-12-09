"""Exact legal fixed-response lower bounds via sparse first-divergence coupling.

No rank query, private-pair table, or full-deck board enumeration is required.
The legal witnesses ignore all cards. Sparse policy deviations are bounded by
their exact chance marginal, baseline betting reach, and signed payoff ranges.
"""
from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from itertools import combinations,permutations
from math import comb
import json

from tests.role_full52_durable_intermediate_reference import pinned
from tests.role_full52_suit_orbit_sampled_reference import FixtureOrbit,SUITS,HOLDING_ROWS
from tests.role_checkpoint_continuous_reference import take_world
from tests.role_proof11_sampled_reference import policy_image
from tests.opponent_role_epoch_reference import allocate,uniform
from tests.virtual_betting_template_reference import build_reference_template
from tests.virtual_frozen_update_reference import _template_case
from tests.virtual_role_walk_reference import Q,need
from tests.virtual_role_walk_wire_reference import Reader

TARGET=F(1,10)
LENGTHS=(0,3,4,5)


def digest(raw):
    return sha256(raw).hexdigest()


def exact_json(value):
    return json.dumps(value,separators=(',',':'),sort_keys=True).encode()


def marginal_probability(deck_size,length):
    """Probability of one specified legal own holding and ordered visible prefix."""
    need(deck_size>=9 and length in LENGTHS,'coupling exact chance marginal domain')
    runouts=comb(deck_size-4,3)*(deck_size-7)*(deck_size-8)
    completions={0:runouts,3:(deck_size-7)*(deck_size-8),4:deck_size-8,5:1}
    physical=F(comb(deck_size-2-length,2)*completions[length],
               comb(deck_size,2)*comb(deck_size-2,2)*runouts)
    count=comb(deck_size,2)
    if length:
        count*=comb(deck_size-2,3)
    if length>=4:
        count*=deck_size-5
    if length==5:
        count*=deck_size-6
    need(physical==F(1,count),'coupling equivalent exact chance marginal counts')
    return physical


def images(hand,board):
    representatives=set()
    stabilizer=0
    for sigma in SUITS:
        def card(c):
            return 4*(c//4)+sigma[c%4]
        image=(tuple(sorted(map(card,hand))),
               tuple(sorted(map(card,board[:3])))+tuple(map(card,board[3:])))
        representatives.add(image)
        stabilizer+=image==(hand,board)
    need(stabilizer>0 and len(representatives)*stabilizer==24 and
         min(representatives)==(hand,board),'coupling exact canonical suit orbit and stabilizer')
    return representatives


class PublicTree:
    def __init__(self):
        template=build_reference_template(_template_case())
        self.nodes=template.nodes
        self.paths=[template.root]
        self.children=[]
        for source in self.paths:
            node=self.nodes[source]
            start=len(self.paths)
            self.children.append(tuple(range(start,start+len(node.edges))))
            self.paths.extend(edge.child for edge in node.edges)
            need(len(self.paths)<=1105,'coupling bounded literal betting tree')
        need(len(self.paths)==1105 and len(self.nodes)==388,'coupling complete shared betting geometry')
        self.payout={}
        for source in set(self.paths):
            node=self.nodes[source]
            if node.phase in ('fold','showdown'):
                stake=min(F.from_float(float(value)) for value in node.state.state.committed)
                need(0<=stake<=8 and (2*stake).denominator==1,'coupling exact terminal stake')
                self.payout[source]=(stake,None if node.phase=='showdown' else
                                     (1 if node.state.winner==0 else -1))

    def response(self,target):
        """Find a legal card-blind response to a uniform policy; record all actions."""
        n=len(self.paths)
        values=[None]*n
        lower=[None]*n
        upper=[None]*n
        choices={}
        for occurrence in range(n-1,-1,-1):
            source=self.paths[occurrence]
            node=self.nodes[source]
            children=self.children[occurrence]
            if node.phase in ('fold','showdown'):
                stake,sign=self.payout[source]
                if sign is None:
                    values[occurrence]=F(0)
                    lower[occurrence],upper[occurrence]=-stake,stake
                else:
                    value=stake*sign*(1 if target==0 else -1)
                    values[occurrence]=lower[occurrence]=upper[occurrence]=value
            elif node.phase=='reveal':
                need(len(children)==1,'coupling single betting reveal occurrence')
                child=children[0]
                values[occurrence]=values[child]
                lower[occurrence],upper[occurrence]=lower[child],upper[child]
            elif node.state.player==target:
                need(node.phase=='decision','coupling legal fixed-response decision')
                action=max(range(len(children)),key=lambda a:values[children[a]])
                choices[occurrence]=action
                child=children[action]
                values[occurrence]=values[child]
                lower[occurrence],upper[occurrence]=lower[child],upper[child]
            else:
                need(node.phase=='decision' and node.state.player==1-target,'coupling uniform opposing decision')
                units=uniform(len(children))
                values[occurrence]=sum(F(unit,Q)*values[child] for unit,child in zip(units,children))
                lower[occurrence]=min(lower[child] for child in children)
                upper[occurrence]=max(upper[child] for child in children)
        # Independent forward evaluation of the complete fixed witness.
        reach=[F(0)]*n
        reach[0]=F(1)
        terminal_mass=F(0)
        forward_value=F(0)
        for occurrence,source in enumerate(self.paths):
            node=self.nodes[source]
            children=self.children[occurrence]
            if node.phase in ('fold','showdown'):
                terminal_mass+=reach[occurrence]
                stake,sign=self.payout[source]
                if sign is not None:
                    forward_value+=reach[occurrence]*stake*sign*(1 if target==0 else -1)
            elif node.phase=='reveal':
                reach[children[0]]=reach[occurrence]
            else:
                units=([Q if a==choices[occurrence] else 0 for a in range(len(children))]
                       if node.state.player==target else uniform(len(children)))
                for child,unit in zip(children,units):
                    reach[child]=reach[occurrence]*F(unit,Q)
        need(terminal_mass==1 and forward_value==values[0] and
             all(a<=v<=b for a,v,b in zip(lower,values,upper)),
             'coupling forward legal witness and backward expected value agree')
        return {'value':values[0],'reach':reach,'lower':lower,'upper':upper,'choices':choices}


def local_errors(default,actual,lower,upper):
    """Upper bound on baseline minus alternative utility at a first mismatch."""
    need(len(default)==len(actual)==len(lower)==len(upper) and sum(default)==sum(actual)==Q and
         all(0<=x<=Q for x in (*default,*actual)) and all(a<=b for a,b in zip(lower,upper)),
         'coupling exact local policy and payoff interval')
    tv=F(sum(abs(a-b) for a,b in zip(default,actual)),2*Q)
    signed=sum(F(max(a-b,0),Q)*hi-F(max(b-a,0),Q)*lo
               for a,b,lo,hi in zip(default,actual,lower,upper))
    directional=max(F(0),signed)
    width=tv*(max(upper)-min(lower))
    need(0<=directional<=width,'coupling directional bound dominates coarse width bound')
    return tv,width,directional


def controls():
    # Literal small-deck physical-world enumeration verifies the marginal for
    # every own-hand/prefix observation on every street independently.
    deck=tuple(range(9))
    counts={length:Counter() for length in LENGTHS}
    total=0
    for own in combinations(deck,2):
        for other in combinations(tuple(c for c in deck if c not in own),2):
            available=tuple(c for c in deck if c not in (*own,*other))
            for flop in combinations(available,3):
                for suffix in permutations(tuple(c for c in available if c not in flop)):
                    board=flop+suffix
                    for length in LENGTHS:
                        counts[length][own,board[:length]]+=1
                    total+=1
    need(total==comb(9,2)*comb(7,2)*comb(5,3)*2 and
         all(sum(rows.values())==total and all(F(v,total)==marginal_probability(9,length)
             for v in rows.values()) for length,rows in counts.items()),
         'coupling exhaustive small ordered-world marginal parity')

    # A complete two-decision toy game with two hidden observations. Compare
    # exact independent expectations for 125 altered policies, including
    # nonuniform choices at both depths and different payoffs per hidden state.
    pay=lambda hidden,a,b:F((2*hidden-1)*(4*a-3*b)+2*a*b-1)
    default=(Q//2,Q//2)
    roots=[min(pay(h,a,b) for h in range(2) for b in range(2)) for a in range(2)]
    rootu=[max(pay(h,a,b) for h in range(2) for b in range(2)) for a in range(2)]
    lows=[[min(pay(h,a,b) for h in range(2)) for b in range(2)] for a in range(2)]
    highs=[[max(pay(h,a,b) for h in range(2)) for b in range(2)] for a in range(2)]
    baseline=sum(F(1,8)*pay(h,a,b) for h in range(2) for a in range(2) for b in range(2))
    count=0
    for x in range(5):
        for y in range(5):
            for z in range(5):
                p=(x*Q//4,Q-x*Q//4)
                q=(y*Q//4,Q-y*Q//4)
                r=(z*Q//4,Q-z*Q//4)
                actual=F(0)
                error=F(0)
                for hidden in range(2):
                    root=p if hidden==0 else default
                    if hidden==0:
                        error+=local_errors(default,root,roots,rootu)[2]/2
                    for a in range(2):
                        second=q if hidden==1 and a==0 else r if hidden==0 and a==1 else default
                        error+=local_errors(default,second,lows[a],highs[a])[2]/4
                        for b in range(2):
                            actual+=F(1,2)*F(root[a],Q)*F(second[b],Q)*pay(hidden,a,b)
                need(baseline-error<=actual,'coupling two-decision exact expected-value control')
                count+=1
    return {'small_physical_worlds':total,'marginal_observations':{str(k):len(v) for k,v in counts.items()},
            'exact_two_decision_controls':count}


def load_rows(case,fixture):
    raw=case['terminal_stdout']
    reader=Reader(raw,993184)
    reader.magic(b'OPLR9E15')
    reader.take(192)
    reader.magic(b'OPLRDP01')
    reader.take(13*8+64)
    for epoch in range(33,49):
        take_world(reader,epoch)
    start=reader.at
    reader.magic(b'OPLRCP05')
    epoch,n,slots,regret_scale,average_scale,grid=reader.words(6)
    need((epoch,regret_scale,average_scale,grid)==(48,365,52,Q) and n<=1600 and slots<=4200,
         'coupling bounded exact terminal policy')
    rows={}
    for _ in range(n):
        desc=reader.words(5)
        key,source,actions=fixture.compact_key(desc[2],desc[0],desc[1])
        need(key==desc[:3] and (source,actions)==desc[3:] and key not in rows,
             'coupling legal canonical saved row')
        cells=[(reader.integer(6),reader.integer(1,False),reader.words(1)[0]) for _ in range(actions)]
        regrets,averages,units=map(tuple,zip(*cells))
        need(tuple(allocate(regrets))==units,'coupling exact saved current units')
        rows[key]=(desc,regrets,averages,units)
    checkpoint=raw[start:reader.at]
    need(list(rows)==sorted(rows) and len(rows)==n and sum(v[0][4] for v in rows.values())==slots and
         digest(checkpoint)==case['proof']['terminal_checkpoint_sha256'] and
         digest(policy_image(rows))==case['proof']['retained_policy_sha256'],
         'coupling exact independently verified T48 policy and terminal checkpoint')
    return rows


def response_bound(tree,witness,rows,target,kind):
    reach=witness['reach']
    lo,hi=witness['lower'],witness['upper']
    width_total=F(0)
    direction_total=F(0)
    expanded_direction=F(0)
    physical_keys=set()
    contributions=[]
    altered=0
    for key,(desc,_,averages,current) in rows.items():
        actor,holding,ordinal=key
        if actor==target:
            continue
        units=current if kind=='current' else tuple(allocate(averages))
        default=uniform(len(units))
        if tuple(default)==tuple(units):
            continue
        altered+=1
        occ,length=ordinal>>33,(ordinal>>30)&7
        board=tuple((ordinal>>(6*i))&63 for i in range(length))
        orbit=images(HOLDING_ROWS[holding],board)
        single=marginal_probability(52,length)
        mass=len(orbit)*single
        for hand,prefix in orbit:
            physical=(actor,occ,hand,prefix)
            need(physical not in physical_keys,'coupling disjoint canonical orbit support')
            physical_keys.add(physical)
        need(len(physical_keys)<=1600*24,'coupling bounded sparse physical representatives')
        children=tree.children[occ]
        tv,width,direction=local_errors(default,units,[lo[k] for k in children],[hi[k] for k in children])
        coarse_error=reach[occ]*mass*width
        error=reach[occ]*mass*direction
        width_total+=coarse_error
        direction_total+=error
        expanded_direction+=sum(reach[occ]*single*direction for _ in orbit)
        if reach[occ]:
            contributions.append({'row':list(key),'orbit':len(orbit),'mass':str(mass),
                                  'reach':str(reach[occ]),'tv':str(tv),
                                  'width_error':str(coarse_error),'directional_error':str(error)})
    need(direction_total==expanded_direction<=width_total,
         'coupling orbit sum agrees with literal sparse image expansion')
    bound=witness['value']-direction_total
    return {'target':target,'policy_kind':kind,'baseline_response_value':str(witness['value']),
            'altered_opponent_rows':altered,'physical_images':len(physical_keys),
            'reachable_altered_rows':len(contributions),'error_bound':str(direction_total),
            'coarse_error_bound':str(width_total),'response_lower_bound':str(bound),
            'response_lower_bound_bb':float(bound),'contributions_sha256':digest(exact_json(contributions)),
            'contributions':contributions}


def report():
    fixture=FixtureOrbit()
    tree=PublicTree()
    need(tree.paths==fixture.paths and all(fixture.children[i,a]==child for i,edges in enumerate(tree.children)
         for a,child in enumerate(edges)),'coupling identical literal native menu history')
    proof_controls=controls()
    witnesses=[tree.response(target) for target in (0,1)]
    cases,pin=pinned()
    profiles=[]
    for seed,case in cases.items():
        rows=load_rows(case,fixture)
        for kind in ('current','average'):
            bounds=[response_bound(tree,w,rows,target,kind) for target,w in enumerate(witnesses)]
            raw=(sum(F(row['response_lower_bound']) for row in bounds))/2
            lower=max(F(0),raw)
            profiles.append({'seed_index':seed,'seed':case['seed'],'policy_kind':kind,
                'policy_sha256':case['proof']['retained_policy_sha256'],'responses':bounds,
                'raw_coupled_exploitability_lower_bound':str(raw),
                'exploitability_lower_bound':str(lower),'exploitability_lower_bound_bb':float(lower),
                'proven_target_miss':lower>TARGET,'target_bb':str(TARGET),'quality_upper_bound':None})
    return {'status':'exact-sparse-full52-legal-coupled-response-lower-bound',
            'pinned_native_report_sha256':pin,'epochs':48,'native_calls':0,
            'physical_worlds_enumerated_full52':0,'rank_calls':0,
            'controls':proof_controls,'fixed_response_witnesses':[{'target':t,'value':str(w['value']),
                'actions':[[i,a] for i,a in sorted(w['choices'].items())]} for t,w in enumerate(witnesses)],
            'profiles':profiles,'exact_exploitability':False,'quality_pass_claim':False}
