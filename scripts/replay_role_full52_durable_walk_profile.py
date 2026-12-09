"""Authenticate the original fixed full52 I17 walk phase observations without new native calls."""
from hashlib import sha256
import json
from pathlib import Path,PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-durable-walk-profile'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1617,'31d2ca1af4ecdd713d4d1c77efe3958b1dc553b51e89831fa8107b42a8617795')
ORIGIN='3b5153db43db6ac5a81f90d6a2677c829cd85ed2'
REPORT='2fb447f6ebde970133d57fb694256bb2b32a25713e3993e28582d38ef128500c'
SOURCE_COUNT=255


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts import replay_role_full52_sampled_native as historical_full52
    from scripts import replay_role_full52_durable_sequential_native as parent
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_full52_durable_walk_profile_reference import matrix
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_durable_walk_profile.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),
             'walk observer committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_durable_walk_profile1.py.txt')
    def load_parent():
        return archive.load(parent.PACKET,helper,pin=parent.PIN,version=parent.VERSION,
                            labels=('observations','builds','objects'),
                            packager='package_role_full52_durable_sequential_native1.py.txt')
    before=bootstrap()
    manifest,packet,pins=load()
    _,prior,parent_pins=load_parent()
    need(prior['observations']['normal/result.json']==prior['observations']['optimized/result.json'] and
         digest(prior['observations']['normal/result.json'])==parent.REPORT,
         'walk observer exact pinned verified training parent')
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
             'walk observer exact original source inventory '+prefix)
        output={}
        for name,mark in hashes.items():
            raw=collection[root+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (historical_full52.MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'walk observer exact captured and committed source '+name)
            output[name]=raw
        return output

    capture=sources(files,'normal',SOURCE_COUNT,0)
    identities={};native_sources={}
    for mode,count,target in (('direct',82,'role-full52-durable-sequential-timing'),
                              ('observer',85,'role-full52-durable-sequential-walk-profile')):
        name='full52-durable-walk-profile-'+mode+'-build1'
        built=sources(builds,name,count)
        raw=builds[name+'/native-exact-build-manifest.json']
        native=helper.decode(raw)
        need(native['target']==target and native['source_sha256']=={n:digest(v) for n,v in built.items()}
             and all(v==capture[n] for n,v in built.items())
             and builds['logs/'+name+'.exit'].strip()==b'0' and not builds['logs/'+name+'.stderr']
             and files['normal/'+mode+'-native-build.json']==raw,
             'walk observer exact native build and matrix source link '+mode)
        identities[mode]=native,digest(raw)
        native_sources[mode]=built
    base_src,timed_src=native_sources['direct'],native_sources['observer']
    need(set(timed_src)-set(base_src)=={'scripts/build_role_full52_durable_sequential_walk_profile.py',
                                      'tests/native/virtual_role_full52_durable_sequential_walk_profile_probe.cpp',
                                      'native/virtual_role_phase_diagnostics.hpp'} and
         set(base_src)<=set(timed_src) and all(v==timed_src[n] for n,v in base_src.items()),
         'walk observer same committed core plus explicit diagnostic wrapper')
    plain=identities['direct'][0];timed=identities['observer'][0]
    need(set(plain)==set(timed),'walk observer exact matching native build metadata inventory')
    for name in ('compiler','compiler_sha256','compiler_version','contract','dependency_archive_sha256',
                 'dependency_commit','dependency_headers','dependency_manifest_sha256','license','platform',
                 'scope','system_build_inputs','toolchain_environment'):
        need(plain[name]==timed[name],'walk observer matched complete build input '+name)
    flag_prefixes=[]
    for mode in ('direct','observer'):
        native=identities[mode][0]
        include='/I'+str(PureWindowsPath(native['executable']).parent/'boost-include')
        flags=native['flags']
        need(len(flags)==10 and flags[-1]==include,'walk observer exact build-specific include path '+mode)
        flag_prefixes.append(flags[:-1])
    need(flag_prefixes[0]==flag_prefixes[1],'walk observer matched complete optimization flags')

    def current():
        names=closure(('scripts/run_role_full52_durable_walk_profile.py',))
        need(set(names)<=set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all(v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'walk observer exact current Python math closure')
        return {n:digest(v) for n,v in names.items()}

    def members(prefix):
        return {n[len(prefix):]:v for n,v in files.items() if n.startswith(prefix)}

    math=current()
    processes,_=helper.process_receipts(files)
    expected=set();labels=[];shared_final={}
    def observe(label,given,before,mode,flag,status):
        run='normal/'+label
        key='direct' if mode=='direct' else 'observer'
        inv=helper.decode(files[run+'-invocation.json'])
        native,mark=identities[key]
        root=PureWindowsPath(inv['cwd']).parent/'full52-durable-walk-profile-normal1'
        scratch=label+'-storage'
        need(inv['argv']==[native['executable'],str(root/(label+'-request.bin')),str(root/scratch)]+([flag] if flag else []) and
             inv['source_head']==ORIGIN and inv['build_manifest_sha256']==mark and
             inv['executable_sha256']==native['executable_sha256'] and
             inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(given) and
             inv['expected_exit']==status and given==files[run+'-request.bin'] and not files[run+'/request.bin'] and
             processes[run]['exit']==status,
             'walk observer exact original invocation and actual exit '+label)
        receipt=helper.decode(files[run+'/process.json'])
        initial,final=members(run+'-before/'),members(run+'-after/')
        need(run not in expected and scratch not in shared_final and initial==before and
             final==members('normal/'+scratch+'/'),
             'walk observer unique process, exact predecessor and final storage '+label)
        expected.add(run);labels.append(label);shared_final[scratch]=final
        return files[run+'/stdout.bin'],files[run+'/stderr.bin'],final,receipt

    result={'source_head':ORIGIN,'source_files':SOURCE_COUNT,**matrix(observe)}
    raw=files['normal/result.json']
    log='logs/full52-durable-walk-profile-normal1'
    need(len(expected)==66 and expected==set(processes) and len(labels)==len(set(labels))==66 and
         len(shared_final)==66 and digest(raw)==REPORT and raw==encode(result) and
         files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'] and
         labels==files[log+'.stdout'].decode().splitlines(),
         'walk observer exact complete original timing report, outputs, wrapper exit and final storage')
    first='exploratory-first-compile/'
    need(builds[first+'build.exit'].strip()==b'2' and
         all(token in builds[first+'build.stdout']+builds[first+'build.stderr'] for token in (b'C4456',b'C2672')),
         'walk observer preserved first strict compile refusal')
    need(bootstrap()==before and current()==math and load()[2]==pins and load_parent()[2]==parent_pins,
         'walk observer final committed source and pinned evidence stability')
    return {'status':'saved-exact-full52-durable-walk-profile-replay-pass','original_native_exits':66,
            'original_measured_calls':54,'original_warmup_calls':9,'original_refusals':3,
            'native_calls_during_replay':0,'stored_expanded_bytes':manifest['stored_expanded_bytes'],
            'attribution_qualified':result['attribution_qualified'],'quality_evaluated':False,
            'optimization_claim':False,'study':result}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
