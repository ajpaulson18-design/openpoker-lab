"""Independent verification of the named 56-transition expanded trainer."""
from copy import deepcopy

from tests import role_proof11_expanded_wire_reference as t32
from tests.role_proof11_expanded_continuation_reference import ContinuationTrace, candidate_forecast, method_with, bounded_ticket
from tests.role_proof11_expanded_sampled_reference import AppendModel, Fixture, record
from tests.role_proof11_sampled_reference import policy_image
from tests.role_checkpoint_continuous_reference import stage
from tests.role_proof9_cold_training_reference import world_shapes
from tests.virtual_role_walk_reference import need

EPOCHS = 56
OLD_EPOCHS = 32
DELTA = EPOCHS - OLD_EPOCHS
CONTROL_QUOTAS = t32.CONTROL_QUOTAS
CONTROL_ERRORS = t32.CONTROL_ERRORS
record56 = method_with(record, EPOCHS=EPOCHS)
stage_policy = method_with(policy_image, EPOCHS=EPOCHS)

class Append56(AppendModel):
    transition = method_with(AppendModel.transition, record=record56)

def forecast():
    base = deepcopy(t32.forecast())
    study = candidate_forecast(EPOCHS)
    need(not study['resource_ceiling_misses'] and not study['current_numeric_width_misses'],
         'exact T56 forecast passes unchanged ceilings')
    for key, per_epoch in {'lease': 128, 'stage': 1024, 'commit': 2048, 'backing': 1280, 'role': 1280}.items():
        base['component_costs'][key] += per_epoch * DELTA
    base['cold']['work'] += 1280 * DELTA
    values = study['reservation']
    base.update({
        'epochs': EPOCHS, 'component': study['numeric_component_work'], 'role_combined': values['component'],
        'role_headroom': base['caps']['component'] - values['component'],
        'work': values['work'], 'history_work': values['history'], 'chance_work': values['chance'],
        'parent_work': values['parent'], 'output_disk_bytes': values['output_disk_bytes'],
        'spool_extra_work': 16 * values['output_disk_bytes'],
        'seed_work': base['seed_work'] + DELTA * (43*2048 + 204*16),
        'ticket_wire_bound': study['ticket_bound'],
    })
    need(sum(base['component_costs'].values()) == base['component'], 'exact T56 complete component forecast')
    return base

def header_for(r=t32.ROWS, s=t32.SLOTS, e=t32.ENCOUNTERS, q=t32.QUANTIZED):
    header = list(t32.header_for(r, s, e, q))
    header[3] = EPOCHS
    old_wire = header[7]
    header[7] += DELTA * (464 + 32) + 64 * (min(129*EPOCHS, e) - 129*OLD_EPOCHS)
    delta_history = (48*327 + 80*41 + 16 + 8*367 + 8*204) * DELTA
    delta_chance = (12288 + 64*3 + 256*2) * DELTA
    delta_component = 5760 * DELTA
    delta_parent = (header[14] + 43*2048 + 204*16) * DELTA
    header[10] += delta_history
    header[11] += delta_chance
    header[12] += delta_component
    header[13] += delta_parent
    header[4] += delta_history + delta_chance + delta_component + delta_parent + 32*(header[7] - old_wire)
    return tuple(header)

def request(seed, count=EPOCHS, profile=4, start=0):
    return t32.request(seed, count=count, profile=profile, start=start)

def frontdoor():
    for label, query, reason in t32.frontdoor():
        if label == 'wrong-count':
            query = request(t32.SEEDS[0], count=OLD_EPOCHS)
        elif label != 'wrong-magic':
            # The length field sits before the seed and trailing-byte control.
            query = query[:24] + EPOCHS.to_bytes(8, 'little') + query[32:]
        yield label, query, reason

verify_training = method_with(
    t32.verify_training, EPOCHS=EPOCHS, forecast=forecast, header_for=header_for,
    TraceExpanded=ContinuationTrace, AppendModel=Append56, select=bounded_ticket,
    policy_image=stage_policy, state_image=method_with(t32.state_image, EPOCHS=EPOCHS),
)
control_expected = method_with(t32.control_expected, EPOCHS=EPOCHS, TraceExpanded=ContinuationTrace,
                               header_for=header_for, record=record56)
refusal = method_with(t32.refusal, control_expected=control_expected)

def expected_training(seed, fixture, exact_t32):
    trace = ContinuationTrace(seed, fixture)
    seen, state = {}, {}
    append = Append56()
    totals = dict.fromkeys(forecast()['quotas'], 0)
    expected = []
    for i in range(EPOCHS):
        raw, summary = trace.step_wire(i)
        prior = state.copy()
        rows, slots, counts, _, _, quantized, _ = stage(raw, seen, state)
        writes = append.transition(i + 1, world_shapes(raw), prior, state)
        census = {'rows': rows, 'slots': slots, 'encounters': sum(counts[4]), 'quantized': quantized}
        for key, value in census.items():
            totals[key] += value
        mark = t32.digest(raw)
        if i < OLD_EPOCHS:
            need(mark == exact_t32['epochs'][i]['raw_sha256'], 'T56 keeps exact first T32 frames')
        expected.append({'raw_sha256': mark, 'private_ticket': summary['private_ticket'],
                         'board_rank': summary['board_rank'], 'writes': writes, 'visits': census})
    need(state == trace.final_state() and all(totals[key] <= cap for key, cap in forecast()['quotas'].items()),
         'T56 all independent coordinates and current cumulative quotas')
    policy = stage_policy(state)
    return {'totals': totals, 'first_quota_excess': None, 'final_rows': len(state),
            'final_slots': sum(row[0][4] for row in state.values()), 'epochs': expected,
            'policy_sha256': t32.digest(policy), 'append_sha256': t32.digest(bytes(append.raw))}, policy
