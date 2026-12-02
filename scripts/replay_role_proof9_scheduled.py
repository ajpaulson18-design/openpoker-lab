"""Authenticate scheduled native trajectories and all preserved old-protocol regressions."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'benchmarks/results/role-proof9-scheduled-five-worlds-v1'
PIN=(1542,'3f7cd4403dd60434cfa9ff2dd6d41a95a16bb603478d885ee36d2cd0573fb6d8')
ORIGIN='be325737bee2e9cd5b45c3022314bd3e04b97bd3'
VERSION='role-proof9-scheduled-five-worlds'


def replay():
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as old
    from scripts import replay_role_proof9_five_worlds as native, replay_role_five_worlds as full
    from scripts import replay_role_proof9_quality as reference
    need=base.need
    digest=lambda b:sha256(b).hexdigest()

    def bootstrap():
        state=base.bootstrap()
        name='scripts/replay_role_proof9_scheduled.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',state[0]+':'+name)),'scheduled committed replay')
        return state,digest(raw)
    before=bootstrap()

    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof9_scheduled1.py.txt')

    def parent(module,version,packager):
        _,data,pins=archive.load(module.PACKET,helper,pin=module.PIN,version=version,
            labels=('observations','builds','objects'),packager=packager)
        return data['observations'],pins

    manifest,data,pins=load()
    files,builds=data['observations'],data['builds']
    objects=helper.GitObjects()
    blobs={}

    def source(collection,prefix,count=None,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        need(identity['head']==ORIGIN and (count is None or len(hashes)==count) and
             set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')} and
             (mode is None or identity['python_optimized']==mode),'scheduled exact captured source inventory')
        captured={}
        for name,h in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(name)]
            blob=objects.tree(ORIGIN).get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==h and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob) or old.HISTORICAL_CHECKOUTS.get(name)==(h,blob)),
                 'scheduled exact captured source and Git identity')
            captured[name]=raw
        return captured

    captured={m:source(files,m,n,flag) for m,n,flag in
        (('normal',145,0),('optimized',145,1),('proof-regression',129,0),('full52-regression',128,0))}
    need(captured['normal']==captured['optimized'],'scheduled exact paired sources')
    identities={}
    for name,target,modes in (
        ('role-proof9-scheduled-build1','role-proof9-scheduled-five-worlds',('normal','optimized')),
        ('role-proof9-scheduled-regression-proof-build1','role-proof9-five-worlds',('proof-regression',)),
        ('role-proof9-scheduled-regression-full52-build1','role-five-worlds',('full52-regression',)),
    ):
        src=source(builds,name)
        raw=builds[name+'/native-exact-build-manifest.json']
        build=helper.decode(raw)
        need(build['target']==target and build['source_sha256']=={n:digest(b) for n,b in src.items()} and
             builds['logs/'+name+'.exit'].strip()==b'0','scheduled exact original build evidence')
        for mode in modes:
            need(files[mode+'/native-build-manifest.json']==raw and all(captured[mode][n]==b for n,b in src.items()),
                 'scheduled attached exact build/source closure')
            identities[mode]=build,digest(raw)
    for name in ('role-proof9-scheduled-normal1','role-proof9-scheduled-optimized1',
                 'role-proof9-scheduled-regression-proof1','role-proof9-scheduled-regression-full521'):
        need(files['logs/'+name+'.exit'].strip()==b'0' and not files['logs/'+name+'.stderr'],
             'scheduled exact successful controller exit')

    from scripts.run_opponent_action_study import closure

    def current():
        names=closure(('scripts/run_role_proof9_scheduled_matrix.py',))
        need(set(names)<=set(captured['normal']) and
             not base.git('status','--porcelain','--untracked-files=all','--',*names) and
             all(b.replace(b'\r\n',b'\n')==captured['normal'][n].replace(b'\r\n',b'\n') for n,b in names.items()),
             'scheduled exact current math closure')
        return {n:digest(b) for n,b in names.items()}
    math_before=current()

    from scripts.run_role_proof9_scheduled_matrix import DELTA,REGRET_ROWS,scheduled_forecast,scheduled_request,verify_scheduled
    from tests.role_proof9_five_worlds_wire_reference import forecast
    from tests.role_proof9_quality_reference import SEEDS
    previous,native_pins=parent(native,'role-proof9-five-worlds','package_role_proof9_five_worlds1.py.txt')
    full52,full_pins=parent(full,'role-five-worlds','package_role_five_worlds4.py.txt')
    saved,ref_pins=parent(reference,'role-proof9-quality','package_role_proof9_quality2.py.txt')
    processes,_=helper.process_receipts(files)
    expected={}
    actions=[]
    results=[]

    def observe(label,given=None,reason=None):
        out=None
        code=0 if reason is None else 2
        for mode in ('normal','optimized'):
            prefix=mode+'/'+label
            inv=helper.decode(files[prefix+'-invocation.json'])
            build,mark=identities[mode]
            if given is None:
                need(label=='scheduled-controls','scheduled private synthetic control identity')
                argv=[build['executable'],'--scheduled-controls']
            else:
                path=PureWindowsPath(inv['cwd']).parent/('role-proof9-scheduled-'+mode+'1')/(label+'-request.bin')
                argv=[build['executable'],str(path)]
                need(given==files[prefix+'-request.bin'],'scheduled exact original request file')
            need(inv['argv']==argv and inv['build_manifest_sha256']==mark and inv['executable_sha256']==build['executable_sha256'] and
                 inv['source_head']==ORIGIN and inv['stdin_bytes']==inv['automatic_retries']==0 and
                 inv['request_sha256']==(None if given is None else digest(given)) and not files[prefix+'/request.bin'] and
                 processes[prefix]['exit']==code,'scheduled actual invocation and exit receipt')
            raw,err=(files[prefix+'/'+n+'.bin'] for n in ('stdout','stderr'))
            need((bool(raw),bool(err))==(code==0,code==2) and (reason is None or reason.encode() in err) and
                 (out is None or out==raw),'scheduled paired native wire or private guard refusal')
            out=raw
            expected[prefix]=code
        actions.append({'mode':label,'expected_exit':code,'diagnostic':reason})
        return out

    need(observe('scheduled-controls').splitlines()==[b'SCHEDULED_QUANTIZER_GUARD_PASS 1 4',
         b'SCHEDULED_EXPORT_GUARD_PASS 1 0'],'scheduled preallocation and premature callback guard')
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}'
        p=f'attempt2/{i}/normal'
        ref,policy=(saved[p+'/'+n] for n in ('result.json','policy-5.json'))
        old_wire=previous['normal/'+label+'/stdout.bin']
        need(digest(ref)==reference.REPORTS[i] and ref==saved[p.replace('/normal','/optimized')+'/result.json'] and
             policy==saved[p.replace('/normal','/optimized')+'/policy-5.json'] and
             old_wire==previous['optimized/'+label+'/stdout.bin'],'scheduled pinned baseline and independent evidence')
        raw=observe(label,scheduled_request(seed))
        result,canonical=verify_scheduled(raw,seed,old_wire,helper.decode(ref),policy)
        result.update(seed_index=i,native_sha256=digest(raw),canonical_state_sha256=digest(canonical),
                      original_native_sha256=digest(old_wire))
        result=json.loads(json.dumps(result))
        need(result['quality_gate'] is False and all(
            helper.decode(files[m+'/'+label+'/result.json'])==result and files[m+'/'+label+'/canonical-state.bin']==canonical
            for m in ('normal','optimized')),'scheduled independent exact math, full wire parity and retained target miss')
        results.append(result)
    reason='five-world role lifetime, profile or absolute start'
    for label,given,diagnostic in (
        ('wrong-profile',scheduled_request(SEEDS[0],profile=0),reason),
        ('wrong-count',scheduled_request(SEEDS[0],count=4),reason),
        ('wrong-start',scheduled_request(SEEDS[0],start=1),reason),
        ('unknown-seed',scheduled_request(bytes([1])*32),'proof9 role quality seed outside fixed study'),
        ('trailing',scheduled_request(SEEDS[0])+b'\0','role input trailing bytes'),
    ):
        observe(label,given,diagnostic)
    report={'status':'verified-native-proof9-scheduled-five-worlds-completed','source_head':ORIGIN,'source_files':145,
        'forecast':list(scheduled_forecast()),'previous_forecast':list(forecast()),'quantized_rows_per_epoch_bound':REGRET_ROWS,
        'allowed_export_epochs':[5],'forecast_work_reduction':DELTA,'results':results,'actions':actions,
        'coordinates':sum(x['coordinates'] for x in results),'native_calls':len(actions),'quality_gate':False}
    need(files['normal/result.json']==files['optimized/result.json'] and
         digest(files['normal/result.json'])=='6cfd8ecf418b759bcbdf9362ee485639bbbe3b91e6643f74edda077cb70855bf' and
         report==helper.decode(files['normal/result.json']) and report['coordinates']==5082,
         'scheduled original complete exact reduced-admission report')

    def binary(collection,prefix):
        return {n[len(prefix)+1:]:v for n,v in collection.items() if n.startswith(prefix+'/') and n.endswith('.bin') and '/source/' not in n}
    counts={}
    for mode,prior,exits in (('proof-regression',previous,8),('full52-regression',full52,17)):
        now=binary(files,mode)
        need(now==binary(prior,'normal'),'scheduled historical default wire regression '+mode)
        counts[mode]=len(now)
        receipts,_=helper.process_receipts(prior)
        old_receipts={n[len('normal/'):]:v for n,v in receipts.items() if n.startswith('normal/')}
        new_receipts={n[len(mode)+1:]:v for n,v in processes.items() if n.startswith(mode+'/')}
        need(old_receipts==new_receipts and len(new_receipts)==exits,'scheduled historical exact exit regression')
        expected.update({mode+'/'+n:v['exit'] for n,v in new_receipts.items()})
    need(set(expected)==set(processes) and len(processes)==43 and
         all(processes[n]['exit']==v for n,v in expected.items()),'scheduled complete original process census')
    need(bootstrap()==before and current()==math_before and load()[2]==pins and
         parent(native,'role-proof9-five-worlds','package_role_proof9_five_worlds1.py.txt')[1]==native_pins and
         parent(full,'role-five-worlds','package_role_five_worlds4.py.txt')[1]==full_pins and
         parent(reference,'role-proof9-quality','package_role_proof9_quality2.py.txt')[1]==ref_pins,
         'scheduled final source and packet drift')
    return {'status':'native-proof9-scheduled-saved-replay-passed','source_head':ORIGIN,
        'original_native_exits':len(processes),'coordinates_per_mode':report['coordinates'],
        'historical_binary_members':counts,'forecast':report['forecast'],'forecast_work_reduction':DELTA,
        'results':results,'stored_expanded_bytes':manifest['stored_expanded_bytes'],
        'native_calls':0,'archived_source_executed':False,'quality_gate':False}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
