"""Authenticate and verify the saved native continuation without a native call."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import sys

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT/'benchmarks/results/role-checkpoint-resume-v1'
PIN = (1537,'c797c9f537cb9dfbf7aa77e14b81e5c862a6c5d2b21bd0b8e69b7ed80d239e2f')
ORIGIN = 'c5896ff46d11748cfe1b2d2884908e43463355f1'
ORIGINAL_REPORT = '7c2dd03e656dcbb355ee1afac1774bd2ac2282fad12b25dafe7aec6b575f71f8'


def replay(packet=PACKET):
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as old

    need = base.need
    digest = lambda raw: sha256(raw).hexdigest()

    def bootstrap():
        original = base.bootstrap()
        name = 'scripts/replay_role_checkpoint_resume.py'
        raw = archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',original[0]+':'+name)), 'role resume committed reader')
        return original,digest(raw)

    before = bootstrap()
    need(not any(n=='tests' or n.startswith(('tests.','pokerlab')) for n in sys.modules), 'role resume fresh replay')

    def load():
        return archive.load(packet,helper,pin=PIN,version='role-checkpoint-resume',
                            labels=('observations','builds','objects'),packager='package_role_checkpoint_resume1.py.txt')

    manifest, loaded, pins = load()
    files, builds = loaded['observations'], loaded['builds']
    objects = helper.GitObjects()
    bodies = {}

    def sources(members, prefix, count):
        identity = helper.decode(members[prefix+'/source-identity.json'])
        hashes = identity['raw_sha256']
        need(identity['head']==ORIGIN and len(hashes)==count and set(hashes)==set(identity['committed_blobs']) and
             set(hashes)=={k[len(prefix+'/source/'):] for k in members if k.startswith(prefix+'/source/')},
             'role resume exact original source inventory')
        captured = {}
        for name, sha in hashes.items():
            raw = members[prefix+'/source/'+helper.safe_name(name)]
            blob = objects.tree(ORIGIN).get(name)
            if blob and blob not in bodies:
                bodies[blob] = objects.body(ORIGIN,name)
            need(blob and digest(raw)==sha and identity['committed_blobs'][name]==blob and
                 (helper.source_bytes_match(raw,bodies[blob],name,blob) or
                  old.HISTORICAL_CHECKOUTS.get(name)==(sha,blob)), 'role resume original committed source and checkout bytes')
            captured[name] = raw
        return identity,captured

    build_name = 'role-checkpoint-resume-build1'
    raw_build = builds[build_name+'/native-exact-build-manifest.json']
    build = helper.decode(raw_build)
    _, build_sources = sources(builds,build_name,45)
    need(build['target']=='role-checkpoint-resume' and
         build['source_sha256']=={n:digest(b) for n,b in build_sources.items()} and
         builds['logs/'+build_name+'.exit'].strip()==b'0', 'role resume authentic original build')
    normal, captured = sources(files,'normal',116)
    optimized, other = sources(files,'optimized',116)
    need(normal['python_optimized']==0 and optimized['python_optimized']==1 and
         captured==other and all(captured[n]==b for n,b in build_sources.items()), 'role resume two modes share exact build')
    expected_report = files['normal/result.json']
    need(files['optimized/result.json']==expected_report and digest(expected_report)==ORIGINAL_REPORT,
         'role resume exact paired original result')
    report = helper.decode(expected_report)
    need(report['source_head']==ORIGIN and report['source_files']==116 and report['native_calls']==25 and
         report['quality_gate'] is None and len(report['cases'])==10 and len(report['refusals'])==15 and
         report['coordinates']==12061, 'role resume complete original matrix counts')
    receipts, _ = helper.process_receipts(files)

    from scripts.run_opponent_action_study import closure

    def current():
        names = closure(('scripts/run_role_checkpoint_resume_matrix.py',))
        need(set(names)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*names),
             'role resume clean complete replay references')
        for name, raw in names.items():
            need(raw.replace(b'\r\n',b'\n')==captured[name].replace(b'\r\n',b'\n'),
                 'role resume current independent math source pin')
        return {n:digest(raw) for n,raw in names.items()}

    current_before = current()
    from scripts.run_role_checkpoint_resume_matrix import cases, extract, forecast, malformed, retained, request, verify
    from tests.role_checkpoint_resume_reference import digest as request_digest
    from tests.role_checkpoint_split_reference import MAX_START
    from scripts import replay_role_seeded_checkpoint as seeded

    (original,p0),(checked,p1),(reference,p2) = retained()
    need(report['forecast']==list(forecast()), 'role resume exact independent resource forecast')
    expected = {}
    rejected, recomputed = [], []

    def saved_case(label, variant, raw, expected_digest, reason=None):
        response = None
        exit_code = 0 if reason is None else 2
        for mode in ('normal','optimized'):
            run_name = 'role-checkpoint-resume-'+mode+'1'
            prefix = mode+'/'+label
            process = prefix+'/'+variant
            need(process not in expected, 'role resume unique original process')
            expected[process] = exit_code
            inv = helper.decode(files[process+'-invocation.json'])
            relative = variant+'-request.bin'
            request_path = PureWindowsPath(inv['cwd']).parent/run_name/label/relative
            native = files[process+'/stdout.bin']
            err = files[process+'/stderr.bin']
            need(inv['argv']==[build['executable'],str(request_path),expected_digest] and inv['source_head']==ORIGIN and
                 inv['executable_sha256']==build['executable_sha256'] and inv['build_manifest_sha256']==digest(raw_build) and
                 inv['request_sha256']==digest(raw) and inv['automatic_retries']==inv['stdin_bytes']==0 and
                 files[prefix+'/'+relative]==raw and files[process+'/request.bin']==b'' and
                 receipts[process]['exit']==exit_code and receipts[process]['stdout_sha256']==digest(native),
                 'role resume exact original process, command and request')
            need((bool(native),bool(err))==(reason is None,reason is not None) and
                 (reason is None or reason.encode() in err) and (response is None or response==native),
                 'role resume exact paired native output or private rejection')
            response = native
        if reason is not None:
            rejected.append({'case':label,'variant':variant,'diagnostic':reason})
        return response

    fixtures = {}
    for label, profile, seed, start in cases():
        parent = original['normal/'+label+'/seeded/stdout.bin']
        validated = checked['normal/'+label+'/validated-image.bin']
        linked = helper.decode(checked['normal/'+label+'/result.json'])
        need(extract(parent)==validated and linked['parent_pin']==list(seeded.PIN) and linked['parent_sha256']==digest(parent),
             'role resume exact prior source and validated image linkage')
        raw = request(profile,seed,start,validated)
        fixtures[label] = raw
        if start>MAX_START:
            saved_case(label,'lifetime-refusal',raw,request_digest(raw),'absolute lifetime or image extent')
            continue
        proof = reference['study/normal-results/'+label+'.json']
        need(proof==reference['study/optimized-results/'+label+'.json'], 'role resume paired uninterrupted reference')
        claim = helper.decode(proof)
        need((claim['case'],claim['profile'],claim['seed'],claim['start_epoch'])==(label,profile,seed.hex(),start),
             'role resume retained reference identity')
        native = saved_case(label,'resumed',raw,request_digest(raw))
        result = verify(native,profile,seed,start,validated,claim['continuation'])
        result.update(case=label,prior_wire_sha256=digest(parent),reference_sha256=digest(proof),output_sha256=digest(native))
        need(all(helper.decode(files[mode+'/'+label+'/result.json'])==result for mode in ('normal','optimized')),
             'role resume exact reproduced native output metrics and archived independent comparison')
        recomputed.append(result)

    label = 'profile-0-ascending'
    for variant, raw, expected_digest, reason in malformed(fixtures[label]):
        saved_case(label,variant,raw,expected_digest,reason)
    need(len(expected)==50 and {n:r['exit'] for n,r in receipts.items()}==expected and
         recomputed==report['cases'] and rejected==report['refusals'] and
         sum(x['coordinates'] for x in recomputed)==report['coordinates'],
         'role resume reproduced complete original case and process inventory')
    for mode in ('normal','optimized'):
        prefix = 'logs/role-checkpoint-resume-'+mode+'1'
        need(files[mode+'/native-build-manifest.json']==raw_build and files[prefix+'.exit'].strip()==b'0' and
             files[prefix+'.stderr']==b'', 'role resume exact original controller completion')
    need(bootstrap()==before and current()==current_before and load()[2]==pins and
         tuple(p for _,p in retained())==(p0,p1,p2), 'role resume final source and evidence stability')
    return {'status':'native-role-checkpoint-resume-saved-replay-passed','source_head':ORIGIN,'source_files':len(captured),
            'coordinates_per_mode':report['coordinates'],'original_native_processes':len(expected),
            'stored_expanded_bytes':manifest['stored_expanded_bytes'],'results':recomputed,
            'native_calls':0,'archived_source_executed':False,'quality_gate':None}


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet',nargs='?',type=Path,default=PACKET)
    print(json.dumps(replay(parser.parse_args().packet),indent=2))
