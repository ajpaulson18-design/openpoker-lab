"""Prospective restricted-response profile plan, not a best-response solver.

For each compatible private pair, the responding player follows a fixed
card-independent deterministic action selector (which may depend on that
player's holding); the opponent follows its sparse Q52 policy and uniform
implicit default. Returned query coefficients are SB-oriented and require a
separately evaluated exact showdown census. No full52 rank scan occurs here.
"""
from functools import lru_cache
from fractions import Fraction
from itertools import combinations, permutations
from math import comb

from scripts.preflop_validation import independent_rank
from tests.full_deck_public_chance_reference import card_name
from tests.opponent_role_epoch_reference import uniform
from tests.role_proof11_factored_quality_reference import Game
from tests.role_proof11_sampled_reference import DECK, DEPTH
from tests.role_sparse_profile_correction_reference import ordinal, decode, plan as validate_profile
from tests.virtual_role_walk_reference import Q, need


def choice(rule, node, holding, width):
    """Closed deterministic policy family; no public or hidden card input."""
    need(rule in ('first','last','holding_parity'), 'invalid response rule')
    if rule=='first':return 0
    if rule=='last':return width-1
    return 0 if holding%2==0 else width-1


def plan(game,deck,grid,responder,rule='first',witness=None):
    """Compile pair/sorted-prefix [fold,showdown] coefficients, SB-oriented.

    The implicit baseline uses this fixed response and opponent uniform. Each
    correction has actual prior reach and opponent local (actual-default)
    deviation, then the implicit baseline thereafter. Q**DEPTH is common.
    """
    need(type(responder) is int and responder in (0,1), 'invalid responder')
    if witness is not None:
        from tests.role_board_blind_response_reference import validate_witness
        validate_witness(game,responder,witness)
        need(rule=='witness','explicit deterministic response witness')
    else:
        need(rule in ('first','last','holding_parity'),'invalid response rule')
    def selected(path,node,own,width):
        return witness[own,path] if witness is not None else choice(rule,node,own,width)
    # Reuse the proven input validator, including complete ranges, physical
    # sparse keys, legal Q52 values and ordered public information identity.
    validate_profile(game,deck,grid)
    deck=tuple(deck);opponent=1-responder
    paths,children,nodes=game.occurrences,game.children,game.nodes
    parents={child:(i,a) for i,edges in enumerate(children) for a,child in enumerate(edges)}
    depth=[0]*len(paths)
    for i in range(1,len(paths)):
        p,_=parents[i];depth[i]=depth[p]+(nodes[paths[p]].phase=='decision')
    rows=[]
    for (actor,holding,packed),units in sorted(grid.items()):
        if actor!=opponent:continue
        path,board=decode(packed)
        if tuple(units)==tuple(uniform(len(units))):continue
        chain=[];at=path
        while at:
            parent,action=parents[at]
            if nodes[paths[parent]].phase=='decision':chain.append((parent,action))
            at=parent
        rows.append((holding,path,board,tuple(units),tuple(reversed(chain))))
    queries={};zero_reach=blocked=active=zero_delta=0;coefficient_tables=0
    for first,second,weight in game.pairs:
        indices=(first,second);own=indices[responder]
        @lru_cache(None)
        def coefficient(path):
            node=nodes[paths[path]];d=depth[path]
            if node.phase in ('fold','showdown'):
                stake,sign=game.payoffs[paths[path]]
                return (stake*sign*Q**(DEPTH-d),0) if sign is not None else (0,stake*Q**(DEPTH-d))
            if node.phase=='reveal':return coefficient(children[path][0])
            need(node.phase=='decision' and d<DEPTH,'invalid decision')
            terms=[coefficient(c) for c in children[path]]
            if node.state.player==responder:
                units=[0]*len(terms);units[selected(path,node,own,len(terms))]=Q
            else:units=uniform(len(terms))
            return tuple(sum(u*t[k] for u,t in zip(units,terms)) for k in range(2))
        bf,bs=coefficient(0)
        queries[first,second,()]=[weight*bf,weight*bs]
        private=set(game.ranges[0][first][0])|set(game.ranges[1][second][0])
        for holding,path,board,units,chain in rows:
            if indices[opponent]!=holding:continue
            if private.intersection(board):blocked+=1;continue
            reach=1
            for parent,action in chain:
                node=nodes[paths[parent]];actor=node.state.player;width=len(children[parent])
                if actor==responder:
                    unit=Q if action==selected(parent,node,own,width) else 0
                else:
                    seen=board[:node.street]
                    need(len(seen)==node.street,'future information in reach')
                    unit=grid.get((actor,indices[actor],ordinal(parent,seen)),uniform(width))[action]
                reach*=unit
                if not reach:break
            if not reach:zero_reach+=1;continue
            defaults=uniform(len(units))
            delta=tuple(sum((u-v)*coefficient(child)[k] for u,v,child in
                            zip(units,defaults,children[path])) for k in range(2))
            if delta==(0,0):zero_delta+=1;continue
            out=queries.setdefault((first,second,tuple(sorted(board))),[0,0])
            for k in range(2):out[k]+=weight*reach*delta[k]
            active+=1
        coefficient_tables+=coefficient.cache_info().currsize
    queries={key:tuple(value) for key,value in sorted(queries.items()) if any(value)}
    boards=comb(len(deck)-4,3)*(len(deck)-7)*(len(deck)-8)
    denominator=2*sum(p[2] for p in game.pairs)*boards*Q**DEPTH
    return queries,denominator,{'responder':responder,'rule':rule,'zero_reach':zero_reach,'blocked':blocked,
        'zero_delta':zero_delta,'active_pair_rows':active,'coefficient_occurrences':coefficient_tables,
        'queries':len(queries),'rank_queries':sum(bool(s) for f,s in queries.values()),
        'scope':'restricted response profile value; true best response is at least this response payoff'}


def evaluate(game,deck,grid,responder,rule='first'):
    need(len(deck)<=11,'full52 rank execution not admitted')
    queries,denominator,receipt=plan(game,deck,grid,responder,rule)
    numerator=rank_calls=0
    for (first,second,prefix),(fold,showdown) in queries.items():
        hands=(game.ranges[0][first][0],game.ranges[1][second][0])
        available=[c for c in deck if c not in (*hands[0],*hands[1],*prefix)]
        m={0:20,3:2,4:1,5:1}[len(prefix)]
        count=m*comb(len(available),5-len(prefix));sign=0
        if showdown:
            for tail in combinations(available,5-len(prefix)):
                ranks=[independent_rank(tuple(card_name(c) for c in (*hand,*prefix,*tail))) for hand in hands]
                sign+=m*((ranks[0]>ranks[1])-(ranks[0]<ranks[1]));rank_calls+=2
        numerator+=fold*count+showdown*sign
    return {'sb_value':Fraction(numerator,denominator),'response_value':Fraction(numerator if responder==0 else -numerator,denominator),
            'numerator':numerator,'denominator':denominator,'rank_calls':rank_calls,**receipt}


def literal(game,deck,grid,responder,rule):
    """Separate ordered-world recursion under the fixed response."""
    total=0
    for first,second,weight in game.pairs:
        hands=(game.ranges[0][first][0],game.ranges[1][second][0]);indices=(first,second)
        available=[c for c in deck if c not in (*hands[0],*hands[1])]
        for flop in combinations(available,3):
            for turn,river in permutations((c for c in available if c not in flop),2):
                board=(*flop,turn,river)
                ranks=[independent_rank(tuple(card_name(c) for c in (*hand,*board))) for hand in hands]
                sign=(ranks[0]>ranks[1])-(ranks[0]<ranks[1])
                def walk(path,used):
                    node=game.nodes[game.occurrences[path]]
                    if node.phase in ('fold','showdown'):
                        stake,fold=game.payoffs[game.occurrences[path]]
                        return stake*(sign if fold is None else fold)*Q**(DEPTH-used)
                    if node.phase=='reveal':return walk(game.children[path][0],used)
                    actor=node.state.player;edges=game.children[path]
                    if actor==responder:return Q*walk(edges[choice(rule,node,indices[actor],len(edges))],used+1)
                    row=grid.get((actor,indices[actor],ordinal(path,board[:node.street])),uniform(len(edges)))
                    return sum(u*walk(child,used+1) for u,child in zip(row,edges))
                total+=weight*walk(0,0)
    denom=2*sum(p[2] for p in game.pairs)*comb(len(deck)-4,3)*(len(deck)-7)*(len(deck)-8)*Q**DEPTH
    return Fraction(total,denom)


def main():
    game=Game('expanded');deck=tuple(c for c in DECK if c!=35)
    root=game.nodes[game.occurrences[0]];width=len(game.children[0]);actor=root.state.player
    first,second,_=game.pairs[0];hands=(game.ranges[0][first][0],game.ranges[1][second][0])
    flop=tuple(c for c in deck if c not in (*hands[0],*hands[1]))[:3]
    grid={(actor,0,ordinal(0,())):tuple([Q]+[0]*(width-1))}
    # Both seats get an actual flop override; branches cut by deterministic
    # responder actions provide explicit zero-reach controls.
    for seat in (0,1):
        path=next(i for i,s in enumerate(game.occurrences) if game.nodes[s].phase=='decision'
                  and game.nodes[s].street==3 and game.nodes[s].state.player==seat)
        n=len(game.children[path]);grid[seat,(first,second)[seat],ordinal(path,flop)]=tuple([0,Q]+[0]*(n-2))
    for seat,rule in ((0,'first'),(0,'last'),(1,'first'),(1,'holding_parity')):
        got=evaluate(game,deck,grid,seat,rule);expected=literal(game,deck,grid,seat,rule)
        need(got['sb_value']==expected,'restricted response literal mismatch')
        print('PASS',seat,rule,'value',str(expected),'zero_reach',got['zero_reach'],
              'queries',got['queries'],'rank_calls',got['rank_calls'])
    print('restricted response only; no exact best response claim')

if __name__=='__main__':main()
