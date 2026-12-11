"""Authenticate and independently reconstruct both native shared-read matrices."""
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-proof11-t56-native-shared-reads'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1517, '7dab7be0540ba9e9f3cfad0fed021a89b572eb1e664de891d2881a0e78861c85')
ORIGIN='5931671da97b1dfc377ce67625d62e8fac171fe7'


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_proof11_t56_stage_study import parent
    from tests.role_proof11_t56_native_shared_reads_reference import matrix

    need=base.need
    def digest(raw): return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_proof11_t56_native_shared_reads.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'shared read committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof11_t56_native_shared_reads1.py.txt')

    before=bootstrap()
    _,packet,pins=load()
    files,builds=packet['observations'],packet['builds']
    objects=helper.GitObjects()
    tree=objects.tree(ORIGIN)
    blobs={}
    def source(collection,prefix,count,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        need(identity['head']==ORIGIN and len(hashes)==count and (mode is None or identity['python_optimized']==mode)
             and set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'shared read complete captured source '+prefix)
        result={}
        for name,mark in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:
                blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)),
                 'shared read exact committed source '+name)
            result[name]=raw
        return result
    capture=source(files,'normal',220,0)
    need(source(files,'optimized',220,1)==capture,'shared read exact paired sources')
    build_data={}
    for mode in ('trainer','controls'):
        name='proof11-t56-shared-reads-'+mode+'-build1'
        code=source(builds,name,73)
        raw=builds[name+'/native-exact-build-manifest.json']
        manifest=helper.decode(raw)
        need(manifest['target']=='role-proof11-t56-shared-reads-'+mode and
             manifest['source_sha256']=={n:digest(v) for n,v in code.items()} and
             all(value==capture[n] for n,value in code.items()) and
             builds['logs/'+name+'.exit'].strip()==b'0' and not builds['logs/'+name+'.stderr'] and
             all(files[m+'/'+mode+'-native-build.json']==raw for m in ('normal','optimized')),
             'shared read exact native build and original run linkage')
        build_data[mode]=raw,manifest

    def current():
        names=closure(('scripts/run_role_proof11_t56_shared_reads.py',))
        need(set(names)<=set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all(v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'shared read current exact math source closure')
        return {n:digest(v) for n,v in names.items()}

    math=current()
    data,parent_pins,fixture=parent()
    processes,_=helper.process_receipts(files)
    expected_processes=set()
    reports=[]
    for variant in ('normal','optimized'):
        labels=[]
        def observe(mode,label,given,flag=None,status=0):
            run=variant+'/'+label
            raw,meta=build_data[mode]
            inv=helper.decode(files[run+'-invocation.json'])
            root=PureWindowsPath(inv['cwd']).parent/('proof11-t56-native-shared-reads-'+variant+'1')
            argv=[meta['executable']]
            if flag: argv.append(flag)
            if given is not None:
                argv.append(str(root/(label+'-request.bin')))
                need(files[run+'-request.bin']==given,'shared read exact original request')
            argv.append(str(root/(label+'-storage')))
            need(inv['argv']==argv and inv['source_head']==ORIGIN and inv['mode']==mode and
                 inv['build_manifest_sha256']==digest(raw) and inv['executable_sha256']==meta['executable_sha256'] and
                 inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(given or b'') and
                 processes[run]['exit']==status and not files[run+'/request.bin'],'shared read actual invocation exit')
            labels.append(label)
            expected_processes.add(run)
            prefix=run+'-storage/'
            return files[run+'/stdout.bin'],files[run+'/stderr.bin'],{
                name[len(prefix):]:body for name,body in files.items() if name.startswith(prefix)}
        result={'status':'verified-native-t56-shared-read-reservation','source_head':ORIGIN,
                'source_files':220,'native_calls':17,**matrix(observe,data,fixture)}
        log='logs/proof11-t56-native-shared-reads-'+variant+'1'
        need(len(labels)==len(set(labels))==17 and labels==files[log+'.stdout'].decode().splitlines()
             and files[log+'.exit'].strip()==b'0' and not files[log+'.stderr']
             and helper.decode(files[variant+'/result.json'])==json.loads(json.dumps(result)),
             'shared read independent original matrix report')
        reports.append(result)
    need(len(expected_processes)==34 and expected_processes==set(processes) and reports[0]==reports[1] and
         bootstrap()==before and current()==math and load()[2]==pins and parent()[1]==parent_pins,
         'shared read immutable paired evidence and numerical source')
    return {'status':'saved-exact-native-t56-shared-read-replay-pass','original_native_exits':34,
            'native_calls_during_replay':0,'study':reports[0]}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
