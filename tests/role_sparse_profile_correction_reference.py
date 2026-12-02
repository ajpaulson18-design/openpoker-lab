"""Prospective exact sparse-profile correction; not a best-response certificate.

Works with the factored Game occurrence contract. All values are signed SB
half-chip units, with one global Q**DEPTH scale and blocker-conditioned mass.
No full-deck rank evaluation or resource-cap change occurs on import.
"""
from functools import lru_cache
from itertools import combinations, permutations
from math import comb, factorial
from fractions import Fraction

from scripts.preflop_validation import independent_rank
from tests.full_deck_public_chance_reference import card_name
from tests.opponent_role_epoch_reference import uniform
from tests.role_proof11_factored_quality_reference import Game
from tests.role_proof11_sampled_reference import DECK, DEPTH
from tests.virtual_role_walk_reference import Q, need


def ordinal(path, board):
    return (path << 33) | (len(board) << 30) | sum(c << (6*i) for i, c in enumerate(board))


def decode(value):
    n = (value >> 30) & 7
    need(n in (0, 3, 4, 5), 'invalid visible prefix')
    return value >> 33, tuple((value >> (6*i)) & 63 for i in range(n))


def census(deck_size, compatible_pairs, prefixes=(0,)):
    """Upper bound of two independent rank calls per compatible pair/set.

    Prefix lengths refer to already fixed public cards; duplicate final sets
    shared by different prefixes are deliberately not deduplicated.
    """
    need(deck_size >= 9 and compatible_pairs >= 0, 'invalid census dimensions')
    result = {}
    for n in prefixes:
        need(n in (0, 3, 4, 5), 'invalid census prefix')
        sets = comb(deck_size-4-n, 5-n)
        result[n] = {'sets_per_pair_prefix': sets, 'rank_calls_per_pair_prefix': 2*sets,
                     'rank_calls_all_pairs_per_prefix': 2*sets*compatible_pairs,
                     'ordered_suffixes_per_set': {0:20, 3:2, 4:1, 5:1}[n]}
    return result


def plan(game, deck, grid):
    """Compile sparse profile corrections into blocker-conditioned rank queries.

    All integer coefficients carry the common Q52 decision-depth scale.
    Only the card-set-dependent rank sum merges ordered prefixes; keys,
    actual ancestor reach, and betting coefficients retain their order.
    """
    deck = tuple(deck)
    need(9 <= len(deck) <= 52 and deck == tuple(sorted(set(deck)))
         and all(type(c) is int and 0 <= c < 52 for c in deck), 'invalid deck')
    deck_set = set(deck)
    need(all(len(hand)==2 and set(hand)<=deck_set and weight>0
             for side in game.ranges for hand,weight in side), 'invalid physical holding')
    pairs = [(i,j,wi*wj) for i,(hi,wi) in enumerate(game.ranges[0])
             for j,(hj,wj) in enumerate(game.ranges[1]) if set(hi).isdisjoint(hj)]
    need(pairs and pairs == game.pairs, 'invalid compatible pair law')
    paths, children = game.occurrences, game.children
    nodes = game.nodes
    parents = {child:(i,a) for i, edges in enumerate(children) for a,child in enumerate(edges)}
    need(set(parents)==set(range(1,len(paths))), 'invalid literal occurrence tree')
    depth = [0]*len(paths)
    for i in range(1,len(paths)):
        parent,_ = parents[i]
        need(parent<i,'invalid occurrence order')
        depth[i] = depth[parent] + (nodes[paths[parent]].phase == 'decision')
    need(max(depth) <= DEPTH, 'decision depth exceeds fixed scale')
    @lru_cache(None)
    def coefficient(path):
        node = nodes[paths[path]]
        d = depth[path]
        if node.phase in ('fold','showdown'):
            stake,sign = game.payoffs[paths[path]]
            return (stake*sign*Q**(DEPTH-d),0) if sign is not None else (0,stake*Q**(DEPTH-d))
        if node.phase == 'reveal':
            return coefficient(children[path][0])
        need(node.phase == 'decision' and d < DEPTH, 'invalid decision')
        terms = [coefficient(c) for c in children[path]]
        units = uniform(len(terms))
        return tuple(sum(u*t[k] for u,t in zip(units,terms)) for k in range(2))
    base_f,base_s = coefficient(0)
    rows = []
    explicit_defaults = zero_coefficients = 0
    for key,units in sorted(grid.items()):
        need(type(key) is tuple and len(key)==3 and all(type(v) is int for v in key),
             'invalid sparse key')
        actor,holding,packed = key
        need(0 <= packed < 1<<64 and actor in (0,1)
             and 0 <= holding < len(game.ranges[actor]), 'invalid sparse key')
        path,board = decode(packed)
        need(path<len(paths) and ordinal(path,board)==packed,'invalid canonical sparse key')
        node = nodes[paths[path]]
        need(node.phase == 'decision' and node.state.player == actor and node.street == len(board)
             and len(units) == len(children[path])
             and all(type(x) is int and 0 <= x <= Q for x in units) and sum(units)==Q,
             'invalid sparse row')
        own = game.ranges[actor][holding][0]
        cards = set(board)
        need(len(cards)==len(board) and cards<=deck_set and tuple(sorted(board[:3]))==board[:3]
             and cards.isdisjoint(own)
             and any(cards.isdisjoint(other) and set(own).isdisjoint(other)
                     for other,_ in game.ranges[1-actor]), 'invalid sparse board support')
        defaults = uniform(len(units))
        if tuple(units)==tuple(defaults):
            explicit_defaults+=1
            continue
        # Summing over actions first can eliminate corrections whose fold and
        # showdown continuations agree despite a nonzero policy deviation.
        delta = tuple(sum((u-v)*coefficient(child)[k] for u,v,child in
                          zip(units,defaults,children[path])) for k in range(2))
        if delta==(0,0):
            zero_coefficients+=1
            continue
        chain=[];at=path
        while at:
            parent,action=parents[at]
            if nodes[paths[parent]].phase == 'decision':
                chain.append((parent,action))
            at=parent
        need(len(chain)==depth[path],'invalid exact decision ancestor depth')
        rows.append((actor,holding,path,board,delta,tuple(reversed(chain))))
    def prior(chain, board, indices):
        reach=1
        for path,action in chain:
            node=nodes[paths[path]]
            actor=node.state.player
            visible=board[:node.street]
            need(len(visible)==node.street,'ancestor sees a future card')
            units=grid.get((actor,indices[actor],ordinal(path,visible)),uniform(len(children[path])))
            reach*=units[action]
        return reach
    queries={}
    pair_rows=blocked=zero_reach=ancestor_factors=0
    for first,second,weight in pairs:
        queries[first,second,()]=[weight*base_f,weight*base_s,0,0]
        indices=(first,second)
        private=set(game.ranges[0][first][0])|set(game.ranges[1][second][0])
        for actor,holding,path,board,delta,chain in rows:
            if indices[actor]!=holding:
                continue
            pair_rows+=1
            if private.intersection(board):
                blocked+=1
                continue
            reach=prior(chain,board,indices)
            ancestor_factors+=len(chain)
            if not reach:
                zero_reach+=1
                continue
            key=(first,second,tuple(sorted(board)))
            terms=queries.setdefault(key,[0,0,0,0])
            terms[2]+=weight*reach*delta[0]
            terms[3]+=weight*reach*delta[1]
    queries={key:tuple(v) for key,v in sorted(queries.items()) if any(v)}
    counts={n:{'queries':0,'rank_queries':0,'ranked_sets':0,'rank_calls':0} for n in (0,3,4,5)}
    for (_,_,prefix),(base_f,base_s,corr_f,corr_s) in queries.items():
        n=len(prefix)
        counts[n]['queries']+=1
        if base_s or corr_s:
            sets=comb(len(deck)-4-n,5-n)
            counts[n]['rank_queries']+=1
            counts[n]['ranked_sets']+=sets
            counts[n]['rank_calls']+=2*sets
    board_count=comb(len(deck)-4,3)*(len(deck)-7)*(len(deck)-8)
    denominator=2*sum(x[2] for x in pairs)*board_count*Q**DEPTH
    receipt={'rows':len(grid),'explicit_uniform_rows':explicit_defaults,
             'zero_coefficient_rows':zero_coefficients,'active_deviation_rows':len(rows),
             'compatible_pair_row_checks':pair_rows,'blocked_pair_rows':blocked,
             'zero_reach_pair_rows':zero_reach,'actual_ancestor_factors':ancestor_factors,
             'default_coefficient_occurrences':coefficient.cache_info().currsize,
             'query_counts_by_prefix':counts,'queries':len(queries),
             'ranked_sets':sum(c['ranked_sets'] for c in counts.values()),
             'rank_calls':sum(c['rank_calls'] for c in counts.values()),
             'largest_query_coefficient_bits':max(abs(v).bit_length() for values in queries.values() for v in values),
             'ordered_worlds':len(pairs)*board_count,
             'world_occurrence_visit_bound_removed':len(pairs)*board_count*len(paths)}
    return queries,denominator,receipt


def evaluate(game, deck, grid):
    """Execute the prospective reference only on closed reduced decks."""
    need(len(deck)<=11,'full-deck profile rank execution has no admitted reference envelope')
    queries,denominator,receipt=plan(game,deck,grid)
    baseline=correction=rank_calls=ranked_sets=0
    for (first,second,prefix),(bf,bs,cf,cs) in queries.items():
        hands=(game.ranges[0][first][0],game.ranges[1][second][0])
        available=tuple(c for c in deck if c not in (*hands[0],*hands[1],*prefix))
        n=len(prefix);needed=5-n
        multiplicity={0:20,3:2,4:1,5:1}[n]
        count=comb(len(available),needed)*multiplicity
        sign_sum=0
        if bs or cs:
            for tail in combinations(available,needed):
                board=prefix+tail
                ranks=[independent_rank(tuple(card_name(c) for c in (*hand,*board))) for hand in hands]
                sign_sum+=multiplicity*((ranks[0]>ranks[1])-(ranks[0]<ranks[1]))
                ranked_sets+=1;rank_calls+=2
        baseline+=bf*count+bs*sign_sum
        correction+=cf*count+cs*sign_sum
    need(rank_calls==receipt['rank_calls'] and ranked_sets==receipt['ranked_sets']
         and abs(baseline+correction)<=8*denominator,'exact sparse contraction bounds')
    return {'numerator':baseline+correction,'denominator':denominator,
            'value':Fraction(baseline+correction,denominator),'baseline':baseline,'correction':correction,
            **receipt,'scope':'profile value only; not best response or quality certificate'}

def literal(game,deck,grid):
    """Independent per-world recursive profile, retaining the ordered reveals."""
    total=0
    for first,second,weight in game.pairs:
        hands=(game.ranges[0][first][0],game.ranges[1][second][0])
        available=[c for c in deck if c not in hands[0] and c not in hands[1]]
        for flop in combinations(available,3):
            for turn,river in permutations((c for c in available if c not in flop),2):
                board=(*flop,turn,river)
                ranks=[independent_rank(tuple(card_name(c) for c in (*hand,*board))) for hand in hands]
                sign=(ranks[0]>ranks[1])-(ranks[0]<ranks[1])
                def visit(path,used):
                    node=game.nodes[game.occurrences[path]]
                    if node.phase in ('fold','showdown'):
                        stake,fold=game.payoffs[game.occurrences[path]]
                        return stake*(sign if fold is None else fold)*Q**(DEPTH-used)
                    if node.phase=='reveal': return visit(game.children[path][0],used)
                    actor=node.state.player
                    units=grid.get((actor,(first,second)[actor],ordinal(path,board[:node.street])),uniform(len(game.children[path])))
                    return sum(u*visit(child,used+1) for u,child in zip(units,game.children[path]))
                total+=weight*visit(0,0)
    denominator=2*sum(p[2] for p in game.pairs)*comb(len(deck)-4,3)*(len(deck)-7)*(len(deck)-8)*Q**DEPTH
    return Fraction(total,denominator)


def main():
    game=Game('expanded')
    # Closed physical ten-card subset, same three-by-three ranges and weights.
    deck=tuple(c for c in DECK if c != 35)
    root=game.nodes[game.occurrences[0]]
    n=len(game.children[0]); need(root.phase=='decision' and n>=2,'root fixture')
    current={(root.state.player,0,ordinal(0,())):tuple([Q]+[0]*(n-1))}
    average={(root.state.player,0,ordinal(0,())):tuple([0,Q]+[0]*(n-2))}
    # Include a visible flop row beneath the root override so a mistaken
    # uniform-only ancestor reach or later sparse policy reuse is observable.
    parents={child:(i,a) for i,edges in enumerate(game.children) for a,child in enumerate(edges)}
    path=next(i for i,source in enumerate(game.occurrences)
              if game.nodes[source].phase=='decision' and game.nodes[source].street==3)
    node=game.nodes[game.occurrences[path]]
    first,second,_=game.pairs[0]
    hands=(game.ranges[0][first][0],game.ranges[1][second][0])
    flop=tuple(c for c in deck if c not in hands[0] and c not in hands[1])[:3]
    holding=(first,second)[node.state.player]
    width=len(game.children[path])
    current[node.state.player,holding,ordinal(path,flop)]=tuple([Q]+[0]*(width-1))
    average[node.state.player,holding,ordinal(path,flop)]=tuple([0,Q]+[0]*(width-2))
    for name,grid in (('uniform',{}),('current',current),('average',average)):
        actual=evaluate(game,deck,grid); expected=literal(game,deck,grid)
        need(actual['value']==expected,'sparse correction disagrees with literal '+name)
        print(name, 'exact', str(expected), 'rank_calls',actual['rank_calls'])
    print('full52_census',census(52,len(game.pairs),(0,3,4,5)))
    print('scope profile-only; no best-response claim')

if __name__=='__main__': main()
