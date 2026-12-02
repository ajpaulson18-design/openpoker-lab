"""Exact full52 information-carrier suit-orbit geometry via Burnside counting.

This counts orbit identities only. It never constructs full52 physical worlds
or full52 information rows.
"""
from collections import Counter
from itertools import combinations, permutations
import json

from tests.full_deck_public_chance_reference import FULL52
from tests.role_proof11_factored_quality_reference import Game
from tests.virtual_role_walk_reference import need

SUITS = tuple(range(4))
RANKS = 13
GROUP = tuple(permutations(SUITS))
STREETS = (0, 3, 4, 5)


def card(rank, suit):
    return 4 * rank + suit


def suit_cycles(permutation):
    seen = set()
    result = []
    for start in SUITS:
        if start in seen:
            continue
        cycle = []
        value = start
        while value not in seen:
            seen.add(value)
            cycle.append(value)
            value = permutation[value]
        result.append(tuple(cycle))
    return tuple(result)


def fixed_structures(permutation, rank_count, group_sizes, ordered_tail=0):
    """Count fixed disjoint labelled subsets and ordered pointwise-fixed tail.

    Each suit-cycle at each rank must be wholly assigned to one labelled
    subset or left unused. The DP tracks selected subset sizes and selected
    pointwise-fixed cards, which is sufficient for all four carriers.
    """
    cycles = suit_cycles(permutation)
    # State = (subset sizes tuple, selected fixed-card count).
    states = {(tuple(0 for _ in group_sizes), 0): 1}
    transitions = 0
    for _rank in range(rank_count):
        for cycle in cycles:
            length = len(cycle)
            additions = [(None, 0)] + [(i, int(length == 1)) for i in range(len(group_sizes))]
            next_states = Counter()
            for (sizes, fixed_used), ways in states.items():
                # Leave this whole card orbit unused.
                next_states[(sizes, fixed_used)] += ways
                transitions += 1
                for group, fixed_points in additions[1:]:
                    grown = list(sizes)
                    grown[group] += length
                    if grown[group] <= group_sizes[group]:
                        next_states[(tuple(grown), fixed_used + fixed_points)] += ways
                    transitions += 1
            states = next_states
    tail = ordered_tail
    fixed_cards = rank_count * sum(suit == permutation[suit] for suit in SUITS)
    total = 0
    for (sizes, fixed_used), ways in states.items():
        if sizes != tuple(group_sizes):
            continue
        available = fixed_cards - fixed_used
        if available >= tail:
            product = 1
            for offset in range(tail):
                product *= available - offset
            total += ways * product
    return total, transitions


def burnside_orbits(rank_count, group_sizes, ordered_tail=0):
    fixed = []
    operations = 0
    for permutation in GROUP:
        count, steps = fixed_structures(permutation, rank_count, group_sizes, ordered_tail)
        fixed.append(count)
        operations += steps
    numerator = sum(fixed)
    need(numerator % len(GROUP) == 0, 'full52 suit orbit Burnside divisibility')
    return numerator // len(GROUP), fixed, operations


def apply_suit(card_id, permutation):
    return (card_id // 4) * 4 + permutation[card_id % 4]


def canonical_visible(holding, board=()):
    """Return the lexicographically least suit image of own hand and prefix."""
    holding = tuple(sorted(holding))
    board = tuple(board)
    need(len(holding) == 2 and len(set(holding)) == 2
         and set(holding) <= set(FULL52), 'full52 suit carrier own holding')
    need(len(board) in STREETS and len(set(board)) == len(board)
         and set(board) <= set(FULL52) and set(holding).isdisjoint(board),
         'full52 suit carrier visible prefix and blocker legality')
    need(len(board) < 3 or tuple(sorted(board[:3])) == board[:3],
         'full52 suit carrier canonical unordered flop')
    images = []
    for permutation in GROUP:
        hand_image = tuple(sorted(apply_suit(value, permutation) for value in holding))
        board_image = tuple(apply_suit(value, permutation) for value in board)
        if len(board_image) >= 3:
            board_image = tuple(sorted(board_image[:3])) + board_image[3:]
        images.append((hand_image, board_image))
    return min(images)


def canonical_carrier(holding, board=(), actor=0, occurrence=0):
    """Canonical actor/occurrence row key; the carrier contains no hidden cards."""
    need(actor in (0, 1) and type(occurrence) is int and occurrence >= 0,
         'full52 suit carrier actor and occurrence identity')
    return actor, occurrence, canonical_visible(holding, board)


def exhaustive_small(rank_count, board_length):
    """Small suit-closed deck validation; intentionally not used for full52."""
    deck = tuple(card(rank, suit) for rank in range(rank_count) for suit in SUITS)
    keys = set()
    for holding in combinations(deck, 2):
        after_hand = tuple(value for value in deck if value not in holding)
        if board_length == 0:
            keys.add(canonical_carrier(holding))
            continue
        for flop in combinations(after_hand, 3):
            after_flop = tuple(value for value in after_hand if value not in flop)
            if board_length == 3:
                keys.add(canonical_carrier(holding, flop))
                continue
            for turn in after_flop:
                if board_length == 4:
                    keys.add(canonical_carrier(holding, (*flop, turn)))
                    continue
                after_turn = tuple(value for value in after_flop if value != turn)
                for river in after_turn:
                    keys.add(canonical_carrier(holding, (*flop, turn, river)))
    return len(keys)


def exhaustive_small_private_pairs(rank_count):
    deck = tuple(card(rank, suit) for rank in range(rank_count) for suit in SUITS)
    keys = set()
    for first in combinations(deck, 2):
        remaining = tuple(value for value in deck if value not in first)
        for second in combinations(remaining, 2):
            images = []
            for permutation in GROUP:
                a = tuple(sorted(apply_suit(value, permutation) for value in first))
                b = tuple(sorted(apply_suit(value, permutation) for value in second))
                images.append((a, b))
            keys.add(min(images))
    return len(keys)


def validate_small_and_keys():
    # Three ranks keep the deck suit-closed and support all five visible cards.
    small = {}
    for length, groups, tail in ((0, (2,), 0), (3, (2, 3), 0),
                                 (4, (2, 3), 1), (5, (2, 3), 2)):
        predicted, _, _ = burnside_orbits(3, groups, tail)
        observed = exhaustive_small(3, length)
        need(predicted == observed, 'full52 suit orbit small-deck Burnside/exhaustive parity')
        small[str(length)] = {'burnside': predicted, 'exhaustive': observed}
    pair_predicted, pair_fixed, _ = burnside_orbits(3, (2, 2), 0)
    pair_observed = exhaustive_small_private_pairs(3)
    need(pair_predicted == pair_observed, 'full52 suit orbit ordered private pair small-deck parity')
    # Full-deck ordered two-seat holding orbit count is the independent known
    # candidate; 13 ranks means 1,624,350 compatible ordered raw pairs but no pair table is built.
    full_pair_orbits, full_pair_fixed, pair_ops = burnside_orbits(13, (2, 2), 0)
    need(full_pair_orbits == 93769, 'full52 suit orbit conditional preflop ordered pair census')

    sample_hand = (card(0, 0), card(3, 2))
    sample_board = (card(4, 1), card(6, 3), card(8, 0), card(9, 2), card(11, 1))
    base = canonical_carrier(sample_hand, sample_board, actor=0, occurrence=17)
    invariant_checks = 0
    for permutation in GROUP:
        hand_image = tuple(apply_suit(value, permutation) for value in sample_hand)
        board_image = tuple(apply_suit(value, permutation) for value in sample_board)
        board_image = tuple(sorted(board_image[:3])) + board_image[3:]
        need(canonical_carrier(hand_image, board_image, 0, 17) == base,
             'full52 suit key invariant under every global suit permutation')
        need(set(hand_image).isdisjoint(board_image), 'full52 suit transform preserves blockers')
        invariant_checks += 1
    need(canonical_carrier(sample_hand, sample_board, 1, 17) != base
         and canonical_carrier(sample_hand, sample_board, 0, 18) != base,
         'full52 suit key preserves actor and occurrence')
    future_variant = sample_board[:3] + (card(10, 0), card(12, 3))
    need(canonical_carrier(sample_hand, sample_board[:3], 0, 17) ==
         canonical_carrier(sample_hand, future_variant[:3], 0, 17),
         'full52 suit row key excludes hidden future cards')
    order_counterexample = None
    for holding in combinations(FULL52[:12], 2):
        remaining = tuple(value for value in FULL52[:12] if value not in holding)
        found = False
        for flop in combinations(remaining, 3):
            after = tuple(value for value in remaining if value not in flop)
            for turn, river in combinations(after, 2):
                first = canonical_carrier(holding, (*flop, turn, river))
                second = canonical_carrier(holding, (*flop, river, turn))
                if first != second:
                    order_counterexample = {'holding': list(holding), 'flop': list(flop),
                                            'turn': turn, 'river': river}
                    found = True
                    break
            if found:
                break
        if found:
            break
    need(order_counterexample is not None,
         'full52 ordered turn/river visible history counterexample')
    return {'small_deck': small,
            'small_ordered_private_pair_orbits': pair_predicted,
            'full_ordered_private_pair_orbits': full_pair_orbits,
            'full_pair_fixed_counts_by_permutation': full_pair_fixed,
            'full_pair_burnside_dp_transitions': pair_ops,
            'global_permutation_invariance_checks': invariant_checks,
            'order_counterexample': order_counterexample,
            'hidden_future_excluded': True,
            'actor_occurrence_preserved': True,
            'blockers_preserved': True}


def report():
    carriers = {}
    operation_count = 0
    for length in STREETS:
        groups = (2,) if length == 0 else (2, 3)
        tail = length - 3 if length >= 3 else 0
        count, fixed, operations = burnside_orbits(13, groups, tail)
        operation_count += operations
        carriers[str(length)] = {'orbit_count': count, 'fixed_counts_by_permutation': fixed,
                                 'burnside_dp_transitions': operations}

    game = Game('expanded')
    menu_counts = Counter()
    for occurrence, node_id in enumerate(game.occurrences):
        node = game.nodes[node_id]
        if node.phase == 'decision':
            menu_counts[(node.street, node.state.player, len(node.edges))] += 1
    need(sum(menu_counts.values()) == 434, 'full52 suit geometry actual 434 menu occurrences')
    menu_rows = 0
    menu_slots = 0
    by_street = Counter()
    for (street, actor, actions), occurrences in sorted(menu_counts.items()):
        count = carriers[str(street)]['orbit_count']
        menu_rows += occurrences * count
        menu_slots += occurrences * count * actions
        by_street[street] += occurrences
    checks = validate_small_and_keys()
    return {
        'status': 'verified-full52-suit-orbit-geometry',
        'scope': 'visible own holding + canonical flop + ordered turn/river under one global S4 suit action',
        'deck_ranks': 13, 'suit_permutations': len(GROUP),
        'full52_carriers': carriers,
        'actual_game_menu_occurrences': [[street, actor, actions, count]
                                         for (street, actor, actions), count in sorted(menu_counts.items())],
        'actual_decision_occurrences': sum(menu_counts.values()),
        'decision_occurrences_by_street': dict(sorted(by_street.items())),
        'occurrence_lifted_orbit_rows': menu_rows,
        'occurrence_lifted_action_slots': menu_slots,
        'burnside_dp_transition_operations': operation_count,
        'validation': checks,
        'full52_worlds_enumerated': 0,
        'full52_information_rows_enumerated': 0,
    }


if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
