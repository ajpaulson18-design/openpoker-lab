"""Study exact expanded-range continuation under the existing T32 resource ceilings."""
from copy import deepcopy
from hashlib import blake2b, sha256
import json
import struct
from types import FunctionType

from scripts.matrix_free_certificate_budget import Budget
from scripts import replay_role_proof11_expanded_native_quality as retained_expanded
from scripts.run_role_proof9_scheduled_matrix import retained
from tests.role_checkpoint_continuous_reference import stage
from tests.role_checkpoint_split_reference import PER_WORLD_BITS
from tests.role_proof11_expanded_sampled_reference import (
    AppendModel, Fixture, PROSPECTIVE_DOMAIN, TraceExpanded, select,
)
from tests.role_proof11_expanded_wire_reference import forecast as native_t32_forecast
from tests.role_proof11_sampled_reference import policy_image
from tests.role_proof9_budget32_reference import RECORD, WORLD_ENCOUNTERS, WORLD_QUANTIZED
from tests.role_proof9_cold_training_reference import world_shapes
from tests.role_proof9_quality_reference import Reference, SEEDS
from tests.virtual_role_walk_reference import D, Q, need

MAX_EPOCHS = 64
CHECKPOINTS = (32, 40, 48, 56, 64)
WIDTHS = {'regret_bits': 375, 'average_bits': 58}

def seed_block(seed, epoch, purpose, index):
    need(seed in SEEDS and 0 <= epoch < MAX_EPOCHS and 0 <= purpose < 4 and 0 <= index < 26,
         'continuation exact bounded seeded address')
    address = struct.pack('<BBHQI', PROSPECTIVE_DOMAIN, purpose, 0, epoch, index)
    return struct.unpack('<8Q', blake2b(address, key=seed, person=b'OPL-role-bits-v1').digest())

def method_with(function, **bindings):
    return FunctionType(function.__code__, {**function.__globals__, **bindings})

bounded_ticket = method_with(select, block=seed_block)
literal_transcript = method_with(Reference.transcript, block=seed_block)

class ContinuationTrace(TraceExpanded):
    sample = method_with(TraceExpanded.sample, select=bounded_ticket)

    def __init__(self, seed, fixture):
        super().__init__(seed, fixture)
        self.meter = Budget({
            'work': MAX_EPOCHS * 500_000, 'entries': 600_000,
            'created_bits': MAX_EPOCHS * PER_WORLD_BITS, 'integer_bits': 4096,
        })

    def observe_seed_block(self):
        self.seed_blocks += 1
        need(self.seed_blocks <= 33 * MAX_EPOCHS, 'continuation total seed-block extent')

    def transcript(self, world, target, epoch, frozen):
        result = literal_transcript(self, world, target, epoch, frozen)
        self.latest_samples.append(result)
        return result

def candidate_forecast(epochs):
    """Extend epoch-linear work with the same quotas and a tighter transcript bound."""
    need(epochs in CHECKPOINTS, 'continuation forecast checkpoint')
    baseline = native_t32_forecast()
    delta = epochs - baseline['epochs']
    costs = deepcopy(baseline['component_costs'])
    cold = deepcopy(baseline['cold'])
    for key, per_epoch in {'lease': 128, 'stage': 1024, 'commit': 2048,
                           'backing': 1280, 'role': 1536}.items():
        costs[key] += per_epoch * delta
    cold['work'] += 1280 * delta
    component = sum(costs.values())
    role = baseline['role_combined'] + component - baseline['component']
    history = baseline['history_work'] + (48*327 + 80*41 + 16 + 8*367 + 8*204) * delta
    chance = baseline['chance_work'] + (12288 + 64*3 + 256*2) * delta
    seed = baseline['seed_work'] + (43*2048 + 204*16) * delta
    parent = baseline['parent_work'] + baseline['raw_per_world'] * delta + seed - baseline['seed_work']
    # The two target walks record one choice per opponent decision, and the
    # native facade charges that decision against the shared encounter quota.
    # Keep every row, slot, footer, and spool-buffer bound at its original value.
    tickets = min(129 * epochs, baseline['quotas']['encounters'])
    unrestricted_wire = baseline['output_disk_bytes'] + (464 + 32 + 64*129) * delta
    wire = unrestricted_wire - 64 * (129 * epochs - tickets)
    total = (baseline['work'] + component - baseline['component']
             + history - baseline['history_work'] + chance - baseline['chance_work']
             + parent - baseline['parent_work'] + 32 * (wire - baseline['output_disk_bytes']))
    values = {
        'work': total, 'component': role, 'entries': baseline['entries'],
        'payload_bits': baseline['payload_bits'], 'catalog': baseline['catalog_work'],
        'history': history, 'chance': chance, 'parent': parent, 'output_disk_bytes': wire,
        'append_disk_bytes': cold['file_bytes'],
    }
    caps = {**baseline['caps'], 'output_disk_bytes': baseline['output_disk_bytes'],
            'append_disk_bytes': baseline['cold']['file_bytes']}
    needed_widths = {
        'regret_bits': (16 * epochs * D).bit_length(), 'average_bits': (epochs * Q).bit_length(),
    }
    return {'epochs': epochs, 'reservation': values, 'caps': caps, 'wire_without_cumulative_tickets': unrestricted_wire,
            'ticket_bound': tickets, 'numeric_component_work': component, 'needed_exact_widths': needed_widths,
            'resource_ceiling_misses': [name for name, cap in caps.items() if values[name] > cap],
            'current_numeric_width_misses': [name for name in WIDTHS if needed_widths[name] > WIDTHS[name]],
            'native_admitted': False}

def observe(seed, fixture, prior, archived_native):
    trace = ContinuationTrace(seed, fixture)
    seen, state = {}, {}
    append = AppendModel()
    quotas = native_t32_forecast()['quotas']
    totals = dict.fromkeys(quotas, 0)
    prefixes, frames, first_misses = [], [], {}
    raw_bytes = tickets = writes = 0
    max_regret = max_average = 0
    for epoch in range(1, MAX_EPOCHS + 1):
        raw, walk = trace.step_wire(epoch - 1)
        before = state.copy()
        rows, slots, counts, _, _, quantized, _ = stage(raw, seen, state)
        encounters = sum(counts[4])
        choices = sum(counts[6])
        shapes = world_shapes(raw)
        new_writes = sum(shape[:3] in state for shape in shapes)
        need(choices == walk['action_words'] <= min(129, encounters) and encounters <= WORLD_ENCOUNTERS
             and quantized <= WORLD_QUANTIZED and len(raw) == 464 + 48*rows + 72*slots + 64*choices,
             'continuation per-frame exact row, slot and ticket wire census')
        work = {'rows': rows, 'slots': slots, 'encounters': encounters, 'quantized': quantized}
        for key, value in work.items():
            totals[key] += value
            if totals[key] > quotas[key] and key not in first_misses:
                first_misses[key] = {'epoch': epoch, 'count': totals[key], 'cap': quotas[key]}
        raw_bytes += len(raw)
        tickets += choices
        writes += new_writes
        mark = sha256(raw).hexdigest()
        if epoch <= 32:
            append.transition(epoch, shapes, before, state)
            frozen = prior['epochs'][epoch - 1]
            need(frozen['raw_sha256'] == mark and frozen['visits'] == work and frozen['writes'] == new_writes,
                 'continuation independently reproduces every first T32 raw frame')
        frames.append({'epoch': epoch, 'raw_sha256': mark, 'visits': work, 'writes': new_writes, 'choices': choices})
        for shape in shapes:
            item = state.get(shape[:3])
            if item is not None:
                max_regret = max(max_regret, *(abs(x).bit_length() for x in item[1]))
                max_average = max(max_average, *(x.bit_length() for x in item[2]))
        if epoch in CHECKPOINTS:
            need(state == trace.final_state(), 'continuation two independent exact Stage reconstructions agree')
            final_rows = len(state)
            final_slots = sum(row[0][4] for row in state.values())
            extent = 200 + raw_bytes + 56 + 40*final_rows + 64*final_slots + 296 + 104 + 24 + 32*epoch + 272 + 40 + 104 + 24
            policy = policy_image(state)
            if epoch == 32:
                need(sha256(policy).hexdigest() == archived_native['policy_sha256'] == prior['policy_sha256']
                     and sha256(append.raw).hexdigest() == archived_native['physical_sha256'] == prior['append_sha256']
                     and extent == archived_native['output_bytes'],
                     'continuation exact first T32 policy, immutable append bytes and native wire size')
            policy = policy.replace(b'"epoch":32,', f'"epoch":{epoch},'.encode(), 1)
            prefixes.append({
                'epoch': epoch, 'totals': totals.copy(), 'final_rows': final_rows, 'final_slots': final_slots,
                'first_quota_misses': deepcopy(first_misses), 'backing_bytes': writes*RECORD,
                'projected_wire_bytes_from_exact_transcript': extent, 'choice_tickets': tickets,
                'max_observed_integer_widths': {'regret_bits': max_regret, 'average_bits': max_average},
                'policy_sha256': sha256(policy).hexdigest(),
            })
    return {'prefixes': prefixes, 'frames': frames, 'reference_receipt': trace.meter.receipt()}

def report():
    # Use the source-frozen native report and its numerical inputs as immutable
    # oracle parents. The prospective oracle has no native trainer call.
    from tests.role_proof11_expanded_sampled_reference import trajectory

    files, pin = retained(retained_expanded, retained_expanded.VERSION,
                          'package_role_proof11_expanded_native_quality2.py.txt')
    native = json.loads(files['normal/result.json'])
    need(native['range'] == 'expanded' and native['complete_unique_training_epochs'] == 96
         and files['normal/result.json'] == files['optimized/result.json'], 'continuation paired expanded native parent')
    fixture = Fixture()
    observations = [observe(seed, fixture, trajectory(seed, fixture)[0], native['results'][index])
                    for index, seed in enumerate(SEEDS)]
    candidates = [candidate_forecast(epochs) for epochs in CHECKPOINTS]
    for candidate in candidates:
        epoch = candidate['epochs']
        fits = []
        for index, item in enumerate(observations):
            prefix = next(point for point in item['prefixes'] if point['epoch'] == epoch)
            if not prefix['first_quota_misses']:
                fits.append(index)
                need(prefix['projected_wire_bytes_from_exact_transcript'] <= candidate['reservation']['output_disk_bytes']
                     and prefix['choice_tickets'] <= candidate['ticket_bound'],
                     'continuation exact observed output fits the new cumulative bound')
        candidate['seeds_within_existing_trajectory_quotas'] = fits
    need(retained(retained_expanded, retained_expanded.VERSION,
                  'package_role_proof11_expanded_native_quality2.py.txt')[1] == pin, 'continuation immutable native parent')
    return {'status': 'verified-prospective-expanded-role-continuation',
            'domain': 'expanded', 'native_seed_address': PROSPECTIVE_DOMAIN,
            'previous_native_unique_epochs': 96, 'prospective_reference_unique_epochs': MAX_EPOCHS * 3,
            'native_calls': 0, 'quality_evaluated': False,
            'current_widths': WIDTHS, 'candidate_forecasts': candidates, 'seeds': observations}

if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
