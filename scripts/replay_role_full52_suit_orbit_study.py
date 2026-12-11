"""Authenticate and recompute exact full52 suit geometry and tied-policy prospects."""
from hashlib import sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-suit-orbit-study'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1575,'67fa98a1c13e111b14d98b895bf5a7ca497659ca93cb699e5f4522e3fa5ca920')
ORIGIN='cf3bb68a1bed1fc4024c490a518d4c3b5db74c8d'
REPORT='c8ace6e6ceb9ae39c6c656e7cc9e3cf56ed34d4470e49910ea933f3dd1d5b2ec'


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.replay_role_full52_sampled_native import MIXED
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_checkpoint_resume_matrix import encode
    from tests.role_full52_suit_orbit_sampled_reference import report,original
    need=base.need
    def digest(raw):return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_suit_orbit_study.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name)
             and digest(raw) in base.variants(base.git('show',prior[0]+':'+name)), 'suit orbit committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_suit_orbit_study1.py.txt')
    before=bootstrap()
    _,packet,pins=load();files=packet['observations']
    objects=helper.GitObjects();tree=objects.tree(ORIGIN);blobs={}
    def sources(mode,optimized):
        identity=helper.decode(files[mode+'/source-identity.json'])
        hashes=identity['raw_sha256'];prefix=mode+'/source/'
        need(identity['head']==ORIGIN and identity['python_optimized']==optimized and len(hashes)==173
             and set(hashes)==set(identity['committed_blobs'])=={n[len(prefix):] for n in files if n.startswith(prefix)},
             'suit orbit complete source inventory')
        output={}
        for name,mark in hashes.items():
            raw=files[prefix+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'suit orbit exact committed source '+name)
            output[name]=raw
        return output
    capture=sources('normal',0)
    need(sources('optimized',1)==capture,'suit orbit exact paired source closure')
    def current():
        names=closure(('scripts/run_role_full52_suit_orbit_study.py',))
        need(set(names)==set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all(v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'suit orbit exact current mathematical closure')
        return {n:digest(v) for n,v in names.items()}
    math=current();prior=original()[1]
    result=report();actual=encode(result)
    need(digest(actual)==REPORT,'suit orbit deterministic report identity')
    for mode in ('normal','optimized'):
        log='logs/full52-suit-orbit-'+mode+'1'
        need(files[mode+'/result.json']==actual and files[log+'.exit'].strip()==b'0' and not files[log+'.stderr']
             and files[log+'.stdout'].decode().splitlines()==[
                 'source_head '+ORIGIN,'source_files 173','report_sha256 '+REPORT],
             'suit orbit exact original paired report and exits')
    for attempt in (1,2):
        log=f'logs/full52-orbit-sampled-prospective{attempt}'
        need(files[log+'.exit'].strip()==b'0' and not files[log+'.stderr'],'suit orbit preserved prospective exit')
        observed=helper.decode(files[log+'.stdout'])
        for old,new in zip(observed['seeds'],result['seeds']):
            # The bounded carrier cache must reproduce the same physical
            # mappings and exact arithmetic from the earlier direct adapter.
            need(all(old[k]==json.loads(json.dumps(new[k])) for k in (
                'prospective_orbit_trajectory','physical_trace_visited','physical_trace_final',
                'physical_to_orbit_sha256','quotient_policy_sha256')),'suit orbit exact cached/direct numerical parity')
            if attempt==2:
                need(old['invariance_control']==new['invariance_control'],'suit orbit preserved nonuniform transcript controls')
    need(bootstrap()==before and current()==math and load()[2]==pins and original()[1]==prior,
         'suit orbit immutable archived source and parent evidence')
    return {'status':'saved-exact-full52-suit-orbit-study-replay-pass','original_study_exits':2,
            'native_calls_during_replay':0,'study':result}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
