"""Replay the integrated native cold-training evidence without executing archived code."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-proof9-cold-training-five-worlds'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1643,'8c997e13b877ee4a6aa0d45bc339f801bef609b750f9e0db27f69eaf92b07bf3')
BUILD_FAILURE='2c2841a175372b08685ef3a4130a81e7487ebfe8'
BUILD='47b87c2d1c39223366db96f03e33cbd38fab9c15'
ORIGIN='8d58248bdae4f3a943a19566d1ca307edfa4bf03'

def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    need=base.need
    digest=lambda b:sha256(b).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_proof9_cold_training.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'cold training committed replay identity')
        return prior,digest(raw)
    before=bootstrap()
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof9_cold_training1.py.txt')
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
             'cold training complete captured source closure')
        src={}
        for n,h in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(n)]
            blob=obj.tree(head).get(n)
            if blob and blob not in blobs:blobs[blob]=obj.body(head,n)
            need(blob and identity['committed_blobs'][n]==blob and digest(raw)==h and
                 (helper.source_bytes_match(raw,blobs[blob],n,blob) or historical.HISTORICAL_CHECKOUTS.get(n)==(h,blob)),
                 'cold training exact captured Git source and raw bytes '+n)
            src[n]=raw
        return src
    failure=source(builds,'cold-training-build-1',BUILD_FAILURE)
    good=source(builds,'cold-training-build-2',BUILD)
    regression=source(builds,'cold-training-direct-regression-build',ORIGIN)
    need(set(failure)==set(good) and {n for n in good if failure[n]!=good[n]}==
         {'tests/native/virtual_role_proof9_cold_training_probe.cpp'} and
         builds['logs/cold-training-build-1.exit'].strip()==b'1' and
         b'C4459' in builds['cold-training-build-1/build.log'] and
         helper.decode(builds['cold-training-build-1/build-failure.json'])['returncode']==2 and
         builds['logs/cold-training-build-2.exit'].strip()==
         builds['logs/cold-training-direct-regression-build.exit'].strip()==b'0',
         'cold training preserves exact strict compiler rejection and both successful builds')
    records={}
    for prefix,path,src,count,mode in (
        ('normal','cold-training-build-2',good,167,0),
        ('optimized','cold-training-build-2',good,167,1),
        ('direct-regression','cold-training-direct-regression-build',regression,156,0)):
        captured=source(files,prefix,ORIGIN,count,mode)
        raw=builds[path+'/native-exact-build-manifest.json'];build=helper.decode(raw)
        need(build['source_sha256']=={n:digest(b) for n,b in src.items()} and
             all(captured[n]==b for n,b in src.items()) and files[prefix+'/native-build-manifest.json']==raw,
             'cold training exact run/build/input source linkage')
        records[prefix]=(captured,build,digest(raw))
    need(records['normal'][0]==records['optimized'][0],'cold training identical normal/optimized source closure')
    def current():
        src=closure(('scripts/run_role_proof9_cold_training_matrix.py',))
        captured=records['normal'][0]
        need(set(src)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*src) and
             all(b.replace(b'\r\n',b'\n')==captured[n].replace(b'\r\n',b'\n') for n,b in src.items()),
             'cold training exact current independent mathematical closure')
        return {n:digest(b) for n,b in src.items()}
    math_before=current()
    from scripts.run_role_proof9_cold_training_matrix import parents,verify_seed,controls
    from scripts.run_role_proof9_direct_stage_matrix import CONTROL
    from tests.role_proof9_cold_training_reference import forecast,request
    from tests.role_proof9_quality_reference import SEEDS
    from tests.role_proof9_direct_stage_reference import request as direct_request
    data=parents();processes,_=helper.process_receipts(files)
    expected={}
    def observe(prefix,label,query,reason=None):
        run=prefix+'/'+label
        _,build,mark=records[prefix]
        inv=helper.decode(files[run+'-invocation.json'])
        folder={'normal':'cold-training-normal1','optimized':'cold-training-optimized1',
                'direct-regression':'cold-training-direct-regression'}[prefix]
        root=PureWindowsPath(inv['cwd']).parent/folder
        argv=[build['executable']]
        if query is None:argv+=['--direct-stage-controls']
        else:argv+=[str(root/(label+'-request.bin'))]
        if prefix!='direct-regression':argv+=[str(root/(label+'-storage'))]
        code=0 if reason is None else 2
        need(inv['argv']==argv and inv['source_head']==ORIGIN and inv['build_manifest_sha256']==mark and
             inv['executable_sha256']==build['executable_sha256'] and inv['stdin_bytes']==inv['automatic_retries']==0 and
             inv['request_sha256']==(None if query is None else digest(query)) and
             (query is None or files[run+'-request.bin']==query) and not files[run+'/request.bin'] and
             processes[run]['exit']==code,'cold training exact observed invocation and exit '+run)
        raw,err=(files[run+'/'+n+'.bin'] for n in ('stdout','stderr'))
        need((bool(raw),bool(err))==(code==0,code==2) and (reason is None or reason.encode() in err),
             'cold training actual native raw stdout and private refusal '+run)
        expected[run]=code
        return raw
    results=[]
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}'
        for prefix in ('normal','optimized'):
            raw=observe(prefix,label,request(seed))
            physical=files[prefix+'/'+label+'-storage/rows.bin']
            result,canonical=verify_seed(i,raw,physical,data)
            need(json.loads(json.dumps(result))==helper.decode(files[prefix+'/'+label+'/result.json']) and
                 canonical==files[prefix+'/'+label+'/canonical-state.bin'],
                 'cold training independently rebuilt exact result and canonical policy')
            if prefix=='normal':results.append(result)
            else:need(result==results[-1] and raw==files['normal/'+label+'/stdout.bin'] and
                      physical==files['normal/'+label+'-storage/rows.bin'],'cold training paired exact native bytes')
        raw=observe('direct-regression',label,direct_request(seed))
        need(raw==data[0][0]['normal/'+label+'/stdout.bin'],'cold training prior path exact current regression')
    for prefix in ('normal','optimized'):
        for label,query,reason in controls():
            observe(prefix,label,query,reason)
            scratch=prefix+'/'+label+'-storage/'
            members={n[len(scratch):]:b for n,b in files.items() if n.startswith(scratch)}
            need(members==({'sentinel.bin':b'preserved existing scratch'} if label=='existing-scratch' else {}),
                 'cold training refusal before scratch mutation')
    need(observe('direct-regression','direct-stage-controls',None).splitlines()==CONTROL,
         'cold training legacy direct-Stage semantic controls')
    reason='five-world role lifetime, profile or absolute start'
    for label,query,diagnostic in (
        ('wrong-profile',direct_request(SEEDS[0],profile=0),reason),('wrong-count',direct_request(SEEDS[0],count=4),reason),
        ('wrong-start',direct_request(SEEDS[0],start=1),reason),
        ('unknown-seed',direct_request(bytes([1])*32),'proof9 role quality seed outside fixed study'),
        ('trailing',direct_request(SEEDS[0])+b'\0','role input trailing bytes')):
        observe('direct-regression',label,query,diagnostic)
    need(set(processes)==set(expected) and len(expected)==29,'cold training complete original native process census')
    report=helper.decode(files['normal/result.json'])
    need(files['normal/result.json']==files['optimized/result.json'] and
         report['results']==json.loads(json.dumps(results)) and report['forecast']==list(forecast()) and
         report['complete_training_epochs']==15 and report['native_calls']==10 and
         report['quality_gate'] is report['thirty_two_epoch_training_admitted'] is False,
         'cold training complete summary and preserved quality misses')
    need(files['smoke/stdout.bin']==files['normal/seed0/stdout.bin'] and
         files['smoke/scratch/rows.bin']==files['normal/seed0-storage/rows.bin'] and not files['smoke/stderr.bin'],
         'cold training preliminary smoke raw image retained')
    for name in ('cold-training-normal1','cold-training-optimized1','cold-training-direct-regression'):
        need(files['logs/'+name+'.exit'].strip()==b'0' and not files['logs/'+name+'.stderr'],
             'cold training original successful controller exit')
    after=bootstrap()
    need(after==before and current()==math_before and load()[2]==pins and
         tuple(x[1] for x in parents())==tuple(x[1] for x in data),'cold training unchanged source, packet and parent pins')
    return {'status':'saved-cold-training-exact-replay-pass','native_processes':len(expected),
            'native_processes_during_replay':0,'complete_unique_training_epochs':15,'quality_gate':False,
            'thirty_two_epoch_training_admitted':False,'forecast':list(forecast()),
            'results':results,'source_head':ORIGIN}

if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
