"""Reconstruct expanded T56 Stage timings and predeclared observer overhead gates."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-proof11-t56-stage-diagnostic'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1564, '563f305d7cea17236caee3f292fea475339e541e6f170f64956fa4635bc66ea1')
BUILD='d402dacaec16be71d16d056af474981d6e1de4e5'
ORIGIN=BUILD

def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_proof11_t56_stage_profile import configuration
    from scripts.run_role_proof11_t56_stage_study import parent
    from tests.role_proof11_t56_wire_reference import request
    from tests.role_proof11_sampled_reference import SEEDS
    from tests.role_proof11_t56_stage_profile_reference import (
        MODES, PAIRS, WARMUPS, census, controls, order, parse, reservation, summarize,
    )
    need=base.need;digest=lambda b:sha256(b).hexdigest();norm=lambda x:json.loads(json.dumps(x))
    def bootstrap():
        prior=base.bootstrap();name='scripts/replay_role_proof11_t56_stage_profile.py';raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'T56 diagnostic committed replay bootstrap')
        return prior,digest(raw)
    before=bootstrap()
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof11_t56_stage_profile1.py.txt')
    _,packet,pins=load();files,builds=packet['observations'],packet['builds']
    obj=helper.GitObjects();blobs={}
    def source(collection,prefix,head,count,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json']);hashes=identity['raw_sha256']
        need(identity['head']==head and len(hashes)==count and (mode is None or identity['python_optimized']==mode) and
             set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'T56 diagnostic exact captured source closure '+prefix)
        src={}
        for n,h in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(n)];blob=obj.tree(head).get(n)
            if blob and blob not in blobs:blobs[blob]=obj.body(head,n)
            need(blob and identity['committed_blobs'][n]==blob and digest(raw)==h and
                 (helper.source_bytes_match(raw,blobs[blob],n,blob) or historical.HISTORICAL_CHECKOUTS.get(n)==(h,blob)),
                 'T56 diagnostic exact captured Git source '+n)
            src[n]=raw
        return src
    captured=source(files,'study',ORIGIN,218,0);built={}
    for mode in ('timed','profile'):
        path=f'proof11-t56-stage-diagnostic-{mode}-build1';src=source(builds,path,BUILD,72)
        raw=builds[path+'/native-exact-build-manifest.json'];manifest=helper.decode(raw)
        need(all(captured[n]==v for n,v in src.items()) and files['study/'+mode+'-native-build.json']==raw and
             manifest['target']=='role-proof11-t56-stage-'+mode and manifest['source_sha256']=={n:digest(v) for n,v in src.items()} and
             builds['logs/'+path+'.exit'].strip()==b'0' and not builds['logs/'+path+'.stderr'],
             'T56 diagnostic exact native build/run source linkage')
        built[mode]=raw,manifest
    def current():
        names=closure(('scripts/run_role_proof11_t56_stage_profile.py',))
        need(set(names)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*names) and
             all(v.replace(b'\r\n',b'\n')==captured[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'T56 diagnostic identical current independent mathematical closure')
        return {n:digest(v) for n,v in names.items()}
    math_before=current()
    data,parent_pins,_=parent()
    classified=[census(raw,rows) for raw,_,_,rows in data]
    processes,_=helper.process_receipts(files);expected=set()
    def observe(mode,label,query_name,query):
        variant,flag=configuration(mode)
        run='study/'+label;manifest,b=built[variant]
        inv=helper.decode(files[run+'-invocation.json'])
        root=PureWindowsPath(inv['cwd']).parent/'proof11-t56-stage-diagnostic-study1'
        argv=[b['executable'],flag,str(root/query_name),str(root/(label+'-storage'))]
        need(inv['argv']==argv and inv['source_head']==ORIGIN and inv['mode']==mode and inv['variant']==variant and
             inv['build_manifest_sha256']==digest(manifest) and inv['executable_sha256']==b['executable_sha256'] and
             inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(query) and
             files['study/'+query_name]==query and processes[run]['exit']==0 and not files[run+'/request.bin'],
             'T56 diagnostic exact original native invocation and exit '+label)
        expected.add(run);start=run+'-storage/'
        return files[run+'/stdout.bin'],files[run+'/stderr.bin'],{n[len(start):]:v for n,v in files.items() if n.startswith(start)}
    records=[]
    for i,(raw,physical,spool,_) in enumerate(data):
        for rep in range(PAIRS+WARMUPS):
            modes=order(i,rep);row={'seed_index':i,'rep':rep,'warmup':rep<WARMUPS,'order':list(modes)}
            for m in modes:
                label=f's{i}-r{rep:02d}-{m}'
                got,err,actual=observe(m,label,f'seed{i}-request.bin',request(SEEDS[i]))
                need(got==raw and actual=={'rows.bin':physical,'wire.bin':spool},
                     'T56 diagnostic exact original raw/physical timing parity '+label)
                row[m]=parse(err,m,classified[i])
            need(helper.decode(files[f'study/s{i}-r{rep:02d}.json'])==norm(row),'T56 diagnostic exact timing row')
            records.append(row)
    result = {'status':'verified-proof11-t56-stage-diagnostic-study','source_head':ORIGIN,'source_files':218,
              'native_calls':117,'numerical_parity':True,'observer_reservation':reservation(),
              'malformed_frame_controls':controls(),'result':summarize(records,classified),'full_nlhe_quality_claim':False}
    log = 'logs/proof11-t56-stage-diagnostic-study1'
    need(len(expected) == 117 and set(processes) == expected and helper.decode(files['study/result.json']) == norm(result)
         and files[log+'.exit'].strip() == b'0' and not files[log+'.stderr']
         and files[log+'.stdout'].decode().splitlines() ==
         [f"seed{row['seed_index']} repetition {row['rep']}" for row in records],
         'T56 independently reconstructed exact full original profile')
    need(bootstrap()==before and current()==math_before and load()[2]==pins and parent()[1]==parent_pins,
         'T56 diagnostic identical source, evidence and independent parent')
    return {'status':'saved-exact-proof11-t56-stage-diagnostic-replay-pass','source_head':ORIGIN,
            'original_native_exits':117,'native_calls_during_replay':0,'study':result}

if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
