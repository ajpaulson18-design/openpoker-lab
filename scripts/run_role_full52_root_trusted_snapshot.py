"""Exercise the native read-only snapshot on the independently audited actual Stage traces."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys

from scripts import build_role_root_trusted_snapshot as builder
from scripts.replay_role_full52_root_trusted_admission_study import REPORT as ADMISSION_REPORT
from scripts.run_opponent_action_study import ROOT, closure, git, need
from scripts.run_role_checkpoint_resume_matrix import encode
from tests.role_full52_root_trusted_admission_reference import Certificate, page
from tests.role_addressed_page_log_native_reference import pinned
from tests.test_native_exact_reach import authenticate
from tests.virtual_frozen_run_control import run_bounded_child

OUTPUT_CAP = 180 << 10
v1 = page.v1


def request(g, authority, certificate, shapes):
    return (b'OPLMRI01'+v1.words((1, g.epoch, len(shapes)))+g.identity+g.mark+
            certificate.mark+authority+certificate.predecessor+certificate.transition+
            b''.join(v1.words(shape) for shape in shapes))


def wanted(g, queries, rows):
    raw=b'OPLMRO01'+v1.words((len(queries), *g.root.agg, 712, 1, g.root.size))
    live=read_bytes=0
    for query in queries:
        descriptor=query['entry_wire']
        if descriptor is None:
            raw+=v1.words((0,))
            continue
        entry=bytes.fromhex(descriptor)
        offset,size=unpack_from('<2Q', entry,40)
        need(offset+size<=g.rows,'native root snapshot exact known prior record extent')
        raw+=v1.words((1,))+entry+rows[offset:offset+size]
        live+=int(size>0)
        read_bytes+=size
    return raw,live,read_bytes


def run(executable, study, output):
    need(Path.cwd().resolve()==ROOT and executable.is_file() and
         output.parent==ROOT.parent and not output.exists(), 'native root snapshot bounded fresh experiment')
    native = builder.native_sources()
    builder.register(native)
    source_files = closure(('scripts/run_role_full52_root_trusted_snapshot.py',))
    source_files.update(native)
    head = git('rev-parse','HEAD').decode().strip()
    need(not git('status','--porcelain','--untracked-files=all','--',*source_files),
         'native root snapshot exact committed source closure')
    tree = {line.split('\t',1)[1]: line.split('\t',1)[0].split()[2]
            for line in git('ls-tree','-r',head).decode().splitlines()}
    build_raw, build = authenticate(executable,ROOT,builder.TARGET)
    build_sources = json.loads((executable.parent/'source-identity.json').read_bytes())
    need(build_sources['head']==head and
         build_sources['raw_sha256']=={name:sha256(raw).hexdigest() for name,raw in native.items()} and
         build_sources['committed_blobs']=={name:tree[name] for name in native},
         'native root snapshot source-frozen compiler provenance')
    cases,_,_=pinned()
    study_raw = (study/'result.json').read_bytes()
    need(sha256(study_raw).hexdigest()==ADMISSION_REPORT,'native root snapshot exact source-frozen admission report')
    source=json.loads(study_raw)
    output.mkdir()
    for name,raw in source_files.items():
        path=output/'source'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(raw)
    (output/'source-identity.json').write_bytes(encode({'head':head,'python_optimized':sys.flags.optimize,
        'raw_sha256':{name:sha256(raw).hexdigest() for name,raw in source_files.items()},
        'committed_blobs':{name:tree[name] for name in source_files}}))
    (output/'native-build.json').write_bytes(build_raw)
    receipts=[]
    for index,case in cases.items():
        seed=source['seeds'][index]
        need(seed['seed']==case['seed'],'native root snapshot exact seed provenance')
        authority=bytes.fromhex(seed['semantic_authority_digest'])
        plan=case['plan']
        items=case['parent_items']
        pages,rows=items['pages48.bin'],items['rows48.bin']
        seed_output=output/f'seed{index}'
        seed_output.mkdir()
        state=seed_output/'state'
        state.mkdir()
        (state/'pages.bin').write_bytes(pages)
        (state/'rows.bin').write_bytes(rows)
        envelope=state/'current.root.bin'
        proofs_by_epoch={row['epoch']:row for row in seed['epoch_proofs']}
        certified={row['name']:(row['bytes'],row['sha256']) for row in seed['artifacts']}
        predecessor=bytes(32)
        total=0

        def observe(label, given, refusal=None):
            target=seed_output/(label+'-request.bin')
            target.write_bytes(given)
            child=seed_output/label
            argv=[str(executable), str(target), str(state)]
            (seed_output/(label+'-invocation.json')).write_bytes(encode({'argv':argv,
                'source_head':head,'build_manifest_sha256':sha256(build_raw).hexdigest(),
                'request_sha256':sha256(given).hexdigest(),'executable_sha256':build['executable_sha256'],
                'envelope_sha256':sha256(envelope.read_bytes()).hexdigest(),'automatic_retries':0}))
            expected=0 if refusal is None else 2
            receipt=run_bounded_child(argv,b'',child,stdout_limit=OUTPUT_CAP,stderr_limit=8192,timeout=60)
            raw=(child/'stdout.bin').read_bytes()
            err=(child/'stderr.bin').read_bytes()
            need((receipt['status'],receipt['actual_exit_observed'],receipt['returncode'],receipt['failures'])==
                 ('exited',True,expected,[]), 'native root snapshot observed actual exit '+label+': '+repr(err))
            if refusal is not None:
                need(not raw and err.decode().splitlines()==[refusal], 'native root snapshot exact refusal '+label)
            else:
                need(not err, 'native root snapshot empty stderr '+label)
            return raw

        for epoch in range(32,49):
            frame=items[f'generation{epoch}.bin']
            frame_mark=page.digest(frame,page.FRAME_DOMAIN)
            g=page.Generation.read(frame,frame_mark,case['identity'],epoch,len(rows),len(pages))
            raw_certificate=(study/f'seed{index}/certificate{epoch}.bin').read_bytes()
            need(certified[f'certificate{epoch}.bin']==(len(raw_certificate),sha256(raw_certificate).hexdigest()),
                 'native root snapshot exact source-frozen certificate')
            cert_mark=page.digest(raw_certificate, b'OPL-ROOT-TRUST-ADMISSION-CERTIFICATE-V1')
            certificate=Certificate.read(raw_certificate,cert_mark,g,authority,predecessor)
            predecessor=cert_mark
            snapshot=frame+raw_certificate
            envelope.write_bytes(snapshot)
            (seed_output/f'envelope{epoch}.bin').write_bytes(snapshot)
            queries=[entry for entry in plan if entry['generation']==epoch]
            staged=[] if epoch==48 else proofs_by_epoch[epoch+1]['authorized_queries']
            need([q['key'] for q in queries]==[q['key'] for q in staged], 'native root snapshot exact authorized Stage order')
            shapes=[q['shape'] for q in staged]
            given=request(g,authority,certificate,shapes)
            actual=observe(f'epoch{epoch}',given)
            prefix,live,read_bytes=wanted(g,queries,rows)
            need(actual.startswith(prefix) and len(actual)==len(prefix)+56, 'native root snapshot exact prior descriptor and row bytes')
            count,page_reads,page_bytes,hits,records,record_bytes,history_work=unpack_from('<7Q',actual,len(prefix))
            need((count,records,record_bytes)==(len(queries),live,read_bytes) and
                 1<=page_reads<=1+4*count and g.root.size<=page_bytes<=4096*page_reads and
                 0<=hits<=4*count and 0<=history_work<=2048*400,
                 'native root snapshot exact bounded selective admission and lookup receipts')
            receipts.append({'seed':index,'epoch':epoch,'queries':count,'pages':page_reads,'page_bytes':page_bytes,
                'page_hits':hits,'records':records,'record_bytes':record_bytes,'history_work':history_work})
            total+=count
            if epoch==32 and index==0:
                observe('wrong-certificate',given[:160]+bytes(32)+given[192:],
                    'root-trusted exact externally authenticated certificate')
                observe('wrong-generation',given[:128]+bytes(32)+given[160:],
                    'addressed page exact externally authenticated generation')
                observe('wrong-semantic-authority',given[:192]+bytes(32)+given[224:],
                    'root-trusted named full52 semantic authority')
                observe('wrong-stage-binding',given[:256]+bytes(32)+given[288:],
                    'root-trusted exact authorized predecessor and stage transition binding')
                actor,holding,ordinal,src,actions=shapes[0]
                bad=request(g,authority,certificate,((actor,holding,ordinal,(src+1)%388,actions),))
                observe('wrong-history-source',bad,'root-trusted exact whole-game History source/action identity')
                corrupt=bytearray(pages)
                corrupt[g.root.offset+g.root.size-1]^=1
                (state/'pages.bin').write_bytes(corrupt)
                observe('bad-root-bytes',given,'addressed page exact bytes at authenticated physical address')
                (seed_output/'bad-root-page.bin').write_bytes(corrupt)
                (state/'pages.bin').write_bytes(pages)
        need(total==len(plan) and (state/'rows.bin').read_bytes()==rows and (state/'pages.bin').read_bytes()==pages,
             'native root snapshot exact immutable backing over all actual Stage epochs')
    need(len(receipts)==51 and sum(r['queries'] for r in receipts)==940,'native root snapshot complete actual three-seed census')
    need(git('rev-parse','HEAD').decode().strip()==head and build['executable_sha256']==sha256(executable.read_bytes()).hexdigest() and
         all((ROOT/name).read_bytes()==raw for name,raw in source_files.items()),
         'native root snapshot stable exact native and independent source inputs')
    (output/'result.json').write_bytes(encode({'status':'checked-native-read-only-root-trusted-snapshot',
        'actual_process_exits':57,'native_training_calls':0,'receipts':receipts}))
    print(sha256((output/'result.json').read_bytes()).hexdigest())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('executable',type=Path)
    parser.add_argument('admission_study',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    run(args.executable.resolve(),args.admission_study.resolve(),args.output.resolve())
