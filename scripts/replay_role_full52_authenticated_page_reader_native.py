"""Reconstruct the native authenticated page-reader matrix from saved exact process evidence."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-authenticated-page-reader-native'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1710,'f5cff730dbf2660ed7013d41c2c2f6c0d9069487fd5b2e500bb00d3963cd70c6')
ORIGIN='fdedb5b889e067a0e385a9f98ce01f756856d620'
REPORT='44ffeec41335de51bdf14ca77d06e879c5b0de903cb79a1f15e0619ed826d703'
SOURCE_COUNT=197
BUILD='authenticated-page-reader-native-build1'
TARGET='role-authenticated-page-reader'


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.replay_role_full52_sampled_native import MIXED
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from scripts import build_role_authenticated_page_reader as builder
    from tests.role_authenticated_page_reader_reference import matrix
    need=base.need

    def digest(raw):
        return sha256(raw).hexdigest()

    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_authenticated_page_reader_native.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),
             'page reader exact committed replay')
        return prior,digest(raw)

    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_authenticated_page_reader_native1.py.txt')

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
             'page reader exact original source inventory '+prefix)
        output={}
        for name,mark in hashes.items():
            raw=collection[root+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'page reader exact captured committed source '+name)
            output[name]=raw
        return output

    capture=sources(files,'normal',SOURCE_COUNT,0)
    need(sources(files,'optimized',SOURCE_COUNT,1)==capture,'page reader paired original source bytes')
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
         'page reader authenticated original exact strict native build and source link')

    def current():
        names=closure(('scripts/run_role_authenticated_page_reader.py',))
        names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
        need(set(names)==set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names) and
             all((v==capture[n] if n.endswith('.zip') else v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n')) for n,v in names.items()),
             'page reader exact committed current math and native closure')
        return {n:digest(v) for n,v in names.items()}

    def members(prefix):
        return {n[len(prefix):]:v for n,v in files.items() if n.startswith(prefix)}

    math=current()
    processes,_=helper.process_receipts(files)
    seen=set()
    results=[]
    for mode in ('normal','optimized'):
        folder='authenticated-page-reader-native-'+mode+'1'
        labels=[]
        def observe(label,given,prior,status):
            run=mode+'/'+label
            inv=helper.decode(files[run+'-invocation.json'])
            root=PureWindowsPath(inv['cwd']).parent/folder
            need(inv['argv']==[native['executable'],str(root/(label+'-request.bin')),str(root/(label+'-storage'))] and
                 inv['source_head']==ORIGIN and inv['build_manifest_sha256']==digest(build) and
                 inv['executable_sha256']==native['executable_sha256'] and
                 inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(given) and
                 given==files[run+'-request.bin'] and not files[run+'/request.bin'] and
                 run not in seen and processes[run]['exit']==status,
                 'page reader exact original invocation and observed terminal exit '+run)
            initial,final=members(run+'-before/'),members(run+'-after/')
            inventory=helper.decode(files[run+'-scratch-inventory.json'])
            need(initial==prior==final and
                 inventory['members']=={n:{'bytes':len(v),'sha256':digest(v)} for n,v in final.items()},
                 'page reader immutable original and final scratch path/byte inventory '+run)
            seen.add(run);labels.append(label)
            return files[run+'/stdout.bin'],files[run+'/stderr.bin'],final,status
        result={'source_head':ORIGIN,'source_files':SOURCE_COUNT,**matrix(observe)}
        raw=files[mode+'/result.json'];log='logs/'+folder
        need(len(labels)==len(set(labels))==18 and raw==encode(result) and digest(raw)==REPORT and
             files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'] and
             labels==files[log+'.stdout'].decode().splitlines(),'page reader exact original full matrix '+mode)
        results.append(result)
    need(len(seen)==36 and seen==set(processes) and results[0]==results[1] and
         files['exploratory-build1/build.exit'].strip()==b'2' and
         b'error C2668' in files['exploratory-build1/build.stdout'],
         'page reader all actual original matrix exits and preserved first compiler refusal')
    need(bootstrap()==before and current()==math and load()[2]==pins,'page reader exact immutable source and packet')
    return {'status':'saved-exact-native-authenticated-page-reader-replay-pass',
            'original_native_exits':36,'native_calls_during_replay':0,
            'stored_expanded_bytes':manifest['stored_expanded_bytes'],'correctness':results[0]}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
