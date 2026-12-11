"""Authenticate and independently replay original seeded native checkpoints."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'benchmarks/results/role-seeded-checkpoint-v1'
PIN=(1521,'9b31ea7dd97ecbeef9abbafe04aab60dabaaa576e0aebd51918f851cac20724d')
BUILD='a6aca3fd9092ce6fee9b4da078ca432e47e0a367'
STUDY='a6db5184e2a90a2ed688eae5dbe91cc5a4fb6768'
REFUSALS=('reject-foreign-format','reject-version','reject-profile','reject-lifetime',
          'reject-epoch-overflow','reject-truncated','reject-trailing','reject-oversize')
MUTATIONS=('seed','epoch','source-reservation','logical-raw-root','hash-block-receipt','source-work','parent-work')


def replay(packet=PACKET):
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as old
    from scripts import replay_role_final_checkpoint as historical
    need=base.need
    digest=lambda raw:sha256(raw).hexdigest()

    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_seeded_checkpoint.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'seeded checkpoint committed reader')
        return prior,digest(raw)

    before=bootstrap()
    need(not any(n=='tests' or n.startswith(('tests.','pokerlab')) for n in sys.modules),'seeded checkpoint fresh math')

    def load():
        return archive.load(packet,helper,pin=PIN,version='role-seeded-checkpoint',
                            labels=('observations','builds','objects'),packager='package_role_seeded_checkpoint1.py.txt')

    manifest,loaded,pins=load()
    files,builds=loaded['observations'],loaded['builds']

    class Objects(helper.GitObjects):
        def __init__(self):
            super().__init__()
            self.by_blob={}
        def body(self,head,name):
            blob=self.tree(head).get(name)
            if blob not in self.by_blob:
                self.by_blob[blob]=super().body(head,name)
            return self.by_blob[blob]

    objects=Objects()

    def source(members,prefix,head,count):
        data=helper.decode(members[prefix+'/source-identity.json'])
        hashes=data['raw_sha256']
        need(data['head']==head and len(hashes)==count and set(hashes)==set(data['committed_blobs']) and
             set(hashes)=={n[len(prefix+'/source/'):] for n in members if n.startswith(prefix+'/source/')},
             'seeded checkpoint original complete source inventory')
        captured={}
        for name,sha in hashes.items():
            raw=members[prefix+'/source/'+helper.safe_name(name)]
            blob=objects.tree(head).get(name)
            need(digest(raw)==sha and data['committed_blobs'][name]==blob and
                 (helper.source_bytes_match(raw,objects.body(head,name),name,blob) or
                  old.HISTORICAL_CHECKOUTS.get(name)==(sha,blob)), 'seeded checkpoint original raw/Git source')
            captured[name]=raw
        return captured

    identities={}
    for mode,name,count,target in (
        ('seeded','role-seeded-checkpoint-build1',41,'role-seeded-checkpoint'),
        ('supplied','role-seeded-tape-comparator-build1',37,'role-final-checkpoint'),
    ):
        captured=source(builds,name,BUILD,count)
        raw=builds[name+'/native-exact-build-manifest.json']
        build=helper.decode(raw)
        need(build['target']==target and build['source_sha256']=={n:digest(b) for n,b in captured.items()} and
             builds['logs/'+name+'.exit'].strip()==b'0','seeded checkpoint actual build exit and raw source')
        identities[mode]=(raw,build,captured)
    captured=source(files,'normal',STUDY,63)
    regression_source=source(files,'regression',STUDY,97)
    need(captured==source(files,'optimized',STUDY,63) and
         all(captured[n]==b for identity in identities.values() for n,b in identity[2].items()) and
         all(regression_source[n]==b for n,b in identities['supplied'][2].items()),
         'seeded checkpoint exact paired and regression build linkage')

    original,_=helper.process_receipts(files)
    expected={}
    reports={}
    for mode in ('normal','optimized','regression'):
        regression=mode=='regression'
        name='role-seeded-supplied-regression1' if regression else 'role-seeded-checkpoint-matrix1-'+mode
        report=helper.decode(files[mode+'/result.json']);reports[mode]=report
        need(report['source_head']==STUDY and report['source_files']==(97 if regression else 63) and
             len(report['cases'])==12 and report['native_calls']==(19 if regression else 32) and
             files['logs/'+name+'.exit'].strip()==b'0', 'seeded checkpoint original study exits and census')
        if regression:
            need(files[mode+'/native-build-manifest.json']==identities['supplied'][0],
                 'seeded unchanged supplied regression build')
        else:
            need(all(files[mode+'/'+k+'-build.json']==v[0] for k,v in identities.items()), 'seeded original builds attached')
        for index,result in enumerate(report['cases']):
            prefix=mode+'/'+result['case']
            need(result==helper.decode(files[prefix+'/result.json']),'seeded checkpoint original case receipt linkage')
            if regression:
                valid=('checkpoint',)
                rejects=tuple('reject-'+s for s in result['native_refusals'])
                need(rejects==(('reject-version','reject-lifetime','reject-selector','reject-ticket-width','reject-short-tape',
                                'reject-trailing','reject-oversize') if index==0 else ()), 'seeded historical regression refusal census')
            else:
                valid=('seeded','supplied')
                rejects=tuple(result['native_refusals'])
                need(rejects==(REFUSALS if index==0 else ()) and tuple(result['wire_mutations'])==(MUTATIONS if index==0 else ()),
                     'seeded checkpoint exact original guard census')
            for label in (*valid,*rejects):
                proc=prefix+'/'+label
                need(proc not in expected,'seeded duplicate original process')
                exit_code=0 if label in valid else 2
                expected[proc]=exit_code
                inv=helper.decode(files[proc+'-invocation.json'])
                if regression:
                    carrier='supplied'; command=inv['command']
                    input_name='request.bin' if exit_code==0 else label[7:]+'-request.bin'
                    digest_key='sha256' if exit_code==0 else None
                else:
                    carrier='supplied' if label=='supplied' else 'seeded'
                    command=inv['argv']; input_name=label+'-request.bin'
                    digest_key=label+'_sha256' if exit_code==0 else None
                    need(inv['mode']==carrier and inv['request_sha256']==digest(files[prefix+'/'+input_name]),
                         'seeded request hash and selected target')
                build_bytes,build,_=identities[carrier]
                request_path=PureWindowsPath(inv['cwd']).parent/name/result['case']/input_name
                need(command==[build['executable'],str(request_path)] and inv['source_head']==STUDY and
                     inv['build_manifest_sha256']==digest(build_bytes) and inv['executable_sha256']==build['executable_sha256'] and
                     inv['stdin_bytes']==0 and inv['automatic_retries']==0 and files[proc+'/request.bin']==b'' and
                     (bool(files[proc+'/stdout.bin']),bool(files[proc+'/stderr.bin']))==(exit_code==0,exit_code==2) and
                     (digest_key is None or result[digest_key]==original[proc]['stdout_sha256']),
                     'seeded checkpoint exact invocation, response and private stream')
    need(len(expected)==83 and {p:r['exit'] for p,r in original.items()}==expected,'seeded exact actual native process inventory')

    from scripts.run_opponent_action_study import closure

    def current_math():
        names=closure(('scripts/run_role_seeded_checkpoint_matrix.py','tests/role_seeded_checkpoint_reference.py',
                      'tests/test_native_exact_reach.py','tests/virtual_frozen_run_control.py'))
        need(set(names)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*names),
             'seeded complete current committed reference')
        for n,b in names.items():
            need(b.replace(b'\r\n',b'\n')==captured[n].replace(b'\r\n',b'\n'),'seeded current reference source pin')
        return {n:digest(b) for n,b in names.items()}

    math_before=current_math()

    def load_previous():
        return archive.load(historical.PACKET,helper,pin=historical.PIN,version='role-final-checkpoint',
                            labels=('observations','builds','objects'),packager='package_role_final_checkpoint1.py.txt')

    _,previous,previous_pins=load_previous()
    for result in reports['regression']['cases']:
        label=result['case'];saved=previous['observations']
        need(files['regression/'+label+'/checkpoint/stdout.bin']==saved['normal/'+label+'/checkpoint/stdout.bin'] and
             files['regression/'+label+'/request.bin']==saved['normal/'+label+'/request.bin'],
             'seeded shared walker historical supplied checkpoint byte regression')

    from scripts.run_role_seeded_checkpoint_matrix import cases
    from tests.role_seeded_checkpoint_reference import SeededContext,verify
    confirmed=[]
    for label,profile,seed,start in cases():
        prefix,other='normal/'+label,'optimized/'+label
        ctx=SeededContext(profile,seed,start);ctx.run()
        raw=files[prefix+'/seeded/stdout.bin'];supplied=files[prefix+'/supplied/stdout.bin']
        need(raw==files[other+'/seeded/stdout.bin'] and supplied==files[other+'/supplied/stdout.bin'] and
             ctx.seeded_request==files[prefix+'/seeded-request.bin']==files[other+'/seeded-request.bin'] and
             ctx.request()==files[prefix+'/supplied-request.bin']==files[other+'/supplied-request.bin'],
             'seeded exact paired output and independent ticket generation')
        result,core=verify(raw,ctx,seeded=True)
        need(core==supplied,'seeded complete supplied-wire reconstruction')
        result=helper.decode(json.dumps(result).encode())
        for mode,base_path in (('normal',prefix),('optimized',other)):
            report=next(item for item in reports[mode]['cases'] if item['case']==label)
            need(all(report[k]==v for k,v in result.items()),'seeded all current derived metrics')
            for name in report['wire_mutations']:
                try:
                    verify(files[base_path+'/'+name+'-mutant.bin'],ctx,seeded=True)
                except ValueError:
                    pass
                else:
                    raise ValueError('seeded altered original wire accepted: '+name)
        confirmed.append({'case':label,'output_sha256':digest(raw),**result})
    need(load()[2]==pins and load_previous()[2]==previous_pins and current_math()==math_before and bootstrap()==before,
         'seeded replay final raw-source and packet drift')
    return {'status':'seeded-checkpoint-saved-replay-passed','build_head':BUILD,'study_head':STUDY,
            'original_native_processes':len(expected),'stored_expanded_bytes':manifest['stored_expanded_bytes'],
            'historical_supplied_checkpoint_byte_matches':12,'seeded_request_bytes':sum(x['seeded_request_bytes'] for x in confirmed),
            'supplied_request_bytes':sum(x['tape_request_bytes'] for x in confirmed),
            'all_numeric_coordinates':sum(x['all_numeric_coordinates'] for x in confirmed),
            'exported_numeric_coordinates':sum(x['exported_numeric_coordinates'] for x in confirmed),
            'cases':confirmed,'native_calls':0,'archived_source_executed':False,'quality_gate':None}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('packet',nargs='?',type=Path,default=PACKET)
    print(json.dumps(replay(p.parse_args().packet),indent=2))
