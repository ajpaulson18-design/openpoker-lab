"""Authenticate and independently reconstruct the exact sparse regret encoder comparison."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-proof11-t56-sparse-encode'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1584, '1dcd67be99a82decbc7b86e4a21508e1ab90278da19584e5159ef615ed431af3')
BUILD='6592d05ba35fd5e2ec3143aad1ffdd3330362ed4'
ORIGIN=BUILD

def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_proof11_t56_stage_study import parent
    from tests.role_proof11_t56_wire_reference import request, refusal, CONTROL_QUOTAS, frontdoor, forecast
    from tests.role_proof11_sampled_reference import SEEDS
    from tests.role_proof11_stage_study_reference import PAIRS,WARMUPS,stage_control,timing,CONTROL_LABELS
    from tests.role_proof11_t56_sparse_codec_reference import MODES,census,order,summary
    need=base.need;digest=lambda b:sha256(b).hexdigest();norm=lambda x:json.loads(json.dumps(x))
    def bootstrap():
        prior=base.bootstrap();name='scripts/replay_role_proof11_t56_sparse_encode.py';raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'Stage mark committed replay bootstrap')
        return prior,digest(raw)
    before=bootstrap()
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof11_t56_sparse_encode1.py.txt')
    _,packet,pins=load();files,builds=packet['observations'],packet['builds']
    obj=helper.GitObjects();blobs={}
    def source(collection,prefix,head,count,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json']);hashes=identity['raw_sha256']
        need(identity['head']==head and len(hashes)==count and (mode is None or identity['python_optimized']==mode) and
             set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'Stage mark exact captured source closure '+prefix)
        src={}
        for n,h in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(n)];blob=obj.tree(head).get(n)
            if blob and blob not in blobs:blobs[blob]=obj.body(head,n)
            need(blob and identity['committed_blobs'][n]==blob and digest(raw)==h and
                 (helper.source_bytes_match(raw,blobs[blob],n,blob) or historical.HISTORICAL_CHECKOUTS.get(n)==(h,blob)),
                 'Stage mark exact captured Git source '+n)
            src[n]=raw
        return src
    captured=source(files,'study',ORIGIN,216,0);built={}
    for mode in MODES:
        path=f'proof11-t56-codec-{mode}-build1';src=source(builds,path,BUILD,71)
        raw=builds[path+'/native-exact-build-manifest.json'];manifest=helper.decode(raw)
        need(all(captured[n]==v for n,v in src.items()) and files['study/'+mode+'-native-build.json']==raw and
             manifest['target']=='role-proof11-t56-codec-'+mode and manifest['source_sha256']=={n:digest(v) for n,v in src.items()} and
             builds['logs/'+path+'.exit'].strip()==b'0' and not builds['logs/'+path+'.stderr'],
             'Stage exact native build/run source linkage')
        built[mode]=raw,manifest
    def current():
        names=closure(('scripts/run_role_proof11_t56_codec_study.py',))
        need(set(names)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*names) and
             all(v.replace(b'\r\n',b'\n')==captured[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'Stage identical current independent mathematical closure')
        return {n:digest(v) for n,v in names.items()}
    math_before=current()
    data,parent_pins,fixture=parent();model=forecast()
    work=[census(raw,physical,rows) for raw,physical,_,rows in data]
    processes,_=helper.process_receipts(files);expected=set()
    def observe(mode,label,query_name,query,flag=None,code=0):
        run='study/'+label;manifest,b=built[mode]
        inv=helper.decode(files[run+'-invocation.json'])
        root=PureWindowsPath(inv['cwd']).parent/'proof11-t56-codec-study1'
        argv=[b['executable'],*([flag] if flag else []),str(root/query_name),str(root/(label+'-storage'))]
        need(inv['argv']==argv and inv['source_head']==ORIGIN and inv['mode']==mode and
             inv['build_manifest_sha256']==digest(manifest) and inv['executable_sha256']==b['executable_sha256'] and
             inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(query) and
             files['study/'+query_name]==query and processes[run]['exit']==code and not files[run+'/request.bin'],
             'Stage exact original native invocation and exit '+label)
        expected.add(run);start=run+'-storage/'
        return files[run+'/stdout.bin'],files[run+'/stderr.bin'],{n[len(start):]:v for n,v in files.items() if n.startswith(start)}
    controls=[];quotas=[];request_controls=[]
    for label in CONTROL_LABELS:
        a,b=(observe(m,f'{m}-stage-{label}','seed0-request.bin',request(SEEDS[0]),'--stage-'+label) for m in MODES)
        need(a==b,'Stage paired direct numerical owner control')
        controls.append(stage_control(label,*a,fixture))
    for label in CONTROL_QUOTAS:
        a,b=(observe(m,m+'-'+label,'seed1-request.bin',request(SEEDS[1]),'--'+label,2) for m in MODES)
        need(a==b and set(a[2])=={'rows.bin','wire.bin'},'Stage paired quota partial bytes')
        quotas.append(refusal(a[0],a[1],a[2]['rows.bin'],a[2]['wire.bin'],label,SEEDS[1],fixture))
    for label,query,reason in frontdoor():
        a,b=(observe(m,m+'-'+label,label+'-request.bin',query,code=2) for m in MODES)
        need(a==b and not a[0] and reason.encode() in a[1] and
             a[2]==({'sentinel.bin':b'preserved existing scratch'} if label=='existing-scratch' else {}),
             'Stage paired early refusal '+label)
        request_controls.append({'label':label,'diagnostic':reason})
    records=[]
    for i,(raw,physical,spool,_) in enumerate(data):
        for rep in range(PAIRS+WARMUPS):
            modes=order(i,rep);row={'seed_index':i,'rep':rep,'warmup':rep<WARMUPS,'order':list(modes)}
            for m in modes:
                label=f's{i}-r{rep:02d}-{m}'
                got,err,actual=observe(m,label,f'seed{i}-request.bin',request(SEEDS[i]),'--timed')
                need(got==raw and actual=={'rows.bin':physical,'wire.bin':spool},
                     'Stage exact original raw/physical timing parity '+label)
                row[m]=timing(err,None)
            need(helper.decode(files[f'study/s{i}-r{rep:02d}.json'])==norm(row),'Stage exact timing row')
            records.append(row)
    result={'status':'verified-proof11-t56-sparse-encode-study','source_head':ORIGIN,'source_files':216,
            'native_calls':108,'numerical_parity':True,'direct_store_controls':controls,'quota_controls':quotas,
            'early_request_controls':request_controls,'result':summary(records,work),
            'unchanged_resource_model':model,'full_nlhe_quality_claim':False}
    need(len(expected)==108 and set(processes)==expected and helper.decode(files['study/result.json'])==norm(result) and
         files['logs/proof11-t56-codec-study1.exit'].strip()==b'0' and not files['logs/proof11-t56-codec-study1.stderr'],
         'Stage reconstructed exact full original study')
    need(bootstrap()==before and current()==math_before and load()[2]==pins and parent()[1]==parent_pins,
         'Stage identical source, evidence and independent parent')
    return {'status':'saved-exact-proof11-t56-sparse-encode-replay-pass','source_head':ORIGIN,
            'original_native_exits':108,'native_calls_during_replay':0,'study':result}

if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
