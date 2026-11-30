"""Recheck the archived fifth-world request without executing native code."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import struct

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT/'benchmarks/results/role-five-worlds-v1'
PIN = (1526,'78ea81e498cb4f58bac63b4328294236c6066d11a659578335d77130a874dbc9')
FIRST = '18260335d29ca9be26582379250b8ed108268270'
FAILED = 'c02e4e50fe92e71de2d239547287e989d7d8d90d'
ORDERED = '89c7fc3b0104474afd3a57fff5366f5263271052'
ORIGIN = 'ad8e2409c592a0cde77c718e1bc124e465c2ad51'
FIRST_REFERENCE = '38f68299a1f7ee31d9f62d0078aa5d9621fec4ba'
NATIVE_REPORT = '2a7593ac808e8c2b61f658465a689b41a9ff05cd534c94615bebd0ced56a4a77'
REFERENCE_REPORT = 'fcdde31e297cf5a22c82cb74b302bb0bf20b57af8e6bbd99c8ddaff633c3a195'


def replay(packet=PACKET):
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as old
    from scripts import replay_role_family_storage as family, replay_role_policy_storage as policy
    from scripts import replay_role_checkpoint_resume as resumed

    need=base.need
    digest=lambda b:sha256(b).hexdigest()

    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_five_worlds.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'five-world committed replay')
        return prior,digest(raw)

    before=bootstrap()

    def load():
        return archive.load(packet,helper,pin=PIN,version='role-five-worlds',
            labels=('observations','builds','objects'),packager='package_role_five_worlds4.py.txt')

    def load_parent(module,version,packager):
        _,result,pins=archive.load(module.PACKET,helper,pin=module.PIN,version=version,
            labels=('observations','builds','objects'),packager=packager)
        return result['observations'],pins

    manifest,loaded,pins=load()
    files,builds=loaded['observations'],loaded['builds']
    obj=helper.GitObjects()
    blobs={}

    def source(collection,prefix,head,count):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        members={n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')}
        need(identity['head']==head and len(hashes)==count and set(hashes)==set(identity['committed_blobs'])==members,
             'five-world exact original source closure')
        result={}
        for name,value in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(name)]
            blob=obj.tree(head).get(name)
            if blob and blob not in blobs:
                blobs[blob]=obj.body(head,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==value and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob) or old.HISTORICAL_CHECKOUTS.get(name)==(value,blob)),
                 'five-world exact original checkout and Git source')
            result[name]=raw
        return result

    first=source(builds,'role-five-worlds-build1',FIRST,49)
    miss=helper.decode(builds['role-five-worlds-build1/build-failure.json'])
    need(miss['target']=='role-five-worlds' and miss['returncode']==2 and
         b'C4456' in builds['role-five-worlds-build1/build.log'] and
         builds['logs/role-five-worlds-build1.exit'].strip()==b'1','five-world preserved compiler miss')
    capture=source(files,'normal',ORIGIN,128)
    need(capture==source(files,'optimized',ORIGIN,128),'five-world shared main reference and source')
    identities={}
    for path,head,count,target,modes in (
        ('role-five-worlds-build2',FAILED,49,'role-five-worlds',
         ('failed-normal','failed-optimized','pre-control-normal','pre-control-optimized')),
        ('role-five-worlds-build3',ORIGIN,49,'role-five-worlds',('normal','optimized')),
        ('role-five-family-regression-build1',FAILED,49,'role-family-storage',('family-regression','policy-regression')),
        ('role-five-resume-regression-build1',FAILED,45,'role-checkpoint-resume',('resume-regression',)),
    ):
        captured=source(builds,path,head,count)
        raw=builds[path+'/native-exact-build-manifest.json']
        build=helper.decode(raw)
        need(build['target']==target and build['source_sha256']=={n:digest(b) for n,b in captured.items()} and
             builds['logs/'+path+'.exit'].strip()==b'0','five-world exact prior native build and original exit')
        for mode in modes:
            mode_head=ORIGIN if mode in ('normal','optimized') else ORDERED if mode.startswith('pre-control') else FAILED
            mode_count={'resume-regression':116,'family-regression':126,'policy-regression':128}.get(mode,128)
            sources=capture if mode in ('normal','optimized') else source(files,mode,mode_head,mode_count)
            need(files[mode+'/native-build-manifest.json']==raw and all(sources[n]==b for n,b in captured.items()),
                 'five-world exact build source linkage')
            identities[mode]=build,digest(raw),mode_head
        if path=='role-five-worlds-build2':
            need(set(first)==set(captured) and {n for n in first if first[n]!=captured[n]}==
                 {'native/virtual_sparse_strategy_epoch.hpp'},'five-world bounded compiler warning fix')

    for mode in ('reference-normal','reference-optimized','first-reference-normal','first-reference-optimized'):
        source(files,mode,FIRST_REFERENCE if mode.startswith('first') else ORDERED,85)
    for name in ('role-five-worlds-normal4','role-five-worlds-optimized4','role-five-worlds-normal3',
                 'role-five-worlds-optimized3','role-fifth-reference-normal2','role-fifth-reference-optimized2',
                 'role-fifth-reference-normal1','role-fifth-reference-optimized1','role-five-family-regression1',
                 'role-five-policy-regression1','role-five-resume-regression1'):
        need(files['logs/'+name+'.exit'].strip()==b'0' and files['logs/'+name+'.stderr']==b'',
             'five-world exact successful original controller exit')
    report=helper.decode(files['normal/result.json'])
    reference=helper.decode(files['reference-normal/result.json'])
    need(files['normal/result.json']==files['optimized/result.json'] and digest(files['normal/result.json'])==NATIVE_REPORT and
         files['reference-normal/result.json']==files['reference-optimized/result.json'] and
         digest(files['reference-normal/result.json'])==REFERENCE_REPORT and
         report['native_calls']==17 and report['coordinates']==18781 and report['quality_gate'] is None and
         reference['native_calls']==0 and reference['quality_gate'] is None,'five-world original paired reports')
    processes,_=helper.process_receipts(files)

    from scripts.run_opponent_action_study import closure

    def current():
        names=closure(('scripts/run_role_five_worlds_matrix.py',))
        need(set(names)<=set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names),
             'five-world clean complete replay source')
        for n,raw in names.items():
            need(raw.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n'),'five-world pinned current math')
        return {n:digest(b) for n,b in names.items()}

    sources_before=current()
    from scripts.run_role_five_worlds_matrix import CONTROL, DOMAIN, cases, retained
    from tests.role_fifth_world_reference import FifthReference, MAX_START, fourth_image, resources
    from tests.role_five_worlds_wire_reference import forecast, request, verify
    from tests.role_checkpoint_continuous_reference import take_world
    from tests.virtual_role_walk_wire_reference import Reader

    previous,prior_pins=retained()
    actions,results,refusals=[],[],[]
    reported={r['case']:r for r in reference['cases']}
    known_exits={}

    def observe(mode,label,argv,code):
        name=mode+'/'+label
        known_exits[name]=code
        build,mark,head=identities[mode]
        inv=helper.decode(files[name+'-invocation.json'])
        need(inv['argv']==[build['executable'],*argv] and inv['source_head']==head and
             inv['executable_sha256']==build['executable_sha256'] and inv['build_manifest_sha256']==mark and
             inv['stdin_bytes']==inv['automatic_retries']==0 and files[name+'/request.bin']==b'' and
             processes[name]['exit']==code,'five-world exact native invocation and actual exit')

    def raw_case(label,given=None,reason=None,variant_request='request-file.bin'):
        value=None
        code=0 if reason is None else 2
        for mode in ('normal','optimized'):
            name=mode+'/'+label
            case=label.split('/')[0]
            inv=helper.decode(files[name+'-invocation.json'])
            if given is None:
                argv=['--typed-controls']
            else:
                base_path=PureWindowsPath(inv['cwd']).parent/('role-five-worlds-'+mode+'4')/case/variant_request
                need(files[mode+'/'+case+'/'+variant_request]==given,'five-world exact original request file')
                argv=[str(base_path)]
            observe(mode,label,argv,code)
            out,err=(files[name+'/'+n+'.bin'] for n in ('stdout','stderr'))
            need((bool(out),bool(err))==(code==0,code==2) and (reason is None or reason.encode() in err) and
                 (value is None or value==out),'five-world exact paired native record or private refusal')
            value=out
        actions.append({'mode':label,'expected_exit':code,'diagnostic':reason})
        return value

    need(raw_case('typed-controls').splitlines()==CONTROL,'five-world separately exercised capacity controls')
    for label,profile,seed,start in cases():
        given=request(profile,seed,start)
        if start>MAX_START:
            raw_case(label+'/lifetime',given,DOMAIN)
            refusals.append(label)
            continue
        old_wire=previous['normal/'+label+'/continuous/stdout.bin']
        image=fourth_image(old_wire)
        oracle=FifthReference(profile,seed,start)
        oracle.load(image)
        suffix=oracle.advance()
        r=reported[label]
        need(r['forecast']==resources(profile) and r['reference_actual']==oracle.meter.receipt() and
             (r['raw_sha256'],r['state_sha256'],r['input_state_sha256'],r['source_t4_sha256'])==
             (digest(suffix[0]),digest(suffix[1]),digest(image),digest(old_wire)),
             'five-world fresh independent reference exactly reproduces retained report')
        for mode in ('reference-normal','reference-optimized','normal','optimized'):
            names=('fifth-world.bin','fifth-state.bin') if mode.startswith('reference') else ('independent-world.bin','independent-state.bin')
            need(tuple(files[mode+'/'+label+'/'+n] for n in names)==suffix,'five-world exact independent suffix in all modes')
        for mode in ('first-reference-normal','first-reference-optimized'):
            need(files[mode+'/'+label+'/fifth-state.bin']==suffix[1],'five-world initial row-order fix preserved the exact final policy')
        raw=raw_case(label+'/five',given)
        result={**verify(raw,profile,seed,start,old_wire,suffix),'case':label,'native_sha256':digest(raw),
                'fifth_world_sha256':digest(suffix[0]),'fifth_state_sha256':digest(suffix[1])}
        # The wire verifier returns tuples for typed cell counts. Saved JSON
        # represents these as arrays; compare the same serialized schema.
        result=json.loads(json.dumps(result))
        need(all(helper.decode(files[mode+'/'+label+'/result.json'])==result for mode in ('normal','optimized')),
             'five-world complete independent numerical and typed case replay')
        results.append(result)
        if label=='profile-0-ascending':
            for variant,bad,reason in (
                ('four',request(profile,seed,start,4),DOMAIN),('six',request(profile,seed,start,6),DOMAIN),
                ('profile',request(2,seed,start),DOMAIN),('trailing',given+b'\0','role input trailing bytes'),
            ):
                raw_case(label+'/'+variant,bad,reason,variant+'-request.bin')
    need(report['forecast']==list(forecast()) and results==report['cases'] and actions==report['actions'] and
         refusals==reference['absolute_lifetime_refusals'] and len(results)==10 and len(refusals)==2,
         'five-world whole original scientific report')

    def unordered_rows(raw):
        count=struct.unpack_from('<Q',raw,128)[0]
        cursor=432
        mapping={}
        for _ in range(count):
            m=struct.unpack_from('<6Q',raw,cursor)
            end=cursor+48+72*m[4]
            need(m[:3] not in mapping and 2<=m[4]<=4 and end<=len(raw),'five-world first failure complete raw key')
            mapping[m[:3]]=raw[cursor:end]
            cursor=end
        return raw[:432],mapping,raw[cursor:]

    for mode in ('normal','optimized'):
        pre='pre-control-'+mode
        early='failed-'+mode
        early_log='logs/role-five-worlds-'+mode+'2'
        need(files[early_log+'.exit'].strip()==b'1' and b'raw trajectory at 5' in files[early_log+'.stderr'],
             'five-world original failed serializer comparison')
        misordered=files[early+'/profile-0-zero/independent-world.bin']
        wire=files[early+'/profile-0-zero/five/stdout.bin']
        trace=Reader(wire,505064);trace.take(200)
        for i in range(1,6):
            staged=take_world(trace,i)
        need(misordered!=staged and unordered_rows(misordered)==unordered_rows(staged) and
             staged==files[mode+'/profile-0-zero/independent-world.bin'],'five-world first difference confined to raw row order')
        for sub,control in ((pre,CONTROL[:1]),(early,CONTROL[:1])):
            need(files[sub+'/typed-controls/stdout.bin'].splitlines()==control,'five-world exact original allocation control')
        for sub,variants in ((pre,actions),(early,actions[:2])):
            number=3 if sub==pre else 2
            for item in variants:
                action=item['mode']
                inv=helper.decode(files[sub+'/'+action+'-invocation.json'])
                if action=='typed-controls':
                    argv=['--typed-controls']
                else:
                    case,variant=action.split('/')
                    name=variant+'-request.bin' if item['diagnostic'] and variant!='lifetime' else 'request-file.bin'
                    path=PureWindowsPath(inv['cwd']).parent/f'role-five-worlds-{mode}{number}'/case/name
                    argv=[str(path)]
                    need(files[sub+'/'+case+'/'+name]==files[mode+'/'+case+'/'+name],'five-world exact original matching request')
                observe(sub,action,argv,item['expected_exit'])
                if action!='typed-controls':
                    for stream in ('stdout','stderr'):
                        need(files[sub+'/'+action+'/'+stream+'.bin']==files[mode+'/'+action+'/'+stream+'.bin'],
                             'five-world earlier outputs exactly match the successful final executable')

    parent_pins=[]
    total_binary=0
    for mode,module,version,packager,expected_count in (
        ('family-regression',family,'role-family-storage','package_role_family_storage2.py.txt',84),
        ('policy-regression',policy,'role-policy-storage','package_role_policy_storage1.py.txt',84),
        ('resume-regression',resumed,'role-checkpoint-resume','package_role_checkpoint_resume1.py.txt',100),
    ):
        prior,prior_pin=load_parent(module,version,packager)
        parent_pins.append((module,version,packager,prior_pin))
        old_report=helper.decode(prior['normal/result.json'])
        new_report=helper.decode(files[mode+'/result.json'])
        need(all(new_report[k]==old_report[k] for k in old_report if k not in ('source_head','source_files')),
             'five-world rebuilt earlier strategy result unchanged')
        names={n.split('/',1)[1] for n in files if n.startswith(mode+'/') and n.endswith('.bin')}
        need(len(names)==expected_count and names=={n.split('/',1)[1] for n in prior if n.startswith('normal/') and n.endswith('.bin')}
             and all(files[mode+'/'+n]==prior['normal/'+n] for n in names),'five-world exact earlier native binary members')
        total_binary+=len(names)
        prior_procs,_=helper.process_receipts(prior)
        for p,v in prior_procs.items():
            if p.startswith('normal/'):
                action=p.split('/',1)[1]
                inv=helper.decode(files[mode+'/'+action+'-invocation.json'])
                historic=helper.decode(prior[p+'-invocation.json'])
                argv=inv['argv'][1:]
                if action=='controls':
                    need(argv==historic['argv'][1:],'five-world exact historical control arguments')
                else:
                    root=PureWindowsPath(inv['cwd']).parent/('role-five-'+mode+'1')
                    need(root in PureWindowsPath(argv[0]).parents and argv[1:]==historic['argv'][2:],
                         'five-world exact rebuilt historical arguments and directory')
                observe(mode,action,argv,v['exit'])
    need(len(known_exits)==145 and {n:r['exit'] for n,r in processes.items()}==known_exits and total_binary==268 and
         current()==sources_before and bootstrap()==before and load()[2]==pins and retained()[1]==prior_pins and
         all(load_parent(m,v,p)[1]==pin for m,v,p,pin in parent_pins),
         'five-world complete verified process inventory and input stability')
    return {'status':'verified-native-five-worlds-saved-replay-passed','source_head':ORIGIN,
            'complete_work':report['forecast'][0],'coordinates_per_mode':report['coordinates'],
            'original_native_processes':len(known_exits),'prior_binary_members_reproduced':total_binary,
            'compiler_returncode':miss['returncode'],'stored_expanded_bytes':manifest['stored_expanded_bytes'],
            'native_calls':0,'archived_source_executed':False,'quality_gate':None}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet',nargs='?',type=Path,default=PACKET)
    print(json.dumps(replay(parser.parse_args().packet),indent=2))
