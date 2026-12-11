"""Verify the archived native family layout and repeated-row controls."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT/'benchmarks/results/role-family-storage-v1'
PIN = (1558,'6ed15f10757a8d68eb9d6fbb3cf00b306b7c6df8cbed62777200aa98bf9e9b96')
FIRST = '869822c061b774df737b22a4455be690eace77bb'
ORIGIN = '4f95c181f3728c9d1ca92f084f2618835daeb92b'
REPORT = 'af713ecbf00a6d4d84c095af6d4850e49450e904e1caf306dc006cb0dd0ff241'


def replay(packet=PACKET):
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as old
    from scripts import replay_role_checkpoint_continuous as parent

    need = base.need
    digest = lambda raw: sha256(raw).hexdigest()

    def bootstrap():
        prior = base.bootstrap()
        name = 'scripts/replay_role_family_storage.py'
        raw = archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'role family committed replay')
        return prior,digest(raw)

    before = bootstrap()

    def load():
        return archive.load(packet,helper,pin=PIN,version='role-family-storage',
                            labels=('observations','builds','objects'),packager='package_role_family_storage2.py.txt')

    manifest, members, pins = load()
    files, builds = members['observations'], members['builds']
    obj = helper.GitObjects()
    canonical = {}

    def capture(collection,prefix,head,count):
        identity = helper.decode(collection[prefix+'/source-identity.json'])
        hashes = identity['raw_sha256']
        need(identity['head']==head and len(hashes)==count and set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'role family exact original source inventory')
        captured = {}
        for name,expected in hashes.items():
            body = collection[prefix+'/source/'+helper.safe_name(name)]
            blob = obj.tree(head).get(name)
            if blob and blob not in canonical:
                canonical[blob] = obj.body(head,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(body)==expected and
                 (helper.source_bytes_match(body,canonical[blob],name,blob) or old.HISTORICAL_CHECKOUTS.get(name)==(expected,blob)),
                 'role family committed Git object and exact checkout bytes')
            captured[name] = body
        return captured

    first = capture(builds,'role-family-storage-build1',FIRST,49)
    latest = capture(builds,'role-family-storage-build2',ORIGIN,49)
    failure = helper.decode(builds['role-family-storage-build1/build-failure.json'])
    compiler_log = builds['role-family-storage-build1/build.log']
    need(failure['target']=='role-family-storage' and failure['returncode']==2 and b'C4100' in compiler_log and
         b'unreferenced parameter' in compiler_log and builds['logs/role-family-storage-build1.exit'].strip()==b'1' and
         set(first)==set(latest) and {n for n in first if first[n]!=latest[n]}==
         {'tests/native/virtual_role_final_checkpoint_probe.cpp'}, 'role family preserved first compiler rejection and bounded fix')
    raw_build = builds['role-family-storage-build2/native-exact-build-manifest.json']
    built = helper.decode(raw_build)
    need(built['target']=='role-family-storage' and built['source_sha256']=={n:digest(b) for n,b in latest.items()} and
         builds['logs/role-family-storage-build2.exit'].strip()==b'0','role family exact successful build and exit')
    captured = capture(files,'normal',ORIGIN,126)
    need(captured==capture(files,'optimized',ORIGIN,126) and all(captured[n]==b for n,b in latest.items()),
         'role family both modes and build use the same source')
    raw_report = files['normal/result.json']
    report = helper.decode(raw_report)
    need(raw_report==files['optimized/result.json'] and digest(raw_report)==REPORT and
         report['source_head']==ORIGIN and report['source_files']==126 and report['native_calls']==24 and
         report['quality_gate'] is None,'role family authentic paired controller outputs')
    processes, _ = helper.process_receipts(files)

    from scripts.run_opponent_action_study import closure

    def current():
        names = closure(('scripts/run_role_family_storage_matrix.py',))
        need(set(names)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*names),
             'role family current reference source closure')
        for name, raw in names.items():
            need(raw.replace(b'\r\n',b'\n')==captured[name].replace(b'\r\n',b'\n'),'role family known reference scope')
        return {name:digest(raw) for name,raw in names.items()}

    refs = current()
    from scripts.run_role_family_storage_matrix import cases, controls, request, retained, verify
    from tests.role_checkpoint_split_reference import MAX_START

    saved,parent_pins = retained()
    need(digest(saved['normal/result.json'])==parent.REPORT,'role family independently accepted baseline report')
    expected, actions, results = {}, [], []

    def response(name,args,request_bytes=None,reason=None):
        value = None
        code = 0 if reason is None else 2
        for mode in ('normal','optimized'):
            prefix = mode+'/'+name
            expected[prefix] = code
            inv = helper.decode(files[prefix+'-invocation.json'])
            command = args
            if request_bytes is not None:
                label = name.split('/')[0]
                request_path = mode+'/'+label+'/request-file.bin'
                path = PureWindowsPath(inv['cwd']).parent/('role-family-storage-'+mode+'2')/label/'request-file.bin'
                need(files[request_path]==request_bytes,'role family exact original request file')
                command = [str(path),*args]
            out,err = (files[prefix+'/'+n+'.bin'] for n in ('stdout','stderr'))
            need(inv['argv']==[built['executable'],*command] and inv['source_head']==ORIGIN and
                 inv['build_manifest_sha256']==digest(raw_build) and inv['executable_sha256']==built['executable_sha256'] and
                 inv['stdin_bytes']==inv['automatic_retries']==0 and processes[prefix]['exit']==code and
                 files[prefix+'/request.bin']==b'' and (bool(out),bool(err))==(code==0,code==2) and
                 (reason is None or reason.encode() in err) and (value is None or value==out),
                 'role family exact original invocation, exit and paired evidence')
            value = out
        actions.append({'mode':name,'expected_exit':code,'diagnostic':reason})
        return value

    metrics = controls(response('controls',['--controls']))
    for label,profile,seed,start in cases():
        given = request(profile,seed,start)
        if start>MAX_START:
            response(label+'/overflow',['omit-zero-families'],given,'continuous role lifetime, profile or absolute start')
            continue
        historical = saved['normal/'+label+'/continuous/stdout.bin']
        need(historical==saved['optimized/'+label+'/continuous/stdout.bin'],'role family paired earlier source bytes')
        layouts = []
        for mode in ('dense','omit-zero-families'):
            raw = response(label+'/'+mode,[mode],given)
            layouts.append({**verify(raw,historical,mode=='omit-zero-families'),'mode':mode,'sha256':digest(raw)})
        row = {'case':label,'parent_sha256':digest(historical),'layouts':layouts}
        need(all(helper.decode(files[mode+'/'+label+'/result.json'])==row for mode in ('normal','optimized')),
             'role family exact reconstructed case')
        results.append(row)
        if label=='profile-0-ascending':
            response(label+'/unknown-layout',['unknown'],given,'role family unknown storage layout')
    dense, optional = [sum(r['layouts'][i]['allocated_vector_bytes'] for r in results) for i in range(2)]
    need((dense,optional)==(report['actual_vector_bytes_dense'],report['actual_vector_bytes_optional'])==(169792,95424)
         and len(expected)==48 and {n:r['exit'] for n,r in processes.items()}==expected and
         results==report['cases'] and metrics==report['controls'] and actions==report['actions'],
         'role family complete original allocation measurements and native receipt inventory')
    for mode in ('normal','optimized'):
        name = 'logs/role-family-storage-'+mode+'2'
        need(files[name+'.exit'].strip()==b'0' and files[name+'.stderr']==b'' and
             files[mode+'/native-build-manifest.json']==raw_build, 'role family observed original controller exits')
    need(bootstrap()==before and current()==refs and load()[2]==pins and retained()[1]==parent_pins,
         'role family final source and immutable evidence identity')
    return {'status':'native-role-family-storage-saved-replay-passed','source_head':ORIGIN,
            'actual_vector_bytes_dense':dense,'actual_vector_bytes_optional':optional,'controls':metrics,
            'original_native_processes':48,'first_compiler_returncode':failure['returncode'],
            'stored_expanded_bytes':manifest['stored_expanded_bytes'],'native_calls':0,
            'archived_source_executed':False,'quality_gate':None}


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet',nargs='?',type=Path,default=PACKET)
    print(json.dumps(replay(parser.parse_args().packet),indent=2))
