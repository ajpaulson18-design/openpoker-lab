"""Rebuild published timing results from bounded raw observations and exact solver receipts."""
from io import BytesIO
import json
from statistics import median
from struct import pack, unpack_from
from zipfile import ZipFile

from scripts import benchmark_role_full52_paged_page_writes as candidates
from scripts import profile_role_full52_paged_training as phase
from scripts.run_opponent_action_study import ROOT, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha


ARCHIVE = ROOT / 'benchmarks/results/role-full52-paged-training-v1/certified-paged-cow-process-evidence.zip'
ARCHIVE_SHA256 = '1ecabe7846a9f26a43c90991ab0e0dc2e81e7e3cea3efec69d8f8cdeca616170'
MODES = {'phase': ('direct', 'observer'), 'candidates': candidates.MODES}


def inventory():
    with ARCHIVE.open('rb') as stream:
        data = stream.read(12 << 20)
    need(len(data) < 12 << 20 and sha(data) == ARCHIVE_SHA256, 'paged timing exact published archive')
    with ZipFile(BytesIO(data)) as archive:
        members = archive.infolist()
        need(len(members) == 1299 and len({item.filename for item in members}) == len(members) and
             sum(item.file_size for item in members) < 40 << 20, 'paged timing exact bounded archive inventory')
        raw = {item.filename: archive.read(item) for item in members}
    index = json.loads(raw.pop('members.json'))
    need(set(index) == set(raw) and all(item == {'bytes': len(raw[name]), 'sha256': sha(raw[name])}
         for name, item in index.items()), 'paged timing exact archived bytes')
    return raw


def receipt(raw, path, code):
    record = json.loads(raw[path + '/process/process.json'])
    streams = [raw[path + f'/process/{name}.bin'] for name in ('stdout', 'stderr')]
    need((record['status'], record['returncode'], record['actual_exit_observed'], record['automatic_retries'], record['failures'])
         == ('exited', code, True, 0, []) and record['request_sha256'] == sha(b'') and
         record['streams'] == [{'observed_bytes': len(s), 'saved_bytes': len(s), 'sha256': sha(s)} for s in streams],
         'paged timing exact native process receipts')
    return (*streams, record['duration_seconds'])


def rebuild(raw, label):
    prefix = label + '/'
    report = json.loads(raw[prefix + 'result.json'])
    independent = raw[prefix + 'proof.json']
    need(sha(independent) == phase.VALIDATION_SHA256 == report['validation_sha256'] and
         report['source'] == json.loads(raw[prefix + 'source-identity.json'])['head'],
         'paged timing exact authenticated training reference and measured source')
    seeds = json.loads(independent)['seeds']
    for mode in MODES[label]:
        build = json.loads(raw[prefix + mode + '/build/native-exact-build-manifest.json'])
        need(all(sha(raw[prefix + mode + '/source/' + name]) == mark
                 for name, mark in build['source_sha256'].items()), 'paged timing exact compiled source members')
    rows = report['observations']
    need(len(rows) == 39 and {(r['seed'], r['block']) for r in rows} ==
         {(i, j) for i in range(3) for j in range(-1, 12)}, 'paged timing exact measured and warmup census')
    for row in rows:
        reference = seeds[row['seed']]
        order = (phase.ORDER if label == 'phase' else candidates.ORDER)[(row['block']+row['seed']) % 6]
        need(row['order'] == list(order) and set(row['outcomes']) == set(order), 'paged timing exact paired order')
        for mode in order:
            path = prefix + f"seed{row['seed']}/block{row['block']}/{mode}"
            stdout, stderr, duration = receipt(raw, path, 0)
            saved = row['outcomes'][mode]
            actual = phase.parse(stderr, mode == 'active')
            actual['process_seconds'] = duration
            if label == 'candidates':
                _, reader = phase.paged.walk_bytes(stdout, 8)
                reader.magic(b'OPLRPS01')
                reader.words(8 + len(phase.paged.PHYSICAL_FIELDS))
                offset = reader.at
                actual['backing_owner_bytes'] = unpack_from('<Q', stdout, offset)[0]
                need(0 < actual['backing_owner_bytes'] <= 80 << 10, 'paged timing bounded candidate backing bytes')
                if mode == 'append-cursor':
                    stdout = stdout[:offset] + pack('<Q', reference['backing_owner_bytes']) + stdout[offset+8:]
            need(sha(stdout) == reference['native_wire_sha256'] and json.loads(encode(actual)) == saved,
                 'paged timing exact independent solver transcript and observed duration')
            if row['block'] == 0:
                for name, expected in (*reference['suffixes'].items(), ('generations', reference['generation_stream']),
                                       ('certificates', reference['certificate_stream'])):
                    suffix = raw[path + '/staged/' + name + '.delta']
                    need(len(suffix) == expected['bytes'] and sha(suffix) == expected['sha256'],
                         'paged timing exact representative staged suffix')
    measured = [row for row in rows if row['block'] >= 0]
    if label == 'phase':
        result = {}
        for name, (pooled_cap, seed_cap) in phase.GATES.items():
            left, right = name.split('_over_')
            comparisons = [(r['seed'], r['outcomes'][left]['walk_ns']/r['outcomes'][right]['walk_ns']) for r in measured]
            pooled = median(ratio for _, ratio in comparisons)
            per_seed = [median(r for i, r in comparisons if i == seed) for seed in range(3)]
            result[name] = {'pooled': pooled, 'per_seed': per_seed, 'gate': [pooled_cap, seed_cap],
                            'passed': pooled <= pooled_cap and max(per_seed) <= seed_cap}
        shares = [{name: median(row['outcomes']['active']['phase_ns'][name] / row['outcomes']['active']['walk_ns']
                   for row in measured if row['seed'] == seed)
                   for name in (*phase.PHASES, 'inter_epoch_residual')} for seed in range(3)]
        need(result == report['gates'] and shares == report['per_seed_phase_shares'] and
             report['qualified'] == all(gate['passed'] for gate in result.values()) and report['actual_process_exits'] == 117,
             'paged timing exact observed phase attribution and missed overhead gate')
        return {'gates': result, 'phase_shares': shares, 'actual_process_exits': 117}

    result = {}
    for mode in candidates.MODES:
        stdout, stderr, _ = receipt(raw, prefix + 'corruption-' + mode, 2)
        need(not stdout and stderr.splitlines() == [b'addressed page exact bytes at authenticated physical address'],
             'paged timing exact corrupted-root refusal')
        if mode == 'baseline':
            continue
        ratios = [(r['seed'], r['outcomes'][mode]['walk_ns']/r['outcomes']['baseline']['walk_ns'],
                   r['outcomes'][mode]['process_seconds']/r['outcomes']['baseline']['process_seconds']) for r in measured]
        walk, wall = median(w for _, w, _ in ratios), median(total for _, _, total in ratios)
        seeds = [median(w for index, w, _ in ratios if index == seed) for seed in range(3)]
        faster = sum(w < 1 for _, w, _ in ratios)
        result[mode] = {'walk_median': walk, 'per_seed_walk_medians': seeds, 'wall_median': wall,
                        'faster_walk_pairs': faster, 'passed': walk <= candidates.WALK_CAP and wall <= candidates.WALL_CAP
                        and max(seeds) <= candidates.SEED_CAP and faster >= candidates.FAST_PAIRS}
    need(result == report['benchmarks'] and report['actual_process_exits'] == 120, 'paged timing exact comparison gates')
    return {'benchmarks': result, 'actual_process_exits': 120}


if __name__ == '__main__':
    data = inventory()
    print(encode({label: rebuild(data, label) for label in MODES}).decode(), end='')
