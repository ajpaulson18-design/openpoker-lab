"""Exact river coverage and literal row cost for sampling a complete public board."""
from collections import Counter
from fractions import Fraction
from itertools import combinations, permutations
import json
from math import comb, factorial, prod

from tests.role_full52_coupled_response_reference import PublicTree
from tests.role_full52_coverage_ceiling_reference import (
    PARTITIONS, best_minimum, coarser, fixed_columns, iid_minimum,
)
from tests.role_full52_suit_orbit_geometry_reference import burnside_orbits
from tests.virtual_role_walk_reference import need


def board_count(deck):
    return comb(deck, 3) * (deck - 3) * (deck - 4)


def ordered_pair_count(deck):
    return comb(deck, 2) * comb(deck - 2, 2)


def board_images(board):
    images = set()
    for suits in permutations(range(4)):
        remapped = tuple(4 * (card // 4) + suits[card % 4] for card in board)
        images.add(tuple(sorted(remapped[:3])) + remapped[3:])
    return images


def exact_river_board_orbits(ranks):
    physical = Counter()
    classes = {}
    for partition in PARTITIONS:
        fixed = fixed_columns(ranks, partition, (3, 1, 1))
        exact = fixed - sum(count for prior, count in classes.items() if coarser(partition, prior))
        need(exact >= 0, 'public board nonnegative partition inversion')
        classes[partition] = exact
        physical[24 // prod(factorial(len(block)) for block in partition)] += exact
    need(all(count % size == 0 for size, count in physical.items()), 'public board integral orbit census')
    result = {size: count // size for size, count in sorted(physical.items()) if count}
    need(sum(size * count for size, count in result.items()) == board_count(4 * ranks) and
         sum(result.values()) == burnside_orbits(ranks, (3,), 2)[0],
         'public board independent Burnside and physical census')
    return result


def literal_twelve_card_orbits():
    deck = set(range(12))
    unseen = {flop + suffix for flop in combinations(sorted(deck), 3)
              for suffix in permutations(sorted(deck.difference(flop)), 2)}
    census = Counter()
    while unseen:
        images = board_images(next(iter(unseen)))
        need(images <= unseen, 'public board literal disjoint orbit partition')
        census[len(images)] += 1
        unseen.difference_update(images)
    return dict(census)


def report():
    need(literal_twelve_card_orbits() == exact_river_board_orbits(3),
         'public board exact literal twelve-card cross-check')
    deal_counts = {}
    for deck in (9, 11, 52):
        boards = board_count(deck)
        board_pairs = ordered_pair_count(deck - 5)
        worlds = ordered_pair_count(deck) * board_count(deck - 4)
        # Either generation order samples the same exact physical joint law.
        need(boards * board_pairs == worlds, 'public board joint law with both global-seat blockers')
        deal_counts[deck] = {'ordered_complete_boards': boards, 'ordered_compatible_pairs_per_board': board_pairs,
                              'physical_joint_worlds': worlds}

    tree = PublicTree()
    menu = Counter(len(tree.nodes[source].edges) for source in tree.paths
                   if tree.nodes[source].phase == 'decision' and tree.nodes[source].street == 5)
    need(menu == {2: 210, 3: 48, 4: 22}, 'public board exact named river occurrence menu')
    board = (0, 5, 10, 15, 16)
    need(len(board_images(board)) == 24, 'public board witness with trivial stabilizer')
    # Within one fixed board, distinct compatible hands have distinct joint
    # suit orbits when the board stabilizer is trivial.
    private_count = comb(52 - len(board), 2)
    rows = private_count * sum(menu.values())
    slots = private_count * sum(width * count for width, count in menu.items())
    hist = exact_river_board_orbits(13)
    total = board_count(52)
    target = Fraction(9, 10)
    return {
        'scope': 'uniform full ranges, optimistic complete river exposure, named literal betting menu',
        'exact_sampling_prior_counts': deal_counts,
        'river_board_orbits': hist,
        'best_distinct_complete_boards_for_ninety_percent_river_chance_mass': best_minimum(hist, total, target),
        'iid_expected_complete_boards_for_ninety_percent_river_chance_mass': iid_minimum(hist, total, target),
        'same_board_no_suit_stabilizer': {
            'cards': board, 'legal_own_holdings_per_seat': private_count, 'river_occurrences_by_menu_width': menu,
            'river_policy_rows': rows, 'river_action_slots': slots,
        },
        'historic_durable_driver_limits': {'indexed_rows': 1600, 'live_slots': 4200},
        'native_training_admitted': False,
        'exploitability_or_elapsed_speedup_established': False,
    }


if __name__ == '__main__':
    print(json.dumps(report(), sort_keys=True, indent=2))
