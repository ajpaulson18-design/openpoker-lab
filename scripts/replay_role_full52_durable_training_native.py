"""Replay the full52 durable trainer and both exact prior-carrier regressions."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-durable-training-native'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1777,'333142dc2c5d1dd1c35ba6a85acd5c5bfe5f51cfc1ced9d383cd09fe10c76e64')
ORIGIN='6c21e47fb304a6d0b4060ee2bb52ead5b733a2eb'
REPORT='4e29273298917d78e25000029af94e69897b48d88d20863df1cd7cfd94a84b28'
PROCESS_REPORT='68593e7de9e4182cbf4b2f8b561c15399ed5efc8caee0bd4635bb650c18ecfee'
SOURCE_COUNT=238
ORBIT_COUNT=231
PROCESS_COUNT=90


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts import replay_role_full52_sampled_native as historical_full52
    from scripts import replay_role_full52_suit_orbit_native as old_orbit
    from scripts import replay_role_cold_durable_process_native as old_process
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_full52_durable_native_reference import matrix as durable_matrix
    from tests.role_full52_orbit_native_wire_reference import matrix as orbit_matrix
    from tests.role_cold_durable_process_reference import cases,report,verify
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_durable_training_native.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name)
             and digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),
             'durable trainer committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_durable_training_native1.py.txt')
    def load_orbit():
        return archive.load(old_orbit.PACKET,helper,pin=old_orbit.PIN,version=old_orbit.VERSION,
                            labels=('observations','builds','objects'),packager='package_role_full52_suit_orbit_native1.py.txt')
    def load_process():
        return archive.load(old_process.PACKET,helper,pin=old_process.PIN,version=old_process.VERSION,
                            labels=('observations','builds','objects'),packager='package_role_cold_durable_process_native1.py.txt')

    before=bootstrap()
    _,packet,pins=load()
    _,orbit_packet,orbit_pins=load_orbit()
    _,process_packet,process_pins=load_process()
    files,builds=packet['observations'],packet['builds']
    prior_orbit,prior_process=orbit_packet['observations'],process_packet['observations']
    need(digest(prior_orbit['normal/result.json'])==old_orbit.REPORT and
         digest(prior_process['normal/result.json'])==old_process.REPORT,
         'durable trainer pinned prior regression reports')
    objects=helper.GitObjects()
    tree=objects.tree(ORIGIN)
    blobs={}
    def sources(collection,prefix,count,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256'];root=prefix+'/source/'
        need(identity['head']==ORIGIN and len(hashes)==count and
             (mode is None or identity['python_optimized']==mode) and
             set(hashes)==set(identity['committed_blobs'])=={n[len(root):] for n in collection if n.startswith(root)},
             'durable trainer exact source inventory '+prefix)
        output={}
        for name,mark in hashes.items():
            raw=collection[root+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (historical_full52.MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'durable trainer exact committed source '+name)
            output[name]=raw
        return output

    capture=sources(files,'normal',SOURCE_COUNT,0)
    need(sources(files,'optimized',SOURCE_COUNT,1)==capture,'durable trainer original matching source closures')
    orbit_capture=sources(files,'regression-orbit',ORBIT_COUNT,0)
    process_capture=sources(files,'regression-process',PROCESS_COUNT,0)
    builds_meta={}
    for label,name,count,target,modes,code in (
        ('durable','full52-durable-training-native-build1',76,'role-full52-durable-training',('normal','optimized'),capture),
        ('orbit','full52-durable-orbit-regression-build1',73,'role-full52-suit-orbit',('regression-orbit',),orbit_capture),
        ('process','full52-durable-process-regression-build1',10,'role-cold-durable-process',('regression-process',),process_capture)):
        built=sources(builds,name,count)
        raw=builds[name+'/native-exact-build-manifest.json']
        manifest=helper.decode(raw)
        need(manifest['target']==target and manifest['source_sha256']=={n:digest(v) for n,v in built.items()}
             and all(v==code[n] for n,v in built.items()) and builds['logs/'+name+'.exit'].strip()==b'0'
             and not builds['logs/'+name+'.stderr'] and all(files[m+'/native-build.json']==raw for m in modes),
             'durable trainer exact native build and original matrix source link '+label)
        builds_meta[label]=raw,manifest

    def current():
        combined={}
        for module,code in [('scripts/run_role_full52_durable_training.py',capture),
                            ('scripts/run_role_full52_suit_orbit.py',orbit_capture),
                            ('scripts/run_role_cold_durable_process.py',process_capture)]:
            names=closure((module,))
            need(set(names)<=set(code) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
                 and all(v.replace(b'\r\n',b'\n')==code[n].replace(b'\r\n',b'\n') for n,v in names.items()),
                 'durable trainer exact current Python math source '+module)
            combined.update({n:digest(v) for n,v in names.items()})
        return combined

    def members(collection,prefix):
        return {n[len(prefix):]:raw for n,raw in collection.items() if n.startswith(prefix)}

    def invocation(run,build,folder,argv_for,status,given=None):
        native_raw,native=builds_meta[build]
        inv=helper.decode(files[run+'-invocation.json'])
        root=PureWindowsPath(inv['cwd']).parent/folder
        need(inv['argv']==argv_for(native['executable'],root) and inv['source_head']==ORIGIN
             and inv['build_manifest_sha256']==digest(native_raw) and inv['executable_sha256']==native['executable_sha256']
             and inv['stdin_bytes']==inv['automatic_retries']==0 and processes[run]['exit']==status
             and not files[run+'/request.bin']
             and (given is None or (inv['request_sha256']==digest(given) and files[run+'-request.bin']==given)),
             'durable trainer exact original invocation and observed exit '+run)
        need(run not in expected_processes,'durable trainer unique original child '+run)
        expected_processes.add(run)

    def normalized(result):
        return {k:v for k,v in json.loads(json.dumps(result)).items() if k not in ('source_head','source_files')}

    math=current()
    processes,_=helper.process_receipts(files)
    expected_processes=set();reports=[]
    for variant in ('normal','optimized'):
        folder='full52-durable-training-native-'+variant+'1'
        labels=[];shared_final={}
        def observe(name,given,scratch,before,status):
            run=variant+'/'+name
            invocation(run,'durable',folder,lambda exe,root:[exe,str(root/(name+'-request.bin')),str(root/scratch)],
                       status,given)
            labels.append(name)
            initial=members(files,run+'-before/')
            final=members(files,run+'-after/')
            need(initial==before,'durable trainer exact original pre-call generation '+run)
            if status==0:
                need(shared_final.get(scratch,{})==initial,'durable trainer uninterrupted shared backing identity '+run)
                shared_final[scratch]=final
            else:
                need(members(files,variant+'/'+scratch+'/')==final,'durable trainer exact isolated fault backing '+run)
            return files[run+'/stdout.bin'],files[run+'/stderr.bin'],final,processes[run]['exit']
        result={'status':'verified-native-full52-uniform-orbit-durable-T32+16','source_head':ORIGIN,
                'source_files':SOURCE_COUNT,'native_calls':13,**durable_matrix(observe)}
        raw=encode(result)
        log='logs/'+folder
        need(len(labels)==len(set(labels))==13 and len(shared_final)==3 and
             all(members(files,variant+'/'+scratch+'/')==final for scratch,final in shared_final.items()) and
             files[variant+'/result.json']==raw and digest(raw)==REPORT and
             files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'] and
             labels==files[log+'.stdout'].decode().splitlines(),
             'durable trainer exact saved original matrix and wrapper exit '+variant)
        reports.append(result)

    orbit_labels=[];orbit_artifacts=0
    def observe_orbit(name,given,flag=None,status=0):
        nonlocal orbit_artifacts
        run='regression-orbit/'+name
        def argv(exe,root):
            return [exe]+([flag] if flag else [])+[str(root/(name+'-request.bin')),str(root/(name+'-storage'))]
        invocation(run,'orbit','full52-durable-orbit-regression-normal2',argv,status,given)
        orbit_labels.append(name)
        out,err=files[run+'/stdout.bin'],files[run+'/stderr.bin']
        actual=members(files,run+'-storage/')
        old='normal/'+name
        need(out==prior_orbit[old+'/stdout.bin'] and err==prior_orbit[old+'/stderr.bin'] and
             actual==members(prior_orbit,old+'-storage/'),
             'durable trainer exact prior orbit raw artifact regression '+name)
        orbit_artifacts+=2+len(actual)
        return out,err,actual
    orbit_result={'status':'verified-native-full52-uniform-suit-orbit-T32','source_head':ORIGIN,
                  'source_files':ORBIT_COUNT,'native_calls':22,**orbit_matrix(observe_orbit)}
    log='logs/full52-durable-orbit-regression-normal2'
    need(len(orbit_labels)==len(set(orbit_labels))==22 and
         files['regression-orbit/result.json']==encode(orbit_result) and
         files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'] and
         orbit_labels==files[log+'.stdout'].decode().splitlines() and
         normalized(orbit_result)==normalized(helper.decode(prior_orbit['normal/result.json'])) and orbit_artifacts==60,
         'durable trainer exact original orbit regression report and prior 60 raw artifacts')

    failed='logs/full52-durable-orbit-regression-normal1'
    failed_stderr=files[failed+'.stderr'].decode()
    need(files[failed+'.exit'].strip()==b'1' and not files[failed+'.stdout'] and
         'manifest,meta=authenticate(trainer,ROOT,builder.TARGET)' in failed_stderr and
         failed_stderr.splitlines()[-1]=='AssertionError: explicit exact-reach build identity differs',
         'durable trainer retained pre-native regression launcher rejection')

    process_observations=[];process_artifacts=0
    planned=cases()
    for spec in planned:
        name=spec['name'];run='regression-process/'+name;old='normal/'+name
        def argv(exe,root):
            scratch='storage' if spec['shared_backing'] else name+'-storage'
            args=[exe,spec['mode'],str(root/scratch)]
            if spec['trusted_digest'] is not None:args.append(spec['trusted_digest'])
            return args
        invocation(run,'process','full52-durable-process-regression-normal1',argv,spec['exit'])
        out,err=files[run+'/stdout.bin'],files[run+'/stderr.bin']
        initial,final=members(files,run+'-before/'),members(files,run+'-after/')
        need(out==prior_process[old+'/stdout.bin'] and err==prior_process[old+'/stderr.bin']
             and initial==members(prior_process,old+'-before/') and final==members(prior_process,old+'-after/'),
             'durable trainer exact prior cold process raw artifact regression '+name)
        process_artifacts+=2+len(initial)+len(final)
        process_observations.append(verify(name,out,err,initial,final,processes[run]['exit']))
        if not spec['shared_backing']:
            scratch=members(files,run+'-storage/')
            need(scratch==final==members(prior_process,old+'-storage/'),
                 'durable trainer exact prior isolated process backing '+name)
            process_artifacts+=len(scratch)
    shared=members(files,'regression-process/storage/')
    need(shared==planned[-1]['after']==members(prior_process,'normal/storage/'),
         'durable trainer exact prior shared process backing')
    process_artifacts+=len(shared)
    process_result={'source_head':ORIGIN,'source_files':PROCESS_COUNT,**report(process_observations)}
    raw=encode(process_result);log='logs/full52-durable-process-regression-normal1'
    need(files['regression-process/result.json']==raw and digest(raw)==PROCESS_REPORT and
         files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'] and
         files[log+'.stdout'].decode().splitlines()==[
             'source_head '+ORIGIN,'source_files '+str(PROCESS_COUNT),'report_sha256 '+PROCESS_REPORT] and
         normalized(process_result)==normalized(helper.decode(prior_process['normal/result.json'])) and process_artifacts==58,
         'durable trainer exact original cold process regression report and prior 58 raw artifacts')

    need(len(expected_processes)==56 and expected_processes==set(processes) and reports[0]==reports[1]
         and bootstrap()==before and current()==math and load()[2]==pins and load_orbit()[2]==orbit_pins
         and load_process()[2]==process_pins,'durable trainer immutable complete original native exits and math evidence')
    return {'status':'saved-exact-full52-durable-training-native-replay-pass',
            'original_durable_training_native_exits':26,'original_successful_training_exits':12,
            'original_expected_training_refusal_exits':14,'original_orbit_regression_native_exits':22,
            'original_cold_process_regression_native_exits':8,'earlier_orbit_exact_raw_artifacts':orbit_artifacts,
            'earlier_cold_process_exact_raw_artifacts':process_artifacts,
            'earlier_exact_raw_artifacts':orbit_artifacts+process_artifacts,
            'original_failed_pre_native_launcher_exits':1,'native_calls_during_replay':0,'study':reports[0]}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
