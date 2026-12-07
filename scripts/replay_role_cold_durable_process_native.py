"""Replay the two independently authenticated cold continuation process matrices."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-cold-durable-process-native'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1622,'6bc5b0aabd26bb638f17761c641f0562e7fd2f35b7de3c87c23ae431ba85816b')
ORIGIN='aa61bc3580bf653434a0170b79895f2fe7220a98'
REPORT='3463b591a68a862c9282ee3e3fbb372a842dd3772c3803c14d782cf8803eb300'
SOURCE_COUNT=90
BUILD_SOURCE_COUNT=10


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts import replay_role_full52_sampled_native as historical_full52
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_cold_durable_process_reference import cases,report,verify
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_cold_durable_process_native.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name)
             and digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),
             'cold process committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_cold_durable_process_native1.py.txt')

    before=bootstrap()
    _,packet,pins=load()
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
             'cold process exact source inventory '+prefix)
        output={}
        for name,mark in hashes.items():
            raw=collection[root+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (historical_full52.MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'cold process exact committed source '+name)
            output[name]=raw
        return output

    capture=sources(files,'normal',SOURCE_COUNT,0)
    need(sources(files,'optimized',SOURCE_COUNT,1)==capture,'cold process original matching source closures')
    build_name='cold-durable-process-native-build1'
    built=sources(builds,build_name,BUILD_SOURCE_COUNT)
    native_raw=builds[build_name+'/native-exact-build-manifest.json']
    native=helper.decode(native_raw)
    need(native['target']=='role-cold-durable-process' and
         native['source_sha256']=={n:digest(v) for n,v in built.items()} and
         all(v==capture[n] for n,v in built.items()) and builds['logs/'+build_name+'.exit'].strip()==b'0' and
         not builds['logs/'+build_name+'.stderr'] and
         all(files[m+'/native-build.json']==native_raw for m in ('normal','optimized')),
         'cold process exact native build and original matrix source link')

    def current():
        names=closure(('scripts/run_role_cold_durable_process.py',))
        need(set(names)<=set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all(v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'cold process current complete Python math source')
        return {n:digest(v) for n,v in names.items()}

    def members(prefix):
        return {k[len(prefix):]:v for k,v in files.items() if k.startswith(prefix)}

    math=current()
    processes,_=helper.process_receipts(files)
    expected_processes=set();reports=[]
    planned=cases()
    for variant in ('normal','optimized'):
        folder='cold-durable-process-native-'+variant+'1'
        observations=[]
        for spec in planned:
            name=spec['name']
            run=variant+'/'+name
            inv=helper.decode(files[run+'-invocation.json'])
            root=PureWindowsPath(inv['cwd']).parent/folder
            scratch='storage' if spec['shared_backing'] else name+'-storage'
            argv=[native['executable'],spec['mode'],str(root/scratch)]
            if spec['trusted_digest'] is not None:argv.append(spec['trusted_digest'])
            need(inv['argv']==argv and inv['source_head']==ORIGIN and
                 inv['build_manifest_sha256']==digest(native_raw) and inv['executable_sha256']==native['executable_sha256']
                 and inv['stdin_bytes']==inv['automatic_retries']==0 and processes[run]['exit']==spec['exit']
                 and not files[run+'/request.bin'],'cold process exact original invocation and observed exit '+name)
            expected_processes.add(run)
            initial=members(run+'-before/')
            final=members(run+'-after/')
            observations.append(verify(name,files[run+'/stdout.bin'],files[run+'/stderr.bin'],
                                       initial,final,processes[run]['exit']))
            if not spec['shared_backing']:
                need(members(run+'-storage/')==final,'cold process exact isolated final backing '+name)
        need(members(variant+'/storage/')==planned[-1]['after'],
             'cold process exact shared final backing and original manifest')
        result={'source_head':ORIGIN,'source_files':SOURCE_COUNT,**report(observations)}
        raw=encode(result)
        log='logs/'+folder
        need(files[variant+'/result.json']==raw and digest(raw)==REPORT
             and files[log+'.exit'].strip()==b'0' and not files[log+'.stderr']
             and files[log+'.stdout'].decode().splitlines()==[
                 'source_head '+ORIGIN,'source_files '+str(SOURCE_COUNT),'report_sha256 '+REPORT],
             'cold process exact saved native report and original wrapper exits')
        reports.append(result)
    need(len(expected_processes)==16 and expected_processes==set(processes) and reports[0]==reports[1]
         and bootstrap()==before and current()==math and load()[2]==pins,
         'cold process immutable complete original native matrices and math evidence')
    return {'status':'saved-exact-cold-durable-process-native-replay-pass','original_native_exits':16,
            'original_successful_native_exits':6,'original_expected_refusal_exits':10,
            'native_calls_during_replay':0,'study':reports[0]}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
