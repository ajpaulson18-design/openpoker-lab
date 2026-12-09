"""Authenticate and recompute exact bounded full52 control-variate moments."""
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-bounded-control-variate-study'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1658,'cb94c9df5d2de1319f67bd5d5af2e84d355fcf8050d3cda82458c9f6a61bee20')
ORIGIN='b20267fac82ed5c9a1e1bcc172070fbfe4aaa3c1'
REPORT='1f97f93a82bbfb058efa21ed15e7ce659c71005de6731abe165b333d19b039aa'
SOURCE_COUNT=186


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.replay_role_full52_sampled_native import MIXED
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_full52_bounded_control_variate_reference import report
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_bounded_control_variate_study.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name)
             and digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'bounded control variate committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_bounded_control_variate_study1.py.txt')
    before=bootstrap()
    _,packet,pins=load();files=packet['observations']
    objects=helper.GitObjects();tree=objects.tree(ORIGIN);blobs={}
    def sources(mode,optimized):
        identity=helper.decode(files[mode+'/source-identity.json'])
        hashes=identity['raw_sha256'];prefix=mode+'/source/'
        need(identity['head']==ORIGIN and identity['python_optimized']==optimized and len(hashes)==SOURCE_COUNT
             and set(hashes)==set(identity['committed_blobs'])=={n[len(prefix):] for n in files if n.startswith(prefix)},
             'bounded control variate complete source inventory')
        output={}
        for name,mark in hashes.items():
            raw=files[prefix+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'bounded control variate exact committed source '+name)
            output[name]=raw
        return output
    capture=sources('normal',0)
    need(sources('optimized',1)==capture,'bounded control variate exact paired source closure')
    def current():
        names=closure(('scripts/run_role_full52_bounded_control_variate_study.py',))
        need(set(names)==set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all(v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'bounded control variate exact current mathematical closure')
        return {n:digest(v) for n,v in names.items()}
    math=current()
    result=report();actual=encode(result)
    need(digest(actual)==REPORT,'bounded control variate deterministic report identity')
    for mode in ('normal','optimized'):
        log='logs/full52-bounded-control-variate-'+mode+'1'
        need(files[mode+'/result.json']==actual and files[log+'.exit'].strip()==b'0' and not files[log+'.stderr']
             and files[log+'.stdout'].decode().splitlines()==[
                 'source_head '+ORIGIN,'source_files '+str(SOURCE_COUNT),'report_sha256 '+REPORT],
             'bounded control variate exact original paired report and exits')
    need(result['native_calls']==0 and result['full52_joint_worlds_enumerated']==0 and
         result['policy_changed'] is False and result['quality_evaluated'] is False and
         len(result['actual_frozen_world_observations'])==192 and result['unchanged_regret_scale_bits']==365 and
         result['variance_gates_pass'] is True and
         result['feasible_variance_increase_counterexample']['corrected_variance']=='1/4',
         'bounded control variate exact scoped moment and adverse-control report')
    need(bootstrap()==before and current()==math and load()[2]==pins,
         'bounded control variate immutable archived source and byte-exact recovery evidence')
    return {'status':'saved-exact-full52-bounded-control-variate-study-replay-pass','original_study_exits':2,
            'native_calls_during_replay':0,'study':result}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
