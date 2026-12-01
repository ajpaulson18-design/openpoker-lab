"""Literal ordered-world cross-check of a full expanded certificate.

This path uses visible action/reveal tokens and ranks every ordered world.
The main factored evaluator uses packed visible keys and a board-set rank cache.
"""
from fractions import Fraction
from itertools import combinations, permutations

from scripts.preflop_validation import independent_rank
from tests.full_deck_public_chance_reference import card_name
from tests.opponent_role_epoch_reference import uniform
from tests.role_proof11_factored_quality_reference import Game
from tests.role_proof11_quality_phase_reference import sparse_grid
from tests.role_proof11_sampled_reference import DECK, DEPTH, QUALITY_BITS, RUNOUTS
from tests.virtual_dyadic_training_reference import Fixture, World
from tests.virtual_frozen_value_reference import _reveal_token
from tests.virtual_role_walk_reference import Q, need

class VisibleKeys:
    terminal = Fixture.terminal

    def __init__(self, game):
        self.game = game
        self.nodes = game.nodes
        self.stakes = {
            key: min(Fraction.from_float(float(value)) for value in node.state.state.committed)
            for key, node in enumerate(game.nodes) if node.phase in ('fold', 'showdown')
        }
        self.parents = {}
        for occurrence, children in enumerate(game.children):
            for child, edge in zip(children, self.nodes[game.occurrences[occurrence]].edges):
                self.parents[child] = occurrence, edge.token

    def compact_key(self, ordinal, actor, holding):
        _, source, actions = self.game.compact_key(ordinal, actor, holding)
        occurrence, length = ordinal >> 33, (ordinal >> 30) & 7
        board = tuple((ordinal >> (6 * i)) & 63 for i in range(length))
        tokens = []
        while occurrence:
            parent, token = self.parents[occurrence]
            child = self.nodes[self.game.occurrences[occurrence]]
            tokens.append(token if token is not None else _reveal_token(board, child.street))
            occurrence = parent
        return (actor, holding, tuple(reversed(tokens))), source, actions

def literal_part(policy, kind, phase, holding):
    game = Game('expanded')
    fixture = VisibleKeys(game)
    grid, _ = sparse_grid(policy, kind, fixture)
    _, admission = game.partition(phase, holding)
    seat = 1 if phase == 'br1' else 0
    target = None if phase == 'profile' else seat
    defaults = {width: uniform(width) for width in (2, 3, 4)}
    initial = []
    for i, (first, weight_first) in enumerate(game.ranges[0]):
        for j, (second, weight_second) in enumerate(game.ranges[1]):
            indices = (i, j)
            if indices[seat] != holding or not set(first).isdisjoint(second):
                continue
            left = tuple(card for card in DECK if card not in (*first, *second))
            count = 0
            weight = weight_first * weight_second
            for flop in combinations(left, 3):
                for turn, river in permutations((card for card in left if card not in flop), 2):
                    board = (*flop, turn, river)
                    ranks = [independent_rank(tuple(card_name(c) for c in (*hand, *board))) for hand in (first, second)]
                    sign = (ranks[0] > ranks[1]) - (ranks[0] < ranks[1])
                    initial.append((World(indices, board, Fraction(weight, game.chance_denominator), sign), weight))
                    count += 1
            need(count == RUNOUTS, 'literal independent complete ordered boards')
    need(len(initial) == admission['worlds'] and sum(weight for _, weight in initial) == admission['chance_mass'],
         'literal independent global chance masses')
    visits = 0

    def walk(node_id, history, worlds, factors):
        nonlocal visits
        visits += len(worlds)
        need(visits <= admission['visit_bound'] and factors <= DEPTH, 'literal bounded world occurrence extent')
        if not worlds:
            return 0
        node = fixture.nodes[node_id]
        if node.phase in ('fold', 'showdown'):
            payoff = sum(weight * 2 * fixture.terminal(node_id, world) for world, weight in worlds)
            payoff *= -1 if target == 1 else 1
            need(payoff.denominator == 1, 'literal integral terminal units')
            return int(payoff) * Q ** (DEPTH - factors)
        if node.phase == 'reveal':
            partitions = {}
            for world, weight in worlds:
                revealed = _reveal_token(world.board, node.state.board_length)
                partitions.setdefault(revealed, []).append((world, weight))
            return sum(walk(node.edges[0].child, (*history, token), part, factors)
                       for token, part in partitions.items())
        actor = node.state.player
        if actor == target:
            return max(walk(edge.child, (*history, edge.token), worlds, factors) for edge in node.edges)
        scores = []
        for action, edge in enumerate(node.edges):
            weighted = []
            for world, weight in worlds:
                units = grid.get((actor, world.holdings[actor], history), defaults[len(node.edges)])
                if units[action]:
                    weighted.append((world, weight * units[action]))
            scores.append(walk(edge.child, (*history, edge.token), weighted, factors + 1))
        return sum(scores)

    numerator = walk(game.template.root, (), initial, 0)
    need(abs(numerator).bit_length() <= QUALITY_BITS, 'literal bounded exact numerator')
    return {'numerator': numerator, 'world_occurrence_visits': visits, 'ordered_worlds_ranked': len(initial)}
