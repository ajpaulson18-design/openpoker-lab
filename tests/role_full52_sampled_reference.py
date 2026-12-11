"""Independent sparse full-deck sampled training oracle for the expanded 3x3 ranges."""
from fractions import Fraction
from hashlib import blake2b, sha256
from math import comb
from types import FunctionType, SimpleNamespace
import json
import struct

from scripts.preflop_validation import independent_rank
from tests.full_deck_public_chance_reference import FULL52, card_name
from tests.role_checkpoint_continuous_reference import stage
from tests.role_proof11_factored_quality_reference import Game
from tests.role_proof11_sampled_reference import policy_image
from tests.role_proof11_expanded_sampled_reference import AppendModel, Fixture as ExpandedFixture, TraceExpanded
from tests.role_proof11_expanded_wire_reference import forecast as native_forecast
from tests.role_proof9_cold_training_reference import world_shapes
from tests.role_proof9_quality_reference import Reference, SEEDS
from tests.virtual_frozen_value_reference import _reveal_token
from tests.virtual_role_walk_reference import D, Q, need

DOMAIN = 5
EPOCHS = 32
CHECKPOINTS = (32,)
NORMALIZER = 82
RUNOUTS = comb(48, 3) * 45 * 44
CHANCE_DENOMINATOR = NORMALIZER * RUNOUTS
DECK = FULL52

def block(seed, epoch, purpose, index):
    need(type(seed) is bytes and len(seed) == 32 and seed in SEEDS
         and 0 <= epoch < EPOCHS and 0 <= purpose < 4 and 0 <= index < 26,
         'full52 independent bounded domain-5 address')
    address = struct.pack('<BBHQI', DOMAIN, purpose, 0, epoch, index)
    return struct.unpack('<8Q', blake2b(address, key=seed, person=b'OPL-role-bits-v1').digest())

def select(seed, epoch, purpose, bound, observe):
    need((purpose, bound) in ((0, NORMALIZER), (1, RUNOUTS)),
         'full52 independent chance ticket extent')
    width = (bound - 1).bit_length()
    for index in range(8):
        observe()
        mask = (1 << width) - 1
        for word in block(seed, epoch, purpose, index):
            candidate = word & mask
            if candidate < bound:
                return candidate
    raise ValueError('full52 bounded chance ticket exhausted')

def unrank_combination(values, choose, rank):
    """Return the rank-th lexicographic combination without building its table."""
    need(0 <= rank < comb(len(values), choose), 'full52 lexicographic combination rank')
    result = []
    start = 0
    for remaining in range(choose, 0, -1):
        for index in range(start, len(values) - remaining + 1):
            count = comb(len(values) - index - 1, remaining - 1)
            if rank < count:
                result.append(values[index])
                start = index + 1
                break
            rank -= count
        else:
            raise ValueError('full52 combination unranking exhausted')
    return tuple(result)

def draw_board(available, rank):
    """Unrank flop, then ordered turn and river in literal nested-loop order."""
    need(len(available) == 48 and 0 <= rank < RUNOUTS, 'full52 exact ordered board extent')
    flop_rank, suffix = divmod(rank, 45 * 44)
    flop = unrank_combination(available, 3, flop_rank)
    turn_index, river_index = divmod(suffix, 44)
    remaining = tuple(card for card in available if card not in flop)
    turn = remaining[turn_index]
    river = remaining[river_index if river_index < turn_index else river_index + 1]
    return (*flop, turn, river)

class Fixture52(ExpandedFixture):
    """Shared public template and support predicates, with no physical-world table."""
    def __init__(self):
        super().__init__()
        game = self.game
        self.ranges = game.ranges
        need(len(self.nodes) == 388 and len(self.paths) == 1105
             and len(FULL52) == 52 and len(game.pairs) == 7,
             'full52 shared template and weighted support census')
        total = sum(weight for _, _, weight in game.pairs)
        need(total == NORMALIZER, 'full52 compatible-pair normalizer')
        self.pairs = []
        cursor = 0
        for first, second, weight in game.pairs:
            self.pairs.append((weight, cursor, (first, second)))
            cursor += weight
        need(cursor == NORMALIZER, 'full52 contiguous private-ticket intervals')
        self.census = {
            'deck': list(FULL52), 'compatible_pairs': len(self.pairs),
            'private_normalizer': NORMALIZER, 'ordered_runouts_per_pair': RUNOUTS,
            'joint_worlds': RUNOUTS * len(self.pairs), 'chance_denominator': CHANCE_DENOMINATOR,
            'worlds_materialized': 0, 'shared_nodes': len(self.nodes), 'shared_occurrences': len(self.paths),
        }

    def compact_key(self, ordinal, actor, holding):
        need(type(ordinal) is int and 0 <= ordinal < 1 << 64 and actor in (0, 1)
             and 0 <= holding < len(self.ranges[actor]), 'full52 saved row scalar bounds')
        occurrence, length = ordinal >> 33, (ordinal >> 30) & 7
        need(occurrence < len(self.paths) and length in (0, 3, 4, 5)
             and ordinal & (((1 << 30) - 1) ^ ((1 << (6 * length)) - 1)) == 0,
             'full52 compact visible ordinal canonicality')
        board = tuple((ordinal >> (6 * i)) & 63 for i in range(length))
        node_id = self.paths[occurrence]
        node = self.nodes[node_id]
        own = self.ranges[actor][holding][0]
        need(node.street == length and node.phase == 'decision' and node.state.player == actor
             and len(set(board)) == length and all(card in FULL52 for card in board)
             and tuple(sorted(board[:3])) == board[:3] and not set(board).intersection(own)
             and any(not set(board).intersection(other) and not set(own).intersection(other)
                     for other, _ in self.ranges[1 - actor]),
             'full52 visible row is physically supported by compatible hidden holding')
        tokens = []
        while occurrence:
            parent, action = self.parents[occurrence]
            source_node = self.nodes[self.paths[parent]]
            token = source_node.edges[action].token
            tokens.append(token if token is not None else _reveal_token(board, source_node.state.board_length))
            occurrence = parent
        return (actor, holding, tuple(reversed(tokens))), node_id, len(node.edges)

class Trace52(TraceExpanded):
    def __init__(self, seed, fixture):
        super().__init__(seed, fixture)
        self.fixture52 = fixture
        self.seed = seed

    def sample(self, epoch):
        private = select(self.seed, epoch, 0, NORMALIZER, self.observe_seed_block)
        board_rank = select(self.seed, epoch, 1, RUNOUTS, self.observe_seed_block)
        for weight, start, indices in self.fixture52.pairs:
            if start <= private < start + weight:
                hands = tuple(self.fixture52.holdings[seat][indices[seat]] for seat in (0, 1))
                available = tuple(card for card in FULL52 if card not in (*hands[0], *hands[1]))
                board = draw_board(available, board_rank)
                ranks = [independent_rank(tuple(card_name(card) for card in (*hand, *board)))
                         for hand in hands]
                self.latest_world = SimpleNamespace(
                    private_ticket=private, board_rank=board_rank, holding_indices=indices,
                    holdings=hands, board=board,
                    showdown_sign=(ranks[0] > ranks[1]) - (ranks[0] < ranks[1]))
                self.latest_samples = []
                return self.latest_world
        raise ValueError('full52 private ticket lies outside compatible-pair support')

    def transcript(self, world, target, epoch, frozen):
        literal = Reference.transcript
        result = FunctionType(literal.__code__, {**literal.__globals__, 'block': block})(
            self, world, target, epoch, frozen)
        self.latest_samples.append(result)
        return result

def expected_training(seed, fixture):
    trace = Trace52(seed, fixture)
    seen, owned = {}, {}
    append = AppendModel()
    epoch_rows = []
    totals = dict.fromkeys(native_forecast()['quotas'], 0)
    first_quota_excess = None
    max_widths = dict(regret_bits=0, average_bits=0)
    for index in range(EPOCHS):
        raw, summary = trace.step_wire(index)
        before = owned.copy()
        rows, slots, counts, _, _, quantized, _ = stage(raw, seen, owned)
        writes = append.transition(index + 1, world_shapes(raw), before, owned)
        visit = {'rows': rows, 'slots': slots, 'encounters': sum(counts[4]), 'quantized': quantized}
        for key, value in visit.items():
            totals[key] += value
        excess = [key for key, cap in native_forecast()['quotas'].items() if totals[key] > cap]
        if first_quota_excess is None and excess:
            first_quota_excess = {'epoch': index + 1, 'excess': excess, 'totals': totals.copy()}
        for _, regrets, averages, _ in owned.values():
            max_widths['regret_bits'] = max(max_widths['regret_bits'], *(abs(x).bit_length() for x in regrets))
            max_widths['average_bits'] = max(max_widths['average_bits'], *(x.bit_length() for x in averages))
        epoch_rows.append({
            'epoch': index + 1, 'raw_sha256': sha256(raw).hexdigest(),
            'visits': visit, 'writes': writes,
            'private_ticket': summary['private_ticket'], 'board_rank': summary['board_rank'],
            'holding_indices': list(trace.latest_world.holding_indices),
            'board': list(trace.latest_world.board),
            'showdown_sign': trace.latest_world.showdown_sign,
        })
    expected_state = trace.final_state()
    need(owned == expected_state, 'full52 exact literal walk equals integer Stage state')
    for descriptor, regrets, averages, units in owned.values():
        key, source, actions = fixture.compact_key(descriptor[2], descriptor[0], descriptor[1])
        need(source == descriptor[3] and actions == descriptor[4] and key in trace.numeric
             and all(abs(x) <= 16 * EPOCHS * D for x in regrets)
             and all(x >= 0 for x in averages) and sum(averages) <= EPOCHS * Q,
             'full52 final row identity and exact cumulative numerical bounds')
    policy = policy_image(owned)
    return {
        'seed': seed.hex(), 'epochs': epoch_rows, 'totals': totals,
        'first_quota_excess': first_quota_excess,
        'final_rows': len(owned), 'final_slots': sum(row[0][4] for row in owned.values()),
        'policy_sha256': sha256(policy).hexdigest(),
        'append_sha256': sha256(bytes(append.raw)).hexdigest(),
        'append_bytes': len(append.raw), 'max_observed_widths': max_widths,
        'seed_blocks': trace.seed_blocks, 'seed_action_words': trace.seed_action_words,
        'reference_receipt': trace.meter.receipt(),
    }, policy

def report():
    fixture = Fixture52()
    trajectories = []
    policies = []
    for seed in SEEDS:
        result, policy = expected_training(seed, fixture)
        trajectories.append(result)
        policies.append(policy)
    return {
        'status': 'verified-independent-full52-sampled-trajectories',
        'domain': DOMAIN, 'epochs': EPOCHS, 'seeds': [seed.hex() for seed in SEEDS],
        'deck': list(FULL52), 'private_law': {'compatible_pairs': 7, 'normalizer': NORMALIZER},
        'ordered_board_law': {'per_pair': RUNOUTS, 'expression': 'C(48,3)*45*44'},
        'joint_worlds': fixture.census['joint_worlds'],
        'joint_chance_denominator': CHANCE_DENOMINATOR,
        'census': fixture.census,
        'trajectories': trajectories, 'native_calls': 0,
        'quality_evaluated': False, 'native_admission_verified': False,
    }

if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
