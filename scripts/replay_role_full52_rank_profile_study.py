"""Authenticate and independently reconstruct the full-deck rank/profile study."""
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-rank-profile-study'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1555,'7a3f93d8f10d006e3580b92c63e7ee5c2b2a9a47dc150bab4edc0606428e1327')
ORIGIN='10fa56def811469f5ad0df784724d0e2bfff24a3'
REPORT='de11b27127677112ed49c2242b57dc7b950db1e012f1dcabbbec1eaacd5af79c'


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.replay_role_full52_sampled_native import MIXED
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_full52_rank_profile_reference import matrix,prepare
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_rank_profile_study.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name)
             and digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'rank profile committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_rank_profile_study1.py.txt')
    before=bootstrap()
    _,packet,pins=load()
    files,builds=packet['observations'],packet['builds']
    objects=helper.GitObjects()
    tree=objects.tree(ORIGIN)
    blobs={}
    def sources(collection,prefix,count,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        root=prefix+'/source/'
        need(identity['head']==ORIGIN and len(hashes)==count and (mode is None or identity['python_optimized']==mode)
             and set(hashes)==set(identity['committed_blobs'])=={n[len(root):] for n in collection if n.startswith(root)},
             'rank profile exact captured source inventory '+prefix)
        output={}
        for name,mark in hashes.items():
            raw=collection[root+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'rank profile exact committed source '+name)
            output[name]=raw
        return output
    capture=sources(files,'normal',179,0)
    need(sources(files,'optimized',179,1)==capture,'rank profile identical original source closures')
    build='full52-literal-rank-build1'
    code=sources(builds,build,8)
    raw=builds[build+'/native-exact-build-manifest.json']
    manifest=helper.decode(raw)
    need(manifest['target']=='full52-literal-rank-census' and
         manifest['source_sha256']=={n:digest(v) for n,v in code.items()} and
         all(value==capture[n] for n,value in code.items()) and
         builds['logs/'+build+'.exit'].strip()==b'0' and not builds['logs/'+build+'.stderr'] and
         all(files[m+'/native-build.json']==raw for m in ('normal','optimized')),
         'rank profile exact native build and original run source link')
    def current():
        names=closure(('scripts/run_role_full52_rank_profile_study.py',))
        need(set(names)<=set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all(v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'rank profile complete current math source closure')
        return {n:digest(v) for n,v in names.items()}
    math=current()
    parent_pins=prepare()[3]
    processes,_=helper.process_receipts(files)
    expected_processes=set()
    reports=[]
    for variant in ('normal','optimized'):
        labels=[]
        def observe(label,given,status=0):
            run=variant+'/'+label
            inv=helper.decode(files[run+'-invocation.json'])
            need(inv['argv']==[manifest['executable']] and inv['source_head']==ORIGIN
                 and inv['build_manifest_sha256']==digest(raw) and inv['executable_sha256']==manifest['executable_sha256']
                 and inv['stdin_bytes']==len(given) and inv['request_sha256']==digest(given)
                 and inv['automatic_retries']==0 and files[run+'/request.bin']==given and processes[run]['exit']==status,
                 'rank profile original actual invocation and exit '+label)
            labels.append(label)
            expected_processes.add(run)
            return files[run+'/stdout.bin'],files[run+'/stderr.bin']
        result={'source_head':ORIGIN,'source_files':179,'native_validation_calls':92,**matrix(observe)}
        log='logs/full52-rank-profile-'+variant+'1'
        actual=encode(result)
        need(len(labels)==len(set(labels))==92 and labels==files[log+'.stdout'].decode().splitlines()
             and files[log+'.exit'].strip()==b'0' and not files[log+'.stderr']
             and files[variant+'/result.json']==actual and digest(actual)==REPORT,
             'rank profile exact original report and exits')
        reports.append(result)
    need(len(expected_processes)==184 and expected_processes==set(processes) and reports[0]==reports[1]
         and bootstrap()==before and current()==math and load()[2]==pins and prepare()[3]==parent_pins,
         'rank profile immutable originals and exact source replay')
    return {'status':'saved-exact-full52-rank-profile-replay-pass','original_native_exits':184,
            'native_calls_during_replay':0,'study':reports[0]}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
