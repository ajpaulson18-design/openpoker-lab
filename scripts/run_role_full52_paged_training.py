"""Build and check native authenticated T32+16 role training against independent evidence."""
import argparse
import json
from pathlib import Path
from struct import unpack_from

from scripts import build_native_exact_four_street as engine
from scripts.build_role_addressed_page_publish import DEPENDENCIES
from scripts.build_role_root_trusted_snapshot import INCLUDE
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from tests.role_addressed_page_log_native_reference import pinned as packed_cases
from tests.role_checkpoint_continuous_reference import take_world
from tests.role_full52_durable_intermediate_reference import pinned as independent_walks
from tests.role_full52_paged_publication_reference import verify_publication
from tests.role_full52_root_trusted_admission_reference import (
    CERT_BYTES, CERT_DOMAIN, Certificate, authority, authorize_updates, genesis_certificate, group_mark, page,
)
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child
from tests.virtual_role_walk_wire_reference import Reader

TARGET = 'role-full52-paged-training'
MODULE = 'scripts/run_role_full52_paged_training.py'
PROBE = 'tests/native/virtual_role_paged_training_probe.cpp'
OUTPUT_CAP = 180 << 10
FRAME_BYTES = 360
PHYSICAL_FIELDS = (
    'page_reads', 'page_read_bytes', 'page_hits', 'peak_cached_pages', 'page_writes', 'page_write_bytes',
    'deduplicated_pages', 'record_reads', 'record_bytes', 'lookup_queries', 'max_lookup_depth',
    'epochs', 'changes', 'appended_records', 'row_append_bytes', 'max_update_depth', 'peak_merged_leaf',
    'peak_merged_branch', 'page_stream_opens', 'row_stream_opens', 'page_prefix_reads', 'page_suffix_reads',
    'row_prefix_reads', 'row_suffix_reads', 'row_segment_writes', 'frame_read_calls', 'frame_write_calls',
)


def sources():
    pending = [PROBE]
    raw_sources = {}
    while pending:
        name = pending.pop()
        if name in raw_sources:
            continue
        path = ROOT / name
        raw = engine._bounded_read(path, 2 << 20)
        raw_sources[name] = raw
        for include in INCLUDE.findall(raw):
            child = (path.parent / include.decode('ascii')).resolve()
            need(child.is_relative_to(ROOT) and child.is_file(), 'paged trainer exact quoted include boundary')
            pending.append(child.relative_to(ROOT).as_posix())
    for name in (MODULE, *DEPENDENCIES):
        raw_sources[name] = engine._bounded_read(ROOT / name, 2 << 20)
    engine.TARGETS[TARGET] = ('native-' + TARGET, (PROBE, *(name for name in sorted(raw_sources)
        if name != PROBE and name not in DEPENDENCIES)))
    return raw_sources


def source_identity(raw_sources):
    head = git('rev-parse', 'HEAD').decode().strip()
    need(not git('status', '--porcelain', '--untracked-files=all', '--', *raw_sources),
         'paged trainer exact committed source')
    tree = {line.split('\t', 1)[1]: line.split('\t', 1)[0].split()[2]
            for line in git('ls-tree', '-r', head).decode().splitlines()}
    return {'head': head, 'raw_sha256': {name: sha(raw) for name, raw in raw_sources.items()},
            'committed_blobs': {name: tree[name] for name in raw_sources}}


def fresh(path):
    path = path.resolve()
    need(path.parent == ROOT.parent and not path.exists(), 'paged trainer fresh adjacent artifact directory')
    path.mkdir()
    return path


def build(output):
    native = sources()
    identity = source_identity(native)
    output = fresh(output)
    (output / 'source-identity.json').write_bytes(encode(identity))
    result = engine.build(output, target=TARGET)
    need(native == sources() and identity == source_identity(native), 'paged trainer fixed build source')
    return result


def walk_bytes(raw, start):
    reader = Reader(raw, OUTPUT_CAP)
    reader.take(start)
    worlds = b''.join(take_world(reader, epoch) for epoch in range(33, 49))
    return worlds, reader


def verify_worlds(raw, original):
    need(original[:8] == b'OPLR9E16' and raw[:8] == b'OPLRPT01', 'paged trainer exact wire identities')
    baseline_start = 8 + 20 * 8 + 32 + 8 + 13 * 8 + 64
    want, baseline_tail = walk_bytes(original, baseline_start)
    actual, reader = walk_bytes(raw, 8)
    baseline_tail.magic(b'OPLRDR01')
    need(actual == want, 'paged trainer exact independent four-street walk and Stage transcript')
    reader.magic(b'OPLRPS01')
    aggregate = reader.words(8)
    physical = dict(zip(PHYSICAL_FIELDS, reader.words(len(PHYSICAL_FIELDS)), strict=True))
    owner_bytes, history_work, rows, slots, quantized = reader.words(5)
    schedule = original[original.index(b'OPLRSR16', baseline_tail.at):]
    reader.magic(b'OPLRSR16')
    schedule_bytes = (4 * 16 + 2) * 8
    need(reader.take(schedule_bytes) == schedule[8:8+schedule_bytes],
         'paged trainer exact independent seeded ticket schedule')
    reader.magic(b'OPLRPF01')
    _, output_bytes = reader.words(2)
    need(reader.at == output_bytes == len(raw), 'paged trainer exact bounded trace extent')
    return actual, aggregate, physical, owner_bytes, history_work, rows, slots, quantized


def run(executable, output):
    native = sources()
    build_identity = source_identity(native)
    math = closure((MODULE,))
    identity = source_identity(math | native)
    executable = executable.resolve()
    build_raw, build_manifest = authenticate(executable, ROOT, TARGET)
    need(json.loads((executable.parent / 'source-identity.json').read_bytes()) == build_identity,
         'paged trainer exact committed compiler provenance')
    cases, packed_pin, fixture = packed_cases()
    walks, walk_pin = independent_walks()
    output = fresh(output)
    (output / 'source-identity.json').write_bytes(encode(identity))
    (output / 'native-build.json').write_bytes(build_raw)
    result = []
    for index, case in cases.items():
        old = walks[index]
        items = case['parent_items']
        directory = output / f'seed{index}'
        directory.mkdir()
        prior = directory / 'prior'
        prior.mkdir()
        for name in ('generation32.bin', 'pages32.bin', 'rows32.bin'):
            (prior / name).write_bytes(items[name])
        frame = page.Generation.read(items['generation32.bin'], case['trust'], case['identity'], 32,
                                     len(items['rows32.bin']), len(items['pages32.bin']))
        _, authority_mark = authority(fixture, case['identity'])
        certificate, _ = genesis_certificate(fixture, frame, items['pages32.bin'], items['rows32.bin'],
                                             authority_mark, old['before']['manifest32.bin'])
        need(case['seed'] == old['seed'] and old['before']['rows.bin'] == items['rows32.bin'],
             'paged trainer exact independent paired predecessor and seed')
        envelope = frame.raw() + certificate.raw()
        (prior / 'current.root.bin').write_bytes(envelope)

        def observe(label, staged, trust, code, error=b''):
            argv = [str(executable), str(prior), str(staged), case['seed'], frame.mark.hex(), trust.hex()]
            (directory / f'{label}-invocation.json').write_bytes(encode({'argv': argv,
                'head': identity['head'], 'executable_sha256': build_manifest['executable_sha256'],
                'build_manifest_sha256': sha(build_raw), 'envelope_sha256': sha(envelope)}))
            child = directory / label
            status = run_bounded_child(argv, b'', child, stdout_limit=OUTPUT_CAP, stderr_limit=8192, timeout=60)
            raw = (child / 'stdout.bin').read_bytes()
            stderr = (child / 'stderr.bin').read_bytes()
            need((status['status'], status['actual_exit_observed'], status['returncode'], status['failures']) ==
                 ('exited', True, code, []) and stderr.splitlines() == ([error] if error else []),
                 'paged trainer exact observed process exit ' + label + ': ' + repr(stderr))
            need(all((prior / n).read_bytes() == data for n, data in
                (('current.root.bin', envelope), ('generation32.bin', items['generation32.bin']),
                 ('pages32.bin', items['pages32.bin']), ('rows32.bin', items['rows32.bin']))),
                 'paged trainer immutable trusted predecessor')
            return raw

        staged = directory / 'staged'
        raw = observe('trained', staged, certificate.mark, 0)
        worlds, aggregate, physical, owner_bytes, history_work, rows, slots, quantized = verify_worlds(
            raw, old['intermediate_stdout'])
        counts = [len(keys) for _, keys, _, _ in case['groups']]
        record_reads = sum(row['entry_wire'] is not None and
                           unpack_from('<Q', bytes.fromhex(row['entry_wire']), 56)[0] for row in case['plan'])
        need(aggregate == unpack_from('<8Q', items['generation48.bin'], 288) and
             rows == physical['changes'] == physical['lookup_queries'] == sum(counts) and
             physical['record_reads'] == record_reads and physical['epochs'] == 16 and
             physical['peak_cached_pages'] <= 8 and physical['max_lookup_depth'] <= 4 and
             physical['max_update_depth'] <= 4 and 0 < owner_bytes <= 80 << 10 and history_work > 0,
             'paged trainer bounded physical and logical census')
        suffixes = {}
        for family in ('pages', 'rows'):
            prefix, final = items[f'{family}32.bin'], items[f'{family}48.bin']
            extra = (staged / f'{family}.delta').read_bytes()
            need(prefix + extra == final, 'paged trainer exact independent full ' + family + ' log')
            suffixes[family] = {'bytes': len(extra), 'sha256': sha(extra)}
        frame_stream = (staged / 'generations.delta').read_bytes()
        need(len(frame_stream) == 16 * FRAME_BYTES and not tuple(staged.glob('generation*.bin')),
             'paged trainer exact packed private generation stream')
        certificate_stream = (staged / 'certificates.delta').read_bytes()
        need(len(certificate_stream) == 16 * CERT_BYTES, 'paged trainer exact private certificate stream extent')
        parent_frame, parent_certificate = frame, certificate
        trusted = {32: (frame, certificate)}
        generations = {}
        certificates = {}
        for epoch, keys, updates, segment in case['groups']:
            name = f'generation{epoch}.bin'
            offset = (epoch - 33) * FRAME_BYTES
            candidate = frame_stream[offset:offset + FRAME_BYTES]
            need(candidate == items[name], 'paged trainer exact independent generation ' + name)
            generations[str(epoch)] = sha(candidate)
            successor = page.Generation.read(candidate, page.digest(candidate, page.FRAME_DOMAIN),
                case['identity'], epoch, len(items['rows48.bin']), len(items['pages48.bin']))
            live = authorize_updates(fixture, parent_frame, epoch, updates, segment)
            transition = group_mark(epoch, keys, updates, segment)
            expected = Certificate(epoch, 0, len(updates), live, successor.pages, successor.rows,
                successor.root.agg, case['identity'], authority_mark, successor.mark, parent_certificate.mark, transition)
            offset = (epoch - 33) * CERT_BYTES
            issued = certificate_stream[offset:offset + CERT_BYTES]
            need(issued == expected.raw(), 'paged trainer independently reconstructed issued certificate ' + str(epoch))
            certificates[str(epoch)] = expected.mark.hex()
            trusted[epoch] = (successor, expected)
            parent_frame, parent_certificate = successor, expected
        refused = directory / 'refused'
        trust = bytes([certificate.mark[0] ^ 1]) + certificate.mark[1:]
        need(observe('wrong-certificate', refused, trust, 2,
                     b'root-trusted exact externally authenticated certificate') == b'' and not refused.exists(),
             'paged trainer rejects wrong external certificate before any staging')
        publication = verify_publication(executable, directory, case['seed'], trusted, staged)
        result.append({'seed': case['seed'], 'worlds_sha256': sha(worlds), 'native_wire_sha256': sha(raw),
            'rows': rows, 'slots': slots, 'quantized': quantized, 'root_aggregate': aggregate,
            'physical': physical, 'backing_owner_bytes': owner_bytes, 'history_work': history_work,
            'suffixes': suffixes, 'generations': generations, 'negative_process_exits': 1,
            'generation_stream': {'bytes': len(frame_stream), 'sha256': sha(frame_stream)},
            'certificate_stream': {'bytes': len(certificate_stream), 'sha256': sha(certificate_stream)},
            'certificates': certificates, 'publication': publication})
    need(native == sources() and math == closure((MODULE,)) and identity == source_identity(math | native),
         'paged trainer fixed terminal source closure')
    report = {'status': 'verified-native-paged-T32+16-role-training', 'parent_packed_sha256': packed_pin,
              'parent_independent_walk_sha256': walk_pin,
              'actual_process_exits': sum(2+seed['publication']['actual_process_exits'] for seed in result),
              'seeds': result}
    (output / 'result.json').write_bytes(encode(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    modes.add_parser('build').add_argument('output', type=Path)
    check = modes.add_parser('run')
    check.add_argument('executable', type=Path)
    check.add_argument('output', type=Path)
    args = parser.parse_args()
    result = build(args.output) if args.mode == 'build' else run(args.executable, args.output)
    print(sha(encode(result)))


if __name__ == '__main__':
    main()
