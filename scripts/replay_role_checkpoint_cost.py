"""Verify original timing evidence without measuring or executing native code."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT/'benchmarks/results/role-checkpoint-cost-v1'
PIN = (1486,'b18d7ab2aaddb5c107393001c95ac3a308a041710a0d35c31958e6509f2a49d4')
STUDY = '497b689e0d5d7f29b4b9bad9f4b4d85da222734c'
NATIVE = '07138a9c2150fde77e33992c1ccca14f950e7c25'
RUN = 'role-checkpoint-cost-paired1'


def replay(packet=PACKET):
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as old

    need = base.need
    digest = lambda b: sha256(b).hexdigest()

    def bootstrap():
        prior = base.bootstrap()
        name = 'scripts/replay_role_checkpoint_cost.py'
        raw = archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'checkpoint cost committed replay')
        return prior,digest(raw)

    before = bootstrap()

    def load():
        return archive.load(packet,helper,pin=PIN,version='role-checkpoint-cost',
                            labels=('observations','builds','objects'),packager='package_role_checkpoint_cost1.py.txt')

    manifest, members, pins = load()
    files, builds = members['observations'], members['builds']
    obj = helper.GitObjects()
    blob_bytes = {}

    def source(collection,prefix,head,hashes,committed):
        need(set(hashes)==set(committed)=={n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'checkpoint cost complete captured source')
        captured = {}
        for name,sha in hashes.items():
            body = collection[prefix+'/source/'+helper.safe_name(name)]
            blob = obj.tree(head).get(name)
            if blob and blob not in blob_bytes:
                blob_bytes[blob] = obj.body(head,name)
            need(blob and committed[name]==blob and digest(body)==sha and
                 (helper.source_bytes_match(body,blob_bytes[blob],name,blob) or old.HISTORICAL_CHECKOUTS.get(name)==(sha,blob)),
                 'checkpoint cost Git source and exact captured bytes')
            captured[name] = body
        return captured

    meta = helper.decode(files['paired/preflight.json'])
    need(meta['head']==STUDY and meta['build_head']==NATIVE and meta['host_load_controlled'] is False and
         meta['automatic_retries']==0, 'checkpoint cost original frozen measurement scope')
    captured = source(files,'paired',STUDY,meta['source_sha256'],meta['committed_blobs'])
    build_info = {}
    for target,name in (
        ('role-checkpoint-continuous','role-checkpoint-continuous-build1'),
        ('role-seeded-checkpoint','role-checkpoint-continuous-first-segment-build1'),
        ('role-checkpoint-resume','role-checkpoint-resume-continuous-regression-build1'),
    ):
        identity = helper.decode(builds[name+'/source-identity.json'])
        command = builds[name+'/native-exact-build-manifest.json']
        build = helper.decode(command)
        closure = source(builds,name,NATIVE,identity['raw_sha256'],identity['committed_blobs'])
        need(identity['head']==NATIVE and build['target']==target and identity['raw_sha256']==build['source_sha256'] and
             all(captured[n]==raw for n,raw in closure.items()) and builds['logs/'+name+'.exit'].strip()==b'0' and
             files['paired/'+target+'-build-manifest.json']==command, 'checkpoint cost exact same-source native build linkage')
        build_info[target] = build
    raw = files['paired/result.json']
    original = helper.decode(raw)
    claim, end = (helper.decode(files['paired/'+n+'.json']) for n in ('claim','terminal'))
    need(claim['head']==STUDY and end=={'status':'complete','receipt':{'native_calls':48,'output_sha256':digest(raw)}} and
         original['head']==STUDY and original['build_head']==NATIVE and original['quality_gate'] is None and
         original['native_calls']==48 and original['pair_count']==16 and
         files['logs/'+RUN+'.exit'].strip()==b'0' and files['logs/'+RUN+'.stderr']==b'',
         'checkpoint cost authentic original controller and all 48 solves')
    processes, _ = helper.process_receipts(files)

    from scripts.run_opponent_action_study import closure

    def current():
        names = closure(('scripts/measure_role_checkpoint_paths.py',))
        need(set(names)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*names),
             'checkpoint cost current complete replay sources')
        for name,body in names.items():
            need(body.replace(b'\r\n',b'\n')==captured[name].replace(b'\r\n',b'\n'),'checkpoint cost current source pin')
        return {name:digest(body) for name,body in names.items()}

    current_before = current()
    from scripts.measure_role_checkpoint_paths import (LABELS, PAIRS_PER_CASE, PATHS, TARGETS, cases, continuous_request,
        digest as checkpoint_digest, extract, first_request, load as references, resume_request, summarize)

    (continuous,first,resumed), parent_pins = references()
    need(meta['fixtures']==list(LABELS) and meta['phase_order']==list(PATHS) and meta['pairs_per_case']==PAIRS_PER_CASE,
         'checkpoint cost preregistered fixture and order bind')
    fixtures = {label:(profile,seed,start) for label,profile,seed,start in cases() if label in LABELS}
    seen, pairs = {}, []
    for label in LABELS:
        profile,seed,start = fixtures[label]
        truth = (continuous['normal/'+label+'/continuous/stdout.bin'],first['normal/'+label+'/seeded/stdout.bin'],
                 resumed['normal/'+label+'/resumed/stdout.bin'])
        request = resume_request(profile,seed,start,extract(truth[1]))
        args = [
            ('continuous',TARGETS[0],continuous_request(profile,seed,start),truth[0],[]),
            ('first',TARGETS[1],first_request(profile,seed,start),truth[1],[]),
            ('resumed',TARGETS[2],request,truth[2],[checkpoint_digest(request)]),
        ]
        for i in range(PAIRS_PER_CASE):
            prefix = f'paired/{label}/{i}'
            pair = helper.decode(files[prefix+'/pair.json'])
            need(pair['index']==i and pair['case']==label,'checkpoint cost original pair identity')
            child_seconds = []
            for part,target,raw,wire,extra in args:
                folder = prefix+'/'+part
                process = folder+'/child'
                seen[process] = 0
                manifest_build = build_info[target]
                path = PureWindowsPath(manifest_build['executable']).parent.parent/RUN/label/str(i)/part/'request-file.bin'
                inv = helper.decode(files[folder+'/invocation.json'])
                need(inv=={'argv':[manifest_build['executable'],str(path),*extra],'request_sha256':digest(raw),
                           'expected_output_sha256':digest(wire),'executable_sha256':manifest_build['executable_sha256']} and
                     files[folder+'/request-file.bin']==raw and files[process+'/request.bin']==files[process+'/stderr.bin']==b'' and
                     processes[process]['exit']==0 and files[process+'/stdout.bin']==wire,
                     'checkpoint cost exact build, bounded command and verified native output')
                child_seconds.append(helper.decode(files[process+'/process.json'])['duration_seconds'])
            single,split = (pair['paths'][name] for name in PATHS)
            need(single['native_child_seconds']==child_seconds[:1] and split['native_child_seconds']==child_seconds[1:] and
                 single['bytes']==len(truth[0]) and split['bytes']==len(truth[1])+len(truth[2]) and
                 split['checkpoint_bytes']==len(request)-72 and type(split['handoff_ns']) is int and split['handoff_ns']>0 and
                 0<child_seconds[0]*1e9<=single['duration_ns'] and
                 0<sum(child_seconds[1:])*1e9+split['handoff_ns']<=split['duration_ns'],
                 'checkpoint cost exact observations and closed complete wall intervals')
            pairs.append(pair)
    metrics = summarize(pairs)
    need(len(seen)==48 and {n:p['exit'] for n,p in processes.items()}==seen and
         original['pairs']==pairs and original['timing']==metrics and bootstrap()==before and
         current()==current_before and load()[2]==pins and references()[1]==parent_pins,
         'checkpoint cost reproduced the original durations, pair order, medians and source identities')
    return {'status':'checkpoint-path-timing-saved-replay-passed','study_head':STUDY,'native_head':NATIVE,
            'original_native_processes':len(seen),'pairs':len(pairs),'timing':metrics,
            'stored_expanded_bytes':manifest['stored_expanded_bytes'],'native_calls':0,
            'archived_source_executed':False,'quality_gate':None}


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet',nargs='?',type=Path,default=PACKET)
    print(json.dumps(replay(parser.parse_args().packet),indent=2))
