"""Verify the source-frozen native read-only root admission and Stage evidence."""
from hashlib import sha256
from pathlib import Path, PureWindowsPath
from struct import unpack_from
import json

from scripts import build_role_root_trusted_snapshot as builder
from scripts import joint_evidence_archive as archive
from scripts import replay_joint_cycles_packet as base
from scripts import replay_joint_two_epoch_packet as reader
from scripts import replay_role_full52_root_trusted_admission_study as admission
from scripts import replay_single_pass_packet as old
from scripts.replay_role_full52_sampled_native import MIXED
from scripts.run_opponent_action_study import closure
from scripts.run_role_checkpoint_resume_matrix import encode
from scripts.run_role_full52_root_trusted_snapshot import request, wanted
from tests.role_addressed_page_log_native_reference import pinned
from tests.role_full52_root_trusted_admission_reference import CERT_DOMAIN, Certificate, page

ROOT=Path(__file__).resolve().parents[1]
VERSION='role-full52-root-trusted-snapshot-native'
PACKET=ROOT/'benchmarks/results'/(VERSION+'-v1')
PIN=(1665,'e1b40085bf2556fd53a259b82122e53d0efee7c2f7ad92150e88ff3dd418fbe7')
ORIGIN='9f6dce9cdc475a5c8ce5e1c4b94af212890d3586'
REPORT='d36ed972bb578ec4b02aa70cabcf3015700d118eaaf2acac996099f0daa731bb'
BUILD='root-trusted-snapshot-build1'
SOURCE_COUNT=235
# The archived compiler inputs remain authenticated against ORIGIN. These
# shared owners gained an opt-in trainer and certified publisher after the saved read-only snapshot.
EVOLVED_NATIVE={'native/virtual_sparse_strategy_epoch.hpp','native/virtual_opponent_role_epoch.hpp',
                'native/virtual_role_addressed_page_log.hpp','native/virtual_role_addressed_page_publish.hpp'}
ADDED_NATIVE={'native/virtual_role_paged_epoch_backing.hpp'}


def digest(raw):
    return sha256(raw).hexdigest()


def replay():
    need=base.need
    before=base.bootstrap()
    name='scripts/replay_role_full52_root_trusted_snapshot_native.py'
    need(not base.git('status','--porcelain','--untracked-files=all','--',name)
         and digest(archive.read(ROOT/name)) in base.variants(base.git('show',before[0]+':'+name)),
         'root-trusted snapshot committed saved verifier')
    _,packet,pins=archive.load(PACKET,reader,pin=PIN,version=VERSION,
        labels=('observations','builds','objects'),packager='package_role_full52_root_trusted_snapshot_native1.py.txt')
    _,admission_packet,_=archive.load(admission.PACKET,reader,pin=admission.PIN,version=admission.VERSION,
        labels=('observations','builds','objects'),packager='package_role_full52_root_trusted_admission_study1.py.txt')
    files,builds=packet['observations'],packet['builds']
    model=admission_packet['observations']
    need(digest(model['normal/result.json'])==admission.REPORT and
         model['optimized/result.json']==model['normal/result.json'],'root-trusted snapshot exact independent admission parent')
    audited=reader.decode(model['normal/result.json'])
    objects=reader.GitObjects()
    tree=objects.tree(ORIGIN)
    blobs={}

    def sources(collection,prefix,count,opt=None):
        identity=reader.decode(collection[prefix+'/source-identity.json'])
        hashes=identity['raw_sha256']
        folder=prefix+'/source/'
        need(identity['head']==ORIGIN and len(hashes)==count and
             (opt is None or identity['python_optimized']==opt) and
             set(hashes)==set(identity['committed_blobs'])=={name[len(folder):] for name in collection if name.startswith(folder)},
             'root-trusted snapshot exact original source inventory '+prefix)
        result={}
        for name,mark in hashes.items():
            raw=collection[folder+reader.safe_name(name)]
            blob=tree.get(name)
            if blob and blob not in blobs:blobs[blob]=objects.body(ORIGIN,name)
            need(blob and identity['committed_blobs'][name]==blob and digest(raw)==mark and
                 (reader.source_bytes_match(raw,blobs[blob],name,blob)
                  or old.HISTORICAL_CHECKOUTS.get(name)==(mark,blob)
                  or (MIXED.get(name)==(mark,blob) and raw.replace(b'\r\n',b'\n')==blobs[blob])),
                 'root-trusted snapshot exact original committed source '+name)
            result[name]=raw
        return result

    capture=sources(files,'normal',SOURCE_COUNT,0)
    need(sources(files,'optimized',SOURCE_COUNT,1)==capture,'root-trusted snapshot exact paired source')
    native=builder.native_sources()
    built=sources(builds,BUILD,len(native)-len(ADDED_NATIVE))
    build_raw=builds[BUILD+'/native-exact-build-manifest.json']
    build=reader.decode(build_raw)
    need(set(native)==set(built)|ADDED_NATIVE and EVOLVED_NATIVE<=set(built) and build['target']==builder.TARGET and
         build['source_sha256']=={name:digest(raw) for name,raw in built.items()} and
         all(capture[name]==raw for name,raw in built.items()) and
         all(files[m+'/native-build.json']==build_raw for m in ('normal','optimized')) and
         not builds['logs/'+BUILD+'.stderr'] and builds['logs/'+BUILD+'.exit'].strip()==b'0' and
         build['flags'][:-1]==['/nologo','/std:c++20','/O2','/W4','/WX','/EHsc','/MT','/fp:strict','/DBOOST_MP_STANDALONE'] and
         build['flags'][-1]=='/I'+str(PureWindowsPath(build['executable']).parent/'boost-include'),
         'root-trusted snapshot exact original strict native build')

    def current():
        mathematics=closure(('scripts/run_role_full52_root_trusted_snapshot.py',))
        names=mathematics|builder.native_sources()
        need(set(names)==set(capture)|ADDED_NATIVE and not base.git('status','--porcelain','--untracked-files=all','--',*names) and
             all((raw==capture[name] if name.endswith('.zip') else
                  raw.replace(b'\r\n',b'\n')==capture[name].replace(b'\r\n',b'\n')) for name,raw in names.items()
                 if name in mathematics or name not in EVOLVED_NATIVE|ADDED_NATIVE),
             'root-trusted snapshot committed mathematical and read-only native source closure')
        return {name:digest(raw) for name,raw in names.items()}

    math=current()
    processes,_=reader.process_receipts(files)
    seen=set()
    cases,_,_=pinned()
    results=[]
    for mode in ('normal','optimized'):
        run_receipts=[]
        root=PureWindowsPath(build['executable']).parent.parent/f'root-trusted-snapshot-{mode}1'
        for i,case in cases.items():
            seed=audited['seeds'][i]
            items=case['parent_items']
            prefix=f'{mode}/seed{i}/'
            pages,rows=items['pages48.bin'],items['rows48.bin']
            need(files[prefix+'state/pages.bin']==pages and files[prefix+'state/rows.bin']==rows,
                 'root-trusted snapshot exact unchanged original native backing')
            proofs={proof['epoch']:proof for proof in seed['epoch_proofs']}
            authority=bytes.fromhex(seed['semantic_authority_digest'])
            predecessor=bytes(32)

            def actual(label,envelope,given,refusal=None):
                stem=prefix+label
                invocation=reader.decode(files[stem+'-invocation.json'])
                need(stem not in seen and processes[stem]['exit']==(0 if refusal is None else 2) and
                     invocation['argv']==[build['executable'],str(root/f'seed{i}'/(label+'-request.bin')),str(root/f'seed{i}'/'state')] and
                     invocation['source_head']==ORIGIN and invocation['build_manifest_sha256']==digest(build_raw) and
                     invocation['request_sha256']==digest(given) and invocation['executable_sha256']==build['executable_sha256'] and
                     invocation['envelope_sha256']==digest(envelope) and invocation['automatic_retries']==0 and
                     given==files[stem+'-request.bin'] and not files[stem+'/request.bin'],
                     'root-trusted snapshot exact exited native invocation '+stem)
                seen.add(stem)
                stdout,stderr=files[stem+'/stdout.bin'],files[stem+'/stderr.bin']
                need((not stderr if refusal is None else not stdout and stderr.splitlines()==[refusal.encode()]),
                     'root-trusted snapshot exact original native process result '+stem)
                return stdout

            for epoch in range(32,49):
                frame=items[f'generation{epoch}.bin']
                cert=model[f'normal/seed{i}/certificate{epoch}.bin']
                envelope=frame+cert
                need(files[prefix+f'envelope{epoch}.bin']==envelope,'root-trusted exact admitted envelope bytes')
                g=page.Generation.read(frame,page.digest(frame,page.FRAME_DOMAIN),case['identity'],epoch,len(rows),len(pages))
                c=Certificate.read(cert,page.digest(cert,CERT_DOMAIN),g,authority,predecessor)
                predecessor=c.mark
                queries=[query for query in case['plan'] if query['generation']==epoch]
                staged=[] if epoch==48 else proofs[epoch+1]['authorized_queries']
                need([query['key'] for query in queries]==[item['key'] for item in staged],
                     'root-trusted snapshot exact independent Stage order')
                shapes=[item['shape'] for item in staged]
                given=request(g,authority,c,shapes)
                response=actual(f'epoch{epoch}',envelope,given)
                expected,lives,row_bytes=wanted(g,queries,rows)
                need(response.startswith(expected) and len(response)==len(expected)+56,
                     'root-trusted snapshot exact independently reconstructed prior descriptors and records')
                count,reads,bytes_read,hits,record_reads,record_bytes,history_work=unpack_from('<7Q',response,len(expected))
                need((count,record_reads,record_bytes)==(len(shapes),lives,row_bytes) and
                     1<=reads<=1+4*count and g.root.size<=bytes_read<=4096*reads and
                     hits<=4*count and history_work<=2048*count,
                     'root-trusted snapshot exact bounded original read and History receipts')
                run_receipts.append({'seed':i,'epoch':epoch,'queries':count,'pages':reads,'page_bytes':bytes_read,
                    'page_hits':hits,'records':record_reads,'record_bytes':record_bytes,'history_work':history_work})
                if epoch==32 and i==0:
                    actual('wrong-certificate',envelope,given[:160]+bytes(32)+given[192:],
                        'root-trusted exact externally authenticated certificate')
                    actual('wrong-generation',envelope,given[:128]+bytes(32)+given[160:],
                        'addressed page exact externally authenticated generation')
                    actual('wrong-semantic-authority',envelope,given[:192]+bytes(32)+given[224:],
                        'root-trusted named full52 semantic authority')
                    actual('wrong-stage-binding',envelope,given[:256]+bytes(32)+given[288:],
                        'root-trusted exact authorized predecessor and stage transition binding')
                    actor,holding,ordinal,source,actions=shapes[0]
                    bad=request(g,authority,c,((actor,holding,ordinal,(source+1)%388,actions),))
                    actual('wrong-history-source',envelope,bad,'root-trusted exact whole-game History source/action identity')
                    at=g.root.offset+g.root.size-1
                    need(files[prefix+'bad-root-page.bin']==pages[:at]+bytes([pages[at]^1])+pages[at+1:],
                         'root-trusted snapshot exact original root corruption')
                    actual('bad-root-bytes',envelope,given,'addressed page exact bytes at authenticated physical address')
            need(files[prefix+'state/current.root.bin']==envelope,'root-trusted snapshot exact final envelope')
        report={'status':'checked-native-read-only-root-trusted-snapshot','actual_process_exits':57,
                'native_training_calls':0,'receipts':run_receipts}
        raw=encode(report)
        label=f'logs/root-trusted-snapshot-{mode}1'
        need(len(run_receipts)==51 and sum(row['queries'] for row in run_receipts)==940 and
             digest(raw)==REPORT and raw==files[mode+'/result.json'] and not files[label+'.stderr'] and
             files[label+'.exit'].strip()==b'0' and files[label+'.stdout'].decode().splitlines()==[REPORT],
             'root-trusted snapshot exact paired original report '+mode)
        results.append(report)
    need(len(seen)==114 and seen=={stem for stem in processes if stem.startswith(('normal/','optimized/'))} and
         processes['exploratory1/seed0/epoch32']['exit']==2 and
         files['exploratory1/seed0/epoch32/stderr.bin'].splitlines()==[b'compact history work exceeded'] and
         builds['root-trusted-snapshot-exploratory-build1/build.exit'].strip()==b'2' and
         all(builds[f'root-trusted-snapshot-exploratory-build{i}/build.exit'].strip()==b'0' for i in (2,3)) and
         results[0]==results[1] and base.bootstrap()==before and math==current() and
         archive.load(PACKET,reader,pin=PIN,version=VERSION,labels=('observations','builds','objects'),
                      packager='package_role_full52_root_trusted_snapshot_native1.py.txt')[2]==pins,
         'root-trusted snapshot exact terminal source, packet and all scoped process receipts')
    return {'status':'saved-native-root-trusted-snapshot-replay-pass','original_strict_native_exits':114,
            'native_calls_during_replay':0,'study':results[0]}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
