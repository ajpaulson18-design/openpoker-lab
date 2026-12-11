"""Verify atomic publication of actual native Stage outputs using independent trust."""
from scripts.run_opponent_action_study import need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from tests.role_full52_root_trusted_admission_reference import CERT_BYTES, CERT_DOMAIN, page
from tests.virtual_frozen_run_control import run_bounded_child


def verify_publication(executable, directory, seed, trusted, staged):
    """trusted maps epochs to the independently verified generation and certificate."""
    output = directory / 'publication'
    output.mkdir()
    prior = directory / 'prior'
    initial = {
        'current.root.bin': (prior / 'current.root.bin').read_bytes(),
        'pages.bin': (prior / 'pages32.bin').read_bytes(),
        'rows.bin': (prior / 'rows32.bin').read_bytes(),
    }
    published = {32: initial}
    candidates = {}
    raw_logs = {name: (staged / f'{name}.delta').read_bytes() for name in ('pages', 'rows')}
    issued_frames = (staged / 'generations.delta').read_bytes()
    issued_certificates = (staged / 'certificates.delta').read_bytes()
    for epoch in range(33, 49):
        previous, _ = trusted[epoch-1]
        generation, _ = trusted[epoch]
        candidate = output / f'candidate{epoch}'
        candidate.mkdir()
        start = (epoch-33)*page.FRAME_BYTES
        certificate_start = (epoch-33)*CERT_BYTES
        envelope = (issued_frames[start:start+page.FRAME_BYTES] +
                    issued_certificates[certificate_start:certificate_start+CERT_BYTES])
        (candidate / 'envelope.bin').write_bytes(envelope)
        files = {'current.root.bin': envelope}
        for name, stream in raw_logs.items():
            begin = getattr(previous, name) - getattr(trusted[32][0], name)
            end = getattr(generation, name) - getattr(trusted[32][0], name)
            (candidate / f'{name}.delta').write_bytes(stream[begin:end])
            filename = f'{name}.bin'
            files[filename] = initial[filename] + stream[:end]
        candidates[epoch] = candidate
        published[epoch] = files

    def make_state(name):
        state = output / name
        state.mkdir()
        for path, raw in initial.items():
            (state / path).write_bytes(raw)
        return state

    def verify_files(state, expected):
        need(not (state / 'current.root.next').exists() and
             all((state / path).read_bytes() == raw for path, raw in expected.items()),
             'certified publication exact authoritative envelope and physical files')

    calls = 0

    def observe(label, state, epoch, *, candidate=None, failpoint=0, error=b'', override=None):
        nonlocal calls
        old_generation, old_cert = trusted[epoch]
        mode = 'recover' if candidate is None else 'publish'
        argv = [str(executable), mode, str(state), seed, str(epoch), old_generation.mark.hex(),
                old_cert.mark.hex(), old_cert.authority.hex()]
        if candidate is not None:
            generation, cert = trusted[epoch+1]
            expected = [generation.mark.hex(), cert.mark.hex(), cert.authority.hex(), cert.transition.hex()]
            if override is not None:
                index, mark = override
                expected[index] = mark.hex()
            argv.extend([str(candidate), *expected, str(failpoint)])
        (output / f'{label}-invocation.json').write_bytes(encode(argv))
        child = output / label
        result = run_bounded_child(argv, b'', child, stdout_limit=8192, stderr_limit=8192, timeout=60)
        raw = (child / 'stdout.bin').read_bytes()
        stderr = (child / 'stderr.bin').read_bytes()
        code = 90+failpoint if failpoint else 2 if error else 0
        need((result['status'], result['actual_exit_observed'], result['returncode'], result['failures']) ==
             ('exited', True, code, []) and stderr.splitlines() == ([error] if error else []),
             'certified publication exact observed process exit ' + label + ' ' + repr(stderr))
        calls += 1
        if code:
            need(not raw, 'certified publication no success receipt on rejection or interrupted process')
            return ()
        receipt = tuple(int(number) for number in raw.split())
        need(len(receipt) == 17 and receipt[0] == epoch and receipt[1] == epoch+(candidate is not None) and
             receipt[-1] == 1, 'certified publication exact publisher and read-only reopen receipt')
        return receipt

    state = make_state('current')
    receipts = {}
    for epoch, candidate in candidates.items():
        receipt = observe(f'publish{epoch}', state, epoch-1, candidate=candidate)
        generation, cert = trusted[epoch]
        need(receipt[2:5] == (0, 0, 0) and receipt[5:7] ==
             (generation.rows-generation.prior_rows, generation.pages-generation.prior_pages) and
             receipt[8] == receipt[14] == cert.new_live and receipt[10:14] == (1, 1, 1, 1),
             'certified publication exact new-row quantization, appended bytes and atomic replacement at ' + str(epoch))
        verify_files(state, published[epoch])
        receipts[str(epoch)] = receipt

    recovery = []
    for point in range(1, 9):
        state = make_state(f'crash{point}')
        observe(f'failpoint{point}', state, 32, candidate=candidates[33], failpoint=point)
        visible = 32 if point <= 6 else 33
        future = published[33]
        nrows = len(future['rows.bin'])-len(initial['rows.bin'])
        npages = len(future['pages.bin'])-len(initial['pages.bin'])
        tails = (0 if point < 2 else nrows//2 if point == 2 else nrows,
                 0 if point < 4 else npages//2 if point == 4 else npages)
        interrupted = output / f'interrupted{point}'
        interrupted.mkdir()
        pointer = (state / 'current.root.bin').read_bytes()
        (interrupted / 'current.root.bin').write_bytes(pointer)
        pending_file = state / 'current.root.next'
        pending = pending_file.read_bytes() if pending_file.exists() else None
        if pending is not None:
            (interrupted / 'current.root.next').write_bytes(pending)
        need(pointer == published[visible]['current.root.bin'] and
             pending == (future['current.root.bin'] if point == 6 else None),
             'certified publication exact old or new envelope and interrupted append bytes')
        for name, tail in zip(('rows.bin', 'pages.bin'), tails, strict=True):
            raw = (state / name).read_bytes()
            need(raw == future[name][:len(initial[name])+tail], 'certified publication exact interrupted log bytes')
            (interrupted / (name + '.tail')).write_bytes(raw[len(initial[name]):])
        if visible == 33:
            observe(f'stale-recover{point}', state, 32,
                    error=b'addressed page exact externally authenticated generation')
            verify_files(state, published[33])
        receipt = observe(f'recover{point}', state, visible)
        need(receipt[2:5] == ((*tails, int(point == 6)) if visible == 32 else (0, 0, 0)),
             'certified publication exact interrupted tail recovery')
        verify_files(state, published[visible])
        recovery.append({'point': point, 'visible_epoch': visible, 'receipt': receipt})

    state = make_state('refused')
    zero = bytes(32)
    observe('wrong-certificate', state, 32, candidate=candidates[33], override=(1, zero),
            error=b'root-trusted exact externally authenticated certificate')
    verify_files(state, initial)
    observe('wrong-stage', state, 32, candidate=candidates[33], override=(3, zero),
            error=b'root-trusted exact authorized predecessor and stage transition binding')
    verify_files(state, initial)
    original = candidates[33]

    def copy_candidate(name):
        forged = output / name
        forged.mkdir()
        for path in original.iterdir():
            (forged / path.name).write_bytes(path.read_bytes())
        return forged

    forged = copy_candidate('forged-predecessor')
    envelope = bytearray((forged / 'envelope.bin').read_bytes())
    at = page.FRAME_BYTES + 288
    envelope[at] ^= 1
    (forged / 'envelope.bin').write_bytes(envelope)
    forged_mark = page.digest(envelope[page.FRAME_BYTES:], CERT_DOMAIN)
    observe('wrong-predecessor', state, 32, candidate=forged, override=(1, forged_mark),
            error=b'root-trusted publisher exact continuing authority, predecessor and external Stage transition')
    verify_files(state, initial)
    forged = copy_candidate('forged-rows')
    rows = bytearray((forged / 'rows.delta').read_bytes())
    rows[-1] ^= 1
    (forged / 'rows.delta').write_bytes(rows)
    observe('wrong-row-delta', state, 32, candidate=forged,
            error=b'addressed publisher exact predecessor and candidate delta digests')
    verify_files(state, initial)

    return {'actual_process_exits': calls, 'successful_publications': receipts, 'crash_recovery': recovery,
            'negative_process_exits': 4 + sum(item['visible_epoch'] == 33 for item in recovery),
            'terminal_envelope_sha256': sha(published[48]['current.root.bin'])}
