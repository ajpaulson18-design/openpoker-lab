"""Independent finite literal and full-support cross-checks of exact private support geometry."""
from itertools import combinations
from math import comb
from random import Random
from hashlib import sha256
import json

from scripts.private_support_geometry import geometry
from tests.role_proof11_sampled_reference import DECK,Fixture11,resource_forecast
from tests.full_deck_public_chance_reference import PROOF9,proof_ranges
from tests.role_proof11_sampled_reference import EPOCHS,OCCURRENCES,QUALITY_BITS,BASE_SOURCE_WORK
from tests.virtual_role_walk_reference import need

# Exact positive relative integer masses: preserve the existing first two
# weights on each side and bind the third holdings independent of any policy.
HANDS=tuple(tuple(h for h,_ in side) for side in proof_ranges())
NARROW=tuple(tuple(zip(h,w)) for h,w in zip(HANDS,((1,6),(3,8))))
LARGER=(NARROW[0]+(((1,17),3),),NARROW[1]+(((0,32),5),))

def literal(deck,ranges,source):
    support=[];masses=[];totals=[]
    for actor in (0,1):
        net=[0]*4
        for i,(h,w) in enumerate(ranges[actor]):
            remaining=set(deck)-set(h)
            others=[set(o) for o,_ in ranges[1-actor] if not set(h)&set(o)]
            for p,(k,m) in enumerate(((0,1),(3,1),(4,4),(5,20))):
                count=sum(any(not set(b)&o for o in others)
                          for b in combinations(sorted(remaining),k))*m
                support.append([actor,i,k,count]);net[p]+=count
        totals.append(net)
    for h,w in ranges[0]:
        for o,ow in ranges[1]:
            if not set(h)&set(o):masses.append(w*ow)
    rows=slots=0
    for street,actor,a,count in source:
        n=totals[actor][(0,3,4,5).index(street)]*count
        rows+=n;slots+=a*n
    return {'prefix_support':support,'prefix_aggregate_by_seat':totals,'compatible_pairs':len(masses),
            'normalizer':sum(masses),'full_information_rows':rows,'full_action_slots':slots}

def check(deck,ranges,source):
    actual=geometry(deck,ranges,source);expected=literal(deck,ranges,source)
    need(all(actual[k]==v for k,v in expected.items()),'complete independent literal small-card support and weighted pair census')
    return actual

def forecast_larger(case):
    # Projection under the existing *reference scalar* accounting model.
    # No new phase is admitted and no global limits change.
    worlds=case['joint_worlds'];rows=case['full_information_rows'];slots=case['full_action_slots']
    candidates=2*worlds*comb(7,5);visits=worlds*OCCURRENCES
    source=BASE_SOURCE_WORK+2048*candidates+4096*worlds
    bits=1000000000+4096*candidates+4096*worlds;entries=600000+64*worlds
    policy=1024*(EPOCHS*203+1)
    work=source+64*visits+4*rows+4*slots+16*policy
    created=bits+8*visits*QUALITY_BITS+12*rows*704+8*policy
    total_entries=entries+policy+131072
    caps=resource_forecast()['caps']
    cost={'work':work,'created_bits':created,'entries':total_entries}
    return {'scope':'existing scalar enumeration cost formula projected to new support, not a quality or training run',
            'world_occurrence_visits':visits,'reference_cost':cost,'unchanged_caps':caps,
            'fits':{k:cost[k]<=v for k,v in caps.items()},
            'admitted':False}

def input_controls(source):
    cases=(
        ('unordered-deck',tuple(reversed(DECK)),NARROW,source,'ordered physical deck'),
        ('duplicate-card',DECK[:-1]+(DECK[-2],),NARROW,source,'ordered physical deck'),
        ('duplicate-holding',DECK,(NARROW[0]+(NARROW[0][0],),NARROW[1]),source,'duplicate private holding'),
        ('overlapping-holding',DECK,((((43,43),1),),NARROW[1]),source,'distinct sorted private cards'),
        ('outside-deck',DECK,((((43,51),1),),NARROW[1]),source,'distinct sorted private cards'),
        ('zero-weight',DECK,((((43,48),0),),NARROW[1]),source,'positive exact weights'),
        ('noninteger-weight',DECK,((((43,48),1.0),),NARROW[1]),source,'positive exact weights'),
        ('weight-width',DECK,((((43,48),1<<64),),NARROW[1]),source,'positive exact weights'),
        ('zero-compatible',DECK,((((43,48),1),),(((43,48),1),)),source,'positive, same'),
        ('duplicate-menu',DECK,NARROW,source+[source[0]],'distinct fixed template menus'),
        ('bad-menu',DECK,NARROW,[[0,0,5,1]],'distinct fixed template menus'),
        ('excess-occurrences',DECK,NARROW,[[0,0,2,1105],[0,1,2,1]],'decision occurrence cap'),
    )
    result=[]
    for label,deck,ranges,menus,reason in cases:
        try:geometry(deck,ranges,menus)
        except ValueError as error:
            need(reason in str(error),'geometry expected exact input refusal '+label)
            result.append([label,str(error)])
        else:raise ValueError('geometry invalid input admitted '+label)
    return result

def report():
    fixture=Fixture11();source=fixture.census['source_menu_occurrences']
    previous=check(DECK,NARROW,source);old9=check(PROOF9,NARROW,source)
    need(all(previous[k]==fixture.census[k] for k in ('prefix_support','normalizer','joint_worlds','chance_denominator',
         'full_information_rows','full_action_slots')),'existing proof11 physical reference census')
    expanded=check(DECK,LARGER,source)
    need(expanded['normalizer']==82 and expanded['compatible_pairs']==7 and expanded['joint_worlds']==2940 and
         expanded['full_information_rows']==850866 and expanded['full_action_slots']==1997617,
         'frozen prospective expanded physical-support census')
    random=Random(744311);tested=0;incompatible=0;max_nodes=0
    for _ in range(300):
        n=random.randrange(9,14);deck=tuple(range(n));hands=tuple(combinations(deck,2))
        sides=tuple(tuple((h,random.randrange(1,32)) for h in random.sample(hands,random.randrange(1,min(len(hands),12)+1)))
                    for _ in range(2))
        if not any(not set(h)&set(o) for h,_ in sides[0] for o,_ in sides[1]):
            try:geometry(deck,sides,source)
            except ValueError as error:need('positive, same' in str(error),'zero-compatible law rejects')
            else:raise ValueError('zero-compatible law accepted')
            incompatible+=1;continue
        r=check(deck,sides,source);tested+=1
        max_nodes=max(max_nodes,r['geometry_counting_observed']['cover_recursion_nodes'])
    full=tuple(range(52));holdings=tuple((h,1) for h in combinations(full,2))
    large=geometry(full,(holdings,holdings),source)
    exact=[comb(50,k)*m for k,m in ((0,1),(3,1),(4,4),(5,20))]
    need(all(n==exact[(0,3,4,5).index(k)] for _,_,k,n in large['prefix_support']) and
         large['compatible_pairs']==1624350 and large['normalizer']==1624350 and
         large['joint_worlds']==55627620048000 and large['full_information_rows']==15875591230356 and
         large['full_action_slots']==36989542282290,'direct full-range geometry and independent closed symmetry formula')
    # Keep full ordered support identity without persisting a dense strategy.
    prefix=large.pop('prefix_support')
    large['ordered_prefix_support_sha256']=sha256(json.dumps(prefix,separators=(',',':')).encode()).hexdigest()
    return {'status':'verified-exact-private-support-geometry','fixed_source_menus':source,'proof9':old9,'proof11':previous,
            'expanded11_ranges':LARGER,'expanded11':expanded,'expanded11_scalar_projection':forecast_larger(expanded),
            'invalid_input_controls':input_controls(source),'literal_random_cases':tested,'literal_zero_compatible_rejections':incompatible,'max_random_recursion_nodes':max_nodes,
            'full52_fixed_template_geometry':large,'native_calls':0,'quality_evaluated':False,'full_nlhe_quality_claim':False}

if __name__=='__main__':
    print(json.dumps(report(),indent=2))
