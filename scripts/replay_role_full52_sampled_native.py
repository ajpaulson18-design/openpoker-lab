"""Authenticate and independently replay the saved full-deck native witness."""
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-sampled-native'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1615,'e8cc029a6ed2d67ee603a3631b0916c715adc922a6b52916fd61e99b0e76380e')
ORIGIN='e653738e1e01c2dbf0890f660265e5dd5b2e7de0'
# These two new source files had mixed LF/CRLF in the original worktree.
# Require their exact original raw/blob pairs AND canonical newline equality.
MIXED={
    'scripts/run_role_full52_sampled.py':('48a0d684f12da07d77989ec1122465616041169d2872ff77979cca00a429fafe',
        '57c5f633dec0932ea1fad6c3c6b63ce13dfd7df5'),
    'tests/role_full52_native_wire_reference.py':('fb0a8ff01a5a18fba24ff239a70f2c9b9a3269fe7d682e2deb8808f0d059bd84',
        'c5f9fc80cde4fe46e020691070aaedd2b11c4dca'),
}


def replay():
    from scripts import joint_evidence_archive as archive,replay_joint_cycles_packet as base
    from scripts import replay_joint_two_epoch_packet as helper,replay_single_pass_packet as historical
    from scripts.run_opponent_action_study import closure
    from tests.role_full52_native_wire_reference import matrix

    need=base.need
    def digest(raw): return sha256(raw).hexdigest()
    def bootstrap():
        prior=base.bootstrap()
        name='scripts/replay_role_full52_sampled_native.py'
        raw=archive.read(ROOT/name)
        need(not base.git('status','--porcelain','--untracked-files=all','--',name) and
             digest(raw) in base.variants(base.git('show',prior[0]+':'+name)),
             'full52 committed replay')
        return prior,digest(raw)
    def load():
        return archive.load(PACKET,helper,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                            packager='package_role_full52_sampled_native1.py.txt')

    before=bootstrap()
    _,packet,pins=load()
    files,builds=packet['observations'],packet['builds']
    objects=helper.GitObjects()
    tree=objects.tree(ORIGIN)
    blobs={}
    def source(collection,prefix,count,mode=None):
        identity=helper.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        need(identity['head']==ORIGIN and len(hashes)==count and (mode is None or identity['python_optimized']==mode)
             and set(hashes)==set(identity['committed_blobs'])==
             {n[len(prefix+'/source/'):] for n in collection if n.startswith(prefix+'/source/')},
             'full52 complete captured source '+prefix)
        result={}
        for name,mark in hashes.items():
            raw=collection[prefix+'/source/'+helper.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:
                blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (helper.source_bytes_match(raw,blobs[blob],name,blob)
                  or historical.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'full52 exact committed source '+name)
            result[name]=raw
        return result
    capture=source(files,'normal',218,0)
    need(source(files,'optimized',218,1)==capture,'full52 exact paired sources')
    name='full52-sampled-build1'
    code=source(builds,name,69)
    raw=builds[name+'/native-exact-build-manifest.json']
    manifest=helper.decode(raw)
    need(manifest['target']=='role-full52-sampled' and
         manifest['source_sha256']=={n:digest(v) for n,v in code.items()} and
         all(value==capture[n] for n,value in code.items()) and
         builds['logs/'+name+'.exit'].strip()==b'0' and not builds['logs/'+name+'.stderr'] and
         all(files[m+'/native-build.json']==raw for m in ('normal','optimized')),
         'full52 exact native build and original run linkage')

    def current():
        names=closure(('scripts/run_role_full52_sampled.py',))
        need(set(names)<=set(capture) and not base.git('status','--porcelain','--untracked-files=all','--',*names)
             and all(v.replace(b'\r\n',b'\n')==capture[n].replace(b'\r\n',b'\n') for n,v in names.items()),
             'full52 current complete math source closure')
        return {n:digest(v) for n,v in names.items()}

    math=current()
    need(files['logs/proof-full52-reference1.exit'].strip()==b'1' and
         b"AttributeError: '_State' object has no attribute 'board_length'" in files['logs/proof-full52-reference1.stderr']
         and files['logs/proof-full52-reference2.exit'].strip()==b'0' and
         not files['logs/proof-full52-reference2.stderr'], 'full52 retained prospective development logs')
    prospect=helper.decode(files['logs/proof-full52-reference2.stdout'])
    processes,_=helper.process_receipts(files)
    expected_processes=set()
    reports=[]
    for variant in ('normal','optimized'):
        labels=[]
        def observe(label,given,flag=None,status=0):
            run=variant+'/'+label
            inv=helper.decode(files[run+'-invocation.json'])
            root=PureWindowsPath(inv['cwd']).parent/('full52-sampled-'+variant+'1')
            argv=[manifest['executable']]
            if flag: argv.append(flag)
            argv += [str(root/(label+'-request.bin')),str(root/(label+'-storage'))]
            need(files[run+'-request.bin']==given and inv['argv']==argv and inv['source_head']==ORIGIN and
                 inv['build_manifest_sha256']==digest(raw) and inv['executable_sha256']==manifest['executable_sha256']
                 and inv['stdin_bytes']==inv['automatic_retries']==0 and inv['request_sha256']==digest(given)
                 and processes[run]['exit']==status and not files[run+'/request.bin'],
                 'full52 actual invocation exit')
            labels.append(label)
            expected_processes.add(run)
            prefix=run+'-storage/'
            return files[run+'/stdout.bin'],files[run+'/stderr.bin'],{
                name[len(prefix):]:body for name,body in files.items() if name.startswith(prefix)}
        result={'status':'verified-native-full52-sampled-T32','source_head':ORIGIN,
                'source_files':218,'native_calls':20,**matrix(observe)}
        log='logs/full52-sampled-'+variant+'1'
        need(len(labels)==len(set(labels))==20 and labels==files[log+'.stdout'].decode().splitlines()
             and files[log+'.exit'].strip()==b'0' and not files[log+'.stderr']
             and helper.decode(files[variant+'/result.json'])==json.loads(json.dumps(result)) and
             prospect['trajectories']==[entry['reference'] for entry in result['training']],
             'full52 independent original matrix and prospective numerical report')
        reports.append(result)
    need(len(expected_processes)==40 and expected_processes==set(processes) and reports[0]==reports[1]
         and bootstrap()==before and current()==math and load()[2]==pins,
         'full52 immutable paired evidence and numerical source')
    return {'status':'saved-exact-native-full52-sampled-replay-pass','original_native_exits':40,
            'native_calls_during_replay':0,'study':reports[0]}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
