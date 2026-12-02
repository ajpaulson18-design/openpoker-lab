"""Authenticate prior compact image checks and replay every independent row proof."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
import sys

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'benchmarks/results/role-checkpoint-image-v1'
PIN=(1502,'bc4cbb2cd0596cb0b9a2b1b63096f967b72e6e9fec5c96297d1e3157f45f7456')
BUILD='da1a677272aebb0bf876c33fe39dce344999b8f5'
STUDY='6fc942085c8da7a5f2bc723b0846a1cd97dd6bcc'


def replay(packet=PACKET):
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as old
    from scripts import replay_role_seeded_checkpoint as parent
    need=base.need
    digest=lambda raw:sha256(raw).hexdigest()

    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_checkpoint_image.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'checkpoint image committed reader')
        return prior,digest(raw)

    before=bootstrap()
    need(not any(n=='tests' or n.startswith(('tests.','pokerlab')) for n in sys.modules),'checkpoint image fresh math')

    def load():
        return archive.load(packet,helper,pin=PIN,version='role-checkpoint-image',
                            labels=('observations','builds','objects'),packager='package_role_checkpoint_image1.py.txt')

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
             'checkpoint image exact original source closure')
        captured={}
        for name,sha in hashes.items():
            raw=members[prefix+'/source/'+helper.safe_name(name)]
            blob=objects.tree(head).get(name)
            need(digest(raw)==sha and data['committed_blobs'][name]==blob and
                 (helper.source_bytes_match(raw,objects.body(head,name),name,blob) or
                  old.HISTORICAL_CHECKOUTS.get(name)==(sha,blob)),'checkpoint image original Git and raw files')
            captured[name]=raw
        return captured

    prefix='role-checkpoint-image-build1'
    build_sources=source(builds,prefix,BUILD,36)
    raw_build=builds[prefix+'/native-exact-build-manifest.json']
    build=helper.decode(raw_build)
    need(build['target']=='role-checkpoint-image' and build['source_sha256']=={n:digest(b) for n,b in build_sources.items()} and
         builds['logs/'+prefix+'.exit'].strip()==b'0','checkpoint image exact original build/exit')
    captured=source(files,'normal',STUDY,105)
    need(captured==source(files,'optimized',STUDY,105) and all(captured[n]==raw for n,raw in build_sources.items()),
         'checkpoint image paired source and binary linkage')

    original,_=helper.process_receipts(files)
    expected={}
    reports={}
    for mode in ('normal','optimized'):
        dir_name='role-checkpoint-image-matrix1-'+mode
        report=helper.decode(files[mode+'/result.json'])
        reports[mode]=report
        need(report['source_head']==STUDY and report['source_files']==105 and report['native_calls']==28 and
             len(report['cases'])==12 and files[mode+'/native-build-manifest.json']==raw_build and
             files['logs/'+dir_name+'.exit'].strip()==b'0','checkpoint image original complete study')
        for result in report['cases']:
            label=result['case']
            case=mode+'/'+label
            need(result==helper.decode(files[case+'/result.json']) and
                 len(result['refusals'])==(16 if label=='profile-0-ascending' else 0),'checkpoint image exact case/guard census')
            for action in ('validated',*('reject-'+n for n in result['refusals'])):
                proc=case+'/'+action
                need(proc not in expected,'checkpoint image no duplicate process')
                exit_code=0 if action=='validated' else 2
                expected[proc]=exit_code
                inv=helper.decode(files[proc+'-invocation.json'])
                request_file=action+'-image.bin'
                request_path=PureWindowsPath(inv['cwd']).parent/dir_name/label/request_file
                need(inv['argv']==[build['executable'],str(request_path)] and inv['source_head']==STUDY and
                     inv['build_manifest_sha256']==digest(raw_build) and inv['executable_sha256']==build['executable_sha256'] and
                     inv['request_sha256']==digest(files[case+'/'+request_file]) and inv['stdin_bytes']==0 and
                     inv['automatic_retries']==0 and files[proc+'/request.bin']==b'' and
                     (bool(files[proc+'/stdout.bin']),bool(files[proc+'/stderr.bin']))==(exit_code==0,exit_code==2),
                     'checkpoint image exact original invocation and private process streams')
                if exit_code:
                    need(result['refusals'][action[7:]].encode() in files[proc+'/stderr.bin'],'checkpoint image exact refusal witness')
                else:
                    need(result['output_sha256']==original[proc]['stdout_sha256'],'checkpoint image original validated bytes')
    need(len(expected)==56 and {n:p['exit'] for n,p in original.items()}==expected,'checkpoint image all actual native exits')

    from scripts.run_opponent_action_study import closure
    def current():
        names=closure(('scripts/run_role_checkpoint_image_matrix.py','tests/role_checkpoint_image_reference.py',
                       'tests/test_native_exact_reach.py','tests/virtual_frozen_run_control.py'))
        need(set(names)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*names),
             'checkpoint image current complete clean reference')
        for n,b in names.items():
            need(b.replace(b'\r\n',b'\n')==captured[n].replace(b'\r\n',b'\n'),'checkpoint image reference pin')
        return {n:digest(b) for n,b in names.items()}

    math_before=current()
    def load_parent():
        return archive.load(parent.PACKET,helper,pin=parent.PIN,version='role-seeded-checkpoint',
                            labels=('observations','builds','objects'),packager='package_role_seeded_checkpoint1.py.txt')

    _,loaded_parent,parent_pins=load_parent()
    original_parent=loaded_parent['observations']
    from scripts.run_role_seeded_checkpoint_matrix import cases
    from tests.role_seeded_checkpoint_reference import SeededContext,verify as verify_seeded
    from tests.role_checkpoint_image_reference import extract,malformed,verify
    checked=[]
    for label,profile,seed,start in cases():
        prefix,other='normal/'+label,'optimized/'+label
        ctx=SeededContext(profile,seed,start)
        ctx.run()
        source=original_parent[prefix+'/seeded/stdout.bin']
        base_result,taped=verify_seeded(source,ctx,seeded=True)
        need(taped==original_parent[prefix+'/supplied/stdout.bin'] and ctx.seeded_request==original_parent[prefix+'/seeded-request.bin'],
             'checkpoint image independently replayed exact parent')
        image=extract(source)
        raw=files[prefix+'/validated/stdout.bin']
        need(image==files[prefix+'/validated-image.bin']==files[other+'/validated-image.bin'] and raw==files[other+'/validated/stdout.bin'],
             'checkpoint image exact source slice and paired native response')
        result=verify(image,raw,ctx)
        guards=list(malformed(image,ctx)) if label=='profile-0-ascending' else []
        for mode,at in (('normal',prefix),('optimized',other)):
            old_result=next(x for x in reports[mode]['cases'] if x['case']==label)
            need(all(old_result[k]==value for k,value in result.items()) and old_result['parent_pin']==list(parent.PIN) and
                 old_result['parent_sha256']==digest(source) and old_result['image_sha256']==digest(image) and
                 old_result['parent_coordinates']==base_result['all_numeric_coordinates'] and
                 old_result['refusals']=={n:msg for n,_,msg in guards},'checkpoint image exact current metrics and guard identities')
            for name,bad,_ in guards:
                need(files[at+'/reject-'+name+'-image.bin']==bad,'checkpoint image exact recreated malformed witness')
        checked.append({'case':label,'native_response_sha256':digest(raw),**result})
    need(bootstrap()==before and current()==math_before and load()[2]==pins and load_parent()[2]==parent_pins,
         'checkpoint image final source/evidence stability')
    return {'status':'compact-checkpoint-image-saved-replay-passed','build_head':BUILD,'study_head':STUDY,
            'original_native_processes':len(expected),'stored_expanded_bytes':manifest['stored_expanded_bytes'],
            'validated_rows':sum(x['rows'] for x in checked),'validated_slots':sum(x['slots'] for x in checked),
            'cases':checked,'native_calls':0,'archived_source_executed':False,'training_calls':0,'quality_gate':None}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('packet',nargs='?',type=Path,default=PACKET)
    print(json.dumps(replay(p.parse_args().packet),indent=2))
