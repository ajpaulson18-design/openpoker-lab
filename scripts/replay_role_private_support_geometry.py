"""Authenticate the actual paired source-frozen geometry evidence and independently rerun it."""
from hashlib import sha256
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-private-support-geometry'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1645,'b427c9d3eac3af023bac10b480d0ad1972821b8d80840aa52ea3e41cfac70256')
ORIGIN='2fc2ca034be809842ccfa163b8dcb57ad507b19d'
SOURCE_COUNT=117
# Exact original mixed checkout bytes: each had one final CRLF and otherwise LF.
# No broad newline-normalized historical authentication is allowed.
MIXED_CAPTURED={
    'tests/role_private_support_geometry_reference.py':('3c04f283721cf784145b8126c6ad7eb6aafcaff40dd677594cf417f066399515','7bcafb79cb162843e03223db671f38112e3ffd54'),
    'scripts/private_support_geometry.py':('039dcab337ad7c4221fd82c13812cb10619287246af0501dfd92f4d02e82c50b','40388138a79c2d9d89e1662c6f43c03883427401'),
    'scripts/run_role_private_support_geometry.py':('73b666a537291847f5469d8b229e768b9f8db5f20db26c9dcb2f5a1e07d296e4','5396c18d2b0b3262124b115b2a0c142e5e5bce7f'),
}

def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    from scripts.run_role_private_support_geometry import SOURCE,ENTRY,LAUNCH
    from tests.role_private_support_geometry_reference import report
    need=base.need;digest=lambda b:sha256(b).hexdigest()
    def bootstrap():
        prior=base.bootstrap();name='scripts/replay_role_private_support_geometry.py'
        body=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(body) in base.variants(base.git('show',prior[0]+':'+name)),'geometry committed replay bootstrap')
        return prior,digest(body)
    before=bootstrap()
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_private_support_geometry1.py.txt')
    _,packet,pins=load();files=packet['observations'];prefix='geometry'
    identity=helper.decode(files[prefix+'/source-identity.json']);hashes=identity['raw_sha256']
    need(identity['head']==ORIGIN and identity['python_optimized']==0 and len(hashes)==SOURCE_COUNT and
         set(hashes)==set(identity['committed_blobs'])==
         {n[len(prefix+'/source/'):] for n in files if n.startswith(prefix+'/source/')},
         'geometry original complete captured source closure')
    obj=helper.GitObjects();tree=obj.tree(ORIGIN);src={}
    for n,h in hashes.items():
        raw=files[prefix+'/source/'+helper.safe_name(n)];blob=tree.get(n)
        canonical=obj.body(ORIGIN,n) if blob else b''
        known_mixed=(MIXED_CAPTURED.get(n)==(h,blob) and raw.endswith(b'\r\n') and raw.count(b'\r\n')==1 and
                     raw.replace(b'\r\n',b'\n')==canonical)
        need(blob and identity['committed_blobs'][n]==blob and digest(raw)==h and
             (helper.source_bytes_match(raw,canonical,n,blob) or historical.HISTORICAL_CHECKOUTS.get(n)==(h,blob) or known_mixed),
             'geometry exact captured Git source '+n)
        src[n]=raw
    def current():
        names=closure(SOURCE)
        need(set(names)==set(src) and not base.git('status','--porcelain','--untracked-files=all','--',*names) and
             all(b.replace(b'\r\n',b'\n')==src[n].replace(b'\r\n',b'\n') for n,b in names.items()),
             'geometry same committed independent mathematical source')
        return {n:digest(b) for n,b in names.items()}
    original=current()
    processes,_=helper.process_receipts(files)
    need(set(processes)=={'geometry/normal','geometry/optimized'},'geometry exact original Python process census')
    raw=[]
    for mode in ('normal','optimized'):
        label=prefix+'/'+mode;inv=helper.decode(files[label+'-invocation.json'])
        flags=['-I','-S','-B']+(['-O'] if mode=='optimized' else [])
        need(inv['argv']==[inv['argv'][0],*flags,'-c',LAUNCH,inv['cwd'],ENTRY] and inv['source_head']==ORIGIN and
             inv['python_optimized']==int(mode=='optimized') and inv['stdin_bytes']==inv['automatic_retries']==0 and
             processes[label]['exit']==0 and not files[label+'/request.bin'] and not files[label+'/stderr.bin'],
             'geometry exact original isolated invocation and successful exit')
        raw.append(files[label+'/stdout.bin'])
    reconstructed=json.loads(json.dumps(report()))
    need(raw[0]==raw[1] and helper.decode(raw[0])==reconstructed,'geometry independent exact archived result')
    result={'status':'verified-paired-exact-private-support-geometry','source_head':ORIGIN,'source_files':SOURCE_COUNT,
            'actual_python_exits':2,'report_sha256':digest(raw[0]),'geometry':reconstructed}
    need(helper.decode(files['geometry/result.json'])==result==helper.decode(files['logs/private-support-geometry1.stdout']) and
         files['logs/private-support-geometry1.exit'].strip()==b'0' and not files['logs/private-support-geometry1.stderr'],
         'geometry complete original controller result')
    need(bootstrap()==before and current()==original and load()[2]==pins,'geometry unchanged source and evidence')
    return {'status':'saved-exact-private-support-geometry-replay-pass','source_head':ORIGIN,
            'original_python_exits':2,'native_calls_during_replay':0,'geometry':reconstructed}

if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
