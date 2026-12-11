"""Authenticate and recompute the prospective full52 durable generation model."""
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-durable-batch-study'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1619,'49d889ca8ee34bbc7136bca8147c8e757c5fba004bb126d873d0c6ec6677175f')
ORIGIN='f6dd3edefdc56e97ae25f8ca37d605ad28966676'
REPORT='53f4184a6868370d7bf2d7a00df99982c49e7d067e0f92ce549c854cc32bf9b6'
SOURCE_COUNT=177


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.replay_role_full52_sampled_native import MIXED
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_full52_durable_batch_reference import report
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_durable_batch_study.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name)
             and digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'durable batch committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_durable_batch_study1.py.txt')
    before=bootstrap()
    _,packet,pins=load();files=packet['observations']
    objects=helper.GitObjects();tree=objects.tree(ORIGIN);blobs={}
    def sources(mode,optimized):
        identity=helper.decode(files[mode+'/source-identity.json'])
        hashes=identity['raw_sha256'];prefix=mode+'/source/'
        need(identity['head']==ORIGIN and identity['python_optimized']==optimized and len(hashes)==SOURCE_COUNT
             and set(hashes)==set(identity['committed_blobs'])=={n[len(prefix):] for n in files if n.startswith(prefix)},
             'durable batch complete source inventory')
        output={}
        for name,mark in hashes.items():
            raw=files[prefix+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'durable batch exact committed source '+name)
            output[name]=raw
        return output
    capture=sources('normal',0)
    need(sources('optimized',1)==capture,'durable batch exact paired source closure')
    def current():
        names=closure(('scripts/run_role_full52_durable_batch_study.py',))
        need(set(names)==set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all(v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'durable batch exact current mathematical closure')
        return {n:digest(v) for n,v in names.items()}
    math=current()
    result=report();actual=encode(result)
    need(digest(actual)==REPORT,'durable batch deterministic report identity')
    for mode in ('normal','optimized'):
        log='logs/full52-durable-batch-'+mode+'1'
        need(files[mode+'/result.json']==actual and files[log+'.exit'].strip()==b'0' and not files[log+'.stderr']
             and files[log+'.stdout'].decode().splitlines()==[
                 'source_head '+ORIGIN,'source_files '+str(SOURCE_COUNT),'report_sha256 '+REPORT],
             'durable batch exact original paired report and exits')
    need(result['native_calls']==0 and result['native_admission_verified'] is False and
         result['os_crash_durability_verified'] is False and result['quality_evaluated'] is False,
         'durable batch prospective independent model only')
    need(bootstrap()==before and current()==math and load()[2]==pins,
         'durable batch immutable archived source and byte-exact recovery evidence')
    return {'status':'saved-exact-full52-durable-batch-study-replay-pass','original_study_exits':2,
            'native_calls_during_replay':0,'study':result}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
