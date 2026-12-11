"""Authenticate exact direct Stage, original controller misses and measured timing pass."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'benchmarks/results/role-proof9-direct-stage-five-worlds-v1'
PIN=(1598,'a88e9c5845759c9f5670a88b22988252a7697254bb4bc37f413452a7228773ce')
FIRST='c9f25ebb2e2e791a7ab69e692bead90225079daa'
ORIGIN='3d74d153d39d946647926fade6720e177a788436'
VERSION='role-proof9-direct-stage-five-worlds'


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as old
    from scripts import replay_role_five_worlds as fullreg,replay_role_proof9_quality as reference
    need=base.need
    digest=lambda b:sha256(b).hexdigest()

    def bootstrap():
        prior=base.bootstrap();name='scripts/replay_role_proof9_direct_stage.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'direct Stage committed replay')
        return prior,digest(raw)
    before=bootstrap()
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof9_direct_stage1.py.txt')
    manifest,packet,pins=load()
    files,builds=packet['observations'],packet['builds']
    obj=helper.GitObjects();blobs={}

    def check_source(head,name,raw):
        blob=obj.tree(head).get(name)
        if blob and blob not in blobs:blobs[blob]=obj.body(head,name)
        h=digest(raw)
        need(blob and (helper.source_bytes_match(raw,blobs[blob],name,blob) or old.HISTORICAL_CHECKOUTS.get(name)==(h,blob)),
             'direct Stage exact captured Git source')
        return blob

    def source(collection,prefix,head,count=None,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        need(identity['head']==head and (count is None or len(hashes)==count) and
             (mode is None or identity['python_optimized']==mode) and set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'direct Stage complete source inventory')
        src={}
        for n,h in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(n)]
            need(digest(raw)==h and identity['committed_blobs'][n]==check_source(head,n,raw),
                 'direct Stage exact raw and blob identity')
            src[n]=raw
        return src

    captures={m:source(files,m,h,n,flag) for m,h,n,flag in
        (('normal',ORIGIN,156,0),('optimized',ORIGIN,156,1),('baseline-first',FIRST,150,0),
         ('baseline',ORIGIN,150,0),('full52',FIRST,128,0),('timing',ORIGIN,152,0))}
    need(captures['normal']==captures['optimized'] and captures['baseline-first']==captures['baseline'],
         'direct Stage exact paired and unchanged baseline closure')
    name='scripts/run_role_proof9_direct_stage_matrix.py'
    for mode in ('normal','optimized'):
        prefix='failed-'+mode
        missing={n[len(prefix+'/source/'):] for n in files if n.startswith(prefix+'/source/')}
        need(missing==set(captures['normal']) and not any(n.startswith(prefix+'/') and '/source/' not in n for n in files),
             'direct Stage original refusal before source identity or native calls')
        differing=[]
        for n in missing:
            raw=files[prefix+'/source/'+n]
            check_source(FIRST,n,raw)
            if raw!=captures['normal'][n]:differing.append(n)
        need(differing==[name] and b'for n in names.items()' in files[prefix+'/source/'+name] and
             b"'committed_blobs':{n:tree[n] for n in names}" in captures['normal'][name],
             'direct Stage precise controller-only correction')
        log='logs/role-proof9-direct-stage-'+mode+'1'
        need(files[log+'.exit'].strip()==b'1' and not files[log+'.stdout'] and b'KeyError:' in files[log+'.stderr'],
             'direct Stage actual original pre-native controller failure')

    identities={}
    for buildname,target,attachments in (
        ('role-proof9-direct-stage-build1','role-proof9-direct-stage-five-worlds',
          (('normal','native-build-manifest.json'),('optimized','native-build-manifest.json'),('timing','candidate-build.json'))),
        ('role-proof9-direct-stage-baseline-build1','role-proof9-leased-catalog-five-worlds',
          (('baseline-first','native-build-manifest.json'),('baseline','native-build-manifest.json'),('timing','baseline-build.json'))),
        ('role-proof9-direct-stage-full52-build1','role-five-worlds',(('full52','native-build-manifest.json'),)),
    ):
        src=source(builds,buildname,FIRST);raw=builds[buildname+'/native-exact-build-manifest.json'];build=helper.decode(raw)
        need(build['target']==target and build['source_sha256']=={n:digest(b) for n,b in src.items()} and
             builds['logs/'+buildname+'.exit'].strip()==b'0','direct Stage actual original successful build')
        for mode,member in attachments:
            need(files[mode+'/'+member]==raw and all(captures[mode][n]==b for n,b in src.items()),
                 'direct Stage exact unchanged native build source after controller correction')
            identities[mode,member]=build,digest(raw)
    jointly=[identities['timing',m+'-build.json'][0] for m in ('baseline','candidate')]
    for k in ('compiler','compiler_sha256','compiler_version','dependency_archive_sha256','dependency_manifest_sha256','dependency_commit','dependency_headers'):
        need(jointly[0][k]==jointly[1][k],'direct Stage identical compiler and dependency identities')
    need(all(len(b['flags'])==10 and b['flags'][-1]=='/I'+str(PureWindowsPath(b['executable']).parent/'boost-include') for b in jointly) and
         jointly[0]['flags'][:-1]==jointly[1]['flags'][:-1],'direct Stage exact matched optimization flags')
    for n in ('role-proof9-direct-stage-normal2','role-proof9-direct-stage-optimized2','role-proof9-direct-stage-baseline1',
              'role-proof9-direct-stage-baseline2','role-proof9-direct-stage-full521','role-proof9-direct-stage-timing1'):
        need(files['logs/'+n+'.exit'].strip()==b'0' and not files['logs/'+n+'.stderr'],'direct Stage actual successful controller exit')

    from scripts.run_opponent_action_study import closure
    def current():
        out={}
        for label,module in (('normal','scripts/run_role_proof9_direct_stage_matrix.py'),
                             ('timing','scripts/run_role_proof9_direct_stage_timing.py')):
            src=closure((module,))
            need(set(src)<=set(captures[label]) and not base.git('status','--porcelain','--untracked-files=all','--',*src) and
                 all(b.replace(b'\r\n',b'\n')==captures[label][n].replace(b'\r\n',b'\n') for n,b in src.items()),
                 'direct Stage exact current verifier source')
            out[label]={n:digest(b) for n,b in src.items()}
        return out
    math_before=current()

    from scripts.run_role_proof9_direct_stage_matrix import parents,CONTROL
    from scripts.run_role_proof9_direct_stage_timing import PAIRS,WARMUPS,TIMING,summarize
    from tests.role_proof9_direct_stage_reference import forecast,request,verify
    from tests.role_proof9_leased_catalog_reference import request as prior_request
    from tests.role_proof9_quality_reference import SEEDS
    p=parents();(leased,_),(scheduled,_),(older,_),(saved,_)=p
    def full():
        _,data,mark=archive.load(fullreg.PACKET,helper,pin=fullreg.PIN,version='role-five-worlds',
            labels=('observations','builds','objects'),packager='package_role_five_worlds4.py.txt')
        return data['observations'],mark
    full52,full_pins=full()
    processes,_=helper.process_receipts(files)
    expected={};actions=[];results=[]

    def observe(label,given=None,reason=None):
        out=None;code=0 if reason is None else 2
        for mode in ('normal','optimized'):
            prefix=mode+'/'+label;inv=helper.decode(files[prefix+'-invocation.json']);build,mark=identities[mode,'native-build-manifest.json']
            if given is None:
                need(label=='direct-stage-controls','direct Stage private control')
                argv=[build['executable'],'--direct-stage-controls']
            else:
                path=PureWindowsPath(inv['cwd']).parent/('role-proof9-direct-stage-'+mode+'2')/(label+'-request.bin')
                argv=[build['executable'],str(path)]
                need(given==files[prefix+'-request.bin'],'direct Stage exact original request')
            need(inv['argv']==argv and inv['source_head']==ORIGIN and inv['build_manifest_sha256']==mark and
                 inv['executable_sha256']==build['executable_sha256'] and inv['stdin_bytes']==inv['automatic_retries']==0 and
                 inv['request_sha256']==(None if given is None else digest(given)) and not files[prefix+'/request.bin'] and
                 processes[prefix]['exit']==code,'direct Stage actual exact invocation and exit')
            raw,err=(files[prefix+'/'+n+'.bin'] for n in ('stdout','stderr'))
            need((bool(raw),bool(err))==(code==0,code==2) and (reason is None or reason.encode() in err) and
                 (out is None or out==raw),'direct Stage exact paired wire or private refusal')
            out=raw;expected[prefix]=code
        actions.append({'mode':label,'expected_exit':code,'diagnostic':reason});return out
    need(observe('direct-stage-controls').splitlines()==CONTROL,'direct Stage nine exact authorization and arithmetic guards')
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}';prefix=f'attempt2/{i}/normal'
        ref,policy=(saved[prefix+'/'+n] for n in ('result.json','policy-5.json'))
        prior=leased['normal/'+label+'/stdout.bin'];middle=scheduled['normal/'+label+'/stdout.bin'];original=older['normal/'+label+'/stdout.bin']
        need(digest(ref)==reference.REPORTS[i] and ref==saved[prefix.replace('/normal','/optimized')+'/result.json'] and
             policy==saved[prefix.replace('/normal','/optimized')+'/policy-5.json'] and
             all(raw==past['optimized/'+label+'/stdout.bin'] for raw,past in ((prior,leased),(middle,scheduled),(original,older))),
             'direct Stage pinned exact historical references')
        raw=observe(label,request(seed))
        result,canonical=verify(raw,seed,prior,middle,original,helper.decode(ref),policy)
        result.update(seed_index=i,native_sha256=digest(raw),canonical_state_sha256=digest(canonical),leased_native_sha256=digest(prior))
        result=json.loads(json.dumps(result))
        need(result['quality_gate'] is False and all(helper.decode(files[m+'/'+label+'/result.json'])==result and
             files[m+'/'+label+'/canonical-state.bin']==canonical for m in ('normal','optimized')),
             'direct Stage exact numerical and owner parity')
        results.append(result)
    reason='five-world role lifetime, profile or absolute start'
    for label,given,diagnostic in (
        ('wrong-profile',request(SEEDS[0],profile=0),reason),('wrong-count',request(SEEDS[0],count=4),reason),
        ('wrong-start',request(SEEDS[0],start=1),reason),
        ('unknown-seed',request(bytes([1])*32),'proof9 role quality seed outside fixed study'),
        ('trailing',request(SEEDS[0])+b'\0','role input trailing bytes')):
        observe(label,given,diagnostic)
    report={'status':'verified-native-proof9-direct-stage-completed','source_head':ORIGIN,'source_files':156,
        'forecast':list(forecast()),'accounting_changed':False,'results':results,'actions':actions,
        'coordinates':sum(x['coordinates'] for x in results),'native_calls':len(actions),'quality_gate':False}
    need(files['normal/result.json']==files['optimized/result.json'] and
         digest(files['normal/result.json'])=='a1240b0cb96c697dd3713be42d82ed5849089e065e7e29dc041f078629b3e332' and
         report==helper.decode(files['normal/result.json']) and report['coordinates']==5082,'direct Stage exact original result')

    def binary(collection,prefix):
        return {n[len(prefix)+1:]:v for n,v in collection.items()
                if n.startswith(prefix+'/') and n.endswith('.bin') and '/source/' not in n}
    counts={}
    for mode,prior,exits in (('baseline-first',leased,9),('baseline',leased,9),('full52',full52,17)):
        current_wire=binary(files,mode)
        need(current_wire==binary(prior,'normal'),'direct Stage historical default wire '+mode)
        counts[mode]=len(current_wire)
        prev_receipts,_=helper.process_receipts(prior)
        prev={n[len('normal/'):]:v for n,v in prev_receipts.items() if n.startswith('normal/')}
        actual={n[len(mode)+1:]:v for n,v in processes.items() if n.startswith(mode+'/')}
        need(prev==actual and len(actual)==exits,'direct Stage historical exact process outcomes')
        expected.update({mode+'/'+n:v['exit'] for n,v in actual.items()})
    need(files['timing/baseline-matrix-result.json']==files['baseline/result.json'] and
         files['timing/candidate-matrix-result.json']==files['normal/result.json'],'direct Stage timing exact accepted matrix linkage')
    records=[]
    for i,seed in enumerate(SEEDS):
        for mode,query in (('baseline',prior_request),('candidate',request)):
            need(files[f'timing/{mode}-seed{i}-request.bin']==query(seed),'direct Stage exact timing request')
        for pair in range(PAIRS+WARMUPS):
            order=('baseline','candidate') if (i+pair)%2==0 else ('candidate','baseline')
            row={'seed_index':i,'pair':pair,'warmup':pair<WARMUPS,'order':list(order)}
            for mode in order:
                label=f'seed{i}-pair{pair:02d}-{mode}';prefix='timing/'+label
                inv=helper.decode(files[prefix+'-invocation.json']);build,mark=identities['timing',mode+'-build.json']
                query=files[f'timing/{mode}-seed{i}-request.bin']
                path=PureWindowsPath(inv['cwd']).parent/'role-proof9-direct-stage-timing1'/f'{mode}-seed{i}-request.bin'
                need(inv['argv']==[build['executable'],'--timed',str(path)] and inv['source_head']==ORIGIN and
                     inv['build_manifest_sha256']==mark and inv['executable_sha256']==build['executable_sha256'] and
                     inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(query) and
                     not files[prefix+'/request.bin'] and processes[prefix]['exit']==0,'direct Stage exact timing invocation')
                raw,err=(files[prefix+'/'+n+'.bin'] for n in ('stdout','stderr'));match=TIMING.fullmatch(err)
                need(match is not None and raw==files[('baseline' if mode=='baseline' else 'normal')+f'/seed{i}/stdout.bin'],
                     'direct Stage exact timing stream and numerical wire')
                walk,export=map(int,match.groups())
                need(0<walk<=120000000000 and 0<export<=120000000000,'direct Stage bounded positive timing')
                row[mode]={'walk_ns':walk,'export_ns':export,'wire_sha256':digest(raw),'timing_sha256':digest(err)}
                expected[prefix]=0
            records.append(row)
    summary=summarize(records)
    timing={'status':'native-proof9-direct-stage-paired-timing-completed','source_head':ORIGIN,'source_files':152,
        'records':records,'summary':summary,'native_calls':2*len(records),'quality_gate':False,'faster_claim_only_if_speed_gate':True}
    need(digest(files['timing/result.json'])=='29c263e2ac19c4cc7488707a1c469b70b3e469ced46a8ac49e7d53d5a6c72a3c' and
         timing==helper.decode(files['timing/result.json']) and summary['speed_gate'] is True and len(records)==39,
         'direct Stage complete independent predeclared timing gate pass')
    need(set(expected)==set(processes) and len(processes)==131 and
         all(processes[n]['exit']==v for n,v in expected.items()),'direct Stage complete exact native exits')
    need(bootstrap()==before and current()==math_before and pins==load()[2] and
         tuple(x[1] for x in parents())==tuple(x[1] for x in p) and full()[1]==full_pins,
         'direct Stage final exact source, parent, and packet drift')
    return {'status':'native-proof9-direct-stage-saved-replay-passed','source_head':ORIGIN,
        'original_native_exits':len(processes),'pre_native_controller_failures':2,'coordinates_per_mode':report['coordinates'],
        'historical_binary_members':counts,'forecast':report['forecast'],'results':results,'timing':summary,
        'stored_expanded_bytes':manifest['stored_expanded_bytes'],'native_calls':0,'archived_source_executed':False,
        'quality_gate':False,'speed_gate':True}

if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
