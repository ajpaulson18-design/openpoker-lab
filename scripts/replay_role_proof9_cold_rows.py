"""Authenticate both cold-row prototype revisions and rebuild every supplied exact transition."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'benchmarks/results/role-proof9-cold-rows-v1'
PIN=(1574,'36945e15660cb823166b8b553d650c08c2d3eb4778f77fdc5920a78e2db3c158')
FIRST='e4395ab9e4a24def79438c04466b2f284061b44f'
ORIGIN='ce124338aefc2450441492c4d770d3c28528a59d'
VERSION='role-proof9-cold-rows'
REPORTS={1:'691ed4e18637566f476b4ee15fcbb7128295e758f594751aba64628bc28aa5ce',
         2:'9ba936f6c87316680c06056ec637f0067db8095b18729d681c6e89657fca646f'}


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as old
    need=base.need
    digest=lambda b:sha256(b).hexdigest()

    def bootstrap():
        prior=base.bootstrap();name='scripts/replay_role_proof9_cold_rows.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'cold rows committed replay')
        return prior,digest(raw)
    before=bootstrap()
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof9_cold_rows1.py.txt')
    manifest,packet,pins=load()
    files,builds=packet['observations'],packet['builds']
    obj=helper.GitObjects();blobs={}

    def source(collection,prefix,head,count=None,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        need(identity['head']==head and (count is None or len(hashes)==count) and
             (mode is None or identity['python_optimized']==mode) and set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'cold rows complete captured source closure')
        src={}
        for n,h in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(n)]
            blob=obj.tree(head).get(n)
            if blob and blob not in blobs:blobs[blob]=obj.body(head,n)
            need(blob and identity['committed_blobs'][n]==blob and digest(raw)==h and
                 (helper.source_bytes_match(raw,blobs[blob],n,blob) or old.HISTORICAL_CHECKOUTS.get(n)==(h,blob)),
                 'cold rows exact captured Git source and raw bytes')
            src[n]=raw
        return src
    captures={};identities={}
    for attempt,head in ((1,FIRST),(2,ORIGIN)):
        name=f'role-proof9-cold-rows-build{attempt}'
        build_src=source(builds,name,head)
        raw=builds[name+'/native-exact-build-manifest.json'];build=helper.decode(raw)
        need(build['target']=='role-proof9-cold-rows' and build['source_sha256']=={n:digest(b) for n,b in build_src.items()} and
             builds['logs/'+name+'.exit'].strip()==b'0','cold rows actual successful native build')
        shared=None
        for mode in ('normal','optimized'):
            prefix=('first-' if attempt==1 else '')+mode
            src=source(files,prefix,head,115,int(mode=='optimized'))
            need((shared is None or src==shared) and all(src[n]==b for n,b in build_src.items()) and
                 files[prefix+'/native-build-manifest.json']==raw,'cold rows exact paired source and build linkage')
            shared=src
            identities[prefix]=build,digest(raw),head,attempt,mode
            log=f'logs/role-proof9-cold-rows-{mode}{attempt}'
            need(files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'],'cold rows actual successful original controller')
        captures[attempt]=shared
    need(set(captures[1])==set(captures[2]) and
         {n for n in captures[1] if captures[1][n]!=captures[2][n]}==
         {'native/virtual_role_cold_rows.hpp','tests/native/virtual_role_proof9_cold_rows_probe.cpp',
          'tests/role_proof9_cold_rows_reference.py','scripts/run_role_proof9_cold_rows_matrix.py'},
         'cold rows only declared additional fault and partial-output control changes')

    from scripts.run_opponent_action_study import closure
    def current():
        src=closure(('scripts/run_role_proof9_cold_rows_matrix.py',))
        need(set(src)<=set(captures[2]) and not base.git('status','--porcelain','--untracked-files=all','--',*src) and
             all(b.replace(b'\r\n',b'\n')==captures[2][n].replace(b'\r\n',b'\n') for n,b in src.items()),
             'cold rows exact current independent math closure')
        return {n:digest(b) for n,b in src.items()}
    math_before=current()
    from tests.role_proof9_cold_rows_reference import case,control_files,historical_inputs,words,RESERVATION,REQUEST_CAP,OUTPUT_CAP
    saved,census,parent_pins=historical_inputs()
    processes,_=helper.process_receipts(files)
    expected={}
    actions=[];results=[]

    def observe(label,given=None,reason=None):
        code=0 if reason is None else 2
        for prefix,(build,mark,head,attempt,mode) in identities.items():
            process=prefix+'/'+label
            inv=helper.decode(files[process+'-invocation.json'])
            root=PureWindowsPath(inv['cwd']).parent/f'role-proof9-cold-rows-{mode}{attempt}'
            request_path=root/(label+'-input.bin')
            scratch=root/(label+'-storage')
            argv=[build['executable'],'--controls' if given is None else str(request_path),str(scratch)]
            need(inv['argv']==argv and inv['source_head']==head and inv['build_manifest_sha256']==mark and
                 inv['executable_sha256']==build['executable_sha256'] and inv['stdin_bytes']==inv['automatic_retries']==0 and
                 inv['request_sha256']==(None if given is None else digest(given)) and
                 (given is None or given==files[prefix+'/'+label+'-input.bin']) and not files[process+'/request.bin'] and
                 processes[process]['exit']==code,'cold rows exact actual invocation, input and process exit')
            raw,err=(files[process+'/'+n+'.bin'] for n in ('stdout','stderr'))
            need((bool(raw),bool(err))==(code==0,code==2) and (reason is None or reason.encode() in err),
                 'cold rows actual native stdout and private refusal')
            expected[process]=code
        actions.append({'label':label,'expected_exit':code,'diagnostic':reason})

    def scratch_files(prefix,label):
        start=prefix+'/'+label+'-storage/'
        return {n[len(start):]:raw for n,raw in files.items() if n.startswith(start)}

    observe('controls')
    controls=control_files()
    for prefix,(_,_,_,attempt,_) in identities.items():
        want=controls if attempt==2 else {n:b for n,b in controls.items() if n!='short-read.bin'}
        need(scratch_files(prefix,'controls')==want and
             files[prefix+'/controls/stdout.bin'].splitlines()==[f'COLD_ROWS_CONTROLS_PASS {len(want)} 4 3 0'.encode()],
             'cold rows exact transaction files, genuine short-read image and private guard result')
    for i in range(3):
        label=f'seed{i}';report,query,observations,physical,stdout=case(i,saved,census)
        observe(label,query)
        for prefix in identities:
            need(helper.decode(files[prefix+'/'+label+'-result.json'])==report and
                 files[prefix+'/'+label+'-expected-observations.bin']==observations and
                 files[prefix+'/'+label+'-expected-banks.bin']==physical and
                 scratch_files(prefix,label)=={'row-banks.bin':physical,'observations.bin':observations} and
                 files[prefix+'/'+label+'/stdout.bin'].splitlines()==stdout.splitlines(),
                 'cold rows exact native physical file, supplied transitions, every receipt and checkpoint image')
        results.append(report)
    header=b'OPLCRI01'+words(1,0,32)
    for label,given,message in (
        ('wrong-magic',b'BAD_____ '+header[9:],'cold row request magic'),
        ('wrong-epochs',b'OPLCRI01'+words(1,0,31),'cold row fixed proof9 storage-only input contract'),
        ('truncated',header+b'OPLCRE01'+words(1,1),'cold row truncated input'),
        ('preexisting-scratch',header,'cold row scratch directory must be fresh')):
        observe(label,given,message)
        for prefix in identities:
            physical=scratch_files(prefix,label)
            want={'sentinel.bin':b'unchanged user scratch control'} if label=='preexisting-scratch' else (
                {'row-banks.bin':b'','observations.bin':b'OPLCRS01'+words(1,0,32,296,*RESERVATION)} if label=='truncated' else {})
            need(physical==want,'cold rows exact partial/private and untouched preexisting scratch evidence')
    for attempt,head in ((1,FIRST),(2,ORIGIN)):
        report={'status':'verified-native-proof9-cold-rows-storage-only','source_head':head,'source_files':115,
            'reservation':list(RESERVATION),'request_cap':REQUEST_CAP,'private_output_cap':OUTPUT_CAP,'results':results,
            'actions':actions,'native_calls':len(actions),'epochs_verified':96,
            'native_training_calls':0,'native_T32_admitted':False,'quality_gate':False}
        prefix='first-' if attempt==1 else ''
        raw=files[prefix+'normal/result.json']
        need(digest(raw)==REPORTS[attempt] and raw==files[prefix+'optimized/result.json'] and helper.decode(raw)==report,
             'cold rows exact full original paired reports')
    need(set(expected)==set(processes) and len(processes)==32 and
         all(processes[n]['exit']==v for n,v in expected.items()),'cold rows all actual original native exits')
    need(bootstrap()==before and current()==math_before and load()[2]==pins and historical_inputs()[2]==parent_pins,
         'cold rows final exact source, packet, and parent stability')
    return {'status':'native-proof9-cold-rows-saved-replay-passed','source_head':ORIGIN,
        'original_native_exits':len(processes),'revisions':2,'epochs_verified_per_mode':96,
        'reservation':list(RESERVATION),'results':results,
        'stored_expanded_bytes':manifest['stored_expanded_bytes'],'native_calls':0,
        'native_training_calls':0,'native_T32_admitted':False,'quality_gate':False,'archived_source_executed':False}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
