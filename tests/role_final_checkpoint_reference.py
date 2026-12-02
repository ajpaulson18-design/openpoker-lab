"""Bounded final checkpoint comparison against independently verified role transcripts."""
from tests.compact_role_storage_reference import native_resources, unwrap
from tests.virtual_role_walk_reference import Q, need, resources
from tests.virtual_role_walk_wire_reference import Reader, header
from tests.virtual_joint_two_epoch_forecast_reference import copy

OUTPUT = 285600


def verify(raw, previous, request, profile, selectors, rule):
    """Check every raw byte and final coordinate, plus the exact export deltas."""
    records, normalized, storage, admission = unwrap(previous, request, profile, selectors, rule, 1)
    model = native_resources(1)
    reader = Reader(raw, OUTPUT)
    reader.magic(b'OPLRFC01')
    expected = list(header(profile))
    expected[0], expected[13], expected[22] = 3, model['work'], model['parent_work']
    need(reader.words(34) == tuple(expected), 'checkpoint complete old reservation')
    need(reader.words(6) == (1, 2, 365, 52, 371, 54), 'checkpoint explicit transport/carrier')
    old_at = 280
    for record in records:
        _, _, _, _, _, _, _, _, _, _, _, _, _, _, _, rows, slots, choices = record['world']
        extent = 432 + 48*rows + 72*slots + 64*choices + 32
        need(reader.take(extent) == normalized[old_at:old_at+extent], 'checkpoint exact historical raw world')
        old_at += extent + 32 + 40*len(record['snapshot']) + 144*sum(len(row[0]) for row in record['snapshot'].values()) + 296

    first, final = (record['snapshot'] for record in records)
    final_rows, final_slots = len(final), sum(len(row[0]) for row in final.values())
    reader.magic(b'OPLRCP01')
    need(reader.words(6) == (2, final_rows, final_slots, 365, 52, Q), 'checkpoint exact final geometry and scales')
    first_coordinate_offset = None
    for key, (regrets, averages, units) in final.items():
        actor, holding, ordinal = key
        descriptor = next(row[:5] for record in records for row in record['raw'] if row[:3] == key)
        need(reader.words(5) == (actor, holding, ordinal, descriptor[3], len(units)), 'checkpoint ordered full-history identity')
        if first_coordinate_offset is None:
            first_coordinate_offset = reader.at
        for rr, aa, unit in zip(regrets, averages, units):
            small_r, small_a, small_unit = reader.integer(6), reader.integer(1, False), reader.words(1)[0]
            need(abs(small_r).bit_length() <= 371 and small_a.bit_length() <= 54 and small_unit <= Q and
                 (small_r << 260, small_a << 312, small_unit) == (rr, aa, unit),
                 'checkpoint exact final signed regret, average and policy')
    reader.magic(b'OPLRRC01')
    actual = reader.words(36)
    expected = list(records[-1]['receipt'])
    first_rows, first_slots = len(first), sum(len(row[0]) for row in first.values())
    store_saved = 128 + 256*first_rows + (copy(649)+copy(382)+8)*first_slots
    catalog_saved = first_rows*(512+256*20+32*(409).bit_length()+8*21)
    for index, delta in ((0, 256), (9, store_saved), (16, 1), (17, first_rows),
                         (18, first_slots), (24, catalog_saved), (25, first_rows)):
        expected[index] -= delta
    # History and logical peak are independently bounded in the reference.
    # Its exact prior word is also expected unchanged in this matched run.
    need(actual == tuple(expected), 'checkpoint exact final owner/Store/Catalog/History/chance ledgers')
    reader.magic(b'OPLRCF01')
    parent, size = reader.words(2)
    reader.end()
    encoder = 512+128*final_rows+64*final_slots
    encoder_upper = 512+128*408+64*1632
    need(encoder <= encoder_upper <= model['observation_work'] + model['expansion_work'] and
         parent == 1044096 + sum(sum(record['work']) for record in records) + encoder and
         parent <= model['parent_work'] and size == len(raw), 'checkpoint exact bounded parent/output ledger')
    counts = [sum(3*row[4] for row in record['raw']) + 2 for record in records]
    return {
        'native_forecast': model, 'reference_admission': admission, 'old_wire_bytes': len(previous),
        'wire_bytes': size, 'wire_bytes_saved': len(previous)-size, 'parent_actual': parent,
        'old_parent_actual': storage['parent_actual'], 'encoder_work': encoder,
        'skipped_export_work': {'role': 256, 'store': store_saved, 'catalog': catalog_saved},
        'final_rows': final_rows, 'final_slots': final_slots, 'raw_numeric_coordinates': sum(counts),
        'final_numeric_coordinates': 3*final_slots, 'first_coordinate_offset': first_coordinate_offset,
        'canonical_default_work_ceiling': resources()['work'],
    }
