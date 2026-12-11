"""Reconstruct saved uninterrupted native state and verify exact split parity."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT/'benchmarks/results/role-checkpoint-continuous-v1'
PIN = (1531,'a008a34eaa9351480369b84eb35f4a6005e1a5a43471e1b6656f98e85db17135')
ORIGIN = '07138a9c2150fde77e33992c1ccca14f950e7c25'
REPORT = '933d057b869c3687478e5a10d15d813c1ae7a6f9418d20a2a93247918df489c0'


def replay(packet=PACKET):
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as old

    need = base.need
    digest = lambda raw: sha256(raw).hexdigest()

    def bootstrap():
        checked = base.bootstrap()
        n = 'scripts/replay_role_checkpoint_continuous.py'
        raw = archive.read(ROOT/n)
        need(not base.git('status','--porcelain','--untracked-files=all','--',n) and
             digest(raw) in base.variants(base.git('show',checked[0]+':'+n)), 'uninterrupted role committed reader')
        return checked,digest(raw)

    before = bootstrap()

    def load():
        return archive.load(packet,helper,pin=PIN,version='role-checkpoint-continuous',
                            labels=('observations','builds','objects'),packager='package_role_checkpoint_continuous1.py.txt')

    manifest, members, pins = load()
    files, builds = members['observations'], members['builds']
    objects = helper.GitObjects()
    blobs = {}

    def source(collection,prefix,count):
        identity = helper.decode(collection[prefix+'/source-identity.json'])
        hashes = identity['raw_sha256']
        need(identity['head']==ORIGIN and len(hashes)==count and set(hashes)==set(identity['committed_blobs']) and
             set(hashes)=={n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'uninterrupted role exact original source inventory')
        captured = {}
        for name, sha in hashes.items():
            raw = collection[prefix+'/source/'+helper.safe_name(name)]
            blob = objects.tree(ORIGIN).get(name)
            if blob and blob not in blobs:
                blobs[blob] = objects.body(ORIGIN,name)
            need(blob and digest(raw)==sha and identity['committed_blobs'][name]==blob and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob) or old.HISTORICAL_CHECKOUTS.get(name)==(sha,blob)),
                 'uninterrupted role exact original source and Git object')
            captured[name] = raw
        return captured

    captured = source(files,'normal',121)
    need(source(files,'optimized',121)==captured,'uninterrupted role byte-identical paired source')
    regression = source(files,'regression',116)
    need(all(captured[name]==body for name,body in regression.items()),'uninterrupted role common regression source')
    lifetime = {'normal':'role-checkpoint-continuous-normal1','optimized':'role-checkpoint-continuous-optimized1',
                'regression':'role-checkpoint-resume-continuous-regression1'}
    identities = {}
    for name,count,scope,target in (
        ('role-checkpoint-continuous-build1',47,('normal','optimized'),'role-checkpoint-continuous'),
        ('role-checkpoint-resume-continuous-regression-build1',45,('regression',),'role-checkpoint-resume'),
    ):
        raw = builds[name+'/native-exact-build-manifest.json']
        build = helper.decode(raw)
        checked = source(builds,name,count)
        need(build['target']==target and build['source_sha256']=={n:digest(b) for n,b in checked.items()} and
             builds['logs/'+name+'.exit'].strip()==b'0','uninterrupted role authentic original build and exit')
        for mode in scope:
            need(files[mode+'/native-build-manifest.json']==raw and all(captured[n]==b for n,b in checked.items()) and
                 files['logs/'+lifetime[mode]+'.exit'].strip()==b'0' and
                 files['logs/'+lifetime[mode]+'.stderr']==b'', 'uninterrupted role exact build and controller linkage')
            identities[mode] = (build,digest(raw))
    original = files['normal/result.json']
    report = helper.decode(original)
    need(files['optimized/result.json']==original and digest(original)==REPORT and report['source_head']==ORIGIN and
         report['source_files']==121 and report['coordinates']==16031 and report['native_calls']==17 and
         report['quality_gate'] is None, 'uninterrupted role original result identity')
    receipts, _ = helper.process_receipts(files)

    from scripts.run_opponent_action_study import closure

    def current():
        names = closure(('scripts/run_role_checkpoint_continuous_matrix.py',))
        need(set(names)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*names),
             'uninterrupted role current reference closure')
        for name,body in names.items():
            need(body.replace(b'\r\n',b'\n')==captured[name].replace(b'\r\n',b'\n'),
                 'uninterrupted role independently pinned current reference source')
        return {name:digest(body) for name,body in names.items()}

    reference_before = current()
    from scripts.run_role_checkpoint_continuous_matrix import cases, changed_word, forecast, request, retained, verify
    from tests.role_checkpoint_split_reference import MAX_START

    (first,second), parent_pins = retained()
    expected, results, refusals = {}, [], []

    def read(label, variant, request_bytes, reason=None):
        response = None
        code = 0 if reason is None else 2
        for mode in ('normal','optimized'):
            prefix = mode+'/'+label+'/'+variant
            expected[prefix] = code
            inv = helper.decode(files[prefix+'-invocation.json'])
            build, fingerprint = identities[mode]
            request_path = PureWindowsPath(inv['cwd']).parent/lifetime[mode]/label/(variant+'-request.bin')
            wire = files[prefix+'/stdout.bin']
            err = files[prefix+'/stderr.bin']
            need(inv['argv']==[build['executable'],str(request_path)] and inv['source_head']==ORIGIN and
                 inv['executable_sha256']==build['executable_sha256'] and inv['build_manifest_sha256']==fingerprint and
                 inv['stdin_bytes']==inv['automatic_retries']==0 and receipts[prefix]['exit']==code and
                 inv['request_sha256']==digest(request_bytes) and files[prefix+'-request.bin']==request_bytes and
                 files[prefix+'/request.bin']==b'' and (bool(wire),bool(err))==(code==0,code==2) and
                 (reason is None or reason.encode() in err) and (response is None or response==wire),
                 'uninterrupted role exact original paired invocation, request, output and exit')
            response = wire
        if reason is not None:
            refusals.append({'case':label,'variant':variant,'diagnostic':reason})
        return response

    for label,profile,seed,start in cases():
        raw = request(profile,seed,start)
        domain = 'continuous role lifetime, profile or absolute start'
        if start>MAX_START:
            read(label,'lifetime-refusal',raw,domain)
            continue
        prior = first['normal/'+label+'/seeded/stdout.bin']
        later = second['normal/'+label+'/resumed/stdout.bin']
        wire = read(label,'continuous',raw)
        data = verify(wire,profile,seed,start,prior,later)
        data.update(case=label,output_sha256=digest(wire),first_sha256=digest(prior),second_sha256=digest(later))
        need(all(helper.decode(files[mode+'/'+label+'/result.json'])==data for mode in ('normal','optimized')),
             'uninterrupted role independently reproduced every metric')
        results.append(data)
        if label=='profile-0-ascending':
            for count in (2,3,5):
                read(label,'invalid-lifetime-'+str(count),changed_word(raw,24,count),domain)
            read(label,'invalid-profile',changed_word(raw,16,2),domain)
            read(label,'trailing',raw+b'\0','role input trailing bytes')
    prior_report = helper.decode(second['normal/result.json'])
    new_report = helper.decode(files['regression/result.json'])
    need(new_report['source_head']==ORIGIN and
         all(prior_report[k]==new_report[k] for k in prior_report if k not in ('source_head','source_files')),
         'uninterrupted role unchanged scientific results on rebuilt continuation')
    binary = {k[len('regression/'):] for k in files if k.startswith('regression/') and k.endswith('.bin')}
    need(len(binary)==100 and binary=={k[len('normal/'):] for k in second if k.startswith('normal/') and k.endswith('.bin')}
         and all(files['regression/'+k]==second['normal/'+k] for k in binary),
         'uninterrupted role full exact rebuilt continuation binaries')
    for item in (*new_report['cases'],*new_report['refusals']):
        label = item['case']
        variant = item.get('variant','resumed')
        process = 'regression/'+label+'/'+variant
        expected[process] = 2 if 'diagnostic' in item else 0
        new_inv = helper.decode(files[process+'-invocation.json'])
        old_inv = helper.decode(second['normal/'+label+'/'+variant+'-invocation.json'])
        build,fingerprint = identities['regression']
        path = PureWindowsPath(new_inv['cwd']).parent/lifetime['regression']/label/(variant+'-request.bin')
        need(new_inv['argv']==[build['executable'],str(path),old_inv['argv'][2]] and
             new_inv['source_head']==ORIGIN and new_inv['executable_sha256']==build['executable_sha256'] and
             new_inv['build_manifest_sha256']==fingerprint and new_inv['request_sha256']==old_inv['request_sha256'] and
             new_inv['automatic_retries']==new_inv['stdin_bytes']==0, 'uninterrupted role exact fresh regression process scope')
    need(len(expected)==59 and {n:r['exit'] for n,r in receipts.items()}==expected and
         report['forecast']==list(forecast()) and report['cases']==results and report['refusals']==refusals and
         sum(r['coordinates'] for r in results)==report['coordinates'], 'uninterrupted role complete original result and receipts')
    need(bootstrap()==before and current()==reference_before and load()[2]==pins and retained()[1]==parent_pins,
         'uninterrupted role final source and evidence identity')
    return {'status':'native-role-continuous-four-epochs-saved-replay-passed','source_head':ORIGIN,'source_files':121,
            'coordinates_per_mode':report['coordinates'],'original_native_processes':59,
            'stored_expanded_bytes':manifest['stored_expanded_bytes'],'results':results,'native_calls':0,
            'archived_source_executed':False,'quality_gate':None}


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet',nargs='?',type=Path,default=PACKET)
    print(json.dumps(replay(parser.parse_args().packet),indent=2))
