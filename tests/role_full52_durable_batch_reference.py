"""Prospective reference for durable full52 orbit batches, not a native storage implementation.

The literal physical-ticket and Fraction walk is reused without modifying the
source-frozen T32 closure. A deliberately bounded materialized reference models
immutable compact append bytes, an authenticated sorted index, and one atomic
generation pointer. It is not a proof of OS crash/power-loss durability or an
efficient implementation of a persistent index.
"""
from dataclasses import dataclass
from hashlib import blake2b, sha256
from types import FunctionType
import json
import struct

from scripts.matrix_free_certificate_budget import Budget
from tests.opponent_role_epoch_reference import allocate, uniform
from tests.role_checkpoint_continuous_reference import stage, take_world
from tests.role_checkpoint_split_reference import PER_WORLD_BITS
from tests.role_full52_suit_orbit_sampled_reference import FixtureOrbit, TraceOrbit
from tests.role_full52_uniform_sampled_reference import (
    DOMAIN, NORMALIZER, RUNOUTS, SEEDS, Trace1326, block as t32_block, select)
from tests.role_proof9_cold_training_reference import world_shapes
from tests.role_proof9_budget32_wire_reference import state_image
from tests.role_proof11_sampled_reference import policy_image as t32_policy_image
from tests.role_proof9_quality_reference import Reference
from tests.virtual_role_walk_reference import D, Q, need
from tests.virtual_role_walk_wire_reference import Reader


SCHEMA = 'full52-uniform-suit-orbit-durable-reference-v1'
PROFILE = 'physical-address6-orbit-canonical-visible-v1'
HORIZON = 48
MAX_ABSOLUTE_EPOCH = 63  # 16*t*2**365 and t*2**52 fit 375/58 bits.
MAX_BATCH = 32
BATCH_CAP = dict(rows=1600, slots=4200, encounters=1800, quantized=640)
# Separate occupancy, *not* replenished on batch restart.
PERSISTENT_CAP = dict(index_keys=1600, live_rows=1600, live_slots=4200,
                      append_bytes=8*1024*1024)
MANIFEST_CAP = 8192
INDEX_CAP = 1600 * 256 + 2
NULL_FRAME = (-1, 0, '')
MANIFEST_FIELDS = frozenset(('schema','profile','domain','seed','parent','start','count','committed',
    'next_ticket','batch_cap','batch_used','persistent_cap','occupancy','index_sha256',
    'append_sha256','state_sha256','raw_sha256'))


def digest(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')


def parse(raw, bound):
    need(type(raw) is bytes and len(raw) <= bound, 'durable bounded serialized extent')
    value = json.loads(raw)
    need(wire(value) == raw, 'durable canonical serialization')
    return value


def block(seed, epoch, purpose, index):
    need(seed in SEEDS and 0 <= epoch < MAX_ABSOLUTE_EPOCH and 0 <= purpose < 4
         and 0 <= index < 26, 'durable absolute physical address-6 bound')
    value = struct.unpack('<8Q', blake2b(struct.pack('<BBHQI', DOMAIN, purpose, 0, epoch, index),
                                      key=seed, person=b'OPL-role-bits-v1').digest())
    if epoch < 32:
        need(value == t32_block(seed, epoch, purpose, index), 'durable original T32 address parity')
    return value


class Absolute1326(Trace1326):
    # TraceOrbit's super calls resolve these methods through the diamond below.
    # The physical unranking and literal walk remain exactly the existing oracle.
    def sample(self, epoch):
        selection = FunctionType(select.__code__, {**select.__globals__, 'block': block})
        physical = FunctionType(Trace1326.sample.__code__,
                                {**Trace1326.sample.__globals__, 'select': selection})
        return physical(self, epoch)

    def transcript(self, world, target, epoch, frozen):
        literal = Reference.transcript
        result = FunctionType(literal.__code__, {**literal.__globals__, 'block': block})(
            self, world, target, epoch, frozen)
        self.latest_samples.append(result)
        return result


class DurableTrace(TraceOrbit, Absolute1326):
    def __init__(self, seed, fixture, transitions):
        super().__init__(seed, fixture)
        need(0 < transitions <= HORIZON, 'durable oracle window bound')
        self.transitions = transitions
        self.meter = Budget(dict(work=transitions*500_000, entries=600_000,
                                 created_bits=transitions*PER_WORLD_BITS, integer_bits=4096))

    def observe_seed_block(self):
        self.seed_blocks += 1
        need(self.seed_blocks <= 33*self.transitions, 'durable oracle bounded ticket blocks')

    def restore(self, seen, rows):
        need(not self.numeric and not self.transport and not self.policy and not self.raw_epochs,
             'durable restart requires new reference owner')
        for key, desc in seen.items():
            self.transport[key] = (key, desc[3], desc[4])
        for key, (_, regrets, averages, units) in rows.items():
            self.numeric[key] = regrets, averages
            self.policy[key] = units
        need(self.final_state() == rows, 'durable reconstructed exact reference state')


def valid_desc(desc, fixture):
    need(type(desc) is tuple and len(desc) == 5 and all(type(x) is int for x in desc),
         'durable complete descriptor types')
    actor, holding, ordinal, source, actions = desc
    need(0 <= source < 388 and 2 <= actions <= 4, 'durable source/menu descriptor bound')
    key, expected_source, expected_actions = fixture.compact_key(ordinal, actor, holding)
    need((key, expected_source, expected_actions) == (desc[:3], source, actions),
         'durable full-key canonical visible action identity')


def encode(row, epoch, fixture):
    desc, regrets, averages, units = row
    valid_desc(desc, fixture)
    k = desc[4]
    need(0 < epoch <= MAX_ABSOLUTE_EPOCH and len(regrets) == len(averages) == len(units) == k
         and (any(regrets) or any(averages))
         and all(abs(x) <= 16*epoch*D and abs(x).bit_length() <= 375 for x in regrets)
         and all(x >= 0 and x.bit_length() <= 58 for x in averages)
         and sum(averages) <= epoch*Q and tuple(units) == allocate(regrets),
         'durable cumulative absolute arithmetic and exact Q52 policy')
    flags = bool(any(regrets)) + 2*bool(any(averages)) + 4*(tuple(units) != uniform(k))
    raw = struct.pack('<4QB', *desc[:4], k | (flags << 3))
    for r, a, u in zip(regrets, averages, units):
        if flags & 1:
            raw += r.to_bytes(48, 'little', signed=True)
        if flags & 2:
            raw += a.to_bytes(8, 'little')
        if flags & 4:
            raw += u.to_bytes(8, 'little')
    need(49 <= len(raw) <= 289, 'durable compact frame byte bounds')
    return raw


def frame_size(raw, offset):
    need(type(offset) is int and 0 <= offset <= len(raw)-33, 'durable short compact frame header')
    tag = raw[offset+32]
    k, flags = tag & 7, tag >> 3
    need(2 <= k <= 4 and 0 < flags < 8 and flags & 3, 'durable compact frame tag')
    size = 33 + k*(48*bool(flags & 1) + 8*bool(flags & 2) + 8*bool(flags & 4))
    need(49 <= size <= 289 and size <= len(raw)-offset, 'durable short compact frame body')
    return size


def decode(raw, epoch, fixture):
    need(frame_size(raw, 0) == len(raw), 'durable complete compact frame')
    actor, holding, ordinal, source, tag = struct.unpack('<4QB', raw[:33])
    k, flags = tag & 7, tag >> 3
    cursor = 33
    regrets, averages, units = [], [], []
    for i in range(k):
        for bit, width, family, default in ((1,48,regrets,0), (2,8,averages,0),
                                            (4,8,units,uniform(k)[i])):
            if flags & bit:
                family.append(int.from_bytes(raw[cursor:cursor+width], 'little', signed=bit==1))
                cursor += width
            else:
                family.append(default)
    row = ((actor, holding, ordinal, source, k), tuple(regrets), tuple(averages), tuple(units))
    need(cursor == len(raw) and encode(row, epoch, fixture) == raw,
         'durable exact canonical compact decoding')
    return row


def policy_wire(rows):
    return wire([[*row[0], list(row[1]), list(row[2]), list(row[3])]
                 for _, row in sorted(rows.items())])


def counts(seen, rows, backing):
    return dict(index_keys=len(seen), live_rows=len(rows), live_slots=sum(row[0][4] for row in rows.values()),
                append_bytes=len(backing))


def under(actual, cap, label):
    need(actual.keys() == cap.keys() and all(type(actual[k]) is int and 0 <= actual[k] <= cap[k] for k in cap),
         label)


@dataclass(frozen=True)
class Generation:
    manifest: bytes
    index: bytes
    backing: bytes

    @property
    def identity(self):
        return digest(self.manifest)


def make_generation(seed, parent, start, n, totals, raws, seen, rows, offsets, backing):
    index = wire([[*desc, *offsets[key]] for key, desc in sorted(seen.items())])
    m = dict(schema=SCHEMA, profile=PROFILE, domain=DOMAIN, seed=seed.hex(),
             parent=parent, start=start, count=n, committed=start+n, next_ticket=start+n,
             batch_cap=BATCH_CAP, batch_used=totals, persistent_cap=PERSISTENT_CAP,
             occupancy=counts(seen, rows, backing),
             index_sha256=digest(index), append_sha256=digest(backing),
             state_sha256=digest(policy_wire(rows)), raw_sha256=raws)
    return Generation(wire(m), index, bytes(backing))


def reopen(generation, identity, seed, fixture, parent):
    """Authenticate bounded bytes and reconstruct exact rows, including absent descriptors.

    This validation scans the full reference backing and all index entries;
    its cost is not part of the per-batch training quota and must not be
    mistaken for a scalable indexed native implementation.
    """
    need(generation.identity == identity, 'durable expected generation digest')
    m = parse(generation.manifest, MANIFEST_CAP)
    need(type(m) is dict and set(m) == MANIFEST_FIELDS, 'durable exact manifest schema fields')
    need((m['schema'],m['profile'],m['domain'],m['seed']) == (SCHEMA,PROFILE,DOMAIN,seed.hex())
         and m['batch_cap'] == BATCH_CAP and m['persistent_cap'] == PERSISTENT_CAP
         and m['parent'] == parent, 'durable immutable game contract and parent')
    start, n, end = m['start'],m['count'],m['committed']
    need(all(type(x) is int for x in (start,n,end,m['next_ticket'])) and 0 <= start <= end <= MAX_ABSOLUTE_EPOCH
         and 0 <= n <= MAX_BATCH and start+n == end == m['next_ticket']
         and ((end == 0 and parent is None and n == 0) or (end > 0 and parent is not None and n > 0))
         and len(m['raw_sha256']) == n
         and all(type(h) is str and len(h)==64 and all(c in '0123456789abcdef' for c in h)
                 for h in m['raw_sha256']), 'durable absolute commit and ticket sequence')
    under(m['batch_used'], BATCH_CAP, 'durable per-batch work quota')
    under(m['occupancy'], PERSISTENT_CAP, 'durable persistent occupancy quota')
    raw = generation.backing
    need(type(raw) is bytes and len(raw) <= PERSISTENT_CAP['append_bytes']
         and digest(raw) == m['append_sha256'] and digest(generation.index) == m['index_sha256'],
         'durable authenticated backing/index bytes')
    indexed = parse(generation.index, INDEX_CAP)
    need(type(indexed) is list and len(indexed) <= PERSISTENT_CAP['index_keys'],
         'durable index preflight occupancy')
    latest, decoded, nonzero_updates = {}, {}, {}
    offset = frame_count = 0
    while offset < len(raw):
        size = frame_size(raw, offset)
        frame = raw[offset:offset+size]
        row = decode(frame, end, fixture)
        key = row[0][:3]
        need(key not in decoded or decoded[key][0] == row[0], 'durable historical descriptor unchanged')
        # Every retained stage writes a frame, including an unchanged row.
        # Only count actual nonzero numerical increments, not append visits.
        if key not in decoded or decoded[key][1:3] != row[1:3]:
            nonzero_updates[key] = nonzero_updates.get(key, 0) + 1
        latest[key] = offset, size, digest(frame)
        decoded[key] = row
        frame_count += 1
        offset += size
        need(len(latest) <= PERSISTENT_CAP['index_keys'], 'durable backing indexed key census')
    seen, offsets, rows = {}, {}, {}
    previous = None
    for entry in indexed:
        need(type(entry) is list and len(entry) == 8, 'durable exact index record extent')
        desc, pointer = tuple(entry[:5]), tuple(entry[5:])
        valid_desc(desc, fixture)
        need(type(pointer[0]) is int and type(pointer[1]) is int and type(pointer[2]) is str,
             'durable index frame pointer types')
        key = desc[:3]
        need(previous is None or previous < key, 'durable unique sorted full-key descriptors')
        previous = key
        need(pointer == latest.get(key, NULL_FRAME), 'durable latest exact frame digest/offset/size')
        if pointer != NULL_FRAME:
            need(decoded[key][0] == desc, 'durable immutable indexed frame descriptor')
            rows[key] = decoded[key]
        seen[key], offsets[key] = desc, pointer
    need(set(latest) == rows.keys() and counts(seen,rows,raw) == m['occupancy']
         and digest(policy_wire(rows)) == m['state_sha256'], 'durable complete retained policy census')
    widths = dict(max_abs_regret_bits=max((abs(x).bit_length() for row in rows.values() for x in row[1]),default=0),
                  max_cumulative_average_bits=max((x.bit_length() for row in rows.values() for x in row[2]),default=0),
                  max_nonzero_update_visits=max(nonzero_updates.values(),default=0))
    need(widths['max_nonzero_update_visits'] <= end,'durable per-key nonzero update visit bound')
    return m, seen, rows, offsets, dict(manifest_scan_bytes=len(generation.manifest),
                                       backing_scan_bytes=len(raw), index_scan_bytes=len(generation.index),
                                       frames_decoded=frame_count, index_entries=len(indexed),
                                       retained_numeric_widths=widths)


def transition(trace, epoch, seen, rows, offsets, backing):
    raw, summary = trace.step_wire(epoch)
    hits = 0
    shapes = world_shapes(raw)
    hits = sum(shape[:3] in rows for shape in shapes)
    nr, ns, counts_, _, _, q, _ = stage(raw, seen, rows)
    need(rows == trace.final_state(), 'durable independent integer Stage and literal trace agree')
    writes = 0
    for shape in shapes:
        key = shape[:3]
        if key in rows:
            frame = encode(rows[key], epoch+1, trace.fixture)
            offsets[key] = len(backing), len(frame), digest(frame)
            backing.extend(frame)
            writes += 1
        else:
            # A nonzero cumulative average cannot cancel because every raw
            # average increment is nonnegative. The original Stage/Trace
            # contract rejects disappearance even for regret-only rows; this
            # reference does not silently invent a tombstone rule for general
            # CFR when signed regret exactly cancels and average mass is zero.
            need(offsets.get(key, NULL_FRAME) == NULL_FRAME, 'durable retained cancellation forbidden')
            offsets[key] = NULL_FRAME
    receipt = dict(rows=nr, slots=ns, encounters=sum(counts_[4]), quantized=q)
    return receipt, digest(raw), hits, writes


class Ledger:
    """Atomic pointer simulation; no filesystem operations or OS durability claim."""
    def __init__(self, seed, fixture):
        self.seed, self.fixture = seed, fixture
        self.current = make_generation(seed,None,0,0,dict.fromkeys(BATCH_CAP,0),[],{},{},{},b'')
        self.writer = None

    def begin(self, parent, start, count, quota=None, occupancy=None):
        need(self.writer is None, 'durable exclusive writer')
        need(parent == self.current.identity, 'durable stale or wrong parent')
        prev = json.loads(self.current.manifest)
        need(type(start) is int and start == prev['committed'] and type(count) is int
             and 0 < count <= MAX_BATCH and start+count <= HORIZON, 'durable out-of-order absolute start')
        quota = BATCH_CAP.copy() if quota is None else quota
        occupancy = PERSISTENT_CAP.copy() if occupancy is None else occupancy
        under(quota, BATCH_CAP, 'durable reduce-only batch limits')
        under(occupancy, PERSISTENT_CAP, 'durable reduce-only occupancy limits')
        batch = Batch(self, start, count, quota, occupancy)
        self.writer = batch
        return batch

    def publish(self, batch, candidate, fail_before_pointer=False):
        need(self.writer is batch and self.current.identity == batch.parent.identity,
             'durable stale publication or writer')
        m, seen, rows, offsets, scan = reopen(candidate,candidate.identity,self.seed,self.fixture,batch.parent.identity)
        need(m['start'] == batch.start and m['count'] == batch.count
             and candidate.backing.startswith(batch.parent.backing)
             and all(seen.get(k)==v for k,v in batch.prior_seen.items()), 'durable exact successor lineage')
        need(not fail_before_pointer, 'durable injected failure before atomic pointer publication')
        self.current = candidate
        self.writer = None
        return scan


class Batch:
    def __init__(self, ledger, start, n, quota, occupancy):
        self.ledger, self.parent, self.start, self.count = ledger, ledger.current, start, n
        _, self.seen, self.rows, self.offsets, self.open_scan = reopen(
            self.parent, self.parent.identity, ledger.seed, ledger.fixture,
            json.loads(self.parent.manifest)['parent'])
        self.prior_seen = self.seen.copy()
        self.prior_live = len(self.rows)
        under(counts(self.seen,self.rows,self.parent.backing),occupancy,'durable prior persistent occupancy')
        self.backing = bytearray(self.parent.backing)
        self.quota, self.occupancy = quota, occupancy
        self.trace = DurableTrace(ledger.seed, ledger.fixture, n)
        self.trace.restore(self.seen,self.rows)
        self.used = dict.fromkeys(BATCH_CAP,0)
        self.raws, self.hits, self.writes = [], 0, 0

    def run(self, fail_before_pointer=False):
        need(self.ledger.writer is self and self.ledger.current is self.parent, 'durable stale batch owner')
        try:
            for epoch in range(self.start,self.start+self.count):
                used, raw, hits, writes = transition(self.trace,epoch,self.seen,self.rows,self.offsets,self.backing)
                self.used = {k:self.used[k]+used[k] for k in self.used}
                under(self.used,self.quota,'durable batch work quota refusal')
                under(counts(self.seen,self.rows,self.backing),self.occupancy,'durable persistent quota refusal')
                self.raws.append(raw)
                self.hits += hits
                self.writes += writes
            need(self.hits+len(self.rows) <= self.prior_live+self.used['rows'],
                 'durable shared lookup credit inclusive of prior live rows')
            candidate = make_generation(self.ledger.seed,self.parent.identity,self.start,self.count,self.used,
                                        self.raws,self.seen,self.rows,self.offsets,self.backing)
            publish_scan = self.ledger.publish(self,candidate,fail_before_pointer)
            return dict(start=self.start,count=self.count,used=self.used,occupancy=counts(self.seen,self.rows,self.backing),
                        prior_live_rows=self.prior_live,lookup_hits=self.hits,writes=self.writes,
                        open_scan=self.open_scan,publish_scan=publish_scan,raw_sha256=self.raws,
                        generation_sha256=candidate.identity,reference_work=self.trace.meter.work)
        except Exception:
            if self.ledger.writer is self:
                self.ledger.writer = None
            need(self.ledger.current is self.parent, 'durable failed batch left exact prior pointer')
            raise


def uninterrupted(seed, fixture):
    """Independent in-memory oracle; NOT an admitted 48-epoch native request."""
    trace = DurableTrace(seed,fixture,HORIZON)
    seen, rows, offsets, backing = {}, {}, {}, bytearray()
    journal, snapshots = [], {}
    for epoch in range(HORIZON):
        used, raw, hits, writes = transition(trace,epoch,seen,rows,offsets,backing)
        journal.append(dict(raw_sha256=raw,used=used,hits=hits,writes=writes))
        if epoch+1 in (32,HORIZON):
            snapshots[epoch+1] = (seen.copy(),rows.copy(),offsets.copy(),bytes(backing))
    return journal,snapshots


def pinned_native():
    """Load pinned archive bytes, not a mutable current result or native process."""
    from scripts import joint_evidence_archive as archive
    from scripts import replay_joint_two_epoch_packet as helper
    from scripts import replay_role_full52_suit_orbit_native as native
    from tests.role_full52_orbit_native_wire_reference import pinned_prospective
    _,packet,_ = archive.load(native.PACKET,helper,pin=native.PIN,version=native.VERSION,
        labels=('observations','builds','objects'),packager='package_role_full52_suit_orbit_native1.py.txt')
    files = packet['observations']
    raw = files['normal/result.json']
    need(raw == files['optimized/result.json'] and digest(raw) == native.REPORT,
         'durable exact pinned native report')
    report = helper.decode(raw)
    prospective, prospective_digest = pinned_prospective()
    need(report['pinned_prospective_report_sha256'] == prospective_digest,
         'durable native and earlier prospective parent relationship')
    return report, files, prospective, native.REPORT


def native_t32_parity(index, journal, snapshot, archive):
    report, files, prospective, report_digest = archive
    seen, rows, offsets, backing = snapshot
    result = report['training'][index]
    prior = prospective['seeds'][index]['prospective_orbit_trajectory']
    need(result['reference'] == prior, 'durable pinned native prospective trace identity')
    normal, optimized = (files[f'{mode}/seed{index}-storage/rows.bin'] for mode in ('normal','optimized'))
    need(normal == optimized == backing and digest(backing) == result['physical_sha256']
         and len(backing) == result['append_file_bytes'], 'durable exact archived native compact append bytes')
    stdout, enhanced = (files[f'{mode}/seed{index}/stdout.bin'] for mode in ('normal','optimized'))
    need(stdout == enhanced and digest(stdout) == result['native_sha256'],
         'durable exact archived native transcript bytes')
    reader = Reader(stdout,report['reservation']['output_disk_bytes'])
    reader.magic(b'OPLR9E14')
    reader.take(192)
    expected_raw = [digest(take_world(reader,epoch)) for epoch in range(1,33)]
    need(expected_raw == [row['raw_sha256'] for row in journal[:32]]
         == [row['raw_sha256'] for row in prior['epochs']],
         'durable exact archived native and earlier prospective T32 world sequence')
    saved, checkpoint = state_image(reader)
    need(saved == rows and digest(checkpoint) == result['canonical_state_sha256']
         and digest(t32_policy_image(rows)) == result['policy_sha256'] == prior['policy_sha256'],
         'durable exact archived native checkpoint and current/average policy')
    return dict(native_report_sha256=report_digest,raw_sequence_sha256=digest(bytes.fromhex(''.join(expected_raw))),
                native_compact_append_sha256=digest(backing),native_checkpoint_sha256=digest(checkpoint),
                native_policy_sha256=digest(t32_policy_image(rows)),exact_native_and_prospective=True)


def expect_failure(label, action, match):
    try:
        action()
    except ValueError as exc:
        need(match in str(exc), f'durable {label} wrong refusal: {exc}')
        return label
    raise ValueError(f'durable {label} unexpectedly accepted')


def controls(seed, fixture, expected):
    ledger = Ledger(seed, fixture)
    genesis = ledger.current
    ledger.begin(genesis.identity,0,8).run()
    parent = ledger.current
    m = json.loads(parent.manifest)
    results = []
    def check(label, action, match):
        results.append(expect_failure(label,action,match))
        need(ledger.current is parent, 'durable negative control unchanged generation')
    check('stale-parent',lambda:ledger.begin(genesis.identity,8,8),'stale or wrong parent')
    check('wrong-parent',lambda:ledger.begin('f'*64,8,8),'stale or wrong parent')
    check('out-of-order-start',lambda:ledger.begin(parent.identity,7,8),'out-of-order')
    writer = ledger.begin(parent.identity,8,8)
    check('overlapping-writer',lambda:ledger.begin(parent.identity,8,8),'exclusive writer')
    ledger.writer = None
    del writer
    def modified(**updates):
        return Generation(wire({**m,**updates}),parent.index,parent.backing)
    check('wrong-schema',lambda:reopen(modified(schema='v0'),modified(schema='v0').identity,
                                      seed,fixture,m['parent']),'immutable game contract')
    check('wrong-manifest-parent',lambda:reopen(modified(parent='f'*64),modified(parent='f'*64).identity,
                                                seed,fixture,m['parent']),'immutable game contract')
    check('wrong-next-ticket',lambda:reopen(modified(next_ticket=9),modified(next_ticket=9).identity,
                                             seed,fixture,m['parent']),'absolute commit')
    def replaced(raw=None, index=None):
        raw = parent.backing if raw is None else raw
        index = parent.index if index is None else index
        return Generation(wire({**m,'append_sha256':digest(raw),'index_sha256':digest(index)}),index,raw)
    def reopen_bad(candidate):
        return reopen(candidate,candidate.identity,seed,fixture,m['parent'])
    check('truncated-frame',lambda:reopen_bad(replaced(raw=parent.backing[:-1])),'short compact frame')
    damaged = bytearray(parent.backing)
    damaged[32] = 0
    check('corrupt-frame',lambda:reopen_bad(replaced(raw=bytes(damaged))),'compact frame tag')
    index = json.loads(parent.index)
    check('duplicate-descriptor',lambda:reopen_bad(replaced(index=wire([index[0],*index]))),
          'unique sorted full-key')
    invalid_index = [entry.copy() for entry in index]
    live = next(entry for entry in invalid_index if entry[5]>=0)
    live[7] = '0'*64
    check('wrong-frame-digest',lambda:reopen_bad(replaced(index=wire(invalid_index))),
          'latest exact frame digest/offset/size')
    check('batch-quota-refusal',lambda:ledger.begin(parent.identity,8,8,{**BATCH_CAP,'rows':1}).run(),
          'batch work quota refusal')
    check('prior-occupancy-refusal',lambda:ledger.begin(parent.identity,8,8,
          occupancy={**PERSISTENT_CAP,'index_keys':1}),'prior persistent occupancy')
    check('persistent-quota-refusal',lambda:ledger.begin(parent.identity,8,8,
          occupancy={**PERSISTENT_CAP,'index_keys':m['occupancy']['index_keys']}).run(),
          'persistent quota refusal')
    check('publication-failure',lambda:ledger.begin(parent.identity,8,8).run(fail_before_pointer=True),
          'before atomic pointer publication')
    ledger.begin(parent.identity,8,8).run()
    ledger.begin(ledger.current.identity,16,16).run()
    _, seen, rows, offsets, _ = reopen(ledger.current,ledger.current.identity,seed,fixture,
                                      json.loads(ledger.current.manifest)['parent'])
    need((seen,rows,offsets,ledger.current.backing)==expected,'durable deterministic recovery')
    return results


def report():
    fixture = FixtureOrbit()
    archive = pinned_native()
    output = []
    for seed_index, seed in enumerate(SEEDS):
        journal,snapshots = uninterrupted(seed,fixture)
        parent = native_t32_parity(seed_index,journal,snapshots[32],archive)
        cases = []
        for split in ((16,16),(8,8,16),(32,16)):
            ledger = Ledger(seed,fixture)
            receipts = []
            start = 0
            for n in split:
                receipts.append(ledger.begin(ledger.current.identity,start,n).run())
                start += n
            m, seen, rows, offsets, final_scan = reopen(ledger.current,ledger.current.identity,seed,fixture,
                                                        json.loads(ledger.current.manifest)['parent'])
            need((seen,rows,offsets,ledger.current.backing)==snapshots[start],
                 'durable exact every final key, offset, record and numerical state')
            need([h for b in receipts for h in b['raw_sha256']]==[e['raw_sha256'] for e in journal[:start]],
                 'durable exact uninterrupted physical tickets and integer Stage transcript')
            for b in receipts:
                reference = journal[b['start']:b['start']+b['count']]
                need(b['used']=={k:sum(e['used'][k] for e in reference) for k in BATCH_CAP}
                     and b['lookup_hits']==sum(e['hits'] for e in reference)
                     and b['writes']==sum(e['writes'] for e in reference), 'durable exact per-batch operation census')
            cases.append(dict(split=split,committed=start,occupancy=m['occupancy'],
                              absent_index_keys=len(seen)-len(rows),final_verification_scan=final_scan,
                              policy_sha256=m['state_sha256'],append_sha256=m['append_sha256'],
                              batches=receipts,exact_uninterrupted=True))
        output.append(dict(seed=seed.hex(),pinned_t32_parent=parent,cases=cases,
                           negative_controls=controls(seed,fixture,snapshots[32])))
    return dict(status='prospective-independent-durable-generation-model',schema=SCHEMA,
                physical_address=DOMAIN,absolute_arithmetic_horizon=MAX_ABSOLUTE_EPOCH,
                tested_horizon=HORIZON,batch_cap=BATCH_CAP,persistent_cap=PERSISTENT_CAP,seeds=output,
                native_calls=0,native_admission_verified=False,os_crash_durability_verified=False,
                bounded_reference_full_backing_scan=True,quality_evaluated=False,
                retained_cancellation_contract='Original Stage rejects disappearance of any retained row. Nonnegative '
                    'cumulative average cannot cancel, but regret-only rows can in general have signed cancellation; '
                    'this reference does not generalize the original rule or implement dropping previously retained rows.',
                absent_descriptor_contract='Rows observed but never retained have immutable index descriptors and no frame.')


if __name__=='__main__':
    print(json.dumps(report(),indent=2))
