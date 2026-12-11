"""Reconstruct the native shared-cache addressed page-log matrix from saved exact process evidence."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-addressed-page-log-native'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1724,'b123614f496ecac3f8f56ff49b7ce5d4f44db420e54676ca6f21d11e34556611')
ORIGIN='108f6b46fc0615cedc083eb222a874a3b210e840'
REPORT='e8ae5841b4c0774efc014bb53a256e24b7fd3abcea7418fb1a017f663ff1499a'
SOURCE_COUNT=203
BUILD='addressed-page-log-native-build1'
TARGET='role-addressed-page-log'


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.replay_role_full52_sampled_native import MIXED
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from scripts import build_role_addressed_page_log as builder
    from tests.role_addressed_page_log_native_reference import matrix,inventory
    need=base.need

    def digest(raw):
        return sha256(raw).hexdigest()

    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_addressed_page_log_native.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),
             'addressed page log exact committed replay')
        return prior,digest(raw)

    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_addressed_page_log_native1.py.txt')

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
             'addressed page log exact original source inventory '+prefix)
        output={}
        for name,mark in hashes.items():
            raw=collection[root+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'addressed page log exact captured committed source '+name)
            output[name]=raw
        return output

    capture=sources(files,'normal',SOURCE_COUNT,0)
    need(sources(files,'optimized',SOURCE_COUNT,1)==capture,'addressed page log paired original source bytes')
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
         'addressed page log authenticated original exact strict native build and source link')

    def current():
        names=closure(('scripts/run_role_addressed_page_log_native.py',))
        names.update({n:(ROOT/n).read_bytes() for n in (*builder.SOURCES,*builder.DEPENDENCIES)})
        # The saved build's exact page owner was authenticated above.
        # The current owner additionally supports a separate packed-frame mode.
        need(set(names)==set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names) and
             all((v==capture[n] if n.endswith('.zip') else v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n'))
                 for n,v in names.items() if n!='native/virtual_role_addressed_page_log.hpp'),
             'addressed page log exact committed current math and native closure')
        return {n:digest(v) for n,v in names.items()}

    def members(prefix):
        return {n[len(prefix):]:v for n,v in files.items() if n.startswith(prefix)}

    math=current()
    processes,_=helper.process_receipts(files)
    seen=set()
    results=[]
    for mode in ('normal','optimized'):
        folder='addressed-page-log-native-'+mode+'1'
        labels=[]
        def observe(label,given,prior,initial,status):
            run=mode+'/'+label
            inv=helper.decode(files[run+'-invocation.json'])
            root=PureWindowsPath(inv['cwd']).parent/folder
            need(inv['argv']==[native['executable'],str(root/(label+'-request.bin')),
                 str(root/(label+'-storage')/'prior'),str(root/(label+'-storage')/'staging')] and
                 inv['source_head']==ORIGIN and inv['build_manifest_sha256']==digest(build) and
                 inv['executable_sha256']==native['executable_sha256'] and
                 inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(given) and
                 inv['initial_prior']==inventory(prior) and inv['initial_stage']==inventory(initial) and
                 given==files[run+'-request.bin'] and not files[run+'/request.bin'] and
                 run not in seen and processes[run]['exit']==status,
                 'addressed page log exact original invocation and observed terminal exit '+run)
            original=members(run+'-prior-before/');after=members(run+'-prior-after/')
            initial_stage=members(run+'-stage-before/')
            final_stage=members(run+'-stage-after/')
            receipt=helper.decode(files[run+'-storage-result.json'])
            need(original==prior==after==members(run+'-storage/prior/') and
                 initial_stage==({} if initial is None else initial) and
                 final_stage==members(run+'-storage/staging/') and
                 receipt['prior_directory_present'] is True and receipt['final_prior']==inventory(after),
                 'addressed page log all exact initial/final original scratch bytes '+run)
            if not receipt['stage_directory_present']:
                need(not final_stage and receipt['final_stage'] is None,'addressed page log exact absence of stage '+run)
                final_stage=None
            else:
                need(receipt['stage_directory_present'] is True and receipt['final_stage']==inventory(final_stage),
                     'addressed page log exact present staged object inventory '+run)
            seen.add(run);labels.append(label)
            return files[run+'/stdout.bin'],files[run+'/stderr.bin'],after,final_stage,status
        result={'source_head':ORIGIN,'source_files':SOURCE_COUNT,**matrix(observe)}
        raw=files[mode+'/result.json'];log='logs/'+folder
        need(len(labels)==len(set(labels))==24 and raw==encode(result) and digest(raw)==REPORT and
             files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'] and
             labels==files[log+'.stdout'].decode().splitlines(),'addressed page log exact original full matrix '+mode)
        results.append(result)
    need(len(seen)==48 and seen==set(processes) and results[0]==results[1] and
         all(files[f'exploratory-build{i}/build.exit'].strip()==b'0' and not files[f'exploratory-build{i}/build.stderr'] for i in (1,2)),
         'addressed page log all actual original matrix exits and preserved exploratory strict compiler output')
    need(bootstrap()==before and current()==math and load()[2]==pins,'addressed page log exact immutable source and packet')
    return {'status':'saved-exact-native-addressed-page-log-replay-pass',
            'original_native_exits':48,'native_calls_during_replay':0,
            'stored_expanded_bytes':manifest['stored_expanded_bytes'],'correctness':results[0]}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
