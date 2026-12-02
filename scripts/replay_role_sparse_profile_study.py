"""Authenticate and recompute the paired exact sparse-profile research study."""
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-sparse-profile-study'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1514,'9210bc0a42a0473fce69fa08c53148b3f4e57bc7e2aedefb02514080eedeb692')
ORIGIN='90ba43afc245e5a48fde1458ccd22d81b0c5e799'
REPORT='cf441484cb644c14c225e064979be85d1b454800161763164c0dc5fe58c0e3ed'


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.replay_role_full52_sampled_native import MIXED
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_sparse_profile_study_reference import report,parents
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_sparse_profile_study.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name)
             and digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'sparse profile committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_sparse_profile_study1.py.txt')
    before=bootstrap()
    _,packet,pins=load()
    files=packet['observations']
    objects=helper.GitObjects()
    tree=objects.tree(ORIGIN)
    blobs={}
    def sources(mode,optimized):
        identity=helper.decode(files[mode+'/source-identity.json'])
        hashes=identity['raw_sha256']
        prefix=mode+'/source/'
        need(identity['head']==ORIGIN and identity['python_optimized']==optimized and len(hashes)==169
             and set(hashes)==set(identity['committed_blobs'])=={n[len(prefix):] for n in files if n.startswith(prefix)},
             'sparse profile exact source inventory')
        output={}
        for name,mark in hashes.items():
            raw=files[prefix+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'sparse profile exact committed source '+name)
            output[name]=raw
        return output
    capture=sources('normal',0)
    need(sources('optimized',1)==capture,'sparse profile identical original source closure')
    def current():
        names=closure(('scripts/run_role_sparse_profile_study.py',))
        need(set(names)==set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all(v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'sparse profile current exact complete math closure')
        return {n:digest(v) for n,v in names.items()}
    math=current()
    parents_before=parents()[2]
    result=report()
    actual=encode(result)
    need(digest(actual)==REPORT,'sparse profile deterministic report identity')
    for mode in ('normal','optimized'):
        log='logs/sparse-profile-study-'+mode+'1'
        need(files[mode+'/result.json']==actual and files[log+'.exit'].strip()==b'0'
             and not files[log+'.stderr'] and files[log+'.stdout'].decode().splitlines()==[
                 'source_head '+ORIGIN,'source_files 169','report_sha256 '+REPORT],
             'sparse profile exact original result and exits')
    need(bootstrap()==before and current()==math and load()[2]==pins and parents()[2]==parents_before,
         'sparse profile immutable originals and replay math')
    return {'status':'saved-exact-sparse-profile-study-replay-pass','original_study_exits':2,
            'native_calls_during_replay':0,'study':result}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
