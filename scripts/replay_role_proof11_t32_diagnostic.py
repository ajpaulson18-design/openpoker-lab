"""Authenticate and reconstruct the exact original proof11 T32 native timing matrix."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-proof11-T32-diagnostic-study'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1740,'880a00e9caa8eed7abb7ede5b31aa3e90654309dfc1b51b82a068e6a0fc39081')
BUILD='6a3636662acbe29b62536d3c6edc5b3339b724bf'
ORIGIN='a2d27808ea59ebcf92b8a1b7ef0bc7063562a668'

def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_proof11_budget32_profile import parent
    from tests.role_proof11_budget32_wire_reference import request
    from tests.role_proof11_sampled_reference import SEEDS
    from tests.role_proof11_budget32_profile_reference import MODES,TRIPLETS,WARMUPS,parse,order,controls,summarize,reservation
    need=base.need;digest=lambda b:sha256(b).hexdigest();norm=lambda x:json.loads(json.dumps(x))
    def bootstrap():
        prior=base.bootstrap();name='scripts/replay_role_proof11_t32_diagnostic.py';raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'T32 diagnostics committed replay bootstrap')
        return prior,digest(raw)
    before=bootstrap()
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof11_t32_diagnostic1.py.txt')
    _,packet,pins=load();files,builds=packet['observations'],packet['builds']
    obj=helper.GitObjects();blobs={}
    def source(collection,prefix,head,count,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json']);hashes=identity['raw_sha256']
        need(identity['head']==head and len(hashes)==count and (mode is None or identity['python_optimized']==mode) and
             set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'T32 diagnostics exact captured source closure '+prefix)
        src={}
        for n,h in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(n)];blob=obj.tree(head).get(n)
            if blob and blob not in blobs:blobs[blob]=obj.body(head,n)
            need(blob and identity['committed_blobs'][n]==blob and digest(raw)==h and
                 (helper.source_bytes_match(raw,blobs[blob],n,blob) or historical.HISTORICAL_CHECKOUTS.get(n)==(h,blob)),
                 'T32 diagnostics exact captured Git source '+n)
            src[n]=raw
        return src
    captured=source(files,'study',ORIGIN,194,0);built={}
    for mode in ('timed','profile'):
        failed=f'proof11-t32-{mode}-build1';path=f'proof11-t32-{mode}-build2'
        a=source(builds,failed,BUILD,69);b=source(builds,path,BUILD,69)
        need(a==b and all(captured[n]==v for n,v in b.items()),'T32 exact same failed/recovered build and study source linkage')
        need(builds['logs/'+failed+'.exit'].strip()==b'1' and not builds['logs/'+failed+'.stdout'] and
             b'Installed C++20 compiler unavailable; no automatic installation' in builds['logs/'+failed+'.stderr'] and
             failed+'/native-exact-build-manifest.json' not in builds,'T32 preserved actual compiler environment refusals')
        raw=builds[path+'/native-exact-build-manifest.json'];manifest=helper.decode(raw)
        need(files['study/'+mode+'-native-build.json']==raw and
             manifest['target']=='role-proof11-budget32-'+mode and
             manifest['source_sha256']=={n:digest(v) for n,v in b.items()} and
             builds['logs/'+path+'.exit'].strip()==b'0' and not builds['logs/'+path+'.stderr'],
             'T32 exact successful recovered native build')
        built[mode]=(raw,manifest)
    def current():
        names=closure(('scripts/run_role_proof11_budget32_profile.py',))
        need(set(names)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*names) and
             all(v.replace(b'\r\n',b'\n')==captured[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'T32 identical current independent mathematical closure')
        return {n:digest(b) for n,b in names.items()}
    math_before=current()
    data,parent_pins=parent();reserve=reservation();control_labels=controls(data[0][3])
    processes,_=helper.process_receipts(files);expected=set()
    records=[]
    for i,seed in enumerate(SEEDS):
        query=request(seed);raw,physical,spool,cold=data[i]
        need(files[f'study/seed{i}-request.bin']==query,'T32 exact original per-seed request')
        for rep in range(TRIPLETS+WARMUPS):
            modes=order(i,rep);row={'seed_index':i,'rep':rep,'warmup':rep<WARMUPS,'order':list(modes)}
            for mode in modes:
                label=f's{i}-r{rep:02d}-{mode}';run='study/'+label
                variant='timed' if mode=='direct' else 'profile'
                flag={'direct':'--timed','disabled':'--timed','walk':'--profile-walk','cold':'--profile-cold'}[mode]
                manifest,b=built[variant]
                inv=helper.decode(files[run+'-invocation.json'])
                root=PureWindowsPath(inv['cwd']).parent/'proof11-t32-profile-study1'
                argv=[b['executable'],flag,str(root/f'seed{i}-request.bin'),str(root/(label+'-storage'))]
                need(inv['argv']==argv and inv['source_head']==ORIGIN and inv['mode']==mode and
                     inv['build_manifest_sha256']==digest(manifest) and inv['executable_sha256']==b['executable_sha256'] and
                     inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(query) and
                     processes[run]['exit']==0 and not files[run+'/request.bin'],
                     'T32 exact original timing invocation and exit '+label)
                start=run+'-storage/'
                actual={n[len(start):]:v for n,v in files.items() if n.startswith(start)}
                need(files[run+'/stdout.bin']==raw and actual=={'rows.bin':physical,'wire.bin':spool},
                     'T32 exact every original native raw and physical-byte parity '+label)
                row[mode]=parse(files[run+'/stderr.bin'],mode,cold);expected.add(run)
            need(helper.decode(files[f'study/s{i}-r{rep:02d}.json'])==norm(row),
                 'T32 exact independently parsed timing record')
            records.append(row)
    report={'status':'verified-proof11-native-T32-diagnostic-study','source_head':ORIGIN,'source_files':194,
            'reservation':reserve,'malformed_timing_controls':control_labels,'results':summarize(records),
            'native_calls':156,'unique_training_trajectories':3,'unique_training_epochs':96,
            'numerical_parity':True,'new_native_quality_claim':False}
    need(len(expected)==156 and set(processes)==expected and helper.decode(files['study/result.json'])==norm(report) and
         files['logs/proof11-t32-profile-study1.exit'].strip()==b'0' and not files['logs/proof11-t32-profile-study1.stderr'],
         'T32 complete native process census, observer gates and summary')
    need(bootstrap()==before and current()==math_before and load()[2]==pins and parent()[1]==parent_pins,
         'T32 identical source, packet and retained exact mathematical parents')
    return {'status':'saved-exact-proof11-T32-diagnostics-replay-pass','source_head':ORIGIN,
            'original_native_exits':156,'native_calls_during_replay':0,'study':report}

if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
