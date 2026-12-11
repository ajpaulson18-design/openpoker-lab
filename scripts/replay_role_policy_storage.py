"""Recheck saved implicit-policy measurements, controls, and earlier-layout bytes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT/'benchmarks/results/role-policy-storage-v1'
PIN = (1489,'80e1b0099f8b94a66a06071c32910041b536abd87dec37a2002e31f59a4f6371')
BUILD = 'c469c1f84cf3db920b8135a9a7fdce215d6f05be'
STUDY = 'e7d6d22a3e8fbc60630f7531b669280348eec914'
REPORT = 'f3f1f660940efdd5a0c9fa0faed86bc8eb04f95421d82df495638df11046ffb7'


def replay(packet=PACKET):
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as old
    from scripts import replay_role_family_storage as earlier
    from scripts import replay_role_checkpoint_continuous as uninterrupted

    need = base.need
    digest = lambda b: sha256(b).hexdigest()

    def bootstrap():
        prior = base.bootstrap()
        name = 'scripts/replay_role_policy_storage.py'
        raw = archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'role policy committed replay')
        return prior,digest(raw)

    before = bootstrap()

    def load():
        return archive.load(packet,helper,pin=PIN,version='role-policy-storage',
            labels=('observations','builds','objects'),packager='package_role_policy_storage1.py.txt')

    def load_earlier():
        _, p, pins = archive.load(earlier.PACKET,helper,pin=earlier.PIN,version='role-family-storage',
            labels=('observations','builds','objects'),packager='package_role_family_storage2.py.txt')
        return p['observations'],pins

    manifest, members, pins = load()
    files, builds = members['observations'], members['builds']
    obj = helper.GitObjects()
    committed = {}

    def capture(collection,prefix,head,count):
        identity = helper.decode(collection[prefix+'/source-identity.json'])
        hashes = identity['raw_sha256']
        need(identity['head']==head and len(hashes)==count and set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'role policy exact original source inventory')
        retained = {}
        for n,expected in hashes.items():
            raw = collection[prefix+'/source/'+helper.safe_name(n)]
            blob = obj.tree(head).get(n)
            if blob and blob not in committed:
                committed[blob] = obj.body(head,n)
            need(blob and identity['committed_blobs'][n]==blob and digest(raw)==expected and
                 (helper.source_bytes_match(raw,committed[blob],n,blob) or old.HISTORICAL_CHECKOUTS.get(n)==(expected,blob)),
                 'role policy exact Git closure and original raw bytes')
            retained[n] = raw
        return retained

    name = 'role-policy-storage-build1'
    built_sources = capture(builds,name,BUILD,49)
    raw_build = builds[name+'/native-exact-build-manifest.json']
    build = helper.decode(raw_build)
    need(build['target']=='role-family-storage' and build['source_sha256']=={n:digest(b) for n,b in built_sources.items()} and
         builds['logs/'+name+'.exit'].strip()==b'0','role policy exact original build and exit')
    captured = capture(files,'normal',STUDY,128)
    regression = capture(files,'regression',STUDY,126)
    need(captured==capture(files,'optimized',STUDY,128) and
         all(captured[n]==b for n,b in built_sources.items()) and all(captured[n]==b for n,b in regression.items()),
         'role policy exact source common to both modes and fresh regression')
    path_names = {'normal':'role-policy-storage-normal1','optimized':'role-policy-storage-optimized1',
                  'regression':'role-policy-storage-family-regression1'}
    for mode,dirname in path_names.items():
        need(files[mode+'/native-build-manifest.json']==raw_build and
             files['logs/'+dirname+'.exit'].strip()==b'0' and files['logs/'+dirname+'.stderr']==b'',
             'role policy original successful controller and exact build binding')
    raw_report = files['normal/result.json']
    report = helper.decode(raw_report)
    need(raw_report==files['optimized/result.json'] and digest(raw_report)==REPORT and
         report['source_head']==STUDY and report['source_files']==128 and report['native_calls']==24 and
         report['quality_gate'] is None,'role policy exact original paired report')
    receipts, _ = helper.process_receipts(files)

    from scripts.run_opponent_action_study import closure

    def current():
        sources = closure(('scripts/run_role_policy_storage_matrix.py',))
        need(set(sources)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*sources),
             'role policy clean exact reference closure')
        for n,b in sources.items():
            need(b.replace(b'\r\n',b'\n')==captured[n].replace(b'\r\n',b'\n'),'role policy pinned current reference bytes')
        return {n:digest(b) for n,b in sources.items()}

    current_before = current()
    from scripts.run_role_policy_storage_matrix import cases, controls, request, retained, verify
    from tests.role_checkpoint_split_reference import MAX_START

    saved,saved_pin = retained()
    prior,prior_pin = load_earlier()
    need(digest(saved['normal/result.json'])==uninterrupted.REPORT and digest(prior['normal/result.json'])==earlier.REPORT,
         'role policy accepted exact earlier native reports')
    expected, actions, results = {}, [], []

    def response(label,args,given=None,reason=None):
        code = 0 if reason is None else 2
        result = None
        for mode in ('normal','optimized'):
            process = mode+'/'+label
            inv = helper.decode(files[process+'-invocation.json'])
            expected[process] = code
            command = args
            if given is not None:
                case = label.split('/')[0]
                path = PureWindowsPath(inv['cwd']).parent/path_names[mode]/case/'request-file.bin'
                command = [str(path),*args]
                need(files[mode+'/'+case+'/request-file.bin']==given,'role policy exact original request')
            out,err = (files[process+'/'+n+'.bin'] for n in ('stdout','stderr'))
            need(inv['argv']==[build['executable'],*command] and inv['source_head']==STUDY and
                 inv['build_manifest_sha256']==digest(raw_build) and inv['executable_sha256']==build['executable_sha256'] and
                 inv['stdin_bytes']==inv['automatic_retries']==0 and receipts[process]['exit']==code and
                 files[process+'/request.bin']==b'' and (bool(out),bool(err))==(code==0,code==2) and
                 (reason is None or reason.encode() in err) and (result is None or result==out),
                 'role policy exact invocation, exit and paired private streams')
            result = out
        actions.append({'mode':label,'expected_exit':code,'diagnostic':reason})
        return result

    control = controls(response('controls',['--policy-controls']))
    for label,profile,seed,start in cases():
        given = request(profile,seed,start)
        if start>MAX_START:
            response(label+'/overflow',['omit-uniform-policies','observe-policy'],given,
                     'continuous role lifetime, profile or absolute start')
            continue
        base_wire = saved['normal/'+label+'/continuous/stdout.bin']
        need(base_wire==saved['optimized/'+label+'/continuous/stdout.bin'],'role policy paired earlier trajectory')
        layouts = []
        for mode in ('omit-zero-families','omit-uniform-policies'):
            raw = response(label+'/'+mode,[mode,'observe-policy'],given)
            layouts.append({**verify(raw,base_wire,mode=='omit-uniform-policies'),'mode':mode,'sha256':digest(raw)})
        case = {'case':label,'parent_sha256':digest(base_wire),'layouts':layouts}
        need(all(helper.decode(files[mode+'/'+label+'/result.json'])==case for mode in ('normal','optimized')),
             'role policy exact retained vector and strategy comparison')
        results.append(case)
        if label=='profile-0-ascending':
            response(label+'/observe-required',['omit-uniform-policies'],given,'role family unknown storage layout')
    metrics = {key:[sum(r['layouts'][i][key] for r in results) for i in range(2)]
               for key in ('policy_slots','policy_vector_bytes','total_numeric_vector_bytes')}
    need(all(report[k]==v for k,v in metrics.items()) and control==report['controls'] and
         actions==report['actions'] and results==report['cases'],'role policy exact paired scientific report')

    old_report = helper.decode(prior['normal/result.json'])
    new_report = helper.decode(files['regression/result.json'])
    need(new_report['source_head']==STUDY and
         all(new_report[k]==old_report[k] for k in old_report if k not in ('source_head','source_files')),
         'role policy exact earlier-layout regression report')
    binary = {n[len('regression/'):] for n in files if n.startswith('regression/') and n.endswith('.bin')}
    need(len(binary)==84 and binary=={n[len('normal/'):] for n in prior if n.startswith('normal/') and n.endswith('.bin')}
         and all(files['regression/'+n]==prior['normal/'+n] for n in binary),
         'role policy every original family layout binary member reproduced')
    for action in new_report['actions']:
        label = action['mode']
        process = 'regression/'+label
        expected[process] = action['expected_exit']
        inv = helper.decode(files[process+'-invocation.json'])
        old_inv = helper.decode(prior['normal/'+label+'-invocation.json'])
        args = old_inv['argv'][1:]
        if label!='controls':
            path = PureWindowsPath(inv['cwd']).parent/path_names['regression']/label.split('/')[0]/'request-file.bin'
            args = [str(path),args[1]]
        need(inv['argv']==[build['executable'],*args] and inv['source_head']==STUDY and
             inv['build_manifest_sha256']==digest(raw_build) and inv['executable_sha256']==build['executable_sha256'] and
             inv['stdin_bytes']==inv['automatic_retries']==0,'role policy exact rebuilt prior invocation')
    need(len(expected)==72 and {n:p['exit'] for n,p in receipts.items()}==expected and
         bootstrap()==before and current()==current_before and load()[2]==pins and retained()[1]==saved_pin and
         load_earlier()[1]==prior_pin,'role policy complete observed exits and unchanged sources and artifacts')
    return {'status':'native-role-uniform-policy-storage-saved-replay-passed','build_head':BUILD,'source_head':STUDY,
            'original_native_processes':72,'earlier_binary_members_reproduced':84,'controls':control,**metrics,
            'stored_expanded_bytes':manifest['stored_expanded_bytes'],'native_calls':0,
            'archived_source_executed':False,'quality_gate':None}


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet',nargs='?',type=Path,default=PACKET)
    print(json.dumps(replay(parser.parse_args().packet),indent=2))
