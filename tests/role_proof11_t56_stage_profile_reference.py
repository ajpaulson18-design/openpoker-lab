"""Check the Stage row sample and timing gates against exact frozen T56 frames."""
from collections import Counter
from statistics import median

from tests.role_checkpoint_continuous_reference import stage, take_world
from tests.role_proof11_budget32_profile_reference import parse as inclusive
from tests.role_proof11_t56_profile_reference import MODES, PAIRS, WARMUPS, order
from tests.role_proof11_t56_wire_reference import EPOCHS, forecast
from tests.virtual_role_walk_reference import need
from tests.virtual_role_walk_wire_reference import Reader

STRIDE = 8
STDERR_CAP = 32768
PHASES = ('unpack', 'role_checks', 'store_setup_decode', 'raw_checks', 'numeric_update', 'backing_publish')
KINDS = ('new_zero', 'new_average', 'new_regret', 'new_both',
         'retained_zero', 'retained_average', 'retained_regret', 'retained_both')
LIMITS = {'disabled_over_direct': (1.05, 1.10), 'walk_over_disabled': (1.05, 1.10),
          'walk_over_direct': (1.10, 1.15)}

def reservation():
    model = forecast()
    reserve = {'work': 1_000_000, 'entries': 4096, 'payload_bits': 262144}
    rows = model['quotas']['rows']
    samples = rows//STRIDE + EPOCHS
    need(32*8*rows+128*(len(PHASES)+1)*samples+8*STDERR_CAP <= reserve['work']
         and 117*samples+256 <= STDERR_CAP and
         all(model[key]+value <= model['caps'][key] for key, value in reserve.items()),
         'Stage sample and diagnostics fit existing admission')
    return {'timed': {'work': 1024, 'entries': 32, 'payload_bits': 2048},
            'observer': reserve, 'stderr_bytes': STDERR_CAP, 'max_samples': samples}

def census(raw, expected_rows):
    stream = Reader(raw, forecast()['output_disk_bytes'])
    stream.magic(b'OPLR9E09')
    stream.words(20)
    stream.take(32)
    seen, retained, counts, selected = {}, {}, Counter(), []
    for epoch in range(1, EPOCHS+1):
        frame = take_world(stream, epoch)
        rows = Reader(frame, len(frame))
        rows.magic(b'OPLRWO01')
        row_count, slots, _ = rows.words(18)[15:]
        rows.take(280)
        used_slots = 0
        for position in range(row_count):
            actor, holding, history, _, actions = rows.words(5)
            need(2 <= actions <= 4, 'Stage sample menu width')
            rows.words(1)
            flags = [(rows.words(1)[0], rows.integer(7), rows.words(1)[0]) for _ in range(actions)]
            regret = any(item[1] for item in flags)
            average = any(item[2] for item in flags)
            kind = 4*((actor,holding,history) in retained)+2*regret+average
            counts[KINDS[kind]] += 1
            used_slots += actions
            if position % STRIDE == (epoch-1) % STRIDE:
                selected.append((epoch, position, kind, actions))
        need(used_slots == slots, 'Stage sample complete action extent')
        stage(frame, seen, retained)
    need(sum(counts.values()) == expected_rows and 0 < len(selected) <= reservation()['max_samples'],
         'Stage sample authentic row census')
    return {'rows': expected_rows, 'counts': {kind: counts[kind] for kind in KINDS}, 'selected': selected}

def parse(raw, mode, expected):
    need(mode in MODES and 0 < len(raw) <= STDERR_CAP and raw.endswith(b'\n'), 'bounded Stage timing stream')
    if mode != 'walk':
        return inclusive(raw, mode, None)
    lines = raw.splitlines()
    selected = expected['selected']
    need(len(lines) == len(selected)+2, 'complete Stage timing sample')
    wall = inclusive(lines[0]+b'\n', 'direct', None)
    scope = ('ROLE_STAGE_SCOPE', EPOCHS, STRIDE, expected['rows'], len(selected),
             len(selected)*(len(PHASES)+1), wall['walk_ns'])
    need(lines[1].split() == [str(word).encode() for word in scope], 'exact Stage observation scope')
    timing = []
    end = 0
    for line, address in zip(lines[2:], selected):
        words = line.split()
        need(len(words) == 6+len(PHASES) and words[0] == b'ROLE_STAGE_ROW' and
             all(word.isdigit() for word in words[1:]), 'Stage row frame shape')
        row = list(map(int, words[1:]))
        need(tuple(row[:4]) == address, 'Stage exact selected row and update class')
        span = sum(row[5:])
        need(end <= row[4] and 0 < span and row[4]+span <= wall['walk_ns'],
             'Stage monotone nonoverlapping sample timings')
        end = row[4]+span
        timing.append(row)
    return {**wall, 'samples': timing}

def controls():
    expected = {'rows': 3, 'selected': [(1,0,1,2), (2,1,6,3)]}
    head = b'ROLE_COLD_WALK_NS 2000 ROLE_COLD_EXPORT_NS 100'
    scope = b'ROLE_STAGE_SCOPE 56 8 3 2 14 2000'
    first = b'ROLE_STAGE_ROW 1 0 1 2 10 10 10 10 10 10 10'
    second = b'ROLE_STAGE_ROW 2 1 6 3 90 10 10 10 10 10 10'
    frames = [head,scope,first,second]
    need(len(parse(b'\n'.join(frames)+b'\n','walk',expected)['samples']) == 2, 'valid Stage timing control')
    probes = (
        ('missing-sample', 'walk', frames[:-1]),
        ('wrong-clock-count', 'walk', [head,scope.replace(b'14',b'13'),first,second]),
        ('wrong-class', 'walk', [head,scope,first.replace(b'1 0 1 2',b'1 0 3 2'),second]),
        ('overlap', 'walk', [head,scope,first,second.replace(b'90',b'40')]),
        ('outside-walk', 'walk', [head,scope,first,second.replace(b'90',b'1990')]),
        ('disabled-extra', 'disabled', [head,scope]),
    )
    refused = []
    for label, mode, frames in probes:
        try:
            parse(b'\n'.join(frames)+b'\n', mode, expected)
        except ValueError:
            refused.append(label)
        else:
            raise ValueError('malformed Stage timing accepted '+label)
    return refused

def summarize(records, census_by_seed):
    pairs = {name: name.split('_over_') for name in LIMITS}
    ratios = {name: [] for name in LIMITS}
    seeds = []
    need(len(records) == len(census_by_seed)*(PAIRS+WARMUPS), 'Stage balanced full record census')
    for index, expected in enumerate(census_by_seed):
        rows = [row for row in records if row['seed_index'] == index and not row['warmup']]
        need(len(rows) == PAIRS and all(row['order'] == list(order(index, row['rep'])) for row in rows)
             and all(sum(row['order'][p] == m for row in rows) == PAIRS//len(MODES)
                     for p in range(len(MODES)) for m in MODES), 'Stage balanced measured order')
        paired = {name: [row[a]['walk_ns']/row[b]['walk_ns'] for row in rows] for name,(a,b) in pairs.items()}
        for name, values in paired.items():
            ratios[name].extend(values)
        samples = [item for row in rows for item in row['walk']['samples']]
        by_kind = {}
        for kind, label in enumerate(KINDS):
            offsets = [item[5:] for item in samples if item[2] == kind]
            if offsets:
                count = sum(row[2] == kind for row in expected['selected'])
                need(len(offsets)==PAIRS*count, 'Stage matched ordered samples per update class')
                by_kind[label] = {'selected_rows': count, 'observations': len(offsets),
                    'median_total_ns': median(map(sum, offsets)),
                    'phase_median_ns': {phase: median(column) for phase,column in zip(PHASES,zip(*offsets))}}
        seeds.append({'seed_index': index, 'full_stage_census': expected['counts'],
                      'selected_rows': len(expected['selected']), 'sample_by_kind': by_kind,
                      'median_walk_ns': {mode: median(row[mode]['walk_ns'] for row in rows) for mode in MODES},
                      'median_export_ns': {mode: median(row[mode]['export_ns'] for row in rows) for mode in MODES},
                      'median_observer_ratios': {name: median(values) for name,values in paired.items()}})
    pooled = {name: median(values) for name,values in ratios.items()}
    gates = {name: pooled[name] <= cap and all(seed['median_observer_ratios'][name] <= per_seed for seed in seeds)
             for name,(cap,per_seed) in LIMITS.items()}
    return {'seeds': seeds, 'pooled_median_ratios': pooled, 'observer_gates': gates,
            'stage_attribution_qualified': all(gates.values()),
            'thresholds': {name: {'pooled': cap, 'each_seed': seed_cap} for name,(cap,seed_cap) in LIMITS.items()},
            'measured_native_calls': len(seeds)*PAIRS*len(MODES), 'warmup_native_calls': len(seeds)*WARMUPS*len(MODES)}
