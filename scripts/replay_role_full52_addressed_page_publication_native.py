"""Reconstruct the native addressed-page publication, recovery and process-lock matrix from saved exact process evidence."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-addressed-page-publication-native'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1839,'635beb287dfef1ce56c33cade8b645ff09f4326fe183f1e03a74cb8186bae2c4')
ORIGIN='96ea89de43c7feeb6e59dbc9ae4afa6173c7b4b2'
REPORT='1980ce6a406b9936e8e8e560d48c79ca5a0f49f8115eac15e3c1561e96ab20aa'
SOURCE_COUNT=210
BUILD='addressed-page-publisher-native-build1'
TARGET='role-addressed-page-publish'


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.replay_role_full52_sampled_native import MIXED
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from scripts import build_role_addressed_page_publish as builder
    from tests.role_addressed_page_publication_reference import matrix,inventory
    need=base.need

    def digest(raw):
        return sha256(raw).hexdigest()

    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_addressed_page_publication_native.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),
             'addressed publisher exact committed replay')
        return prior,digest(raw)

    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_addressed_page_publication_native1.py.txt')

    before=bootstrap()
    manifest,packet,pins=load()
    files,builds=packet['observations'],packet['builds']
    objects=helper.GitObjects()
    tree=objects.tree(ORIGIN)
    blobs={}

    def sources(collection,prefix,count,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256'];root=prefix+'/source/'
        need(identity['head']==ORIGIN and len(hashes)==count and
             (mode is None or identity['python_optimized']==mode) and
             set(hashes)==set(identity['committed_blobs'])=={n[len(root):] for n in collection if n.startswith(root)},
             'addressed publisher exact original source inventory '+prefix)
        output={}
        for name,mark in hashes.items():
            raw=collection[root+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'addressed publisher exact captured committed source '+name)
            output[name]=raw
        return output

    capture=sources(files,'normal',SOURCE_COUNT,0)
    need(sources(files,'optimized',SOURCE_COUNT,1)==capture,'addressed publisher paired original source bytes')
    native_sources=sources(builds,BUILD,len(builder.SOURCES)+len(builder.DEPENDENCIES))
    build=builds[BUILD+'/native-exact-build-manifest.json']
    native=helper.decode(build)
    need(set(native_sources)==set(builder.SOURCES)|set(builder.DEPENDENCIES) and
         native['target']==TARGET and native['source_sha256']=={n:digest(v) for n,v in native_sources.items()} and
         all(v==capture[n] for n,v in native_sources.items()) and
         all(files[m+'/native-build.json']==build for m in ('normal','optimized')) and
         builds['logs/'+BUILD+'.exit'].strip()==b'0' and not builds['logs/'+BUILD+'.stderr'] and
         native['flags'][:-1]==['/nologo','/std:c++20','/O2','/W4','/WX','/EHsc','/MT','/fp:strict','/DBOOST_MP_STANDALONE'] and
         native['flags'][-1]=='/I'+str(PureWindowsPath(native['executable']).parent/'boost-include'),
         'addressed publisher authenticated original exact strict native build and source link')

    def current():
        names=closure(('scripts/run_role_addressed_page_publish.py',))
        names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
        # The saved page owner was authenticated above. The current owner
        # adds the packed-frame mode and its saved replay separates that change
        # from the historical build. The parent packet pins remain enforced.
        evolved={'native/virtual_role_addressed_page_log.hpp','scripts/replay_role_full52_addressed_page_log_native.py'}
        need(set(names)==set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names) and
             all((v==capture[n] if n.endswith('.zip') else v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n'))
                 for n,v in names.items() if n not in evolved),
             'addressed publisher exact committed current math and native closure')
        return {n:digest(v) for n,v in names.items()}

    def members(prefix):
        return {n[len(prefix):]:v for n,v in files.items() if n.startswith(prefix)}

    math=current()
    processes,_=helper.process_receipts(files)
    seen=set();holders=set();results=[]
    for mode in ('normal','optimized'):
        folder='addressed-page-publisher-native-'+mode+'1'
        labels=[];retained={}

        def invocation(label,fixture,given,stdin):
            run=mode+'/'+label
            inv=helper.decode(files[run+'-invocation.json'])
            root=PureWindowsPath(inv['cwd']).parent/folder
            need(inv['argv']==[native['executable'],str(root/(label+'-request.bin')),
                 str(root/'states'/fixture)] and inv['source_head']==ORIGIN and
                 inv['build_manifest_sha256']==digest(build) and inv['executable_sha256']==native['executable_sha256'] and
                 inv['stdin_bytes']==len(stdin) and inv['stdin_sha256']==digest(stdin) and inv['automatic_retries']==0 and
                 inv['request_sha256']==digest(given) and given==files[run+'-request.bin'] and
                 files[run+'/request.bin']==stdin,
                 'addressed publisher exact original process invocation '+run)
            return run

        def observe(label,fixture,given,prior,status):
            run=invocation(label,fixture,given,b'')
            need(run not in seen and processes[run]['exit']==status and
                 members(run+'-before/')==prior and (fixture not in retained or retained[fixture]==prior),
                 'addressed publisher exact observed terminal exit and same-directory prior '+run)
            after=members(run+'-after/')
            seen.add(run);labels.append(label);retained[fixture]=after
            return files[run+'/stdout.bin'],files[run+'/stderr.bin'],after,status

        def lock_observe(label,prior,hold_request,contender_request):
            base=mode+'/'+label
            holder=invocation(label+'-holder',label,hold_request,b'R')
            contender=invocation(label+'-contender',label,contender_request,b'')
            need(holder not in holders and contender not in seen and
                 members(base+'-before/')==prior and label not in retained,
                 'addressed publisher exact original isolated contention state')
            raw=files[holder+'/stdout.bin'];err=files[holder+'/stderr.bin']
            receipt=helper.decode(files[holder+'/holder-receipt.json'])
            ready=raw[:receipt['ready_bytes']]
            need(receipt['status']=='exited' and receipt['actual_exit_observed'] is True and
                 receipt['returncode']==0 and receipt['automatic_retries']==0 and not receipt['forced_termination'] and
                 receipt['holder_live_before_contender'] is True and receipt['holder_live_after_contender'] is True and
                 not receipt['failures'] and not err and raw.splitlines()==[b'OPL_LOCK_READY',b'OPL_LOCK_RELEASED'] and
                 ready.splitlines()==[b'OPL_LOCK_READY'] and receipt['ready_sha256']==digest(ready) and
                 receipt['release_request_sha256']==digest(b'R') and receipt['stdout_bytes']==len(raw) and
                 receipt['stdout_sha256']==digest(raw) and receipt['stderr_bytes']==len(err) and
                 receipt['stderr_sha256']==digest(err) and processes[contender]['exit']==2 and
                 not files[contender+'/stdout.bin'] and
                 files[contender+'/stderr.bin'].splitlines()==[b'addressed publisher writer lock busy'],
                 'addressed publisher actual simultaneous live holder/contender process evidence')
            after=members(base+'-after/')
            need(after==prior,'addressed publisher exact immutable contention state')
            holders.add(holder);seen.add(contender);labels.extend((label+'-holder',label+'-contender'));retained[label]=after
            return after

        result={'source_head':ORIGIN,'source_files':SOURCE_COUNT,**matrix(observe,lock_observe)}
        raw=files[mode+'/result.json'];log='logs/'+folder
        need(len(labels)==len(set(labels))==98 and raw==encode(result) and digest(raw)==REPORT and
             files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'] and
             labels==files[log+'.stdout'].decode().splitlines() and
             all(members(mode+'/states/'+fixture+'/')==data for fixture,data in retained.items()),
             'addressed publisher exact original full matrix and preserved final actual fixtures '+mode)
        results.append(result)
    need(len(seen)==194 and seen==set(processes) and len(holders)==2 and
         holders=={n[:-len('/holder-receipt.json')] for n in files if n.endswith('/holder-receipt.json') and n.startswith(('normal/','optimized/'))}
         and results[0]==results[1] and all(files[f'exploratory-build{i}/build.exit'].strip()==b'0' and
         not files[f'exploratory-build{i}/build.stderr'] for i in (1,2)),
         'addressed publisher all actual original regular/holder exits and preserved exploratory strict compiler result')
    need(bootstrap()==before and current()==math and load()[2]==pins,'addressed publisher exact immutable source and packet')
    return {'status':'saved-exact-native-addressed-page-publication-replay-pass',
            'original_native_exits':196,'native_calls_during_replay':0,
            'stored_expanded_bytes':manifest['stored_expanded_bytes'],'correctness':results[0]}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
