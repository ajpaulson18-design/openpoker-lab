"""Authenticate actual proof11 sampled training and independently recompute every whole-game scalar."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-proof11-budget32-native-quality'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1750,'fd74ce3137e7711e3482b623691ffa25a3e90e8ba7ad82b6e7f527ac77c0b05f')
BUILD1='26d90a8d235517fcad9365b3f57f8d1cdeb0944d'
FIRST='bbb475f78e3182c03610077781c14ba5f5427ea4'
NATIVE='c168d09e8dd58a04b7135e67907aba98ede04aef'
FIRST_QUALITY='2ded2c5f613cc98ad5cdc9551e259f4167dcbb02'
QUALITY='e7fc40c6df7afa7c1ad0d05f864388ad93bbdf53'

def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_proof11_budget32_matrix import parents,verify_seed
    from scripts.run_role_proof11_quality_matrix import LAUNCH,MODULE
    from scripts.run_role_proof9_scheduled_matrix import retained
    from scripts import replay_role_proof9_budget32_native as old
    from tests.role_proof11_budget32_wire_reference import request,refusal,CONTROL_QUOTAS,CONTROL_ERRORS,frontdoor
    from tests.role_proof9_budget32_wire_reference import request as req9,frontdoor as front9,CONTROL_QUOTAS as quotas9,CONTROL_ERRORS as errors9
    from tests.role_proof11_sampled_reference import resource_forecast,SEEDS
    from tests.role_proof9_budget32_reference import forecast
    from tests.role_proof11_quality_phase_reference import scalar,combine,KINDS,PHASES
    need=base.need;digest=lambda b:sha256(b).hexdigest()
    norm=lambda x:json.loads(json.dumps(x))
    def bootstrap():
        prior=base.bootstrap();name='scripts/replay_role_proof11_native_quality.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'proof11 committed replay identity')
        return prior,digest(raw)
    before=bootstrap()
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof11_native_quality1.py.txt')
    manifest,packet,pins=load();files,builds=packet['observations'],packet['builds']
    obj=helper.GitObjects();blobs={}
    def source(collection,prefix,head,count,mode=None,identity=True):
        captured={n[len(prefix+'/source/'):]:b for n,b in collection.items() if n.startswith(prefix+'/source/')}
        need(len(captured)==count,'proof11 exact captured source count '+prefix)
        tree=obj.tree(head)
        if identity:
            mark=helper.decode(collection[prefix+'/source-identity.json'])
            need(mark['head']==head and set(mark['raw_sha256'])==set(mark['committed_blobs'])==set(captured) and
                 (mode is None or mark['python_optimized']==mode),'proof11 complete captured source identity '+prefix)
        for n,raw in captured.items():
            h=digest(raw);blob=tree.get(n)
            if blob and blob not in blobs:blobs[blob]=obj.body(head,n)
            need(blob and (not identity or (mark['raw_sha256'][n]==h and mark['committed_blobs'][n]==blob)) and
                 (helper.source_bytes_match(raw,blobs[blob],n,blob) or historical.HISTORICAL_CHECKOUTS.get(n)==(h,blob)),
                 'proof11 exact captured Git source '+prefix+':'+n)
        return captured
    built={}
    for path,head,target,count in (
        ('proof11-native-build1',BUILD1,'role-proof11-budget32',64),
        ('proof11-native-build2',NATIVE,'role-proof11-budget32',64),
        ('proof11-proof9-regression-build',QUALITY,'role-proof9-budget32',62)):
        src=source(builds,path,head,count)
        raw=builds[path+'/native-exact-build-manifest.json'];b=helper.decode(raw)
        need(b['target']==target and b['source_sha256']=={n:digest(v) for n,v in src.items()} and
             builds['logs/'+path+'.exit'].strip()==b'0' and not builds['logs/'+path+'.stderr'],
             'proof11 exact original successful native build')
        built[path]=(src,raw,b)
    runs={}
    for prefix,folder,head,count,mode,path in (
        ('first-native','proof11-native-normal1',FIRST,172,0,'proof11-native-build1'),
        ('normal','proof11-native-normal2',NATIVE,172,0,'proof11-native-build2'),
        ('optimized','proof11-native-optimized2',NATIVE,172,1,'proof11-native-build2'),
        ('proof9-regression','proof11-proof9-regression',QUALITY,167,0,'proof11-proof9-regression-build')):
        src=source(files,prefix,head,count,mode);bs,raw,b=built[path]
        need(files[prefix+'/native-build-manifest.json']==raw and all(src[n]==v for n,v in bs.items()),
             'proof11 exact original native source/build linkage '+prefix)
        runs[prefix]=src,folder,head,raw,b
    qsrc=source(files,'quality',QUALITY,119,0)
    firstq=source(files,'first-quality',FIRST_QUALITY,119,identity=False)
    changed='scripts/run_role_proof11_quality_matrix.py'
    need(set(qsrc)==set(firstq) and {n for n,v in qsrc.items() if v!=firstq[n]}=={changed} and
         firstq[changed].replace(b"'committed_blobs':{n:tree[n] for n in names.items()}",b"'committed_blobs':{n:tree[n] for n in names}")==qsrc[changed],
         'proof11 original pre-execution bookkeeping failure and precise correction')
    need(runs['normal'][0]==runs['optimized'][0],'proof11 paired exact native source')
    def current():
        result={}
        for prefix,src,entries in (
            ('normal',runs['normal'][0],('scripts/run_role_proof11_budget32_matrix.py',)),
            ('proof9',runs['proof9-regression'][0],('scripts/run_role_proof9_budget32_matrix.py',)),
            ('quality',qsrc,('scripts/run_role_proof11_quality_matrix.py','scripts/evaluate_role_proof11_quality_phase.py'))):
            names=closure(entries)
            need(set(names)<=set(src) and not base.git('status','--porcelain','--untracked-files=all','--',*names) and
                 all(b.replace(b'\r\n',b'\n')==src[n].replace(b'\r\n',b'\n') for n,b in names.items()),
                 'proof11 exact committed independent mathematical closure '+prefix)
            result[prefix]={n:digest(b) for n,b in names.items()}
        return result
    math_before=current()
    fixture,prior,parent_pins=parents()
    old_files,old_pin=retained(old,old.VERSION,'package_role_proof9_budget32_native1.py.txt')
    processes,_=helper.process_receipts(files);expected=set()
    def observe(prefix,label,query,reason=None,flag=None):
        run=prefix+'/'+label;_,folder,head,raw,b=runs[prefix]
        inv=helper.decode(files[run+'-invocation.json'])
        root=PureWindowsPath(inv['cwd']).parent/folder
        argv=[b['executable'],*([flag] if flag else []),str(root/(label+'-request.bin')),str(root/(label+'-storage'))]
        code=0 if reason is None else 2
        need(inv['argv']==argv and inv['source_head']==head and inv['build_manifest_sha256']==digest(raw) and
             inv['executable_sha256']==b['executable_sha256'] and inv['stdin_bytes']==inv['automatic_retries']==0 and
             inv['request_sha256']==digest(query) and files[run+'-request.bin']==query and
             not files[run+'/request.bin'] and processes[run]['exit']==code,'proof11 exact original invocation/exit '+run)
        expected.add(run)
        out,err=(files[run+'/'+n+'.bin'] for n in ('stdout','stderr'))
        need(bool(out)==(code==0) and (not err if code==0 else reason.encode() in err),'proof11 native output/refusal '+run)
        start=prefix+'/'+label+'-storage/'
        physical={n[len(start):]:v for n,v in files.items() if n.startswith(start)}
        return out,err,physical
    a=observe('first-native','seed0',request(SEEDS[0]),'ticket owner requires full52 or the fixed PROOF9 deck')
    need(a[2]=={'rows.bin':b''},'proof11 retained first native refusal without update or spool')
    def paired(label,query,reason=None,flag=None):
        a=observe('normal',label,query,reason,flag);b=observe('optimized',label,query,reason,flag)
        need(a==b,'proof11 exact paired native raw output and private files '+label)
        return a
    def unchanged9(label,query,reason=None,flag=None):
        a=observe('proof9-regression',label,query,reason,flag)
        prefix='normal/'+label;start=prefix+'-storage/'
        need(a==(old_files[prefix+'/stdout.bin'],old_files[prefix+'/stderr.bin'],
                 {n[len(start):]:v for n,v in old_files.items() if n.startswith(start)}),
             'proof11 unchanged old proof9 native output and storage '+label)
    results=[];policies=[];refusals=[]
    for i,seed in enumerate(SEEDS):
        label=f'seed{i}';raw,err,physical=paired(label,request(seed))
        need(set(physical)=={'rows.bin','wire.bin'},'proof11 numerical append and wire spool')
        result,canonical,policy=verify_seed(i,raw,physical['rows.bin'],physical['wire.bin'],fixture,prior)
        results.append(result);policies.append(policy)
        for p in ('normal','optimized'):
            need(norm(result)==helper.decode(files[p+'/'+label+'/result.json']) and
                 canonical==files[p+'/'+label+'/canonical-state.bin'] and policy==files[p+'/'+label+'/policy.json'],
                 'proof11 independent sampled policy and checkpoint reconstruction')
        unchanged9(label,req9(seed))
        need(files['proof9-regression/'+label+'/canonical-state.bin']==old_files['normal/'+label+'/canonical-state.bin'],
             'proof11 preserved old proof9 checkpoint')
    for label in CONTROL_QUOTAS:
        raw,err,physical=paired(label,request(SEEDS[1]),CONTROL_ERRORS[label],'--'+label)
        need(set(physical)=={'rows.bin','wire.bin'},'proof11 retained partial private quota refusal')
        r=refusal(raw,err,physical['rows.bin'],physical['wire.bin'],label,SEEDS[1],fixture);refusals.append(r)
        need(norm(r)==helper.decode(files['normal/'+label+'/result.json'])==helper.decode(files['optimized/'+label+'/result.json']),
             'proof11 independent exact first-refusal result')
    for label,query,reason in frontdoor():
        a=paired(label,query,reason)
        need(a[2]==({'sentinel.bin':b'preserved existing scratch'} if label=='existing-scratch' else {}),
             'proof11 frontdoor no scratch mutation')
        refusals.append({'label':label,'diagnostic':reason,'native_stdout_bytes':0})
    for label in quotas9:unchanged9(label,req9(SEEDS[1]),errors9[label],'--'+label)
    for label,query,reason in front9():unchanged9(label,query,reason)
    native=files['normal/result.json']
    calculated={'status':'verified-native-proof11-budget32-training-completed','source_head':NATIVE,'source_files':172,
                'physical_census':fixture.census,'forecast':forecast(),'results':results,'refusals':refusals,
                'native_calls':14,'complete_unique_training_epochs':96,'native_T32_admitted':True,
                'quality_evaluated':False,'quality_gate':None,'exhaustive_eleven_card_admitted':False,'full_nlhe_quality_claim':False}
    need(native==files['optimized/result.json']==files['quality/native-parent-result.json'] and
         helper.decode(native)==norm(calculated),'proof11 independently reconstructed native matrix and exact quality parent')
    quality=[]
    for i,policy in enumerate(policies):
        need(policy==files[f'quality/policy-{i}.json'],'proof11 exact independently reconstructed scalar input')
        kinds={}
        for kind in KINDS:
            phases={}
            for phase in PHASES:
                paired_raw=[]
                for mode in ('normal','optimized'):
                    label=f'seed{i}-{kind}-{phase}-{mode}';run='quality/'+label
                    inv=helper.decode(files[run+'-invocation.json'])
                    folder=PureWindowsPath(inv['cwd']).parent/'proof11-quality2'
                    flags=['-I','-S','-B']+(['-O'] if mode=='optimized' else [])
                    argv=[inv['argv'][0],*flags,'-c',LAUNCH,inv['cwd'],MODULE,str(folder/f'policy-{i}.json'),kind,phase]
                    need(inv['argv']==argv and inv['source_head']==QUALITY and inv['python_optimized']==int(mode=='optimized') and
                         inv['policy_sha256']==digest(policy) and inv['native_parent_sha256']==digest(native) and
                         inv['stdin_bytes']==inv['automatic_retries']==0 and processes[run]['exit']==0 and
                         not files[run+'/request.bin'] and not files[run+'/stderr.bin'],'proof11 original bounded scalar exit '+run)
                    expected.add(run);paired_raw.append(files[run+'/stdout.bin'])
                phases[phase]=scalar(policy,kind,phase,fixture=fixture)
                need(paired_raw[0]==paired_raw[1] and helper.decode(paired_raw[0])==norm(phases[phase]),
                     'proof11 independently recomputed complete physical game scalar '+label)
            kinds[kind]=combine(policy,kind,phases)
        r={'seed_index':i,'policy_sha256':digest(policy),'quality':kinds,'quality_gate':kinds['average']['passed_target']}
        quality.append(r)
        need(helper.decode(files[f'quality/seed{i}-quality.json'])==norm(r),'proof11 exact independent three-scalar certificate')
    qreport={'status':'verified-proof11-native-saved-policy-quality-completed','source_head':QUALITY,'source_files':119,
             'native_parent_sha256':digest(native),'phase_reservation':resource_forecast()['quality_per_scalar_phase'],
             'independent_scalar_phases':18,'actual_python_phase_exits':36,'native_calls':0,
             'quality_evaluated':True,'results':quality,'quality_gate':all(r['quality_gate'] for r in quality),
             'full_nlhe_quality_claim':False,'exhaustive_eleven_card_admitted':False}
    need(helper.decode(files['quality/result.json'])==norm(qreport),'proof11 complete exact quality report')
    need(len(expected)==79 and set(processes)==expected,'proof11 original exact process census')
    for _,folder,*_ in runs.values():
        code=b'1' if folder=='proof11-native-normal1' else b'0'
        need(files['logs/'+folder+'.exit'].strip()==code and bool(files['logs/'+folder+'.stderr'])==(code==b'1'),
             'proof11 retained native controller outcome')
    need(files['logs/proof11-quality1.exit'].strip()==b'1' and
         b'KeyError' in files['logs/proof11-quality1.stderr'] and not files['logs/proof11-quality1.stdout'] and
         not any(n.startswith('first-quality/') and not n.startswith('first-quality/source/') for n in files),
         'proof11 retained original quality bookkeeping failure before any scalar')
    need(files['logs/proof11-quality2.exit'].strip()==b'0' and not files['logs/proof11-quality2.stderr'],
         'proof11 corrected actual quality controller outcome')
    need(bootstrap()==before and current()==math_before and load()[2]==pins and parents()[2]==parent_pins and
         retained(old,old.VERSION,'package_role_proof9_budget32_native1.py.txt')[1]==old_pin,
         'proof11 unchanged source, packet and independent evidence parents')
    return {'status':'saved-exact-proof11-native-training-and-quality-replay-pass','native_source_head':NATIVE,
            'quality_source_head':QUALITY,'original_native_exits':43,'original_python_phase_exits':36,
            'native_calls_during_replay':0,'complete_unique_training_epochs':96,'native':calculated,'quality':qreport}

if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
