"""Authenticate and independently replay the complete full52 lower-bound study."""
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-board-blind-study'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1630,'35123a71ca31478bc4c9484bf85b6e710cc09708981a17cbac94ce14e6d0e780')
ORIGIN='ce0dab297e71e86059b9dc57aecec305a8d60b39'
REPORT='d9c428894cfac7802f3fa000e8c0b0ef9b6d391442d3c5e4f415effe3ae81019'


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.replay_role_full52_sampled_native import MIXED
    from scripts import replay_role_full52_rank_profile_study as rank_parent
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_full52_board_blind_study_reference import prepare,full_study
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_board_blind_study.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name)
             and digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'board-blind committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_board_blind_study1.py.txt')
    before=bootstrap()
    _,packet,pins=load()
    files=packet['observations']
    objects=helper.GitObjects()
    tree=objects.tree(ORIGIN)
    blobs={}
    def sources(mode,optimized):
        identity=helper.decode(files[mode+'/source-identity.json'])
        hashes=identity['raw_sha256'];prefix=mode+'/source/'
        need(identity['head']==ORIGIN and identity['python_optimized']==optimized and len(hashes)==183
             and set(hashes)==set(identity['committed_blobs'])=={n[len(prefix):] for n in files if n.startswith(prefix)},
             'board-blind exact source inventory')
        output={}
        for name,mark in hashes.items():
            raw=files[prefix+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'board-blind exact committed source '+name)
            output[name]=raw
        return output
    capture=sources('normal',0)
    need(sources('optimized',1)==capture,'board-blind complete matching original sources')
    # This study deliberately reuses the authenticated previous literal
    # rank-validation executable, with the exact same native source closure.
    _,parent,rank_pins=archive.load(rank_parent.PACKET,helper,pin=rank_parent.PIN,version=rank_parent.VERSION,
        labels=('observations','builds','objects'),packager='package_role_full52_rank_profile_study1.py.txt')
    build='full52-literal-rank-build1'
    raw=parent['builds'][build+'/native-exact-build-manifest.json']
    manifest=helper.decode(raw)
    need(manifest['target']=='full52-literal-rank-census' and len(manifest['source_sha256'])==8
         and all(digest(capture[n])==mark and parent['builds'][build+'/source/'+n]==capture[n]
                 for n,mark in manifest['source_sha256'].items())
         and all(files[m+'/native-build.json']==raw for m in ('normal','optimized')),
         'board-blind same exact authenticated literal rank build')
    def current():
        names=closure(('scripts/run_role_full52_board_blind_study.py',))
        need(set(names)<=set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all(v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'board-blind current exact complete math source')
        return {n:digest(v) for n,v in names.items()}
    math=current()
    parent_pins=prepare()[4]
    processes,_=helper.process_receipts(files)
    expected_processes=set();reports=[]
    for variant in ('normal','optimized'):
        labels=[]
        def observe(label,given,status=0):
            run=variant+'/'+label
            inv=helper.decode(files[run+'-invocation.json'])
            need(inv['argv']==[manifest['executable']] and inv['source_head']==ORIGIN
                 and inv['build_manifest_sha256']==digest(raw) and inv['executable_sha256']==manifest['executable_sha256']
                 and inv['stdin_bytes']==len(given) and inv['request_sha256']==digest(given)
                 and inv['automatic_retries']==0 and files[run+'/request.bin']==given and processes[run]['exit']==status,
                 'board-blind actual supplemental native invocation '+label)
            labels.append(label);expected_processes.add(run)
            return files[run+'/stdout.bin'],files[run+'/stderr.bin']
        result={'source_head':ORIGIN,'source_files':183,'new_native_validation_calls':34,**full_study(observe)}
        log='logs/full52-board-blind-'+variant+'1'
        actual=encode(result)
        need(len(labels)==len(set(labels))==34 and labels==files[log+'.stdout'].decode().splitlines()
             and files[log+'.exit'].strip()==b'0' and not files[log+'.stderr']
             and files[variant+'/result.json']==actual and digest(actual)==REPORT,
             'board-blind exact original complete report and exits')
        reports.append(result)
    need(len(expected_processes)==68 and expected_processes==set(processes) and reports[0]==reports[1]
         and all(row['exact_miss_proved'] for row in reports[0]['exploitability_lower_bounds'])
         and bootstrap()==before and current()==math and load()[2]==pins and prepare()[4]==parent_pins,
         'board-blind immutable exact replay and proven scoped misses')
    return {'status':'saved-exact-full52-board-blind-lower-bound-replay-pass','original_supplemental_native_exits':68,
            'native_calls_during_replay':0,'study':reports[0]}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
