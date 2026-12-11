"""Measure disjoint certified paged training phases on the frozen three-seed continuation."""
import argparse
from itertools import permutations
import json
from pathlib import Path
from shutil import copytree
from statistics import median
from struct import unpack_from

from scripts import build_native_exact_four_street as engine
from scripts import run_role_full52_paged_training as paged
from scripts.replay_role_full52_published_policy import VALIDATION_SHA256
from scripts.run_opponent_action_study import ROOT, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from tests.role_full52_durable_walk_profile_reference import GATES, unsigned
from tests.virtual_frozen_run_control import run_bounded_child


MODULE = 'scripts/profile_role_full52_paged_training.py'
MODES = ('direct', 'disabled', 'active')
ORDER = tuple(permutations(MODES))
PHASE_HEADER = 'native/virtual_role_phase_diagnostics.hpp'
BUILD_FILES = ('scripts/build_native_exact_four_street.py', *(
    'third_party/boost-multiprecision-1.92.0/' + name
    for name in ('manifest.json', 'LICENSE_1_0.txt', 'headers.zip')))
PHASES = (
    'world_prepare', 'walk_setup', 'traversal', 'seal', 'stage', 'raw_serialization',
    'pre_commit', 'store_commit_entry', 'project_and_sort', 'validate_segment',
    'copy_on_write', 'append_rows_and_build_frame', 'flush_logs', 'write_frame',
    'verify_successor_root', 'build_certificate', 'write_certificate', 'backing_commit_exit',
    'store_commit_exit', 'world_cleanup',
)


def replace(raw, old, new):
    newline = b'\r\n' if b'\r\n' in raw else b'\n'
    key = old.encode().replace(b'\n', newline)
    replacement = new.encode().replace(b'\n', newline)
    need(raw.count(key) == 1, 'paged profile exact source anchor ' + old)
    return raw.replace(key, replacement)


def mark(raw, point, anchor, after=False):
    stamp = ('    openpoker::virtual_role_phase_diagnostics::mark('
             'openpoker::virtual_role_phase_diagnostics::Mark::' + point + ');')
    return replace(raw, anchor, anchor + '\n' + stamp if after else stamp + '\n' + anchor)


def overlay(sources, observer):
    raw = {name: data for name, data in sources.items() if name.endswith(('.hpp', '.cpp'))}
    probe = replace(raw[paged.PROBE], '// Execute the original exact seeded sampled walk against a certified paged predecessor.',
                    '#include <chrono>\nusing PagedClock = std::chrono::steady_clock;')
    if observer:
        probe = replace(probe, '#define OPENPOKER_ROLE_RESUME_ENTRY', '#define OPENPOKER_ROLE_PHASE_DIAGNOSTICS\n'
                        '#define OPENPOKER_ROLE_PHASE_DIAGNOSTICS_T16\n#define OPENPOKER_ROLE_RESUME_ENTRY')
        probe = replace(probe, 'const std::array<std::uint64_t,4>& seed,const snap::Trust& trust) {',
                        'const std::array<std::uint64_t,4>& seed,const snap::Trust& trust,bool profile) {')
        probe = replace(probe, '    t::require(argc==6,', '    const bool profile=argc==7 && std::string_view(argv[6])=="--profile";\n'
                        '    t::require(argc==6 || profile,')
        probe = replace(probe, '    train(argv[1],argv[2],seed,trust);', '    train(argv[1],argv[2],seed,trust,profile);')
    launch = '        write_seeded_worlds(out,source,history,owner,model,schedule,parent,33);'
    clock = '        const auto start=PagedClock::now();\n'
    finish = ('\n        const auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(PagedClock::now()-start).count();'
              '\n        std::cerr << "PAGED_WALK_NS " << elapsed << \'\\n\';')
    if observer:
        clock = ('        namespace phase=openpoker::virtual_role_phase_diagnostics;\n'
                 '        phase::Recorder recorder;\n' + clock +
                 '        if(profile)recorder.start(start);\n'
                 '        {phase::Scope scope(profile?&recorder:nullptr);\n')
        launch += '\n        }'
        finish += '\n        if(profile)recorder.emit(std::cerr,static_cast<std::uint64_t>(elapsed));'
    probe = replace(probe, '        write_seeded_worlds(out,source,history,owner,model,schedule,parent,33);',
                    clock + launch + finish)
    raw[paged.PROBE] = probe
    if not observer:
        return raw
    header = raw[PHASE_HEADER]
    header = replace(header, 'epochs=16, marks_per_epoch=10', 'epochs=16, marks_per_epoch=21')
    header = replace(header, 'work=32768, entries=256, payload_bits=16384, output_bytes=4096',
                     'work=65536, entries=384, payload_bits=32768, output_bytes=8192')
    header = replace(header, 'sizeof(Recorder)<=2048,"role T16', 'sizeof(Recorder)<=4096,"role T16')
    header = replace(header, 'stage_end,raw_end,commit_begin,commit_end,world_end',
                     'stage_end,raw_end,commit_begin,paged_begin,advance_begin,cow_begin,cow_end,log_flush,'
                     'frame_write,advance_end,certificate_begin,certificate_write,certificate_end,paged_end,commit_end,world_end')
    raw[PHASE_HEADER] = header
    addr = 'native/virtual_role_addressed_page_log.hpp'
    raw[addr] = replace(raw[addr], '#pragma once', '#pragma once\n#include "virtual_role_phase_diagnostics.hpp"')
    for point, anchor, after in (
        ('cow_begin', '        DeltaHash delta(page_delta_domain);', False),
        ('cow_end', '        require(rows_->append(segment)', False),
        ('log_flush', '        pages_->flush();rows_->flush();', False),
        ('frame_write', '        pages_->flush();rows_->flush();', True),
        ('advance_end', '++receipt_.frame_write_calls;', True),
    ):
        raw[addr] = mark(raw[addr], point, anchor, after)
    backing = 'native/virtual_role_paged_epoch_backing.hpp'
    for point, anchor, after in (
        ('paged_begin', '    void commit(const std::array<Word, 6>& logical) try {', True),
        ('advance_begin', '        pages_.advance(epoch_, changes, segment);', False),
        ('certificate_begin', '        issue_certificate(next, changes, segment);', False),
        ('certificate_write', '        certificates_.write(', False),
        ('certificate_end', '        issue_certificate(next, changes, segment);', True),
        ('paged_end', '        epoch_ = 0;', True),
    ):
        raw[backing] = mark(raw[backing], point, anchor, after)
    return raw


def build(destination, sources, observer, transform=None):
    transformed = overlay(sources, observer)
    if transform is not None:
        transformed = transform(transformed)
    source_dir = destination / 'source'
    paths = dict(transformed)
    paths.update({name: (ROOT / name).read_bytes() for name in BUILD_FILES})
    for name, raw in paths.items():
        path = source_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    target = 'role-full52-paged-profile'
    engine.TARGETS[target] = ('native-' + target, (paged.PROBE, *sorted(set(transformed)-{paged.PROBE})))
    original = engine.ROOT, engine.DEPENDENCY
    try:
        engine.ROOT = source_dir
        engine.DEPENDENCY = source_dir / 'third_party/boost-multiprecision-1.92.0'
        manifest = engine.build(destination / 'build', target=target)
    finally:
        engine.ROOT, engine.DEPENDENCY = original
    return manifest


def parse(raw, active):
    lines = raw.splitlines()
    need(0 < len(raw) <= 8192 and len(lines) == (18 if active else 1), 'paged profile exact timing record extent')
    head = lines[0].split()
    need(len(head) == 2 and head[0] == b'PAGED_WALK_NS', 'paged profile inclusive timer identity')
    elapsed = unsigned(head[1])
    need(0 < elapsed <= 120_000_000_000, 'paged profile positive bounded measured time')
    if not active:
        return {'walk_ns': elapsed}
    header = lines[1].split()
    need(len(header) == 7 and header[0] == b'ROLE_PHASE_SCOPE' and tuple(map(unsigned, header[1:])) ==
         (16, 336, 65536, 384, 32768, elapsed), 'paged profile exact observer capacity and extent')
    phases = dict.fromkeys(PHASES, 0)
    previous = 0
    marks = []
    for epoch, raw in enumerate(lines[2:], 1):
        fields = raw.split()
        need(len(fields) == 23 and fields[0] == b'ROLE_PHASE_EPOCH' and unsigned(fields[1]) == epoch,
             'paged profile exact ordered phase census')
        times = tuple(map(unsigned, fields[2:]))
        need(previous <= times[0] and times[-1] <= elapsed and times == tuple(sorted(times)),
             'paged profile nonoverlapping measured intervals')
        previous = times[-1]
        marks.append(times)
        for name, start, end in zip(PHASES, times[:-1], times[1:], strict=True):
            phases[name] += end-start
    phases['inter_epoch_residual'] = elapsed-sum(phases.values())
    need(phases['inter_epoch_residual'] >= 0, 'paged profile complete reconciled disjoint timing')
    return {'walk_ns': elapsed, 'phase_ns': phases, 'marks_ns': marks}


def run_trial(executable, source, expected, directory, active=False, allow_owner_growth=False):
    directory.mkdir()
    args = json.loads((source / 'trained-invocation.json').read_bytes())['argv']
    frozen_prior = source / 'prior'
    before = {p.name: sha(p.read_bytes()) for p in frozen_prior.iterdir()}
    want = (source / 'trained/stdout.bin').read_bytes()
    need(sha(want) == expected['native_wire_sha256'] and args[3] == expected['seed'],
         'paged profile exact prior seed and independent transcript control')
    prior, stage = directory / 'prior', directory / 'staged'
    copytree(frozen_prior, prior)
    argv = [executable, str(prior), str(stage), *args[3:]]
    if active:
        argv.append('--profile')
    (directory / 'invocation.json').write_bytes(encode(argv))
    child = directory / 'process'
    status = run_bounded_child(argv, b'', child, stdout_limit=paged.OUTPUT_CAP,
                               stderr_limit=8192, timeout=60)
    need((status['status'], status['actual_exit_observed'], status['returncode'], status['failures']) ==
         ('exited', True, 0, []), 'paged profile exact successful child ' + str(child))
    raw = (child / 'stdout.bin').read_bytes()
    owned_bytes = expected['backing_owner_bytes']
    if allow_owner_growth:
        _, reader = paged.walk_bytes(raw, 8)
        reader.magic(b'OPLRPS01')
        reader.words(8 + len(paged.PHYSICAL_FIELDS))
        offset = reader.at
        owned_bytes = unpack_from('<Q', raw, offset)[0]
        need(0 < owned_bytes <= 80 << 10, 'paged profile unchanged owner byte ceiling')
        raw = raw[:offset] + want[offset:offset+8] + raw[offset+8:]
    need(raw == want and
         all(sha((prior / n).read_bytes()) == marker for n, marker in before.items()),
         'paged profile exact native transcript and immutable predecessor')
    for name, receipt in (*expected['suffixes'].items(), ('generations', expected['generation_stream']),
                          ('certificates', expected['certificate_stream'])):
        measured = (stage / (name + '.delta')).read_bytes()
        need((len(measured), sha(measured)) == (receipt['bytes'], receipt['sha256']),
             'paged profile exact authenticated suffix ' + name)
    outcome = parse((child / 'stderr.bin').read_bytes(), active)
    outcome['process_seconds'] = status['duration_seconds']
    outcome['backing_owner_bytes'] = owned_bytes
    return outcome


def study(exact, output):
    original = paged.sources()
    identity = paged.source_identity({**original, MODULE: (ROOT / MODULE).read_bytes()})
    proof_bytes = (exact / 'result.json').read_bytes()
    need(sha(proof_bytes) == VALIDATION_SHA256, 'paged profile frozen independent publication and training proof')
    proof = json.loads(proof_bytes)
    result = paged.fresh(output)
    (result / 'source-identity.json').write_bytes(encode(identity))
    (result / 'proof.json').write_bytes(proof_bytes)
    builds = {mode: build(result / mode, original, mode == 'observer')
              for mode in ('direct', 'observer')}
    need(builds['direct']['compiler_sha256'] == builds['observer']['compiler_sha256'] and
         builds['direct']['flags'][:-1] == builds['observer']['flags'][:-1] and
         builds['direct']['dependency_archive_sha256'] == builds['observer']['dependency_archive_sha256'],
         'paged profile same compiler, dependency and strict optimization flags')
    observations = []
    for block in range(-1, 12):
        for offset in range(3):
            seed = (offset + block) % 3
            row = proof['seeds'][seed]
            source = exact / f'seed{seed}'
            case = result / f'seed{seed}/block{block}'
            case.mkdir(parents=True)
            modes = ORDER[(block+seed) % len(ORDER)]
            outcomes = {}
            for mode in modes:
                exe = builds['direct' if mode == 'direct' else 'observer']['executable']
                outcomes[mode] = run_trial(exe, source, row, case / mode, mode == 'active')
            observations.append({'seed': seed, 'block': block, 'order': modes, 'outcomes': outcomes})
    need(paged.sources() == original and paged.source_identity({**original, MODULE: (ROOT / MODULE).read_bytes()}) ==
         identity, 'paged profile fixed final sources')
    measured = [row for row in observations if row['block'] >= 0]
    scopes = {}
    for check, (pooled_cap, seed_cap) in GATES.items():
        left, right = check.split('_over_')
        ratios = [(row['seed'], row['outcomes'][left]['walk_ns']/row['outcomes'][right]['walk_ns']) for row in measured]
        pooled = median(r for _, r in ratios)
        seeds = [median(r for i, r in ratios if i == seed) for seed in range(3)]
        scopes[check] = {'pooled': pooled, 'per_seed': seeds, 'gate': [pooled_cap, seed_cap],
                         'passed': pooled <= pooled_cap and max(seeds) <= seed_cap}
    report = {'status': 'measured-certified-paged-training-phases', 'source': identity['head'],
              'validation_sha256': VALIDATION_SHA256, 'actual_process_exits': 3*len(observations),
              'qualified': all(check['passed'] for check in scopes.values()), 'gates': scopes,
              'per_seed_phase_shares': [{name: median(row['outcomes']['active']['phase_ns'][name] /
                   row['outcomes']['active']['walk_ns'] for row in measured if row['seed'] == seed)
                   for name in (*PHASES, 'inter_epoch_residual')} for seed in range(3)],
              'observations': observations}
    (result / 'result.json').write_bytes(encode(report))
    return report


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('frozen_validation', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    report = study(args.frozen_validation.resolve(), args.output)
    print(sha(encode(report)), report['qualified'])
