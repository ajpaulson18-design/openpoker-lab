"""Measure sampled T56 Stage rows with exact frozen-parent parity."""
import argparse
from pathlib import Path
import sys

from scripts import build_role_proof11_t56_stage_profile as builder
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from scripts.run_role_proof11_t56_stage_study import parent
from tests.role_proof11_sampled_reference import SEEDS
from tests.role_proof11_t56_stage_profile_reference import (
    MODES, PAIRS, STDERR_CAP, WARMUPS, census, controls, order, parse, reservation, summarize,
)
from tests.role_proof11_t56_wire_reference import forecast, request
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

def configuration(mode):
    return ('timed' if mode == 'direct' else 'profile', '--profile-stage' if mode == 'walk' else '--timed')

def run(timed, profile, output):
    executables = {'timed': Path(timed).resolve(), 'profile': Path(profile).resolve()}
    output = Path(output).resolve()
    need(Path.cwd().resolve() == ROOT and output.parent == ROOT.parent.resolve() and not output.exists(),
         'T56 diagnostic new sibling evidence')
    builder.register()
    names = closure(('scripts/run_role_proof11_t56_stage_profile.py',))
    names.update({n: (ROOT/n).read_bytes() for n in (*builder.sources('timed'), *builder.DEPENDENCIES)})
    need(not git('status', '--porcelain', '--untracked-files=all', '--', *names), 'T56 diagnostic complete committed source')
    head = git('rev-parse', 'HEAD').decode().strip()
    tree = {s.split('\t', 1)[1]: s.split('\t', 1)[0].split()[2] for s in git('ls-tree', '-r', head).decode().splitlines()}
    builds = {m: authenticate(p, ROOT, builder.TARGETS[m]) for m,p in executables.items()}
    data, pins, _ = parent()
    expected = [census(raw, rows) for raw, _, _, rows in data]
    observer = reservation()
    model = forecast()
    refused = controls()
    output.mkdir()
    for name, raw in names.items():
        path = output/'source'/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head': head, 'python_optimized': sys.flags.optimize,
        'python_version': sys.version, 'raw_sha256': {n: sha(raw) for n,raw in names.items()},
        'committed_blobs': {n: tree[n] for n in names}}))
    for label, (raw, _) in builds.items():
        (output/(label+'-native-build.json')).write_bytes(raw)

    records = []
    for index, (raw, backing, spool, _) in enumerate(data):
        query = request(SEEDS[index])
        query_path = output/f'seed{index}-request.bin'
        query_path.write_bytes(query)
        for rep in range(PAIRS+WARMUPS):
            modes = order(index, rep)
            row = {'seed_index': index, 'rep': rep, 'warmup': rep < WARMUPS, 'order': list(modes)}
            for mode in modes:
                label = f's{index}-r{rep:02d}-{mode}'
                variant, flag = configuration(mode)
                scratch = output/(label+'-storage')
                argv = [str(executables[variant]), flag, str(query_path), str(scratch)]
                manifest, metadata = builds[variant]
                (output/(label+'-invocation.json')).write_bytes(encode({'argv': argv, 'cwd': str(ROOT), 'source_head': head,
                    'build_manifest_sha256': sha(manifest), 'executable_sha256': metadata['executable_sha256'],
                    'stdin_bytes': 0, 'automatic_retries': 0, 'request_sha256': sha(query), 'mode': mode, 'variant': variant}))
                child = output/label
                result = run_bounded_child(argv, b'', child, stdout_limit=model['output_disk_bytes'],
                                           stderr_limit=STDERR_CAP, timeout=120)
                need((result['status'], result['actual_exit_observed'], result['returncode'], result['failures'])
                     == ('exited', True, 0, []), 'T56 diagnostic actual native exit '+label)
                need((child/'stdout.bin').read_bytes() == raw and
                     {p.name: p.read_bytes() for p in scratch.iterdir()} == {'rows.bin': backing, 'wire.bin': spool},
                     'T56 diagnostic exact byte parity '+label)
                row[mode] = parse((child/'stderr.bin').read_bytes(), mode, expected[index])
            records.append(row)
            (output/f's{index}-r{rep:02d}.json').write_bytes(encode(row))
            print(f'seed{index} repetition {rep}', flush=True)
    need(parent()[1] == pins and all(authenticate(p, ROOT, builder.TARGETS[m]) == builds[m] for m,p in executables.items())
         and git('rev-parse', 'HEAD').decode().strip() == head and all((ROOT/n).read_bytes() == raw for n,raw in names.items()),
         'T56 immutable diagnostic source, parent and exact builds')
    report = {'status': 'verified-proof11-t56-stage-diagnostic-study', 'source_head': head,
              'source_files': len(names), 'native_calls': len(records)*len(MODES), 'numerical_parity': True,
              'observer_reservation': observer, 'malformed_frame_controls': refused,
              'result': summarize(records, expected), 'full_nlhe_quality_claim': False}
    (output/'result.json').write_bytes(encode(report))

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('timed', type=Path)
    parser.add_argument('profile', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    run(args.timed, args.profile, args.output)
