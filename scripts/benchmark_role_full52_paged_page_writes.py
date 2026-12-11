"""Compare two isolated copy-on-write changes with the exact certified paged trainer."""
import argparse
from itertools import permutations
import json
from pathlib import Path
from shutil import copytree
from statistics import median
from struct import unpack_from

from scripts import profile_role_full52_paged_training as profile
from scripts.run_opponent_action_study import ROOT, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from tests.virtual_frozen_run_control import run_bounded_child


MODULE = 'scripts/benchmark_role_full52_paged_page_writes.py'
OWNER = 'native/virtual_role_addressed_page_log.hpp'
MODES = ('baseline', 'one-digest', 'append-cursor')
ORDER = tuple(permutations(MODES))
WALK_CAP, WALL_CAP, SEED_CAP, FAST_PAIRS = 0.95, 1.02, 1.05, 24


def one_digest(sources):
    raw = sources[OWNER]
    raw = profile.replace(raw, 'inline void validate_page(Page& page,const Ref& ref,Word row_extent) {',
        'namespace detail {\ninline void inspect_page(Page& page,const Ref& ref,Word row_extent,const Hash& hash) {')
    raw = profile.replace(raw, 'p::hash(raw,page_domain)==ref.base.digest', 'hash==ref.base.digest')
    raw = profile.replace(raw, 'class DeltaHash final {', '''} // namespace detail

inline void validate_page(Page& page,const Ref& ref,Word row_extent) {
    detail::inspect_page(page,ref,row_extent,p::hash(page.bytes(),page_domain));
}

class DeltaHash final {''')
    raw = profile.replace(raw, '        validate_page(page,ref,row_extent);',
        '        detail::inspect_page(page,ref,row_extent,ref.base.digest);')
    return {**sources, OWNER: raw}


def append_cursor(sources):
    raw = sources[OWNER]
    raw = profile.replace(raw, '    Word opens_=0,prefix_reads_=0,suffix_reads_=0,append_calls_=0;',
        '    Word opens_=0,prefix_reads_=0,suffix_reads_=0,append_calls_=0;\n    bool writing_at_end_=false;')
    raw = profile.replace(raw, '            stream=&suffix_;local=offset-prefix_size_;',
        '            writing_at_end_=false;\n            stream=&suffix_;local=offset-prefix_size_;')
    raw = profile.replace(raw, '''        suffix_.clear();suffix_.seekp(static_cast<std::streamoff>(suffix_size_));
        require(bool(suffix_),"addressed page exact suffix append seek");''', '''        if(!writing_at_end_) {
            suffix_.clear();
            suffix_.seekp(static_cast<std::streamoff>(suffix_size_));
            require(bool(suffix_),"addressed page exact suffix append seek");
        }''')
    raw = profile.replace(raw, '        suffix_size_+=raw.size();++append_calls_;return offset;',
        '        writing_at_end_=true;\n        suffix_size_+=raw.size();++append_calls_;return offset;')
    return {**sources, OWNER: raw}


def verify_corruption(exe, seed, directory):
    directory.mkdir()
    args = json.loads((seed / 'trained-invocation.json').read_bytes())['argv']
    prior = directory / 'prior'
    copytree(seed / 'prior', prior)
    envelope = (prior / 'current.root.bin').read_bytes()
    offset = unpack_from('<Q', envelope, 352)[0] >> 12
    page_file = prior / 'pages32.bin'
    corrupt = bytearray(page_file.read_bytes())
    corrupt[offset + 40] ^= 1
    page_file.write_bytes(corrupt)
    argv = [exe, str(prior), str(directory / 'staged'), *args[3:]]
    (directory / 'invocation.json').write_bytes(encode(argv))
    output = directory / 'process'
    status = run_bounded_child(argv, b'', output, stdout_limit=8192, stderr_limit=8192, timeout=60)
    need((status['status'], status['actual_exit_observed'], status['returncode'], status['failures']) ==
         ('exited', True, 2, []) and not (output / 'stdout.bin').read_bytes() and
         (output / 'stderr.bin').read_bytes().splitlines() ==
         [b'addressed page exact bytes at authenticated physical address'] and
         page_file.read_bytes() == corrupt, 'paged page paths reject corrupt authenticated root without mutation')


def benchmark(exact, output):
    native = profile.paged.sources()
    sources = {**native, MODULE: (ROOT / MODULE).read_bytes(), profile.MODULE: (ROOT / profile.MODULE).read_bytes()}
    identity = profile.paged.source_identity(sources)
    proof_bytes = (exact / 'result.json').read_bytes()
    need(sha(proof_bytes) == profile.VALIDATION_SHA256, 'paged page paths frozen independent training proof')
    proof = json.loads(proof_bytes)
    output = profile.paged.fresh(output)
    (output / 'source-identity.json').write_bytes(encode(identity))
    (output / 'proof.json').write_bytes(proof_bytes)
    builds = {mode: profile.build(output / mode, native, False, transform)
              for mode, transform in zip(MODES, (None, one_digest, append_cursor), strict=True)}
    baseline = builds['baseline']
    need(all((m['compiler_sha256'], m['flags'][:-1], m['dependency_archive_sha256']) ==
             (baseline['compiler_sha256'], baseline['flags'][:-1], baseline['dependency_archive_sha256'])
             for m in builds.values()), 'paged page paths identical strict compiler and dependency')
    observations = []
    for block in range(-1, 12):
        for offset in range(3):
            index = (block + offset) % 3
            source = exact / f'seed{index}'
            seed = proof['seeds'][index]
            case = output / f'seed{index}/block{block}'
            case.mkdir(parents=True)
            modes = ORDER[(block+index) % len(ORDER)]
            outcomes = {mode: profile.run_trial(builds[mode]['executable'], source, seed, case / mode,
                        allow_owner_growth=mode == 'append-cursor') for mode in modes}
            observations.append({'seed': index, 'block': block, 'order': modes, 'outcomes': outcomes})
    for mode in MODES:
        verify_corruption(builds[mode]['executable'], exact / 'seed0', output / f'corruption-{mode}')
    measured = [row for row in observations if row['block'] >= 0]
    outcomes = {}
    for mode in MODES[1:]:
        ratios = [(row['seed'], row['outcomes'][mode]['walk_ns']/row['outcomes']['baseline']['walk_ns'],
                   row['outcomes'][mode]['process_seconds']/row['outcomes']['baseline']['process_seconds'])
                  for row in measured]
        pooled, wall = median(walk for _, walk, _ in ratios), median(total for _, _, total in ratios)
        seeds = [median(walk for index, walk, _ in ratios if index == seed) for seed in range(3)]
        faster = sum(walk < 1 for _, walk, _ in ratios)
        outcomes[mode] = {'walk_median': pooled, 'per_seed_walk_medians': seeds, 'wall_median': wall,
                          'faster_walk_pairs': faster,
                          'passed': pooled <= WALK_CAP and wall <= WALL_CAP and max(seeds) <= SEED_CAP and
                          faster >= FAST_PAIRS}
    need(profile.paged.sources() == native and all((ROOT / name).read_bytes() == data for name, data in sources.items())
         and profile.paged.source_identity(sources) == identity, 'paged page paths fixed measured source')
    report = {'status': 'measured-paged-copy-on-write-candidates', 'source': identity['head'],
              'validation_sha256': profile.VALIDATION_SHA256, 'actual_process_exits': 3*len(observations)+3,
              'benchmarks': outcomes, 'observations': observations, 'gates': {
                  'walk_median': WALK_CAP, 'max_seed_walk_median': SEED_CAP,
                  'wall_median': WALL_CAP, 'minimum_faster_pairs': FAST_PAIRS}}
    (output / 'result.json').write_bytes(encode(report))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('frozen_validation', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    result = benchmark(args.frozen_validation.resolve(), args.output)
    print(sha(encode(result)), result['benchmarks'])
