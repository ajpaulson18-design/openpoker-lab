"""Authenticate the original fixed full52 batch timing observations without new native calls."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-durable-phase-study'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1609,'7162b7013078bfed84efd88218165f076e82c6378e8676630d563ce452a28aac')
ORIGIN='f1a975181d1f73e26c0a9551babc040f9b087288'
REPORT='2e2f89c9b53e963ca782274d546277c04bde4cf80fa999da5b56908a4739fc86'
SOURCE_COUNT=245


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts import replay_role_full52_sampled_native as historical_full52
    from scripts import replay_role_full52_durable_training_native as parent
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_full52_durable_phase_reference import matrix
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_durable_phase_study.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),
             'durable phase committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_durable_phase_study1.py.txt')
    def load_parent():
        return archive.load(parent.PACKET,helper,pin=parent.PIN,version=parent.VERSION,
                            labels=('observations','builds','objects'),
                            packager='package_role_full52_durable_training_native1.py.txt')
    before=bootstrap()
    manifest,packet,pins=load()
    _,prior,parent_pins=load_parent()
    need(prior['observations']['normal/result.json']==prior['observations']['optimized/result.json'] and
         digest(prior['observations']['normal/result.json'])==parent.REPORT,
         'durable phase exact pinned verified training parent')
    files,builds=packet['observations'],packet['builds']
    objects=helper.GitObjects()
    tree=objects.tree(ORIGIN)
    blobs={}

    def sources(collection,prefix,count,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256'];root=prefix+'/source/'
        need(identity['head']==ORIGIN and len(hashes)==count and
             (mode is None or identity['python_optimized']==mode) and
             set(hashes)==set(identity['committed_blobs'])=={n[len(root):] for n in collection if n.startswith(root)},
             'durable phase exact original source inventory '+prefix)
        output={}
        for name,mark in hashes.items():
            raw=collection[root+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (historical_full52.MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'durable phase exact captured and committed source '+name)
            output[name]=raw
        return output

    capture=sources(files,'study',SOURCE_COUNT,0)
    identities={};native_sources={}
    for mode,count,target in (('baseline',76,'role-full52-durable-training'),
                              ('timed',78,'role-full52-durable-training-timing')):
        name='full52-durable-phase-'+mode+'-build1'
        built=sources(builds,name,count)
        raw=builds[name+'/native-exact-build-manifest.json']
        native=helper.decode(raw)
        need(native['target']==target and native['source_sha256']=={n:digest(v) for n,v in built.items()}
             and all(v==capture[n] for n,v in built.items())
             and builds['logs/'+name+'.exit'].strip()==b'0' and not builds['logs/'+name+'.stderr']
             and files['study/'+mode+'-native-build.json']==raw,
             'durable phase exact native build and matrix source link '+mode)
        identities[mode]=native,digest(raw)
        native_sources[mode]=built
    base_src,timed_src=native_sources['baseline'],native_sources['timed']
    need(set(timed_src)-set(base_src)=={'scripts/build_role_full52_durable_training_timing.py',
                                      'tests/native/virtual_role_full52_durable_training_timing_probe.cpp'} and
         set(base_src)<=set(timed_src) and all(v==timed_src[n] for n,v in base_src.items()),
         'durable phase same native source core with explicit timing wrapper')
    plain=identities['baseline'][0];timed=identities['timed'][0]
    need(set(plain)==set(timed),'durable phase exact matching native build metadata inventory')
    for name in ('compiler','compiler_sha256','compiler_version','contract','dependency_archive_sha256',
                 'dependency_commit','dependency_headers','dependency_manifest_sha256','license','platform',
                 'scope','system_build_inputs','toolchain_environment'):
        need(plain[name]==timed[name],'durable phase matched complete build input '+name)
    flag_prefixes=[]
    for mode in ('baseline','timed'):
        native=identities[mode][0]
        include='/I'+str(PureWindowsPath(native['executable']).parent/'boost-include')
        flags=native['flags']
        need(len(flags)==10 and flags[-1]==include,'durable phase exact build-specific include path '+mode)
        flag_prefixes.append(flags[:-1])
    need(flag_prefixes[0]==flag_prefixes[1],'durable phase matched complete optimization flags')

    def current():
        names=closure(('scripts/run_role_full52_durable_phase_study.py',))
        need(set(names)<=set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all(v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'durable phase exact current Python math closure')
        return {n:digest(v) for n,v in names.items()}

    def members(prefix):
        return {n[len(prefix):]:v for n,v in files.items() if n.startswith(prefix)}

    math=current()
    processes,_=helper.process_receipts(files)
    expected=set();labels=[];shared_final={}
    def observe(label,scratch,given,before,mode):
        run='study/'+label
        inv=helper.decode(files[run+'-invocation.json'])
        native,mark=identities[mode]
        root=PureWindowsPath(inv['cwd']).parent/'full52-durable-phase-study-normal1'
        need(inv['argv']==[native['executable'],str(root/(label+'-request.bin')),str(root/scratch)] and
             inv['source_head']==ORIGIN and inv['build_manifest_sha256']==mark and
             inv['executable_sha256']==native['executable_sha256'] and
             inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(given) and
             given==files[run+'-request.bin'] and not files[run+'/request.bin'] and processes[run]['exit']==0,
             'durable phase exact original invocation and observed exit '+label)
        receipt=helper.decode(files[run+'/process.json'])
        initial,final=members(run+'-before/'),members(run+'-after/')
        need(run not in expected and initial==before==shared_final.get(scratch,{}),
             'durable phase unique actual process and unchanged predecessor '+label)
        expected.add(run);labels.append(label);shared_final[scratch]=final
        return files[run+'/stdout.bin'],files[run+'/stderr.bin'],final,receipt

    result={'source_head':ORIGIN,'source_files':SOURCE_COUNT,**matrix(observe)}
    raw=files['study/result.json']
    log='logs/full52-durable-phase-study-normal1'
    need(len(expected)==48 and expected==set(processes) and len(labels)==len(set(labels))==48 and
         len(shared_final)==24 and all(members('study/'+n+'/')==v for n,v in shared_final.items()) and
         digest(raw)==REPORT and raw==encode(result) and
         files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'] and
         labels==files[log+'.stdout'].decode().splitlines(),
         'durable phase exact complete original timing report, receipts, wrapper exit and final storage')
    need(bootstrap()==before and current()==math and load()[2]==pins and load_parent()[2]==parent_pins,
         'durable phase final committed source and pinned evidence stability')
    return {'status':'saved-exact-full52-durable-phase-study-replay-pass','original_native_exits':48,
            'original_baseline_native_exits':24,'original_timed_native_exits':24,
            'original_matched_pairs':12,'native_calls_during_replay':0,
            'stored_expanded_bytes':manifest['stored_expanded_bytes'],
            'overhead_gate_pass':result['overhead_gate_pass'],'quality_evaluated':False,
            'optimization_claim':False,'study':result}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
