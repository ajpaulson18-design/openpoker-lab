"""Compare complete native no-export continuations with fixed paired inputs."""
import argparse
import json
from pathlib import Path
from statistics import median
import time

from scripts import build_role_full52_durable_sequential as sequential
from scripts import run_role_full52_paged_training as paged
from scripts.run_opponent_action_study import ROOT, git, need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from tests.role_full52_durable_sequential_reference import pinned, verify
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

PAIRS = 8


def matching_builds(paged_exe, legacy_exe):
    paged.sources()
    sequential.register()
    head = git('rev-parse', 'HEAD').decode().strip()
    builds = {}
    for name, executable, target in (('paged', paged_exe, paged.TARGET),
                                     ('sequential', legacy_exe, sequential.TARGET)):
        raw, manifest = authenticate(executable, ROOT, target)
        identity = json.loads((executable.parent / 'source-identity.json').read_bytes())
        need(identity['head'] == head, 'paired training exact same committed build head')
        builds[name] = (raw, manifest)
    first, second = (record[1] for record in builds.values())
    need(first['compiler_sha256'] == second['compiler_sha256'] and
         first['dependency_archive_sha256'] == second['dependency_archive_sha256'] and
         first['flags'][:-1] == second['flags'][:-1] and
         not any('sanitize' in flag for flag in first['flags'] + second['flags']),
         'paired training exact equal compiler, optimization, warning and arithmetic flags')
    return head, builds


def run(paged_exe, legacy_exe, proof_dir, output):
    paged_exe, legacy_exe, proof_dir = (path.resolve() for path in (paged_exe, legacy_exe, proof_dir))
    head, builds = matching_builds(paged_exe, legacy_exe)
    proof_raw = (proof_dir / 'result.json').read_bytes()
    proof = json.loads(proof_raw)
    need(proof['status'] == 'verified-native-paged-T32+16-role-training' and
         (proof_dir / 'native-build.json').read_bytes() == builds['paged'][0],
         'paired training exact verified paged continuation source')
    cases, parent = pinned()
    need(parent == proof['parent_independent_walk_sha256'] and set(cases) == set(range(3)),
         'paired training common independently verified literal parent')
    output = paged.fresh(output)
    (output / 'paged-build.json').write_bytes(builds['paged'][0])
    (output / 'sequential-build.json').write_bytes(builds['sequential'][0])
    (output / 'paged-proof.json').write_bytes(proof_raw)
    (output / 'benchmark-source.py.txt').write_bytes(Path(__file__).read_bytes())
    results = []
    for index, case in cases.items():
        want = proof['seeds'][index]
        need(case['seed'] == want['seed'], 'paired training common physical seed')
        archived = proof_dir / f'seed{index}'
        original_args = json.loads((archived / 'trained-invocation.json').read_bytes())['argv']
        predecessor = {path.name: path.read_bytes() for path in (archived / 'prior').iterdir()}
        expected = case['sequential_after']

        def attempt(pair, method):
            directory = output / f'seed{index}-pair{pair:02d}-{method}'
            directory.mkdir()
            state = directory / 'prior'
            state.mkdir()
            if method == 'paged':
                argv = [str(paged_exe), str(state), str(directory / 'staged'), *original_args[3:]]
                files = predecessor
            else:
                request = directory / 'request.bin'
                request.write_bytes(case['sequential_request'])
                argv = [str(legacy_exe), str(request), str(state)]
                files = case['before']
            for name, contents in files.items():
                (state / name).write_bytes(contents)
            (directory / 'args.json').write_bytes(encode(argv))
            observation = run_bounded_child(argv, b'', directory / 'process', stdout_limit=paged.OUTPUT_CAP,
                                            stderr_limit=8192, timeout=60)
            raw = (directory / 'process/stdout.bin').read_bytes()
            err = (directory / 'process/stderr.bin').read_bytes()
            need(observation['status'] == 'exited' and observation['actual_exit_observed'] and
                 observation['returncode'] == 0 and not observation['failures'] and not err,
                 'paired training exact observed success ' + repr(err))
            if method == 'paged':
                need(sha(raw) == want['native_wire_sha256'] and
                     all((state / n).read_bytes() == data for n, data in predecessor.items()),
                     'paired training exact paged wire and immutable predecessor')
                staged = directory / 'staged'
                for family, receipt in want['suffixes'].items():
                    path = staged / f'{family}.delta'
                    need(path.stat().st_size == receipt['bytes'] and sha(path.read_bytes()) == receipt['sha256'],
                         'paired training exact paged backing suffix')
                for name, receipt_key in (('generations', 'generation_stream'), ('certificates', 'certificate_stream')):
                    stream = (staged / f'{name}.delta').read_bytes()
                    receipt = want[receipt_key]
                    need(len(stream) == receipt['bytes'] and sha(stream) == receipt['sha256'],
                         'paired training exact paged ' + name + ' stream')
            else:
                after = {name: (state / name).read_bytes() for name in expected}
                verify(case, raw, err, case['before'], after, observation['returncode'])
            return observation['duration_seconds']

        pairs = []
        for pair in range(PAIRS + 1):
            order = ('paged', 'sequential')
            if (index + pair) % 2:
                order = order[::-1]
            seconds = {method: attempt(pair, method) for method in order}
            pairs.append({'order': order, 'seconds': seconds, 'ratio': seconds['paged']/seconds['sequential']})
        measured = pairs[1:]
        results.append({'seed': case['seed'], 'warmup': pairs[0], 'measured': measured,
                        'median_paged_seconds': median(x['seconds']['paged'] for x in measured),
                        'median_sequential_seconds': median(x['seconds']['sequential'] for x in measured),
                        'median_paired_ratio': median(x['ratio'] for x in measured)})
    need(git('rev-parse', 'HEAD').decode().strip() == head, 'paired training unchanged measured build head')
    report = {'status': 'measured-native-paged-vs-sequential-training',
              'head': head, 'validation_sha256': sha(proof_raw), 'clock': time.get_clock_info('perf_counter').implementation,
              'logical_scope': 'T32+16 on three identical independently verified schedules; no terminal export or publication',
              'timed_scope': 'bounded child open through streamed exit; input materialization and verification outside timing',
              'actual_process_exits': 2 * (PAIRS + 1) * len(results), 'pairs_per_seed_excluding_warmup': PAIRS,
              'seeds': results}
    (output / 'result.json').write_bytes(encode(report))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('paged_executable', 'sequential_executable', 'validated_paged_run', 'output'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(encode(run(args.paged_executable, args.sequential_executable,
                     args.validated_paged_run, args.output)).decode(), end='')
