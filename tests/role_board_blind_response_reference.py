"""Exact board-blind restricted response, prospective reference only.

The responder sees own holding and betting occurrence, but never public cards.
The opponent sees legal ordered public prefixes and follows the saved Q52 grid.
The result is a lower bound on legal visible-information best-response value.
"""
from collections import defaultdict
from fractions import Fraction
from itertools import combinations, permutations
from math import comb

from scripts.preflop_validation import independent_rank
from tests.full_deck_public_chance_reference import card_name
from tests.opponent_role_epoch_reference import uniform
from tests.role_proof11_factored_quality_reference import Game
from tests.role_proof11_sampled_reference import DECK, DEPTH
from tests.role_sparse_profile_correction_reference import decode, ordinal, plan as validate_profile
from tests.virtual_role_walk_reference import Q, need


def starts(board,prefix):
    return board[:len(prefix)]==prefix


def plan(game,deck,grid,target):
    """Return leaf queries (own,occurrence,pair,sorted prefix)->integer coeff.

    Each leaf coefficient includes opponent reach, physical pair weight,
    terminal stake and Q padding. Fold and showdown fields are SB-oriented.
    Ordered-prefix predicates are retained until the leaf, where only chance
    count/sign is set invariant. No rank evaluation is performed.
    """
    need(type(target) is int and target in (0,1),'invalid target')
    validate_profile(game,deck,grid)
    opponent=1-target;paths=game.occurrences;nodes=game.nodes;children=game.children
    overrides=defaultdict(list)
    for (actor,holding,packed),units in sorted(grid.items()):
        if actor!=opponent:continue
        path,board=decode(packed)
        if tuple(units)!=tuple(uniform(len(units))):overrides[path,holding].append((board,tuple(units)))
    queries=defaultdict(lambda:[0,0]);operations={'terms_in':0,'default_products':0,'prefix_tests':0,
         'deviation_products':0,'zero_terms_pruned':0,'leaf_terms':0,'pair_occurrences':0,
        'empty_reach_subtrees':0,'peak_prefix_terms':0,'max_opponent_depth':0,'largest_term_bits':0}
    for first,second,weight in game.pairs:
        indices=(first,second);own=indices[target]
        private=set(game.ranges[0][first][0])|set(game.ranges[1][second][0])
        def forward(path,terms,op_depth):
            operations['pair_occurrences']+=1
            if not terms:
                operations['empty_reach_subtrees']+=1
                return
            operations['peak_prefix_terms']=max(operations['peak_prefix_terms'],len(terms))
            operations['max_opponent_depth']=max(operations['max_opponent_depth'],op_depth)
            operations['largest_term_bits']=max(operations['largest_term_bits'],*(abs(v).bit_length() for v in terms.values()))
            need(len(terms)<=1+len(grid) and op_depth<=DEPTH and
                 all(v and abs(v)<=Q**op_depth for v in terms.values()),
                 'board-blind bounded opponent coefficient terms')
            node=nodes[paths[path]]
            if node.phase in ('fold','showdown'):
                stake,sign=game.payoffs[paths[path]]
                for prefix,coefficient in terms.items():
                    if private.intersection(prefix):continue
                    operations['leaf_terms']+=1
                    value=weight*stake*coefficient*Q**(DEPTH-op_depth)
                    key=(own,path,first,second,tuple(sorted(prefix)))
                    if sign is None:queries[key][1]+=value
                    else:queries[key][0]+=sign*value
                return
            if node.phase=='reveal':
                forward(children[path][0],terms,op_depth);return
            need(node.phase=='decision' and op_depth<DEPTH,'invalid opponent depth')
            if node.state.player==target:
                for child in children[path]:forward(child,terms,op_depth)
                return
            defaults=uniform(len(children[path]));rows=overrides[path,indices[opponent]]
            for a,child in enumerate(children[path]):
                next_terms={p:v*defaults[a] for p,v in terms.items()}
                operations['terms_in']+=len(terms);operations['default_products']+=len(terms)
                for prefix,units in rows:
                    if private.intersection(prefix):continue
                    delta=units[a]-defaults[a]
                    if not delta:continue
                    matched=0
                    for old,coefficient in terms.items():
                        operations['prefix_tests']+=1
                        if starts(prefix,old):matched+=coefficient
                    need(0<=matched<=Q**op_depth,'board-blind exact actual opponent prefix reach')
                    operations['deviation_products']+=1
                    next_terms[prefix]=next_terms.get(prefix,0)+delta*matched
                operations['zero_terms_pruned']+=sum(v==0 for v in next_terms.values())
                forward(child,{p:v for p,v in next_terms.items() if v},op_depth+1)
        forward(0,{():1},0)
    queries={key:tuple(value) for key,value in sorted(queries.items()) if any(value)}
    denominator=2*sum(p[2] for p in game.pairs)*comb(len(deck)-4,3)*(len(deck)-7)*(len(deck)-8)*Q**DEPTH
    counts={n:sum(len(k[-1])==n and bool(v[1]) for k,v in queries.items()) for n in (0,3,4,5)}
    return queries,denominator,{'target':target,'queries':len(queries),'showdown_queries_by_prefix':counts,
        **operations,'scope':'board-blind restricted best response, not visible-information best response'}


def validate_witness(game,target,witness):
    expected={(own,path) for own in range(len(game.ranges[target]))
              for path,node_id in enumerate(game.occurrences)
              if game.nodes[node_id].phase=='decision' and game.nodes[node_id].state.player==target}
    need(type(witness) is dict and set(witness)==expected
         and all(type(action) is int and 0<=action<len(game.children[path])
                 for (_,path),action in witness.items()),
         'board-blind witness must use own holding and literal betting occurrence only')


def contract(game,deck,target,queries,denominator,rank_cache):
    """Aggregate weighted hidden-pair/board leaf masses before legal maxima."""
    leaves=defaultdict(int)
    for (own,path,first,second,prefix),(fold,showdown) in queries.items():
        hands=(game.ranges[0][first][0],game.ranges[1][second][0])
        need(not set(prefix).intersection((*hands[0],*hands[1])) and (first,second)[target]==own,
             'board-blind exact private partition')
        n=len(prefix);m={0:20,3:2,4:1,5:1}[n]
        count=m*comb(len(deck)-4-n,5-n)
        sign=0
        if showdown:
            row=rank_cache[first,second,prefix]
            need(row['ordered_count']==count and abs(row['ordered_sign_sum'])<=count,
                 'board-blind exact rank census extent')
            sign=row['ordered_sign_sum']
        leaves[own,path]+=(1 if target==0 else -1)*(fold*count+showdown*sign)
    witnesses={}
    def back(own,path):
        node=game.nodes[game.occurrences[path]]
        if node.phase in ('fold','showdown'):return leaves[own,path]
        values=[back(own,c) for c in game.children[path]]
        if node.phase=='reveal':return values[0]
        if node.state.player==target:
            best=max(values);witnesses[own,path]=values.index(best);return best
        return sum(values)
    parts=[back(own,0) for own in range(len(game.ranges[target]))]
    total=sum(parts)
    validate_witness(game,target,witnesses)
    def evaluate_witness(own,path):
        node=game.nodes[game.occurrences[path]]
        if node.phase in ('fold','showdown'):return leaves[own,path]
        if node.phase=='decision' and node.state.player==target:
            return evaluate_witness(own,game.children[path][witnesses[own,path]])
        return sum(evaluate_witness(own,child) for child in game.children[path])
    need(parts==[evaluate_witness(own,0) for own in range(len(parts))]
         and abs(total)<=8*denominator,'board-blind complete deterministic legal witness')
    return {'numerator':total,'denominator':denominator,'value':Fraction(total,denominator),
            'own_holding_numerators':parts,'witnesses':witnesses,'maxima':len(witnesses)}


def evaluate(game,deck,grid,target):
    need(len(deck)<=11,'full52 rank execution not admitted')
    queries,denominator,receipt=plan(game,deck,grid,target)
    rank_cache={};rank_calls=0
    for (_,_,first,second,prefix),(_,showdown) in queries.items():
        if not showdown:continue
        key=(first,second,prefix)
        if key in rank_cache:continue
        hands=(game.ranges[0][first][0],game.ranges[1][second][0])
        available=[c for c in deck if c not in (*hands[0],*hands[1],*prefix)]
        n=len(prefix);m={0:20,3:2,4:1,5:1}[n]
        count=m*comb(len(available),5-n);sign=0
        for tail in combinations(available,5-n):
            ranks=[independent_rank(tuple(card_name(c) for c in (*hand,*prefix,*tail))) for hand in hands]
            sign+=m*((ranks[0]>ranks[1])-(ranks[0]<ranks[1]));rank_calls+=2
        rank_cache[key]={'ordered_count':count,'ordered_sign_sum':sign}
    return {**contract(game,deck,target,queries,denominator,rank_cache),'rank_calls':rank_calls,**receipt}

def literal(game,deck,grid,target,witness=None):
    """Independent explicit world grouping; never separates public boards at max."""
    if witness is not None:validate_witness(game,target,witness)
    out=0
    for own in range(len(game.ranges[target])):
        worlds=[]
        for first,second,weight in game.pairs:
            if (first,second)[target]!=own:continue
            hands=(game.ranges[0][first][0],game.ranges[1][second][0])
            available=[c for c in deck if c not in (*hands[0],*hands[1])]
            for flop in combinations(available,3):
                for turn,river in permutations((c for c in available if c not in flop),2):
                    board=(*flop,turn,river)
                    ranks=[independent_rank(tuple(card_name(c) for c in (*hand,*board))) for hand in hands]
                    sign=(ranks[0]>ranks[1])-(ranks[0]<ranks[1])
                    worlds.append(((first,second),board,sign,weight))
        def visit(path,group,depth):
            node=game.nodes[game.occurrences[path]]
            if node.phase in ('fold','showdown'):
                stake,fold=game.payoffs[game.occurrences[path]]
                return (1 if target==0 else -1)*stake*Q**(DEPTH-depth)*sum(w*(sgn if fold is None else fold) for _,_,sgn,w in group)
            if node.phase=='reveal':return visit(game.children[path][0],group,depth)
            if node.state.player==target:
                if witness is not None:return visit(game.children[path][witness[own,path]],group,depth)
                return max(visit(child,group,depth) for child in game.children[path])
            vals=[]
            for action,child in enumerate(game.children[path]):
                nxt=[]
                for indices,board,sgn,w in group:
                    row=grid.get((1-target,indices[1-target],ordinal(path,board[:node.street])),uniform(len(game.children[path])))
                    if row[action]:nxt.append((indices,board,sgn,w*row[action]))
                vals.append(visit(child,nxt,depth+1))
            return sum(vals)
        out+=visit(0,worlds,0)
    denominator=2*sum(p[2] for p in game.pairs)*comb(len(deck)-4,3)*(len(deck)-7)*(len(deck)-8)*Q**DEPTH
    return Fraction(out,denominator)


def main():
    game=Game('expanded');deck=tuple(c for c in DECK if c!=35)
    first,second,_=game.pairs[0];hands=(game.ranges[0][first][0],game.ranges[1][second][0])
    flop=tuple(c for c in deck if c not in (*hands[0],*hands[1]))[:3]
    grid={}
    for seat in (0,1):
        path=next(i for i,s in enumerate(game.occurrences) if game.nodes[s].phase=='decision'
                  and game.nodes[s].street==3 and game.nodes[s].state.player==seat)
        n=len(game.children[path]);grid[seat,(first,second)[seat],ordinal(path,flop)]=tuple([Q]+[0]*(n-1))
    for seat in (0,1):
        got=evaluate(game,deck,grid,seat);want=literal(game,deck,grid,seat)
        need(got['value']==want==literal(game,deck,grid,seat,got['witnesses']),'board-blind literal and witness mismatch')
        print('PASS target',seat,'value',str(want),'queries',got['queries'],'maxima',got['maxima'],
              'rank_calls',got['rank_calls'],'prefix_tests',got['prefix_tests'],'witnesses',len(got['witnesses']))
    print('board-blind restriction; not a full visible-information best response')

if __name__=='__main__':main()
