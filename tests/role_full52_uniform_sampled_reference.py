"""Independent sparse full-deck T32 oracle for uniform 1326 x 1326 ranges.

The oracle samples one compatible private pair and one ordered full-board
runout per epoch. It never constructs the pair product or physical-world set.
"""
from fractions import Fraction
from hashlib import blake2b, sha256
from itertools import combinations
from math import comb
from types import FunctionType, SimpleNamespace
import json
import struct

from scripts.preflop_validation import independent_rank
from tests.full_deck_public_chance_reference import FULL52, card_name
from tests.role_checkpoint_continuous_reference import stage
from tests.role_proof11_expanded_sampled_reference import TraceExpanded, Fixture as ExpandedFixture
from tests.role_proof11_sampled_reference import policy_image
from tests.opponent_role_epoch_reference import allocate
from tests.role_proof11_expanded_wire_reference import forecast as native_forecast
from tests.role_proof9_cold_training_reference import world_shapes
from tests.role_proof9_quality_reference import Reference, SEEDS
from tests.virtual_frozen_value_reference import _reveal_token
from tests.virtual_role_walk_reference import D, Q, need

DOMAIN = 6
EPOCHS = 32
HOLDINGS = 1326
COMPATIBLE_BB = comb(50, 2)
NORMALIZER = HOLDINGS * COMPATIBLE_BB
RUNOUTS = comb(48, 3) * 45 * 44
CHANCE_DENOMINATOR = NORMALIZER * RUNOUTS
RECORD_BYTES = 296
DECK = tuple(FULL52)
HOLDING_ROWS = tuple(combinations(DECK, 2))
HOLDING_INDEX = {hand: index for index, hand in enumerate(HOLDING_ROWS)}


def block(seed, epoch, purpose, index):
    need(type(seed) is bytes and len(seed) == 32 and seed in SEEDS
         and 0 <= epoch < EPOCHS and 0 <= purpose < 4 and 0 <= index < 26,
         'full52 uniform independent bounded domain-6 address')
    address = struct.pack('<BBHQI', DOMAIN, purpose, 0, epoch, index)
    return struct.unpack('<8Q', blake2b(address, key=seed, person=b'OPL-role-bits-v1').digest())


def select(seed, epoch, purpose, bound, observe):
    need((purpose, bound) in ((0, NORMALIZER), (1, RUNOUTS)),
         'full52 uniform independent chance ticket extent')
    width = (bound - 1).bit_length()
    mask = (1 << width) - 1
    for index in range(8):
        observe()
        for word in block(seed, epoch, purpose, index):
            candidate = word & mask
            if candidate < bound:
                return candidate
    raise ValueError('full52 uniform bounded chance ticket exhausted')


def unrank_combination(values, choose, rank):
    """Return a lexicographic combination without materializing a table."""
    need(0 <= rank < comb(len(values), choose), 'full52 uniform combination rank')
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
            raise ValueError('full52 uniform combination unranking exhausted')
    return tuple(result)


def draw_board(available, rank):
    need(len(available) == 48 and 0 <= rank < RUNOUTS,
         'full52 uniform ordered-board extent')
    flop_rank, suffix = divmod(rank, 45 * 44)
    flop = unrank_combination(available, 3, flop_rank)
    turn_index, river_index = divmod(suffix, 44)
    remaining = tuple(card for card in available if card not in flop)
    turn = remaining[turn_index]
    river = remaining[river_index if river_index < turn_index else river_index + 1]
    return (*flop, turn, river)


class Fixture1326(ExpandedFixture):
    """Full range identities over the existing shared 388-node template."""
    def __init__(self):
        super().__init__()
        need(len(self.nodes) == 388 and len(self.paths) == 1105 and len(HOLDING_ROWS) == HOLDINGS,
             'full52 uniform shared source and complete holding census')
        self.holdings = HOLDING_ROWS
        self.ranges = tuple(tuple((hand, 1) for hand in HOLDING_ROWS) for _ in range(2))
        self.pairs = ()  # Deliberately no compatible-pair table.
        del self.game  # The base class only supplies the literal template.
        self.census = {
            'deck': list(DECK), 'holdings_per_seat': HOLDINGS,
            'compatible_pairs': NORMALIZER, 'private_normalizer': NORMALIZER,
            'compatible_opponent_hands_per_holding': COMPATIBLE_BB,
            'ordered_runouts_per_pair': RUNOUTS,
            'joint_worlds': NORMALIZER * RUNOUTS,
            'chance_denominator': CHANCE_DENOMINATOR,
            'materialized_private_pairs': 0, 'materialized_worlds': 0,
            'shared_nodes': len(self.nodes), 'shared_occurrences': len(self.paths),
        }

    def compact_key(self, ordinal, actor, holding):
        need(type(ordinal) is int and 0 <= ordinal < 1 << 64 and actor in (0, 1)
             and 0 <= holding < HOLDINGS, 'full52 uniform saved row scalar bounds')
        occurrence, length = ordinal >> 33, (ordinal >> 30) & 7
        need(occurrence < len(self.paths) and length in (0, 3, 4, 5)
             and ordinal & (((1 << 30) - 1) ^ ((1 << (6 * length)) - 1)) == 0,
             'full52 uniform compact visible ordinal canonicality')
        board = tuple((ordinal >> (6 * i)) & 63 for i in range(length))
        node_id = self.paths[occurrence]
        node = self.nodes[node_id]
        own = self.holdings[holding]
        need(node.street == length and node.phase == 'decision' and node.state.player == actor
             and len(set(board)) == length and all(card in DECK for card in board)
             and tuple(sorted(board[:3])) == board[:3] and not set(board).intersection(own)
             and len(set(DECK).difference((*own, *board))) >= 2,
             'full52 uniform visible key has a legal hidden opponent holding')
        tokens = []
        while occurrence:
            parent, action = self.parents[occurrence]
            source_node = self.nodes[self.paths[parent]]
            token = source_node.edges[action].token
            tokens.append(token if token is not None else _reveal_token(board, source_node.state.board_length))
            occurrence = parent
        return (actor, holding, tuple(reversed(tokens))), node_id, len(node.edges)


class Trace1326(TraceExpanded):
    def __init__(self, seed, fixture):
        super().__init__(seed, fixture)
        self.fixture1326 = fixture
        self.seed = seed

    def sample(self, epoch):
        private = select(self.seed, epoch, 0, NORMALIZER, self.observe_seed_block)
        board_rank = select(self.seed, epoch, 1, RUNOUTS, self.observe_seed_block)
        sb_index, bb_rank = divmod(private, COMPATIBLE_BB)
        sb = self.fixture1326.holdings[sb_index]
        bb = unrank_combination(tuple(card for card in DECK if card not in sb), 2, bb_rank)
        bb_index = HOLDING_INDEX[bb]
        hands = (sb, bb)
        available = tuple(card for card in DECK if card not in (*sb, *bb))
        board = draw_board(available, board_rank)
        ranks = [independent_rank(tuple(card_name(card) for card in (*hand, *board))) for hand in hands]
        self.latest_world = SimpleNamespace(
            private_ticket=private, board_rank=board_rank,
            holding_indices=(sb_index, bb_index), holdings=hands, board=board,
            showdown_sign=(ranks[0] > ranks[1]) - (ranks[0] < ranks[1]))
        self.latest_samples = []
        return self.latest_world

    def transcript(self, world, target, epoch, frozen):
        literal = Reference.transcript
        result = FunctionType(literal.__code__, {**literal.__globals__, 'block': block})(
            self, world, target, epoch, frozen)
        self.latest_samples.append(result)
        return result


def record(row, epoch):
    descriptor, regrets, averages, units = row
    actor, holding, ordinal, source, actions = descriptor
    need(actor in (0, 1) and 0 <= holding < HOLDINGS and ordinal >> 33 < 1105
         and source < 388 and 2 <= actions <= 4
         and len(regrets) == len(averages) == len(units) == actions
         and 1 <= epoch <= EPOCHS, 'full52 uniform exact cold descriptor')
    need((any(regrets) or any(averages))
         and all(abs(value) <= 16 * epoch * D for value in regrets)
         and all(value >= 0 for value in averages) and sum(averages) <= epoch * Q
         and tuple(units)==allocate(regrets),
         'full52 uniform exact cold numerical bounds')
    raw = struct.pack('<5Q', *descriptor)
    for regret, average, unit in zip(regrets, averages, units):
        raw += regret.to_bytes(48, 'little', signed=True) + struct.pack('<2Q', average, unit)
    need(len(raw) <= RECORD_BYTES, 'full52 uniform legacy fixed record extent')
    return raw.ljust(RECORD_BYTES, b'\0')


class AppendModel1326:
    """Independent immutable 296-byte append image with full holding indices."""
    def __init__(self):
        self.raw = bytearray()
        self.offsets = {}
        self.write_seeks = 0

    def transition(self, epoch, shapes, prior, state):
        previous = {key: bytes(self.raw[offset:offset + RECORD_BYTES])
                    for key, offset in self.offsets.items()}
        need(previous == {key: record(row, epoch - 1) for key, row in prior.items()},
             'full52 uniform exact previously committed append image')
        pending = {}
        for shape in shapes:
            key = shape[:3]
            if key in state:
                pending[key] = len(self.raw)
                self.raw.extend(record(state[key], epoch))
            else:
                need(key not in prior, 'full52 uniform retained append row cannot become empty')
        need(all(bytes(self.raw[offset:offset + RECORD_BYTES]) == previous[key]
                 for key, offset in self.offsets.items()),
             'full52 uniform immutable published offsets')
        self.offsets.update(pending)
        self.write_seeks += bool(pending)
        current = {key: bytes(self.raw[offset:offset + RECORD_BYTES])
                   for key, offset in self.offsets.items()}
        need(current == {key: record(row, epoch) for key, row in state.items()},
             'full52 uniform exact complete append stage')
        return len(pending)


def expected_training(seed, fixture):
    trace = Trace1326(seed, fixture)
    seen, owned = {}, {}
    append = AppendModel1326()
    quotas = native_forecast()['quotas']
    totals = dict.fromkeys(quotas, 0)
    first_quota_excess = None
    max_widths = dict(regret_bits=0, average_bits=0)
    epoch_rows = []
    for index in range(EPOCHS):
        raw, summary = trace.step_wire(index)
        before = owned.copy()
        rows, slots, counts, _, _, quantized, _ = stage(raw, seen, owned)
        writes = append.transition(index + 1, world_shapes(raw), before, owned)
        visit = {'rows': rows, 'slots': slots, 'encounters': sum(counts[4]), 'quantized': quantized}
        for key, value in visit.items():
            totals[key] += value
        excess = [key for key, cap in quotas.items() if totals[key] > cap]
        if first_quota_excess is None and excess:
            first_quota_excess = {'epoch': index + 1, 'excess': excess, 'totals': totals.copy()}
        for _, regrets, averages, _ in owned.values():
            max_widths['regret_bits'] = max(max_widths['regret_bits'],
                                             *(abs(value).bit_length() for value in regrets))
            max_widths['average_bits'] = max(max_widths['average_bits'],
                                              *(value.bit_length() for value in averages))
        epoch_rows.append({
            'epoch': index + 1, 'raw_sha256': sha256(raw).hexdigest(),
            'visits': visit, 'writes': writes,
            'private_ticket': summary['private_ticket'], 'board_rank': summary['board_rank'],
            'holding_indices': list(trace.latest_world.holding_indices),
            'board': list(trace.latest_world.board),
            'showdown_sign': trace.latest_world.showdown_sign,
        })
    need(owned == trace.final_state(), 'full52 uniform exact literal walk equals integer Stage state')
    for descriptor, regrets, averages, _ in owned.values():
        key, source, actions = fixture.compact_key(descriptor[2], descriptor[0], descriptor[1])
        need(source == descriptor[3] and actions == descriptor[4] and key in trace.numeric
             and all(abs(value) <= 16 * EPOCHS * D for value in regrets)
             and all(value >= 0 for value in averages) and sum(averages) <= EPOCHS * Q,
             'full52 uniform final row identity and exact cumulative bounds')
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
    fixture = Fixture1326()
    trajectories = []
    for seed in SEEDS:
        result, _ = expected_training(seed, fixture)
        trajectories.append(result)
    return {
        'status': 'verified-independent-full52-uniform-1326-sampled-trajectories',
        'domain': DOMAIN, 'epochs': EPOCHS, 'seeds': [seed.hex() for seed in SEEDS],
        'deck': list(DECK), 'private_law': {'holdings_per_seat': HOLDINGS,
                                             'compatible_pairs': NORMALIZER,
                                             'normalizer': NORMALIZER,
                                             'law': 'uniform compatible ordered holding pairs'},
        'ordered_board_law': {'per_pair': RUNOUTS, 'expression': 'C(48,3)*45*44'},
        'joint_worlds': fixture.census['joint_worlds'],
        'joint_chance_denominator': CHANCE_DENOMINATOR,
        'census': fixture.census,
        'unchanged_native_quota': native_forecast()['quotas'],
        'trajectories': trajectories, 'native_calls': 0,
        'native_admission_verified': False, 'quality_evaluated': False,
    }


if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
