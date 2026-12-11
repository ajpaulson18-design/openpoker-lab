"""Exact independent 11-card saved-policy profile and legal best-response scalar phases.

Each original scalar is evaluated by a fresh bounded child, with the same
complete physical joint law and ordered visible information on all streets.
No dense full policy table or independent street game is constructed.
"""
from fractions import Fraction
import json

from tests.role_proof11_sampled_reference import (Fixture11,resource_forecast,policy_image,digest,
    WORLDS,OCCURRENCES,CHANCE_DENOMINATOR,DEPTH,QUALITY_BITS,EPOCHS,ROWS,SLOTS,SOURCE_WORK,SOURCE_BITS)
from tests.role_proof9_budget32_reference import ROWS as NATIVE_ROWS,SLOTS as NATIVE_SLOTS
from tests.opponent_role_epoch_reference import allocate,uniform
from tests.virtual_frozen_value_reference import _reveal_token
from tests.virtual_role_walk_reference import Q,D,need
from tests.role_proof9_quality_reference import TARGET

KINDS=('current','average')
PHASES=('profile','br0','br1')
POLICY_CAP=1024*(EPOCHS*203+1)

def sparse_grid(policy,kind,fixture):
    need(type(policy) is bytes and 0<len(policy)<=POLICY_CAP and kind in KINDS,'proof11 quality input cap and policy kind')
    doc=json.loads(policy)
    need(type(doc) is dict and set(doc)=={'epoch','schema','implicit_default','rows'} and
         (doc['epoch'],doc['schema'],doc['implicit_default'])==(EPOCHS,'proof11-role-sparse-policy-v1','uniform-Q52') and
         0<len(doc['rows'])<=NATIVE_ROWS,'proof11 quality exact saved policy schema')
    state={};grid={};slots=0
    for item in doc['rows']:
        need(type(item) is list and len(item)==6,'proof11 saved row shape')
        public,source,r,a,u,v=item
        need(type(public) is list and len(public)==3 and all(type(x) is int for x in public) and
             type(source) is int,'proof11 saved public identity')
        actor,holding,ordinal=public
        key,actual_source,k=fixture.compact_key(ordinal,actor,holding)
        need(source==actual_source and tuple(public) not in state and key not in grid and
             all(type(family) is list and len(family)==k and all(type(x) is int for x in family) for family in (r,a,u,v)) and
             all(abs(x)<=16*EPOCHS*D for x in r) and all(x>=0 for x in a) and sum(a)<=EPOCHS*Q and
             (any(r) or any(a)) and tuple(u)==allocate(r) and tuple(v)==allocate(a),
             'proof11 saved full legal key, retained integer bounds and policies')
        state[tuple(public)]=((*public,source,k),tuple(r),tuple(a),tuple(u));grid[key]=tuple(u if kind=='current' else v);slots+=k
    need(slots<=NATIVE_SLOTS and policy_image(state)==policy,'proof11 exact canonical complete saved policy')
    return grid,slots

def scalar(policy,kind,phase,fixture=None):
    reserve=resource_forecast()['quality_per_scalar_phase']
    need(phase in PHASES,'proof11 named independent quality scalar')
    # Original phases are distinct fresh child processes; this optional
    # immutable oracle argument is for independently replaying saved evidence.
    fixture=Fixture11() if fixture is None else fixture
    grid,slots=sparse_grid(policy,kind,fixture)
    defaults={n:uniform(n) for n in (2,3,4)}
    target=None if phase=='profile' else int(phase[-1])
    values=[(w,int(w.mass*CHANCE_DENOMINATOR)) for w in fixture.worlds]
    need(len(values)==WORLDS and sum(w for _,w in values)==CHANCE_DENOMINATOR and
         all(Fraction(m,CHANCE_DENOMINATOR)==w.mass for w,m in values),'proof11 exact whole physical joint law')
    denominator=2*CHANCE_DENOMINATOR*(Q**DEPTH)
    visits=0;max_bits=0;policy_lookups=0;default_lookups=0
    def checked(value):
        nonlocal max_bits
        max_bits=max(max_bits,abs(value).bit_length())
        need(max_bits<=QUALITY_BITS,'proof11 exact scalar integer width')
        return value
    def visit(node_id,history,group,used):
        nonlocal visits,policy_lookups,default_lookups
        visits+=len(group)
        need(visits<=reserve['world_occurrence_visits'] and used<=DEPTH,'proof11 independent scalar full occurrence bound')
        if not group:return 0
        node=fixture.nodes[node_id]
        if node.phase in ('fold','showdown'):
            total=0
            for w,m in group:
                payoff=2*fixture.terminal(node_id,w)*(1 if target!=1 else -1)
                need(payoff.denominator==1 and abs(payoff)<=16,'proof11 exact whole-hand payoff')
                total=checked(total+checked(m*int(payoff)))
            return checked(total<<(52*(DEPTH-used)))
        if node.phase=='reveal':
            groups={}
            for w,m in group:
                token=_reveal_token(w.board,node.state.board_length)
                groups.setdefault(token,[]).append((w,m))
            total=0
            for token,part in groups.items():
                total=checked(total+visit(node.edges[0].child,(*history,token),part,used))
            return total
        actor=node.state.player;k=len(node.edges)
        need(k in defaults,'proof11 legal source menu')
        if actor==target:
            # All worlds in this group have the target's own holding and
            # identical visible ordered history. The maximization is over
            # the sum of hidden-world continuation values, never per world.
            return max(visit(edge.child,(*history,edge.token),group,used) for edge in node.edges)
        need(used<DEPTH,'proof11 exact grid-factor depth')
        total=0
        parts=[[] for _ in range(k)]
        for w,m in group:
            key=actor,w.holdings[actor],history
            units=grid.get(key)
            policy_lookups+=1
            if units is None:
                units=defaults[k];default_lookups+=1
            for i,u in enumerate(units):
                if u:parts[i].append((w,checked(m*u)))
        for i,edge in enumerate(node.edges):
            total=checked(total+visit(edge.child,(*history,edge.token),parts[i],used+1))
        return total
    if target is None:
        numerator=visit(fixture.template.root,(),values,0)
    else:
        numerator=0
        for holding in (0,1):
            group=[(w,m) for w,m in values if w.holdings[target]==holding]
            numerator=checked(numerator+visit(fixture.template.root,(),group,0))
    value=Fraction(numerator,denominator)
    # Work/created-bit units follow the independently predeclared scalar
    # model; visits/widths are observed exact counters, not RSS or wall time.
    work=SOURCE_WORK+64*visits+4*ROWS+4*SLOTS+16*POLICY_CAP
    bits=SOURCE_BITS+8*visits*QUALITY_BITS+12*ROWS*704+8*POLICY_CAP
    need(work<=reserve['work'] and bits<=reserve['created_bits'] and policy_lookups<=visits and default_lookups<=policy_lookups,
         'proof11 actual scalar model within reserved reference bounds')
    return {'policy_sha256':digest(policy),'kind':kind,'phase':phase,'value':str(value),'retained_rows':len(grid),
            'retained_slots':slots,'joint_worlds':WORLDS,'whole_game_scope':True,
            'receipt':{'world_occurrence_visits':visits,'visit_bound':reserve['world_occurrence_visits'],
                'largest_integer_bits':max_bits,'integer_bits_bound':QUALITY_BITS,
                'policy_lookups':policy_lookups,'implicit_default_lookups':default_lookups,
                'work_bound_on_observed_visits':work,'created_bits_bound_on_observed_visits':bits},
            'reservation':reserve}

def combine(policy,kind,phases):
    need(kind in KINDS and set(phases)==set(PHASES),'proof11 complete three scalar certificate')
    for name,r in phases.items():
        need(r['policy_sha256']==digest(policy) and r['kind']==kind and r['phase']==name and r['whole_game_scope'] and
             r['joint_worlds']==WORLDS and r['reservation']==resource_forecast()['quality_per_scalar_phase'],
             'proof11 scalar certificate same exact immutable policy and physical law')
    profile=Fraction(phases['profile']['value'])
    br=(Fraction(phases['br0']['value']),Fraction(phases['br1']['value']))
    gains=br[0]-profile,br[1]+profile
    need(min(gains)>=0,'proof11 legal best responses improve complete profile')
    exploitability=sum(gains)/2
    return {'profile_sb':str(profile),'profile_bb':str(-profile),'best_responses':[str(x) for x in br],
            'gains':[str(x) for x in gains],'exploitability':str(exploitability),'exploitability_bb':float(exploitability),
            'passed_target':exploitability<=TARGET,'quality_scope':'complete physical eleven-card game',
            'phases':phases}
