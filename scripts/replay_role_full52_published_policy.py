"""Reconstruct the named T48 policies from certified roots and replay their legal response bounds."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

from scripts import joint_evidence_archive as archive
from scripts import replay_joint_two_epoch_packet as archive_reader
from scripts import replay_role_full52_coupled_response_study as prior_quality
from scripts.run_opponent_action_study import need
from scripts.run_role_checkpoint_resume_matrix import encode, sha
from tests.role_addressed_page_log_native_reference import pinned as packed_cases
from tests.role_full52_coupled_response_reference import PublicTree, TARGET, load_rows, policy_image, response_bound
from tests.role_full52_durable_intermediate_reference import pinned as terminal_cases
from tests.role_full52_root_trusted_admission_reference import (
    CERT_BYTES, admit, authority, group_mark, independent_full_audit, page,
)


VALIDATION_SHA256 = 'f03d76fece5874a3d9657b0b8af9afef47a30f4ffef1910bcc67111161483304'


def bounded(path, limit):
    with path.open('rb') as source:
        raw = source.read(limit+1)
    need(len(raw) <= limit, 'published policy bounded input ' + path.name)
    return raw


def replay(directory):
    proof_raw = bounded(directory / 'result.json', 128 << 10)
    need(sha(proof_raw) == VALIDATION_SHA256, 'published policy exact independently verified certificate receipt')
    proof = json.loads(proof_raw)
    cases, packed_pin, fixture = packed_cases()
    terminals, terminal_pin = terminal_cases()
    need(packed_pin == proof['parent_packed_sha256'] and terminal_pin == proof['parent_independent_walk_sha256'],
         'published policy exact independent historical parents')
    _, quality_packet, _ = archive.load(prior_quality.PACKET, archive_reader, pin=prior_quality.PIN,
        version=prior_quality.VERSION, labels=('observations', 'builds', 'objects'),
        packager='package_role_full52_coupled_response_study1.py.txt')
    prior = quality_packet['observations']['normal/result.json']
    need(prior == quality_packet['observations']['optimized/result.json'] and sha(prior) == prior_quality.REPORT,
         'published policy exact archived response certificates')
    prior_profiles = {(row['seed_index'], row['policy_kind']): row for row in json.loads(prior)['profiles']}
    tree = PublicTree()
    need(tree.paths == fixture.paths and all(fixture.children[i, a] == child
         for i, edges in enumerate(tree.children) for a, child in enumerate(edges)),
         'published policy exact common betting history for quality evaluation')
    witnesses = [tree.response(seat) for seat in (0, 1)]
    results = []
    for index, case in cases.items():
        state = directory / f'seed{index}/publication/current'
        saved = proof['seeds'][index]
        expected = terminals[index]
        need(saved['seed'] == case['seed'] == expected['seed'], 'published policy exact common seed')
        envelope = bounded(state / 'current.root.bin', page.FRAME_BYTES+CERT_BYTES)
        need(sha(envelope) == saved['publication']['terminal_envelope_sha256'],
             'published policy exact certified committed envelope')
        pages = bounded(state / 'pages.bin', page.PAGE_LOG_CAP)
        rows = bounded(state / 'rows.bin', page.ROW_LOG_CAP)
        _, authority_mark = authority(fixture, case['identity'])
        archived_frame = case['parent_items']['generation48.bin']
        epoch, keys, changes, segment = case['groups'][-1]
        generation, _, _, _ = admit(fixture, pages, rows, envelope[:page.FRAME_BYTES],
            page.digest(archived_frame, page.FRAME_DOMAIN), envelope[page.FRAME_BYTES:],
            bytes.fromhex(saved['certificates']['48']), authority_mark, case['identity'], epoch,
            bytes.fromhex(saved['certificates']['47']), group_mark(epoch, keys, changes, segment))
        need((epoch, generation.pages, generation.rows) == (48, len(pages), len(rows)),
             'published policy exact terminal extents')
        _, policy_rows, height, pages_read = independent_full_audit(fixture, generation, pages, rows)
        need(policy_rows == load_rows(expected, fixture), 'published policy exact archived terminal numerical rows')
        policy = policy_image(policy_rows)
        need(sha(policy) == expected['proof']['retained_policy_sha256'],
             'published policy exact independently reconstructed terminal policy bytes')
        kinds = {}
        for kind in ('current', 'average'):
            responses = [response_bound(tree, witness, policy_rows, seat, kind)
                         for seat, witness in enumerate(witnesses)]
            lower = max(Fraction(0), sum(Fraction(item['response_lower_bound']) for item in responses)/2)
            previous = prior_profiles[index, kind]
            need((responses, str(lower), sha(policy)) ==
                 (previous['responses'], previous['exploitability_lower_bound'], previous['policy_sha256']),
                 'published policy exact match to original legal responses and lower bound')
            kinds[kind] = {'lower_bound_bb': str(lower), 'lower_bound_decimal_bb': float(lower),
                           'target_bb': str(TARGET), 'proven_target_miss': lower > TARGET, 'responses': responses}
        results.append({'seed': case['seed'], 'policy_sha256': sha(policy), 'pages_read': pages_read,
                        'tree_height': height, 'live_policy_rows': len(policy_rows), 'kinds': kinds})
    return {'status': 'published-root-exact-policy-and-legal-response-lower-bounds', 'epoch': 48,
            'publication_validation_sha256': VALIDATION_SHA256, 'terminal_parent_sha256': terminal_pin,
            'archived_quality_sha256': prior_quality.REPORT,
            'full52_joint_worlds_enumerated': 0, 'current_and_average_policies_reconstructed': True,
            'exact_exploitability': False, 'seeds': results}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('verified_publication_output', type=Path)
    args = parser.parse_args()
    print(encode(replay(args.verified_publication_output)).decode(), end='')
