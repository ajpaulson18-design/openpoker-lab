"""Exact non-enumerative visible-information geometry for physical private ranges.

The carrier counts legal public prefixes, not strategies or a game-tree value.
For one holding, a board subset is invalid iff it covers every edge of the
compatible-opponent holding graph. Disjoint bounded vertex-cover branches
count those subsets without enumerating boards or joint chance worlds.
"""
from math import comb

BOARD_SHAPES=((0,1),(3,1),(4,4),(5,20))
MAX_HOLDINGS=1326
MAX_NODES=sum((1<<(k+1))-1 for k,_ in BOARD_SHAPES)

def need(ok,message):
    if not ok:raise ValueError(message)

def _mask(cards):
    return sum(1<<c for c in cards)

def _ranges(deck,ranges):
    need(isinstance(ranges,(tuple,list)) and len(ranges)==2,'geometry two private ranges')
    deck_set=set(deck);result=[]
    for side in ranges:
        need(isinstance(side,(tuple,list)) and 1<=len(side)<=MAX_HOLDINGS,'geometry private holding count')
        seen=set();rows=[]
        for h,w in side:
            need(isinstance(h,(tuple,list)) and len(h)==2 and all(type(c) is int for c in h) and
                 h[0]<h[1] and set(h)<=deck_set and type(w) is int and 0<w<(1<<64),
                 'geometry distinct sorted private cards and positive exact weights')
            m=_mask(h);need(m not in seen,'geometry duplicate private holding')
            seen.add(m);rows.append((m,w))
        result.append(tuple(rows))
    return tuple(result)

def _cover_count(residual,edges,k):
    """Count k-subsets meeting every compatible opponent edge.

    At an uncovered edge, a valid cover either includes its first available
    endpoint or excludes that endpoint and includes the other. These events
    partition all covers. Every descent adds a distinct included card, so the
    depth is at most k. All unassigned completions are counted combinatorially.
    """
    n=residual.bit_count();nodes=0;inspections=0
    def visit(included,excluded):
        nonlocal nodes,inspections
        nodes+=1;size=included.bit_count()
        for edge in edges:
            inspections+=1
            if edge&included:continue
            available=edge&~excluded
            if size==k or not available:return 0
            first=available&-available
            other=available^first
            if not other:return visit(included|first,excluded)
            return visit(included|first,excluded)+visit(included|other,excluded|first)
        remain=n-(included|excluded).bit_count()
        return comb(remain,k-size) if 0<=k-size<=remain else 0
    need(all(e.bit_count()==2 and e&residual==e for e in edges),'geometry residual edge descriptor')
    count=visit(0,0);bound=(1<<(k+1))-1
    need(0<=count<=comb(n,k) and nodes<=bound and inspections<=nodes*len(edges),
         'geometry bounded disjoint cover census')
    return count,nodes,inspections

def geometry(deck,ranges,menu_occurrences):
    """Count physical chance and visible ordered information support exactly.

    Ranges contain sorted distinct 2-card holdings and positive integer
    weights on one common scale per seat. The arbitrary absolute scales
    cancel in chance normalization. Menus are the declared literal union of
    visible betting occurrences: (street card count, actor, actions, count).
    This function admits geometry only; it never admits native work/training.
    """
    need(isinstance(deck,(tuple,list)) and 9<=len(deck)<=52 and
         all(type(c) is int and 0<=c<52 for c in deck) and tuple(deck)==tuple(sorted(set(deck))),
         'geometry exact ordered physical deck')
    sides=_ranges(deck,ranges);masks=_mask(deck);n=len(deck)-2
    need(isinstance(menu_occurrences,(tuple,list)) and 1<=len(menu_occurrences)<=64,
         'geometry bounded menu-occurrence census')
    seen=set();occ=0
    for street,actor,actions,count in menu_occurrences:
        need(type(street) is type(actor) is type(actions) is type(count) is int and
             street in (0,3,4,5) and actor in (0,1) and 2<=actions<=4 and
             0<count<=1105 and (street,actor,actions) not in seen,'geometry distinct fixed template menus')
        occ+=count;seen.add((street,actor,actions))
    need(occ<=1105,'geometry declared fixed-template decision occurrence cap')
    support=[];aggregate=[];normalizers=[];pair_counts=[]
    pair_checks=cover_nodes=edge_inspections=edge_checks=peak_opponents=0
    for actor in (0,1):
        total=[0]*4;normalizer=pairs=0
        for i,(h,w) in enumerate(sides[actor]):
            edges=[];opp_weight=0
            for o,ow in sides[1-actor]:
                pair_checks+=1
                if h&o:continue
                edges.append(o);opp_weight+=ow
            peak_opponents=max(peak_opponents,len(edges))
            pairs+=len(edges);normalizer+=w*opp_weight
            for p,(k,multiple) in enumerate(BOARD_SHAPES):
                invalid,nodes,inspections=_cover_count(masks^h,edges,k)
                legal=(comb(n,k)-invalid)*multiple
                support.append([actor,i,k,legal]);total[p]+=legal
                cover_nodes+=nodes;edge_inspections+=inspections;edge_checks+=len(edges)
        aggregate.append(total);normalizers.append(normalizer);pair_counts.append(pairs)
    need(normalizers[0]==normalizers[1]>0 and pair_counts[0]==pair_counts[1]>0,
         'geometry positive, same exact blocker-conditioned joint mass and support')
    holdings=sum(map(len,sides));pairs=pair_counts[0];normalizer=normalizers[0]
    limits={'pair_checks':2*len(sides[0])*len(sides[1]),
            'cover_recursion_nodes':MAX_NODES*holdings,
            'cover_edge_inspections':MAX_NODES*2*pairs,
            'cover_edge_descriptor_checks':len(BOARD_SHAPES)*2*pairs,
            'peak_compatible_opponent_edges':max(map(len,sides)),
            'support_entries':4*holdings}
    measured={'pair_checks':pair_checks,'cover_recursion_nodes':cover_nodes,
              'cover_edge_inspections':edge_inspections,'cover_edge_descriptor_checks':edge_checks,
              'peak_compatible_opponent_edges':peak_opponents,
              'support_entries':len(support)}
    need(measured['pair_checks']==limits['pair_checks'] and measured['support_entries']==limits['support_entries'] and
         measured['cover_edge_descriptor_checks']==limits['cover_edge_descriptor_checks'] and
         all(measured[k]<=v for k,v in limits.items()),'geometry closed counting-operation and structural limits')
    rows=slots=0
    streets={k:i for i,(k,_) in enumerate(BOARD_SHAPES)}
    for street,actor,actions,count in menu_occurrences:
        size=aggregate[actor][streets[street]]*count
        rows+=size;slots+=size*actions
    runouts=comb(len(deck)-4,3)*(len(deck)-7)*(len(deck)-8)
    return {'deck':list(deck),'holding_counts':list(map(len,sides)),'compatible_pairs':pairs,
            'normalizer':normalizer,'runouts_per_compatible_pair':runouts,'joint_worlds':pairs*runouts,
            'chance_denominator':normalizer*runouts,'prefix_support':support,'prefix_aggregate_by_seat':aggregate,
            'full_information_rows':rows,'full_action_slots':slots,
            'geometry_counting_bounds':limits,'geometry_counting_observed':measured,
            'native_training_admitted':False,'quality_evaluated':False,
            'scope':'exact counting geometry with separately counted graph recursion and edge descriptor checks, not complete native work or timing'}
