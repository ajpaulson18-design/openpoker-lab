"""Independent timing-frame parser and predeclared observer gates for T56."""
from statistics import median

from tests.role_proof11_budget32_profile_reference import MAX_NS, POSITIONS, parse as direct
from tests.role_proof11_t56_wire_reference import EPOCHS, forecast
from tests.virtual_role_walk_reference import need

MODES = ('direct', 'disabled', 'walk')
PAIRS = 12
WARMUPS = 1
CLOCK_READS = EPOCHS * 10
SCOPE = (131072, 1024, 65536)
STDERR_CAP = 12288

def reservation():
    model = forecast()
    observer = {'work': 1_000_000, 'entries': 1024, 'payload_bits': 65536}
    need(64 * (7 * model['quotas']['rows'] + EPOCHS) + SCOPE[0] <= observer['work'] and
         CLOCK_READS <= SCOPE[1] and 64 * CLOCK_READS <= SCOPE[2] and
         all(model[name] + cap <= model['caps'][name] for name, cap in observer.items()),
         'T56 observers fit existing model and output limits')
    return {'direct': {'work': 1024, 'entries': 32, 'payload_bits': 2048},
            'profile': observer, 'stderr_bytes': STDERR_CAP}

def order(seed, repetition):
    index = max(0, repetition - WARMUPS)
    modes = MODES if (seed + index // len(MODES)) % 2 == 0 else MODES[::-1]
    offset = (seed + index) % len(MODES)
    return modes[offset:] + modes[:offset]

def parse(raw, mode):
    need(mode in MODES and 0 < len(raw) <= STDERR_CAP and raw.endswith(b'\n'), 'bounded T56 diagnostic stream')
    if mode != 'walk':
        return direct(raw, mode, None)
    lines = raw.splitlines()
    need(len(lines) == EPOCHS + 2, 'T56 complete role-mark frame count')
    inclusive = direct(lines[0] + b'\n', 'direct', None)
    walk = inclusive['walk_ns']
    scope = ('ROLE_PHASE_SCOPE', EPOCHS, CLOCK_READS, *SCOPE, walk)
    need(lines[1].split() == [str(word).encode() for word in scope], 'T56 exact observer clock scope')
    previous = 0
    marks = []
    totals = dict.fromkeys(POSITIONS, 0)
    for epoch, line in enumerate(lines[2:], 1):
        words = line.split()
        need(len(words) == 12 and words[:2] == [b'ROLE_PHASE_EPOCH', str(epoch).encode()] and
             all(word.isdigit() for word in words[2:]), 'T56 exact ordered phase epoch')
        row = list(map(int, words[2:]))
        need(previous <= row[0] <= row[-1] <= min(walk, MAX_NS) and row == sorted(row) and row[-1] > row[0],
             'T56 monotone, inclusive, nonoverlapping phase timestamps')
        for phase, start, end in zip(POSITIONS, row, row[1:]):
            totals[phase] += end - start
        marks.append(row)
        previous = row[-1]
    totals['outer_residual'] = walk - sum(totals.values())
    return {**inclusive, 'marks': marks, 'phase_ns': totals, 'clock_reads': CLOCK_READS}

def controls():
    head = b'ROLE_COLD_WALK_NS 2000 ROLE_COLD_EXPORT_NS 100'
    scope = ('ROLE_PHASE_SCOPE ' + ' '.join(map(str, (EPOCHS, CLOCK_READS, *SCOPE, 2000)))).encode()
    marks = [('ROLE_PHASE_EPOCH ' + str(epoch+1) + ' ' +
              ' '.join(str(epoch*25+j*2) for j in range(10))).encode() for epoch in range(EPOCHS)]
    need(parse(b'\n'.join([head, scope, *marks])+b'\n', 'walk')['clock_reads'] == CLOCK_READS,
         'valid independent synthetic T56 timing frame')
    tests = (
        ('short-trace', 'walk', [head, scope, *marks[:-1]]),
        ('bad-scope', 'walk', [head, scope.replace(b'560', b'559'), *marks]),
        ('nonmonotone', 'walk', [head, scope, marks[0].replace(b' 0 2 ', b' 2 0 '), *marks[1:]]),
        ('disabled-observer-frame', 'disabled', [head, scope]),
        ('zero-walk', 'direct', [head.replace(b'2000', b'0')]),
    )
    refused = []
    for label, mode, lines in tests:
        try:
            parse(b'\n'.join(lines)+b'\n', mode)
        except ValueError:
            refused.append(label)
        else:
            raise ValueError('malformed T56 diagnostic accepted '+label)
    return refused

def summarize(records):
    limits = {'disabled_over_direct': (1.05, 1.10), 'walk_over_disabled': (1.05, 1.10),
              'walk_over_direct': (1.10, 1.15)}
    comparisons = {name: name.split('_over_') for name in limits}
    pooled = {name: [] for name in limits}
    seeds = []
    need(len(records) == 3*(PAIRS+WARMUPS), 'T56 predetermined diagnostic record census')
    for seed in range(3):
        rows = [row for row in records if row['seed_index'] == seed and not row['warmup']]
        need(len(rows) == PAIRS and all(row['order'] == list(order(seed, row['rep'])) for row in rows),
             'T56 exact measured order')
        for mode in MODES:
            need(all(sum(row['order'][position] == mode for row in rows) == PAIRS//len(MODES)
                     for position in range(len(MODES))), 'T56 balanced positional order')
        ratios = {}
        for name, (left, right) in comparisons.items():
            ratio = [row[left]['walk_ns']/row[right]['walk_ns'] for row in rows]
            pooled[name].extend(ratio)
            ratios[name] = median(ratio)
        phases = {name: sum(row['walk']['phase_ns'][name] for row in rows)
                  for name in (*POSITIONS, 'outer_residual')}
        whole = sum(row['walk']['walk_ns'] for row in rows)
        need(sum(phases.values()) == whole and min(phases.values()) >= 0, 'T56 phase and wall reconciliation')
        seeds.append({'seed_index': seed, 'median_walk_ns': {m: median(r[m]['walk_ns'] for r in rows) for m in MODES},
                      'median_export_ns': {m: median(r[m]['export_ns'] for r in rows) for m in MODES},
                      'median_observer_ratios': ratios, 'observed_walk_phase_shares': {n: v/whole for n, v in phases.items()}})
    ratios = {name: median(values) for name, values in pooled.items()}
    gates = {name: ratios[name] <= pooled_cap and all(s['median_observer_ratios'][name] <= seed_cap for s in seeds)
             for name, (pooled_cap, seed_cap) in limits.items()}
    return {'seeds': seeds, 'pooled_median_ratios': ratios, 'observer_gates': gates,
            'walk_attribution_qualified': all(gates.values()),
            'thresholds': {n: {'pooled': a, 'each_seed': b} for n, (a,b) in limits.items()},
            'measured_native_calls': 3*PAIRS*len(MODES), 'warmup_native_calls': 3*WARMUPS*len(MODES)}
