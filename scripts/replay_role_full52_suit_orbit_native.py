"""Authenticate and replay both full-range suit-tied native matrices and literal uniform regression."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-suit-orbit-native'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1584,'db259a345676a181d12b5275ee2645f2086d3dd64a9a7279b09d8c90598a63d5')
ORIGIN='d73839c63798ee06ee9a216f8799c2c7ca02b409'
REPORT='ccce3e0f65cbe96ac260150e1a3d7590e184dd06a3be45a39a6b6d5d751f228b'
ORBIT_COUNT=231


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts import replay_role_full52_sampled_native as historical_full52
    from scripts import replay_role_full52_uniform_native as earlier
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_full52_orbit_native_wire_reference import matrix
    from tests.role_full52_uniform_native_wire_reference import matrix as earlier_matrix
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_suit_orbit_native.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name)
             and digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'full-range committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_suit_orbit_native1.py.txt')
    def old_load():
        return archive.load(earlier.PACKET,helper,pin=earlier.PIN,version=earlier.VERSION,
            labels=('observations','builds','objects'),packager='package_role_full52_uniform_native1.py.txt')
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
             'full-range exact source inventory '+prefix)
        output={}
        for name,mark in hashes.items():
            raw=collection[root+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (historical_full52.MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'full-range exact committed source '+name)
            output[name]=raw
        return output
    capture=sources(files,'normal',ORBIT_COUNT,0)
    need(sources(files,'optimized',ORBIT_COUNT,1)==capture,'full-range exact matching original source closures')
    regression=sources(files,'regression',223,0)
    builds_meta={}
    for label,name,count,target,modes,code in (
        ('orbit','full52-suit-orbit-native-build1',73,'role-full52-suit-orbit',('normal','optimized'),capture),
        ('earlier','full52-uniform-orbit-regression-build1',71,'role-full52-uniform',('regression',),regression)):
        built=sources(builds,name,count)
        raw=builds[name+'/native-exact-build-manifest.json']
        manifest=helper.decode(raw)
        need(manifest['target']==target and manifest['source_sha256']=={n:digest(v) for n,v in built.items()}
             and all(v==code[n] for n,v in built.items()) and builds['logs/'+name+'.exit'].strip()==b'0'
             and not builds['logs/'+name+'.stderr'] and all(files[m+'/native-build.json']==raw for m in modes),
             'full-range exact native build and matrix source link '+label)
        builds_meta[label]=raw,manifest
    def current():
        combined={}
        for module,code in [('scripts/run_role_full52_suit_orbit.py',capture),('scripts/run_role_full52_uniform.py',regression)]:
            names=closure((module,))
            need(set(names)<=set(code) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
                 and all(v.replace(b'\r\n',b'\n')==code[n].replace(b'\r\n',b'\n') for n,v in names.items()),
                 'full-range current complete math source '+module)
            combined.update({n:digest(v) for n,v in names.items()})
        return combined
    math=current()
    processes,_=helper.process_receipts(files)
    expected_processes=set();reports=[]
    regression_artifacts=0
    for variant,label,folder,count,native_calls,study in (
        ('normal','orbit','full52-suit-orbit-native-normal1',ORBIT_COUNT,22,matrix),
        ('optimized','orbit','full52-suit-orbit-native-optimized1',ORBIT_COUNT,22,matrix),
        ('regression','earlier','full52-uniform-orbit-regression-normal1',223,21,earlier_matrix)):
        labels=[];raw,manifest=builds_meta[label]
        def observe(name,given,flag=None,status=0):
            nonlocal regression_artifacts
            run=variant+'/'+name
            inv=helper.decode(files[run+'-invocation.json'])
            root=PureWindowsPath(inv['cwd']).parent/folder
            argv=[manifest['executable']]
            if flag:argv.append(flag)
            argv += [str(root/(name+'-request.bin')),str(root/(name+'-storage'))]
            need(inv['argv']==argv and inv['source_head']==ORIGIN and
                 inv['build_manifest_sha256']==digest(raw) and inv['executable_sha256']==manifest['executable_sha256']
                 and inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(given)
                 and files[run+'-request.bin']==given and processes[run]['exit']==status and not files[run+'/request.bin'],
                 'full-range actual invocation and exit '+run)
            labels.append(name);expected_processes.add(run)
            prefix=run+'-storage/'
            out,err=files[run+'/stdout.bin'],files[run+'/stderr.bin']
            actual={k[len(prefix):]:v for k,v in files.items() if k.startswith(prefix)}
            if variant=='regression':
                old_run='normal/'+name
                old_prefix=old_run+'-storage/'
                need(out==old_files[old_run+'/stdout.bin'] and err==old_files[old_run+'/stderr.bin']
                     and actual=={k[len(old_prefix):]:v for k,v in old_files.items() if k.startswith(old_prefix)},
                     'earlier literal uniform exact raw artifact regression '+name)
                regression_artifacts+=2+len(actual)
            return out,err,actual
        result={'status':'verified-native-full52-uniform-suit-orbit-T32' if label=='orbit' else 'verified-native-full52-uniform-all-holdings-T32',
                'source_head':ORIGIN,'source_files':count,'native_calls':native_calls,**study(observe)}
        log='logs/'+folder
        actual=encode(result)
        need(len(labels)==len(set(labels))==native_calls and labels==files[log+'.stdout'].decode().splitlines()
             and files[log+'.exit'].strip()==b'0' and not files[log+'.stderr']
             and files[variant+'/result.json']==actual,'full-range exact original matrix report '+variant)
        if label=='orbit':
            need(digest(actual)==REPORT and all(entry['pinned_prospective_trajectory_parity'] for entry in result['training']),
                 'full-range identical prospective and actual independent trajectories')
            reports.append(result)
        else:
            old_report=helper.decode(old_files['normal/result.json'])
            normalized=json.loads(json.dumps(result))
            need(all(normalized[k]==v for k,v in old_report.items() if k not in ('source_head','source_files'))
                 and regression_artifacts==58,'earlier complete report and 58 byte-exact original artifacts')
    need(len(expected_processes)==65 and expected_processes==set(processes) and reports[0]==reports[1]
         and bootstrap()==before and current()==math and load()[2]==pins and old_load()[2]==old_pins,
         'full-range immutable complete matrices and exact math replay')
    return {'status':'saved-exact-full52-suit-orbit-native-replay-pass','original_suit_orbit_native_exits':44,
            'original_uniform_regression_native_exits':21,'earlier_exact_raw_artifacts':58,
            'native_calls_during_replay':0,'study':reports[0]}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
