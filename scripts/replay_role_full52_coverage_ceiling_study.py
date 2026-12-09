"""Authenticate and recompute exact sparse full52 coupled legal response lower bounds."""
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-coverage-ceiling-study'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1614,'48143a4654cd8c6511231e105fafa93fe3482f5122dbb8d5d1f1f920f199ac02')
ORIGIN='b9b8a366e8ee1341fd3de780be5e2bdfb33041db'
REPORT='541ce5bdd3bee528e9620484326d7febaffec1d0d9630b38b87fd9548cc0e17a'
SOURCE_COUNT=186


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.replay_role_full52_sampled_native import MIXED
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_full52_coverage_ceiling_reference import report
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_coverage_ceiling_study.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name)
             and digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'coverage ceiling committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_coverage_ceiling_study1.py.txt')
    before=bootstrap()
    _,packet,pins=load();files=packet['observations']
    objects=helper.GitObjects();tree=objects.tree(ORIGIN);blobs={}
    def sources(mode,optimized):
        identity=helper.decode(files[mode+'/source-identity.json'])
        hashes=identity['raw_sha256'];prefix=mode+'/source/'
        need(identity['head']==ORIGIN and identity['python_optimized']==optimized and len(hashes)==SOURCE_COUNT
             and set(hashes)==set(identity['committed_blobs'])=={n[len(prefix):] for n in files if n.startswith(prefix)},
             'coverage ceiling complete source inventory')
        output={}
        for name,mark in hashes.items():
            raw=files[prefix+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'coverage ceiling exact committed source '+name)
            output[name]=raw
        return output
    capture=sources('normal',0)
    need(sources('optimized',1)==capture,'coverage ceiling exact paired source closure')
    def current():
        names=closure(('scripts/run_role_full52_coverage_ceiling_study.py',))
        need(set(names)==set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all(v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'coverage ceiling exact current mathematical closure')
        return {n:digest(v) for n,v in names.items()}
    math=current()
    result=report();actual=encode(result)
    need(digest(actual)==REPORT,'coverage ceiling deterministic report identity')
    for mode in ('normal','optimized'):
        log='logs/full52-coverage-ceiling-'+mode+'1'
        need(files[mode+'/result.json']==actual and files[log+'.exit'].strip()==b'0' and not files[log+'.stderr']
             and files[log+'.stdout'].decode().splitlines()==[
                 'source_head '+ORIGIN,'source_files '+str(SOURCE_COUNT),'report_sha256 '+REPORT],
             'coverage ceiling exact original paired report and exits')
    need(result['full52_joint_worlds_enumerated']==0 and result['not_a_quality_certificate'] is True and
         len(result['geometry'])==4 and len(result['actual_t48_retained_carrier_union'])==24,
         'coverage ceiling exact scoped chance coverage report')
    need(bootstrap()==before and current()==math and load()[2]==pins,
         'coverage ceiling immutable archived source and byte-exact recovery evidence')
    return {'status':'saved-exact-full52-coverage-ceiling-study-replay-pass','original_study_exits':2,
            'native_calls_during_replay':0,'study':result}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
