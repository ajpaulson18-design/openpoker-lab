"""Replay exact fresh_average continuation and matched timing from original native bytes."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-durable-fresh-average-native'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1687,'e5520352c4d78633f5019594903933104aeecfe9008dc76366ebfd94a66bad36')
ORIGIN='7f1cbcefff990de30c9f448494a08b95911390c3'
REPORT='d4c80c144c112cd4a2b048e4e63f544a2d05213b3cee221838617a41a09b26c3'
BENCHMARK_REPORT='ce7c1b6f08f8f1e20cbff885191d364e15788309d04afc09d9481a5e6c6a1e38'
SOURCE_COUNT=252
BENCHMARK_COUNT=259

TARGETS={
    'fresh_average-untimed':('full52-durable-fresh-average-native-build1',82,'role-full52-durable-fresh-average'),
    'fresh_average-timed':('full52-durable-fresh-average-timed-build1',84,'role-full52-durable-fresh-average-timing'),
    'sequential-untimed':('full52-durable-fresh-average-baseline-build1',80,'role-full52-durable-sequential'),
    'sequential-timed':('full52-durable-fresh-average-baseline-timed-build1',82,'role-full52-durable-sequential-timing'),
}


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts import replay_role_full52_sampled_native as historical_full52
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_full52_durable_fresh_average_reference import matrix
    from tests.role_full52_durable_fresh_average_benchmark_reference import matrix as benchmark
    need=base.need

    def digest(raw):
        return sha256(raw).hexdigest()

    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_durable_fresh_average_native.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),
             'fresh_average committed replay')
        return prior,digest(raw)

    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,
            labels=('observations','builds','objects'),packager='package_role_full52_durable_fresh_average_native1.py.txt')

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
             'fresh_average exact original source inventory '+prefix)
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
                 'fresh_average exact captured committed source '+name)
            output[name]=raw
        return output

    capture=sources(files,'normal',SOURCE_COUNT,0)
    need(sources(files,'optimized',SOURCE_COUNT,1)==capture,'fresh_average exact paired original sources')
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
             'fresh_average exact recorded native binary and source link '+key)
        if key=='fresh_average-untimed':
            need(all(v==capture[n] for n,v in built.items()) and
                 all(files[m+'/native-build.json']==raw for m in ('normal','optimized')),
                 'fresh_average correctness matrices use exact matched build')
        identities[key]=native,digest(raw)
        native_sources[key]=built
    # The sequential timed wrapper includes intermediate_timing rather than
    # the sequential untimed translation unit. Authenticate the exact
    # intersection and each explicitly named wrapper delta, not an incorrect
    # subset relation between distinct entry points.
    common_names=set.intersection(*(set(v) for v in native_sources.values()))
    seq_untimed={'scripts/build_role_full52_durable_sequential.py',
                 'tests/native/virtual_role_full52_durable_sequential_probe.cpp'}
    seq_timed={'scripts/build_role_full52_durable_intermediate_timing.py',
               'scripts/build_role_full52_durable_sequential_timing.py',
               'tests/native/virtual_role_full52_durable_intermediate_timing_probe.cpp',
               'tests/native/virtual_role_full52_durable_sequential_timing_probe.cpp'}
    expected_wrappers={
        'sequential-untimed':seq_untimed,
        'sequential-timed':seq_timed,
        'fresh_average-untimed':seq_untimed|{'scripts/build_role_full52_durable_fresh_average.py',
            'tests/native/virtual_role_full52_durable_fresh_average_probe.cpp'},
        'fresh_average-timed':seq_timed|{'scripts/build_role_full52_durable_fresh_average_timing.py',
            'tests/native/virtual_role_full52_durable_fresh_average_timing_probe.cpp'},
    }
    core=native_sources['sequential-untimed']
    need(len(common_names)==78,'fresh_average exact common native source inventory')
    for key,built in native_sources.items():
        need(set(built)-common_names==expected_wrappers[key] and
             all(core[n]==built[n] for n in common_names),
             'fresh_average exact common source and named entry point delta '+key)
    common=identities['sequential-untimed'][0]
    for key,(native,_) in identities.items():
        for name in ('compiler','compiler_sha256','compiler_version','contract','dependency_archive_sha256',
                     'dependency_commit','dependency_headers','dependency_manifest_sha256','license','platform',
                     'scope','system_build_inputs','toolchain_environment'):
            need(native[name]==common[name],'fresh_average same build environment '+key+' '+name)
        include='/I'+str(PureWindowsPath(native['executable']).parent/'boost-include')
        need(native['flags'][-1]==include and native['flags'][:-1]==common['flags'][:-1],
             'fresh_average same compiler optimization flags '+key)

    def current():
        combined={}
        for module,code in (
            ('scripts/run_role_full52_durable_fresh_average.py',capture),
            ('scripts/run_role_full52_durable_fresh_average_benchmark.py',timing_capture)):
            names=closure((module,))
            need(set(names)<=set(code) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
                 and all(v.replace(b'\r\n',b'\n')==code[n].replace(b'\r\n',b'\n') for n,v in names.items()),
                 'fresh_average exact committed current math '+module)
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
             'fresh_average exact original invocation and observed exit '+run)
        receipt=helper.decode(files[run+'/process.json'])
        initial,final=members(run+'-before/'),members(run+'-after/')
        need(initial==prior and final==members(run+'-storage/'),
             'fresh_average exact before/after and final storage '+run)
        expected.add(run)
        labels.append(label)
        return files[run+'/stdout.bin'],files[run+'/stderr.bin'],final,receipt

    results=[]
    for variant in ('normal','optimized'):
        folder='full52-durable-fresh-average-native-'+variant+'1'
        labels=[]
        def observe(label,given,prior,status):
            raw,err,after,receipt=observe_case(variant,folder,label,given,prior,status,'fresh_average-untimed',labels)
            return raw,err,after,receipt['returncode']
        result={'source_head':ORIGIN,'source_files':SOURCE_COUNT,**matrix(observe)}
        raw=files[variant+'/result.json']
        log='logs/'+folder
        need(len(labels)==len(set(labels))==9 and raw==encode(result) and digest(raw)==REPORT and
             files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'] and
             labels==files[log+'.stdout'].decode().splitlines(),'fresh_average exact original matrix '+variant)
        results.append(result)
    labels=[]
    folder='full52-durable-fresh-average-benchmark-normal1'
    def observe_benchmark(label,given,prior,mode,timed):
        return observe_case('benchmark',folder,label,given,prior,0,mode+('-timed' if timed else '-untimed'),labels)
    measured={'source_head':ORIGIN,'source_files':BENCHMARK_COUNT,**benchmark(observe_benchmark)}
    raw=files['benchmark/result.json']
    log='logs/'+folder
    need(len(expected)==66 and expected==set(processes) and len(labels)==len(set(labels))==48 and
         raw==encode(measured) and digest(raw)==BENCHMARK_REPORT and results[0]==results[1] and
         files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'] and
         labels==files[log+'.stdout'].decode().splitlines(),
         'fresh_average exact measured result, all actual exits and paired matrix')
    need(bootstrap()==before and current()==math and load()[2]==pins,'fresh_average immutable source and evidence')
    return {'status':'saved-exact-full52-durable-fresh-average-native-replay-pass',
            'original_correctness_native_exits':18,'original_benchmark_native_exits':48,
            'native_calls_during_replay':0,'stored_expanded_bytes':manifest['stored_expanded_bytes'],
            'correctness':results[0],'benchmark':measured}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
