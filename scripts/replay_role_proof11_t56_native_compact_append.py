"""Reconstruct native compact append bytes, publication, controls and timing."""
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-proof11-t56-native-compact-append'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1548, '5e0ed7b36ecb51e975d757ecde0ebed71589a57ea7809707be500c769f325177')
INITIAL='ad08d1e786f7da13feecf46f6ccfb3d7caa2001a'
ORIGIN='0a9570550ee7177c5c80968d03e0eabb0742ed32'


def replay():
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_proof11_t56_stage_study import parent
    from tests.role_proof11_t56_native_compact_append_reference import study

    need=base.need
    def digest(raw):
        return sha256(raw).hexdigest()

    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_proof11_t56_native_compact_append.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'compact committed replay bootstrap')
        return prior,digest(raw)

    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof11_t56_native_compact_append1.py.txt')

    initial=bootstrap()
    _, packet, pins=load()
    files, builds=packet['observations'],packet['builds']
    objects=helper.GitObjects()
    blobs={}

    def source(collection,prefix,head,count,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        need(identity['head']==head and len(hashes)==count and (mode is None or identity['python_optimized']==mode)
             and set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'compact complete captured Git source '+prefix)
        result={}
        tree=objects.tree(head)
        for name, mark in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:
                blobs[blob]=objects.body(head,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)),
                 'compact exact committed source '+name)
            result[name]=raw
        return result

    captured=source(files,'study',ORIGIN,219,0)
    expected_builds={}
    for number in (1,2):
        for mode in ('fixed','compact','controls'):
            label=f'proof11-t56-append-{mode}-build{number}'
            target='role-proof11-t56-append-'+mode
            code=source(builds,label,INITIAL if number==1 else ORIGIN,73)
            log='logs/'+label
            if number==1 and mode!='fixed':
                failure=helper.decode(builds[label+'/build-failure.json'])
                need(failure['target']==target and failure['returncode']==2 and builds[log+'.exit'].strip()==b'1'
                     and b'warning C4244' in builds[label+'/build.log']
                     and b'virtual_role_cold_compact_frame.hpp' in builds[label+'/build.log']
                     and b'Native exact compilation failed' in builds[log+'.stderr'],
                     'compact original typed fill build failure')
                continue
            raw=builds[label+'/native-exact-build-manifest.json']
            manifest=helper.decode(raw)
            need(manifest['target']==target and manifest['source_sha256']=={n:digest(v) for n,v in code.items()}
                 and builds[log+'.exit'].strip()==b'0' and not builds[log+'.stderr'],'compact successful exact strict build')
            if number==2:
                need(files['study/'+mode+'-native-build.json']==raw and
                     all(captured[name]==value for name,value in code.items()),'compact original build/run linkage')
                expected_builds[mode]=(raw,manifest)

    def current():
        names=closure(('scripts/run_role_proof11_t56_compact_append.py',))
        need(set(names)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*names) and
             all(raw.replace(b'\r\n',b'\n')==captured[name].replace(b'\r\n',b'\n') for name,raw in names.items()),
             'compact current frozen mathematical closure')
        return {name:digest(raw) for name,raw in names.items()}

    math=current()
    processes,_=helper.process_receipts(files)
    seen=[]
    def observe(mode,label,given,flag=None,status=0):
        run='study/'+label
        raw,meta=expected_builds[mode]
        inv=helper.decode(files[run+'-invocation.json'])
        root=PureWindowsPath(inv['cwd']).parent/'proof11-t56-native-compact-append1'
        argv=[meta['executable']]
        if flag:
            argv.append(flag)
        if given is not None:
            argv.append(str(root/(label+'-request.bin')))
            need(files[run+'-request.bin']==given,'compact exact original request')
        argv.append(str(root/(label+'-storage')))
        need(inv['argv']==argv and inv['source_head']==ORIGIN and inv['mode']==mode and
             inv['build_manifest_sha256']==digest(raw) and inv['executable_sha256']==meta['executable_sha256'] and
             inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(given or b'') and
             processes[run]['exit']==status and not files[run+'/request.bin'],'compact actual original invocation')
        seen.append(label)
        prefix=run+'-storage/'
        return files[run+'/stdout.bin'],files[run+'/stderr.bin'],{
            name[len(prefix):]:data for name,data in files.items() if name.startswith(prefix)}

    data,parent_pins,fixture=parent()
    result=study(observe,data,fixture)
    reconstructed={'status':'verified-proof11-t56-native-compact-append','source_head':ORIGIN,
                   'source_files':219,'native_calls':103,**result}
    log='logs/proof11-t56-native-compact-append1'
    need(len(seen)==len(set(seen))==103 and {'study/'+label for label in seen}==set(processes)
         and seen==files[log+'.stdout'].decode().splitlines()
         and files[log+'.exit'].strip()==b'0' and not files[log+'.stderr']
         and helper.decode(files['study/result.json'])==json.loads(json.dumps(reconstructed)),
         'compact independent reconstructed exact study')
    need(bootstrap()==initial and current()==math and load()[2]==pins and parent()[1]==parent_pins,
         'compact immutable evidence, source and numeric parent')
    return {'status':'saved-exact-proof11-t56-native-compact-append-replay-pass',
            'original_native_exits':103,'native_calls_during_replay':0,'first_strict_build_failures':2,
            'study':reconstructed}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
