"""Authenticate exact original append-log training, controls and timing, without native execution."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-proof9-cold-append-study'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1591,'667260f2d5c058f76e5d8015bc66233f6dfb1dd78cc4b12ee21a4b74c088110e')
BUILD='a2062d3cb908d01b34b8ac7e62dcdf469a5a8485'
ORIGIN='daf660db27b5106642294de4cd521b0e578169d2'

def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    need=base.need
    digest=lambda b:sha256(b).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_proof9_cold_append.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'append committed replay identity')
        return prior,digest(raw)
    before=bootstrap()
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof9_cold_append1.py.txt')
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
             'append complete captured source closure')
        src={}
        for n,h in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(n)]
            blob=obj.tree(head).get(n)
            if blob and blob not in blobs:blobs[blob]=obj.body(head,n)
            need(blob and identity['committed_blobs'][n]==blob and digest(raw)==h and
                 (helper.source_bytes_match(raw,blobs[blob],n,blob) or historical.HISTORICAL_CHECKOUTS.get(n)==(h,blob)),
                 'append exact captured Git source and raw bytes '+n)
            src[n]=raw
        return src
    captured=source(files,'study',ORIGIN,177,0)
    builds_by_mode={};build_sources={}
    for mode in ('baseline','append'):
        name='cold-append-'+mode+'-build1'
        src=source(builds,name,BUILD)
        raw=builds[name+'/native-exact-build-manifest.json'];build=helper.decode(raw)
        need(build['target']=='role-proof9-cold-append-'+mode and
             build['source_sha256']=={n:digest(b) for n,b in src.items()} and
             all(captured[n]==b for n,b in src.items()) and files['study/'+mode+'-build.json']==raw and
             builds['logs/'+name+'.exit'].strip()==b'0' and not builds['logs/'+name+'.stderr'],
             'append exact successful native build and original controller linkage')
        builds_by_mode[mode]=(build,digest(raw));build_sources[mode]=src
    need(build_sources['baseline']==build_sources['append'],'append exact paired common build source')
    def current():
        src=closure(('scripts/run_role_proof9_cold_append_study.py',))
        need(set(src)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*src) and
             all(b.replace(b'\r\n',b'\n')==captured[n].replace(b'\r\n',b'\n') for n,b in src.items()),
             'append exact current independent mathematical closure')
        return {n:digest(b) for n,b in src.items()}
    math_before=current()
    from scripts.run_role_proof9_cold_kernel_study import historical as original
    from tests.role_proof9_cold_append_reference import (request,old_request,verify,control_files,controls,sequence,summarize,timing)
    from tests.role_proof9_quality_reference import SEEDS
    rows,parent_pins=original()
    processes,_=helper.process_receipts(files);expected=set()
    def observe(label,mode,query,query_file,scratch,flag=None,reason=None):
        run='study/'+label
        build,mark=builds_by_mode[mode]
        inv=helper.decode(files[run+'-invocation.json'])
        root=PureWindowsPath(inv['cwd']).parent/'cold-append-study1'
        argv=[build['executable']]
        if flag:argv.append(flag)
        if query_file:argv.append(str(root/query_file))
        argv.append(str(root/scratch))
        code=0 if reason is None else 2
        need(inv['argv']==argv and inv['source_head']==ORIGIN and inv['build_manifest_sha256']==mark and
             inv['executable_sha256']==build['executable_sha256'] and inv['stdin_bytes']==inv['automatic_retries']==0 and
             inv['request_sha256']==(None if query is None else digest(query)) and
             (query is None or files['study/'+query_file]==query) and not files[run+'/request.bin'] and
             processes[run]['exit']==code,'append exact original invocation and exit '+run)
        expected.add(run)
        raw,err=(files[run+'/'+n+'.bin'] for n in ('stdout','stderr'))
        need(bool(raw)==(code==0) and (reason is None or reason.encode() in err),'append actual output/refusal diagnostic')
        return raw,err
    def physical(folder):
        prefix='study/'+folder+'/'
        return {n[len(prefix):]:b for n,b in files.items() if n.startswith(prefix)}
    raw,err=observe('append-controls','append',None,None,'append-controls-storage','--append-controls')
    need(raw.splitlines()==[b'COLD_APPEND_CONTROLS_PASS 5 3 2 0'] and not err and
         physical('append-controls-storage')==control_files(),'append independent exact transaction and corruption control files')
    results=[];accepted=[]
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}';previous,_,prior_result=rows[i]
        raw,err=observe(label,'append',request(seed),f'append-{label}-request.bin',label+'-storage')
        banks=physical(label+'-storage')
        need(not err and set(banks)=={'rows.bin'},'append one physical immutable log')
        result=verify(raw,banks['rows.bin'],seed,previous,prior_result);result['seed_index']=i
        need(json.loads(json.dumps(result))==helper.decode(files['study/'+label+'/result.json']),
             'append independently rebuilt every exact result')
        results.append(result);accepted.append((raw,banks['rows.bin']))
    for label,query,reason in controls(SEEDS[0]):
        observe(label,'append',query,label+'-request.bin',label+'-storage',reason=reason)
        need(physical(label+'-storage')==({'sentinel.bin':b'preserved existing scratch'} if label=='existing-scratch' else {}),
             'append actual pre-admission refusal without storage mutation')
    observations=[]
    for row in sequence():
        i,pair=row['seed_index'],row['pair'];previous,banks,_=rows[i]
        for mode in row['order']:
            label=f'seed{i}-pair{pair:02d}-{mode}'
            query=(old_request if mode=='baseline' else request)(SEEDS[i])
            raw,err=observe(label,mode,query,f'{mode}-seed{i}-request.bin',label+'-storage','--timed')
            want=(previous,banks) if mode=='baseline' else accepted[i]
            need((raw,physical(label+'-storage'))==(want[0],{'rows.bin':want[1]}),'append all timed exact numerical/physical inputs')
            row[mode]=timing(err,False,{})
        observations.append(row)
    summary=summarize(observations)
    need(len(expected)==89 and set(processes)==expected and not files['logs/cold-append-study1.stderr'] and
         files['logs/cold-append-study1.exit'].strip()==b'0','append complete original process census')
    calculated={'status':'verified-native-cold-append-study-completed','source_head':ORIGIN,'source_files':177,
                'results':results,'observations':observations,'summary':summary,'native_calls':89,
                'numerical_parity':True,'quality_gate':False,'thirty_two_epoch_training_admitted':False,
                'component_work_changed':False}
    need(json.loads(json.dumps(calculated))==helper.decode(files['study/result.json']) and summary['speed_gate'] is True,
         'append exact original timing gate pass, unchanged component and preserved quality misses')
    after=bootstrap()
    need(after==before and current()==math_before and load()[2]==pins and original()[1]==parent_pins,
         'append unchanged source, packet and historical parent pins')
    return {'status':'saved-exact-native-append-study-replay-pass','original_native_exits':len(expected),
            'native_calls_during_replay':0,'source_head':ORIGIN,'results':results,'summary':summary,
            'numerical_parity':True,'component_work_changed':False,'quality_gate':False,
            'thirty_two_epoch_training_admitted':False}

if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
