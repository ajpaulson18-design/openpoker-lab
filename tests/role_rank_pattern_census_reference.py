"""Prospective exact conditional rank-pattern showdown census.

Counts unordered suffixes; ordered reveal multiplicity is returned separately.
No production admission, full52 preflop scan, or best-response claim.
"""
from itertools import combinations
from math import comb

from scripts.preflop_validation import independent_rank
from tests.full_deck_public_chance_reference import card_name


def require(ok, message):
    if not ok:
        raise ValueError(message)


def straight(ranks):
    r=set(ranks)
    for high in range(14, 5-1, -1):
        if all(x in r for x in range(high-4,high+1)):
            return high
    return 5 if {14,2,3,4,5} <= r else 0


def rank_only(cards):
    """Seven-card strength ignoring flush; tuples use ordinary rank values."""
    counts=[0]*15
    for card in cards: counts[card//4+2]+=1
    quads=sorted((r for r in range(2,15) if counts[r]==4),reverse=True)
    trips=sorted((r for r in range(2,15) if counts[r]>=3),reverse=True)
    pairs=sorted((r for r in range(2,15) if counts[r]>=2),reverse=True)
    if quads:
        q=quads[0];return (7,q,max(r for r in range(2,15) if r!=q and counts[r]))
    if trips:
        pair=next((r for r in pairs if r!=trips[0]),None)
        if pair is not None:return (6,trips[0],pair)
    run=straight(r for r in range(2,15) if counts[r])
    if run:return (4,run)
    if trips:
        t=trips[0];return (3,t,*sorted((r for r in range(2,15) if r!=t and counts[r]),reverse=True)[:2])
    if len(pairs)>=2:
        a,b=pairs[:2];return (2,a,b,max(r for r in range(2,15) if r not in (a,b) and counts[r]))
    if pairs:
        p=pairs[0];return (1,p,*sorted((r for r in range(2,15) if r!=p and counts[r]),reverse=True)[:3])
    return (0,*sorted((r for r in range(2,15) if counts[r]),reverse=True)[:5])


def flush_score(hand, board_suited, suit):
    ranks=[c//4+2 for c in hand if c%4==suit]+[c//4+2 for c in board_suited]
    if len(ranks)<5:return None
    run=straight(ranks)
    return (8,run) if run else (5,*sorted(ranks,reverse=True)[:5])


def validate(deck,hands,prefix):
    require(type(deck) in (tuple,list) and len(deck)>=9 and all(type(c) is int and 0<=c<52 for c in deck)
            and 9<=len(deck)<=52 and tuple(deck)==tuple(sorted(set(deck))),'invalid deck')
    require(type(hands) in (tuple,list) and len(hands)==2 and all(type(h) in (tuple,list) and len(h)==2 for h in hands),
            'invalid hands')
    require(type(prefix) in (tuple,list) and len(prefix) in (0,3,4,5),'invalid visible prefix')
    all_cards=tuple(hands[0])+tuple(hands[1])+tuple(prefix)
    require(all(type(c) is int and 0<=c<52 for c in all_cards) and len(set(all_cards))==len(all_cards)
            and set(all_cards)<=set(deck), 'invalid blocked cards')
    require(tuple(sorted(prefix[:3]))==tuple(prefix[:3]),'flop must be canonical')
    require(len(deck)-len(all_cards)>=5-len(prefix),'not enough suffix cards')


def patterns(capacity,remaining,counters,index=0,head=()):
    counters['pattern_nodes']+=1
    if remaining>sum(capacity[index:]):return
    if index==13:
        if remaining==0:yield head
        return
    for count in range(min(capacity[index],remaining)+1):
        yield from patterns(capacity,remaining-count,counters,index+1,head+(count,))


def census(deck,hands,prefix=()):
    validate(deck,hands,prefix)
    prefix=tuple(prefix);hands=tuple(map(tuple,hands));need=5-len(prefix)
    blocked=set(hands[0]+hands[1]+prefix)
    available=[c for c in deck if c not in blocked]
    rank_cards=[tuple(c for c in available if c//4==r) for r in range(13)]
    capacity=tuple(map(len,rank_cards))
    wins=ties=losses=pattern_count=suit_branches=flush_adjustments=0
    counters={'pattern_nodes':0,'rank_binomial_factors':0,'suit_binomial_factors':0,
              'rank_only_scores':0,'flush_scores':0,'corrected_board_assignments':0}
    # A suit can affect the result only if either player has enough hole
    # cards of that suit. At most one suit can meet its threshold (>=3).
    thresholds=[5-max(sum(c%4==suit for c in h) for h in hands) for suit in range(4)]
    for vector in patterns(capacity,need,counters):
        pattern_count+=1
        ways=1
        for n,m in zip(capacity,vector):ways*=comb(n,m)
        counters['rank_binomial_factors']+=13
        # Suit-blind score depends only on the rank histogram, not suits.
        board_ranks=tuple(4*r for r,m in enumerate(vector) for _ in range(m))
        board=prefix+board_ranks
        base=[rank_only(hand+board) for hand in hands]
        counters['rank_only_scores']+=2
        base_sign=(base[0]>base[1])-(base[0]<base[1])
        counts={-1:0,0:0,1:0};counts[base_sign]=ways
        for suit in range(4):
            fixed=tuple(c for c in prefix if c%4==suit)
            eligible=[r for r,m in enumerate(vector) if m and 4*r+suit in rank_cards[r]]
            # Only a board with >=3 of one suit can make a seven-card flush.
            for k in range(max(0,thresholds[suit]-len(fixed)),len(eligible)+1):
                for selected in combinations(eligible,k):
                    suit_branches+=1
                    chosen=set(selected);ways_suit=1
                    for r,m in enumerate(vector):
                        counters['suit_binomial_factors']+=1
                        has=4*r+suit in rank_cards[r]
                        remaining=capacity[r]-int(has)
                        take=m-int(r in chosen)
                        if take<0 or take>remaining:
                            ways_suit=0;break
                        ways_suit*=comb(remaining,take)
                    if not ways_suit:continue
                    board_suited=fixed+tuple(4*r+suit for r in selected)
                    score=[]
                    for hand,base_score in zip(hands,base):
                        flush=flush_score(hand,board_suited,suit)
                        score.append(max(base_score,flush) if flush is not None else base_score)
                    changed=(score[0]>score[1])-(score[0]<score[1])
                    counts[base_sign]-=ways_suit;counts[changed]+=ways_suit
                    flush_adjustments+=1
                    counters['flush_scores']+=2
                    counters['corrected_board_assignments']+=ways_suit
        require(all(x>=0 for x in counts.values()) and sum(counts.values())==ways,'pattern suit partition')
        wins+=counts[1];ties+=counts[0];losses+=counts[-1]
    total=comb(len(available),need)
    require(wins+ties+losses==total and counters['corrected_board_assignments']<=total,
            'complete suffix census')
    # This is an operation-count envelope, not a CPU/work-unit equivalence.
    pattern_bound=comb(13+need-1,need)
    node_bound=sum(comb(depth+need,need) for depth in range(14))
    suit_bound=4*(1<<need)*pattern_bound
    require(pattern_count<=pattern_bound and counters['pattern_nodes']<=node_bound
            and suit_branches<=suit_bound and counters['rank_binomial_factors']==13*pattern_count
            and counters['suit_binomial_factors']<=13*suit_branches
            and counters['rank_only_scores']==2*pattern_count
            and counters['flush_scores']==2*flush_adjustments,
            'closed conditional pattern operation envelope')
    multiplicity={0:20,3:2,4:1,5:1}[len(prefix)]
    return {'wins':wins,'ties':ties,'losses':losses,'unordered_count':total,
            'unordered_sign_sum':wins-losses,'ordered_count':multiplicity*total,
            'ordered_sign_sum':multiplicity*(wins-losses),'ordered_multiplicity':multiplicity,
             'rank_patterns':pattern_count,'suit_branches':suit_branches,'flush_adjustments':flush_adjustments,
            **counters,'operation_bounds':{'rank_patterns':pattern_bound,'pattern_nodes':node_bound,
            'suit_branches':suit_bound,'rank_binomial_factors':13*pattern_bound,'suit_binomial_factors':13*suit_bound}}


def literal(deck,hands,prefix=()):
    validate(deck,hands,prefix)
    hands=tuple(map(tuple,hands))
    available=[c for c in deck if c not in set(hands[0]+hands[1]+tuple(prefix))]
    result={-1:0,0:0,1:0}
    for tail in combinations(available,5-len(prefix)):
        board=tuple(prefix)+tail
        rank=[independent_rank(tuple(card_name(c) for c in (*hand,*board))) for hand in hands]
        result[(rank[0]>rank[1])-(rank[0]<rank[1])]+=1
    return result


def main():
    cases=[
        ('reduced-preflop',tuple(range(12)),((0,5),(8,11)),()),
        ('reduced-flop',tuple(range(16)),((0,5),(8,11)),(1,4,12)),
        ('full-mixed-flop',tuple(range(52)),((48,45),(44,41)),(0,17,34)),
        ('full-flush-flop',tuple(range(52)),((48,44),(49,45)),(0,4,8)),
        ('full-straightflush-turn',tuple(range(52)),((16,20),(17,21)),(0,4,8,12)),
        ('full-tie-river',tuple(range(52)),((0,5),(8,13)),(32,36,40,44,48)),
    ]
    for name,deck,hands,prefix in cases:
        result=census(deck,hands,prefix);oracle=literal(deck,hands,prefix)
        require((result['losses'],result['ties'],result['wins'])==(oracle[-1],oracle[0],oracle[1]),name+' parity')
        print(name,result)
    for args in ((tuple(range(9)),((0,1),(1,2)),()),(tuple(range(9)),((0,1),(2,3)),(5,4,6)),
                 (tuple(range(9)),((0,1),(2,3)),(4,5,10))):
        try:census(*args)
        except ValueError:pass
        else:raise AssertionError('invalid input accepted')
    print('invalid-input controls passed; exact conditional showdown only')

if __name__=='__main__':main()
