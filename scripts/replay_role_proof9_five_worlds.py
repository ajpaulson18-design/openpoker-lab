"""Recheck native nine-card five-world evidence, without running a trainer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
PACKET=ROOT/'benchmarks/results/role-proof9-five-worlds-v1'
PIN=(1520,'24482ea8aeb62920d3308b047ad5acaed7b4b2030bc596d4f8b02695106d7789')
ORIGIN='c77a4959d7fb0e6b00afe19ec5ff16a4b2fdc8e2'
VERSION='role-proof9-five-worlds'


def replay(packet=PACKET):
    from scripts import joint_evidence_archive as archive, replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper, replay_single_pass_packet as old
    from scripts import replay_role_five_worlds as previous, replay_role_seeded_checkpoint as seeded
    from scripts import replay_role_proof9_quality as reference
    need=base.need
    digest=lambda raw:sha256(raw).hexdigest()

    def bootstrap():
        original=base.bootstrap()
        name='scripts/replay_role_proof9_five_worlds.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',original[0]+':'+name)),
             'proof9 native committed replay')
        return original,digest(raw)

    before=bootstrap()

    def load():
        return archive.load(packet,helper,pin=PIN,version=VERSION,
            labels=('observations','builds','objects'),packager='package_role_proof9_five_worlds1.py.txt')

    def parent(module,version,packager):
        _,data,pins=archive.load(module.PACKET,helper,pin=module.PIN,version=version,
            labels=('observations','builds','objects'),packager=packager)
        return data['observations'],pins

    manifest,data,pins=load()
    files,builds=data['observations'],data['builds']
    obj=helper.GitObjects()
    blobs={}

    def source(collection,prefix,expected_count=None,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        members={n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')}
        need(identity['head']==ORIGIN and (expected_count is None or len(hashes)==expected_count) and
             set(hashes)==set(identity['committed_blobs'])==members and
             (mode is None or identity['python_optimized']==mode),'proof9 native complete original source inventory')
        result={}
        for n,h in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(n)]
            blob=obj.tree(ORIGIN).get(n)
            if blob and blob not in blobs:
                blobs[blob]=obj.body(ORIGIN,n)
            need(blob and identity['committed_blobs'][n]==blob and digest(raw)==h and
                 (helper.source_bytes_match(raw,blobs[blob],n,blob) or
                  old.HISTORICAL_CHECKOUTS.get(n)==(h,blob)),'proof9 native exact historical Git source')
            result[n]=raw
        return result

    mode_sources={mode:source(files,mode,count,flag) for mode,count,flag in
                  (('normal',129,0),('optimized',129,1),('full52',128,0),('seeded',63,0))}
    capture=mode_sources['normal']
    need(capture==mode_sources['optimized'],'proof9 native exact paired sources')
    identities={}
    for name,target,attachments in (
        ('role-proof9-five-worlds-build1','role-proof9-five-worlds',(('normal','native-build-manifest.json'),('optimized','native-build-manifest.json'))),
        ('role-proof9-full52-regression-build1','role-five-worlds',(('full52','native-build-manifest.json'),)),
        ('role-proof9-seeded-regression-build1','role-seeded-checkpoint',(('seeded','seeded-build.json'),)),
        ('role-proof9-supplied-regression-build1','role-final-checkpoint',(('seeded','supplied-build.json'),)),
    ):
        captured=source(builds,name)
        raw=builds[name+'/native-exact-build-manifest.json']
        built=helper.decode(raw)
        need(built['target']==target and built['source_sha256']=={n:digest(b) for n,b in captured.items()} and
             builds['logs/'+name+'.exit'].strip()==b'0','proof9 native exact successful build')
        for mode,member in attachments:
            current=mode_sources[mode]
            need(files[mode+'/'+member]==raw and all(current[n]==b for n,b in captured.items() if n in current),
                 'proof9 native observed build and source linkage')
            identities[(mode,member)]=built,digest(raw)
    for name in ('role-proof9-five-worlds-normal1','role-proof9-five-worlds-optimized1',
                 'role-proof9-full52-regression1','role-proof9-seeded-regression1'):
        need(files['logs/'+name+'.exit'].strip()==b'0' and files['logs/'+name+'.stderr']==b'',
             'proof9 native actual successful matrix exit')

    from scripts.run_opponent_action_study import closure

    def current_math():
        names=closure(('scripts/run_role_proof9_five_worlds_matrix.py',))
        need(set(names)<=set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names),
             'proof9 native current clean complete replay closure')
        for name,raw in names.items():
            need(raw.replace(b'\r\n',b'\n')==capture[name].replace(b'\r\n',b'\n'),
                 'proof9 native pinned current math')
        return {n:digest(b) for n,b in names.items()}

    math_before=current_math()
    from tests.role_proof9_five_worlds_wire_reference import forecast,request,verify
    from tests.role_proof9_quality_reference import SEEDS
    saved,reference_pins=parent(reference,'role-proof9-quality','package_role_proof9_quality2.py.txt')
    full52,full52_pins=parent(previous,'role-five-worlds','package_role_five_worlds4.py.txt')
    seeded52,seeded_pins=parent(seeded,'role-seeded-checkpoint','package_role_seeded_checkpoint1.py.txt')

    processes,_=helper.process_receipts(files)
    expected={}
    actions=[]
    results=[]

    def observe(label,given,reason=None):
        raw=None
        code=0 if reason is None else 2
        for mode in ('normal','optimized'):
            prefix=mode+'/'+label
            inv=helper.decode(files[prefix+'-invocation.json'])
            build,mark=identities[(mode,'native-build-manifest.json')]
            request_path=PureWindowsPath(inv['cwd']).parent/('role-proof9-five-worlds-'+mode+'1')/(label+'-request.bin')
            need(inv['argv']==[build['executable'],str(request_path)] and inv['source_head']==ORIGIN and
                 inv['executable_sha256']==build['executable_sha256'] and inv['build_manifest_sha256']==mark and
                 inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(given) and
                 given==files[prefix+'-request.bin'] and files[prefix+'/request.bin']==b'' and
                 processes[prefix]['exit']==code,'proof9 native actual invocation and receipt')
            out,err=(files[prefix+'/'+n+'.bin'] for n in ('stdout','stderr'))
            need((bool(out),bool(err))==(code==0,code==2) and (reason is None or reason.encode() in err) and
                 (raw is None or raw==out),'proof9 native exact paired result or private refusal')
            raw=out
            expected[prefix]=code
        actions.append({'mode':label,'expected_exit':code,'diagnostic':reason})
        return raw

    for i,seed in enumerate(SEEDS):
        label=f'seed{i}'
        prefix=f'attempt2/{i}/normal'
        report=saved[prefix+'/result.json']
        policy=saved[prefix+'/policy-5.json']
        need(digest(report)==reference.REPORTS[i] and
             report==saved[prefix.replace('/normal','/optimized')+'/result.json'] and
             policy==saved[prefix.replace('/normal','/optimized')+'/policy-5.json'],
             'proof9 native exact independent policy and report')
        wire=observe(label,request(seed))
        result,canonical=verify(wire,seed,helper.decode(report),policy)
        result.update(seed_index=i,native_sha256=digest(wire),reference_report_sha256=digest(report),
                      reference_policy_sha256=digest(policy),canonical_state_sha256=digest(canonical))
        result=json.loads(json.dumps(result))
        need(result['quality_gate'] is False and all(
             helper.decode(files[m+'/'+label+'/result.json'])==result and
             files[m+'/'+label+'/canonical-state.bin']==canonical for m in ('normal','optimized')),
             'proof9 native exact independent numerical data and target miss')
        results.append(result)
    reason='five-world role lifetime, profile or absolute start'
    for label,given,diagnostic in (
        ('wrong-profile',request(SEEDS[0],profile=0),reason),
        ('wrong-count',request(SEEDS[0],count=4),reason),
        ('wrong-start',request(SEEDS[0],start=1),reason),
        ('unknown-seed',request(bytes([1])*32),'proof9 role quality seed outside fixed study'),
        ('trailing',request(SEEDS[0])+b'\0','role input trailing bytes'),
    ):
        observe(label,given,diagnostic)
    report={'status':'verified-native-proof9-five-worlds-completed','source_head':ORIGIN,'source_files':129,
            'forecast':list(forecast()),'results':results,'actions':actions,
            'coordinates':sum(x['coordinates'] for x in results),'native_calls':len(actions),'quality_gate':False}
    need(files['normal/result.json']==files['optimized/result.json'] and
         helper.decode(files['normal/result.json'])==report and report['coordinates']==5082,
         'proof9 native complete original quality report')

    def binaries(collection,prefix):
        return {n[len(prefix)+1:]:raw for n,raw in collection.items()
                if n.startswith(prefix+'/') and n.endswith('.bin') and '/source/' not in n}

    counts={}
    for mode,old_files,number in (('full52',full52,17),('seeded',seeded52,32)):
        current=binaries(files,mode)
        old_binary=binaries(old_files,'normal')
        need(current==old_binary,'proof9 native historical full52 binary regression '+mode)
        counts[mode]=len(current)
        historical,_=helper.process_receipts(old_files)
        subset={n[len('normal/'):]:r for n,r in historical.items() if n.startswith('normal/')}
        actual={n[len(mode)+1:]:r for n,r in processes.items() if n.startswith(mode+'/')}
        need(subset==actual and len(actual)==number,'proof9 native historical raw process regression '+mode)
        for name,receipt in actual.items():
            expected[mode+'/'+name]=receipt['exit']
    need(set(expected)==set(processes) and len(processes)==65 and
         all(processes[n]['exit']==v for n,v in expected.items()),'proof9 native complete actual exit inventory')
    need(bootstrap()==before and current_math()==math_before and load()[2]==pins and
         parent(reference,'role-proof9-quality','package_role_proof9_quality2.py.txt')[1]==reference_pins and
         parent(previous,'role-five-worlds','package_role_five_worlds4.py.txt')[1]==full52_pins and
         parent(seeded,'role-seeded-checkpoint','package_role_seeded_checkpoint1.py.txt')[1]==seeded_pins,
         'proof9 native final source and packet stability')
    return {'status':'native-proof9-five-worlds-saved-replay-passed','source_head':ORIGIN,
            'native_original_exits':len(processes),'coordinates_per_mode':report['coordinates'],
            'historical_binary_members':counts,'forecast':report['forecast'],'results':results,'quality_gate':False,
            'stored_expanded_bytes':manifest['stored_expanded_bytes'],'native_calls':0,'archived_source_executed':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet',nargs='?',type=Path,default=PACKET)
    print(json.dumps(replay(parser.parse_args().packet),indent=2))
