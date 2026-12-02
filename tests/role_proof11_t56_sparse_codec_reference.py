"""Derive exact implicit-regret codec work and paired native timing for T56."""
from statistics import median

from tests.role_checkpoint_continuous_reference import stage, take_world
from tests.role_proof11_stage_study_reference import PAIRS, WARMUPS
from tests.role_proof11_t56_wire_reference import EPOCHS, forecast
from tests.role_proof9_cold_training_reference import RECORD, world_shapes
from tests.virtual_role_walk_reference import need
from tests.virtual_role_walk_wire_reference import Reader

MODES = ('baseline', 'sparse')

def order(seed, repetition):
    return MODES if (seed+repetition)%2==0 else MODES[::-1]

def census(raw, backing, expected_rows):
    reader = Reader(raw, forecast()['output_disk_bytes'])
    reader.magic(b'OPLR9E09')
    reader.words(20)
    reader.take(32)
    seen, owned = {}, {}
    row_visits = writes = implicit_records = implicit_slots = 0
    for epoch in range(1, EPOCHS+1):
        frame = take_world(reader, epoch)
        shapes = world_shapes(frame)
        row_visits += len(shapes)
        stage(frame, seen, owned)
        for shape in shapes:
            row = owned.get(shape[:3])
            if row:
                writes += 1
                if not any(row[1]):
                    implicit_records += 1
                    implicit_slots += shape[4]
    need(row_visits==expected_rows and writes*RECORD==len(backing) and implicit_records <= writes
         and 2*implicit_records <= implicit_slots <= 4*implicit_records, 'T56 exact sparse codec census')
    return {'staged_rows': row_visits, 'appended_records': writes, 'implicit_regret_records': implicit_records,
            'implicit_regret_fields': implicit_slots, 'implicit_zero_limbs': 6*implicit_slots}

def summary(records, work):
    need(len(records)==len(work)*(PAIRS+WARMUPS), 'sparse codec predetermined timing census')
    seeds, pooled = [], []
    for index, exact in enumerate(work):
        rows = [r for r in records if r['seed_index']==index and not r['warmup']]
        need(len(rows)==PAIRS and all(r['order']==list(order(index,r['rep'])) for r in rows)
             and sum(r['order']==list(MODES) for r in rows)==PAIRS//2, 'sparse codec balanced crossover')
        ratios = [r['sparse']['walk_ns']/r['baseline']['walk_ns'] for r in rows]
        pooled.extend(ratios)
        seeds.append({'seed_index': index, 'pairs': len(rows), 'median_ratio': median(ratios),
                      'faster_pairs': sum(ratio<1 for ratio in ratios), 'exact_codec_census': exact,
                      'walk_medians_ns': {m:median(r[m]['walk_ns'] for r in rows) for m in MODES},
                      'export_medians_ns': {m:median(r[m]['export_ns'] for r in rows) for m in MODES}})
    ratio = median(pooled)
    gate = ratio<=.95 and sum(s['median_ratio']<=.95 for s in seeds)>=2 and max(s['median_ratio'] for s in seeds)<=1.05
    return {'seeds':seeds, 'paired_median_ratio':ratio, 'faster_pairs':sum(value<1 for value in pooled),
            'speed_gate':gate, 'promotion':'eligible-for-review' if gate else 'keep-opt-in',
            'thresholds':{'pooled':.95,'min_seeds_at_pooled_threshold':2,'each_seed':1.05},
            'measured_native_calls':len(work)*PAIRS*2,'warmup_native_calls':len(work)*WARMUPS*2}
