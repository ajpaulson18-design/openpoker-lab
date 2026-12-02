"""Authenticate the original native cold-limb study and both predeclared misses."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-proof9-cold-kernel-study'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1575,'326ee02810e5fa126f2089aa8514e14ec05a7c2ca9530b30ce324fa5b04f4ab6')
BUILD='bee7cf84cb4d72806e8ccc608cd767490aed6689'
ORIGIN='d36bb8296d4f91098c8d079b4072ced8bb4211f2'

def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    need=base.need
    digest=lambda b:sha256(b).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_proof9_cold_kernel.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),'cold kernel committed replay identity')
        return prior,digest(raw)
    before=bootstrap()
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_proof9_cold_kernel1.py.txt')
    manifest,packet,pins=load()
    files,builds=packet['observations'],packet['builds']
    obj=helper.GitObjects();blobs={}
    def source(collection,prefix,head,count=None,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        need(identity['head']==head and (count is None or len(hashes)==count) and
             (mode is None or identity['python_optimized']==mode) and
             set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'cold kernel complete captured source closure')
        src={}
        for n,h in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(n)]
            blob=obj.tree(head).get(n)
            if blob and blob not in blobs:blobs[blob]=obj.body(head,n)
            need(blob and identity['committed_blobs'][n]==blob and digest(raw)==h and
                 (helper.source_bytes_match(raw,blobs[blob],n,blob) or historical.HISTORICAL_CHECKOUTS.get(n)==(h,blob)),
                 'cold kernel exact captured Git source and raw bytes '+n)
            src[n]=raw
        return src
    captured=source(files,'study',ORIGIN,175,0)
    records={};build_sources={}
    for mode in ('baseline','limb'):
        name='cold-kernel-'+mode+'-build1'
        src=source(builds,name,BUILD)
        raw=builds[name+'/native-exact-build-manifest.json'];build=helper.decode(raw)
        need(build['target']=='role-proof9-cold-kernel-'+mode and
             build['source_sha256']=={n:digest(b) for n,b in src.items()} and
             all(captured[n]==b for n,b in src.items()) and
             files['study/'+mode+'-build.json']==raw and
             builds['logs/'+name+'.exit'].strip()==b'0' and not builds['logs/'+name+'.stderr'],
             'cold kernel exact successful native build and original controller linkage')
        records[mode]=(build,digest(raw));build_sources[mode]=src
    need(build_sources['baseline']==build_sources['limb'],'cold kernel exact common build source closure')
    def current():
        src=closure(('scripts/run_role_proof9_cold_kernel_study.py',))
        need(set(src)<=set(captured) and not base.git('status','--porcelain','--untracked-files=all','--',*src) and
             all(b.replace(b'\r\n',b'\n')==captured[n].replace(b'\r\n',b'\n') for n,b in src.items()),
             'cold kernel exact current independent mathematical closure')
        return {n:digest(b) for n,b in src.items()}
    math_before=current()
    from scripts.run_role_proof9_cold_kernel_study import historical as original
    from tests.role_proof9_cold_kernel_reference import controls,sequence,summarize,timing
    from tests.role_proof9_cold_training_reference import request
    from tests.role_proof9_quality_reference import SEEDS
    rows,parent_pins=original()
    processes,_=helper.process_receipts(files);expected=set()
    def observe(label,mode,query,flag,query_file,scratch):
        run='study/'+label
        build,mark=records[mode]
        inv=helper.decode(files[run+'-invocation.json'])
        root=PureWindowsPath(inv['cwd']).parent/'cold-kernel-study1'
        argv=[build['executable'],flag,str(root/query_file)]
        if scratch:argv.append(str(root/scratch))
        need(inv['argv']==argv and inv['source_head']==ORIGIN and inv['build_manifest_sha256']==mark and
             inv['executable_sha256']==build['executable_sha256'] and inv['stdin_bytes']==inv['automatic_retries']==0 and
             inv['request_sha256']==digest(query) and files['study/'+query_file]==query and
             not files[run+'/request.bin'] and processes[run]['exit']==0,'cold kernel exact original invocation and exit '+run)
        expected.add(run)
        return tuple(files[run+'/'+n+'.bin'] for n in ('stdout','stderr'))
    query,lines,census=controls()
    raw,err=observe('limb-controls','limb',query,'--limb-controls','controls-request.bin',None)
    need(raw.splitlines()==lines and not err,'cold kernel independent exact signed and malformed control replay')
    observations=[]
    for row in sequence():
        i,pair=row['seed_index'],row['pair'];wanted,physical,old=rows[i]
        for mode,profile in row['order']:
            field=mode+('_profile' if profile else '')
            label=f'seed{i}-pair{pair:02d}-{field}'
            scratch=label+'-storage'
            raw,err=observe(label,mode,request(SEEDS[i]),'--profile-cold' if profile else '--timed',
                            f'seed{i}-request.bin',scratch)
            prefix='study/'+scratch+'/'
            members={n[len(prefix):]:b for n,b in files.items() if n.startswith(prefix)}
            need(raw==wanted and members=={'rows.bin':physical},
                 'cold kernel every native timing observation exact independently replayed numerical and physical bytes')
            row[field]=timing(err,profile,old['backing_receipt'])
        observations.append(row)
    summary=summarize(observations)
    need(len(expected)==121 and set(processes)==expected and not files['logs/cold-kernel-study1.stderr'] and
         files['logs/cold-kernel-study1.exit'].strip()==b'0','cold kernel complete original exit census')
    report=helper.decode(files['study/result.json'])
    calculated={'status':'exact-cold-kernel-paired-study-completed','source_head':ORIGIN,'source_files':175,
                'controls':census,'observations':observations,'summary':summary,'native_calls':121,
                'numerical_parity':True,'quality_gate':False,'reservation_changed':False,
                'thirty_two_epoch_training_admitted':False}
    need(json.loads(json.dumps(calculated))==report and summary['speed_gate'] is False and
         summary['observer_gate']=={'baseline':True,'limb':False} and not summary['phase_attribution_qualified'],
         'cold kernel exact recorded statistics and preserved speed/observer misses')
    after=bootstrap()
    need(after==before and current()==math_before and load()[2]==pins and original()[1]==parent_pins,
         'cold kernel unchanged source, packet and historical parent pins')
    return {'status':'saved-exact-cold-kernel-replay-pass','original_native_exits':len(expected),
            'native_calls_during_replay':0,'source_head':ORIGIN,'controls':census,'summary':summary,
            'numerical_parity':True,'reservation_changed':False,'quality_gate':False,
            'thirty_two_epoch_training_admitted':False}

if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
