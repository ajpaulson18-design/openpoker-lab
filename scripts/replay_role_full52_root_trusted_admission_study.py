"""Authenticate and independently reconstruct complete exact root-trusted full52 whole-game evidence."""
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-root-trusted-admission-study'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1705,'41edc90e37c6a2ac7a36de6abf0476fbb70e2d61202d096b496d83331f126727')
ORIGIN='d257995a75eb09945f923903bed0ab6bb4dbd8a5'
REPORT='7b90ad5788cdfb5d4057ad3eaeae01991bc3b016c0839807705b64e22861ed00'
SOURCE_COUNT=193


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.replay_role_full52_sampled_native import MIXED
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_full52_root_trusted_admission_reference import report
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_root_trusted_admission_study.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name)
             and digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'root-trusted admission committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_root_trusted_admission_study1.py.txt')
    before=bootstrap()
    _,packet,pins=load();files=packet['observations']
    objects=helper.GitObjects();tree=objects.tree(ORIGIN);blobs={}
    def sources(mode,optimized):
        identity=helper.decode(files[mode+'/source-identity.json'])
        hashes=identity['raw_sha256'];prefix=mode+'/source/'
        need(identity['head']==ORIGIN and identity['python_optimized']==optimized and len(hashes)==SOURCE_COUNT
             and set(hashes)==set(identity['committed_blobs'])=={n[len(prefix):] for n in files if n.startswith(prefix)},
             'root-trusted admission complete source inventory')
        output={}
        for name,mark in hashes.items():
            raw=files[prefix+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'root-trusted admission exact committed source '+name)
            output[name]=raw
        return output
    capture=sources('normal',0)
    need(sources('optimized',1)==capture,'root-trusted admission exact paired source closure')
    def current():
        names=closure(('scripts/run_role_full52_root_trusted_admission_study.py',))
        need(set(names)==set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all((v==capture[n] if n.endswith('.zip') else v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n')) for n,v in names.items()),
             'root-trusted admission exact current mathematical closure')
        return {n:digest(v) for n,v in names.items()}
    math=current()
    artifacts={}
    def emit(index,items):
        need(index not in artifacts and 0<=index<3,'root-trusted admission unique reproduced seed')
        artifacts[index]=items
    result=report(emit=emit);actual=encode(result)
    need(digest(actual)==REPORT,'root-trusted admission deterministic report identity')
    for mode in ('normal','optimized'):
        log='logs/full52-root-trusted-admission-'+mode+'1'
        need(files[mode+'/result.json']==actual and files[log+'.exit'].strip()==b'0' and not files[log+'.stderr']
             and files[log+'.stdout'].decode().splitlines()==[
                 'source_head '+ORIGIN,'source_files '+str(SOURCE_COUNT),'report_sha256 '+REPORT],
             'root-trusted admission exact original paired report and exits')
    need(result['native_calls']==0 and result['complete_independent_prior_and_successor_audits'] is True and
         result['requires_externally_trusted_audited_issuer'] is True and
         result['native_training_admission_verified'] is False and len(result['seeds'])==3 and set(artifacts)=={0,1,2},
         'root-trusted admission exact scoped independent reconstruction')
    for i,row in enumerate(result['seeds']):
        expected={x['name']:(x['bytes'],x['sha256']) for x in row['artifacts']}
        need(set(expected)==set(artifacts[i]),'root-trusted admission complete exact artifact inventory')
        for mode in ('normal','optimized'):
            prefix=f'{mode}/seed{i}/'
            need(set(n[len(prefix):] for n in files if n.startswith(prefix))==set(expected) and
                 all(files[prefix+name]==raw and (len(raw),digest(raw))==expected[name]
                     for name,raw in artifacts[i].items()),
                 'root-trusted admission exact paired authority and certificate bytes')
    need(bootstrap()==before and current()==math and load()[2]==pins,
         'root-trusted admission immutable archived source and byte-exact recovery evidence')
    return {'status':'saved-exact-full52-root-trusted-admission-study-replay-pass','original_study_exits':2,
            'native_calls_during_replay':0,'study':result}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
