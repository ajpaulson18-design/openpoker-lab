"""Bounded exact whole-game quality partitioned by a player's known own holding."""
from collections import Counter
from fractions import Fraction
from itertools import combinations, permutations
from math import comb

from scripts.private_support_geometry import geometry
from scripts.preflop_validation import independent_rank
from tests.full_deck_public_chance_reference import card_name
from tests.opponent_role_epoch_reference import uniform
from tests.role_private_support_geometry_reference import LARGER, NARROW, forecast_larger
from tests.role_proof11_quality_phase_reference import KINDS, PHASES, sparse_grid
from tests.role_proof11_sampled_reference import DECK, DEPTH, OCCURRENCES, QUALITY_BITS, RUNOUTS, digest
from tests.role_proof9_quality_reference import TARGET
from tests.virtual_betting_template_reference import build_reference_template
from tests.virtual_frozen_update_reference import _template_case
from tests.virtual_role_walk_reference import Q, need

DOMAINS = {'narrow': NARROW, 'expanded': LARGER}
EXPECTED_LAWS = {'narrow': (3, 29), 'expanded': (7, 82)}
DECK_SET = frozenset(DECK)
# Separately admit the small geometry calculation, physical key checks and
# partition report overhead alongside the established per-scalar model.
PARTITION_OVERHEAD = {'work': 2_097_152, 'created_bits': 33_554_432, 'entries': 8192}
PREFIX_MASK = {length: (1 << (6 * length)) - 1 for length in (0, 3, 4, 5)}
UNIFORM = {width: uniform(width) for width in (2, 3, 4)}

class Game:
    def __init__(self, domain):
        need(domain in DOMAINS, 'factored certificate exact physical domain')
        self.domain = domain
        self.ranges = DOMAINS[domain]
        self.template = build_reference_template(_template_case())
        self.nodes = self.template.nodes
        self.occurrences = [self.template.root]
        self.children = []
        source = Counter()
        self.payoffs = {}
        for node_id in self.occurrences:
            node = self.nodes[node_id]
            children = tuple(range(len(self.occurrences), len(self.occurrences) + len(node.edges)))
            need(len(self.occurrences) + len(children) <= OCCURRENCES, 'factored fixed occurrence cap')
            self.children.append(children)
            self.occurrences.extend(edge.child for edge in node.edges)
            if node.phase == 'decision':
                source[node.street, node.state.player, len(node.edges)] += 1
            elif node.phase in ('fold', 'showdown'):
                stake = 2 * min(Fraction.from_float(float(value)) for value in node.state.state.committed)
                need(stake.denominator == 1 and 0 <= stake <= 16, 'factored exact terminal payoff extent')
                sign = 1 if node.state.winner == 0 else -1
                self.payoffs[node_id] = (int(stake), sign if node.phase == 'fold' else None)
        need(len(self.occurrences) == OCCURRENCES and len(self.nodes) == 388, 'factored exact shared template census')
        self.source = [(*key, count) for key, count in sorted(source.items())]
        self.pairs = [
            (first, second, first_weight * second_weight)
            for first, (first_cards, first_weight) in enumerate(self.ranges[0])
            for second, (second_cards, second_weight) in enumerate(self.ranges[1])
            if set(first_cards).isdisjoint(second_cards)
        ]
        self.normalizer = sum(weight for _, _, weight in self.pairs)
        need((len(self.pairs), self.normalizer) == EXPECTED_LAWS[domain], 'factored exact blocker-conditioned law')
        self.chance_denominator = RUNOUTS * self.normalizer
        self.value_denominator = 2 * self.chance_denominator * Q**DEPTH

    def compact_key(self, ordinal, actor, holding):
        need(type(ordinal) is int and 0 <= ordinal < 1 << 64 and actor in (0, 1)
             and 0 <= holding < len(self.ranges[actor]), 'factored exact policy row identity')
        occurrence, length = ordinal >> 33, (ordinal >> 30) & 7
        need(occurrence < len(self.occurrences) and length in PREFIX_MASK
             and ordinal & ((1 << 30) - 1) & ~PREFIX_MASK[length] == 0, 'factored ordered visible ordinal')
        node_id = self.occurrences[occurrence]
        node = self.nodes[node_id]
        board = tuple((ordinal >> (6 * slot)) & 63 for slot in range(length))
        cards = set(board)
        own = self.ranges[actor][holding][0]
        need(node.street == length and node.phase == 'decision' and node.state.player == actor
             and len(cards) == length and cards <= DECK_SET and tuple(sorted(board[:3])) == board[:3]
             and cards.isdisjoint(own)
             and any(cards.isdisjoint(other) and set(own).isdisjoint(other) for other, _ in self.ranges[1 - actor]),
             'factored exact physical support for saved row')
        return (actor, holding, ordinal), node_id, len(node.edges)

    def partition(self, phase, holding):
        need(phase in PHASES, 'factored exact scalar phase')
        seat = 1 if phase == 'br1' else 0
        need(type(holding) is int and 0 <= holding < len(self.ranges[seat]), 'factored exact holding index')
        pairs = [pair for pair in self.pairs if pair[seat] == holding]
        local = list(self.ranges)
        local[seat] = (local[seat][holding],)
        census = geometry(DECK, local, self.source)
        worlds = RUNOUTS * len(pairs)
        mass = RUNOUTS * sum(pair[2] for pair in pairs)
        need(census['joint_worlds'] == worlds and census['chance_denominator'] == mass,
             'factored geometry independently agrees with global-law restriction')
        projected = forecast_larger(census)
        caps = projected['unchanged_caps']
        reservation = {name: projected['reference_cost'][name] + PARTITION_OVERHEAD[name] for name in caps}
        need(all(reservation[name] <= cap for name, cap in caps.items()), 'factored scalar preflight exceeds unchanged caps')
        return pairs, {
            'partition_seat': seat, 'holding': holding, 'worlds': worlds, 'chance_mass': mass,
            'chance_denominator': self.chance_denominator,
            'value_denominator': self.value_denominator,
            'rows': census['full_information_rows'], 'slots': census['full_action_slots'],
            'visit_bound': projected['world_occurrence_visits'], 'reservation': reservation, 'caps': caps,
        }

    def worlds(self, pairs, expected):
        values = []
        ranked_boards = 0
        for first, second, weight in pairs:
            holdings = (first, second)
            hands = (self.ranges[0][first][0], self.ranges[1][second][0])
            available = tuple(card for card in DECK if all(card not in hand for hand in hands))
            # Showdown rank depends on the five-card set. The public key
            # below still preserves flop, turn and river reveal order.
            signs = {}
            for board_set in combinations(available, 5):
                ranks = [independent_rank(tuple(card_name(card) for card in (*hand, *board_set))) for hand in hands]
                signs[board_set] = (ranks[0] > ranks[1]) - (ranks[0] < ranks[1])
            need(len(signs) == comb(7, 5), 'factored complete rank-set census')
            ranked_boards += len(signs)
            start = len(values)
            for flop in combinations(available, 3):
                for turn, river in permutations((card for card in available if card not in flop), 2):
                    board = (*flop, turn, river)
                    public = sum(card << (6 * slot) for slot, card in enumerate(board))
                    sign = signs[tuple(sorted(board))]
                    values.append(((holdings, public, sign), weight))
            need(len(values) - start == RUNOUTS, 'factored complete ordered runout partition')
        need(len(values) == expected['worlds'] and sum(weight for _, weight in values) == expected['chance_mass'],
             'factored exactly weighted partition worlds')
        return values, ranked_boards

def scalar_part(policy, kind, domain, phase, holding):
    game = Game(domain)
    pairs, admission = game.partition(phase, holding)
    grid, slots = sparse_grid(policy, kind, game)
    values, ranked_boards = game.worlds(pairs, admission)
    target = None if phase == 'profile' else admission['partition_seat']
    orientation = -1 if target == 1 else 1
    visits = lookups = defaults = width = 0

    def checked(value):
        nonlocal width
        width = max(width, abs(value).bit_length())
        need(width <= QUALITY_BITS, 'factored bounded exact integer width')
        return value

    def visit(occurrence, public, group, used):
        nonlocal visits, lookups, defaults
        visits += len(group)
        need(visits <= admission['visit_bound'] and used <= DEPTH, 'factored bounded exact world visits')
        if not group:
            return 0
        node_id = game.occurrences[occurrence]
        node = game.nodes[node_id]
        children = game.children[occurrence]
        if node_id in game.payoffs:
            stake, fold_sign = game.payoffs[node_id]
            signed_mass = 0
            for (_, _, showdown_sign), weight in group:
                signed_mass = checked(signed_mass + weight * (showdown_sign if fold_sign is None else fold_sign))
            return checked((orientation * stake * signed_mass) << (52 * (DEPTH - used)))
        if node.phase == 'reveal':
            partitions = {}
            mask = PREFIX_MASK[node.state.board_length]
            for world, weight in group:
                partitions.setdefault(world[1] & mask, []).append((world, weight))
            return checked(sum(visit(children[0], prefix, part, used) for prefix, part in partitions.items()))
        actor = node.state.player
        if actor == target:
            # This partition fixes only the responding player's known hand.
            # Each action value sums all compatible hidden worlds in the
            # visible information set before the maximizing choice.
            return max(visit(child, public, group, used) for child in children)
        need(used < DEPTH, 'factored Q52 reach depth')
        ordinal = (occurrence << 33) | (node.street << 30) | public
        parts = [[] for _ in children]
        for world, weight in group:
            units = grid.get((actor, world[0][actor], ordinal))
            lookups += 1
            if units is None:
                units = UNIFORM[len(children)]
                defaults += 1
            for index, unit in enumerate(units):
                if unit:
                    parts[index].append((world, checked(weight * unit)))
        return checked(sum(visit(child, public, part, used + 1) for child, part in zip(children, parts)))

    numerator = visit(0, 0, values, 0)
    need(defaults <= lookups <= visits and abs(numerator) <= 16 * admission['chance_mass'] * Q**DEPTH,
         'factored exact part scalar and lookup receipt')
    saved_cost = {'work': 64 * (admission['visit_bound'] - visits),
                  'created_bits': 8 * QUALITY_BITS * (admission['visit_bound'] - visits), 'entries': 0}
    observed = {name: admitted - saved_cost[name] for name, admitted in admission['reservation'].items()}
    return {
        'domain': domain, 'kind': kind, 'phase': phase, 'policy_sha256': digest(policy),
        'admission': admission, 'numerator': numerator, 'retained_rows': len(grid), 'retained_slots': slots,
        'receipt': {'world_occurrence_visits': visits, 'largest_integer_bits': width,
                    'policy_lookups': lookups, 'implicit_default_lookups': defaults,
                    'ranked_board_sets': ranked_boards, 'rank_seven_card_calls': 2 * ranked_boards,
                    'bound_on_observed_visits': observed},
    }

def combine(policy, kind, game, results):
    need(kind in KINDS and set(results) == set(PHASES), 'factored complete named quality scope')
    scalars = {}
    for phase in PHASES:
        seat = 1 if phase == 'br1' else 0
        parts = results[phase]
        need(len(parts) == len(game.ranges[seat]), 'factored complete own-holding inventory')
        total = mass = worlds = 0
        for holding, part in enumerate(parts):
            _, admission = game.partition(phase, holding)
            need(part['domain'] == game.domain and part['kind'] == kind and part['phase'] == phase
                 and part['policy_sha256'] == digest(policy) and part['admission'] == admission,
                 'factored exact domain, immutable policy, phase and holding identity')
            numerator = part['numerator']
            need(type(numerator) is int and abs(numerator) <= 16 * admission['chance_mass'] * Q**DEPTH,
                 'factored scalar numerator outside reserved payoff extent')
            total += numerator
            mass += admission['chance_mass']
            worlds += admission['worlds']
        need(mass == game.chance_denominator and worlds == RUNOUTS * len(game.pairs),
             'factored disjoint partition sum preserves global mass and world support')
        scalars[phase] = Fraction(total, game.value_denominator)
    profile = scalars['profile']
    gains = (scalars['br0'] - profile, scalars['br1'] + profile)
    need(min(gains) >= 0, 'factored global legal best responses dominate profile')
    exploitability = sum(gains) / 2
    return {'profile_sb': str(profile), 'profile_bb': str(-profile),
            'best_responses': [str(scalars['br0']), str(scalars['br1'])],
            'gains': list(map(str, gains)), 'exploitability': str(exploitability),
            'exploitability_bb': float(exploitability), 'passed_target': exploitability <= TARGET}
