"""Authenticate exact role phase observations and their original overhead-gate miss."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'benchmarks/results/role-proof9-phase-study-v1'
PIN=(1509,'949da4d2c8d4e3bd3af3fca9754bead75c8ad68f1f4c8a6a4dc2cb19d6906a22')
ORIGIN='5acda979aac94b321ddf77734767ce9d0264c1a6'
REPORT='d6ddd693379fecc476a5ca453a0e284f44c9ca4c70127b4c1d2c3f94e1521cee'
VERSION='role-proof9-phase-study'


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as old
    need=base.need
    digest=lambda b:sha256(b).hexdigest()

    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_proof9_phase.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'phase committed replay')
        return prior,digest(raw)
    before=bootstrap()

    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof9_phase1.py.txt')
    manifest,packet,pins=load()
    files,builds=packet['observations'],packet['builds']
    obj=helper.GitObjects()
    blobs={}

    def source(collection,prefix,count=None,optimized=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        need(identity['head']==ORIGIN and (count is None or len(hashes)==count) and
             (optimized is None or identity['python_optimized']==optimized) and set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'phase exact captured source inventory')
        src={}
        for n,h in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(n)]
            blob=obj.tree(ORIGIN).get(n)
            if blob and blob not in blobs:blobs[blob]=obj.body(ORIGIN,n)
            need(blob and identity['committed_blobs'][n]==blob and digest(raw)==h and
                 (helper.source_bytes_match(raw,blobs[blob],n,blob) or old.HISTORICAL_CHECKOUTS.get(n)==(h,blob)),
                 'phase exact captured source and Git identity')
            src[n]=raw
        return src

    capture=source(files,'study',156,0)
    identities={}
    for mode,name,target in (
        ('direct','role-proof9-phase-direct-build1','role-proof9-leased-catalog-five-worlds'),
        ('diagnostic','role-proof9-phase-build1','role-proof9-phase-five-worlds')):
        captured=source(builds,name)
        raw=builds[name+'/native-exact-build-manifest.json'];build=helper.decode(raw)
        need(build['target']==target and build['source_sha256']=={n:digest(b) for n,b in captured.items()} and
             builds['logs/'+name+'.exit'].strip()==b'0' and files['study/'+mode+'-build.json']==raw and
             all(capture[n]==b for n,b in captured.items()),'phase exact original successful build and source linkage')
        identities[mode]=build,digest(raw)
    for key in ('compiler','compiler_sha256','compiler_version','dependency_archive_sha256','dependency_commit',
                'dependency_manifest_sha256','dependency_headers'):
        need(identities['direct'][0][key]==identities['diagnostic'][0][key],'phase matched compiler and dependency input')
    flag_prefixes=[]
    for mode in ('direct','diagnostic'):
        build=identities[mode][0]
        flags=build['flags']
        include='/I'+str(PureWindowsPath(build['executable']).parent/'boost-include')
        need(len(flags)==10 and flags[-1]==include,'phase exact build-specific include output path')
        flag_prefixes.append(flags[:-1])
    need(flag_prefixes[0]==flag_prefixes[1],'phase matched complete compiler optimization flags')
    need(files['logs/role-proof9-phase-study1.exit'].strip()==b'0' and not files['logs/role-proof9-phase-study1.stderr'],
         'phase actual successful controller process')

    from scripts.run_opponent_action_study import closure
    def current():
        names=closure(('scripts/run_role_proof9_phase_study.py',))
        need(set(names)<=set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names) and
             all(b.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,b in names.items()),
             'phase exact current verifier closure')
        return {n:digest(b) for n,b in names.items()}
    math_before=current()
    from scripts.run_role_proof9_phase_study import baseline,TRIPLETS,WARMUPS,order,parse_timing,summarize
    from tests.role_proof9_leased_catalog_reference import request
    from tests.role_proof9_quality_reference import SEEDS
    wires,parent_pins=baseline()
    processes,_=helper.process_receipts(files)
    expected={}

    def observe(label,which,flag,query_name,given,exit_code,reason=None):
        prefix='study/'+label
        inv=helper.decode(files[prefix+'-invocation.json'])
        build,mark=identities[which]
        path=PureWindowsPath(inv['cwd']).parent/'role-proof9-phase-study1'/query_name
        need(inv['argv']==[build['executable'],flag,str(path)] and inv['source_head']==ORIGIN and
             inv['build_manifest_sha256']==mark and inv['executable_sha256']==build['executable_sha256'] and
             inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(given) and
             given==files['study/'+query_name] and not files[prefix+'/request.bin'] and processes[prefix]['exit']==exit_code,
             'phase exact original invocation and exit')
        raw,err=(files[prefix+'/'+n+'.bin'] for n in ('stdout','stderr'))
        need((bool(raw),bool(err))==(exit_code==0,True) and (reason is None or reason.encode() in err),
             'phase exact original raw streams and private refusal')
        expected[prefix]=exit_code
        return raw,err

    refusals=[]
    for label,which,query,given,reason in (
        ('direct-refuses-phases','direct','seed0-request.bin',request(SEEDS[0]),'one explicit five-world role request required'),
        ('diagnostic-refuses-wrong-profile','diagnostic','wrong-profile-request.bin',request(SEEDS[0],profile=0),
         'five-world role lifetime, profile or absolute start')):
        observe(label,which,'--profile-phases',query,given,2,reason)
        refusals.append({'label':label,'exit':2,'diagnostic':reason})
    records=[]
    for i,seed in enumerate(SEEDS):
        for j in range(TRIPLETS+WARMUPS):
            modes=order(i,j)
            row={'seed_index':i,'triplet':j,'warmup':j<WARMUPS,'order':list(modes)}
            for mode in modes:
                label=f'seed{i}-triplet{j:02d}-{mode}'
                which='direct' if mode=='direct' else 'diagnostic'
                flag='--profile-phases' if mode=='enabled' else '--timed'
                raw,err=observe(label,which,flag,f'seed{i}-request.bin',request(seed),0)
                need(raw==wires[i],'phase exact independently verified native wire on every measured and warm-up call')
                row[mode]={**parse_timing(err,mode),'wire_sha256':digest(raw),'timing_sha256':digest(err)}
            records.append(row)
    summary=summarize(records)
    report={'status':'native-proof9-role-phase-study-complete','source_head':ORIGIN,'source_files':156,
        'refusals':refusals,'records':records,'summary':summary,'native_calls':3*len(records)+len(refusals),
        'quality_gate':False,'native_T32_admitted':False}
    raw=files['study/result.json']
    need(digest(raw)==REPORT and report==helper.decode(raw) and summary['diagnostic_overhead_gate'] is False and
         len(expected)==len(processes)==119 and set(expected)==set(processes) and
         all(processes[n]['exit']==v for n,v in expected.items()),'phase saved complete gate miss and exact process inventory')
    need(bootstrap()==before and current()==math_before and load()[2]==pins and baseline()[1]==parent_pins,
         'phase final source and packet drift')
    return {'status':'native-proof9-role-phase-saved-replay-passed','source_head':ORIGIN,
        'original_native_exits':len(processes),'observed_profile_calls':3*(TRIPLETS+WARMUPS),
        'summary':summary,'stored_expanded_bytes':manifest['stored_expanded_bytes'],'native_calls':0,
        'quality_gate':False,'native_T32_admitted':False,'archived_source_executed':False}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
