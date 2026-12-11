"""Authenticate and replay the synthetic cold durable batch primitive and orbit regression."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-cold-durable-batch-native'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1678,'377b53ab6c619dcf8fbc2b41e5f0cca5378cd7ec48c105998c426d9393323ce2')
ORIGIN='e28c041f10b340a3a589e8eb0b40b6d295f57884'
REPORT='64660c6ba94d29e04492eb28c71ae365d9058177621e8ee130cbeeed197696dc'
SOURCE_COUNT=88
REGRESSION_COUNT=231


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts import replay_role_full52_sampled_native as historical_full52
    from scripts import replay_role_full52_suit_orbit_native as earlier
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_full52_orbit_native_wire_reference import matrix
    from tests.role_cold_durable_batch_reference import verify
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_cold_durable_batch_native.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name)
             and digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'cold durable committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_cold_durable_batch_native1.py.txt')
    def old_load():
        return archive.load(earlier.PACKET,helper,pin=earlier.PIN,version=earlier.VERSION,
            labels=('observations','builds','objects'),packager='package_role_full52_suit_orbit_native1.py.txt')
    before=bootstrap()
    _,packet,pins=load()
    _,old,old_pins=old_load()
    files,builds=packet['observations'],packet['builds']
    old_files=old['observations']
    objects=helper.GitObjects()
    tree=objects.tree(ORIGIN)
    blobs={}
    def sources(collection,prefix,count,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256'];root=prefix+'/source/'
        need(identity['head']==ORIGIN and len(hashes)==count and (mode is None or identity['python_optimized']==mode)
             and set(hashes)==set(identity['committed_blobs'])=={n[len(root):] for n in collection if n.startswith(root)},
             'cold durable exact source inventory '+prefix)
        output={}
        for name,mark in hashes.items():
            raw=collection[root+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (historical_full52.MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'cold durable exact committed source '+name)
            output[name]=raw
        return output
    capture=sources(files,'normal',SOURCE_COUNT,0)
    need(sources(files,'optimized',SOURCE_COUNT,1)==capture,'cold durable exact matching original source closures')
    regression=sources(files,'regression',REGRESSION_COUNT,0)
    builds_meta={}
    for label,name,count,target,modes,code in (
        ('component','cold-durable-batch-native-build1',9,'role-cold-durable-batch',('normal','optimized'),capture),
        ('orbit','cold-durable-orbit-regression-build1',73,'role-full52-suit-orbit',('regression',),regression)):
        built=sources(builds,name,count)
        raw=builds[name+'/native-exact-build-manifest.json']
        manifest=helper.decode(raw)
        need(manifest['target']==target and manifest['source_sha256']=={n:digest(v) for n,v in built.items()}
             and all(v==code[n] for n,v in built.items()) and builds['logs/'+name+'.exit'].strip()==b'0'
             and not builds['logs/'+name+'.stderr'] and all(files[m+'/native-build.json']==raw for m in modes),
             'cold durable exact native build and matrix source link '+label)
        builds_meta[label]=raw,manifest
    def current():
        combined={}
        for module,code in [('scripts/run_role_cold_durable_batch.py',capture),('scripts/run_role_full52_suit_orbit.py',regression)]:
            names=closure((module,))
            need(set(names)<=set(code) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
                 and all(v.replace(b'\r\n',b'\n')==code[n].replace(b'\r\n',b'\n') for n,v in names.items()),
                 'cold durable current complete math source '+module)
            combined.update({n:digest(v) for n,v in names.items()})
        return combined

    math=current()
    processes,_=helper.process_receipts(files)
    expected_processes=set()
    reports=[]
    for variant in ('normal','optimized'):
        raw,manifest=builds_meta['component']
        run=variant+'/probe'
        folder='cold-durable-batch-native-'+variant+'1'
        inv=helper.decode(files[variant+'/invocation.json'])
        root=PureWindowsPath(inv['cwd']).parent/folder
        need(inv['argv']==[manifest['executable'],str(root/'storage')] and inv['source_head']==ORIGIN
             and inv['build_manifest_sha256']==digest(raw) and inv['executable_sha256']==manifest['executable_sha256']
             and inv['stdin_bytes']==inv['automatic_retries']==0 and processes[run]['exit']==0
             and not files[run+'/request.bin'],'cold durable exact original invocation and successful exit')
        expected_processes.add(run)
        prefix=variant+'/storage/'
        actual={k[len(prefix):]:v for k,v in files.items() if k.startswith(prefix)}
        result={'source_head':ORIGIN,'source_files':SOURCE_COUNT,'native_calls':1,
                **verify(files[run+'/stdout.bin'],files[run+'/stderr.bin'],actual)}
        report=encode(result)
        log='logs/'+folder
        need(files[variant+'/result.json']==report and digest(report)==REPORT
             and files[log+'.exit'].strip()==b'0' and not files[log+'.stderr']
             and files[log+'.stdout'].decode().splitlines()==[
                 'source_head '+ORIGIN,'source_files '+str(SOURCE_COUNT),'report_sha256 '+REPORT],
             'cold durable exact saved native report and original wrapper exits')
        reports.append(result)
    labels=[]
    raw,manifest=builds_meta['orbit']
    regression_artifacts=0
    def observe(name,given,flag=None,status=0):
        nonlocal regression_artifacts
        run='regression/'+name
        inv=helper.decode(files[run+'-invocation.json'])
        root=PureWindowsPath(inv['cwd']).parent/'cold-durable-orbit-regression-normal1'
        argv=[manifest['executable']]
        if flag:argv.append(flag)
        argv += [str(root/(name+'-request.bin')),str(root/(name+'-storage'))]
        need(inv['argv']==argv and inv['source_head']==ORIGIN
             and inv['build_manifest_sha256']==digest(raw) and inv['executable_sha256']==manifest['executable_sha256']
             and inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(given)
             and files[run+'-request.bin']==given and processes[run]['exit']==status and not files[run+'/request.bin'],
             'cold durable actual original orbit invocation and exit '+name)
        labels.append(name);expected_processes.add(run)
        prefix=run+'-storage/'
        out,err=files[run+'/stdout.bin'],files[run+'/stderr.bin']
        actual={k[len(prefix):]:v for k,v in files.items() if k.startswith(prefix)}
        old_run='normal/'+name
        old_prefix=old_run+'-storage/'
        need(out==old_files[old_run+'/stdout.bin'] and err==old_files[old_run+'/stderr.bin']
             and actual=={k[len(old_prefix):]:v for k,v in old_files.items() if k.startswith(old_prefix)},
             'cold durable orbit exact earlier raw artifact regression '+name)
        regression_artifacts+=2+len(actual)
        return out,err,actual
    previous={'status':'verified-native-full52-uniform-suit-orbit-T32','source_head':ORIGIN,
              'source_files':REGRESSION_COUNT,'native_calls':22,**matrix(observe)}
    log='logs/cold-durable-orbit-regression-normal1'
    need(len(labels)==len(set(labels))==22 and labels==files[log+'.stdout'].decode().splitlines()
         and files[log+'.exit'].strip()==b'0' and not files[log+'.stderr']
         and files['regression/result.json']==encode(previous),'cold durable exact original regression report')
    old_report=helper.decode(old_files['normal/result.json'])
    normalized=json.loads(json.dumps(previous))
    need(all(normalized[k]==v for k,v in old_report.items() if k not in ('source_head','source_files'))
         and regression_artifacts==60,'cold durable complete earlier orbit report and 60 exact raw artifacts')
    need(len(expected_processes)==24 and expected_processes==set(processes) and reports[0]==reports[1]
         and bootstrap()==before and current()==math and load()[2]==pins and old_load()[2]==old_pins,
         'cold durable immutable complete native component, orbit regression and math evidence')
    return {'status':'saved-exact-cold-durable-batch-native-replay-pass','original_component_native_exits':2,
            'original_orbit_regression_native_exits':22,'earlier_exact_raw_artifacts':60,
            'native_calls_during_replay':0,'study':reports[0]}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
