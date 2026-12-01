"""Prospective sparse exact expanded-range T32 trajectories with a distinct seed address."""
from collections import Counter
from fractions import Fraction
from hashlib import blake2b
from itertools import combinations, permutations
from types import FunctionType, SimpleNamespace
import json
import struct

from scripts.matrix_free_certificate_budget import Budget
from scripts.preflop_validation import independent_rank
from tests.full_deck_public_chance_reference import card_name
from tests.role_checkpoint_continuous_reference import stage
from tests.role_checkpoint_split_reference import PER_WORLD_BITS
from tests.role_proof11_factored_quality_reference import DECK, Game
from tests.role_proof11_sampled_reference import EPOCHS, RUNOUTS, Trace11, digest, policy_image
from tests.role_proof9_budget32_reference import forecast
from tests.role_proof9_cold_training_reference import world_shapes
from tests.opponent_role_epoch_reference import allocate
from tests.role_proof9_quality_reference import Reference, SEEDS
from tests.virtual_frozen_value_reference import _reveal_token
from tests.virtual_role_walk_reference import D, Q, need

PROSPECTIVE_DOMAIN = 4
NORMALIZER = 82

def block(seed, epoch, purpose, index):
    need(seed in SEEDS and 0 <= epoch < EPOCHS and 0 <= purpose < 4 and 0 <= index < 26,
         'expanded prospective seeded address')
    address = struct.pack('<BBHQI', PROSPECTIVE_DOMAIN, purpose, 0, epoch, index)
    return struct.unpack('<8Q', blake2b(address, key=seed, person=b'OPL-role-bits-v1').digest())

def select(seed, epoch, purpose, bound, observe):
    width = (bound - 1).bit_length()
    for index in range(8):
        observe()
        for value in block(seed, epoch, purpose, index):
            candidate = value & ((1 << width) - 1)
            if candidate < bound:
                return candidate
    raise ValueError('expanded prospective bounded ticket exhausted')

class Fixture:
    def __init__(self):
        self.game = Game('expanded')
        self.template = self.game.template
        self.nodes = self.game.nodes
        self.holdings = tuple(tuple(cards for cards, _ in side) for side in self.game.ranges)
        self.stakes = {node: Fraction(stake, 2) for node, (stake, _) in self.game.payoffs.items()}
        self.paths = self.game.occurrences
        self.children = {(parent, action): child for parent, edges in enumerate(self.game.children)
                         for action, child in enumerate(edges)}
        self.parents = {child: (parent, action) for (parent, action), child in self.children.items()}

    def compact_key(self, ordinal, actor, holding):
        _, source, actions = self.game.compact_key(ordinal, actor, holding)
        occurrence, length = ordinal >> 33, (ordinal >> 30) & 7
        visible = tuple((ordinal >> (6 * i)) & 63 for i in range(length))
        history = []
        while occurrence:
            parent, action = self.parents[occurrence]
            node = self.nodes[self.paths[parent]]
            token = node.edges[action].token
            history.append(token if token is not None else _reveal_token(visible, node.state.board_length))
            occurrence = parent
        return (actor, holding, tuple(reversed(history))), source, actions

class TraceExpanded(Trace11):
    def __init__(self, seed, fixture):
        self.seed = seed
        self.fixture = fixture
        self.paths, self.children, self.stakes = fixture.paths, fixture.children, fixture.stakes
        self.nodes = fixture.nodes
        self.transport, self.numeric, self.policy = {}, {}, {}
        self.rule = 'first'
        self.seed_blocks = self.seed_action_words = 0
        self.meter = Budget({'work': EPOCHS * 500_000, 'entries': 600_000,
                             'created_bits': EPOCHS * PER_WORLD_BITS, 'integer_bits': 4096})

    def sample(self, epoch):
        private = select(self.seed, epoch, 0, NORMALIZER, self.observe_seed_block)
        board_rank = select(self.seed, epoch, 1, RUNOUTS, self.observe_seed_block)
        cursor = private
        for i, j, weight in self.fixture.game.pairs:
            if cursor < weight:
                break
            cursor -= weight
        else:
            raise ValueError('expanded prospective ticket outside weighted compatible pairs')
        hands = (self.fixture.holdings[0][i], self.fixture.holdings[1][j])
        left = tuple(card for card in DECK if card not in (*hands[0], *hands[1]))
        flop_rank, suffix = divmod(board_rank, 12)
        flops = tuple(combinations(left, 3))
        flop = flops[flop_rank]
        turn, river = tuple(permutations(tuple(card for card in left if card not in flop), 2))[suffix]
        board = (*flop, turn, river)
        ranks = [independent_rank(tuple(card_name(card) for card in (*hand, *board))) for hand in hands]
        self.latest_world = SimpleNamespace(private_ticket=private, board_rank=board_rank, holding_indices=(i, j),
                                            holdings=hands, board=board,
                                            showdown_sign=(ranks[0] > ranks[1]) - (ranks[0] < ranks[1]))
        self.latest_samples = []
        return self.latest_world

    def transcript(self, world, target, epoch, frozen):
        literal = Reference.transcript
        result = FunctionType(literal.__code__, {**literal.__globals__, 'block': block})(self, world, target, epoch, frozen)
        self.latest_samples.append(result)
        return result

def record(row, epoch):
    descriptor, regrets, averages, units = row
    actor, holding, ordinal, source, actions = descriptor
    need(actor in (0, 1) and 0 <= holding < 3 and ordinal >> 33 < 1105 and source < 388
         and 2 <= actions <= 4 and len(regrets) == len(averages) == len(units) == actions
         and 1 <= epoch <= EPOCHS, 'expanded exact cold descriptor')
    need((any(regrets) or any(averages)) and all(abs(value) <= 16 * epoch * D for value in regrets)
         and all(value >= 0 for value in averages) and sum(averages) <= epoch * Q
         and tuple(units) == allocate(regrets), 'expanded exact cold numerical bounds')
    raw = struct.pack('<5Q', *descriptor)
    for regret, average, unit in zip(regrets, averages, units):
        raw += regret.to_bytes(48, 'little', signed=True) + struct.pack('<2Q', average, unit)
    return raw.ljust(296, b'\0')

class AppendModel:
    def __init__(self):
        self.raw = bytearray()
        self.offsets = {}
        self.write_seeks = 0

    def transition(self, epoch, shapes, prior, state):
        previous = {key: bytes(self.raw[offset:offset+296]) for key, offset in self.offsets.items()}
        need(previous == {key: record(row, epoch-1) for key, row in prior.items()},
             'expanded exact previously committed append image')
        pending = {}
        for shape in shapes:
            key = shape[:3]
            if key in state:
                pending[key] = len(self.raw)
                self.raw.extend(record(state[key], epoch))
            else:
                need(key not in prior, 'expanded append retained row cannot become empty')
        need(all(bytes(self.raw[offset:offset+296]) == previous[key] for key, offset in self.offsets.items()),
             'expanded immutable previously published offsets')
        self.offsets.update(pending)
        self.write_seeks += bool(pending)
        current = {key: bytes(self.raw[offset:offset+296]) for key, offset in self.offsets.items()}
        need(current == {key: record(row, epoch) for key, row in state.items()},
             'expanded independently exact appended complete stage')
        return len(pending)

def trajectory(seed, fixture):
    trace = TraceExpanded(seed, fixture)
    seen, state = {}, {}
    append = AppendModel()
    quota = forecast()['quotas']
    totals = dict.fromkeys(quota, 0)
    records = []
    visits_by_pair = Counter()
    first_excess = None
    for i in range(EPOCHS):
        raw, summary = trace.step_wire(i)
        prior = state.copy()
        rows, slots, counts, _, _, quantized, _ = stage(raw, seen, state)
        writes = append.transition(i + 1, world_shapes(raw), prior, state)
        census = {'rows': rows, 'slots': slots, 'encounters': sum(counts[4]), 'quantized': quantized}
        for key, value in census.items():
            totals[key] += value
        if first_excess is None and any(totals[key] > quota[key] for key in quota):
            first_excess = {'epoch': i + 1, 'over': [key for key in quota if totals[key] > quota[key]],
                            'totals': totals.copy()}
        pair = trace.latest_world.holding_indices
        visits_by_pair[pair] += 1
        records.append({'raw_sha256': digest(raw), 'pair': list(pair), 'board': list(trace.latest_world.board),
                        'private_ticket': summary['private_ticket'], 'board_rank': summary['board_rank'],
                        'visits': census, 'writes': writes})
    need(state == trace.final_state(), 'expanded exact independent stage state')
    for descriptor, regrets, averages, _ in state.values():
        key, source, actions = fixture.compact_key(descriptor[2], descriptor[0], descriptor[1])
        need(source == descriptor[3] and actions == descriptor[4] and key in trace.numeric
             and all(abs(value) <= 16 * EPOCHS * D for value in regrets) and sum(averages) <= EPOCHS * Q,
             'expanded exact physical retained numeric row')
    policy = policy_image(state)
    return {'totals': totals, 'first_quota_excess': first_excess, 'final_rows': len(state),
            'final_slots': sum(row[0][4] for row in state.values()),
            'sampled_pair_counts': [[*pair, count] for pair, count in sorted(visits_by_pair.items())],
            'epochs': records, 'policy_sha256': digest(policy), 'append_sha256': digest(bytes(append.raw))}, policy

def report():
    fixture = Fixture()
    trajectories = [trajectory(seed, fixture)[0] for seed in SEEDS]
    need(set(tuple(pair[:2]) for result in trajectories for pair in result['sampled_pair_counts']) ==
         set(pair[:2] for pair in fixture.game.pairs), 'expanded prospective suite covers all compatible pairs')
    return {'status': 'verified-expanded-exact-sampled-trajectories', 'prospective_seed_address': PROSPECTIVE_DOMAIN,
            'joint_worlds': RUNOUTS * len(fixture.game.pairs), 'global_chance_denominator': fixture.game.chance_denominator,
            'unchanged_native_quota': forecast()['quotas'], 'trajectories': trajectories,
            'native_calls': 0, 'native_admission_verified': False, 'quality_evaluated': False}

if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
