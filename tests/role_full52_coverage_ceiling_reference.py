"""Exact chance-mass ceilings for full52 tabular one-world sampled training.

Counts suit orbits by stabilizer, not merely by number of representatives.
The coverage target is illustrative, NOT a necessary condition for low regret
or small exploitability. No full-deck world enumeration or solver invocation.
"""
from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from math import comb,factorial,prod

from tests.role_full52_suit_orbit_geometry_reference import burnside_orbits
from tests.role_full52_coupled_response_reference import (
    pinned,load_rows,FixtureOrbit,HOLDING_ROWS,images,marginal_probability,
)
from tests.virtual_role_walk_reference import need

SUITS=(0,1,2,3)
LENGTHS=(0,3,4,5)
TARGETS=(F(1,2),F(9,10),F(99,100))
BUDGETS=(48,1000000,100000000,1000000000)
SCALE=10**36


def partitions(items):
    """Enumerate all set partitions, each block ordered by least member."""
    if not items:
        yield ()
        return
    first,*rest=items
    for tail in partitions(rest):
        yield ((first,),*tail)
        for i,block in enumerate(tail):
            yield ((first,*block),*tail[:i],*tail[i+1:])


PARTITIONS=tuple(sorted(partitions(SUITS),key=lambda p:(len(p),p)))


def membership_counts(depth):
    return (2,) if depth==0 else (2,3)+(1,)*(depth-3)


def fixed_columns(rank_count,partition,target):
    """Assign each block at each rank wholly to a visible membership label."""
    state={tuple(0 for _ in target):1}
    for _ in range(rank_count):
        for block in partition:
            next_state=Counter(state)
            for sizes,ways in state.items():
                for label,limit in enumerate(target):
                    if sizes[label]+len(block)<=limit:
                        grown=list(sizes)
                        grown[label]+=len(block)
                        next_state[tuple(grown)]+=ways
            state=next_state
    return state.get(target,0)


def coarser(p,q):
    """Every p block is contained in one q block."""
    return all(any(set(block)<=set(other) for other in q) for block in p)


def distribution(rank_count,depth):
    target=membership_counts(depth)
    need(len(PARTITIONS)==len(set(PARTITIONS))==15,'coverage S4 complete partition inventory')
    counts={}
    physical=Counter()
    for partition in PARTITIONS:
        fixed=fixed_columns(rank_count,partition,target)
        # Distinct columns may coalesce: remove exact counts of all strict
        # coarsenings. This is triangular inversion on the partition lattice.
        exact=fixed-sum(n for q,n in counts.items() if coarser(partition,q))
        need(exact>=0,'coverage nonnegative exact equality class')
        counts[partition]=exact
        stabilizer=prod(factorial(len(block)) for block in partition)
        need(24%stabilizer==0,'coverage orbit-stabilizer divisibility')
        physical[24//stabilizer]+=exact
    hist={}
    for size,total in sorted(physical.items()):
        need(total%size==0,'coverage physical mass is whole orbits')
        if total:
            hist[size]=total//size
    groups=(2,) if depth==0 else (2,3)
    tail=max(0,depth-3)
    n=comb(4*rank_count,2)
    if depth:
        n*=comb(4*rank_count-2,3)*prod(4*rank_count-5-i for i in range(tail))
    predicted=burnside_orbits(rank_count,groups,tail)[0]
    need(sum(size*k for size,k in hist.items())==n and sum(hist.values())==predicted,
         'coverage exact physical and independently counted Burnside inventory')
    return hist,n


def literal_small(depth):
    """Enumerate all first-hand/public carriers on 12 cards, not joint worlds."""
    deck=tuple(range(12))
    census=Counter()
    def take(hand,board):
        # Independently compute stabilizer as equal per-suit bit masks in every
        # disjoint labelled set, including ordered single-card turn and river.
        groups=(hand,) if not board else (hand,board[:3])+tuple((c,) for c in board[3:])
        signatures=Counter(tuple(sum(1<<(c//4) for c in group if c%4==s) for group in groups)
                           for s in SUITS)
        census[24//prod(factorial(n) for n in signatures.values())]+=1
    for hand in combinations(deck,2):
        if not depth:
            take(hand,())
            continue
        rest=tuple(c for c in deck if c not in hand)
        for flop in combinations(rest,3):
            if depth==3:
                take(hand,flop)
                continue
            available=tuple(c for c in rest if c not in flop)
            for turn in available:
                if depth==4:
                    take(hand,(*flop,turn))
                else:
                    for river in available:
                        if river!=turn:
                            take(hand,(*flop,turn,river))
    return dict(sorted(census.items()))


def best_mass(hist,n,budget):
    """Sharp cardinality-only upper bound; assumes best possible distinct orbits."""
    mass=0
    for size,count in sorted(hist.items(),reverse=True):
        count=min(count,budget)
        mass+=count*size
        budget-=count
    return F(mass,n)


def best_minimum(hist,n,target):
    low,high=0,sum(hist.values())
    while high-low>1:
        mid=(low+high)//2
        if best_mass(hist,n,mid)>=target:
            high=mid
        else:
            low=mid
    need(best_mass(hist,n,high-1)<target<=best_mass(hist,n,high),'coverage exact sharp cardinality threshold')
    return high


def ceildiv(n,d):
    return (n+d-1)//d


def power_interval(numerator,denominator,exponent):
    """Rigorous directed integer rounding around (num/den)**exponent."""
    lo=numerator*SCALE//denominator
    hi=ceildiv(numerator*SCALE,denominator)
    lower=upper=SCALE
    while exponent:
        if exponent&1:
            lower=lower*lo//SCALE
            upper=ceildiv(upper*hi,SCALE)
        lo=lo*lo//SCALE
        hi=ceildiv(hi*hi,SCALE)
        exponent//=2
    need(0<=lower<=upper<=SCALE,'coverage directed occupancy interval')
    return lower,upper


def iid_mass(hist,n,draws):
    """Chance only: expected observed mass under truly independent uniform draws."""
    lower=upper=0
    for size,count in hist.items():
        lo,hi=power_interval(n-size,n,draws)
        lower+=size*count*(SCALE-hi)
        upper+=size*count*(SCALE-lo)
    return F(lower,n*SCALE),F(upper,n*SCALE)


def iid_minimum(hist,n,target):
    lo,hi=0,1
    while iid_mass(hist,n,hi)[0]<target:
        hi*=2
    while hi-lo>1:
        mid=(lo+hi)//2
        lower,upper=iid_mass(hist,n,mid)
        need(upper<target or lower>=target,'coverage threshold interval separates adjacent integers')
        if lower>=target:
            hi=mid
        else:
            lo=mid
    need(iid_mass(hist,n,hi-1)[1]<target<=iid_mass(hist,n,hi)[0],
         'coverage exact IID expected-mass threshold with certified rounding')
    return hi


def fraction_interval(pair):
    return [str(value) for value in pair]


def actual_mass(cases):
    fixture=FixtureOrbit()
    observations=[]
    for index,case in cases.items():
        rows=load_rows(case,fixture)
        union={(seat,depth):set() for seat in (0,1) for depth in LENGTHS}
        for seat,holding,ordinal in rows:
            depth=(ordinal>>30)&7
            board=tuple((ordinal>>(6*i))&63 for i in range(depth))
            need(depth in LENGTHS,'coverage observed saved visible depth')
            union[seat,depth].add((HOLDING_ROWS[holding],board))
        for (seat,depth),carriers in sorted(union.items()):
            masses=[len(images(hand,board))*marginal_probability(52,depth)
                    for hand,board in carriers]
            mass=sum(masses,F(0))
            hist,n=distribution(13,depth)
            need(len(carriers)<=48 and mass<=best_mass(hist,n,48),
                 'coverage saved carrier union obeys 48-world ceiling')
            observations.append({'seed':index,'seat':seat,'depth':depth,'retained_carrier_orbits':len(carriers),
                                 'retained_carrier_chance_mass':str(mass)})
    return observations


def report():
    studies={}
    for depth in LENGTHS:
        small,small_total=distribution(3,depth)
        direct=literal_small(depth)
        need(direct=={size:count*size for size,count in small.items()} and sum(direct.values())==small_total,
             'coverage exact literal 12-card size histogram')
        for t in (0,1,2,7,31):
            brute=sum(F(size*count,small_total)*(1-F(small_total-size,small_total)**t)
                      for size,count in small.items())
            a,b=iid_mass(small,small_total,t)
            need(a<=brute<=b,'coverage exact rational controls for directed occupancy')
        hist,n=distribution(13,depth)
        studies[str(depth)]={'physical_carriers_per_seat':n,'orbit_size_histogram':hist,
            'small_literal_physical_size_histogram':direct,
            'fixed_budgets':[{'worlds_per_seat':b,'best_case_seen_mass':str(best_mass(hist,n,b)),
                             'iid_expected_seen_mass_enclosure':fraction_interval(iid_mass(hist,n,b))}
                             for b in BUDGETS],
            'illustrative_mass_thresholds':[{'chance_mass':str(t),'minimum_even_with_perfect_distinct_selection':
                best_minimum(hist,n,t),'minimum_iid_expected':iid_minimum(hist,n,t)} for t in TARGETS]}
    cases,parent=pinned()
    return {'status':'exact-full52-tabular-chance-coverage-ceilings','full52_joint_worlds_enumerated':0,
            'scope':'chance-carrier union before betting reach, one own visible carrier per world and seat/street',
            'not_a_quality_certificate':True,'iid_assumption_not_claimed_for_fixed_ticket_sequence':True,
            'minimum_thresholds_not_resource_admissions':True,'interval_scale':SCALE,
            'geometry':studies,'actual_t48_parent_report_sha256':parent,'actual_t48_retained_carrier_union':actual_mass(cases)}
