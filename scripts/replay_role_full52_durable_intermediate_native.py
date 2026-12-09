"""Replay exact intermediate continuation and matched timing from original native bytes."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-durable-intermediate-native'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1726,'d31e15c1e64ee5538a4f744f358fb73ebb36b1f0c07986a3ec2ed6a09a435f9b')
ORIGIN='ab3c4bad34889a98fb1116dfc81179dd3f084da2'
REPORT='6f92253774c6d9e7bdc0fe40ce584097676e1fb2ac0657ba03ba0009f5230d79'
BENCHMARK_REPORT='cf196579c71ee143ebdada909228e488540742547d99690a80279c40050a7a00'
SOURCE_COUNT=246
BENCHMARK_COUNT=251

TARGETS={
    'intermediate-untimed':('full52-durable-intermediate-native-build1',78,'role-full52-durable-intermediate'),
    'intermediate-timed':('full52-durable-intermediate-timed-build1',80,'role-full52-durable-intermediate-timing'),
    'terminal-untimed':('full52-durable-intermediate-terminal-build1',76,'role-full52-durable-training'),
    'terminal-timed':('full52-durable-intermediate-terminal-timed-build1',78,'role-full52-durable-training-timing'),
}


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts import replay_role_full52_sampled_native as historical_full52
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_full52_durable_intermediate_reference import matrix
    from tests.role_full52_durable_intermediate_benchmark_reference import matrix as benchmark
    need=base.need

    def digest(raw):
        return sha256(raw).hexdigest()

    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_durable_intermediate_native.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),
             'intermediate committed replay')
        return prior,digest(raw)

    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,
            labels=('observations','builds','objects'),packager='package_role_full52_durable_intermediate_native1.py.txt')

    before=bootstrap()
    manifest,packet,pins=load()
    files,builds=packet['observations'],packet['builds']
    objects=helper.GitObjects()
    tree=objects.tree(ORIGIN)
    blobs={}

    def sources(collection,prefix,count,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        root=prefix+'/source/'
        need(identity['head']==ORIGIN and len(hashes)==count and
             (mode is None or identity['python_optimized']==mode) and
             set(hashes)==set(identity['committed_blobs'])=={n[len(root):] for n in collection if n.startswith(root)},
             'intermediate exact original source inventory '+prefix)
        output={}
        for name,mark in hashes.items():
            raw=collection[root+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:
                blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                 or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                 or (historical_full52.MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'intermediate exact captured committed source '+name)
            output[name]=raw
        return output

    capture=sources(files,'normal',SOURCE_COUNT,0)
    need(sources(files,'optimized',SOURCE_COUNT,1)==capture,'intermediate exact paired original sources')
    timing_capture=sources(files,'benchmark',BENCHMARK_COUNT,0)
    identities={}
    native_sources={}
    for key,(name,count,target) in TARGETS.items():
        built=sources(builds,name,count)
        raw=builds[name+'/native-exact-build-manifest.json']
        native=helper.decode(raw)
        need(native['target']==target and native['source_sha256']=={n:digest(v) for n,v in built.items()} and
             all(v==timing_capture[n] for n,v in built.items()) and
             builds['logs/'+name+'.exit'].strip()==b'0' and not builds['logs/'+name+'.stderr'] and
             files['benchmark/'+key+'-native-build.json']==raw,
             'intermediate exact recorded native binary and source link '+key)
        if key=='intermediate-untimed':
            need(all(v==capture[n] for n,v in built.items()) and
                 all(files[m+'/native-build.json']==raw for m in ('normal','optimized')),
                 'intermediate correctness matrices use exact matched build')
        identities[key]=native,digest(raw)
        native_sources[key]=built
    core=native_sources['terminal-untimed']
    for key,built in native_sources.items():
        need(set(core)<=set(built) and all(v==built[n] for n,v in core.items()),
             'intermediate same native trainer core '+key)
    common=identities['terminal-untimed'][0]
    for key,(native,_) in identities.items():
        for name in ('compiler','compiler_sha256','compiler_version','contract','dependency_archive_sha256',
                     'dependency_commit','dependency_headers','dependency_manifest_sha256','license','platform',
                     'scope','system_build_inputs','toolchain_environment'):
            need(native[name]==common[name],'intermediate same build environment '+key+' '+name)
        include='/I'+str(PureWindowsPath(native['executable']).parent/'boost-include')
        need(native['flags'][-1]==include and native['flags'][:-1]==common['flags'][:-1],
             'intermediate same compiler optimization flags '+key)

    def current():
        combined={}
        for module,code in (
            ('scripts/run_role_full52_durable_intermediate.py',capture),
            ('scripts/run_role_full52_durable_intermediate_benchmark.py',timing_capture)):
            names=closure((module,))
            need(set(names)<=set(code) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
                 and all(v.replace(b'\r\n',b'\n')==code[n].replace(b'\r\n',b'\n') for n,v in names.items()),
                 'intermediate exact committed current math '+module)
            combined.update({n:digest(v) for n,v in names.items()})
        return combined

    def members(prefix):
        return {n[len(prefix):]:v for n,v in files.items() if n.startswith(prefix)}

    math=current()
    processes,_=helper.process_receipts(files)
    expected=set()

    def observe_case(variant,folder,label,given,prior,status,key,labels):
        run=variant+'/'+label
        native,mark=identities[key]
        inv=helper.decode(files[run+'-invocation.json'])
        root=PureWindowsPath(inv['cwd']).parent/folder
        need(inv['argv']==[native['executable'],str(root/(label+'-request.bin')),str(root/(label+'-storage'))] and
             inv['source_head']==ORIGIN and inv['build_manifest_sha256']==mark and
             inv['executable_sha256']==native['executable_sha256'] and
             inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(given) and
             given==files[run+'-request.bin'] and not files[run+'/request.bin'] and
             run not in expected and processes[run]['exit']==status,
             'intermediate exact original invocation and observed exit '+run)
        receipt=helper.decode(files[run+'/process.json'])
        initial,final=members(run+'-before/'),members(run+'-after/')
        need(initial==prior and final==members(run+'-storage/'),
             'intermediate exact before/after and final storage '+run)
        expected.add(run)
        labels.append(label)
        return files[run+'/stdout.bin'],files[run+'/stderr.bin'],final,receipt

    results=[]
    for variant in ('normal','optimized'):
        folder='full52-durable-intermediate-native-'+variant+'1'
        labels=[]
        def observe(label,given,prior,status):
            raw,err,after,receipt=observe_case(variant,folder,label,given,prior,status,'intermediate-untimed',labels)
            return raw,err,after,receipt['returncode']
        result={'source_head':ORIGIN,'source_files':SOURCE_COUNT,**matrix(observe)}
        raw=files[variant+'/result.json']
        log='logs/'+folder
        need(len(labels)==len(set(labels))==7 and raw==encode(result) and digest(raw)==REPORT and
             files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'] and
             labels==files[log+'.stdout'].decode().splitlines(),'intermediate exact original matrix '+variant)
        results.append(result)
    labels=[]
    folder='full52-durable-intermediate-benchmark-normal1'
    def observe_benchmark(label,given,prior,mode,timed):
        return observe_case('benchmark',folder,label,given,prior,0,mode+('-timed' if timed else '-untimed'),labels)
    measured={'source_head':ORIGIN,'source_files':BENCHMARK_COUNT,**benchmark(observe_benchmark)}
    raw=files['benchmark/result.json']
    log='logs/'+folder
    need(len(expected)==62 and expected==set(processes) and len(labels)==len(set(labels))==48 and
         raw==encode(measured) and digest(raw)==BENCHMARK_REPORT and results[0]==results[1] and
         files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'] and
         labels==files[log+'.stdout'].decode().splitlines(),
         'intermediate exact measured result, all actual exits and paired matrix')
    need(bootstrap()==before and current()==math and load()[2]==pins,'intermediate immutable source and evidence')
    return {'status':'saved-exact-full52-durable-intermediate-native-replay-pass',
            'original_correctness_native_exits':14,'original_benchmark_native_exits':48,
            'native_calls_during_replay':0,'stored_expanded_bytes':manifest['stored_expanded_bytes'],
            'correctness':results[0],'benchmark':measured}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
