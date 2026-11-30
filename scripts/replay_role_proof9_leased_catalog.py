"""Authenticate leased Catalog mathematics, historical parity and the failed timing gate."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'benchmarks/results/role-proof9-leased-catalog-five-worlds-v1'
PIN=(1546,'3d3f823c1c5d921f0f29f384e2e3eebd5821520f91c6c4bba8acdc3b27f0b065')
ORIGIN='b4b09ce10462beb13b90c126031877899ac510ae'
VERSION='role-proof9-leased-catalog-five-worlds'


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as old
    from scripts import replay_role_five_worlds as historical_full,replay_role_proof9_quality as reference
    need=base.need
    digest=lambda b:sha256(b).hexdigest()

    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_proof9_leased_catalog.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'leased committed replay')
        return prior,digest(raw)
    before=bootstrap()

    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof9_leased_catalog1.py.txt')
    manifest,packet,pins=load()
    files,builds=packet['observations'],packet['builds']
    objects=helper.GitObjects()
    blobs={}

    def source(collection,prefix,count=None,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        need(identity['head']==ORIGIN and (count is None or len(hashes)==count) and
             (mode is None or identity['python_optimized']==mode) and set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'leased exact captured source inventory')
        src={}
        for n,h in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(n)]
            blob=objects.tree(ORIGIN).get(n)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,n)
            need(blob and identity['committed_blobs'][n]==blob and digest(raw)==h and
                 (helper.source_bytes_match(raw,blobs[blob],n,blob) or old.HISTORICAL_CHECKOUTS.get(n)==(h,blob)),
                 'leased exact captured source and Git identity')
            src[n]=raw
        return src

    captures={m:source(files,m,n,flag) for m,n,flag in
        (('normal',150,0),('optimized',150,1),('baseline',145,0),('full52',128,0),('timing',149,0))}
    need(captures['normal']==captures['optimized'],'leased paired exact source')
    identities={}
    for name,target,attachments in (
        ('role-proof9-leased-catalog-build1','role-proof9-leased-catalog-five-worlds',
         (('normal','native-build-manifest.json'),('optimized','native-build-manifest.json'),('timing','leased-build.json'))),
        ('role-proof9-leased-catalog-baseline-build1','role-proof9-scheduled-five-worlds',
         (('baseline','native-build-manifest.json'),('timing','baseline-build.json'))),
        ('role-proof9-leased-catalog-full52-build1','role-five-worlds',(('full52','native-build-manifest.json'),)),
    ):
        src=source(builds,name);raw=builds[name+'/native-exact-build-manifest.json'];build=helper.decode(raw)
        need(build['target']==target and build['source_sha256']=={n:digest(b) for n,b in src.items()} and
             builds['logs/'+name+'.exit'].strip()==b'0','leased exact original successful build evidence')
        for mode,member in attachments:
            need(files[mode+'/'+member]==raw and all(captures[mode][n]==b for n,b in src.items()),
                 'leased exact source and build linkage')
            identities[mode,member]=build,digest(raw)
    for name in ('role-proof9-leased-catalog-normal1','role-proof9-leased-catalog-optimized1',
                 'role-proof9-leased-catalog-baseline1','role-proof9-leased-catalog-full521','role-proof9-leased-catalog-timing1'):
        need(files['logs/'+name+'.exit'].strip()==b'0' and not files['logs/'+name+'.stderr'],
             'leased exact observed controller success')

    from scripts.run_opponent_action_study import closure

    def current():
        out={}
        for label,module in (('normal','scripts/run_role_proof9_leased_catalog_matrix.py'),
                             ('timing','scripts/run_role_proof9_leased_catalog_timing.py')):
            src=closure((module,))
            need(set(src)<=set(captures[label]) and not base.git('status','--porcelain','--untracked-files=all','--',*src) and
                 all(b.replace(b'\r\n',b'\n')==captures[label][n].replace(b'\r\n',b'\n') for n,b in src.items()),
                 'leased exact current verification source')
            out[label]={n:digest(b) for n,b in src.items()}
        return out
    math_before=current()

    from scripts.run_role_proof9_leased_catalog_matrix import parents,CONTROL
    from scripts.run_role_proof9_leased_catalog_timing import PAIRS,WARMUPS,TIMING,summarize
    from scripts.run_role_proof9_scheduled_matrix import scheduled_forecast,scheduled_request
    from tests.role_proof9_leased_catalog_reference import forecast,request,verify
    from tests.role_proof9_quality_reference import SEEDS
    p=parents()
    (scheduled,_),(old_wire,_),(saved,_)=p

    def full():
        _,data,mark=archive.load(historical_full.PACKET,helper,pin=historical_full.PIN,version='role-five-worlds',
            labels=('observations','builds','objects'),packager='package_role_five_worlds4.py.txt')
        return data['observations'],mark
    full52,full_pins=full()
    processes,_=helper.process_receipts(files)
    expected={}
    actions=[];results=[]

    def observe(label,given=None,reason=None):
        out=None;code=0 if reason is None else 2
        for mode in ('normal','optimized'):
            prefix=mode+'/'+label
            inv=helper.decode(files[prefix+'-invocation.json'])
            build,mark=identities[mode,'native-build-manifest.json']
            if given is None:
                need(label=='leased-catalog-controls','leased exact private control')
                argv=[build['executable'],'--leased-catalog-controls']
            else:
                path=PureWindowsPath(inv['cwd']).parent/('role-proof9-leased-catalog-'+mode+'1')/(label+'-request.bin')
                argv=[build['executable'],str(path)]
                need(given==files[prefix+'-request.bin'],'leased exact original request file')
            need(inv['argv']==argv and inv['source_head']==ORIGIN and inv['build_manifest_sha256']==mark and
                 inv['executable_sha256']==build['executable_sha256'] and inv['stdin_bytes']==inv['automatic_retries']==0 and
                 inv['request_sha256']==(None if given is None else digest(given)) and not files[prefix+'/request.bin'] and
                 processes[prefix]['exit']==code,'leased actual original invocation and exit')
            raw,err=(files[prefix+'/'+n+'.bin'] for n in ('stdout','stderr'))
            need((bool(raw),bool(err))==(code==0,code==2) and (reason is None or reason.encode() in err) and
                 (out is None or out==raw),'leased exact paired native streams')
            out=raw;expected[prefix]=code
        actions.append({'mode':label,'expected_exit':code,'diagnostic':reason})
        return out

    need(observe('leased-catalog-controls').splitlines()==CONTROL,'leased exact identity, width, foreign and duplicate guards')
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}';prefix=f'attempt2/{i}/normal'
        ref,policy=(saved[prefix+'/'+n] for n in ('result.json','policy-5.json'))
        prior=scheduled['normal/'+label+'/stdout.bin'];original=old_wire['normal/'+label+'/stdout.bin']
        need(digest(ref)==reference.REPORTS[i] and ref==saved[prefix.replace('/normal','/optimized')+'/result.json'] and
             policy==saved[prefix.replace('/normal','/optimized')+'/policy-5.json'] and
             prior==scheduled['optimized/'+label+'/stdout.bin'] and original==old_wire['optimized/'+label+'/stdout.bin'],
             'leased prior exact paired policies and baseline')
        raw=observe(label,request(seed))
        result,canonical=verify(raw,seed,prior,original,helper.decode(ref),policy)
        result.update(seed_index=i,native_sha256=digest(raw),canonical_state_sha256=digest(canonical),
                      scheduled_native_sha256=digest(prior))
        result=json.loads(json.dumps(result))
        need(result['quality_gate'] is False and all(helper.decode(files[m+'/'+label+'/result.json'])==result and
             files[m+'/'+label+'/canonical-state.bin']==canonical for m in ('normal','optimized')),
             'leased all numerical data and owner accounting exactly replayed')
        results.append(result)
    reason='five-world role lifetime, profile or absolute start'
    for label,given,diagnostic in (
        ('wrong-profile',request(SEEDS[0],profile=0),reason),('wrong-count',request(SEEDS[0],count=4),reason),
        ('wrong-start',request(SEEDS[0],start=1),reason),
        ('unknown-seed',request(bytes([1])*32),'proof9 role quality seed outside fixed study'),
        ('trailing',request(SEEDS[0])+b'\0','role input trailing bytes'),
    ):
        observe(label,given,diagnostic)
    report={'status':'verified-native-proof9-leased-catalog-completed','source_head':ORIGIN,'source_files':150,
        'forecast':list(forecast()),'previous_forecast':list(scheduled_forecast()),'results':results,'actions':actions,
        'coordinates':sum(x['coordinates'] for x in results),'native_calls':len(actions),'quality_gate':False}
    need(files['normal/result.json']==files['optimized/result.json'] and
         digest(files['normal/result.json'])=='b3b36ec5f82cc5d133c88bfadd60a93c9dba1b949c818a3ab6bd6662277904d1' and
         report==helper.decode(files['normal/result.json']) and report['coordinates']==5082,
         'leased whole exact original report')

    def binary(collection,prefix):
        return {n[len(prefix)+1:]:v for n,v in collection.items()
                if n.startswith(prefix+'/') and n.endswith('.bin') and '/source/' not in n}
    counts={}
    for mode,prior,exits in (('baseline',scheduled,9),('full52',full52,17)):
        current_wire=binary(files,mode)
        need(current_wire==binary(prior,'normal'),'leased historical default exact wire '+mode)
        counts[mode]=len(current_wire)
        prev_receipts,_=helper.process_receipts(prior)
        prev={n[len('normal/'):]:v for n,v in prev_receipts.items() if n.startswith('normal/')}
        actual={n[len(mode)+1:]:v for n,v in processes.items() if n.startswith(mode+'/')}
        need(prev==actual and len(actual)==exits,'leased regression exact historical process census')
        expected.update({mode+'/'+n:v['exit'] for n,v in actual.items()})

    # Timing is saved evidence only. No stopwatch is rerun. Every sample must
    # have an observed exit, exact already verified trajectory and raw native time.
    need(files['timing/baseline-matrix-result.json']==files['baseline/result.json'] and
         files['timing/leased-matrix-result.json']==files['normal/result.json'],'leased timing exact original matrix linkage')
    records=[]
    for i,seed in enumerate(SEEDS):
        for mode,query in (('baseline',scheduled_request),('leased',request)):
            need(files[f'timing/{mode}-seed{i}-request.bin']==query(seed),'leased timing exact request seed')
        for pair in range(PAIRS+WARMUPS):
            order=('baseline','leased') if (i+pair)%2==0 else ('leased','baseline')
            row={'seed_index':i,'pair':pair,'warmup':pair<WARMUPS,'order':list(order)}
            for mode in order:
                label=f'seed{i}-pair{pair:02d}-{mode}'
                prefix='timing/'+label
                inv=helper.decode(files[prefix+'-invocation.json'])
                build,mark=identities['timing',mode+'-build.json']
                query=files[f'timing/{mode}-seed{i}-request.bin']
                path=PureWindowsPath(inv['cwd']).parent/'role-proof9-leased-catalog-timing1'/f'{mode}-seed{i}-request.bin'
                need(inv['argv']==[build['executable'],'--timed',str(path)] and inv['source_head']==ORIGIN and
                     inv['build_manifest_sha256']==mark and inv['executable_sha256']==build['executable_sha256'] and
                     inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(query) and
                     not files[prefix+'/request.bin'] and processes[prefix]['exit']==0,'leased timing exact original invocation and exit')
                raw,err=(files[prefix+'/'+n+'.bin'] for n in ('stdout','stderr'))
                match=TIMING.fullmatch(err)
                need(match is not None and raw==files[('baseline' if mode=='baseline' else 'normal')+f'/seed{i}/stdout.bin'],
                     'leased timing raw native interval and exact training trajectory')
                walk,export=map(int,match.groups())
                need(0<walk<=120000000000 and 0<export<=120000000000,'leased timing bounded positive intervals')
                row[mode]={'walk_ns':walk,'export_ns':export,'wire_sha256':digest(raw),'timing_sha256':digest(err)}
                expected[prefix]=0
            records.append(row)
    summary=summarize(records)
    timing={'status':'native-proof9-leased-catalog-paired-timing-completed','source_head':ORIGIN,'source_files':149,
        'records':records,'summary':summary,'native_calls':2*len(records),'quality_gate':False,'faster_claim_only_if_speed_gate':True}
    need(digest(files['timing/result.json'])=='bb6b0c7d2fccc13c0bc3338b1de3ad5ac529deddacc9a84236a545d81ae2efcb' and
         timing==helper.decode(files['timing/result.json']) and summary['speed_gate'] is False and len(records)==39,
         'leased complete independently recomputed original timing gate miss')
    need(set(expected)==set(processes) and len(processes)==122 and
         all(processes[n]['exit']==v for n,v in expected.items()),'leased complete actual native exit inventory')
    need(bootstrap()==before and current()==math_before and load()[2]==pins and
         tuple(x[1] for x in parents())==tuple(x[1] for x in p) and full()[1]==full_pins,
         'leased final exact source and packet stability')
    return {'status':'native-proof9-leased-catalog-saved-replay-passed','source_head':ORIGIN,
        'original_native_exits':len(processes),'coordinates_per_mode':report['coordinates'],
        'historical_binary_members':counts,'forecast':report['forecast'],'results':results,
        'timing':summary,'stored_expanded_bytes':manifest['stored_expanded_bytes'],
        'native_calls':0,'archived_source_executed':False,'quality_gate':False,'speed_gate':False}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
