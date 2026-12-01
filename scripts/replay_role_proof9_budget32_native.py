"""Authenticate the actual native bounded T32 proof and replay every saved mathematical result."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-proof9-budget32-native'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1684,'cce5e7f424e4f336eb2620db3a739f57a48c2ea4ac3faf139910c6652bb25f01')
BUILD='9df466e923e5eefea685cdfc9a06117b8e3cd1e9'
ORIGIN='8631c538ab9c3b62cd26e0b7b74a0c40e2051d9e'

def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    need=base.need;digest=lambda b:sha256(b).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_proof9_budget32_native.py';raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'budget32 committed replay identity')
        return prior,digest(raw)
    before=bootstrap()
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof9_budget32_native1.py.txt')
    manifest,packet,pins=load()
    files,builds=packet['observations'],packet['builds']
    obj=helper.GitObjects();blobs={}
    def source(collection,prefix,head,count=None,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        need(identity['head']==head and (count is None or len(hashes)==count) and
             (mode is None or identity['python_optimized']==mode) and
             set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'budget32 complete captured source closure')
        src={}
        for n,h in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(n)]
            blob=obj.tree(head).get(n)
            if blob and blob not in blobs:blobs[blob]=obj.body(head,n)
            need(blob and identity['committed_blobs'][n]==blob and digest(raw)==h and
                 (helper.source_bytes_match(raw,blobs[blob],n,blob) or historical.HISTORICAL_CHECKOUTS.get(n)==(h,blob)),
                 'budget32 exact captured Git source and raw bytes '+n)
            src[n]=raw
        return src
    build_info={}
    for path,head,target in (('budget32-native-build1',BUILD,'role-proof9-budget32'),
                            ('budget32-regression-build',ORIGIN,'role-proof9-cold-training-five-worlds')):
        src=source(builds,path,head)
        raw=builds[path+'/native-exact-build-manifest.json'];build=helper.decode(raw)
        need(build['target']==target and build['source_sha256']=={n:digest(b) for n,b in src.items()} and
             builds['logs/'+path+'.exit'].strip()==b'0' and not builds['logs/'+path+'.stderr'],
             'budget32 exact original successful builds')
        build_info[path]=(src,raw,build,digest(raw))
    runs={}
    for prefix,path,mode in (('normal','budget32-native-build1',0),('optimized','budget32-native-build1',1),
                             ('legacy-regression','budget32-regression-build',0)):
        captured=source(files,prefix,ORIGIN,167,mode)
        src,raw,build,mark=build_info[path]
        need(files[prefix+'/native-build-manifest.json']==raw and all(captured[n]==b for n,b in src.items()),
             'budget32 exact run-to-build source linkage')
        runs[prefix]=(captured,build,mark)
    need(runs['normal'][0]==runs['optimized'][0],'budget32 identical paired mathematical source')
    def current():
        results={}
        for prefix,entry in (('normal','scripts/run_role_proof9_budget32_matrix.py'),
                             ('legacy-regression','scripts/run_role_proof9_cold_training_matrix.py')):
            captured=runs[prefix][0];src=closure((entry,))
            need(set(src)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*src) and
                 all(b.replace(b'\r\n',b'\n')==captured[n].replace(b'\r\n',b'\n') for n,b in src.items()),
                 'budget32 exact current independent mathematical closure '+prefix)
            results[prefix]={n:digest(b) for n,b in src.items()}
        return results
    math_before=current()
    from scripts.run_role_proof9_budget32_matrix import parents,verify_seed
    from scripts.run_role_proof9_cold_training_matrix import controls as legacy_controls
    from scripts.run_role_proof9_scheduled_matrix import retained
    from scripts import replay_role_proof9_cold_training as old
    from tests.role_proof9_budget32_reference import forecast
    from tests.role_proof9_budget32_wire_reference import request,refusal,CONTROL_QUOTAS,CONTROL_ERRORS,frontdoor
    from tests.role_proof9_cold_training_reference import request as old_request
    from tests.role_proof9_quality_reference import SEEDS
    prior,parent_pins=parents()
    prior_legacy,legacy_pin=retained(old,old.VERSION,'package_role_proof9_cold_training1.py.txt')
    processes,_=helper.process_receipts(files);expected=set()
    def observe(prefix,label,query,reason=None,flag=None):
        run=prefix+'/'+label
        _,build,mark=runs[prefix]
        inv=helper.decode(files[run+'-invocation.json'])
        folder={'normal':'budget32-native-normal1','optimized':'budget32-native-optimized1',
                'legacy-regression':'budget32-regression'}[prefix]
        root=PureWindowsPath(inv['cwd']).parent/folder
        argv=[build['executable'],*([flag] if flag else []),str(root/(label+'-request.bin')),str(root/(label+'-storage'))]
        code=0 if reason is None else 2
        need(inv['argv']==argv and inv['source_head']==ORIGIN and inv['build_manifest_sha256']==mark and
             inv['executable_sha256']==build['executable_sha256'] and inv['stdin_bytes']==inv['automatic_retries']==0 and
             inv['request_sha256']==digest(query) and files[run+'-request.bin']==query and
             not files[run+'/request.bin'] and processes[run]['exit']==code,'budget32 exact original invocation and exit '+run)
        expected.add(run)
        raw,err=(files[run+'/'+n+'.bin'] for n in ('stdout','stderr'))
        need(bool(raw)==(code==0) and (not err if code==0 else reason.encode() in err),'budget32 actual native output/refusal')
        start=prefix+'/'+label+'-storage/'
        physical={n[len(start):]:b for n,b in files.items() if n.startswith(start)}
        return raw,err,physical
    results=[];refusals=[]
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}'
        a=observe('normal',label,request(seed));b=observe('optimized',label,request(seed))
        need(a==b and set(a[2])=={'rows.bin','wire.bin'},'budget32 paired exact native bytes')
        result,canonical=verify_seed(i,a[0],a[2]['rows.bin'],a[2]['wire.bin'],prior)
        results.append(result)
        for prefix in ('normal','optimized'):
            need(json.loads(json.dumps(result))==helper.decode(files[prefix+'/'+label+'/result.json']) and
                 canonical==files[prefix+'/'+label+'/canonical-state.bin'],'budget32 complete independent result and checkpoint')
        raw,err,physical=observe('legacy-regression',label,old_request(seed))
        need(raw==prior_legacy['normal/'+label+'/stdout.bin'] and
             physical=={'rows.bin':prior_legacy['normal/'+label+'-storage/rows.bin']} and
             files['legacy-regression/'+label+'/canonical-state.bin']==prior_legacy['normal/'+label+'/canonical-state.bin'],
             'budget32 unchanged legacy native training path')
    for label in CONTROL_QUOTAS:
        query=request(SEEDS[1]);reason=CONTROL_ERRORS[label]
        a=observe('normal',label,query,reason,'--'+label);b=observe('optimized',label,query,reason,'--'+label)
        need(a==b and set(a[2])=={'rows.bin','wire.bin'},'budget32 exact paired partial refusal files')
        result=refusal(a[0],a[1],a[2]['rows.bin'],a[2]['wire.bin'],label,SEEDS[1]);refusals.append(result)
        need(json.loads(json.dumps(result))==helper.decode(files['normal/'+label+'/result.json'])==
             helper.decode(files['optimized/'+label+'/result.json']),'budget32 exact independent first-refusal result')
    for label,query,reason in frontdoor():
        for prefix in ('normal','optimized'):
            a=observe(prefix,label,query,reason)
            need(a[2]==({'sentinel.bin':b'preserved existing scratch'} if label=='existing-scratch' else {}),
                 'budget32 frontdoor no scratch mutation')
        refusals.append({'label':label,'diagnostic':reason,'native_stdout_bytes':0})
    for label,query,reason in legacy_controls():
        a=observe('legacy-regression',label,query,reason)
        need(a[2]==({'sentinel.bin':b'preserved existing scratch'} if label=='existing-scratch' else {}),
             'budget32 unchanged legacy refusal')
    need(len(expected)==38 and set(processes)==expected,'budget32 complete observed native process census')
    calculated={'status':'verified-native-budget32-training-completed','source_head':ORIGIN,'source_files':167,
            'forecast':forecast(),'results':results,'refusals':refusals,'native_calls':14,
            'complete_unique_training_epochs':96,'native_T32_admitted':True,'quality_gate':False,'full_nlhe_quality_claim':False}
    need(files['normal/result.json']==files['optimized/result.json'] and
         helper.decode(files['normal/result.json'])==json.loads(json.dumps(calculated)),
         'budget32 complete native admission and retained quality misses')
    for name in ('budget32-native-normal1','budget32-native-optimized1','budget32-regression','budget32-ref-smoke'):
        need(files['logs/'+name+'.exit'].strip()==b'0' and not files['logs/'+name+'.stderr'],
             'budget32 original successful controller receipt')
    need(files['smoke/exit.txt'].strip()==b'0' and not files['smoke/stderr.bin'] and
         files['smoke/request.bin']==request(SEEDS[0]) and files['smoke/stdout.bin']==files['normal/seed0/stdout.bin'] and
         files['smoke/scratch/rows.bin']==files['normal/seed0-storage/rows.bin'] and
         files['smoke/scratch/wire.bin']==files['normal/seed0-storage/wire.bin'],
         'budget32 preliminary actual smoke exact bytes')
    after=bootstrap()
    need(after==before and current()==math_before and load()[2]==pins and parents()[1]==parent_pins and
         retained(old,old.VERSION,'package_role_proof9_cold_training1.py.txt')[1]==legacy_pin,
         'budget32 unchanged source, packet and retained independent parents')
    return {'status':'saved-exact-native-budget32-training-replay-pass','source_head':ORIGIN,
            'original_native_exits':len(expected),'native_calls_during_replay':0,'complete_unique_training_epochs':96,
            'forecast':forecast(),'results':results,'refusals':refusals,'native_T32_admitted':True,
            'quality_gate':False,'full_nlhe_quality_claim':False}

if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
